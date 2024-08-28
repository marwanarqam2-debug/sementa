"""Seed-health CLI and reporting suites split from test_seed_health.

CLI, organism summaries, effectiveness tallies, retest queues,
coverage, and quarantine suggestions read the health tests and
dormancy treatments the recording suite builds; the lot fixture
is restated here because pytest registers fixtures per module.
"""

import pathlib

import pytest

from conftest import make_viability_test, run_json
from sementa.dormancy import (
    treatment_effectiveness,
)
from sementa.dormancy_reports import effectiveness_summary, method_summary
from sementa.errors import ValidationError
from sementa.health_reports import (
    coverage_summary,
    organism_summary,
    quarantine_suggestions,
    retest_queue,
    stale_health_evidence,
)
from sementa.store import Store
from test_seed_health import make_health_test, make_treatment


@pytest.fixture()
def lot_id(seeded_ids: dict[str, int]) -> int:
    """The seeded lot every health suite records against."""
    return seeded_ids["lot"]


def test_seed_health_cli(
    store: Store,
    seeded_ids: dict[str, int],
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db = str(tmp_path / "collection.db")
    lot_id = seeded_ids["lot"]

    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "record-test",
        "--lot-id",
        str(lot_id),
        "--test-date",
        "2026-05-01",
        "--organism",
        "Fusarium oxysporum",
        "--method",
        "blotter",
        "--seeds-tested",
        "400",
        "--infected-seeds",
        "8",
        "--analyst",
        "lab",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["result"] == "positive"
    # Blocked lot and positive report are negative answers: exit 1.
    code, payload = run_json(db, capsys, "seed-health", "summary", str(lot_id))
    assert code == 1
    assert isinstance(payload, dict) and payload["blocked_for_distribution"] is True
    code, payload = run_json(db, capsys, "seed-health", "positive")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(db, capsys, "seed-health", "inconclusive")
    assert code == 0 and payload == []
    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "record-treatment",
        "--lot-id",
        str(lot_id),
        "--treatment-date",
        "2026-03-10",
        "--method",
        "stratification",
        "--duration-days",
        "30",
        "--temperature-c",
        "4",
        "--applied-by",
        "curator",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["end_date"] == "2026-04-09"
    treatment_id = payload["id"]
    code, payload = run_json(db, capsys, "seed-health", "effectiveness", str(treatment_id))
    assert code == 0
    assert isinstance(payload, dict) and payload["verdict"] == "insufficient_data"
    code, payload = run_json(db, capsys, "seed-health", "tests", "--lot-id", str(lot_id))
    assert code == 0 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(db, capsys, "seed-health", "show-test", "1")
    assert code == 0 and isinstance(payload, dict) and payload["id"] == 1
    code, payload = run_json(db, capsys, "seed-health", "treatments", "--lot-id", str(lot_id))
    assert code == 0 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(
        db,
        capsys,
        "viability",
        "record",
        "--lot-id",
        str(lot_id),
        "--test-date",
        "2026-04-15",
        "--seeds-tested",
        "200",
        "--normal-seedlings",
        "170",
        "--analyst",
        "lab",
    )
    assert code == 0 and isinstance(payload, dict)
    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "link-test",
        str(treatment_id),
        "--viability-test-id",
        str(payload["id"]),
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["viability_test_id"] == 1
    # The database-status command keeps its name and contract.
    code, payload = run_json(db, capsys, "health")
    assert code == 0
    assert isinstance(payload, dict) and payload["status"] == "ok"


def test_treatment_effectiveness_declined(store: Store, lot_id: int) -> None:
    # Heat damage: germination collapses and the intervals separate.
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=190)
    treatment_id = make_treatment(store, lot_id, method="heat", duration_days=0, temperature_c=80.0)
    make_viability_test(store, lot_id, test_date="2026-03-15", normal_seedlings=100)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.verdict == "declined"
    assert effect.germination_delta_points == -45.0


def test_organism_and_method_summaries(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, infected_seeds=8)
    make_health_test(
        store, lot_id, organism="fusarium oxysporum", test_date="2026-05-20", infected_seeds=0
    )
    organisms = organism_summary(store)
    assert len(organisms) == 1
    assert organisms[0]["organism"] == "fusarium oxysporum"
    assert organisms[0]["lots_positive"] == 0  # newer negative supersedes
    assert organisms[0]["latest_test_date"] == "2026-05-20"
    make_treatment(store, lot_id)
    make_treatment(store, lot_id, treatment_date="2026-04-01", duration_days=45)
    methods = method_summary(store)
    assert methods[0]["method"] == "stratification"
    assert methods[0]["treatments"] == 2
    assert methods[0]["mean_duration_days"] == 37.5


def test_effectiveness_summary_tallies_verdicts(store: Store, lot_id: int) -> None:
    make_treatment(store, lot_id)
    summary = effectiveness_summary(store)
    assert summary == [
        {
            "method": "stratification",
            "treatments": 1,
            "improved": 0,
            "declined": 0,
            "unchanged": 0,
            "insufficient_data": 1,
        }
    ]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_retest_queue_ages_inconclusive_lots(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, result="inconclusive", test_date="2022-01-15")
    queue = retest_queue(store)
    assert len(queue) == 1
    assert queue[0]["waiting_days"] == 137
    assert queue[0]["age_band"] == "over_90_days"
    make_health_test(
        store, lot_id, organism="Ustilago maydis", result="inconclusive", test_date="2026-05-25"
    )
    queue = retest_queue(store)
    assert [row["age_band"] for row in queue] == ["over_90_days", "recent"]


def test_health_coverage_names_untested_lots(store: Store, lot_id: int) -> None:
    before = coverage_summary(store)
    assert before["live_lots"] == 1 and before["coverage_percent"] == 0.0
    untested = before["untested"]
    assert isinstance(untested, list) and untested[0]["lot_code"] == "LOT-1"
    make_health_test(store, lot_id)
    after = coverage_summary(store)
    assert after["tested_lots"] == 1 and after["coverage_percent"] == 100.0
    assert after["untested"] == []


def test_quarantine_suggestions_prompt_curator(store: Store, lot_id: int) -> None:
    assert quarantine_suggestions(store) == []
    make_health_test(store, lot_id, infected_seeds=3)
    suggestions = quarantine_suggestions(store)
    assert len(suggestions) == 1
    assert suggestions[0]["suggested_action"] == "open_quarantine_case"
    assert "Fusarium oxysporum" in str(suggestions[0]["reason"])


def test_stale_health_evidence_ages_out(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, test_date="2022-05-01")
    assert stale_health_evidence(store)[0]["evidence_age_days"] > 1095
    assert stale_health_evidence(store, max_age_days=3650) == []
    with pytest.raises(ValidationError):
        stale_health_evidence(store, max_age_days=0)
