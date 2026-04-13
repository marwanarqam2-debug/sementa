"""Characterization guidance payloads and CLI guidance commands."""

import pytest

from conftest import run_json
from sementa import characterization_depth as depth
from sementa.errors import ValidationError
from sementa.store import Store

PHASES = (
    "planning_descriptor_set",
    "defining_traits",
    "scoring_observations",
    "linking_growouts",
    "quality_control",
    "accession_profiles",
    "trait_statistics",
    "core_coverage_review",
)


def test_guidance_payloads(store: Store) -> None:
    for phase in PHASES:
        payload = depth.checklist(store, phase)
        assert payload["phase"] == phase
        assert payload["step_count"] == 16
        steps = payload["steps"]
        assert isinstance(steps, list)
        assert [step["step"] for step in steps] == list(range(1, 17))
    with pytest.raises(ValidationError):
        depth.checklist(store, "panicking")
    terms = depth.glossary(store)["terms"]
    assert isinstance(terms, list)
    assert len(terms) == 60
    questions = depth.frequently_asked(store)["questions"]
    assert isinstance(questions, list)
    assert len(questions) == 18
    notes = depth.method_notes(store)
    assert notes["trait_types"] == ("quantitative", "qualitative")
    assert notes["sample_size_range"] == [1, 100000]
    readings = notes["notes"]
    assert isinstance(readings, list)
    assert len(readings) == 10


def test_cli_guidance_commands(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json(db, capsys, "characterization", "checklist", "defining_traits")
    assert code == 0
    assert isinstance(payload, dict)
    assert payload["step_count"] == 16
    for command in ("glossary", "faq", "methods"):
        code, payload = run_json(db, capsys, "characterization", command)
        assert code == 0
        assert payload
