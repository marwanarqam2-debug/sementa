"""Pest depth: briefings, quality, previews, guidance, and the CLI."""

import pytest

from conftest import run, run_json, run_ok
from sementa import pest, pest_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_pest import check, make_trap, make_treatment


def test_guidance_payloads(store: Store) -> None:
    phases = [
        "siting",
        "installing",
        "checking",
        "identifying",
        "escalating",
        "treating",
        "clearing",
        "reviewing",
    ]
    for phase in phases:
        payload = pest_depth.checklist(store, phase)
        assert payload["phase"] == phase and payload["step_count"] == 6
    with pytest.raises(ValidationError, match="phase"):
        pest_depth.checklist(store, "panicking")
    glossary = pest_depth.glossary(store)
    assert len(glossary["terms"]) == 18  # type: ignore[arg-type]
    faq = pest_depth.frequently_asked(store)
    assert len(faq["questions"]) == 8  # type: ignore[arg-type]


def test_store_briefing_readings(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    trap_id = make_trap(store, chamber_id)
    check(store, trap_id, catch_count=0, checked_date="2026-05-28")
    briefing = pest_depth.store_briefing(store)
    assert briefing["healthy"] is True
    assert "reading clear" in str(briefing["reading"])
    check(store, trap_id, catch_count=13, checked_date="2026-05-30")
    briefing = pest_depth.store_briefing(store)
    assert briefing["healthy"] is False
    assert "TRAP-1" in str(briefing["reading"])


def test_chamber_briefing(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    briefing = pest_depth.chamber_briefing(store, chamber_id)
    assert briefing["level"] == "unmonitored"
    assert "install or read traps" in str(briefing["next_actions"])
    trap_id = make_trap(store, chamber_id)
    check(store, trap_id, catch_count=12, checked_date="2026-05-30")
    briefing = pest_depth.chamber_briefing(store, chamber_id)
    assert briefing["level"] == "escalated"
    assert "plan a treatment" in str(briefing["next_actions"])


def test_trap_quality_deductions(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    neglected = make_trap(
        store,
        chamber_id,
        installed_date="2026-03-01",
        lure_expires_date="2026-05-01",
        notes="",
    )
    quality = pest_depth.trap_quality(store, neglected)
    assert quality["grade"] in ("needs_work", "audit_risk")
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "never read" in findings and "lure expired" in findings
    tended = make_trap(store, chamber_id, code="TRAP-2")
    check(store, tended, catch_count=0, checked_date="2026-05-28")
    assert pest_depth.trap_quality(store, tended)["score"] == 100.0
    pest.retire_trap(store, tended, reason="rotated out")
    assert pest_depth.trap_quality(store, tended)["score"] == 100.0


def test_pheromone_without_lure_expiry_costs(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"], lure_expires_date=None)
    check(store, trap_id, catch_count=0, checked_date="2026-05-28")
    quality = pest_depth.trap_quality(store, trap_id)
    assert quality["score"] == 80.0
    assert "no lure expiry" in " ".join(quality["findings"])  # type: ignore[arg-type]


def test_chamber_and_portfolio_quality(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    blind = pest_depth.chamber_quality(store, chamber_id)
    assert blind["score"] == 55.0
    assert "unexamined" in " ".join(blind["findings"])  # type: ignore[arg-type]
    weak = make_trap(store, chamber_id, installed_date="2026-03-01", lure_expires_date="2026-05-01")
    strong = make_trap(store, chamber_id, code="TRAP-2")
    check(store, strong, catch_count=0, checked_date="2026-05-28")
    portfolio = pest_depth.portfolio_quality(store)
    assert [row["trap_code"] for row in portfolio] == ["TRAP-1", "TRAP-2"]
    assert portfolio[0]["score"] < portfolio[1]["score"]
    assert pest.get_trap(store, weak).is_active


def test_treatment_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    preview = pest_depth.treatment_preview(store, chamber_id=chamber_id, treatment_type="freezing")
    assert preview["would_overlap"] is False and preview["blockers"] == []
    gassed = pest_depth.treatment_preview(store, chamber_id=chamber_id, treatment_type="fumigation")
    assert "named operator" in str(gassed["blockers"])
    treatment_id = make_treatment(store, chamber_id, planned_date="2026-05-25")
    pest.start_treatment(store, treatment_id, started_date="2026-05-26")
    preview = pest_depth.treatment_preview(store, chamber_id=chamber_id, treatment_type="cleaning")
    assert preview["would_overlap"] is True
    assert preview["running_treatment"] == "TRT-1"
    with pytest.raises(ValidationError, match="treatment_type"):
        pest_depth.treatment_preview(store, chamber_id=chamber_id, treatment_type="fire")


def test_check_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    calm = pest_depth.check_preview(store, trap_id, catch_count=2)
    assert calm["escalates"] is False and calm["level_after"] == "low"
    hot = pest_depth.check_preview(store, trap_id, catch_count=10)
    assert hot["escalates"] is True and hot["level_after"] == "escalated"
    retiring = pest_depth.check_preview(store, trap_id, catch_count=0, action="retire_trap")
    assert retiring["trap_status_after"] == "retired"
    assert "reason" in str(retiring["blockers"])
    pest.retire_trap(store, trap_id, reason="done")
    closed = pest_depth.check_preview(store, trap_id, catch_count=0)
    assert "only active traps" in str(closed["blockers"])


def test_method_notes(store: Store) -> None:
    notes = pest_depth.method_notes(store)
    assert notes["escalation_catch"] == 10
    assert notes["check_interval_days"] == 30
    assert notes["lure_warning_days"] == 14
    assert len(notes["notes"]) == 20  # type: ignore[arg-type]


def seed_chamber_cli(db: str) -> None:
    run_ok(
        db,
        "chamber",
        "add",
        "--code",
        "BASE-1",
        "--name",
        "Base vault",
        "--type",
        "base",
        "--temperature-c",
        "-18",
        "--relative-humidity",
        "15",
        "--capacity-lots",
        "100",
    )


def test_pest_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_chamber_cli(db)
    run_ok(
        db,
        "pest",
        "trap-install",
        "--code",
        "TRAP-1",
        "--chamber-id",
        "1",
        "--trap-type",
        "pheromone",
        "--target-pest",
        "Sitophilus oryzae",
        "--position-label",
        "door left",
        "--installed-date",
        "2026-05-01",
        "--lure-expires-date",
        "2026-08-01",
    )
    code, payload = run_json(
        db,
        capsys,
        "pest",
        "check",
        "1",
        "--checker",
        "storekeeper",
        "--catch-count",
        "12",
        "--checked-date",
        "2026-05-30",
        "--species-identified",
        "Sitophilus oryzae",
        "--action",
        "escalate",
    )
    assert code == 0 and payload["escalates"] is True  # type: ignore[index]
    assert run(db, "pest", "escalated") == 1
    assert run(db, "pest", "dashboard") == 1
    run_ok(
        db,
        "pest",
        "treatment-plan",
        "--code",
        "TRT-1",
        "--chamber-id",
        "1",
        "--treatment-type",
        "freezing",
        "--target-pest",
        "Sitophilus oryzae",
        "--planned-date",
        "2026-05-31",
        "--reason",
        "escalated catch",
    )
    run_ok(db, "pest", "treatment-start", "1", "--started-date", "2026-06-01")
    code, payload = run_json(db, capsys, "pest", "dashboard")
    assert code == 1
    assert payload["chambers_under_treatment"][0]["chamber_code"] == "BASE-1"  # type: ignore[index]
    run_ok(
        db,
        "pest",
        "treatment-complete",
        "1",
        "--completed-date",
        "2026-06-01",
        "--clearance-date",
        "2026-06-04",
    )
    code, payload = run_json(db, capsys, "pest", "history", "1")
    assert code == 0 and payload["clearance_pending_until"] == "2026-06-04"  # type: ignore[index]
    run_ok(
        db,
        "pest",
        "check",
        "1",
        "--checker",
        "storekeeper",
        "--catch-count",
        "0",
        "--checked-date",
        "2026-06-01",
    )
    assert run(db, "pest", "escalated") == 0
    assert run(db, "pest", "dashboard") == 0


def test_pest_cli_guidance_and_previews(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_chamber_cli(db)
    code, payload = run_json(db, capsys, "pest", "checklist", "treating")
    assert code == 0 and payload["step_count"] == 6  # type: ignore[index]
    assert run(db, "pest", "glossary") == 0
    assert run(db, "pest", "faq") == 0
    assert run(db, "pest", "methods") == 0
    code, payload = run_json(
        db,
        capsys,
        "pest",
        "preview-treatment",
        "--chamber-id",
        "1",
        "--treatment-type",
        "anoxia",
    )
    assert code == 0 and payload["would_overlap"] is False  # type: ignore[index]
    assert "named operator" in str(payload["blockers"])  # type: ignore[index]
    assert run(db, "pest", "risk") == 0
    assert run(db, "pest", "briefing") == 0
    assert run(db, "pest", "overdue") == 0


def test_pest_cli_refusals(db: str) -> None:
    seed_chamber_cli(db)
    assert (
        run(
            db,
            "pest",
            "treatment-plan",
            "--code",
            "TRT-1",
            "--chamber-id",
            "1",
            "--treatment-type",
            "fumigation",
            "--target-pest",
            "moths",
            "--planned-date",
            "2026-06-05",
            "--reason",
            "catch rising",
        )
        != 0
    )
    run_ok(
        db,
        "pest",
        "trap-install",
        "--code",
        "TRAP-1",
        "--chamber-id",
        "1",
        "--trap-type",
        "sticky",
        "--target-pest",
        "moths",
        "--position-label",
        "shelf end",
        "--installed-date",
        "2026-05-01",
    )
    assert run(db, "pest", "trap-retire", "1", "--reason", "") != 0
    run_ok(db, "pest", "trap-retire", "1", "--reason", "card spent")
    assert (
        run(
            db,
            "pest",
            "check",
            "1",
            "--checker",
            "storekeeper",
            "--catch-count",
            "0",
        )
        != 0
    )
