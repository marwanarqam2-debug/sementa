"""Energy lifecycle cases."""

import datetime

import pytest

from sementa import energy
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_energy import TODAY, make_generator, make_grid, make_ups


def test_failed_test_maintenance_and_pass_returns(store: Store) -> None:
    generator_id = make_generator(store)
    energy.record_generator_test(
        store,
        code="TEST-F",
        source_id=generator_id,
        load_kw=80.0,
        duration_minutes=20,
        result="fail",
        notes="overheated under load",
    )
    source = energy.get_source(store, generator_id)
    assert source.status == "maintenance" and "TEST-F" in source.status_reason
    assert source.last_test_result == "fail"
    energy.record_generator_test(
        store,
        code="TEST-P",
        source_id=generator_id,
        load_kw=80.0,
        duration_minutes=30,
        result="pass",
    )
    source = energy.get_source(store, generator_id)
    assert source.status == "active" and source.status_reason == ""
    assert "passed generator test TEST-P" in source.notes


def test_test_wrong_kind_refused(store: Store) -> None:
    ups_id = make_ups(store)
    with pytest.raises(RuleRefusedError, match="only a generator"):
        energy.record_generator_test(
            store,
            code="TEST-1",
            source_id=ups_id,
            load_kw=10.0,
            duration_minutes=30,
            result="pass",
        )


def test_outage_lifecycle_gates(store: Store) -> None:
    grid_id = make_grid(store)
    outage = energy.open_outage(
        store,
        code="OUT-1",
        source_id=grid_id,
        event_date="2026-05-31",
        event_time="23:50",
        notes="vault on generator",
    )
    assert outage.status == "open" and outage.open_outage
    with pytest.raises(RuleRefusedError, match="already open"):
        energy.open_outage(store, code="OUT-2", source_id=grid_id, event_time="01:00")
    # No cause, no closure; no restored time, no closure.
    with pytest.raises(RuleRefusedError, match="cause is required"):
        energy.close_outage(store, outage.id, cause="", restored_time="00:20")
    with pytest.raises(RuleRefusedError, match="restored_time is required"):
        energy.close_outage(store, outage.id, cause="grid_failure")
    with pytest.raises(RuleRefusedError, match="cause must be one of"):
        energy.close_outage(store, outage.id, cause="gremlins", restored_time="00:20")
    with pytest.raises(RuleRefusedError, match="predates outage start"):
        energy.close_outage(
            store,
            outage.id,
            cause="grid_failure",
            restored_date="2026-05-31",
            restored_time="23:00",
        )
    # Twenty minutes across midnight closes cleanly.
    closed = energy.close_outage(
        store,
        outage.id,
        cause="grid_failure",
        restored_date="2026-06-01",
        restored_time="00:20",
    )
    assert closed.status == "closed" and closed.cause == "grid_failure"
    assert closed.outage_days == 1 and not closed.open_outage
    with pytest.raises(RuleRefusedError, match="only an open outage"):
        energy.close_outage(store, outage.id, cause="weather", restored_time="01:00")


def test_outage_time_validation(store: Store) -> None:
    grid_id = make_grid(store)
    with pytest.raises(ValidationError, match="event_time"):
        energy.open_outage(store, code="OUT-1", source_id=grid_id, event_time="25:00")
    assert energy.clean_time("event_time", "07:05") == "07:05"
    assert energy.clean_time("event_time", "") == ""
    with pytest.raises(ValidationError, match="required"):
        energy.clean_time("event_time", "", required=True)


def test_load_reading_overload_recorded(store: Store) -> None:
    generator_id = make_generator(store)
    reading = energy.record_load_reading(
        store,
        code="LOAD-1",
        source_id=generator_id,
        load_kw=112.0,
        event_time="14:30",
    )
    assert reading.load_kw == 112.0  # above rating, kept as evidence
    with pytest.raises(ValidationError, match="load_kw"):
        energy.record_load_reading(store, code="LOAD-2", source_id=generator_id, load_kw=-1.0)


def test_battery_replacement_resets_clock(store: Store) -> None:
    ups_id = make_ups(store)
    event = energy.record_battery_replacement(
        store,
        code="BATT-1",
        source_id=ups_id,
        supplier_reference="BAT-221",
    )
    assert event.kind == "battery_replacement" and event.event_date == TODAY
    source = energy.get_source(store, ups_id)
    assert source.battery_installed_date == TODAY
    assert source.battery_due_date == datetime.date(2029, 5, 31)  # +1095 days
    generator_id = make_generator(store)
    with pytest.raises(RuleRefusedError, match="only a ups"):
        energy.record_battery_replacement(store, code="BATT-2", source_id=generator_id)
    with pytest.raises(ValidationError, match="must fall after"):
        energy.record_battery_replacement(
            store, code="BATT-3", source_id=ups_id, battery_due_date="2026-06-01"
        )


def test_maintenance_return_and_retire(store: Store) -> None:
    generator_id = make_generator(store)
    with pytest.raises(ValidationError, match="reason"):
        energy.take_into_maintenance(store, generator_id, reason=" ")
    held = energy.take_into_maintenance(store, generator_id, reason="annual service")
    assert held.status == "maintenance" and held.live
    returned = energy.return_to_service(
        store, generator_id, reason="service complete, load bank booked"
    )
    assert returned.status == "active" and returned.status_reason == ""
    assert "returned to service" in returned.notes
    outage = energy.open_outage(store, code="OUT-1", source_id=generator_id, event_time="03:00")
    with pytest.raises(RuleRefusedError, match="still open"):
        energy.retire_source(store, generator_id, reason="replaced")
    energy.close_outage(store, outage.id, cause="equipment_fault", restored_time="04:00")
    retired = energy.retire_source(store, generator_id, reason="replaced by GEN-2")
    assert retired.retired and not retired.live
    with pytest.raises(RuleRefusedError, match="retired"):
        energy.record_fuel_delivery(
            store, code="FUEL-D9", source_id=generator_id, quantity_litres=10.0
        )
    with pytest.raises(RuleRefusedError, match="retired"):
        energy.record_load_reading(store, code="LOAD-9", source_id=generator_id, load_kw=10.0)


def test_listing_filters_and_helpers(store: Store) -> None:
    generator_id = make_generator(store)
    grid_id = make_grid(store)
    energy.record_fuel_delivery(
        store, code="FUEL-D1", source_id=generator_id, quantity_litres=100.0
    )
    energy.open_outage(store, code="OUT-1", source_id=grid_id, event_time="02:00")
    assert [e.code for e in energy.list_events(store, kind="outage")] == ["OUT-1"]
    assert [e.code for e in energy.list_events(store, status="open")] == ["OUT-1"]
    assert energy.events_by_kind(store, generator_id) == {
        "fuel_delivery": 1,
        "fuel_use": 0,
        "generator_test": 0,
        "outage": 0,
        "load_reading": 0,
        "battery_replacement": 0,
    }
    assert [e.code for e in energy.open_outages(store, grid_id)] == ["OUT-1"]
    with pytest.raises(ValidationError, match="kind"):
        energy.list_sources(store, kind="wind")


def test_records_render_derived(store: Store) -> None:
    generator_id = make_generator(store)
    row = energy.get_source(store, generator_id).as_dict()
    assert row["fuel_percent"] == 40.0 and row["fuel_low"] is False
    assert row["next_test_due_date"] == "2026-06-19"
    outage = energy.open_outage(store, code="OUT-1", source_id=generator_id, event_time="02:00")
    event_row = outage.as_dict()
    assert event_row["open_outage"] is True and event_row["outage_days"] is None
