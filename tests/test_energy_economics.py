"""Energy economics: fuel per kWh, outage exposure, reserve."""

import datetime

import pytest

from sementa import energy, energy_economics
from sementa.energy_economics import PowerTariff
from sementa.errors import ValidationError
from sementa.store import Store
from test_energy import make_generator, make_grid, make_solar, make_ups

TODAY = datetime.date(2026, 6, 1)


def _worked_generator(store: Store) -> int:
    """Generator with fuel moved, one test, and two load readings."""
    generator_id = make_generator(store)
    energy.record_fuel_delivery(
        store, code="FUEL-D1", source_id=generator_id, quantity_litres=500.0
    )
    energy.record_fuel_use(store, code="FUEL-U1", source_id=generator_id, quantity_litres=12.0)
    energy.record_generator_test(
        store,
        code="TEST-ECON-1",
        source_id=generator_id,
        load_kw=60.0,
        duration_minutes=30,
        result="pass",
    )
    energy.record_load_reading(store, code="LOAD-1", source_id=generator_id, load_kw=50.0)
    energy.record_load_reading(store, code="LOAD-2", source_id=generator_id, load_kw=70.0)
    return generator_id


def test_empty_plant_ledgers_name_the_vocabulary(store: Store) -> None:
    assert energy_economics.source_energy_costs(store) == {}
    fuels = energy_economics.fuel_cost_by_type(store)
    assert list(fuels) == ["diesel", "petrol", "lpg", "none"] and (
        fuels["diesel"]["burned_cents"] == 0 and fuels["diesel"]["cents_per_test_kwh"] is None
    )
    zones = energy_economics.outage_cost_exposure(store, today=TODAY)
    assert zones["base_vault"]["outages"] == 0 and zones["whole_site"]["exposure_cents"] == 0
    assert energy_economics.maintenance_spend_vs_capacity(store, today=TODAY) == {}
    assert energy_economics.fuel_inventory_economics(store, today=TODAY) == {}
    assert energy_economics.replacement_reserve(store, today=TODAY) == {}
    capacity = energy_economics.zone_capacity_economics(store, today=TODAY)
    assert capacity["laboratory"]["live_capacity_kw"] == 0.0
    assert capacity["laboratory"]["implied_daily_cents"] is None
    summary = energy_economics.power_economics_summary(store, today=TODAY)
    assert summary["sources"] == 0 and summary["outage_exposure_cents"] == 0
    assert summary["site_fuel_cents_per_test_kwh"] is None


def test_source_energy_costs_worked_generator(store: Store) -> None:
    _worked_generator(store)
    line = energy_economics.source_energy_costs(store)["GEN-1"]
    assert line["delivered_litres"] == 500.0 and line["delivered_fuel_cents"] == 82500
    assert (
        line["burned_litres"] == 12.0
        and line["burned_fuel_cents"] == 1980
        and (
            line["test_kwh"] == 30.0
            and line["litres_per_test_kwh"] == 0.4
            and (line["fuel_cents_per_test_kwh"] == 66.0 and line["energy_cents_per_kwh"] == 66.0)
        )
    )
    assert line["energy_price_basis"] == "recorded_fuel_over_tests" and (
        line["mean_load_kw"] == 60.0
        and line["peak_load_kw"] == 70.0
        and (line["mean_utilisation_percent"] == 60.0 and line["peak_utilisation_percent"] == 70.0)
    )
    assert line["implied_daily_kwh"] == 1440.0 and line["implied_daily_cents"] == 95040


def test_source_energy_costs_grid_and_unread_sources(store: Store) -> None:
    grid_id = make_grid(store)
    energy.record_load_reading(store, code="LOAD-G", source_id=grid_id, load_kw=150.0)
    make_solar(store)
    make_ups(store)
    make_generator(store)
    ledger = energy_economics.source_energy_costs(store)
    grid = ledger["GRID-1"]
    assert grid["energy_cents_per_kwh"] == 28.0 and grid["energy_price_basis"] == "tariff_kwh_line"
    assert grid["fuel_cents_per_test_kwh"] is None and grid["implied_daily_kwh"] == 3600.0
    assert grid["implied_daily_cents"] == 100800 and ledger["SOL-1"]["energy_cents_per_kwh"] == 6.0
    assert ledger["SOL-1"]["implied_daily_cents"] is None
    assert ledger["UPS-1"]["energy_cents_per_kwh"] == 34.0
    assert ledger["UPS-1"]["mean_load_kw"] is None
    assert ledger["GEN-1"]["energy_cents_per_kwh"] is None
    assert ledger["GEN-1"]["energy_price_basis"] == "never_run"


def test_generator_never_run_has_no_energy_price(store: Store) -> None:
    make_generator(store, last_test_date=None, last_test_result="")
    line = energy_economics.source_energy_costs(store)["GEN-1"]
    assert line["energy_cents_per_kwh"] is None and line["energy_price_basis"] == "never_run"


def test_fuel_cost_by_type_pools_generators(store: Store) -> None:
    _worked_generator(store)
    diesel = energy_economics.fuel_cost_by_type(store)["diesel"]
    assert diesel["generators"] == 1 and diesel["generator_codes"] == ["GEN-1"]
    assert diesel["cents_per_litre"] == 165 and diesel["delivered_cents"] == 82500
    assert diesel["burned_cents"] == 1980 and diesel["test_kwh"] == 30.0
    assert diesel["litres_per_test_kwh"] == 0.4 and diesel["cents_per_test_kwh"] == 66.0
    # 400 opening + 500 delivered - 12 burned sits in the tank.
    assert diesel["litres_in_tanks"] == 888.0 and diesel["tank_value_cents"] == 146520
    assert diesel["headroom_litres"] == 112.0 and diesel["cost_to_fill_cents"] == 18480
    custom = energy_economics.fuel_cost_by_type(store, PowerTariff(diesel_cents_per_litre=200))[
        "diesel"
    ]
    assert custom["burned_cents"] == 2400 and custom["cents_per_test_kwh"] == 80.0


def test_fuel_inventory_cover_at_recorded_burn_pace(store: Store) -> None:
    _worked_generator(store)
    line = energy_economics.fuel_inventory_economics(store, today=TODAY)["GEN-1"]
    assert line["level_litres"] == 888.0 and line["inventory_value_cents"] == 146520
    assert line["refill_to_full_cents"] == 18480 and line["burn_span_days"] == 1
    assert line["burn_litres_per_day"] == 12.0 and line["days_of_cover"] == 74.0
    assert line["cover_value_cents_per_day"] == 1980 and line["fuel_low"] is False


def test_outage_exposure_closed_by_zone_and_cause(store: Store) -> None:
    grid_id = make_grid(store)
    energy.record_load_reading(store, code="LOAD-G", source_id=grid_id, load_kw=150.0)
    outage = energy.open_outage(
        store,
        code="OUT-1",
        source_id=grid_id,
        event_date="2026-05-30",
        event_time="22:00",
    )
    energy.close_outage(
        store,
        outage.id,
        cause="grid_failure",
        restored_date="2026-05-31",
        restored_time="08:00",
    )
    zone = energy_economics.outage_cost_exposure(store, today=TODAY)["whole_site"]
    assert zone["outages"] == 1 and zone["open_outages"] == 0 and zone["outage_hours"] == 10.0
    assert zone["mean_restoration_hours"] == 10.0 and zone["unserved_kwh"] == 1500.0
    assert zone["exposure_cents"] == 675000 and zone["longest_outage_code"] == "OUT-1"
    assert zone["unserved_bases"] == ["mean_load_reading"]
    causes = zone["by_cause"]
    assert isinstance(causes, dict) and causes["grid_failure"]["exposure_cents"] == 675000


def test_outage_exposure_open_outage_assumed_load(store: Store) -> None:
    generator_id = make_generator(store)
    energy.open_outage(
        store,
        code="OUT-2",
        source_id=generator_id,
        event_date="2026-05-31",
        event_time="12:00",
    )
    zone = energy_economics.outage_cost_exposure(store, today=TODAY)["base_vault"]
    # Open to midnight starting today: twelve hours at 60% of 100 kW.
    assert (
        zone["open_outages"] == 1
        and zone["open_outage_hours"] == 12.0
        and (
            zone["unserved_kwh"] == 720.0
            and zone["exposure_cents"] == 324000
            and (zone["open_exposure_cents"] == 324000 and zone["mean_restoration_hours"] is None)
        )
    )
    assert zone["unserved_bases"] == ["assumed_load_factor"]
    causes = zone["by_cause"]
    assert isinstance(causes, dict) and "unstated_open" in causes


def test_maintenance_spend_vs_capacity(store: Store) -> None:
    generator_id = make_generator(store, last_test_date="2026-04-01", last_test_result="pass")
    energy.record_generator_test(
        store,
        code="TEST-F",
        source_id=generator_id,
        load_kw=60.0,
        duration_minutes=30,
        result="fail",
        event_date="2026-05-15",
    )
    energy.record_generator_test(
        store,
        code="TEST-P",
        source_id=generator_id,
        load_kw=60.0,
        duration_minutes=30,
        result="pass",
        event_date="2026-05-20",
    )
    ups_id = make_ups(store)
    energy.record_battery_replacement(store, code="BATT-1", source_id=ups_id)
    ledger = energy_economics.maintenance_spend_vs_capacity(store, today=TODAY)
    generator = ledger["GEN-1"]
    assert (
        generator["generator_tests"] == 2
        and generator["failed_tests"] == 1
        and (generator["test_visit_cents"] == 17000 and generator["failed_followup_cents"] == 22000)
    )
    assert generator["maintenance_spend_cents"] == 39000
    assert generator["spend_cents_per_rated_kw"] == 390.0 and (
        generator["capacity_share_percent"] == 71.4 and generator["spend_share_percent"] == 21.2
    )
    assert generator["test_overdue_days"] == 0
    ups = ledger["UPS-1"]
    assert ups["battery_spend_cents"] == 145000 and ups["maintenance_spend_cents"] == 145000


def test_maintenance_overdue_liability_and_offline_capacity(store: Store) -> None:
    make_generator(store, last_test_date="2026-04-01", last_test_result="pass")
    grid_id = make_grid(store)
    energy.take_into_maintenance(store, grid_id, reason="switchgear inspection")
    ledger = energy_economics.maintenance_spend_vs_capacity(store, today=TODAY)
    # Due 2022-05-01, thirty-one days past at 1200c a day.
    assert ledger["GEN-1"]["test_overdue_days"] == 31
    assert ledger["GEN-1"]["deferred_test_liability_cents"] == 37200 and (
        ledger["GRID-1"]["offline_kw"] == 250.0 and ledger["GRID-1"]["status"] == "maintenance"
    )


def test_replacement_reserve_plant_and_battery_clock(store: Store) -> None:
    make_generator(store)
    make_ups(store)
    ledger = energy_economics.replacement_reserve(store, today=TODAY)
    generator = ledger["GEN-1"]
    assert generator["replacement_cents"] == 9500000 and generator["service_life_years"] == 15
    assert generator["annual_provision_cents"] == 633333 and (
        generator["monthly_provision_cents"] == 52778 and generator["battery"] is None
    )
    ups = ledger["UPS-1"]
    assert ups["replacement_cents"] == 2720000 and ups["annual_provision_cents"] == 272000
    ladder = ups["funding_ladder"]
    assert isinstance(ladder, tuple) and ladder[0] == (1, 272000) and ladder[-1] == (5, 1360000)
    battery = ups["battery"]
    assert isinstance(battery, dict)
    assert battery["life_days"] == 1096 and battery["elapsed_days"] == 1066
    assert (
        battery["days_to_due"] == 30
        and battery["life_elapsed_percent"] == 97.3
        and (
            battery["accrued_cents"] == 141031
            and battery["remaining_cents"] == 3969
            and (battery["daily_accrual_to_fund_cents"] == 132.3 and battery["overdue"] is False)
        )
    )


def test_replacement_reserve_excludes_retired_plant(store: Store) -> None:
    solar_id = make_solar(store)
    energy.retire_source(store, solar_id, reason="array decommissioned")
    assert energy_economics.replacement_reserve(store, today=TODAY) == {}
    # History stays readable in the per-source ledger.
    assert "SOL-1" in energy_economics.source_energy_costs(store)
    with pytest.raises(ValidationError, match="horizon_years"):
        energy_economics.replacement_reserve(store, horizon_years=0)


def test_zone_capacity_economics_redundancy(store: Store) -> None:
    _worked_generator(store)
    make_ups(store)
    make_grid(store)
    ledger = energy_economics.zone_capacity_economics(store, today=TODAY)
    base = ledger["base_vault"]
    assert base["live_sources"] == 2 and base["live_capacity_kw"] == 140.0
    assert base["largest_source_code"] == "GEN-1" and base["firm_capacity_kw"] == 40.0
    assert base["single_point_of_failure"] is False
    by_kind = base["capacity_by_kind_kw"]
    assert isinstance(by_kind, dict) and by_kind["generator"] == 100.0 and by_kind["ups"] == 40.0
    assert base["sources_with_load_readings"] == 1 and base["implied_daily_cents"] == 95040
    site = ledger["whole_site"]
    assert site["single_point_of_failure"] is True and site["firm_capacity_kw"] == 0.0
    assert site["implied_daily_cents"] is None


def test_power_summary_joins_ledgers(store: Store) -> None:
    _worked_generator(store)
    make_ups(store)
    summary = energy_economics.power_economics_summary(store, today=TODAY)
    assert summary["sources"] == 2 and summary["live_sources"] == 2
    assert summary["sources_by_kind"] == {
        "grid": 0,
        "generator": 1,
        "ups": 1,
        "solar": 0,
    }
    assert summary["live_capacity_kw"] == 140.0 and summary["delivered_fuel_cents"] == 82500
    assert summary["burned_fuel_cents"] == 1980 and summary["test_kwh"] == 30.0
    assert summary["site_fuel_cents_per_test_kwh"] == 66.0
    assert summary["tank_inventory_value_cents"] == 146520
    assert summary["annual_replacement_provision_cents"] == 633333 + 272000 and (
        summary["battery_accrued_cents"] == 141031 and summary["batteries_due_within_year"] == 1
    )
    assert summary["maintenance_spend_cents"] == 8500


def test_tariff_validation_refuses_backwards_prices(store: Store) -> None:
    make_generator(store)
    with pytest.raises(ValidationError, match="must not be negative"):
        energy_economics.source_energy_costs(store, PowerTariff(diesel_cents_per_litre=-1))
    with pytest.raises(ValidationError, match="assumed_load_factor"):
        energy_economics.outage_cost_exposure(store, PowerTariff(assumed_load_factor=0.0))
    with pytest.raises(ValidationError, match="must be positive"):
        energy_economics.replacement_reserve(store, PowerTariff(generator_life_years=0))
