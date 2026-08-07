"""Economics edge branches across fleet, soil, substrate, blending.

The seeded happy ledgers live in the per-domain economics tests;
these cover the rows those ledgers never produce: planned and
cancelled work inside a window, unpriced open jobs, retired
vehicles and recipes, missed schedules, quarantined lots, planned
draws, single-sample gates, and expiry bands near the horizon.
Direct row updates (``poke``) seed only states the public
operations refuse to create, committed so refusals cannot undo them.
"""

import datetime

import pytest

import test_blending as blend_makers
import test_fleet_economics as fleet_makers
import test_soil as soil_makers
import test_substrate_economics as sub_makers
from sementa import blending, fleet, schema_validation, soil, substrate
from sementa import blending_economics as blend_econ
from sementa import fleet_economics as fleet_econ
from sementa import soil_economics as soil_econ
from sementa import substrate_economics as sub_econ
from sementa.errors import ValidationError
from sementa.store import Store
from test_nursery_edges import TODAY, poke


def book(
    store: Store,
    vehicle_id: int,
    driver_id: int,
    code: str,
    start: str,
    end: str,
    hours: float = 4.0,
    purpose_kind: str = "field_work",
) -> int:
    """One booked trip at the stated window; stages are the test's."""
    return fleet.book_trip(
        store,
        code=code,
        vehicle_id=vehicle_id,
        driver_id=driver_id,
        purpose=f"trip {code}",
        purpose_kind=purpose_kind,
        destination="Ridge",
        start_date=start,
        end_date=end,
        passengers=1,
        load_kg=100.0,
        driving_hours_per_day=hours,
    ).id


# ---------------------------------------------------------------- fleet


def test_fleet_window_excludes_planned_and_cancelled(store: Store) -> None:
    vehicle_id, driver_id = fleet_makers.seed_working_pickup(store)
    book(store, vehicle_id, driver_id, "TRIP-E9", "2026-06-10", "2026-06-12")
    free_id = fleet_makers.make_job(
        store,
        vehicle_id,
        code="JOB-E8",
        description="warranty fix",
        kind="electrical",
        reported_date="2026-05-10",
    )
    fleet.complete_job(
        store, free_id, completed_odometer_km=51000, completed_date="2026-05-12"
    )  # completed, but nobody priced it
    cancelled_id = fleet_makers.make_job(
        store,
        vehicle_id,
        code="JOB-E9",
        description="duplicate report",
        reported_date="2026-05-11",
    )
    fleet.cancel_job(store, cancelled_id, reason="reported twice")
    windowed = fleet_econ.kind_cost_per_km(store, since=datetime.date(2026, 5, 4), until=TODAY)
    pickup = next(row for row in windowed if row["kind"] == "pickup")
    assert pickup["distance_km"] == 0  # planned trip is not distance
    assert pickup["fuel_cents"] == 15000  # April fuel outside the window
    assert pickup["workshop_cents"] == 20000  # unpriced and cancelled add nothing
    units = fleet_econ.trip_unit_economics(store)
    assert sum(int(str(row["completed_trips"])) for row in units) == 1


def test_fleet_forecast_unpriced_open_work_and_retired_vehicle(store: Store) -> None:
    vehicle_id = fleet_makers.make_vehicle(store, last_service_date=None)
    fleet_makers.make_job(store, vehicle_id)  # open brake job, no history to price it
    retired_id = fleet_makers.make_vehicle(
        store,
        code="VEH-R1",
        name="Retired pickup",
        registration_plate="SB-2099",
        last_service_date=None,
    )
    fleet.retire_vehicle(store, retired_id, reason="frame cracked")
    rows = fleet_econ.maintenance_cost_forecast(store, today=TODAY)
    assert [row["vehicle_code"] for row in rows] == ["VEH-P1"]  # retired excluded
    assert rows[0]["unpriced_open_jobs"] == 1
    assert rows[0]["open_price_bases"] == {"unpriced": 1}
    assert rows[0]["confidence"] == "none"
    assert rows[0]["services_expected"] == 0  # no due date stated, none invented
    ranking = fleet_econ.replacement_scoring(store, today=TODAY)
    assert [row["vehicle_code"] for row in ranking] == ["VEH-P1"]  # no due date stated
    with pytest.raises(ValidationError, match="contracted_hours_per_week"):
        fleet_econ.driver_hours_utilisation(store, contracted_hours_per_week=0.0)
    with pytest.raises(ValidationError, match="must not be negative"):
        fleet_econ.replacement_scoring(store, weights={"age": -1.0, "odometer": 2.0})


def test_fleet_driver_hours_retired_cancelled_and_outside_window(store: Store) -> None:
    vehicle_id, driver_id = fleet_makers.seed_working_pickup(store)
    narrow = fleet_econ.driver_hours_utilisation(store, today=TODAY, window_days=7)
    assert narrow[0]["actual_hours"] == 0.0  # May trip closed before the window
    assert narrow[0]["planned_hours"] == 0.0
    cancelled_id = book(
        store, vehicle_id, driver_id, "TRIP-E8", "2026-05-20", "2026-05-21", hours=6.0
    )
    fleet.cancel_trip(store, cancelled_id, reason="road closed")
    rows = fleet_econ.driver_hours_utilisation(store, today=TODAY)
    assert rows[0]["planned_hours"] == 15.0  # cancelled booking plans nothing
    fleet.retire_driver(store, driver_id, reason="moved abroad")
    assert fleet_econ.driver_hours_utilisation(store, today=TODAY) == []
    included = fleet_econ.driver_hours_utilisation(store, today=TODAY, include_retired=True)
    assert included[0]["actual_hours"] == 15.0


def test_fleet_replacement_reasons_and_annual_saving(store: Store) -> None:
    _vehicle_id, driver_id = fleet_makers.seed_working_pickup(store)
    dear_id = fleet_makers.make_vehicle(
        store,
        code="VEH-D1",
        name="Thirsty pickup",
        registration_plate="SB-2009",
        manufacture_year=2010,
        last_service_date=None,
    )
    fleet_makers.make_inspection(store, dear_id, code="INSP-D0")
    trip_id = book(
        store,
        dear_id,
        driver_id,
        "TRIP-D1",
        "2026-05-02",
        "2026-05-03",
        hours=2.0,
        purpose_kind="collecting",
    )
    fleet.approve_trip(store, trip_id, approved_by="coordinator")
    fleet.start_trip(store, trip_id, start_odometer_km=50000, started_date="2026-05-02")
    fleet.complete_trip(
        store,
        trip_id,
        end_odometer_km=50100,
        actual_driving_hours=4.0,
        completed_date="2026-05-03",
    )
    fleet_makers.make_fuel(
        store,
        dear_id,
        code="FUEL-D1",
        odometer_km=50100,
        litres=20.0,
        fuel_date="2026-05-04",
        total_cost="200.00",
    )
    for number in (1, 2):
        fleet_makers.make_inspection(
            store,
            dear_id,
            code=f"INSP-D{number}",
            result="fail",
            defects="brakes and lights",
            inspection_date=f"2026-05-1{number}",
            expiry_date="2026-06-15",
        )
    fleet_makers.make_job(
        store,
        dear_id,
        code="JOB-D1",
        description="gearbox noise",
        kind="engine",
        priority="critical",
        reported_date="2026-05-15",
    )
    # Service clocks long past due, odometer near the ceiling.
    poke(
        store,
        "UPDATE fleet_vehicles SET odometer_km = 295000, last_service_odometer_km = 280000,"
        " last_service_date = '2025-06-01', next_service_due_date = '2025-12-01'"
        " WHERE id = ?",
        dear_id,
    )
    ranking = fleet_econ.replacement_scoring(store, today=TODAY)
    dear = ranking[0]
    assert dear["vehicle_code"] == "VEH-D1" and dear["rank"] == 1
    assert int(str(dear["annual_saving_cents"])) > 0  # dearer than its kind median
    reasons = dear["reasons"]
    assert isinstance(reasons, list)
    assert any("cost per km" in item and "fleet median" in item for item in reasons)
    assert any("inspections failed" in item for item in reasons)
    assert any("service overdue" in item for item in reasons)
    assert any("burns" in item and "expected" in item for item in reasons)
    assert any("open job(s), 1 critical" in item for item in reasons)


# ----------------------------------------------------------------- soil


def test_soil_deficit_ranking_excess_micro_in_band_and_unmeasured(store: Store) -> None:
    field_id = soil_makers.make_field(store)
    sample_id = soil_makers.make_received_sample(store, field_id)
    batch_id = soil_makers.make_running_batch(store, sample_id)
    panel_id = soil_makers.make_panel(
        store, sample_id, batch_id, ph=8.5, potassium_mg_kg=200.0, zinc_mg_kg=0.6
    )
    soil.complete_batch(store, batch_id, completed_date="2026-05-11")
    soil.verify_panel(store, panel_id, verified_by="pat", verified_date="2026-05-12")
    plan_id = soil_makers.make_plan(store, panel_id)
    soil_makers.make_line(store, plan_id)  # lime for pH, now above its band
    for kind, target, rate, cost in (
        ("potash_fertiliser", "potassium_mg_kg", 100.0, 50000),
        ("zinc_sulphate", "zinc_mg_kg", 10.0, 20000),
        ("compost", "structure", 500.0, 30000),
        ("epsom_salt", "iron_mg_kg", 20.0, 10000),
    ):
        soil_makers.make_line(
            store,
            plan_id,
            amendment_kind=kind,
            target_analyte=target,
            rate_kg_per_hectare=rate,
            cost_cents=cost,
        )
    ranking = {row["target_analyte"]: row for row in soil_econ.deficiency_correction_ranking(store)}
    assert ranking["ph"]["mean_deficit"] == 1.0  # excess counts as distance
    assert ranking["potassium_mg_kg"]["lines_already_in_band"] == 1
    assert ranking["potassium_mg_kg"]["mean_deficit"] is None
    assert ranking["zinc_mg_kg"]["mean_deficit"] == 0.2  # micro band, below it
    assert ranking["structure"]["lines_already_in_band"] == 1  # no band to miss
    assert ranking["iron_mg_kg"]["lines_already_in_band"] == 1  # unmeasured, not zero
    soil_makers.make_batch(store, code="BAT-P", planned_date="2026-05-20")
    capacity = soil_econ.batch_capacity_economics(store)
    assert capacity["BAT-P"]["run_days"] is None  # planned, never started
    assert capacity["BAT-P"]["panels_per_run_day"] is None
    # Turnaround with the receipt and verification dates lost: the
    # legs those dates would have measured read None, not zero.
    poke(
        store,
        "UPDATE soil_samples SET status = 'collected', received_date = NULL WHERE id = ?",
        sample_id,
    )
    poke(
        store,
        "UPDATE soil_nutrient_panels SET status = 'recorded', verified_by = '',"
        " verified_date = NULL WHERE id = ?",
        panel_id,
    )
    overall = soil_econ.panel_turnaround_economics(store)["overall"]
    assert isinstance(overall, dict)
    assert overall["mean_transit_days"] is None
    assert overall["mean_sample_to_verified_days"] is None
    assert overall["verified_panels"] == 0


def test_soil_resampling_late_missed_and_cancelled(store: Store) -> None:
    field_id = soil_makers.make_field(store)
    late_id = soil_makers.make_schedule(store, field_id, code="SCH-L", due_date="2026-05-01")
    late_sample = soil_makers.make_sample(store, field_id, code="SMP-L", sampled_date="2026-05-10")
    soil.complete_schedule(store, late_id, sample_id=late_sample, today=datetime.date(2026, 5, 12))
    missed_id = soil_makers.make_schedule(store, field_id, code="SCH-M", due_date="2026-05-01")
    soil.miss_schedule(store, missed_id, reason="season passed unsampled")
    cancelled_id = soil_makers.make_schedule(store, field_id, code="SCH-C", due_date="2026-05-01")
    soil.cancel_schedule(store, cancelled_id, reason="field rested")
    value = soil_econ.resampling_compliance_value(store, today=TODAY)
    assert value["completed"] == 1 and value["completed_late"] == 1
    assert value["completed_on_time"] == 0
    assert value["mean_late_days"] == 11.0
    assert value["missed"] == 1 and value["cancelled"] == 1
    # Missed obligation still prices its overdue risk: 31 days on
    # 12.5 hectares at the default 40 cents per hectare-day.
    assert value["overdue_risk_cents"] == round(12.5 * 31 * 40)
    group = value["by_crop_group"]["cereals"]  # type: ignore[index]
    assert group["missed"] == 1


# ------------------------------------------------------------ substrate


def test_substrate_retired_recipe_and_shock_validation(store: Store) -> None:
    sub_makers.seed_store(store)
    draft = next(row for row in substrate.list_recipes(store, limit=100) if row.code == "RCP-E2")
    substrate.retire_recipe(store, draft.id, reason="sand mix abandoned")
    codes = [row["recipe_code"] for row in sub_econ.recipe_cost_per_litre(store, sub_makers.PRICES)]
    assert codes == ["RCP-E1"]  # retired recipes leave the price list
    with_retired = sub_econ.recipe_cost_per_litre(store, sub_makers.PRICES, include_retired=True)
    assert {row["recipe_code"] for row in with_retired} == {"RCP-E1", "RCP-E2"}
    exposure = sub_econ.ingredient_price_exposure(store, sub_makers.PRICES, today=TODAY)
    assert "sand" not in {row["ingredient_kind"] for row in exposure}
    with pytest.raises(ValidationError, match="shocks_percent"):
        sub_econ.ingredient_price_exposure(store, sub_makers.PRICES, shocks_percent=[])
    with pytest.raises(ValidationError, match="shocks_percent"):
        sub_econ.ingredient_price_exposure(store, sub_makers.PRICES, shocks_percent=[-100.0])


def test_substrate_batch_buckets_expiry_and_inventory_trouble(store: Store) -> None:
    recipe_id = sub_makers.seed_store(store)
    mixed_id = sub_makers.make_batch(
        store, recipe_id, code="BAT-E3", volume_litres=100.0, mixed_date="2026-05-21"
    )
    held_id = sub_makers.make_batch(
        store, recipe_id, code="BAT-E4", volume_litres=100.0, mixed_date="2026-05-21"
    )
    substrate.quarantine_batch(store, held_id, reason="fungus gnats")
    rows = {
        row["batch_code"]: row
        for row in sub_econ.batch_yield_loss(store, sub_makers.PRICES, today=TODAY)
    }
    assert rows["BAT-E3"]["in_process_litres"] == 100.0  # mixed, treatment owed
    assert rows["BAT-E4"]["at_risk_litres"] == 100.0  # quarantined remainder
    assert mixed_id != held_id
    # Trouble stock: an unpriced kind near expiry, a depleted lot,
    # and a quarantined lot beside the usable shelves.
    sub_makers.make_lot(
        store,
        code="LOT-E-SAND",
        ingredient_kind="sand",
        volume_litres=50.0,
        expiry_date="2026-06-20",
        supplier="SandCo",
    )
    zero_id = sub_makers.make_lot(
        store,
        code="LOT-E-ZERO",
        ingredient_kind="peat",
        volume_litres=10.0,
        expiry_date="2026-06-10",
        supplier="PeatCo",
    )
    substrate.record_lot_remaining(store, zero_id, remaining_volume_litres=0.0)
    bark = next(row for row in substrate.list_lots(store, limit=100) if row.code == "LOT-E-BARK")
    substrate.quarantine_lot(store, bark.id, reason="wet and clumped")
    ready = next(row for row in substrate.list_batches(store, limit=100) if row.code == "BAT-E1")
    sub_makers.make_allocation(
        store, ready.id, code="ALC-E9", volume_litres=250.0, allocated_date="2026-05-28"
    )  # promises the last unpromised litres: no remainder at risk
    writeoff = sub_econ.expiry_writeoff_value(
        store, sub_makers.PRICES, today=TODAY, horizon_days=90
    )
    assert writeoff["unpriced_ingredients"] == ["sand"]
    immediate = sub_econ.expiry_writeoff_value(
        store, sub_makers.PRICES, today=TODAY, horizon_days=0
    )
    assert immediate["at_risk_batch_litres"] == 0.0  # live batches expire later
    partial = sub_econ.expiry_writeoff_value(store, {"coir": 40.0}, today=TODAY)
    assert "perlite" in partial["unpriced_ingredients"]  # type: ignore[operator]
    assert partial["unpriced_recipes"] == ["RCP-E1"]
    valuation = sub_econ.inventory_valuation(store, sub_makers.PRICES, today=TODAY)
    kinds = {row["ingredient_kind"]: row for row in valuation["ingredients"]}  # type: ignore[union-attr]
    assert kinds["bark"]["quarantined_litres"] == 200.0
    assert kinds["sand"]["usable_litres"] == 50.0
    assert kinds["sand"]["usable_cents"] is None  # unpriced, stated as such
    assert valuation["unpriced_ingredients"] == ["sand"]
    unpriced = sub_econ.inventory_valuation(store, {"coir": 40.0}, today=TODAY)
    assert int(str(unpriced["unpriced_live_batches"])) >= 1


# ------------------------------------------------------------- blending


def test_blending_planned_draw_exposure_and_orphaned_draw(store: Store) -> None:
    recipe_id, lot_ids = blend_makers.make_active_recipe(store)
    blend_makers.make_run(store, recipe_id)
    exposure = blend_econ.component_lot_exposure(store)
    assert exposure["LOT-A"]["planned_open_kg"] == 60.0
    assert exposure["LOT-A"]["planned_open_cents"] == 24000
    assert exposure["LOT-B"]["planned_open_cents"] == 12000
    # The same lot primary in a second recipe: one role, two recipes.
    second_id = blend_makers.make_recipe(store, code="RCP-2")
    for lot_id, share, role, price, order in (
        (lot_ids[0], 55.0, "primary", 450, 1),
        (lot_ids[1], 45.0, "secondary", 320, 2),
    ):
        blending.add_component(
            store,
            recipe_id=second_id,
            seed_lot_id=lot_id,
            proportion_percent=share,
            component_role=role,
            unit_cost_cents_per_kg=price,
            sequence=order,
        )
    exposure = blend_econ.component_lot_exposure(store)
    assert exposure["LOT-A"]["component_roles"] == ["primary"]
    assert exposure["LOT-A"]["recipe_count"] == 2
    summary = blend_econ.blend_economics_summary(store, today=TODAY)
    assert summary["standing_decisions"] == {"release": 0, "quarantine": 0, "reject": 0}
    assert blend_econ.rejected_write_off_cost(store) == {}  # nothing has ended
    assert blend_econ.release_expiry_value_at_risk(store, today=TODAY) == {}
    # Components removed under a planned run: its draws price
    # against no formulation entry and are skipped, not crashed on.
    poke(
        store,
        "UPDATE blend_components SET status = 'removed', status_reason = 'identity doubted'"
        " WHERE seed_lot_id = ?",
        lot_ids[0],
    )
    exposure = blend_econ.component_lot_exposure(store)
    assert list(exposure) == ["LOT-B"]


def test_blending_single_sample_gate_has_no_cv(store: Store) -> None:
    run_id = blend_makers.make_blended_run(store)
    blend_makers.add_verified_samples(store, run_id, markers=(60.0,))
    line = blend_econ.homogeneity_failure_cost(store)["RUN-1"]
    assert line["verified_samples"] == 1 and line["cv_percent"] is None
    assert line["gate_breached"] is False


def test_blending_zero_marker_gate_has_no_cv(store: Store) -> None:
    run_id = blend_makers.make_blended_run(store)
    blend_makers.add_verified_samples(store, run_id, markers=(0.0, 0.0))
    line = blend_econ.homogeneity_failure_cost(store)["RUN-1"]
    assert line["cv_percent"] is None  # a zero mean divides nothing
    assert line["gate_breached"] is True  # both samples failed outright
    assert line["failed_samples"] == 2


def test_blending_release_expiry_bands_and_quarantine(store: Store) -> None:
    run_id, release_id = blend_makers.make_released_run(store)
    within_30 = blend_econ.release_expiry_value_at_risk(store, today=datetime.date(2026, 10, 25))[
        "RUN-1"
    ]
    assert within_30["expiry_band"] == "within_30_days"
    within_90 = blend_econ.release_expiry_value_at_risk(store, today=datetime.date(2026, 9, 1))[
        "RUN-1"
    ]
    assert within_90["expiry_band"] == "within_90_days"
    assert int(str(within_30["value_at_risk_cents"])) > int(str(within_90["value_at_risk_cents"]))
    blending.supersede_release(store, release_id, reason="evidence questioned")
    blend_makers.make_release(
        store,
        run_id,
        code="REL-2",
        decision="quarantine",
        rationale="variance over ceiling",
        decision_date="2026-05-26",
    )
    assert blend_econ.release_expiry_value_at_risk(store, today=TODAY) == {}


# ------------------------------------------------------ schema validation


def test_schema_validation_coercion_edges() -> None:
    schema = (
        schema_validation.FieldSpec("code", max_length=4),
        schema_validation.FieldSpec("seeds", kind="integer", minimum=1),
        schema_validation.FieldSpec("viable", kind="boolean"),
        schema_validation.FieldSpec("weight", kind="number", minimum=0.5),
    )
    result = schema_validation.validate_row(
        schema,
        {"code": "TOOLONG", "seeds": "many", "viable": "no", "weight": "0.25"},
        line=7,
    )
    assert not result.ok
    messages = {error.field: error.message for error in result.errors}
    assert "longer than 4 characters" in messages["code"]
    assert "must be a whole number" in messages["seeds"]
    assert "must be at least 0.5" in messages["weight"]
    assert result.values == {"viable": False}  # the one clean cell coerces
    clean = schema_validation.validate_row(
        schema,
        {"code": "LOT1", "seeds": "10", "viable": "yes", "weight": "1.5"},
        line=8,
    )
    assert clean.ok and clean.values["viable"] is True
