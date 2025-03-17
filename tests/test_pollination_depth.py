"""Pollination reports, depth, guidance, and the CLI group end to end."""

import datetime

import pytest

from conftest import run, run_json, run_ok, seed_cli_accession
from sementa import pollination, pollination_analysis, pollination_depth, pollination_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_pollination import (
    make_active_assignment,
    make_active_colony,
    make_assignment,
    make_colony,
    make_installed,
)


def june_assignment(store: Store, colony_id: int, accession_id: int) -> int:
    """Active assignment flowering through late June."""
    return make_active_assignment(
        store,
        colony_id,
        accession_id,
        flowering_start="2026-05-25",
        flowering_end="2026-06-20",
    )


def cli_assign(code: str, start: str, end: str) -> tuple[str, ...]:
    """CLI assign arguments for the seeded colony and accession."""
    return (
        "pollination",
        "assign",
        "--code",
        code,
        "--colony-id",
        "1",
        "--accession-id",
        "1",
        "--crop-name",
        "Brassica oleracea",
        "--cage-code",
        "CAGE-3",
        "--flowering-start",
        start,
        "--flowering-end",
        end,
    )


def cli_complete(command: str = "complete") -> tuple[str, ...]:
    """CLI completion arguments recording ninety visits at 66.5 percent."""
    return (
        "pollination",
        command,
        "2",
        "--visits-observed",
        "90",
        "--seed-set-percent",
        "66.5",
    )


def seed_season(store: Store, accession_id: int) -> dict[str, int]:
    """Two colonies working, one completion overdue, one seed set counted."""
    bees = make_active_colony(store)  # COL-1 bumble_bee strong
    overdue = make_active_assignment(
        store,
        bees,
        accession_id,
        code="ASN-OLD",
        flowering_start="2026-05-01",
        flowering_end="2026-05-20",
        activate_on=datetime.date(2026, 5, 10),
    )
    flies = make_active_colony(
        store, code="COL-2", species="hoverfly", strength="weak", location="CAGE-9"
    )
    counted = make_active_assignment(
        store,
        flies,
        accession_id,
        code="ASN-DONE",
        cage_code="CAGE-9",
        crop_name="Daucus carota",
        flowering_start="2026-05-10",
        flowering_end="2026-05-28",
        activate_on=datetime.date(2026, 5, 15),
    )
    pollination.complete_assignment(store, counted, visits_observed=120, seed_set_percent=64.0)
    return {"bees": bees, "flies": flies, "overdue": overdue, "counted": counted}


def test_census_grid_shape_stable(store: Store) -> None:
    make_active_colony(store)
    make_colony(store, code="COL-2", species="honey_bee")
    census = pollination_reports.colony_census(store)
    species = {row["species"]: row for row in census["species"]}  # type: ignore[union-attr]
    assert species["bumble_bee"]["active"] == 1
    assert species["honey_bee"]["ordered"] == 1
    assert species["blowfly"]["total"] == 0  # grid shape never changes
    assert census["by_status"] == {
        "ordered": 1,
        "installed": 0,
        "active": 1,
        "removed": 0,
        "dead": 0,
    }
    strengths = census["installed_or_active_by_strength"]
    assert strengths == {"weak": 0, "moderate": 0, "strong": 1}  # type: ignore[comparison-overlap]


def test_ending_soon_and_overdue(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_season(store, seeded_ids["accession"])
    overdue = pollination_reports.overdue_assignments(store)
    assert [row["code"] for row in overdue] == ["ASN-OLD"]
    assert overdue[0]["days_overdue"] == 12  # ended 05-20, today 06-01
    assert overdue[0]["colony_code"] == "COL-1"
    soon_colony = make_installed(store, code="COL-3", species="mason_bee")
    make_assignment(
        store,
        soon_colony,
        seeded_ids["accession"],
        code="ASN-SOON",
        flowering_start="2026-05-28",
        flowering_end="2026-06-05",
    )
    soon = pollination_reports.ending_soon(store)
    assert [row["code"] for row in soon] == ["ASN-SOON"]
    assert soon[0]["days_to_flowering_end"] == 4
    assert pollination_reports.ending_soon(store, within_days=3) == []
    with pytest.raises(ValidationError, match="within_days"):
        pollination_reports.ending_soon(store, within_days=-1)
    assert ids["overdue"] != ids["counted"]


def test_missed_is_not_overdue(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_installed(store)
    make_assignment(
        store,
        colony_id,
        seeded_ids["accession"],
        flowering_start="2026-05-01",
        flowering_end="2026-05-20",
    )  # planned, never activated
    assert pollination_reports.overdue_assignments(store) == []
    missed = pollination_reports.missed_assignments(store)
    assert [row["code"] for row in missed] == ["ASN-1"]


def test_seed_set_by_species_and_crop(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_season(store, seeded_ids["accession"])
    by_species = {row["species"]: row for row in pollination_reports.seed_set_by_species(store)}
    assert by_species["hoverfly"]["completed"] == 1
    assert by_species["hoverfly"]["average_seed_set_percent"] == 64.0
    assert by_species["hoverfly"]["average_visits_observed"] == 120.0
    assert by_species["bumble_bee"]["completed"] == 0
    assert by_species["bumble_bee"]["average_seed_set_percent"] is None
    by_crop = {row["crop_name"]: row for row in pollination_reports.seed_set_by_crop(store)}
    assert by_crop["Daucus carota"]["average_seed_set_percent"] == 64.0
    assert by_crop["Brassica oleracea"]["completed"] == 0


def test_seed_set_low_counted(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store)
    assignment_id = make_active_assignment(store, colony_id, seeded_ids["accession"])
    pollination.complete_assignment(store, assignment_id, visits_observed=3, seed_set_percent=12.0)
    row = pollination_reports.seed_set_by_species(store)[1]  # bumble_bee
    assert row["low_seed_set"] == 1 and row["lowest_seed_set_percent"] == 12.0
    summary = pollination_reports.assignment_summary(store, assignment_id)
    assert summary["low_seed_set"] is True
    assert summary["accession_number"] == "ACC-0001"


def test_workload_heaviest_first_idle_included(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_season(store, seeded_ids["accession"])
    make_colony(store, code="COL-IDLE", species="honey_bee")
    workload = pollination_reports.colony_workload(store)
    assert workload[0]["colony_code"] == "COL-1"  # overdue completion leads
    assert workload[0]["overdue_completions"] == 1
    idle = next(row for row in workload if row["colony_code"] == "COL-IDLE")
    assert idle["assignments"] == 0 and idle["next_flowering_end"] is None
    flies = next(row for row in workload if row["colony_code"] == "COL-2")
    assert flies["average_seed_set_percent"] == 64.0 and flies["completed"] == 1


def test_summaries_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_season(store, seeded_ids["accession"])
    summary = pollination_reports.assignment_summary(store, ids["overdue"])
    assert summary["overdue_completion"] is True
    assert summary["days_to_flowering_end"] == -12
    colony = pollination_reports.colony_summary(store, ids["bees"])
    assert colony["open_assignments"] == 1 and colony["overdue_completions"] == 1
    dashboard = pollination_reports.pollination_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "past flowering" in attention and "weak" in attention
    assert dashboard["colonies_by_status"] == {"active": 2}
    assert dashboard["assignments_by_status"] == {"active": 1, "completed": 1}


def test_dashboard_healthy_when_current(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store)
    assignment_id = june_assignment(store, colony_id, seeded_ids["accession"])
    pollination.complete_assignment(store, assignment_id, visits_observed=80, seed_set_percent=71.0)
    dashboard = pollination_reports.pollination_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_dashboard_names_stranded(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = make_active_colony(store)
    make_active_assignment(store, colony_id, seeded_ids["accession"])
    pollination.mark_colony_dead(store, colony_id, reason="spray drift")
    dashboard = pollination_reports.pollination_dashboard(store)
    stranded = dashboard["stranded_assignments"]
    assert len(stranded) == 1  # type: ignore[arg-type]
    assert "removed or dead" in " ".join(dashboard["attention"])  # type: ignore[arg-type]


def test_briefings(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_season(store, seeded_ids["accession"])
    briefing = pollination_depth.briefing(store)
    assert briefing["overdue_completions"] == 1
    assert "past flowering" in str(briefing["reading"])
    colony_reading = pollination_depth.colony_briefing(store, ids["bees"])
    assert "overdue" in str(colony_reading["reading"])
    ordered = make_colony(store, code="COL-9", species="blowfly")
    planned = pollination_depth.colony_briefing(store, ordered)
    assert "not yet installed" in str(planned["reading"])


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
