"""Irrigation reports, depth, guidance, and the CLI group end to end."""

import datetime

import pytest

from conftest import run, run_json, run_ok
from sementa import irrigation, irrigation_analysis, irrigation_depth, irrigation_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_irrigation import (
    make_leak,
    make_pair,
    make_reading,
    make_run,
    make_running,
    make_schedule,
    make_tank,
    make_zone,
)


def seed_trouble(store: Store) -> dict[str, int]:
    """One dry zone, one low tank, one serious leak, water owed."""
    zone_id, tank_id = make_pair(store)
    schedule_id = make_schedule(store, zone_id, tank_id)
    irrigation.activate_schedule(store, schedule_id)
    done = make_running(store, zone_id, tank_id, schedule_id=schedule_id)
    irrigation.complete_run(store, done, actual_volume_litres=100.0)
    make_reading(store, zone_id, moisture_percent=12.0)  # dry, 8 under band
    leak_id = make_leak(store, zone_id=zone_id, tank_id=tank_id)
    overdue = make_run(store, zone_id, tank_id, code="RUN-OLD", run_date="2026-05-29")
    low_tank = make_tank(
        store,
        code="TANK-LOW",
        name="Rainwater butt",
        source_kind="rainwater",
        capacity_litres=500.0,
        level_litres=50.0,
    )
    return {
        "zone": zone_id,
        "tank": tank_id,
        "schedule": schedule_id,
        "leak": leak_id,
        "overdue": overdue,
        "low_tank": low_tank,
    }


def test_census_grid_shape_stable(store: Store) -> None:
    make_pair(store)
    make_zone(store, code="ZONE-2", name="Orchard block", site_kind="orchard")
    irrigation.pause_zone(store, 2, reason="fallow")
    census = irrigation_reports.zone_census(store)
    kinds = {row["site_kind"]: row for row in census["site_kinds"]}  # type: ignore[union-attr]
    assert kinds["regeneration"]["active"] == 1
    assert kinds["orchard"]["paused"] == 1
    assert kinds["glasshouse"]["total"] == 0  # grid shape never changes
    assert census["by_status"] == {"active": 1, "paused": 1, "retired": 0}


def test_dry_wet_and_stale_are_distinct(store: Store) -> None:
    ids = seed_trouble(store)
    dry = irrigation_reports.dry_zones(store)
    assert [row["zone_code"] for row in dry] == ["ZONE-1"]
    assert dry[0]["deviation_percent"] == 8.0
    assert dry[0]["latest_moisture_percent"] == 12.0
    wet_zone = make_zone(store, code="ZONE-2", name="Nursery bench", site_kind="nursery")
    make_reading(store, wet_zone, code="MST-2", moisture_percent=44.0)
    assert [row["zone_code"] for row in irrigation_reports.wet_zones(store)] == ["ZONE-2"]
    # A fresh dry reading is not stale; an unread zone is.
    assert irrigation_reports.stale_readings(store) == []
    unread = make_zone(store, code="ZONE-3", name="Field plot", site_kind="field")
    stale = irrigation_reports.stale_readings(store)
    assert [row["zone_code"] for row in stale] == ["ZONE-3"]
    assert stale[0]["flag"] == "unmeasured"
    later = irrigation_reports.stale_readings(store, today=datetime.date(2026, 6, 20))
    assert {row["zone_code"] for row in later} == {"ZONE-1", "ZONE-2", "ZONE-3"}
    with pytest.raises(ValidationError, match="within_days"):
        irrigation_reports.stale_readings(store, within_days=-1)
    assert ids["zone"] != unread


def test_low_tanks_and_levels(store: Store) -> None:
    seed_trouble(store)
    low = irrigation_reports.low_tanks(store)
    assert [row["tank_code"] for row in low] == ["TANK-LOW"]
    assert low[0]["level_percent"] == 10.0
    levels = irrigation_reports.tank_levels(store)
    assert levels[0]["tank_code"] == "TANK-LOW"  # emptiest share first
    header = next(row for row in levels if row["tank_code"] == "TANK-1")
    assert header["level_litres"] == 700.0  # 800 less the completed draw
    assert header["open_leaks"] == 1 and header["open_runs"] == 1
    # A maintenance tank is supposed to be empty; it leaves the queue.
    irrigation.tank_maintenance(store, 2, reason="cleaning")
    assert irrigation_reports.low_tanks(store) == []


def test_leak_queue_worst_first(store: Store) -> None:
    ids = seed_trouble(store)
    make_leak(
        store,
        code="LEAK-2",
        zone_id=ids["zone"],
        severity="critical",
        reported_date="2026-05-31",
        location="main riser",
    )
    make_leak(
        store,
        code="LEAK-3",
        tank_id=ids["tank"],
        severity="low",
        reported_date="2026-05-20",
        location="tank outlet",
    )
    queue = irrigation_reports.leak_queue(store)
    assert [row["leak_code"] for row in queue] == ["LEAK-2", "LEAK-1", "LEAK-3"]
    assert queue[1]["age_days"] == 2 and queue[1]["has_repair_note"] is False
    assert queue[2]["stale"] is True
    irrigation.repair_leak(store, ids["leak"], repair_note="joint replaced")
    queue = irrigation_reports.leak_queue(store)
    repaired = next(row for row in queue if row["leak_code"] == "LEAK-1")
    assert repaired["status"] == "repaired"  # still queued until closed
    irrigation.close_leak(store, ids["leak"])
    codes = [row["leak_code"] for row in irrigation_reports.leak_queue(store)]
    assert "LEAK-1" not in codes


def test_overdue_missed_and_ending_soon(store: Store) -> None:
    ids = seed_trouble(store)
    overdue = irrigation_reports.overdue_runs(store)
    assert [row["run_code"] for row in overdue] == ["RUN-OLD"]
    assert overdue[0]["days_overdue"] == 3  # due 05-29, today 06-01
    missed_zone = make_zone(store, code="ZONE-2", name="Orchard", site_kind="orchard")
    make_schedule(
        store,
        missed_zone,
        ids["tank"],
        code="SCH-OLD",
        start_date="2026-05-01",
        end_date="2026-05-20",
    )
    missed = irrigation_reports.missed_schedules(store)
    assert [row["schedule_code"] for row in missed] == ["SCH-OLD"]
    soon = irrigation_reports.ending_soon(store, within_days=14)
    assert [row["schedule_code"] for row in soon] == ["SCH-1"]
    assert soon[0]["days_to_end"] == 9
    assert irrigation_reports.ending_soon(store) == []  # default window is 7


def test_water_use_counts_deliveries_only(store: Store) -> None:
    ids = seed_trouble(store)
    by_zone = irrigation_reports.water_use_by_zone(store)
    row = by_zone[0]
    assert row["zone_code"] == "ZONE-1"
    assert row["completed_runs"] == 1 and row["actual_litres"] == 100.0
    assert row["litres_per_m2"] == 0.83
    by_method = {item["method"]: item for item in irrigation_reports.water_use_by_method(store)}
    assert by_method["drip"]["actual_litres"] == 100.0
    assert by_method["mist"]["completed_runs"] == 0  # every method named
    assert by_method["unscheduled"]["actual_litres"] == 0.0
    summary = irrigation_reports.tank_summary(store, ids["tank"])
    assert summary["promised_litres"] == 100.0  # the overdue run still promises
    assert summary["actual_litres"] == 100.0


def test_zone_summary_and_dashboard(store: Store) -> None:
    ids = seed_trouble(store)
    summary = irrigation_reports.zone_summary(store, ids["zone"])
    standing = summary["standing"]
    assert standing["flag"] == "dry"  # type: ignore[index]
    assert summary["open_leaks"] == 1
    assert summary["out_of_range_readings"] == 1
    dashboard = irrigation_reports.irrigation_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "read dry" in attention and "low-water" in attention
    assert "leak" in attention and "past their date" in attention
    assert dashboard["zones_by_status"] == {"active": 1}


def test_dashboard_healthy_when_current(store: Store) -> None:
    zone_id, tank_id = make_pair(store)
    schedule_id = make_schedule(
        store, zone_id, tank_id, start_date="2026-05-25", end_date="2026-06-20"
    )
    irrigation.activate_schedule(store, schedule_id)
    make_reading(store, zone_id, moisture_percent=25.0)
    dashboard = irrigation_reports.irrigation_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store) -> None:
    ids = seed_trouble(store)
    briefing = irrigation_depth.briefing(store)
    assert "leak" in str(briefing["reading"])  # serious leak outranks dry
    assert briefing["overdue_runs"] == 1
    zone_reading = irrigation_depth.zone_briefing(store, ids["zone"])
    assert "reading dry" in str(zone_reading["reading"])
    unread = make_zone(store, code="ZONE-9", name="Field plot", site_kind="field")
    assert "no moisture reading" in str(irrigation_depth.zone_briefing(store, unread)["reading"])
    irrigation.pause_zone(store, unread, reason="fallow")
    assert "paused" in str(irrigation_depth.zone_briefing(store, unread)["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_trouble(store)
    quality = irrigation_depth.zone_quality(store, ids["zone"])
    # dry 25 + serious leak 15 + overdue run 8; read recently,
    # located, noted, and promised a schedule.
    assert quality["score"] == 52.0
    assert quality["flag"] == "dry"
    unread = make_zone(store, code="ZONE-2", name="Field plot", site_kind="field")
    other = irrigation_depth.zone_quality(store, unread)
    assert other["score"] == 77.0  # unmeasured 15 + no open schedule 8
    portfolio = irrigation_depth.portfolio_quality(store)
    assert portfolio[0]["zone_code"] == "ZONE-1"  # worst first
    irrigation.retire_zone(store, ids["zone"], reason="built over")
    codes = [row["zone_code"] for row in irrigation_depth.portfolio_quality(store)]
    assert "ZONE-1" not in codes  # retired zones leave the roster


def test_previews_share_blockers(store: Store) -> None:
    ids = seed_trouble(store)
    clash = irrigation_depth.schedule_preview(
        store, ids["zone"], start_date="2026-06-10", end_date="2026-06-25"
    )
    assert clash["ready"] is False
    assert clash["overlapping_schedules"] == ["SCH-1"]  # endpoint touches
    free = irrigation_depth.schedule_preview(
        store, ids["zone"], start_date="2026-06-11", end_date="2026-06-25"
    )
    assert free["ready"] is True and free["blockers"] == []
    backwards = irrigation_depth.schedule_preview(
        store, ids["zone"], start_date="2026-06-25", end_date="2026-06-11"
    )
    assert backwards["ready"] is False
    too_much = irrigation_depth.run_preview(
        store, ids["zone"], tank_id=ids["tank"], volume_litres=2000.0
    )
    assert too_much["ready"] is False
    assert "capacity" in str(too_much["blockers"])
    enough = irrigation_depth.run_preview(
        store, ids["zone"], tank_id=ids["tank"], volume_litres=100.0
    )
    assert enough["ready"] is True and enough["level_litres"] == 700.0
    closing = irrigation_depth.close_leak_preview(store, ids["leak"])
    assert closing["ready"] is False and closing["has_repair_note"] is False
    with_note = irrigation_depth.close_leak_preview(
        store, ids["leak"], repair_note="joint replaced, pressure held"
    )
    assert with_note["ready"] is True
    running = make_running(
        store, ids["zone"], ids["tank"], code="RUN-2", planned_volume_litres=50.0
    )
    complete = irrigation_depth.complete_preview(store, running, actual_volume_litres=60.0)
    assert complete["ready"] is True and complete["level_after_litres"] == 640.0
    missing = irrigation_depth.complete_preview(store, running)
    assert missing["ready"] is False


def test_guidance_and_methods(store: Store) -> None:
    expected = {
        "planning": 78,
        "scheduling": 73,
        "watering": 79,
        "monitoring": 74,
        "leaks": 79,
        "review": 76,
    }
    for phase, steps in expected.items():
        assert irrigation_depth.checklist(store, phase)["step_count"] == steps
    with pytest.raises(ValidationError, match="phase"):
        irrigation_depth.checklist(store, "lunch")
    terms = irrigation_depth.glossary(store)["terms"]
    assert len(terms) == 360  # type: ignore[arg-type]
    questions = irrigation_depth.frequently_asked(store)["questions"]
    assert len(questions) == 56  # type: ignore[arg-type]
    methods = irrigation_depth.method_notes(store)
    assert methods["tank_low_percent"] == 20.0
    assert methods["moisture_stale_days"] == 7


def test_irrigation_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "irrigation",
        "zone-add",
        "--code",
        "ZONE-1",
        "--name",
        "Brassica plot",
        "--site-kind",
        "regeneration",
        "--area-m2",
        "120",
        "--target-moisture-min-percent",
        "20",
        "--target-moisture-max-percent",
        "35",
        "--location",
        "Plot R3",
    )
    run_ok(
        db,
        "irrigation",
        "tank-add",
        "--code",
        "TANK-1",
        "--name",
        "Header tank",
        "--capacity-litres",
        "1000",
        "--level-litres",
        "800",
    )
    run_ok(
        db,
        "irrigation",
        "schedule-add",
        "--code",
        "SCH-1",
        "--zone-id",
        "1",
        "--tank-id",
        "1",
        "--start-date",
        "2026-05-25",
        "--end-date",
        "2026-06-20",
        "--planned-volume-litres",
        "100",
    )
    # Overlapping window refuses, endpoint included; preview says why.
    code, payload = run_json(
        db,
        capsys,
        "irrigation",
        "preview-schedule",
        "1",
        "--start-date",
        "2026-06-20",
        "--end-date",
        "2026-07-01",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert (
        run(
            db,
            "irrigation",
            "schedule-add",
            "--code",
            "SCH-2",
            "--zone-id",
            "1",
            "--tank-id",
            "1",
            "--start-date",
            "2026-06-20",
            "--end-date",
            "2026-07-01",
            "--planned-volume-litres",
            "50",
        )
        == 1
    )
    run_ok(db, "irrigation", "schedule-activate", "1")
    # A draw past capacity refuses at planning, preview first.
    code, payload = run_json(
        db,
        capsys,
        "irrigation",
        "preview-run",
        "1",
        "--tank-id",
        "1",
        "--volume-litres",
        "2000",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    run_ok(
        db,
        "irrigation",
        "run-plan",
        "--code",
        "RUN-1",
        "--zone-id",
        "1",
        "--tank-id",
        "1",
        "--run-date",
        "2026-06-01",
        "--planned-volume-litres",
        "100",
        "--schedule-id",
        "1",
    )
    run_ok(db, "irrigation", "run-start", "1")
    run_ok(db, "irrigation", "run-complete", "1", "--actual-volume-litres", "90")
    run_ok(
        db,
        "irrigation",
        "moisture-record",
        "--code",
        "MST-1",
        "--zone-id",
        "1",
        "--moisture-percent",
        "12",
        "--reader",
        "sam",
        "--reading-date",
        "2026-06-01",
    )
    assert run(db, "irrigation", "dry-zones") == 1
    assert run(db, "irrigation", "dashboard") == 1
    run_ok(
        db,
        "irrigation",
        "leak-report",
        "--code",
        "LEAK-1",
        "--location",
        "third lateral",
        "--zone-id",
        "1",
        "--severity",
        "high",
    )
    assert run(db, "irrigation", "leak-queue") == 1
    assert run(db, "irrigation", "leak-close", "1") == 1  # no repair note
    run_ok(
        db,
        "irrigation",
        "leak-repair",
        "1",
        "--repair-note",
        "joint replaced, pressure held",
    )
    run_ok(db, "irrigation", "leak-close", "1")
    assert run(db, "irrigation", "leak-queue") == 0
    code, payload = run_json(db, capsys, "irrigation", "zone-list", "--status", "active")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "irrigation", "checklist", "watering")
    assert code == 0 and payload["phase"] == "watering"  # type: ignore[index]


def test_irrigation_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("irrigation", "glossary"),
        ("irrigation", "faq"),
        ("irrigation", "methods"),
        ("irrigation", "census"),
        ("irrigation", "briefing"),
        ("irrigation", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "irrigation", "dashboard") == 0  # empty register is healthy
    assert run(db, "irrigation", "dry-zones") == 0
    assert run(db, "irrigation", "low-tanks") == 0
    assert run(db, "irrigation", "overdue-runs") == 0
    code, payload = run_json(db, capsys, "irrigation", "run-list")
    assert code == 0 and payload == []


def test_analysis_readings(store: Store) -> None:
    seed_trouble(store)
    horizon = irrigation_analysis.schedule_horizon(store)
    assert horizon
    trend = irrigation_analysis.run_trend(store)
    assert trend[0]["completed"] == 1
    methods = irrigation_analysis.method_performance(store)
    assert methods
    burden = irrigation_analysis.leak_burden(store)
    assert burden and burden[0]["open"] == 1
    flags = irrigation_analysis.moisture_flags(store)
    assert flags and flags[0]["dry"] == 1
