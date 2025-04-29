"""Pollination quality cases."""

import datetime

import pytest

from conftest import run, run_json, run_ok, seed_cli_accession
from sementa import pollination, pollination_analysis, pollination_depth, pollination_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_pollination import (
    make_active_assignment,
    make_active_colony,
)
from test_pollination_depth import cli_assign, cli_complete, june_assignment, seed_season


def test_quality_and_portfolio(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_season(store, seeded_ids["accession"])
    bees = pollination_depth.colony_quality(store, ids["bees"])
    assert bees["score"] == 88.0  # 100 - 12 overdue completion
    flies = pollination_depth.colony_quality(store, ids["flies"])
    # weak 25 + active idle 10; seed set was fine, notes present.
    assert flies["score"] == 65.0
    portfolio = pollination_depth.portfolio_quality(store)
    assert portfolio[0]["colony_code"] == "COL-2"  # worst first
    pollination.remove_colony(store, ids["flies"], reason="season over")
    codes = [row["colony_code"] for row in pollination_depth.portfolio_quality(store)]
    assert "COL-2" not in codes  # terminal colonies leave the roster


def test_quality_unlocated_and_low_seed_set(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store, location="", notes="")
    assignment_id = make_active_assignment(store, colony_id, seeded_ids["accession"])
    pollination.complete_assignment(store, assignment_id, visits_observed=2, seed_set_percent=9.0)
    quality = pollination_depth.colony_quality(store, colony_id)
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "no location" in findings and "low seed-set" in findings
    assert quality["grade"] in ("needs_work", "audit_risk", "minor_cleanup")


def test_previews(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_season(store, seeded_ids["accession"])
    clash = pollination_depth.assign_preview(
        store,
        ids["bees"],
        flowering_start="2026-05-15",
        flowering_end="2026-06-15",
    )
    assert clash["ready"] is False
    assert clash["overlapping_assignments"] == ["ASN-OLD"]
    free = pollination_depth.assign_preview(
        store, ids["bees"], flowering_start="2026-07-01", flowering_end="2026-07-15"
    )
    assert free["ready"] is True and free["blockers"] == []
    backwards = pollination_depth.assign_preview(
        store, ids["bees"], flowering_start="2026-07-15", flowering_end="2026-07-01"
    )
    assert backwards["ready"] is False
    missing = pollination_depth.complete_preview(store, ids["overdue"])
    assert missing["ready"] is False and len(missing["blockers"]) == 2  # type: ignore[arg-type]
    ready = pollination_depth.complete_preview(
        store, ids["overdue"], visits_observed=55, seed_set_percent=48.0
    )
    assert ready["ready"] is True and ready["days_past_flowering_end"] == 12
    done = pollination_depth.complete_preview(
        store, ids["counted"], visits_observed=1, seed_set_percent=1.0
    )
    assert done["ready"] is False  # already completed


def test_guidance_and_methods(store: Store) -> None:
    checklist = pollination_depth.checklist(store, "flowering")
    assert checklist["step_count"] == 30
    for phase in ("ordering", "installation", "assignment", "completion", "review"):
        assert pollination_depth.checklist(store, phase)["step_count"] == 30
    with pytest.raises(ValidationError, match="phase"):
        pollination_depth.checklist(store, "lunch")
    terms = pollination_depth.glossary(store)["terms"]
    assert len(terms) == 341  # type: ignore[arg-type]
    questions = pollination_depth.frequently_asked(store)["questions"]
    assert len(questions) == 16  # type: ignore[arg-type]
    methods = pollination_depth.method_notes(store)
    assert methods["ending_soon_days"] == 7
    assert methods["low_seed_set_percent"] == 30.0


def test_pollination_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok(
        db,
        "pollination",
        "order",
        "--code",
        "COL-1",
        "--species",
        "bumble_bee",
        "--supplier",
        "Hive & Co",
        "--strength",
        "strong",
        "--location",
        "CAGE-3",
    )
    run_ok(db, *cli_assign("ASN-1", "2026-05-01", "2026-05-20"))
    assert run(db, "pollination", "assignment-activate", "1") == 1  # still ordered
    run_ok(db, "pollination", "install", "1", "--installed-date", "2026-04-28")
    run_ok(db, "pollination", "colony-activate", "1")
    # Activation after flowering end refuses; preview says why first.
    code, payload = run_json(
        db,
        capsys,
        "pollination",
        "preview-assign",
        "1",
        "--flowering-start",
        "2026-05-10",
        "--flowering-end",
        "2026-05-25",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert run(db, "pollination", "assignment-activate", "1") == 1  # too late
    assert run(db, "pollination", "missed") == 1
    run_ok(db, "pollination", "cancel", "1", "--reason", "flowering missed")
    run_ok(db, *cli_assign("ASN-2", "2026-05-25", "2026-06-10"))
    run_ok(db, "pollination", "assignment-activate", "2")
    assert run(db, "pollination", "ending-soon", "--within-days", "14") == 1
    code, payload = run_json(db, capsys, *cli_complete("preview-complete"))
    assert code == 0 and payload["ready"] is True  # type: ignore[index]
    run_ok(db, *cli_complete())
    assert run(db, "pollination", "overdue") == 0
    assert run(db, "pollination", "dashboard") == 0
    code, payload = run_json(db, capsys, "pollination", "colony-list", "--status", "active")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "pollination", "checklist", "flowering")
    assert code == 0 and payload["phase"] == "flowering"  # type: ignore[index]


def test_pollination_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("pollination", "glossary"),
        ("pollination", "faq"),
        ("pollination", "methods"),
        ("pollination", "colonies"),
        ("pollination", "seed-set-species"),
        ("pollination", "seed-set-crop"),
        ("pollination", "workload"),
        ("pollination", "briefing"),
        ("pollination", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "pollination", "dashboard") == 0  # empty season is healthy
    assert run(db, "pollination", "overdue") == 0
    assert run(db, "pollination", "ending-soon") == 0
    code, payload = run_json(db, capsys, "pollination", "assignment-list")
    assert code == 0 and payload == []


def test_briefing_reading_priorities(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store, strength="weak")
    june_assignment(store, colony_id, seeded_ids["accession"])
    briefing = pollination_depth.briefing(store)
    assert "weak" in str(briefing["reading"])
    pollination.mark_colony_dead(store, colony_id, reason="queen failure")
    stranded = pollination_depth.briefing(store)
    assert "removed or dead" in str(stranded["reading"])  # stranded outranks weak


def test_workload_counts_reconcile(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_season(store, seeded_ids["accession"])
    workload = pollination_reports.colony_workload(store)
    total = sum(int(str(row["assignments"])) for row in workload)
    assert total == len(pollination.list_assignments(store, limit=10000)) == 2
    later = pollination_reports.overdue_assignments(store, today=datetime.date(2026, 7, 1))
    assert later[0]["days_overdue"] == 42


def test_analysis_readings(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_season(store, seeded_ids["accession"])
    horizon = pollination_analysis.flowering_horizon(store)
    assert horizon[0]["period"] == "overdue"
    trend = pollination_analysis.seed_set_trend(store)
    assert [row["year"] for row in trend] == [2026]
    assert trend[0]["completed"] == 1
    species = pollination_analysis.species_performance(store)
    assert species[0]["average_seed_set_percent"] is not None
    load = pollination_analysis.colony_load(store)
    assert load[0]["overdue_assignments"] == 1
    assert any(row["idle"] is True for row in load)  # counted colony rests
