"""Irrigation lifecycle and refusal cases."""

import datetime

import pytest

import test_irrigation as _base
from sementa import irrigation
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def test_schedule_gates(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    with pytest.raises(ValidationError, match="predates"):
        _base.make_schedule(store, zone_id, tank_id, end_date="2026-05-24")
    with pytest.raises(NotFoundError):
        _base.make_schedule(store, 9999, tank_id)
    irrigation.pause_zone(store, zone_id, reason="fallow")
    with pytest.raises(RuleRefusedError, match="only an active zone"):
        _base.make_schedule(store, zone_id, tank_id)
    irrigation.resume_zone(store, zone_id)
    irrigation.tank_maintenance(store, tank_id, reason="cleaning")
    schedule_id = _base.make_schedule(store, zone_id, tank_id)  # planning allowed
    with pytest.raises(RuleRefusedError, match="not active"):
        irrigation.activate_schedule(store, schedule_id)
    irrigation.return_tank(store, tank_id)
    active = irrigation.activate_schedule(store, schedule_id)
    assert active.status == "active"
    done = irrigation.complete_schedule(store, schedule_id)
    assert done.status == "completed" and not done.open


def test_schedule_activation_too_late(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    schedule_id = _base.make_schedule(
        store, zone_id, tank_id, start_date="2026-05-01", end_date="2026-05-20"
    )
    with pytest.raises(RuleRefusedError, match="too late"):
        irrigation.activate_schedule(store, schedule_id)
    on_day = irrigation.activate_schedule(store, schedule_id, today=datetime.date(2026, 5, 20))
    assert on_day.status == "active"  # final day itself still lands


def test_run_cannot_exceed_capacity_or_level(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)  # capacity 1000, level 800
    with pytest.raises(RuleRefusedError, match="exceeds tank TANK-1 capacity"):
        _base.make_run(store, zone_id, tank_id, planned_volume_litres=1001.0)
    with pytest.raises(RuleRefusedError, match="exceeds tank TANK-1 level"):
        _base.make_run(store, zone_id, tank_id, planned_volume_litres=801.0)
    at_level = _base.make_run(store, zone_id, tank_id, planned_volume_litres=800.0)
    assert irrigation.get_run(store, at_level).status == "planned"


def test_run_start_rechecks_level(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    first = _base.make_run(store, zone_id, tank_id, planned_volume_litres=700.0)
    second = _base.make_run(store, zone_id, tank_id, code="RUN-2", planned_volume_litres=700.0)
    irrigation.start_run(store, first)
    irrigation.complete_run(store, first, actual_volume_litres=700.0)
    assert irrigation.get_tank(store, tank_id).level_litres == 100.0
    with pytest.raises(RuleRefusedError, match="exceeds tank TANK-1 level"):
        irrigation.start_run(store, second)


def test_run_complete_deducts_actual(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    run_id = _base.make_running(store, zone_id, tank_id)
    with pytest.raises(ValidationError, match="actual_volume_litres"):
        irrigation.complete_run(store, run_id, actual_volume_litres=None)
    with pytest.raises(RuleRefusedError, match="exceeds tank TANK-1 capacity"):
        irrigation.complete_run(store, run_id, actual_volume_litres=1500.0)
    done = irrigation.complete_run(store, run_id, actual_volume_litres=120.0, notes="hot afternoon")
    assert done.status == "completed" and not done.open
    assert done.variance_percent == 20.0
    assert done.completed_date == _base.TODAY and "hot afternoon" in done.notes
    assert irrigation.get_tank(store, tank_id).level_litres == 680.0
    with pytest.raises(RuleRefusedError, match=r"cannot move|only a running"):
        irrigation.complete_run(store, run_id, actual_volume_litres=1.0)


def test_run_complete_only_from_running(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    run_id = _base.make_run(store, zone_id, tank_id)
    with pytest.raises(RuleRefusedError, match="only a running run"):
        irrigation.complete_run(store, run_id, actual_volume_litres=50.0)
    cancelled = irrigation.cancel_run(store, run_id, reason="rain arrived")
    assert cancelled.status == "cancelled"
    assert "cancelled: rain arrived" in cancelled.notes
    assert irrigation.get_tank(store, tank_id).level_litres == 800.0


def test_run_fail_deducts_nothing(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    run_id = _base.make_running(store, zone_id, tank_id)
    failed = irrigation.fail_run(store, run_id, reason="pump tripped")
    assert failed.status == "failed" and failed.actual_volume_litres is None
    assert irrigation.get_tank(store, tank_id).level_litres == 800.0
    assert irrigation.runs_by_status(store, zone_id)["failed"] == 1


def test_run_under_schedule_must_match(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    other_zone = _base.make_zone(store, code="ZONE-2", name="Orchard block", site_kind="orchard")
    schedule_id = _base.make_schedule(store, zone_id, tank_id)
    run_id = _base.make_run(store, zone_id, tank_id, schedule_id=schedule_id)
    assert irrigation.get_run(store, run_id).schedule_id == schedule_id
    with pytest.raises(RuleRefusedError, match="cannot name zone"):
        _base.make_run(store, other_zone, tank_id, code="RUN-2", schedule_id=schedule_id)
    irrigation.cancel_schedule(store, schedule_id, reason="regime changed")
    with pytest.raises(RuleRefusedError, match="only an open schedule"):
        _base.make_run(store, zone_id, tank_id, code="RUN-3", schedule_id=schedule_id)
    assert len(irrigation.schedule_runs(store, schedule_id)) == 1


def test_moisture_flags_against_band(store: Store) -> None:
    zone_id, _tank_id = _base.make_pair(store)
    dry = irrigation.get_reading(store, _base.make_reading(store, zone_id, moisture_percent=12.0))
    assert dry.flag == "dry" and not dry.in_range and dry.deviation_percent == 8.0
    wet = irrigation.get_reading(
        store, _base.make_reading(store, zone_id, code="MST-2", moisture_percent=41.0)
    )
    assert wet.flag == "wet" and wet.deviation_percent == 6.0
    inside = irrigation.get_reading(
        store, _base.make_reading(store, zone_id, code="MST-3", moisture_percent=20.0)
    )
    assert inside.flag == "in_range" and inside.in_range  # endpoint included
    assert inside.target_min_percent == 20.0 and inside.target_max_percent == 35.0
    with pytest.raises(ValidationError, match="moisture_percent"):
        _base.make_reading(store, zone_id, code="MST-4", moisture_percent=101.0)
    with pytest.raises(ValidationError, match="in the future"):
        _base.make_reading(store, zone_id, code="MST-5", reading_date="2026-06-02")


def test_moisture_refuses_retired_zone(store: Store) -> None:
    zone_id, _tank_id = _base.make_pair(store)
    irrigation.pause_zone(store, zone_id, reason="fallow")
    _base.make_reading(store, zone_id)  # paused zones may still be read
    irrigation.retire_zone(store, zone_id, reason="built over")
    with pytest.raises(RuleRefusedError, match="retired zones take no readings"):
        _base.make_reading(store, zone_id, code="MST-2")


def test_leak_cannot_close_without_repair_note(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    leak_id = _base.make_leak(store, zone_id=zone_id, tank_id=tank_id)
    leak = irrigation.get_leak_by_code(store, "LEAK-1")
    assert leak.status == "open" and leak.open and leak.severity_rank == 1
    with pytest.raises(RuleRefusedError, match="no repair note"):
        irrigation.close_leak(store, leak_id)
    investigating = irrigation.investigate_leak(store, leak_id, notes="joint weeping")
    assert investigating.status == "investigating"
    assert "investigating: joint weeping" in investigating.notes
    with pytest.raises(RuleRefusedError, match="no repair note"):
        irrigation.close_leak(store, leak_id)
    repaired = irrigation.repair_leak(
        store, leak_id, repair_note="replaced third lateral joint, pressure held"
    )
    assert repaired.status == "repaired" and repaired.open
    closed = irrigation.close_leak(store, leak_id)
    assert closed.status == "closed" and not closed.open
    assert closed.closed_date == _base.TODAY
    assert "replaced third lateral" in closed.repair_note
    with pytest.raises(RuleRefusedError, match="already closed"):
        irrigation.close_leak(store, leak_id, repair_note="again")


def test_leak_close_with_note_in_call(store: Store) -> None:
    _zone_id, tank_id = _base.make_pair(store)
    leak_id = _base.make_leak(store, tank_id=tank_id, severity="low")
    closed = irrigation.close_leak(store, leak_id, repair_note="tightened union by hand, dry since")
    assert closed.status == "closed"
    assert "tightened union" in closed.repair_note


def test_leak_validation(store: Store) -> None:
    zone_id, _tank_id = _base.make_pair(store)
    with pytest.raises(ValidationError, match="must name a zone_id"):
        _base.make_leak(store)
    with pytest.raises(ValidationError, match="severity"):
        _base.make_leak(store, zone_id=zone_id, severity="apocalyptic")
    with pytest.raises(NotFoundError):
        _base.make_leak(store, zone_id=9999)
    leak_id = _base.make_leak(store, zone_id=zone_id)
    with pytest.raises(ValidationError, match="predates"):
        irrigation.close_leak(store, leak_id, repair_note="fixed", closed_date="2026-05-29")
    with pytest.raises(ValidationError, match="repair_note"):
        irrigation.repair_leak(store, leak_id, repair_note="  ")


def test_listing_filters_and_blockers(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    _base.make_zone(store, code="ZONE-2", name="Glasshouse bay", site_kind="glasshouse")
    _base.make_schedule(store, zone_id, tank_id)
    _base.make_reading(store, zone_id, moisture_percent=12.0)
    _base.make_leak(store, zone_id=zone_id)
    assert [z.code for z in irrigation.list_zones(store, site_kind="glasshouse")] == ["ZONE-2"]
    assert len(irrigation.list_leaks(store, severity="high")) == 1
    assert len(irrigation.zone_readings(store, zone_id)) == 1
    blockers = irrigation.schedule_blockers(
        store, zone_id, datetime.date(2026, 6, 1), datetime.date(2026, 6, 20)
    )
    assert len(blockers) == 1 and "SCH-1" in blockers[0]
    assert irrigation.run_blockers(store, zone_id, tank_id, 100.0) == []
    assert "capacity" in irrigation.run_blockers(store, zone_id, tank_id, 2000.0)[0]
    with pytest.raises(ValidationError, match="site_kind"):
        irrigation.list_zones(store, site_kind="moon")
    with pytest.raises(NotFoundError):
        irrigation.zone_runs(store, 9999)


def test_records_render_derived(store: Store) -> None:
    zone_id, tank_id = _base.make_pair(store)
    run_id = _base.make_running(store, zone_id, tank_id)
    irrigation.complete_run(store, run_id, actual_volume_litres=90.0)
    tank_row = irrigation.get_tank(store, tank_id).as_dict()
    assert tank_row["level_percent"] == 71.0 and tank_row["low"] is False
    run_row = irrigation.get_run(store, run_id).as_dict()
    assert run_row["open"] is False and run_row["variance_percent"] == -10.0
    reading_row = irrigation.get_reading(
        store, _base.make_reading(store, zone_id, moisture_percent=12.0)
    ).as_dict()
    assert reading_row["flag"] == "dry" and reading_row["reading_date"] == "2026-05-31"
