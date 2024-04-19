"""Climate screening: protocols, runs, scores, tolerance, reports."""

import pytest

from conftest import make_accession
from sementa import (
    climate,
    climate_reports,
    climate_scoring,
    lots,
    site_environment,
)
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_protocol(store: Store, code: str = "DRT-40", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        name="Drought at 40 percent field capacity",
        stress_type="drought",
        intensity_value=40.0,
        intensity_min=25.0,
        intensity_max=55.0,
        intensity_unit="percent field capacity",
        replicates_expected=2,
        duration_days=30,
    )
    return climate.create_protocol(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


@pytest.fixture()
def accession_id(seeded_ids: dict[str, int]) -> int:
    return seeded_ids["accession"]


@pytest.fixture()
def protocol_id(store: Store) -> int:
    return make_protocol(store)


def make_salinity_protocol(store: Store) -> int:
    return make_protocol(
        store,
        "SAL-8",
        stress_type="salinity",
        intensity_value=8.0,
        intensity_min=4.0,
        intensity_max=12.0,
    )


def plan(
    store: Store, protocol_id: int, accession_id: int, code: str = "RUN-1", **overrides: object
) -> int:
    fields: dict[str, object] = dict(
        code=code,
        protocol_id=protocol_id,
        accession_id=accession_id,
        planned_date="2026-05-01",
        operator="bench-2",
    )
    return climate.plan_run(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def growing_run(
    store: Store, protocol_id: int, accession_id: int, code: str = "RUN-1", **overrides: object
) -> int:
    run_id = plan(store, protocol_id, accession_id, code, **overrides)
    climate.start_run(store, run_id, started_date="2026-05-02")
    return run_id


def score_pair(
    store: Store,
    run_id: int,
    pairs: list[tuple[float, float | None]],
    trait: str = "survival",
) -> None:
    for replicate, (value, control) in enumerate(pairs, start=1):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=replicate,
            trait=trait,
            score_value=value,
            control_value=control,
            scored_date="2026-05-20",
            scorer="bench-2",
        )


def score_one(
    store: Store,
    run_id: int,
    replicate: int,
    value: float,
    control: float | None = None,
    scored_date: str = "2026-05-20",
) -> None:
    climate_scoring.record_score(
        store,
        run_id,
        replicate_no=replicate,
        trait="survival",
        score_value=value,
        control_value=control,
        scored_date=scored_date,
    )


def finish(store: Store, run_id: int) -> climate.ScreeningRun:
    return climate_scoring.complete_run(store, run_id, finished_date="2026-05-21")


def scored_run(
    store: Store,
    protocol_id: int,
    accession_id: int,
    code: str,
    pairs: list[tuple[float, float | None]],
    trait: str = "survival",
) -> int:
    run_id = growing_run(store, protocol_id, accession_id, code)
    score_pair(store, run_id, pairs, trait)
    finish(store, run_id)
    return run_id


def second_accession(store: Store, seeded_ids: dict[str, int]) -> int:
    return make_accession(
        store, seeded_ids["taxon"], None, number="ACC-0002", acquisition_source="exchange"
    )


def test_protocol_bounds_and_scale_are_enforced(store: Store, protocol_id: int) -> None:
    protocol = climate.get_protocol(store, protocol_id)
    assert protocol.status == "active"
    assert protocol.accepts_runs is True
    assert protocol.scale_range == 100.0
    assert climate.get_protocol_by_code(store, "DRT-40").id == protocol_id
    assert [row.code for row in climate.list_protocols(store, stress_type="drought")] == ["DRT-40"]
    assert climate.list_protocols(store, stress_type="frost") == []
    with pytest.raises(ConflictError, match="already exists"):
        make_protocol(store)
    with pytest.raises(ValidationError, match="outside its own bounds"):
        make_protocol(store, "DRT-X", intensity_value=10.0)
    with pytest.raises(ValidationError, match="no span"):
        make_protocol(store, "DRT-Y", intensity_min=55.0, intensity_max=55.0)
    with pytest.raises(ValidationError, match="scale_min"):
        make_protocol(store, "DRT-Z", scale_min=100.0, scale_max=100.0)
    with pytest.raises(ValidationError, match="stress_type"):
        make_protocol(store, "DRT-W", stress_type="hail")


def test_plan_defaults_and_material_guards(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    run_id = plan(store, protocol_id, accession_id, lot_id=seeded_ids["lot"])
    run = climate.get_run(store, run_id)
    assert run.status == "planned"
    assert run.is_open is True
    assert run.applied_intensity == 40.0
    assert run.replicate_count == 2
    assert run.tolerance_band is None
    assert climate.get_run_by_code(store, "RUN-1").id == run_id
    with pytest.raises(ValidationError, match="outside protocol DRT-40 bounds"):
        plan(store, protocol_id, accession_id, "RUN-2", applied_intensity=70.0)
    with pytest.raises(RuleRefusedError, match="control cannot be"):
        plan(store, protocol_id, accession_id, "RUN-3", control_accession_id=accession_id)
    other_id = second_accession(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="belongs to accession"):
        plan(store, protocol_id, other_id, "RUN-4", lot_id=seeded_ids["lot"])
    checked = plan(
        store,
        protocol_id,
        accession_id,
        "RUN-5",
        control_accession_id=other_id,
        applied_intensity=30.0,
        replicate_count=4,
    )
    assert climate.get_run(store, checked).replicate_count == 4
    with pytest.raises(NotFoundError):
        plan(store, protocol_id, 9999, "RUN-6")
    listed = climate.list_runs(store, accession_id=accession_id, status="planned")
    assert [row.code for row in listed] == ["RUN-1", "RUN-5"]
    lots.discard_lot(store, seeded_ids["lot"], reason="mould throughout")
    with pytest.raises(RuleRefusedError, match="screening needs live seed"):
        plan(store, protocol_id, accession_id, "RUN-7", lot_id=seeded_ids["lot"])


def test_scoring_lifecycle_and_tolerance_index(
    store: Store, seeded_ids: dict[str, int], protocol_id: int
) -> None:
    run_id = plan(store, protocol_id, seeded_ids["accession"], lot_id=seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="only while a run is running"):
        score_pair(store, run_id, [(80.0, 70.0)])
    climate.start_run(store, run_id, started_date="2026-05-02")
    with pytest.raises(RuleRefusedError, match="cannot move from running to running"):
        climate.start_run(store, run_id, started_date="2026-05-03")
    score_pair(store, run_id, [(80.0, 70.0)])
    with pytest.raises(ConflictError, match="already has a survival score"):
        score_pair(store, run_id, [(81.0, 70.0)])
    with pytest.raises(ValidationError, match="exceeds run RUN-1 replicate_count"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=3,
            trait="biomass",
            score_value=10.0,
            scored_date="2026-05-20",
        )
    with pytest.raises(ValidationError, match="outside protocol DRT-40 scale"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=2,
            trait="survival",
            score_value=140.0,
            scored_date="2026-05-20",
        )
    with pytest.raises(RuleRefusedError, match="predates run RUN-1 sowing"):
        score_one(store, run_id, 2, 90.0, scored_date="2026-05-01")
    with pytest.raises(RuleRefusedError, match="no score for replicate"):
        finish(store, run_id)
    score_one(store, run_id, 2, 90.0)
    with pytest.raises(RuleRefusedError, match="no control value for replicate 2"):
        finish(store, run_id)
    stray = climate.list_scores(store, run_id)[-1]
    assert stray.has_control is False
    with pytest.raises(ValidationError, match="reason"):
        climate_scoring.discard_score(store, stray.id, reason=" ")
    climate_scoring.discard_score(store, stray.id, reason="control plot label swapped")
    score_one(store, run_id, 2, 90.0, control=70.0)
    with pytest.raises(ValidationError, match="predates the last score"):
        climate_scoring.complete_run(store, run_id, finished_date="2026-05-19")
    finished = finish(store, run_id)
    assert finished.status == "scored"
    assert finished.tolerance_index == 115.0
    assert finished.mean_score == 85.0
    assert finished.mean_control == 70.0
    assert finished.tolerance_band == "tolerant"
    assert finished.is_open is False
    with pytest.raises(RuleRefusedError, match="only while a run is running"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=1,
            trait="biomass",
            score_value=5.0,
            scored_date="2026-05-22",
        )
    summary = climate_reports.run_summary(store, run_id)
    assert summary["stress_type"] == "drought"
    assert summary["accession_number"] == "ACC-0001"
    assert summary["lot_code"] == "LOT-1"
    assert summary["replicates_missing"] == []
    assert summary["scores_without_control"] == 0


def test_lower_is_better_scale_reads_the_same_way(store: Store, seeded_ids: dict[str, int]) -> None:
    protocol_id = make_protocol(
        store,
        "SAL-12",
        name="Salinity damage score at 12 dS/m",
        stress_type="salinity",
        intensity_value=12.0,
        intensity_min=8.0,
        intensity_max=16.0,
        intensity_unit="dS/m",
        scale_min=1.0,
        scale_max=9.0,
        scale_direction="lower_is_better",
    )
    run_id = scored_run(
        store,
        protocol_id,
        seeded_ids["accession"],
        "RUN-SAL",
        [(2.0, 5.0), (3.0, 5.0)],
        trait="leaf_damage",
    )
    run = climate.get_run(store, run_id)
    # Damage 2 and 3 against a control's 5 on a 1..9 scale: gains
    # of 3/8 and 2/8 of the range, indices 137.5 and 125.
    assert run.tolerance_index == 131.25
    assert run.tolerance_band == "tolerant"


def test_failure_cancellation_and_retirement(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    planned_id = plan(store, protocol_id, accession_id, "RUN-P")
    with pytest.raises(RuleRefusedError, match="cannot move from planned to failed"):
        climate_scoring.fail_run(store, planned_id, reason="never sown")
    with pytest.raises(RuleRefusedError, match="still has 1 open run"):
        climate.retire_protocol(store, protocol_id)
    cancelled = climate_scoring.cancel_run(
        store, planned_id, reason="bench space withdrawn", finished_date="2026-05-03"
    )
    assert cancelled.status == "cancelled"
    assert cancelled.outcome_reason == "bench space withdrawn"
    doomed_id = growing_run(store, protocol_id, accession_id, "RUN-F")
    score_pair(store, doomed_id, [(40.0, 70.0)])
    with pytest.raises(ValidationError, match="reason"):
        climate_scoring.fail_run(store, doomed_id, reason="")
    failed = climate_scoring.fail_run(
        store, doomed_id, reason="irrigation line burst", finished_date="2026-05-25"
    )
    assert failed.status == "failed"
    assert failed.tolerance_index is None
    with pytest.raises(RuleRefusedError, match="only while a run is running"):
        climate_scoring.record_score(
            store,
            doomed_id,
            replicate_no=2,
            trait="survival",
            score_value=10.0,
            scored_date="2026-05-26",
        )
    with pytest.raises(RuleRefusedError, match="scores are settled"):
        climate_scoring.discard_score(
            store, climate.list_scores(store, doomed_id)[0].id, reason="too late"
        )
    retired = climate.retire_protocol(store, protocol_id, reason="superseded by DRT-35")
    assert retired.status == "retired"
    assert retired.accepts_runs is False
    with pytest.raises(ConflictError, match="already retired"):
        climate.retire_protocol(store, protocol_id)
    with pytest.raises(RuleRefusedError, match="takes no new runs"):
        plan(store, protocol_id, accession_id, "RUN-LATE")


def seed_screened_collection(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    """Two accessions screened for drought; one of them twice, shakily."""
    protocol_id = make_protocol(store)
    accession_id = seeded_ids["accession"]
    other_id = second_accession(store, seeded_ids)
    scored_run(store, protocol_id, accession_id, "RUN-A1", [(80.0, 70.0), (90.0, 70.0)])
    scored_run(store, protocol_id, accession_id, "RUN-A2", [(50.0, 70.0), (60.0, 70.0)])
    scored_run(store, protocol_id, other_id, "RUN-B1", [(95.0, 70.0), (95.0, 70.0)])
    site_environment.record_profile(
        store,
        accession_id=accession_id,
        soil_type="saline",
        aridity_index=0.3,
        annual_rainfall_mm=400.0,
    )
    return {"protocol": protocol_id, "other": other_id}
