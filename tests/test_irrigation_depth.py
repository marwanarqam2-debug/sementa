"""Irrigation reports, depth, guidance, and the CLI group end to end."""

import datetime

import pytest

from sementa import irrigation, irrigation_depth, irrigation_reports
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


def test_briefing_dry_only(store: Store) -> None:
    zone_id, _tank_id = make_pair(store)
    make_reading(store, zone_id, moisture_percent=12.0)  # 8 under the 20 floor
    briefing = irrigation_depth.briefing(store)
    assert briefing["as_of"] == "2026-06-01"
    assert briefing["reading"] == (
        "1 active zone(s) read dry below their band; water them or "
        "record why they wait, before wilting decides"
    )
    dry = briefing["dry_zones"]
    assert [row["zone_code"] for row in dry] == ["ZONE-1"]  # type: ignore[union-attr]
    assert dry[0]["latest_moisture_percent"] == 12.0  # type: ignore[index]
    assert dry[0]["deviation_percent"] == 8.0  # type: ignore[index]
    assert dry[0]["days_since_reading"] == 1  # type: ignore[index]
    assert briefing["low_tanks"] == []
    assert briefing["serious_leaks"] == []
    assert briefing["overdue_runs"] == 0
    assert briefing["stale_readings"] == 0  # read yesterday: dry, not stale


def test_briefing_low_tank_only(store: Store) -> None:
    zone_id = make_zone(store)
    make_tank(store, level_litres=150.0)  # 15 percent, under the 20 line
    make_reading(store, zone_id, moisture_percent=25.0)
    briefing = irrigation_depth.briefing(store)
    assert briefing["reading"] == (
        "1 active tank(s) sit at or below the low line; refill or "
        "ration now, while runs can still be promised honestly"
    )
    low = briefing["low_tanks"]
    assert [row["tank_code"] for row in low] == ["TANK-1"]  # type: ignore[union-attr]
    assert low[0]["level_litres"] == 150.0  # type: ignore[index]
    assert low[0]["capacity_litres"] == 1000.0  # type: ignore[index]
    assert low[0]["level_percent"] == 15.0  # type: ignore[index]
    assert briefing["dry_zones"] == []
    assert briefing["serious_leaks"] == []
    assert briefing["overdue_runs"] == 0
    assert briefing["stale_readings"] == 0


def test_briefing_overdue_run_only(store: Store) -> None:
    zone_id, tank_id = make_pair(store)
    make_reading(store, zone_id, moisture_percent=25.0)
    make_run(store, zone_id, tank_id, code="RUN-OLD", run_date="2026-05-29")
    briefing = irrigation_depth.briefing(store)
    assert briefing["reading"] == (
        "1 watering run(s) are past their date still open; "
        "deliver them or close them with reasons"
    )
    assert briefing["overdue_runs"] == 1
    assert briefing["dry_zones"] == []
    assert briefing["low_tanks"] == []
    assert briefing["serious_leaks"] == []
    assert briefing["stale_readings"] == 0
    overdue = irrigation_reports.overdue_runs(store)
    assert [row["run_code"] for row in overdue] == ["RUN-OLD"]
    assert overdue[0]["days_overdue"] == 3
    assert overdue[0]["planned_volume_litres"] == 100.0
    assert overdue[0]["status"] == "planned"


def test_briefing_stale_only(store: Store) -> None:
    zone_id, _tank_id = make_pair(store)
    briefing = irrigation_depth.briefing(store)
    assert briefing["reading"] == (
        "1 active zone(s) are unmeasured; probe them before assuming moist"
    )
    assert briefing["stale_readings"] == 1
    assert briefing["dry_zones"] == []
    assert briefing["low_tanks"] == []
    assert briefing["serious_leaks"] == []
    assert briefing["overdue_runs"] == 0
    # An in-band reading 12 days old joins the unread zone as stale,
    # never-read first; neither counts as dry.
    aged = make_zone(store, code="ZONE-2", name="Orchard block", site_kind="orchard")
    make_reading(store, aged, code="MST-2", moisture_percent=25.0, reading_date="2026-05-20")
    briefing = irrigation_depth.briefing(store)
    assert briefing["reading"] == (
        "2 active zone(s) are unmeasured; probe them before assuming moist"
    )
    assert briefing["stale_readings"] == 2
    assert briefing["dry_zones"] == []
    stale = irrigation_reports.stale_readings(store)
    assert [row["zone_code"] for row in stale] == ["ZONE-1", "ZONE-2"]
    assert stale[0]["days_since_reading"] is None
    assert stale[1]["days_since_reading"] == 12
    assert stale[1]["flag"] == "in_range"
    assert zone_id != aged


def test_zone_briefing_retired_names_open_leaks(store: Store) -> None:
    zone_id, _tank_id = make_pair(store)
    make_leak(store, zone_id=zone_id, severity="low")
    irrigation.retire_zone(store, zone_id, reason="plot built over")
    zone = irrigation_depth.zone_briefing(store, zone_id)
    assert zone["reading"] == "retired (plot built over); 1 open leak(s) still name it"
    assert zone["open_leaks"] == 1
    standing = zone["standing"]
    assert standing["status"] == "retired"  # type: ignore[index]
    assert standing["zone_code"] == "ZONE-1"  # type: ignore[index]
    assert zone["readings"] == 0


def test_zone_briefing_in_range_but_leak_open(store: Store) -> None:
    zone_id, _tank_id = make_pair(store)
    make_reading(store, zone_id, moisture_percent=25.0)
    make_leak(store, zone_id=zone_id, severity="low")
    zone = irrigation_depth.zone_briefing(store, zone_id)
    assert zone["reading"] == (
        "active regeneration zone, latest reading in_range, " "but 1 leak(s) still open against it"
    )
    assert zone["open_leaks"] == 1
    assert zone["out_of_range_readings"] == 0
    standing = zone["standing"]
    assert standing["flag"] == "in_range"  # type: ignore[index]
    assert standing["latest_moisture_percent"] == 25.0  # type: ignore[index]
    assert standing["days_since_reading"] == 1  # type: ignore[index]
    # A low leak alone does not lead the whole-position reading.
    briefing = irrigation_depth.briefing(store)
    assert briefing["serious_leaks"] == []
    assert briefing["reading"] == (
        "no zone dry, no tank low, no serious leak open; the water is current"
    )


def test_zone_briefing_current_in_range_and_wet(store: Store) -> None:
    zone_id, _tank_id = make_pair(store)
    make_reading(store, zone_id, moisture_percent=25.0)
    zone = irrigation_depth.zone_briefing(store, zone_id)
    assert zone["reading"] == (
        "active regeneration zone, latest reading in_range, " "no open leaks; the water is current"
    )
    assert zone["open_leaks"] == 0
    assert zone["readings"] == 1
    assert zone["out_of_range_readings"] == 0
    wet_id = make_zone(store, code="ZONE-2", name="Nursery bench", site_kind="nursery")
    make_reading(store, wet_id, code="MST-2", moisture_percent=44.0)  # 9 over the 35 ceiling
    wet = irrigation_depth.zone_briefing(store, wet_id)
    assert wet["reading"] == (
        "active nursery zone, latest reading wet, no open leaks; the water is current"
    )
    assert wet["open_leaks"] == 0
    assert wet["out_of_range_readings"] == 1
    standing = wet["standing"]
    assert standing["flag"] == "wet"  # type: ignore[index]
    assert standing["deviation_percent"] == 9.0  # type: ignore[index]
