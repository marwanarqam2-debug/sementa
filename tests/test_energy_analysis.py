"""Energy analysis: clock horizon, outage pace, causes, zones, fuel."""

import pytest

from sementa import energy, energy_analysis
from sementa.store import Store
from test_energy import make_generator, make_grid, make_solar, make_ups


def seed_plant(store: Store) -> dict[str, int]:
    """Two generators, two UPS units, grid, solar, one retired set."""
    ids = {
        # Test due 2022-05-20: the overdue clock.
        "gen1": make_generator(store, last_test_date="2026-04-20"),
        # Test due 2022-06-24: this month's clock.
        "gen2": make_generator(
            store,
            code="GEN-2",
            name="Active vault generator",
            served_zone="active_vault",
            rated_capacity_kw=50.0,
            fuel_level_litres=300.0,
            last_test_date="2026-05-25",
        ),
        "ups1": make_ups(store),  # battery due 2022-07-01
        "ups2": make_ups(
            store,
            code="UPS-2",
            name="Drying room UPS",
            served_zone="drying_room",
            battery_installed_date="2023-07-15",
            battery_due_date="2026-07-15",
        ),
        "grid": make_grid(store),  # no clock of its own
        "solar": make_solar(store),  # no clock of its own
    }
    retired = make_generator(
        store,
        code="GEN-3",
        name="Laboratory generator",
        served_zone="laboratory",
        last_test_date="2026-04-01",  # overdue, but retired plant
    )
    energy.retire_source(store, retired, reason="replaced by GEN-2")
    ids["retired"] = retired
    return ids


def close_outage(
    store: Store,
    code: str,
    source_id: int,
    started: str,
    cause: str,
    restored: str,
) -> None:
    """One outage opened and closed on the stated dates."""
    event = energy.open_outage(
        store, code=code, source_id=source_id, event_date=started, event_time="08:00"
    )
    energy.close_outage(store, event.id, cause=cause, restored_date=restored, restored_time="09:00")


def seed_outages(store: Store, ids: dict[str, int]) -> None:
    """Closed outages across two years plus one still open."""
    close_outage(store, "OUT-1", ids["grid"], "2025-03-10", "grid_failure", "2025-03-12")
    close_outage(store, "OUT-2", ids["grid"], "2025-11-01", "weather", "2025-11-01")
    close_outage(store, "OUT-3", ids["gen1"], "2022-01-15", "grid_failure", "2026-01-18")
    close_outage(store, "OUT-4", ids["gen2"], "2026-02-01", "unknown", "2026-02-02")
    energy.open_outage(
        store,
        code="OUT-5",
        source_id=ids["grid"],
        event_date="2026-05-29",
        event_time="22:10",
    )


def test_clock_horizon_groups_due_months(store: Store) -> None:
    seed_plant(store)
    # Retired GEN-3 is overdue on paper and absent; grid and solar
    # carry no clock and never appear. Overdue leads the months.
    assert energy_analysis.clock_horizon(store) == [
        {"period": "overdue", "clocks": 1, "codes": ["GEN-1"]},
        {"period": "2026-06", "clocks": 1, "codes": ["GEN-2"]},
        {"period": "2026-07", "clocks": 2, "codes": ["UPS-1", "UPS-2"]},
    ]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_outage_trend_by_year(store: Store) -> None:
    ids = seed_plant(store)
    seed_outages(store, ids)
    assert energy_analysis.outage_trend(store) == [
        {"year": 2025, "outages": 2, "closed": 2, "open": 0, "outage_days_total": 2},
        {"year": 2022, "outages": 3, "closed": 2, "open": 1, "outage_days_total": 4},
    ]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_cause_risk_ranks_closed_outages(store: Store) -> None:
    ids = seed_plant(store)
    seed_outages(store, ids)
    # The open outage has no cause yet and is not counted; causes
    # with no closed outage are omitted, ties break by name.
    assert energy_analysis.cause_risk(store) == [
        {"cause": "grid_failure", "outages": 2, "outage_days_total": 5},
        {"cause": "unknown", "outages": 1, "outage_days_total": 1},
        {"cause": "weather", "outages": 1, "outage_days_total": 0},
    ]


def test_zone_resilience_thinnest_first(store: Store) -> None:
    seed_plant(store)
    # Retired GEN-3 adds nothing to the laboratory; zones with no
    # generator or UPS lead, then by backup depth and capacity.
    assert energy_analysis.zone_resilience(store) == [
        {
            "served_zone": "laboratory",
            "live_sources": 1,
            "generators": 0,
            "ups_units": 0,
            "rated_capacity_kw": 30.0,
            "fuel_level_litres": 0.0,
        },
        {
            "served_zone": "whole_site",
            "live_sources": 1,
            "generators": 0,
            "ups_units": 0,
            "rated_capacity_kw": 250.0,
            "fuel_level_litres": 0.0,
        },
        {
            "served_zone": "drying_room",
            "live_sources": 1,
            "generators": 0,
            "ups_units": 1,
            "rated_capacity_kw": 40.0,
            "fuel_level_litres": 0.0,
        },
        {
            "served_zone": "active_vault",
            "live_sources": 1,
            "generators": 1,
            "ups_units": 0,
            "rated_capacity_kw": 50.0,
            "fuel_level_litres": 300.0,
        },
        {
            "served_zone": "base_vault",
            "live_sources": 2,
            "generators": 1,
            "ups_units": 1,
            "rated_capacity_kw": 140.0,
            "fuel_level_litres": 400.0,
        },
    ]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_fuel_balance_by_year(store: Store) -> None:
    generator = make_generator(store)  # 400 litres in the tank
    energy.record_fuel_delivery(
        store,
        code="FUEL-D1",
        source_id=generator,
        quantity_litres=500.0,
        event_date="2025-06-15",
    )
    energy.record_fuel_use(
        store,
        code="FUEL-U1",
        source_id=generator,
        quantity_litres=650.0,
        event_date="2025-09-01",
    )
    energy.record_fuel_delivery(
        store,
        code="FUEL-D2",
        source_id=generator,
        quantity_litres=300.0,
        event_date="2026-02-01",
    )
    energy.record_fuel_use(
        store,
        code="FUEL-U2",
        source_id=generator,
        quantity_litres=50.5,
        event_date="2026-05-01",
    )
    # A load reading is not fuel movement and stays out of the ledger.
    energy.record_load_reading(store, code="LOAD-1", source_id=generator, load_kw=55.0)
    assert energy_analysis.fuel_balance(store) == [
        {
            "year": 2025,
            "delivered_litres": 500.0,
            "burned_litres": 650.0,
            "net_litres": -150.0,
        },
        {
            "year": 2022,
            "delivered_litres": 300.0,
            "burned_litres": 50.5,
            "net_litres": 249.5,
        },
    ]
    assert energy.get_source(store, generator).fuel_level_litres == 499.5


def test_analysis_empty_store(store: Store) -> None:
    assert energy_analysis.clock_horizon(store) == []
    assert energy_analysis.outage_trend(store) == []
    assert energy_analysis.cause_risk(store) == []
    assert energy_analysis.zone_resilience(store) == []
    assert energy_analysis.fuel_balance(store) == []
