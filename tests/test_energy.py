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


_NO_FUEL: dict[str, object] = dict(
    fuel_type="none",
    fuel_capacity_litres=0.0,
    fuel_level_litres=0.0,
    fuel_low_litres=0.0,
    last_test_date=None,
    last_test_result="",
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
        **_NO_FUEL,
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
        battery_installed_date="2023-07-01",
        battery_due_date="2026-07-01",
        **_NO_FUEL,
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
        **_NO_FUEL,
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
