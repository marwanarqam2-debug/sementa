"""Substrate economics: recipe cost, exposure, yield, write-off."""

import datetime

import pytest

from conftest import maker
from sementa import substrate, substrate_economics
from sementa.errors import ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)
PRICES = {"coir": 40.0, "perlite": 90.0, "bark": 25.0, "peat": 30.0}

make_recipe = maker(
    substrate.create_recipe,
    code="RCP-E1",
    name="Seedling coir perlite",
    crop_group="seedlings",
    shelf_life_days=90,
)
make_component = maker(
    substrate.add_component, "recipe_id", ingredient_kind="coir", proportion_percent=60.0
)
make_lot = maker(
    substrate.receive_lot,
    code="LOT-E-COIR",
    ingredient_kind="coir",
    volume_litres=900.0,
    expiry_date="2026-12-01",
    supplier="CoirWorks",
    received_date="2026-05-01",
    storage_location="Bay 4",
)
make_batch = maker(
    substrate.mix_batch,
    "recipe_id",
    code="BAT-E1",
    volume_litres=500.0,
    mixed_date="2026-05-20",
    storage_location="Bay 4",
)
make_allocation = maker(
    substrate.allocate_batch,
    "batch_id",
    code="ALC-E1",
    destination_code="BENCH-3",
    volume_litres=200.0,
    allocated_date="2026-05-23",
)


def seed_store(store: Store) -> int:
    """Active recipe, stocked lots, one ready and one disposed batch."""
    recipe_id = make_recipe(store)
    make_component(store, recipe_id)
    make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.0)
    substrate.activate_recipe(store, recipe_id)
    draft_id = make_recipe(store, code="RCP-E2", name="Bark sand draft")
    make_component(store, draft_id, ingredient_kind="bark", proportion_percent=50.0)
    make_component(store, draft_id, ingredient_kind="sand", proportion_percent=50.0)
    make_lot(store)
    make_lot(
        store,
        code="LOT-E-PER",
        ingredient_kind="perlite",
        volume_litres=500.0,
        expiry_date="2026-07-15",
        supplier="PerliteCo",
    )
    make_lot(
        store,
        code="LOT-E-BARK",
        ingredient_kind="bark",
        volume_litres=200.0,
        expiry_date="2026-06-20",
        supplier="BarkCo",
    )
    peat_id = make_lot(
        store,
        code="LOT-E-PEAT",
        ingredient_kind="peat",
        volume_litres=100.0,
        expiry_date="2026-03-01",
        supplier="PeatCo",
        received_date="2026-01-01",
    )
    substrate.expire_lot(store, peat_id, reason="past expiry, dried out")
    batch_id = make_batch(store, recipe_id)
    treatment_id = substrate.plan_treatment(
        store,
        batch_id=batch_id,
        code="TRT-E1",
        planned_date="2026-05-21",
        method="pasteurisation",
        operator="sam",
    ).id
    substrate.complete_treatment(store, treatment_id, temperature_c=75.0, duration_minutes=45)
    substrate.record_quality_test(
        store,
        batch_id=batch_id,
        code="QC-E1",
        ph=6.0,
        ec_ms_cm=1.0,
        tester="sam",
        test_date="2026-05-22",
    )
    used_id = make_allocation(store, batch_id)
    substrate.mark_allocation_used(store, used_id, used_date="2026-05-25")
    returned_id = make_allocation(store, batch_id, code="ALC-E2", volume_litres=100.0)
    substrate.return_allocation(
        store, returned_id, reason="bench freed", returned_date="2026-05-27"
    )
    cancelled_id = make_allocation(store, batch_id, code="ALC-E3", volume_litres=50.0)
    substrate.cancel_allocation(
        store, cancelled_id, reason="trial dropped", cancelled_date="2026-05-24"
    )
    make_allocation(store, batch_id, code="ALC-E4", volume_litres=50.0)
    spoiled_id = make_batch(
        store, recipe_id, code="BAT-E2", volume_litres=100.0, mixed_date="2026-05-21"
    )
    substrate.quarantine_batch(store, spoiled_id, reason="fungus gnats throughout")
    substrate.dispose_batch(store, spoiled_id, reason="not salvageable")
    return recipe_id


def test_recipe_cost_per_litre_and_unpriced_draft(store: Store) -> None:
    seed_store(store)
    rows = substrate_economics.recipe_cost_per_litre(store, PRICES)
    priced, draft = rows[0], rows[1]
    assert priced["recipe_code"] == "RCP-E1"
    assert priced["cost_cents_per_litre"] == 60.0
    assert priced["normalised_cents_per_litre"] == 60.0
    assert priced["cost_cents_per_batch"] == 60000
    assert priced["dominant_ingredient"] == "perlite"
    assert priced["dominant_cost_share_percent"] == 60.0
    assert priced["volume_mixed_litres"] == 600.0
    assert priced["historical_ingredient_cents"] == 36000
    breakdown = priced["breakdown"]
    assert isinstance(breakdown, list)
    assert breakdown[0]["contribution_cents_per_litre"] == 36.0
    assert draft["recipe_code"] == "RCP-E2"
    assert draft["cost_cents_per_litre"] is None
    assert draft["unpriced_ingredients"] == ["sand"]
    assert draft["priced_coverage_percent"] == 50.0
    with pytest.raises(ValidationError, match="unknown ingredient"):
        substrate_economics.recipe_cost_per_litre(store, {"moon_dust": 1.0})
    with pytest.raises(ValidationError, match="must not be negative"):
        substrate_economics.recipe_cost_per_litre(store, {"coir": -1.0})
    with pytest.raises(ValidationError, match="positive"):
        substrate_economics.recipe_cost_per_litre(store, PRICES, batch_litres=0)


def test_recipe_price_tornado_ranks_perlite_first(store: Store) -> None:
    seed_store(store)
    rows = substrate_economics.recipe_price_tornado(store, PRICES, shock_percent=10.0)
    assert [row["ingredient_kind"] for row in rows] == ["perlite", "coir"]
    assert rows[0]["delta_cents_per_litre"] == 3.6
    assert rows[0]["shocked_cents_per_litre"] == 63.6
    assert rows[0]["delta_percent_of_recipe_cost"] == 6.0
    assert rows[1]["delta_cents_per_litre"] == 2.4
    only = substrate_economics.recipe_price_tornado(store, PRICES, recipe_code="RCP-E1")
    assert len(only) == 2
    with pytest.raises(ValidationError, match="not fully priced"):
        substrate_economics.recipe_price_tornado(store, PRICES, recipe_code="RCP-E2")
    with pytest.raises(ValidationError, match="at or below zero"):
        substrate_economics.recipe_price_tornado(store, PRICES, shock_percent=-100.0)


def test_ingredient_price_exposure_stock_plus_annual_draw(store: Store) -> None:
    seed_store(store)
    rows = {
        row["ingredient_kind"]: row
        for row in substrate_economics.ingredient_price_exposure(store, PRICES, today=TODAY)
    }
    perlite = rows["perlite"]
    assert perlite["usable_stock_litres"] == 260.0
    assert perlite["drawn_litres_total"] == 240.0
    assert perlite["annualised_draw_litres"] == 2920.0
    assert perlite["annual_spend_cents"] == 262800
    assert perlite["exposure_base_cents"] == 286200
    assert perlite["exposure_share_percent"] == 58.2
    scenarios = perlite["scenarios"]
    assert isinstance(scenarios, dict)
    assert scenarios["+25%"]["delta_cents"] == 71550
    coir = rows["coir"]
    assert coir["exposure_base_cents"] == 200800
    assert coir["live_recipes_using"] == 1
    assert coir["mean_proportion_percent"] == 60.0
    assert rows["sand"]["priced"] is False
    assert rows["sand"]["exposure_base_cents"] is None
    ordered = substrate_economics.ingredient_price_exposure(store, PRICES, today=TODAY)
    assert ordered[0]["ingredient_kind"] == "perlite"
    assert ordered[-1]["ingredient_kind"] == "sand"


def test_batch_yield_loss_buckets_never_double_count(store: Store) -> None:
    seed_store(store)
    rows = {
        row["batch_code"]: row
        for row in substrate_economics.batch_yield_loss(store, PRICES, today=TODAY)
    }
    ready = rows["BAT-E1"]
    assert ready["used_litres"] == 200.0
    assert ready["allocated_litres"] == 50.0
    assert ready["available_litres"] == 250.0
    assert ready["written_off_litres"] == 0.0
    assert ready["yield_percent"] == 40.0
    assert ready["used_of_promised_percent"] == 50.0
    assert ready["batch_value_cents"] == 30000
    spoiled = rows["BAT-E2"]
    assert spoiled["written_off_litres"] == 100.0
    assert spoiled["loss_percent"] == 100.0
    assert spoiled["written_off_value_cents"] == 6000
    by_recipe = substrate_economics.batch_yield_by_recipe(store, PRICES)
    assert len(by_recipe) == 1
    rollup = by_recipe[0]
    assert rollup["volume_litres"] == 600.0
    assert rollup["yield_percent"] == 33.3
    assert rollup["loss_percent"] == 16.7
    assert rollup["worst_batch"] == "BAT-E2"
    unpriced = substrate_economics.batch_yield_loss(store, today=TODAY)
    assert unpriced[0]["batch_value_cents"] is None


def test_allocation_fulfilment_rates_closed_only(store: Store) -> None:
    seed_store(store)
    rows = substrate_economics.allocation_fulfilment_rates(store, today=TODAY)
    assert len(rows) == 1
    bench = rows[0]
    assert bench["group"] == "bench"
    assert bench["promised_litres"] == 400.0
    assert bench["fulfilment_volume_percent"] == 57.1
    assert bench["fulfilment_count_percent"] == 33.3
    assert bench["return_volume_percent"] == 28.6
    assert bench["cancellation_volume_percent"] == 14.3
    assert bench["median_days_to_close"] == 2
    assert bench["still_allocated_litres"] == 50.0
    assert bench["stranded_allocations"] == 0
    by_recipe = substrate_economics.allocation_fulfilment_rates(
        store, today=TODAY, group_by="recipe_code"
    )
    assert by_recipe[0]["group"] == "RCP-E1"
    with pytest.raises(ValidationError, match="group_by"):
        substrate_economics.allocation_fulfilment_rates(store, group_by="supplier")


def test_expiry_writeoff_and_inventory_valuation(store: Store) -> None:
    seed_store(store)
    writeoff = substrate_economics.expiry_writeoff_value(
        store, PRICES, today=TODAY, horizon_days=90
    )
    assert writeoff["realised_lot_cents"] == 3000
    assert writeoff["realised_batch_cents"] == 6000
    assert writeoff["realised_total_cents"] == 9000
    assert writeoff["at_risk_lot_cents"] == 28400
    assert writeoff["at_risk_batch_cents"] == 15000
    assert writeoff["at_risk_total_cents"] == 43400
    assert writeoff["unpriced_ingredients"] == []
    valuation = substrate_economics.inventory_valuation(store, PRICES, today=TODAY)
    assert valuation["usable_stock_cents"] == 54000
    assert valuation["expired_cents"] == 3000
    assert valuation["live_batch_cents"] == 30000
    assert valuation["media_capital_cents"] == 84000
    suppliers = valuation["usable_by_supplier"]
    assert isinstance(suppliers, list)
    assert suppliers[0]["supplier"] == "CoirCo"
    with pytest.raises(ValidationError, match="must not be negative"):
        substrate_economics.expiry_writeoff_value(store, PRICES, horizon_days=-1)


def test_overview_and_empty_store(store: Store) -> None:
    overview = substrate_economics.economics_overview(store, PRICES, today=TODAY)
    assert overview["dearest_recipe"] is None
    assert overview["overall_yield_percent"] is None
    assert overview["realised_writeoff_cents"] == 0
    seed_store(store)
    overview = substrate_economics.economics_overview(store, PRICES, today=TODAY)
    assert overview["dearest_recipe"] == "RCP-E1"
    assert overview["unpriced_recipes"] == ["RCP-E2"]
    assert overview["largest_price_exposure"] == "perlite"
    assert overview["overall_yield_percent"] == 33.3
    assert overview["overall_loss_percent"] == 16.7
    assert overview["media_capital_cents"] == 84000
