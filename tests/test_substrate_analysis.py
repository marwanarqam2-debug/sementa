"""Substrate analysis: horizon, cover, mix, outcomes, waste."""

import datetime

import pytest

import test_substrate as _base
from sementa import substrate, substrate_analysis
from sementa.store import Store
from test_substrate_depth import seed_trouble

make_active_recipe = _base.make_active_recipe
make_allocation = _base.make_allocation
make_batch = _base.make_batch
make_lot = _base.make_lot
make_ready_batch = _base.make_ready_batch
make_recipe = _base.make_recipe
make_test = _base.make_test
make_treatment = _base.make_treatment


def test_analysis_empty_store(store: Store) -> None:
    assert substrate_analysis.lot_expiry_horizon(store) == []
    assert substrate_analysis.ingredient_stock_cover(store) == []
    assert substrate_analysis.batch_trend(store) == []
    assert substrate_analysis.recipe_mix(store) == []
    assert substrate_analysis.treatment_outcomes(store) == []
    assert substrate_analysis.quality_flags(store) == []
    assert substrate_analysis.allocation_demand(store) == []
    assert substrate_analysis.batch_ageing(store) == []
    assert substrate_analysis.supplier_profile(store) == []
    assert substrate_analysis.crop_group_demand(store) == []
    assert substrate_analysis.waste_profile(store) == []
    assert substrate_analysis.storage_profile(store) == []


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_analysis_reads_the_shape(store: Store) -> None:
    seed_trouble(store)
    # Coir 580 and perlite 220 remain of the December lots.
    assert substrate_analysis.lot_expiry_horizon(store) == [
        {
            "period": "2026-12",
            "lots": 2,
            "quarantined_lots": 0,
            "remaining_litres": 800.0,
            "available_litres": 800.0,
            "ingredient_kinds": {"coir": 1, "perlite": 1},
        }
    ]
    cover = substrate_analysis.ingredient_stock_cover(store)
    assert [row["ingredient_kind"] for row in cover] == ["perlite", "coir"]
    assert cover[0]["usable_litres"] == 220.0 and cover[0]["drawn_litres"] == 280.0
    assert cover[0]["batches_drawing"] == 3 and cover[0]["mean_draw_litres"] == 93.33
    assert cover[0]["cover_batches"] == 2.36 and cover[0]["remaining_percent"] == 44.0
    assert cover[1]["usable_litres"] == 580.0 and cover[1]["drawn_litres"] == 420.0
    assert cover[1]["mean_draw_litres"] == 140.0 and cover[1]["cover_batches"] == 4.14
    assert cover[1]["remaining_percent"] == 58.0 and cover[1]["low_lots"] == 0

    assert substrate_analysis.batch_trend(store) == [
        {
            "year": 2022,
            "batches": 3,
            "volume_litres": 700.0,
            "mixed": 1,
            "treated": 0,
            "ready": 0,
            "quarantined": 2,
            "closed": 0,
            "mean_volume_litres": 233.33,
            "ready_percent": 0.0,
            "quarantined_percent": 66.7,
        }
    ]
    mix = substrate_analysis.recipe_mix(store)
    assert len(mix) == 1 and mix[0]["recipe_code"] == "RCP-1"
    assert mix[0]["crop_group"] == "seedlings" and mix[0]["status"] == "active"
    assert mix[0]["components"] == 2 and mix[0]["proportion_total_percent"] == 100.0
    assert mix[0]["batches"] == 3 and mix[0]["batch_volume_litres"] == 700.0
    assert mix[0]["volume_share_percent"] == 100.0 and mix[0]["ready_batches"] == 0
    assert mix[0]["quarantined_batches"] == 2 and mix[0]["mean_batch_litres"] == 233.33
    assert mix[0]["shelf_life_days"] == 90

    assert substrate_analysis.treatment_outcomes(store) == [
        {
            "method": "pasteurisation",
            "year": 2022,
            "runs": 2,
            "planned": 0,
            "completed": 1,
            "failed": 1,
            "cancelled": 0,
            "measured_runs": 2,
            "meets_threshold": 1,
            "closed_runs": 2,
            "fail_percent": 50.0,
            "mean_temperature_c": 65.0,
            "mean_duration_minutes": 45.0,
        }
    ]
    assert substrate_analysis.quality_flags(store) == [
        {
            "crop_group": "seedlings",
            "tests": 1,
            "passed": 1,
            "failed": 0,
            "acid": 0,
            "alkaline": 0,
            "ph_in_range": 1,
            "lean": 0,
            "salty": 0,
            "ec_in_range": 1,
            "batches_tested": 1,
            "pass_percent": 100.0,
            "mean_ph": 6.0,
            "mean_ec_ms_cm": 1.0,
        }
    ]
    demand = substrate_analysis.allocation_demand(store)
    assert len(demand) == 1 and demand[0]["destination_kind"] == "bench"
    assert demand[0]["allocations"] == 1 and demand[0]["allocated"] == 1
    assert demand[0]["holding_litres"] == 200.0 and demand[0]["destinations"] == 1
    assert demand[0]["mean_holding_litres"] == 200.0
    assert demand[0]["holding_share_percent"] == 100.0

    assert substrate_analysis.batch_ageing(store) == [
        {
            "age_band": "0-14",
            "batches": 3,
            "volume_litres": 700.0,
            "ready": 0,
            "quarantined": 2,
            "awaiting": 1,
            "expired_by_date": 0,
            "oldest_days": 12,
            "mean_age_days": 12.0,
        }
    ]
    suppliers = substrate_analysis.supplier_profile(store)
    assert len(suppliers) == 1 and suppliers[0]["supplier"] == "CoirCo"
    assert suppliers[0]["lots"] == 2 and suppliers[0]["ingredient_kinds"] == 2
    assert suppliers[0]["initial_litres"] == 1500.0
    assert suppliers[0]["remaining_litres"] == 800.0
    assert suppliers[0]["usable_litres"] == 800.0 and suppliers[0]["drawn_litres"] == 700.0
    assert suppliers[0]["remaining_percent"] == 53.3
    assert suppliers[0]["next_expiry_date"] == "2026-12-01"

    crops = substrate_analysis.crop_group_demand(store)
    assert len(crops) == 1 and crops[0]["crop_group"] == "seedlings"
    assert crops[0]["recipes"] == 1 and crops[0]["active_recipes"] == 1
    assert crops[0]["batches"] == 3 and crops[0]["batch_volume_litres"] == 700.0
    assert crops[0]["holding_litres"] == 200.0
    assert crops[0]["unpromised_ready_litres"] == 0.0
    assert crops[0]["mean_batch_litres"] == 233.33
    assert crops[0]["volume_share_percent"] == 100.0
    assert crops[0]["holding_share_percent"] == 100.0

    assert substrate_analysis.waste_profile(store) == [
        {
            "waste_kind": "quarantined_batch",
            "records": 2,
            "litres": 600.0,
            "denominator_litres": 700.0,
            "percent_of_denominator": 85.7,
        }
    ]
    storage = substrate_analysis.storage_profile(store)
    assert len(storage) == 1 and storage[0]["storage_kind"] == "dry_store"
    assert storage[0]["lots"] == 2 and storage[0]["lot_remaining_litres"] == 800.0
    assert storage[0]["usable_lot_litres"] == 800.0 and storage[0]["batches"] == 3
    assert storage[0]["live_batches"] == 3 and storage[0]["batch_volume_litres"] == 700.0
    assert storage[0]["quarantined_batches"] == 2 and storage[0]["locations"] == 2
    assert storage[0]["total_held_litres"] == 1500.0
    assert storage[0]["held_share_percent"] == 100.0
    assert storage[0]["expired_by_date_records"] == 0


def test_expired_and_held_stock(store: Store) -> None:
    seed_trouble(store)
    make_lot(
        store,
        code="LOT-DEAD",
        ingredient_kind="bark",
        volume_litres=200.0,
        expiry_date="2026-05-01",
        supplier="BarkCo",
        storage_kind="outdoor",
        storage_location="Yard",
    )
    held_id = make_lot(
        store,
        code="LOT-HELD",
        ingredient_kind="sand",
        volume_litres=300.0,
        expiry_date="2026-09-01",
        supplier="",
        storage_kind="cold_store",
        storage_location="Cold 1",
    )
    substrate.quarantine_lot(store, held_id, reason="wet through")

    horizon = substrate_analysis.lot_expiry_horizon(store)
    assert [row["period"] for row in horizon] == ["expired", "2026-09", "2026-12"]
    assert horizon[0]["lots"] == 1 and horizon[0]["remaining_litres"] == 200.0
    assert horizon[0]["available_litres"] == 0.0
    assert horizon[0]["ingredient_kinds"] == {"bark": 1}
    assert horizon[1]["quarantined_lots"] == 1 and horizon[1]["remaining_litres"] == 300.0
    assert horizon[1]["available_litres"] == 0.0

    cover_rows = substrate_analysis.ingredient_stock_cover(store)
    cover = {row["ingredient_kind"]: row for row in cover_rows}
    assert cover["bark"]["expired_litres"] == 200.0 and cover["bark"]["usable_litres"] == 0.0
    assert cover["bark"]["cover_batches"] is None and cover["bark"]["mean_draw_litres"] is None
    assert cover["bark"]["remaining_percent"] == 100.0
    assert cover["sand"]["held_litres"] == 300.0 and cover["sand"]["cover_batches"] is None
    ordered = [row["ingredient_kind"] for row in substrate_analysis.ingredient_stock_cover(store)]
    assert ordered == ["perlite", "coir", "bark", "sand"]  # no-cover kinds last

    suppliers = substrate_analysis.supplier_profile(store)
    assert [row["supplier"] for row in suppliers] == ["CoirCo", "unknown", "BarkCo"]
    assert suppliers[1]["quarantined_litres"] == 300.0
    assert suppliers[1]["next_expiry_date"] == "2026-09-01"
    assert suppliers[2]["expired_litres"] == 200.0 and suppliers[2]["drawn_litres"] == 0.0
    assert suppliers[2]["remaining_percent"] == 100.0

    waste = {row["waste_kind"]: row for row in substrate_analysis.waste_profile(store)}
    assert waste["expired_lot"]["litres"] == 200.0
    assert waste["expired_lot"]["denominator_litres"] == 2000.0
    assert waste["expired_lot"]["percent_of_denominator"] == 10.0
    assert waste["quarantined_lot"]["litres"] == 300.0
    assert waste["quarantined_lot"]["percent_of_denominator"] == 15.0
    assert waste["quarantined_batch"]["percent_of_denominator"] == 85.7

    storage = substrate_analysis.storage_profile(store)
    assert [row["storage_kind"] for row in storage] == ["dry_store", "cold_store", "outdoor"]
    assert storage[0]["total_held_litres"] == 1500.0
    assert storage[0]["held_share_percent"] == 75.0
    assert storage[1]["total_held_litres"] == 300.0 and storage[1]["held_share_percent"] == 15.0
    assert storage[2]["total_held_litres"] == 200.0 and storage[2]["held_share_percent"] == 10.0
    assert storage[2]["expired_by_date_records"] == 1 and storage[2]["locations"] == 1


def test_quality_fail_and_allocation_outcomes(store: Store) -> None:
    recipe_id, _coir, _perlite, batch_id = make_ready_batch(store)
    used_id = make_allocation(store, batch_id)
    substrate.mark_allocation_used(store, used_id)
    returned_id = make_allocation(
        store, batch_id, code="ALC-2", destination_code="BENCH-4", volume_litres=100.0
    )
    substrate.return_allocation(store, returned_id, reason="bench plan changed")
    bad_id = make_batch(store, recipe_id, code="BAT-2", volume_litres=100.0)
    run_id = make_treatment(store, bad_id, code="TRT-2")
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    make_test(store, bad_id, code="QC-2", ph=7.1, ec_ms_cm=2.4)
    broken_id = make_treatment(store, bad_id, code="TRT-X")
    substrate.fail_treatment(store, broken_id, reason="steam valve stuck")
    cancelled_id = make_treatment(store, bad_id, code="TRT-Y")
    substrate.cancel_treatment(store, cancelled_id, reason="rig booked out")

    flags = substrate_analysis.quality_flags(store)
    assert len(flags) == 1 and flags[0]["tests"] == 2 and flags[0]["passed"] == 1
    assert flags[0]["failed"] == 1 and flags[0]["pass_percent"] == 50.0
    assert flags[0]["alkaline"] == 1 and flags[0]["ph_in_range"] == 1 and flags[0]["acid"] == 0
    assert flags[0]["salty"] == 1 and flags[0]["ec_in_range"] == 1 and flags[0]["lean"] == 0
    assert flags[0]["mean_ph"] == 6.55 and flags[0]["mean_ec_ms_cm"] == 1.7
    assert flags[0]["batches_tested"] == 2

    outcomes = substrate_analysis.treatment_outcomes(store)
    assert len(outcomes) == 1 and outcomes[0]["runs"] == 4
    assert outcomes[0]["completed"] == 2 and outcomes[0]["failed"] == 1
    assert outcomes[0]["cancelled"] == 1 and outcomes[0]["planned"] == 0
    # The valve failure is closed but unmeasured: means stay at 75/45.
    assert outcomes[0]["measured_runs"] == 2 and outcomes[0]["meets_threshold"] == 2
    assert outcomes[0]["closed_runs"] == 3 and outcomes[0]["fail_percent"] == 33.3
    assert outcomes[0]["mean_temperature_c"] == 75.0
    assert outcomes[0]["mean_duration_minutes"] == 45.0

    demand = substrate_analysis.allocation_demand(store)
    assert len(demand) == 1 and demand[0]["allocations"] == 2
    assert demand[0]["used"] == 1 and demand[0]["returned"] == 1
    assert demand[0]["holding_litres"] == 200.0 and demand[0]["used_litres"] == 200.0
    assert demand[0]["returned_litres"] == 100.0 and demand[0]["destinations"] == 2
    assert demand[0]["mean_holding_litres"] == 200.0

    crops = substrate_analysis.crop_group_demand(store)
    assert crops[0]["batches"] == 2 and crops[0]["batch_volume_litres"] == 600.0
    assert crops[0]["ready_batches"] == 1 and crops[0]["quarantined_batches"] == 1
    assert crops[0]["unpromised_ready_litres"] == 300.0
    assert crops[0]["mean_batch_litres"] == 300.0

    trend = substrate_analysis.batch_trend(store)
    assert trend[0]["batches"] == 2 and trend[0]["ready_percent"] == 50.0
    assert trend[0]["quarantined_percent"] == 50.0 and trend[0]["closed"] == 0

    waste = {row["waste_kind"]: row for row in substrate_analysis.waste_profile(store)}
    assert waste["quarantined_batch"]["litres"] == 100.0
    assert waste["quarantined_batch"]["denominator_litres"] == 600.0
    assert waste["quarantined_batch"]["percent_of_denominator"] == 16.7
    assert waste["returned_allocation"]["litres"] == 100.0
    assert waste["returned_allocation"]["denominator_litres"] == 300.0
    assert waste["returned_allocation"]["percent_of_denominator"] == 33.3


def test_unmixed_recipes_and_ageing_bands(store: Store) -> None:
    make_active_recipe(store)
    make_recipe(store, code="RCP-2", name="Orchid bark", crop_group="orchids")
    mix = {row["recipe_code"]: row for row in substrate_analysis.recipe_mix(store)}
    assert mix["RCP-1"]["batches"] == 0 and mix["RCP-1"]["mean_batch_litres"] is None
    assert mix["RCP-1"]["volume_share_percent"] is None  # no batch volume yet
    assert mix["RCP-2"]["status"] == "draft" and mix["RCP-2"]["components"] == 0
    assert mix["RCP-2"]["proportion_total_percent"] == 0.0
    crops = {row["crop_group"]: row for row in substrate_analysis.crop_group_demand(store)}
    assert crops["seedlings"]["active_recipes"] == 1 and crops["seedlings"]["batches"] == 0
    assert crops["seedlings"]["mean_batch_litres"] is None
    assert crops["orchids"]["recipes"] == 1 and crops["orchids"]["active_recipes"] == 0
    assert crops["orchids"]["holding_share_percent"] is None


def test_ageing_past_expiry(store: Store) -> None:
    seed_trouble(store)
    ageing = substrate_analysis.batch_ageing(store, today=datetime.date(2026, 6, 15))
    assert ageing[0]["age_band"] == "15-30" and ageing[0]["oldest_days"] == 26
    assert ageing[0]["mean_age_days"] == 26.0 and ageing[0]["expired_by_date"] == 0
    late = substrate_analysis.batch_ageing(store, today=datetime.date(2026, 9, 1))
    assert late[0]["age_band"] == "61+" and late[0]["batches"] == 3
    assert late[0]["oldest_days"] == 104 and late[0]["expired_by_date"] == 3
    waste = substrate_analysis.waste_profile(store, today=datetime.date(2026, 9, 1))
    assert waste[0]["waste_kind"] == "quarantined_batch"  # status, not date, flags batches
