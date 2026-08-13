"""Irrigation economics: tariffs, depth rates, leaks, adherence."""

import pytest

from conftest import maker
from sementa import irrigation, irrigation_economics
from sementa.errors import ValidationError
from sementa.store import Store

# Geometry and levels lead the defaults here: this file argues
# about litres over ground, so area and capacity come first.
make_plot = maker(
    irrigation.create_zone,
    area_m2=2000.0,
    target_moisture_max_percent=35.0,
    target_moisture_min_percent=20.0,
    site_kind="orchard",
    location="Block A",
    name="Apple block",
    code="ZONE-A",
)
make_source = maker(
    irrigation.create_tank,
    level_litres=90000.0,
    capacity_litres=100000.0,
    source_kind="tank",
    name="Header tank",
    code="TANK-1",
)
make_regime = maker(
    irrigation.create_schedule,
    "zone_id",
    "tank_id",
    planned_volume_litres=25000.0,
    interval_days=3,
    method="drip",
    end_date="2026-05-31",
    start_date="2026-05-01",
    code="SCH-A",
)
make_watering = maker(
    irrigation.plan_run,
    "zone_id",
    "tank_id",
    planned_volume_litres=10000.0,
    run_date="2026-05-10",
    operator="sam",
    code="RUN-1",
)

WATER = 150
ENERGY = 40
LABOUR = 2500
PRICED = {
    "water_cents_per_m3": WATER,
    "energy_cents_per_m3": ENERGY,
    "labour_cents_per_run": LABOUR,
}


def finish(store: Store, run_id: int, actual: float, day: str) -> None:
    """Walk one planned run through the valve to completion."""
    irrigation.start_run(store, run_id, started_date=day)
    irrigation.complete_run(store, run_id, actual_volume_litres=actual, completed_date=day)


def seed_estate(store: Store) -> dict[str, int]:
    """Two zones, two sources, two regimes, three leaks, readings.

    Zone A (0.2 ha) takes 12 + 8 cubic metres from the tank
    under a 25 m3 promise; zone B (0.5 ha) takes 27 m3 from
    the borehole under a 32 m3 promise, with one failed run.
    A standalone 6 m3 run for B still stands open.
    """
    zone_a = make_plot(store)
    zone_b = make_plot(store, code="ZONE-B", name="Pear block", area_m2=5000.0, location="Block B")
    tank = make_source(store)
    borehole = make_source(
        store,
        code="BORE-1",
        name="Borehole",
        source_kind="borehole",
        capacity_litres=200000.0,
        level_litres=150000.0,
    )
    regime_a = make_regime(store, zone_a, tank)
    regime_b = make_regime(
        store,
        zone_b,
        borehole,
        code="SCH-B",
        planned_volume_litres=32000.0,
        method="sprinkler",
    )
    first = make_watering(store, zone_a, tank, schedule_id=regime_a)
    finish(store, first, 12000.0, "2026-05-10")
    second = make_watering(
        store,
        zone_a,
        tank,
        code="RUN-2",
        planned_volume_litres=8000.0,
        run_date="2026-05-20",
        schedule_id=regime_a,
    )
    finish(store, second, 8000.0, "2026-05-20")
    third = make_watering(
        store,
        zone_b,
        borehole,
        code="RUN-3",
        planned_volume_litres=30000.0,
        run_date="2026-05-12",
        schedule_id=regime_b,
    )
    finish(store, third, 27000.0, "2026-05-12")
    failed = make_watering(
        store,
        zone_b,
        borehole,
        code="RUN-4",
        planned_volume_litres=5000.0,
        run_date="2026-05-18",
        schedule_id=regime_b,
    )
    irrigation.start_run(store, failed, started_date="2026-05-18")
    irrigation.fail_run(store, failed, reason="pump tripped")
    make_watering(
        store,
        zone_b,
        borehole,
        code="RUN-5",
        planned_volume_litres=6000.0,
        run_date="2026-06-05",
    )
    leak_a = irrigation.report_leak(
        store,
        code="LEAK-A",
        location="Block A lateral",
        zone_id=zone_a,
        tank_id=tank,
        severity="high",
        reported_date="2026-05-20",
        estimated_loss_litres=3000.0,
    ).id
    leak_b = irrigation.report_leak(
        store,
        code="LEAK-B",
        location="Block B main",
        zone_id=zone_b,
        severity="medium",
        reported_date="2026-05-10",
        estimated_loss_litres=10000.0,
    ).id
    irrigation.close_leak(store, leak_b, repair_note="replaced coupling", closed_date="2026-05-15")
    leak_c = irrigation.report_leak(
        store,
        code="LEAK-C",
        location="Borehole head",
        tank_id=borehole,
        severity="low",
        reported_date="2026-05-25",
    ).id
    irrigation.repair_leak(store, leak_c, repair_note="reseated seal")
    for code, zone_id, moisture in (
        ("MST-A1", zone_a, 15.0),
        ("MST-A2", zone_a, 28.0),
        ("MST-B1", zone_b, 41.0),
    ):
        irrigation.record_moisture(
            store,
            code=code,
            zone_id=zone_id,
            moisture_percent=moisture,
            reader="sam",
            reading_date="2026-05-31",
        )
    return {
        "zone_a": zone_a,
        "zone_b": zone_b,
        "tank": tank,
        "borehole": borehole,
        "regime_a": regime_a,
        "regime_b": regime_b,
        "leak_a": leak_a,
        "leak_b": leak_b,
        "leak_c": leak_c,
    }


def by_code(rows: list[dict[str, object]], field: str, code: str) -> dict[str, object]:
    """The one row carrying ``code`` in ``field``."""
    return next(row for row in rows if row[field] == code)


def test_zone_delivery_costs_price_depth_and_hectares(store: Store) -> None:
    seed_estate(store)
    rows = irrigation_economics.zone_delivery_costs(store, **PRICED)
    zone_a = by_code(rows, "zone_code", "ZONE-A")
    assert zone_a["delivered_litres"] == 20000.0
    assert zone_a["delivered_m3"] == 20.0
    assert zone_a["water_cents"] == 3000
    assert zone_a["energy_cents"] == 800
    assert zone_a["labour_cents"] == 5000
    assert zone_a["total_cents"] == 8800
    assert zone_a["cents_per_m3"] == 440.0
    assert zone_a["applied_depth_mm"] == 10.0
    assert zone_a["cents_per_hectare_mm"] == 4400.0
    assert zone_a["cents_per_hectare"] == 44000.0
    assert zone_a["unpriced_water_litres"] == 0.0
    zone_b = by_code(rows, "zone_code", "ZONE-B")
    assert zone_b["total_cents"] == 7630
    assert zone_b["cents_per_m3"] == 282.59
    assert zone_b["applied_depth_mm"] == 5.4
    assert zone_b["failed_runs"] == 1
    assert zone_b["open_runs"] == 1
    # Dearest cubic metre first: many small visits beat one big one.
    assert [row["zone_code"] for row in rows] == ["ZONE-A", "ZONE-B"]


def test_unpriced_tariffs_leave_money_none_and_count_quantities(
    store: Store,
) -> None:
    seed_estate(store)
    rows = irrigation_economics.zone_delivery_costs(store)
    zone_a = by_code(rows, "zone_code", "ZONE-A")
    assert zone_a["water_cents"] is None
    assert zone_a["total_cents"] is None
    assert zone_a["cents_per_m3"] is None
    assert zone_a["priced_legs_subtotal_cents"] == 0
    assert zone_a["unpriced_water_litres"] == 20000.0
    assert zone_a["unpriced_energy_litres"] == 20000.0
    assert zone_a["unpriced_labour_visits"] == 2
    partial = irrigation_economics.zone_delivery_costs(store, water_cents_per_m3=WATER)
    priced_a = by_code(partial, "zone_code", "ZONE-A")
    assert priced_a["water_cents"] == 3000
    assert priced_a["total_cents"] is None
    assert priced_a["priced_legs_subtotal_cents"] == 3000
    assert priced_a["cents_per_m3"] is None


def test_negative_tariff_refuses(store: Store) -> None:
    seed_estate(store)
    with pytest.raises(ValidationError, match="water_cents_per_m3"):
        irrigation_economics.zone_delivery_costs(store, water_cents_per_m3=-1)
    with pytest.raises(ValidationError, match="labour_cents_per_run"):
        irrigation_economics.economics_overview(store, labour_cents_per_run=-50)


def test_dry_zone_rates_are_none_not_zero(store: Store) -> None:
    make_plot(store, code="ZONE-DRY", name="Fallow block")
    rows = irrigation_economics.zone_delivery_costs(store, **PRICED)
    assert len(rows) == 1
    assert rows[0]["delivered_litres"] == 0.0
    assert rows[0]["total_cents"] == 0
    assert rows[0]["cents_per_m3"] is None
    assert rows[0]["cents_per_hectare_mm"] is None
    assert rows[0]["cents_per_hectare"] == 0.0


def test_source_comparison_ranks_and_values_standing_water(
    store: Store,
) -> None:
    seed_estate(store)
    rows = irrigation_economics.source_cost_comparison(store, **PRICED)
    assert [row["tank_code"] for row in rows] == ["BORE-1", "TANK-1"]
    borehole, tank = rows
    assert borehole["rank_by_cents_per_m3"] == 1
    assert borehole["cents_per_m3"] == 282.59
    assert borehole["share_of_delivered_percent"] == 57.45
    assert borehole["zones_served"] == 1
    assert borehole["promised_open_litres"] == 6000.0
    assert borehole["promised_water_cents"] == 900
    assert borehole["promised_energy_cents"] == 240
    # 150000 litres stood in the borehole, 27000 flowed out.
    assert borehole["level_litres"] == 123000.0
    assert borehole["standing_water_value_cents"] == 18450
    assert tank["rank_by_cents_per_m3"] == 2
    assert tank["mean_run_litres"] == 10000.0
    assert tank["standing_water_value_cents"] == 10500


def test_schedule_adherence_prices_shortfall_and_wasted_visits(
    store: Store,
) -> None:
    seed_estate(store)
    rows = irrigation_economics.schedule_adherence_cost(store, **PRICED)
    regime_a = by_code(rows, "schedule_code", "SCH-A")
    assert regime_a["adherence_percent"] == 80.0
    assert regime_a["shortfall_litres"] == 5000.0
    assert regime_a["shortfall_value_cents"] == 950
    assert regime_a["excess_litres"] == 0.0
    assert regime_a["window_ended"] is True
    regime_b = by_code(rows, "schedule_code", "SCH-B")
    assert regime_b["adherence_percent"] == 84.38
    assert regime_b["shortfall_value_cents"] == 950
    assert regime_b["failed_runs"] == 1
    assert regime_b["wasted_labour_cents"] == LABOUR
    assert regime_b["deviation_cost_cents"] == 950 + LABOUR
    assert rows[0]["schedule_code"] == "SCH-A"


def test_open_window_reports_remaining_not_shortfall(store: Store) -> None:
    zone_id = make_plot(store)
    tank_id = make_source(store)
    regime = make_regime(
        store,
        zone_id,
        tank_id,
        start_date="2026-05-25",
        end_date="2026-06-20",
        planned_volume_litres=9000.0,
    )
    run_id = make_watering(
        store,
        zone_id,
        tank_id,
        planned_volume_litres=4000.0,
        run_date="2026-05-28",
        schedule_id=regime,
    )
    finish(store, run_id, 4000.0, "2026-05-28")
    rows = irrigation_economics.schedule_adherence_cost(store, **PRICED)
    assert rows[0]["window_ended"] is False
    assert rows[0]["remaining_litres"] == 5000.0
    assert rows[0]["shortfall_litres"] == 0.0
    assert rows[0]["adherence_percent"] == 44.44


def test_leakage_loss_cost_ages_and_unmeasured(store: Store) -> None:
    seed_estate(store)
    rows = irrigation_economics.leakage_loss_cost(store, **PRICED)
    assert [row["leak_code"] for row in rows] == ["LEAK-A", "LEAK-B", "LEAK-C"]
    leak_a = rows[0]
    assert leak_a["age_days"] == 12
    assert leak_a["lost_water_cents"] == 450
    assert leak_a["lost_energy_cents"] == 120
    assert leak_a["repair_labour_cents"] is None
    assert leak_a["pending_repair_labour_cents"] == LABOUR
    assert leak_a["spent_cents"] == 570
    leak_b = rows[1]
    assert leak_b["age_days"] == 5
    assert leak_b["spent_cents"] == 4400
    assert leak_b["pending_repair_labour_cents"] is None
    leak_c = rows[2]
    assert leak_c["loss_measured"] is False
    assert leak_c["estimated_loss_litres"] is None
    assert leak_c["lost_water_cents"] is None
    assert leak_c["spent_cents"] is None
    assert leak_c["priced_legs_subtotal_cents"] == LABOUR


def test_maintenance_by_zone_with_unattributed_row(store: Store) -> None:
    seed_estate(store)
    rows = irrigation_economics.maintenance_cost_by_zone(store, **PRICED)
    zone_b = by_code(rows, "zone_code", "ZONE-B")
    assert zone_b["maintenance_cents"] == 4400
    assert zone_b["maintenance_cents_per_hectare"] == 8800.0
    assert zone_b["closed_leaks"] == 1
    assert zone_b["wet_readings"] == 1
    zone_a = by_code(rows, "zone_code", "ZONE-A")
    assert zone_a["maintenance_cents"] == 570
    assert zone_a["pending_repairs"] == 1
    assert zone_a["pending_repair_labour_cents"] == LABOUR
    assert zone_a["oldest_open_leak_days"] == 12
    assert zone_a["dry_readings"] == 1
    assert zone_a["in_range_readings"] == 1
    assert zone_a["dry_reading_percent"] == 50.0
    stray = by_code(rows, "zone_code", "unattributed")
    assert stray["zone_id"] is None
    assert stray["unmeasured_leaks"] == 1
    assert stray["maintenance_cents"] is None
    assert stray["priced_legs_subtotal_cents"] == LABOUR
    assert rows[-1]["zone_code"] == "unattributed"


def test_seasonal_economics_quarters_delivery_and_loss(store: Store) -> None:
    seed_estate(store)
    zone_id = make_plot(store, code="ZONE-C", name="Plum block", area_m2=1000.0)
    tank_id = make_source(store, code="TANK-2", name="Yard tank")
    early = make_watering(
        store,
        zone_id,
        tank_id,
        code="RUN-Q1",
        run_date="2026-02-10",
        planned_volume_litres=10000.0,
    )
    finish(store, early, 10000.0, "2026-02-10")
    rows = irrigation_economics.seasonal_economics(store, **PRICED)
    assert [row["period"] for row in rows] == ["2026-Q1", "2026-Q2"]
    first, second = rows
    assert first["delivered_m3"] == 10.0
    assert first["total_cents"] == 1500 + 400 + LABOUR
    assert first["loss_percent_of_delivered"] == 0.0
    assert second["delivered_litres"] == 47000.0
    assert second["zones_watered"] == 2
    assert second["measured_loss_litres"] == 13000.0
    assert second["unmeasured_leaks"] == 1
    assert second["loss_percent_of_delivered"] == 27.66
    assert second["lost_water_cents"] is None


def test_economics_overview_totals_and_rankings(store: Store) -> None:
    seed_estate(store)
    overview = irrigation_economics.economics_overview(store, **PRICED)
    assert overview["as_of"] == "2026-06-01"
    assert overview["tariffs_stated"] == 3
    assert overview["delivered_litres"] == 47000.0
    assert overview["total_cents"] == 7050 + 1880 + 7500
    assert overview["cents_per_m3"] == 349.57
    assert overview["promised_open_litres"] == 6000.0
    assert overview["pooled_adherence_percent"] == 82.46
    assert overview["measured_loss_litres"] == 13000.0
    assert overview["unmeasured_leaks"] == 1
    assert overview["maintenance_cents"] is None
    assert overview["maintenance_priced_subtotal_cents"] == 5000
    assert overview["pending_repair_labour_cents"] == LABOUR
    assert overview["wasted_failed_labour_cents"] == LABOUR
    assert overview["dearest_zone_code"] == "ZONE-A"
    assert overview["cheapest_zone_code"] == "ZONE-B"
    assert overview["cheapest_source_code"] == "BORE-1"
    assert overview["dearest_source_code"] == "TANK-1"


def test_overview_without_tariffs_names_no_winner(store: Store) -> None:
    seed_estate(store)
    overview = irrigation_economics.economics_overview(store)
    assert overview["tariffs_stated"] == 0
    assert overview["total_cents"] is None
    assert overview["cents_per_m3"] is None
    assert overview["unpriced_water_litres"] == 47000.0
    assert overview["unpriced_labour_visits"] == 3
    assert overview["dearest_zone_code"] is None
    assert overview["cheapest_source_code"] is None
    assert overview["delivered_m3"] == 47.0
