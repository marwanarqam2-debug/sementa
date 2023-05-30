"""Climate screening: protocols, runs, scores, tolerance, reports."""

import pytest

from conftest import TODAY, make_accession, run_json_line, run_line, run_ok_line, seed_cli_accession
from sementa import (
    climate,
    climate_analysis,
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


def test_ranking_coverage_and_repeatability(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_screened_collection(store, seeded_ids)
    ranking = climate_reports.tolerance_ranking(store, "drought")
    assert [(row["rank"], row["accession_number"]) for row in ranking] == [
        (1, "ACC-0002"),
        (2, "ACC-0001"),
    ]
    assert ranking[0]["mean_tolerance_index"] == 125.0
    assert ranking[1]["scored_runs"] == 2
    assert ranking[1]["mean_tolerance_index"] == 100.0
    assert ranking[1]["best_tolerance_index"] == 115.0
    assert climate_reports.tolerance_ranking(store, "frost") == []
    with pytest.raises(ValidationError, match="stress_type"):
        climate_reports.tolerance_ranking(store, "hail")
    coverage = climate_reports.screening_coverage(store)
    by_stress = {  # type: ignore[union-attr]
        row["stress_type"]: row for row in coverage["by_stress"]
    }
    assert coverage["active_accessions"] == 2
    assert by_stress["drought"]["coverage_percent"] == 100.0
    assert by_stress["heat"]["screened_accessions"] == 0
    repeatability = climate_reports.repeatability(store, stress_type="drought")
    assert len(repeatability) == 1
    row = repeatability[0]
    assert row["accession_number"] == "ACC-0001"
    assert row["index_spread"] == 30.0
    assert row["repeatable"] is False
    history = climate_reports.accession_screening(store, seeded_ids["accession"])
    assert history["scored_runs"] == 2
    assert history["stresses_screened"] == ["drought"]
    assert history["best_tolerance_by_stress"] == {"drought": 115.0}


def test_gaps_overdue_incomplete_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    seeded = seed_screened_collection(store, seeded_ids)
    gaps = climate_reports.coverage_gaps(store)
    # The saline, arid origin argues for salinity and drought;
    # drought is screened, salinity is the named blind spot.
    assert [(row["accession_number"], row["stress_type"]) for row in gaps] == [
        ("ACC-0001", "salinity")
    ]
    assert climate_reports.coverage_gaps(store, stress_type="drought") == []
    stale_id = plan(store, seeded["protocol"], seeded["other"], "RUN-STALE")
    climate.start_run(store, stale_id, started_date="2026-04-01")
    climate_scoring.record_score(
        store,
        stale_id,
        replicate_no=1,
        trait="survival",
        score_value=60.0,
        scored_date="2026-04-20",
    )
    overdue = climate_reports.overdue_runs(store, today=TODAY)
    assert [(row["run_code"], row["days_overdue"]) for row in overdue] == [("RUN-STALE", 24)]
    incomplete = climate_reports.incomplete_runs(store)
    assert len(incomplete) == 1
    assert incomplete[0]["replicates_missing"] == 1
    assert incomplete[0]["scores_without_control"] == 1
    usage = climate_reports.protocol_usage(store)
    assert usage[0]["protocol_code"] == "DRT-40"
    assert usage[0]["scored"] == 3
    assert usage[0]["running"] == 1
    assert usage[0]["accessions_scored"] == 2
    dashboard = climate_reports.climate_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["runs"] == 4
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "scoring window" in attention
    assert "never screened" in attention
    assert "no control value" in attention
    assert "unrepeatable" in attention


def test_empty_dashboard_is_healthy(store: Store) -> None:
    dashboard = climate_reports.climate_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is True
    assert dashboard["coverage"]["by_stress"][0]["coverage_percent"] is None  # type: ignore[index]
    assert climate_reports.coverage_gaps(store) == []
    assert climate_reports.repeatability(store) == []


def test_climate_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55"
        " --intensity-unit percent --replicates-expected 2 --duration-days 30",
    )
    assert code == 0
    assert payload["status"] == "active"  # type: ignore[index]
    run_ok_line(
        db,
        "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
        " --planned-date 2022-05-01 --operator bench-2",
    )
    assert (
        run_line(
            db,
            "climate score 1 --replicate-no 1 --trait survival"
            " --score-value 80 --control-value 70 --scored-date 2022-05-20",
        )
        == 1
    )
    assert run_line(db, "climate start 1 --started-date 2022-05-02") == 0
    for replicate, value in ((1, 80), (2, 90)):
        assert (
            run_line(
                db,
                f"climate score 1 --replicate-no {replicate} --trait survival"
                f" --score-value {value} --control-value 70 --scored-date 2022-05-20",
            )
            == 0
        )
    code, payload = run_json_line(db, capsys, "climate complete 1 --finished-date 2022-05-21")
    assert code == 0
    assert payload["tolerance_index"] == 115.0  # type: ignore[index]
    assert payload["tolerance_band"] == "tolerant"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate ranking drought")
    assert code == 0
    assert payload[0]["accession_number"] == "ACC-0001"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate show 1")
    assert payload["replicates_covered"] == [1, 2]  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate coverage")
    assert payload["by_stress"][0]["coverage_percent"] == 100.0  # type: ignore[index]
    assert run_line(db, "climate gaps") == 0
    assert run_line(db, "climate dashboard") == 0
    code, payload = run_json_line(db, capsys, "climate runs --status scored")
    assert [row["code"] for row in payload] == ["RUN-1"]  # type: ignore[union-attr]


def test_climate_cli_refusals(db: str) -> None:
    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "climate protocol-add --code DRT-X --name Drought --stress-type drought"
            " --intensity-value 10 --intensity-min 25 --intensity-max 55",
        )
        == 2
    )
    run_ok_line(
        db,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55",
    )
    assert (
        run_line(
            db,
            "climate plan --code RUN-1 --protocol-id 1 --accession-id 99"
            " --planned-date 2022-05-01",
        )
        == 1
    )
    assert run_line(db, "climate show 99") == 1
    assert (
        run_line(
            db,
            "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
            " --planned-date 2022-05-01 --applied-intensity 90",
        )
        == 2
    )


def test_dose_response_slope_and_crossing(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    for code, intensity, pairs in (
        ("RUN-LOW", 25.0, [(95.0, 70.0), (95.0, 70.0)]),
        ("RUN-MID", 40.0, [(80.0, 70.0), (80.0, 70.0)]),
        ("RUN-HIGH", 55.0, [(65.0, 70.0), (65.0, 70.0)]),
    ):
        run_id = growing_run(store, protocol_id, accession_id, code, applied_intensity=intensity)
        score_pair(store, run_id, pairs)
        finish(store, run_id)
    response = climate_analysis.dose_response(store, accession_id, "drought")
    assert response["fitted"] is True
    assert response["scored_runs"] == 3
    assert float(str(response["slope_per_unit"])) == -1.0
    assert response["sensitive_crossing_intensity"] == 60.0
    assert response["crossing_within_fitted_range"] is False
    assert "extrapolation" in str(response["interpretation"])
    single = climate_analysis.dose_response(store, accession_id, "frost")
    assert single["fitted"] is False
    assert "two intensities" in str(single["reason"])


def test_accession_climate_profile_and_discrimination(
    store: Store, seeded_ids: dict[str, int], accession_id: int
) -> None:
    drought_id = make_protocol(store)
    salinity_id = make_salinity_protocol(store)
    scored_run(store, drought_id, accession_id, "RUN-D", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, salinity_id, accession_id, "RUN-S", [(50.0, 70.0), (50.0, 70.0)])
    profile = climate_analysis.accession_climate_profile(store, accession_id)
    assert profile["stresses_screened"] == 2
    assert profile["stresses_tolerant"] == 1
    assert profile["stresses_sensitive"] == 1
    assert profile["weakest_stress"] == "salinity"
    assert profile["classification"] == "stress_specific"
    other_id = second_accession(store, seeded_ids)
    empty = climate_analysis.accession_climate_profile(store, other_id)
    assert empty["classification"] == "unscreened"
    assert empty["weakest_stress"] is None
    discrimination = climate_analysis.protocol_discrimination(store)
    assert {row["protocol_code"] for row in discrimination} == {"DRT-40", "SAL-8"}
    assert all(row["accessions_screened"] == 1 for row in discrimination)


def test_trait_contributions(store: Store, seeded_ids: dict[str, int], protocol_id: int) -> None:
    run_id = growing_run(store, protocol_id, seeded_ids["accession"])
    score_pair(store, run_id, [(90.0, 70.0), (90.0, 70.0)], trait="survival")
    score_pair(store, run_id, [(50.0, 70.0), (50.0, 70.0)], trait="biomass")
    finish(store, run_id)
    contributions = climate_analysis.trait_contributions(store, run_id)
    assert contributions["strongest_trait"] == "survival"
    assert contributions["weakest_trait"] == "biomass"
    assert contributions["trait_spread"] == 40.0
    by_trait = {row["trait"]: row for row in contributions["traits"]}  # type: ignore[union-attr]
    assert by_trait["survival"]["mean_contribution"] == 120.0
    assert by_trait["biomass"]["band"] == "sensitive"


def test_screening_priorities_and_breadth(
    store: Store, seeded_ids: dict[str, int], accession_id: int
) -> None:
    drought_id = make_protocol(store)
    salinity_id = make_salinity_protocol(store)
    scored_run(store, drought_id, accession_id, "RUN-D1", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, drought_id, accession_id, "RUN-D2", [(50.0, 70.0), (50.0, 70.0)])
    scored_run(store, salinity_id, accession_id, "RUN-S1", [(90.0, 70.0), (90.0, 70.0)])
    priorities = climate_analysis.screening_priorities(store)
    kinds = [row["kind"] for row in priorities]
    assert "unrepeatable_result" in kinds
    unrepeatable = next(row for row in priorities if row["kind"] == "unrepeatable_result")
    assert unrepeatable["stress_type"] == "drought"
    assert "decides which number" in str(unrepeatable["reason"])
    board = climate_analysis.stress_breadth_leaderboard(store)
    assert len(board) == 1
    assert board[0]["accession_number"] == "ACC-0001"
    assert board[0]["stresses_screened"] == 2
    assert board[0]["weakest_stress"] == "drought"
    assert climate_analysis.stress_breadth_leaderboard(store, minimum_stresses=3) == []


def test_target_environment_match(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    for code, intensity, value in (
        ("RUN-LOW", 25.0, 95.0),
        ("RUN-HIGH", 55.0, 65.0),
    ):
        run_id = growing_run(store, protocol_id, accession_id, code, applied_intensity=intensity)
        score_pair(store, run_id, [(value, 70.0), (value, 70.0)])
        finish(store, run_id)
    other_id = second_accession(store, seeded_ids)
    scored_run(store, protocol_id, other_id, "RUN-OTHER", [(90.0, 70.0), (90.0, 70.0)])
    matches = climate_analysis.target_environment_match(store, "drought", 40.0)
    assert len(matches) == 2
    by_number = {row["accession_number"]: row for row in matches}
    fitted = by_number["ACC-0001"]
    assert fitted["evidence"] == "dose_response"
    assert fitted["predicted_tolerance_index"] == 110.0
    assert fitted["predicted_band"] == "tolerant"
    assert fitted["extrapolation"] is False
    single = by_number["ACC-0002"]
    assert single["evidence"] == "single_intensity_mean"
    assert single["predicted_tolerance_index"] == 120.0
    far = climate_analysis.target_environment_match(store, "drought", 80.0)
    far_fitted = next(row for row in far if row["accession_number"] == "ACC-0001")
    assert far_fitted["extrapolation"] is True
    assert far_fitted["predicted_band"] == "sensitive"


def test_climate_briefings(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_briefing

    card = climate_briefing.protocol_card(store, protocol_id)
    assert card.startswith("PROTOCOL DRT-40 -- Drought at 40 percent field capacity")
    assert "Stress drought at 40 percent field capacity" in card
    assert "higher scores are healthier" in card
    assert "Tolerance bands: 110+ tolerant" in card
    run_id = scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    briefing = climate_briefing.run_briefing(store, run_id)
    assert "RUN RUN-1 -- drought screening of ACC-0001" in briefing
    assert "Tolerance index 115 (tolerant)" in briefing
    assert "survival: contribution 115" in briefing
    summary = climate_briefing.accession_briefing(store, accession_id)
    assert "ACCESSION ACC-0001 -- climate screening summary" in summary
    assert "drought: mean index 115 (tolerant" in summary
    assert "salinity: never screened" in summary
    other_id = second_accession(store, seeded_ids)
    empty = climate_briefing.accession_briefing(store, other_id)
    assert "No climate evidence yet" in empty


def test_climate_analogues_and_inference(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_analogue

    neighbour_id = second_accession(store, seeded_ids)
    far_id = make_accession(
        store, seeded_ids["taxon"], None, number="ACC-0003", acquisition_source="exchange"
    )
    for target, rainfall, aridity, max_temp in (
        (accession_id, 420.0, 0.32, 36.0),
        (neighbour_id, 450.0, 0.35, 35.0),
        (far_id, 2400.0, 1.40, 24.0),
    ):
        site_environment.record_profile(
            store,
            accession_id=target,
            annual_rainfall_mm=rainfall,
            aridity_index=aridity,
            max_temp_c=max_temp,
            soil_type="sand",
        )
    analogues = climate_analogue.climate_analogues(store, accession_id)
    assert analogues["profiled"] is True
    rows = analogues["analogues"]
    assert rows[0]["accession_number"] == "ACC-0002"  # type: ignore[index]
    assert rows[0]["similarity"] == "close"  # type: ignore[index]
    assert rows[-1]["accession_number"] == "ACC-0003"  # type: ignore[index]
    scored_run(store, protocol_id, neighbour_id, "RUN-N", [(90.0, 70.0), (90.0, 70.0)])
    inferred = climate_analogue.inferred_tolerance(store, accession_id, "drought")
    assert inferred["basis"] == "analogue_inference"
    assert inferred["inferred_tolerance_index"] == 120.0
    assert inferred["contributing_accessions"] == ["ACC-0002"]
    direct = climate_analogue.inferred_tolerance(store, neighbour_id, "drought")
    assert direct["basis"] == "direct_evidence"
    missing = climate_analogue.inferred_tolerance(store, accession_id, "frost")
    assert missing["basis"] == "no_evidence"


def test_bench_calendar_and_capacity(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_planning

    plan(store, protocol_id, accession_id, "RUN-PLAN", planned_date="2026-06-01")
    growing_run(store, protocol_id, second_accession(store, seeded_ids), "RUN-GROW")
    calendar = climate_planning.bench_calendar(store, weeks=6, today=TODAY)
    assert len(calendar) == 6
    assert calendar[0]["week_start"] == "2026-06-01"
    assert calendar[0]["replicate_plots"] == 4
    assert sorted(calendar[0]["runs_active"]) == ["RUN-GROW", "RUN-PLAN"]  # type: ignore[arg-type]
    assert calendar[0]["stresses"] == ["drought"]
    check = climate_planning.capacity_check(store, bench_capacity=3, today=TODAY)
    assert check["verdict"] == "over_capacity"
    assert check["peak_demand"] == 4
    assert check["overloaded_weeks"][0]["excess_plots"] == 1  # type: ignore[index]
    roomy = climate_planning.capacity_check(store, bench_capacity=40, today=TODAY)
    assert roomy["verdict"] == "within_capacity"
    assert roomy["utilisation_at_peak_percent"] == 10.0
    season = climate_planning.season_summary(store, today=TODAY)
    assert season["total_runs"] == 2
    assert season["total_scored"] == 0
    advice = climate_planning.sowing_recommendations(store, bench_capacity=3, today=TODAY)
    assert advice[0].startswith("Delay sowing")


def test_climate_exports(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_export

    run_id = scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    runs_csv = climate_export.scored_runs_csv(store)
    header, row = runs_csv.strip().splitlines()
    assert header.startswith("accession_number,stress_type,protocol_code")
    assert "ACC-0001,drought,DRT-40,RUN-1" in row
    assert ",115.0,tolerant," in row
    assert climate_export.scored_runs_csv(store, stress_type="frost").count("\n") == 1
    summary_csv = climate_export.accession_summary_csv(store)
    summary_header, summary_row = summary_csv.strip().splitlines()
    assert "drought_index" in summary_header
    assert summary_row.startswith("ACC-0001,115.0,")
    certificate = climate_export.screening_certificate(store, run_id)
    assert certificate.startswith("CLIMATE SCREENING CERTIFICATE")
    assert "tolerance index 115 (tolerant)" in certificate
    assert "100 is parity with the paired control" in certificate


def test_climate_methods_and_guidance(store: Store) -> None:
    from sementa import climate_methods

    notes = climate_methods.method_notes(store)
    assert notes["bands"]["tolerant_at_or_above"] == 110.0  # type: ignore[index]
    assert "parity" in notes["tolerance_index"]["definition"]  # type: ignore[index]
    assert notes["stresses"][0] == "drought"  # type: ignore[index]
    guidance = climate_methods.stress_guidance(store, "salinity")
    assert "electrical conductivity" in str(guidance["impose"])
    assert "salt accumulation" in str(guidance["pitfall"])
    with pytest.raises(ValidationError, match="stress_type"):
        climate_methods.stress_guidance(store, "hail")


def test_evidence_quality_grades(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_quality

    missing = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert missing["grade"] == "no_evidence"
    scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    single = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert single["scored_runs"] == 1
    assert single["grade"] in {"thin", "adequate"}
    assert any("repeatability untested" in reason for reason in single["reasons"])  # type: ignore[union-attr]
    scored_run(store, protocol_id, accession_id, "RUN-2", [(88.0, 70.0), (82.0, 70.0)])
    scored_run(store, protocol_id, accession_id, "RUN-3", [(86.0, 70.0), (84.0, 70.0)])
    strong = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert strong["grade"] == "strong"
    assert float(str(strong["score"])) >= 80.0
    assert climate_quality.weak_evidence_claims(store, today=TODAY) == []


def test_climate_analysis_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55"
        " --replicates-expected 2 --duration-days 30",
    )
    run_ok_line(
        db,
        "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
        " --planned-date 2022-05-01 --operator bench-2",
    )
    run_ok_line(db, "climate start 1 --started-date 2022-05-02")
    run_ok_line(
        db,
        "climate score 1 --replicate-no 1 --trait survival"
        " --score-value 90 --control-value 70 --scored-date 2022-05-20",
    )
    run_ok_line(
        db,
        "climate score 1 --replicate-no 2 --trait survival"
        " --score-value 80 --control-value 70 --scored-date 2022-05-20",
    )
    run_ok_line(db, "climate complete 1 --finished-date 2022-05-21")
    code, payload = run_json_line(db, capsys, "climate profile 1")
    assert payload["classification"] == "moderate"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate dose-response 1 drought")
    assert payload["fitted"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate target-match drought 40")
    assert payload[0]["predicted_tolerance_index"] == 115.0  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate evidence 1 drought")
    assert payload["scored_runs"] == 1  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate methods")
    assert payload["bands"]["tolerant_at_or_above"] == 110.0  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate guidance heat")
    assert "humidity" in str(payload["pitfall"])  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate season")
    assert payload["total_scored"] == 1  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate certificate 1")
    assert "CLIMATE SCREENING CERTIFICATE" in str(payload)
    code, payload = run_json_line(db, capsys, "climate analogues 1")
    assert payload["profiled"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate inferred 1 drought")
    assert payload["basis"] == "direct_evidence"  # type: ignore[index]


def test_climate_history(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_history

    scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    timeline = climate_history.accession_timeline(store, accession_id)
    assert [event["event"] for event in timeline] == ["planned", "sown", "scored"]
    assert "tolerance index 115" in str(timeline[-1]["detail"])
    history = climate_history.collection_history(store)
    assert history["total_runs"] == 1
    assert history["first_scored_by_stress"]["drought"] == "2026-05-21"  # type: ignore[index]
    assert "salinity" in history["stresses_never_scored"]  # type: ignore[operator]
    lifecycle = climate_history.protocol_lifecycle(store, protocol_id)
    assert lifecycle["mean_tolerance_index"] == 115.0
    assert lifecycle["failure_share_percent"] == 0.0
    narrative = climate_history.history_narrative(store, today=TODAY)
    assert "drought screening began" in narrative
    assert "salinity has never produced a scored run" in narrative


def test_climate_scenarios(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_scenarios

    empty = climate_scenarios.named_scenario(store, "hotter_drier")
    assert empty["verdict"] == "exposed"
    assert set(empty["exposed_legs"]) == {"drought", "heat"}  # type: ignore[arg-type]
    scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    custom = climate_scenarios.scenario_readiness(store, {"drought": 40.0})
    assert custom["legs"][0]["predicted_tolerant"] == 1  # type: ignore[index]
    assert custom["accessions_bearing_all_legs"] == 1
    assert custom["verdict"] == "thin"
    board = climate_scenarios.all_scenarios(store)
    assert len(board) == 5
    assert board[0]["verdict"] == "exposed"
    with pytest.raises(ValidationError, match="scenario"):
        climate_scenarios.named_scenario(store, "ice_age")
    with pytest.raises(ValidationError, match="at least one"):
        climate_scenarios.scenario_readiness(store, {})


def test_climate_annual_report(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_annual

    scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    report = climate_annual.annual_report(store, 2022, today=TODAY)
    assert report.startswith("CLIMATE SCREENING ANNUAL REPORT 2022")
    assert "Runs scored off in 2022: 1." in report
    assert "drought: 1 scored run(s); best index 115 by run RUN-1." in report
    assert "salinity: no scored run this year." in report
    assert "Tolerant results this year: 1." in report
    empty = climate_annual.annual_report(store, 2020, today=TODAY)
    assert "No run reached a tolerance index this year." in empty


def test_climate_checklists(store: Store) -> None:
    from sementa import climate_checklist

    scoring = climate_checklist.checklist(store, "scoring")
    assert scoring["step_count"] == 8
    assert scoring["steps"][0]["step"] == 1  # type: ignore[index]
    assert "paired control" in scoring["steps"][0]["instruction"]  # type: ignore[index]
    everything = climate_checklist.all_checklists(store)
    assert everything["phases"][0] == "planning"  # type: ignore[index]
    assert everything["total_steps"] == 40
    with pytest.raises(ValidationError, match="phase"):
        climate_checklist.checklist(store, "harvesting")


def test_trait_guidance(store: Store) -> None:
    from sementa import climate_checklist

    guidance = climate_checklist.trait_guidance(store, "leaf_damage")
    assert len(guidance["instructions"]) == 3  # type: ignore[arg-type]
    assert any("damage scale" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="trait"):
        climate_checklist.trait_guidance(store, "taste")


def test_environment_guidance(store: Store) -> None:
    from sementa import climate_checklist

    guidance = climate_checklist.environment_guidance(store, "field")
    assert any("weather noise" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="environment"):
        climate_checklist.environment_guidance(store, "moon")


def test_failure_mode_guidance(store: Store) -> None:
    from sementa import climate_checklist

    guidance = climate_checklist.failure_mode_guidance(store, "label_swap")
    assert any("never guessed" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="mode"):
        climate_checklist.failure_mode_guidance(store, "act_of_god")


def test_climate_glossary(store: Store) -> None:
    from sementa import climate_checklist

    terms = {row["term"]: row["meaning"] for row in climate_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "Parity-100" in terms["tolerance_index"]
    assert len(terms) == 12


def test_climate_faq(store: Store) -> None:
    from sementa import climate_checklist

    questions = climate_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 6  # type: ignore[arg-type]
    assert "parity" in questions[0]["question"]  # type: ignore[index]


def test_checklist_content_spot_checks(store: Store) -> None:
    from sementa import climate_checklist

    planning = climate_checklist.checklist(store, "planning")["steps"]
    assert "intensity bounds" in planning[0]["instruction"]  # type: ignore[index]
    assert "control accession before sowing" in planning[1]["instruction"]  # type: ignore[index]
    sowing = climate_checklist.checklist(store, "sowing")["steps"]
    assert "interleaved" in sowing[1]["instruction"]  # type: ignore[index]
    completion = climate_checklist.checklist(store, "completion")["steps"]
    assert "control-paired" in completion[0]["instruction"]  # type: ignore[index]
    interpretation = climate_checklist.checklist(store, "interpretation")["steps"]
    assert "percentage survival" in interpretation[1]["instruction"]  # type: ignore[index]
    chamber = climate_checklist.environment_guidance(store, "growth_chamber")
    assert any("shelf gradients" in line for line in chamber["instructions"])  # type: ignore[union-attr]
    drought_faq = climate_checklist.frequently_asked(store)["questions"]
    assert "provenance" in drought_faq[4]["answer"]  # type: ignore[index]


def test_more_guidance_content(store: Store) -> None:
    from sementa import climate_checklist

    heat = climate_checklist.environment_guidance(store, "greenhouse")
    assert any("vent settings" in line for line in heat["instructions"])  # type: ignore[union-attr]
    roots = climate_checklist.trait_guidance(store, "root_length")
    assert any("destructive sampling" in line for line in roots["instructions"])  # type: ignore[union-attr]
    pests = climate_checklist.failure_mode_guidance(store, "pest_outbreak")
    assert any("not the imposed stress" in line for line in pests["instructions"])  # type: ignore[union-attr]


def test_guidance_store_argument_consistency(store: Store) -> None:
    from sementa import climate_checklist, climate_methods

    assert climate_methods.method_notes(store)["stresses"][0] == "drought"  # type: ignore[index]
    assert climate_checklist.glossary(store)["terms"]  # type: ignore[truthy-bool]
    assert climate_checklist.all_checklists(store)["total_steps"] == 40
    assert climate_checklist.frequently_asked(store)["questions"]  # type: ignore[truthy-bool]


def test_briefing_branches(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_briefing

    planned_id = plan(
        store,
        protocol_id,
        accession_id,
        "RUN-PLAN",
        lot_id=seeded_ids["lot"],
        control_accession_id=second_accession(store, seeded_ids),
        notes="watch the edge rows",
    )
    planned = climate_briefing.run_briefing(store, planned_id)
    assert "not yet sown" in planned
    assert "Sown from lot id" in planned
    assert "Named control accession ACC-0002" in planned
    assert "Planned only" in planned
    assert "watch the edge rows" in planned
    climate.start_run(store, planned_id, started_date="2026-05-02")
    running = climate_briefing.run_briefing(store, planned_id)
    assert "Still running" in running
    climate_scoring.fail_run(store, planned_id, reason="chamber failure")
    failed = climate_briefing.run_briefing(store, planned_id)
    assert "Closed without an index: chamber failure" in failed
    retired_id = make_protocol(store, "OLD-1", notes="superseded treatment")
    climate.retire_protocol(store, retired_id, reason="replaced")
    card = climate_briefing.protocol_card(store, retired_id)
    assert "retired protocols take no new runs" in card
    assert "Curator notes: superseded treatment" in card


def test_annual_and_planning_branches(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_annual, climate_planning

    idle = climate_planning.capacity_check(store, bench_capacity=10, today=TODAY)
    assert idle["verdict"] == "benches_idle"
    advice = climate_planning.sowing_recommendations(store, bench_capacity=10, today=TODAY)
    assert "Benches are idle" in advice[0]
    doomed_id = growing_run(store, protocol_id, accession_id, "RUN-DOOM")
    climate_scoring.fail_run(store, doomed_id, reason="flooded bench", finished_date="2026-05-21")
    stale_id = plan(store, protocol_id, accession_id, "RUN-STALE")
    climate.start_run(store, stale_id, started_date="2026-03-01")
    season = climate_planning.season_summary(store, today=TODAY)
    assert season["overdue_run_codes"] == ["RUN-STALE"]
    advice = climate_planning.sowing_recommendations(store, bench_capacity=10, today=TODAY)
    assert any("overdue runs first" in line for line in advice)
    report = climate_annual.annual_report(store, 2022, today=TODAY)
    assert "Failure RUN-DOOM: flooded bench" in report
    assert "Carried into next year" in report or "No coverage gaps" in report


def test_quality_recency_and_weak_claims(store: Store, protocol_id: int, accession_id: int) -> None:
    import datetime

    from sementa import climate_quality

    scored_run(store, protocol_id, accession_id, "RUN-OLD", [(90.0, 70.0), (80.0, 70.0)])
    for years, fragment in ((2, "ageing"), (4, "stale"), (7, "historical")):
        later = TODAY + datetime.timedelta(days=365 * years)
        quality = climate_quality.evidence_quality(store, accession_id, "drought", today=later)
        assert any(fragment in reason for reason in quality["reasons"])  # type: ignore[union-attr]
    weak = climate_quality.weak_evidence_claims(
        store, today=TODAY + datetime.timedelta(days=365 * 7)
    )
    assert weak and weak[0]["accession_number"] == "ACC-0001"


def test_analysis_and_export_branches(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_analysis, climate_export

    scored_run(store, protocol_id, accession_id, "RUN-A", [(90.0, 70.0), (80.0, 70.0)])
    scored_run(store, protocol_id, accession_id, "RUN-B", [(88.0, 70.0), (82.0, 70.0)])
    flat = climate_analysis.dose_response(store, accession_id, "drought")
    assert flat["fitted"] is False
    assert "one intensity" in str(flat["reason"])
    planned_id = plan(store, protocol_id, accession_id, "RUN-PLAN")
    certificate = climate_export.screening_certificate(store, planned_id)
    assert "no index; run status is planned" in certificate
    sensitive_id = second_accession(store, seeded_ids)
    salinity_id = make_salinity_protocol(store)
    scored_run(store, salinity_id, sensitive_id, "RUN-S", [(40.0, 70.0), (40.0, 70.0)])
    profile = climate_analysis.accession_climate_profile(store, sensitive_id)
    assert profile["classification"] == "sensitive_where_screened"


def test_broadly_tolerant_and_priorities(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_analysis, climate_annual, climate_briefing, climate_planning

    salinity_id = make_salinity_protocol(store)
    heat_id = make_protocol(
        store,
        "HEAT-4",
        stress_type="heat",
        intensity_value=4.0,
        intensity_min=2.0,
        intensity_max=6.0,
    )
    scored_run(store, protocol_id, accession_id, "RUN-D", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, salinity_id, accession_id, "RUN-S", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, heat_id, accession_id, "RUN-H", [(90.0, 70.0), (90.0, 70.0)])
    profile = climate_analysis.accession_climate_profile(store, accession_id)
    assert profile["classification"] == "broadly_tolerant"
    summary = climate_briefing.accession_briefing(store, accession_id)
    assert "Donor candidate where breadth matters" in summary
    site_environment.record_profile(
        store,
        accession_id=accession_id,
        soil_type="saline",
        aridity_index=0.31,
        annual_rainfall_mm=410.0,
        max_temp_c=36.0,
        frost_days=40,
    )
    priorities = climate_analysis.screening_priorities(store)
    assert any(row["kind"] == "coverage_gap" for row in priorities)
    assert "Origin argues for frost screening" in climate_briefing.accession_briefing(
        store, accession_id
    )
    report = climate_annual.annual_report(store, 2022, today=TODAY)
    assert "Breadth leader ACC-0001" in report
    assert "Carried into next year" in report
    plan(store, protocol_id, accession_id, "RUN-NEXT", planned_date="2026-06-01")
    advice = climate_planning.sowing_recommendations(store, bench_capacity=100, today=TODAY)
    assert advice[0].startswith("Capacity holds")
    assert any(line.startswith("Prioritise ACC-0001") for line in advice)
    unpaired_id = growing_run(store, protocol_id, accession_id, "RUN-U")
    score_one(store, unpaired_id, 1, 90.0)
    traits = climate_analysis.trait_contributions(store, unpaired_id)
    assert traits["traits"] == []
