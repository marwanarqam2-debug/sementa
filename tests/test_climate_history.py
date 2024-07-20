"""Climate history, guidance, and branch suites split from analysis.

History, scenarios, annual reporting, checklists, glossary, and
the branch-coverage suites read the same scored runs the analysis
suite builds; helpers and fixtures live in test_climate and
test_climate_analysis so every file screens identical material.
"""

import pytest

from conftest import TODAY
from sementa import climate, climate_analysis, climate_scoring, site_environment
from sementa.errors import ValidationError
from sementa.store import Store
from test_climate import (
    accession_id,
    growing_run,
    make_protocol,
    make_salinity_protocol,
    plan,
    protocol_id,
    score_one,
    scored_run,
    second_accession,
)

__all__ = ["accession_id", "protocol_id"]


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
    assert scoring["step_count"] == 11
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
    assert len(terms) == 18


def test_climate_faq(store: Store) -> None:
    from sementa import climate_checklist

    questions = climate_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 12  # type: ignore[arg-type]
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
    from sementa import climate_export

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
    from sementa import climate_annual, climate_briefing, climate_planning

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
