"""Vault power resilience: kind gates, fuel, tests, outages, batteries."""

import datetime

import pytest

from conftest import maker
from sementa import energy
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


make_generator = maker(
    energy.register_source,
    code="GEN-1",
    name="Base vault generator",
    kind="generator",
    served_zone="base_vault",
    location="plant room",
    rated_capacity_kw=100.0,
    fuel_type="diesel",
    fuel_capacity_litres=1000.0,
    fuel_level_litres=400.0,
    fuel_low_litres=250.0,
    last_test_date="2026-05-20",
    last_test_result="pass",
    notes="auto-start on grid loss",
)


def make_grid(store: Store, **kw: object) -> int:
    """Grid feed to the whole site, no clocks of its own."""
    fields: dict[str, object] = dict(
        code="GRID-1",
        name="Utility feed",
        kind="grid",
        served_zone="whole_site",
        location="intake room",
        rated_capacity_kw=250.0,
        fuel_type="none",
        fuel_capacity_litres=0.0,
        fuel_level_litres=0.0,
        fuel_low_litres=0.0,
        last_test_date=None,
        last_test_result="",
    )
    return make_generator(store, **{**fields, **kw})


def make_ups(store: Store, **kw: object) -> int:
    """UPS bridging the base vault, battery due inside the window."""
    fields: dict[str, object] = dict(
        code="UPS-1",
        name="Base vault UPS",
        kind="ups",
        served_zone="base_vault",
        rated_capacity_kw=40.0,
        fuel_type="none",
        fuel_capacity_litres=0.0,
        fuel_level_litres=0.0,
        fuel_low_litres=0.0,
        battery_installed_date="2023-07-01",
        battery_due_date="2026-07-01",
        last_test_date=None,
        last_test_result="",
    )
    return make_generator(store, **{**fields, **kw})


def make_solar(store: Store, **kw: object) -> int:
    """Rooftop array contributing to the laboratory."""
    fields: dict[str, object] = dict(
        code="SOL-1",
        name="Rooftop solar",
        kind="solar",
        served_zone="laboratory",
        rated_capacity_kw=30.0,
        fuel_type="none",
        fuel_capacity_litres=0.0,
        fuel_level_litres=0.0,
        fuel_low_litres=0.0,
        last_test_date=None,
        last_test_result="",
    )
    return make_generator(store, **{**fields, **kw})


def test_register_sources_and_clocks(store: Store) -> None:
    generator_id = make_generator(store)
    generator = energy.get_source_by_code(store, "GEN-1")
    assert generator.id == generator_id and generator.status == "active"
    assert generator.live and not generator.retired and not generator.fuel_low
    assert generator.fuel_percent == 40.0 and generator.fuel_headroom_litres == 600.0
    # Next test follows the stated last test by the thirty-day interval.
    assert generator.next_test_due_date == datetime.date(2026, 6, 19)
    assert energy.test_overdue_days(generator, TODAY) == -18
    ups = energy.get_source(store, make_ups(store))
    assert energy.battery_due_days(ups, TODAY) == 30
    assert energy.get_source(store, make_grid(store)).fuel_percent is None
    make_solar(store)
    assert [s.code for s in energy.list_sources(store, kind="generator")] == ["GEN-1"]


def test_never_tested_generator_due_immediately(store: Store) -> None:
    generator_id = make_generator(store, last_test_date=None, last_test_result="")
    generator = energy.get_source(store, generator_id)
    assert generator.next_test_due_date == TODAY  # frozen today, due now
    assert energy.test_overdue_days(generator, TODAY) == 0


def test_kind_gates(store: Store) -> None:
    with pytest.raises(RuleRefusedError, match="fuel_type"):
        make_generator(store, code="GEN-X", fuel_type="none")
    with pytest.raises(RuleRefusedError, match="fuel_capacity"):
        make_generator(
            store,
            code="GEN-X",
            fuel_capacity_litres=0.0,
            fuel_level_litres=0.0,
            fuel_low_litres=0.0,
        )
    with pytest.raises(RuleRefusedError, match="no fuel tank"):
        make_grid(store, code="GRID-X", fuel_type="diesel", fuel_capacity_litres=100.0)
    with pytest.raises(RuleRefusedError, match="battery_installed_date"):
        make_ups(store, code="UPS-X", battery_installed_date=None, battery_due_date=None)
    with pytest.raises(RuleRefusedError, match="no battery clock"):
        make_grid(
            store, code="GRID-Y", battery_installed_date="2025-01-01", battery_due_date="2028-01-01"
        )
    with pytest.raises(RuleRefusedError, match="no test clock"):
        make_grid(store, code="GRID-Z", last_test_date="2026-05-01", last_test_result="pass")
    with pytest.raises(RuleRefusedError, match="exceeds tank"):
        make_generator(store, code="GEN-Y", fuel_level_litres=1200.0)
    with pytest.raises(RuleRefusedError, match="together"):
        make_generator(store, code="GEN-Z", last_test_result="")


def test_register_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="kind"):
        make_generator(store, kind="wind")
    with pytest.raises(ValidationError, match="served_zone"):
        make_generator(store, served_zone="office")
    with pytest.raises(ValidationError, match="rated_capacity_kw"):
        make_generator(store, rated_capacity_kw=0.0)
    with pytest.raises(ValidationError, match="last_test_result"):
        make_generator(store, last_test_result="marginal")
    with pytest.raises(ValidationError, match="in the future"):
        make_generator(store, last_test_date="2026-06-02")
    make_generator(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_generator(store)


def test_fuel_delivery_and_use(store: Store) -> None:
    generator_id = make_generator(store)
    delivery = energy.record_fuel_delivery(
        store,
        code="FUEL-D1",
        source_id=generator_id,
        quantity_litres=500.0,
        supplier_reference="INV-881",
    )
    assert delivery.kind == "fuel_delivery" and delivery.event_date == TODAY
    assert energy.get_source(store, generator_id).fuel_level_litres == 900.0
    with pytest.raises(RuleRefusedError, match="headroom"):
        energy.record_fuel_delivery(
            store, code="FUEL-D2", source_id=generator_id, quantity_litres=100.1
        )
    energy.record_fuel_use(
        store,
        code="FUEL-U1",
        source_id=generator_id,
        quantity_litres=650.0,
        notes="outage run",
    )
    source = energy.get_source(store, generator_id)
    assert source.fuel_level_litres == 250.0 and source.fuel_low  # at low level
    with pytest.raises(RuleRefusedError, match="cannot go negative"):
        energy.record_fuel_use(store, code="FUEL-U2", source_id=generator_id, quantity_litres=250.1)
    with pytest.raises(RuleRefusedError, match="greater than zero"):
        energy.record_fuel_use(store, code="FUEL-U3", source_id=generator_id, quantity_litres=0.0)
    # Draining exactly to zero is allowed; below it never is.
    energy.record_fuel_use(store, code="FUEL-U4", source_id=generator_id, quantity_litres=250.0)
    assert energy.get_source(store, generator_id).fuel_level_litres == 0.0


def test_fuel_wrong_kind_refused(store: Store) -> None:
    grid_id = make_grid(store)
    with pytest.raises(RuleRefusedError, match="no fuel tank"):
        energy.record_fuel_delivery(store, code="FUEL-D1", source_id=grid_id, quantity_litres=10.0)
    with pytest.raises(RuleRefusedError, match="burns no fuel"):
        energy.record_fuel_use(store, code="FUEL-U1", source_id=grid_id, quantity_litres=10.0)
    assert energy.fuel_delivery_blockers(store, grid_id, quantity_litres=10.0)
    assert energy.fuel_use_blockers(store, grid_id, quantity_litres=10.0)


def test_generator_test_requires_load_duration_result(store: Store) -> None:
    generator_id = make_generator(store)
    with pytest.raises(RuleRefusedError, match="load_kw"):
        energy.record_generator_test(
            store,
            code="TEST-1",
            source_id=generator_id,
            load_kw=0.0,
            duration_minutes=30,
            result="pass",
        )
    with pytest.raises(RuleRefusedError, match="duration_minutes"):
        energy.record_generator_test(
            store,
            code="TEST-1",
            source_id=generator_id,
            load_kw=60.0,
            duration_minutes=0,
            result="pass",
        )
    with pytest.raises(RuleRefusedError, match="result"):
        energy.record_generator_test(
            store,
            code="TEST-1",
            source_id=generator_id,
            load_kw=60.0,
            duration_minutes=30,
            result="",
        )
    with pytest.raises(RuleRefusedError, match="rated capacity"):
        energy.record_generator_test(
            store,
            code="TEST-1",
            source_id=generator_id,
            load_kw=120.0,
            duration_minutes=30,
            result="pass",
        )
    event = energy.record_generator_test(
        store,
        code="TEST-1",
        source_id=generator_id,
        load_kw=60.0,
        duration_minutes=30,
        result="pass",
    )
    assert event.result == "pass" and event.load_kw == 60.0
    source = energy.get_source(store, generator_id)
    assert source.last_test_date == TODAY
    assert source.next_test_due_date == datetime.date(2026, 7, 1)
    assert source.status == "active"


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
