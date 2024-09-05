"""Irrigation zones, tanks, schedules, runs, readings, leaks."""

import datetime

import pytest

from conftest import maker
from sementa import irrigation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_zone = maker(
    irrigation.create_zone,
    code="ZONE-1",
    name="Brassica cage plot",
    site_kind="regeneration",
    area_m2=120.0,
    target_moisture_min_percent=20.0,
    target_moisture_max_percent=35.0,
    location="Plot R3",
    notes="brassica regeneration, drip lines laid",
)

make_tank = maker(
    irrigation.create_tank,
    code="TANK-1",
    name="Header tank",
    source_kind="tank",
    capacity_litres=1000.0,
    level_litres=800.0,
    notes="dipped weekly",
)

make_schedule = maker(
    irrigation.create_schedule,
    "zone_id",
    "tank_id",
    code="SCH-1",
    start_date="2026-05-25",
    end_date="2026-06-10",
    planned_volume_litres=100.0,
    method="drip",
    interval_days=2,
)

make_run = maker(
    irrigation.plan_run,
    "zone_id",
    "tank_id",
    code="RUN-1",
    run_date="2026-06-01",
    planned_volume_litres=100.0,
    operator="sam",
)

make_reading = maker(
    irrigation.record_moisture,
    "zone_id",
    code="MST-1",
    moisture_percent=25.0,
    reader="sam",
    reading_date="2026-05-31",
)

make_leak = maker(
    irrigation.report_leak,
    code="LEAK-1",
    location="Plot R3, third lateral",
    severity="high",
    reported_date="2026-05-30",
    estimated_loss_litres=40.0,
)


def make_pair(store: Store) -> tuple[int, int]:
    """One active zone and one well-filled tank, ready to water."""
    return make_zone(store), make_tank(store)


def make_running(store: Store, zone_id: int, tank_id: int, **kw: object) -> int:
    run_id = make_run(store, zone_id, tank_id, **kw)
    irrigation.start_run(store, run_id)
    return run_id


def test_zone_create_pause_resume_retire(store: Store) -> None:
    zone_id = make_zone(store)
    zone = irrigation.get_zone_by_code(store, "ZONE-1")
    assert zone.status == "active" and zone.live
    assert zone.target_band_width == 15.0
    paused = irrigation.pause_zone(store, zone_id, reason="crop lifted")
    assert paused.status == "paused" and "paused: crop lifted" in paused.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        irrigation.pause_zone(store, zone_id, reason="again")
    resumed = irrigation.resume_zone(store, zone_id)
    assert resumed.status == "active" and resumed.status_reason == ""
    retired = irrigation.retire_zone(store, zone_id, reason="plot built over")
    assert retired.status == "retired" and not retired.live
    with pytest.raises(RuleRefusedError, match="cannot move"):
        irrigation.resume_zone(store, zone_id)


def test_zone_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="site_kind"):
        make_zone(store, site_kind="moon")
    with pytest.raises(ValidationError, match="must sit below"):
        make_zone(store, target_moisture_min_percent=35.0)
    with pytest.raises(ValidationError, match="area_m2"):
        make_zone(store, area_m2=0)
    with pytest.raises(ValidationError, match="name"):
        make_zone(store, name="  ")
    make_zone(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_zone(store)


def test_tank_create_refill_and_level(store: Store) -> None:
    tank_id = make_tank(store, level_litres=150.0)
    tank = irrigation.get_tank_by_code(store, "TANK-1")
    assert tank.level_percent == 15.0 and tank.low and not tank.empty
    refilled = irrigation.refill_tank(store, tank_id, amount_litres=650.0, notes="tanker")
    assert refilled.level_litres == 800.0 and not refilled.low
    assert "refill: tanker" in refilled.notes
    with pytest.raises(RuleRefusedError, match="past capacity"):
        irrigation.refill_tank(store, tank_id, amount_litres=201.0)
    dipped = irrigation.record_tank_level(store, tank_id, level_litres=760.0)
    assert dipped.level_litres == 760.0
    with pytest.raises(ValidationError, match="level_litres"):
        irrigation.record_tank_level(store, tank_id, level_litres=1001.0)
    with pytest.raises(ValidationError, match="exceeds"):
        make_tank(store, code="TANK-2", level_litres=1200.0)


def test_tank_maintenance_and_retire(store: Store) -> None:
    zone_id, tank_id = make_pair(store)
    irrigation.tank_maintenance(store, tank_id, reason="pump seal")
    with pytest.raises(RuleRefusedError, match=r"not an active source|is maintenance"):
        make_run(store, zone_id, tank_id)
    # Refilling during maintenance is ordinary; drawing is not.
    irrigation.refill_tank(store, tank_id, amount_litres=100.0)
    returned = irrigation.return_tank(store, tank_id)
    assert returned.status == "active" and returned.level_litres == 900.0
    irrigation.retire_tank(store, tank_id, reason="liner split")
    with pytest.raises(RuleRefusedError, match="retired sources take no water"):
        irrigation.refill_tank(store, tank_id, amount_litres=10.0)


def test_schedule_overlap_refused_endpoints_included(store: Store) -> None:
    zone_id, tank_id = make_pair(store)
    schedule_id = make_schedule(store, zone_id, tank_id)
    planned = irrigation.get_schedule_by_code(store, "SCH-1")
    assert planned.id == schedule_id and planned.open
    assert planned.window_days == 17 and planned.covers(TODAY)
    with pytest.raises(RuleRefusedError, match="SCH-1"):
        make_schedule(
            store, zone_id, tank_id, code="SCH-2", start_date="2026-06-01", end_date="2026-06-20"
        )
    with pytest.raises(RuleRefusedError, match="already holds"):
        make_schedule(
            store,
            zone_id,
            tank_id,
            code="SCH-3",
            start_date="2026-06-10",  # touching endpoint still clashes
            end_date="2026-06-25",
        )
    following = make_schedule(
        store, zone_id, tank_id, code="SCH-4", start_date="2026-06-11", end_date="2026-06-25"
    )
    assert irrigation.get_schedule(store, following).status == "planned"


def test_schedule_overlap_only_same_zone_and_open(store: Store) -> None:
    zone_id, tank_id = make_pair(store)
    other_zone = make_zone(store, code="ZONE-2", name="Orchard block", site_kind="orchard")
    first = make_schedule(store, zone_id, tank_id)
    make_schedule(store, other_zone, tank_id, code="SCH-2")  # same window, other zone
    irrigation.cancel_schedule(store, first, reason="crop failed")
    make_schedule(store, zone_id, tank_id, code="SCH-3")  # cancelled blocks nothing
    assert irrigation.schedules_by_status(store, zone_id) == {
        "planned": 1,
        "active": 0,
        "completed": 0,
        "cancelled": 1,
    }
