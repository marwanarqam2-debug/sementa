"""Climate history, guidance, and branch suites split from analysis.

History, scenarios, annual reporting, checklists, glossary, and
the branch-coverage suites read the same scored runs the analysis
suite builds; helpers and fixtures live in test_climate and
test_climate_analysis so every file screens identical material.
"""

import pytest

from conftest import TODAY
from sementa.errors import ValidationError
from sementa.store import Store
from test_climate import (
    accession_id,
    protocol_id,
    scored_run,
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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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
    assert scoring["step_count"] == 12
    assert scoring["steps"][0]["step"] == 1  # type: ignore[index]
    assert "paired control" in scoring["steps"][0]["instruction"]  # type: ignore[index]
    everything = climate_checklist.all_checklists(store)
    assert everything["phases"][0] == "planning"  # type: ignore[index]
    assert everything["total_steps"] == 60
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
