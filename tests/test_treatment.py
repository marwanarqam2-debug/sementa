"""Treatment: aliquot lifecycle, release gates, and bench readings."""

import datetime

import pytest

from conftest import make_lot
from sementa import treatment, treatment_reports
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import discard_lot, get_lot
from sementa.store import Store

# conftest freezes today at 2022-06-01; the stocked lot holds 5000
# seed with a 92% viability baseline dated 2022-05-01.


def make_batch(store: Store, stocked: dict[str, int], **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="TRT-1",
        lot_id=stocked["lot"],
        treatment_type="priming",
        protocol_name="PEG-6000 osmopriming",
        quantity_seeds=400,
        planned_date="2026-05-20",
        operator="bench-a",
        notes="for June sowing",
    )
    return treatment.plan_batch(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def completed_batch(
    store: Store,
    stocked: dict[str, int],
    germination: float | None = 88.0,
    **kw: object,
) -> int:
    batch_id = make_batch(store, stocked, **kw)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    treatment.complete_batch(
        store,
        batch_id,
        completed_date="2026-05-28",
        post_germination_percent=germination,
    )
    return batch_id


def observe_contamination(store: Store, batch_id: int, value: float) -> None:
    """One contamination reading on the standard bench date."""
    treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-24",
        kind="contamination",
        value=value,
        observer="bench-a",
    )


def test_plan_records_aliquot_without_deducting_lot(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    batch = treatment.get_batch_by_code(store, "TRT-1")
    assert batch.id == batch_id and batch.status == "planned"
    assert batch.germination_required and batch.awaiting_decision is False
    assert batch.bench_days is None and batch.clears_release_floor is None
    # The aliquot is capped by the lot, never deducted from it.
    assert get_lot(store, stocked["lot"]).quantity_seeds == 5000


def test_plan_quantity_bounds(store: Store, stocked: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="at least 1"):
        make_batch(store, stocked, code="TRT-ZERO", quantity_seeds=0)
    with pytest.raises(ValidationError, match="exceeds lot"):
        make_batch(store, stocked, code="TRT-BIG", quantity_seeds=5001)
    edge = make_batch(store, stocked, code="TRT-ALL", quantity_seeds=5000)
    assert treatment.get_batch(store, edge).quantity_seeds == 5000


def test_plan_refuses_dead_lot_and_bad_vocabulary(store: Store, stocked: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="treatment_type"):
        make_batch(store, stocked, treatment_type="irradiation")
    discard_lot(store, stocked["lot"], reason="mould found in store")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_batch(store, stocked, code="TRT-LATE")


def test_plan_duplicate_code_conflicts(store: Store, stocked: dict[str, int]) -> None:
    make_batch(store, stocked)
    with pytest.raises(ConflictError, match="already exists"):
        make_batch(store, stocked)


def test_start_rechecks_lot_and_dates(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    with pytest.raises(ValidationError, match="future"):
        treatment.start_batch(store, batch_id, started_date="2026-06-02")
    started = treatment.start_batch(store, batch_id, started_date="2026-05-19")
    assert started.status == "in_progress"  # early start is allowed
    with pytest.raises(RuleRefusedError, match="cannot move"):
        treatment.start_batch(store, batch_id, started_date="2026-05-20")


def test_start_refuses_when_lot_shrank_below_aliquot(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    small_lot = make_lot(
        store,
        seeded_ids["accession"],
        seeded_ids["chamber"],
        code="LOT-SMALL",
        quantity_seeds=100,
    )
    batch_id = treatment.plan_batch(
        store,
        code="TRT-SMALL",
        lot_id=small_lot,
        treatment_type="coating",
        protocol_name="film coat",
        quantity_seeds=100,
        planned_date="2026-05-20",
        operator="bench-a",
    ).id
    from sementa.lots import adjust_lot_quantity

    adjust_lot_quantity(store, small_lot, delta=-60, reason="distribution draw")
    with pytest.raises(ValidationError, match="exceeds lot"):
        treatment.start_batch(store, batch_id, started_date="2026-05-21")


def test_complete_requires_germination_for_germination_types(
    store: Store, stocked: dict[str, int]
) -> None:
    for index, kind in enumerate(("priming", "coating", "pelleting")):
        batch_id = make_batch(store, stocked, code=f"TRT-G{index}", treatment_type=kind)
        treatment.start_batch(store, batch_id, started_date="2026-05-21")
        with pytest.raises(ValidationError, match="post_germination_percent"):
            treatment.complete_batch(store, batch_id, completed_date="2026-05-28")


def test_complete_optional_germination_for_other_types(
    store: Store, stocked: dict[str, int]
) -> None:
    batch_id = completed_batch(
        store,
        stocked,
        germination=None,
        code="TRT-DIS",
        treatment_type="disinfection",
        protocol_name="sodium hypochlorite dip",
    )
    batch = treatment.get_batch(store, batch_id)
    assert batch.status == "completed" and batch.post_germination_percent is None
    assert batch.bench_days == 7 and batch.awaiting_decision


def test_complete_date_and_percent_validation(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError, match="predates"):
        treatment.complete_batch(
            store,
            batch_id,
            completed_date="2026-05-20",
            post_germination_percent=88.0,
        )
    with pytest.raises(ValidationError, match="between"):
        treatment.complete_batch(
            store,
            batch_id,
            completed_date="2026-05-28",
            post_germination_percent=101.0,
        )
    with pytest.raises(RuleRefusedError, match="cannot move"):
        treatment.release_batch(store, batch_id)


def test_release_over_floor_is_clean(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(store, stocked, germination=80.0)
    released = treatment.release_batch(store, batch_id)
    assert released.status == "released" and released.decision_reason == ""
    assert released.clears_release_floor is True


def test_release_under_floor_needs_waiver(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(store, stocked, germination=72.5)
    with pytest.raises(RuleRefusedError, match="release floor"):
        treatment.release_batch(store, batch_id)
    released = treatment.release_batch(
        store, batch_id, waiver_reason="only seed of this accession; sow dense"
    )
    assert released.decision_reason.startswith("only seed")


def test_release_unmeasured_optional_type(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(
        store,
        stocked,
        germination=None,
        code="TRT-STRAT",
        treatment_type="stratification",
        protocol_name="moist cold 6 weeks",
    )
    assert treatment.release_batch(store, batch_id).status == "released"


def test_reject_and_cancel_require_reasons(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(store, stocked, germination=40.0)
    with pytest.raises(ValidationError, match="reason"):
        treatment.reject_batch(store, batch_id, reason="  ")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        treatment.cancel_batch(store, batch_id, reason="changed our minds")
    rejected = treatment.reject_batch(store, batch_id, reason="germination collapsed")
    assert rejected.decision_reason == "germination collapsed"

    planned = make_batch(store, stocked, code="TRT-CAN")
    cancelled = treatment.cancel_batch(store, planned, reason="sowing window moved")
    assert cancelled.status == "cancelled"
    running = make_batch(store, stocked, code="TRT-CAN2")
    treatment.start_batch(store, running, started_date="2026-05-21")
    assert treatment.cancel_batch(store, running, reason="tray dropped").status == "cancelled"


def test_observation_window_rules(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    with pytest.raises(RuleRefusedError, match="observations belong"):
        treatment.record_observation(
            store, batch_id, kind="moisture", value=12.0, observer="bench-a"
        )
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError, match="predates started_date"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-20",
            kind="moisture",
            value=12.0,
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="future"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-06-02",
            kind="moisture",
            value=12.0,
            observer="bench-a",
        )
    reading = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-22",
        kind="temperature",
        value=15.0,
        observer="bench-a",
    )
    assert reading.contamination_breach is False
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=88.0
    )
    final = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-28",
        kind="germination",
        value=88.0,
        observer="lab",
    )
    assert final.kind == "germination"
    with pytest.raises(ValidationError, match="after completed_date"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-29",
            kind="visual",
            detail="late note",
            observer="lab",
        )
    treatment.release_batch(store, batch_id)
    with pytest.raises(RuleRefusedError, match="observations belong"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-28",
            kind="visual",
            detail="postscript",
            observer="lab",
        )
    assert len(treatment.list_observations(store, batch_id)) == 2


def test_observation_value_rules(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError, match="between"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="moisture",
            value=140.0,
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="not a numeric value"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="visual",
            value=3.0,
            detail="looks fine",
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="need detail"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="visual",
            observer="bench-a",
        )
    note = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-22",
        kind="visual",
        detail="coats evenly breached",
        observer="bench-a",
    )
    assert note.value is None


def test_contamination_breach_blocks_release(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    observe_contamination(store, batch_id, 8.0)
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=95.0
    )
    summary = treatment.contamination_summary(store, batch_id)
    assert summary["flagged"] is True and summary["breaches"] == 1
    with pytest.raises(RuleRefusedError, match="contamination reached"):
        treatment.release_batch(store, batch_id)
    released = treatment.release_batch(
        store, batch_id, waiver_reason="re-disinfected and re-plated clean"
    )
    assert released.status == "released"


def test_contamination_at_limit_does_not_flag(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    observe_contamination(store, batch_id, 5.0)
    assert treatment.contamination_summary(store, batch_id)["flagged"] is False


def test_germination_uplift_against_baseline(store: Store, stocked: dict[str, int]) -> None:
    batch_id = completed_batch(store, stocked, germination=97.0)
    payload = treatment.germination_uplift(store, batch_id)
    assert payload["baseline_germination_percent"] == 92.0
    assert payload["baseline_test_date"] == "2026-05-01"
    assert payload["uplift_points"] == 5.0
    planned = make_batch(store, stocked, code="TRT-PLAN")
    unmeasured = treatment.germination_uplift(store, planned)
    assert unmeasured["uplift_points"] is None
    assert "unmeasured" in str(unmeasured["reading"])


def test_list_filters(store: Store, stocked: dict[str, int]) -> None:
    make_batch(store, stocked)
    make_batch(
        store,
        stocked,
        code="TRT-COAT",
        treatment_type="coating",
        protocol_name="film coat",
        operator="bench-b",
    )
    assert len(treatment.list_batches(store, treatment_type="coating")) == 1
    assert len(treatment.list_batches(store, operator="bench-a")) == 1
    assert len(treatment.list_batches(store, status="planned")) == 2
    with pytest.raises(ValidationError, match="status"):
        treatment.list_batches(store, status="lost")


def test_outcomes_by_type_rates(store: Store, stocked: dict[str, int]) -> None:
    good = completed_batch(store, stocked, germination=90.0)
    treatment.release_batch(store, good)
    bad = completed_batch(store, stocked, germination=50.0, code="TRT-BAD")
    treatment.reject_batch(store, bad, reason="collapsed")
    make_batch(store, stocked, code="TRT-WAIT")
    report = treatment_reports.outcomes_by_type(store)
    priming = next(
        row
        for row in report["by_type"]  # type: ignore[union-attr]
        if row["treatment_type"] == "priming"
    )
    assert priming["batches"] == 3 and priming["release_rate_percent"] == 50.0
    assert report["overall_release_rate_percent"] == 50.0
    scarification = next(
        row
        for row in report["by_type"]  # type: ignore[union-attr]
        if row["treatment_type"] == "scarification"
    )
    assert scarification["batches"] == 0
    assert scarification["release_rate_percent"] is None


def test_overdue_and_workload(store: Store, stocked: dict[str, int]) -> None:
    stale = make_batch(
        store,
        stocked,
        code="TRT-OLD",
        treatment_type="stratification",
        protocol_name="moist cold",
        planned_date="2026-03-01",
    )
    treatment.start_batch(store, stale, started_date="2026-03-02")
    fresh = make_batch(store, stocked, code="TRT-NEW", operator="bench-b")
    treatment.start_batch(store, fresh, started_date="2026-05-30")
    overdue = treatment_reports.overdue_in_progress(store)
    assert [row["batch_code"] for row in overdue] == ["TRT-OLD"]
    assert overdue[0]["days_running"] == 91
    workload = treatment_reports.operator_workload(store)
    by_operator = {str(row["operator"]): row for row in workload}
    assert by_operator["bench-a"]["overdue_running"] == 1
    assert by_operator["bench-b"]["in_progress"] == 1


def test_contamination_queue_and_protocols(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    observe_contamination(store, batch_id, 9.5)
    queue = treatment_reports.contamination_queue(store)
    assert len(queue) == 1 and queue[0]["blocks_release"] is False
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=95.0
    )
    queue = treatment_reports.contamination_queue(store)
    assert queue[0]["blocks_release"] is True
    treatment.release_batch(store, batch_id, waiver_reason="re-plated clean")
    assert treatment_reports.contamination_queue(store) == []
    protocols = treatment_reports.protocol_performance(store)
    assert protocols[0]["contamination_flagged_batches"] == 1
    assert protocols[0]["release_rate_percent"] == 100.0


def test_uplift_report_and_lot_history(store: Store, stocked: dict[str, int]) -> None:
    good = completed_batch(store, stocked, germination=97.0)
    treatment.release_batch(store, good)
    weak = completed_batch(store, stocked, germination=82.0, code="TRT-WEAK")
    treatment.release_batch(store, weak)
    report = treatment_reports.germination_uplift_report(store)
    assert report["batches_measured"] == 2
    priming = report["by_type"][0]  # type: ignore[index]
    assert priming["mean_uplift_points"] == -2.5
    assert priming["batches_improved"] == 1
    history = treatment_reports.lot_treatment_history(store, stocked["lot"])
    assert history["batch_count"] == 2 and history["released_batches"] == 2
    assert history["latest_germination_percent"] == 92.0
    assert history["seeds_treated_total"] == 800


def test_dashboard_attention(store: Store, stocked: dict[str, int]) -> None:
    assert treatment_reports.treatment_dashboard(store)["healthy"] is True
    completed_batch(store, stocked, germination=88.0)
    make_batch(store, stocked, code="TRT-SLIP", planned_date="2026-05-01")
    dashboard = treatment_reports.treatment_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "awaiting a release decision" in attention
    assert "past their planned date" in attention
    assert dashboard["as_of"] == datetime.date(2026, 6, 1).isoformat()


def test_decision_ageing_bands(store: Store, stocked: dict[str, int]) -> None:
    completed_batch(store, stocked, germination=88.0)
    payload = treatment_reports.decision_ageing(store)
    assert payload["awaiting_decision"] == 1
    assert payload["bands"]["under_a_week"] == 1  # type: ignore[index]
    assert payload["oldest"]["batch_code"] == "TRT-1"  # type: ignore[index]
