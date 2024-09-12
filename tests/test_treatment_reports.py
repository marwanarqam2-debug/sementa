"""Treatment reports: outcomes, uplift, queues, and ageing."""

import datetime

from sementa import treatment, treatment_reports
from sementa.store import Store
from test_treatment import completed_batch, make_batch, observe_contamination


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
