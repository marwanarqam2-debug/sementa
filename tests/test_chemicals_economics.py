"""Chemical economics: fate partition, caller tariffs, honest None.

The seeded shelf, frozen at 2022-06-01: tetrazolium (g) received
180 across four batches -- 40 drawn, 60 fresh, 50 expired on the
shelf, 20 quarantined, 10 disposed; ethanol (ml) received 1000,
250 drawn and 750 fresh; agar (kg) registered with no batches.
Every cent below is priced by hand from those quantities.
"""

import datetime

import pytest

from conftest import maker
from sementa import chemicals, chemicals_economics
from sementa.errors import ValidationError
from sementa.store import Store

make_product = maker(
    chemicals.register_product,
    code="CHEM-TTC",
    name="Tetrazolium chloride",
    cas_number="298-96-4",
    hazard_class="irritant",
    storage_zone="desiccator",
    unit="g",
    reorder_level=80.0,
    sds_reference="SDS-TTC-2026",
)

make_batch = maker(
    chemicals.receive_batch,
    "product_id",
    code="CHEM-B1",
    lot_reference="LOT-8841",
    quantity_received=100.0,
    received_date="2026-01-01",
    expiry_date="2026-12-01",
)


def seed_shelf(store: Store) -> dict[str, int]:
    """TTC in four fates, ethanol partly drawn, agar empty."""
    ttc = int(make_product(store))  # type: ignore[arg-type]
    drawn = int(make_batch(store, ttc))  # type: ignore[arg-type]
    chemicals.open_batch(store, drawn, opened_date="2026-02-01")
    chemicals.consume(store, drawn, amount=40.0)
    expired = int(  # type: ignore[arg-type]
        make_batch(
            store,
            ttc,
            code="CHEM-B2",
            quantity_received=50.0,
            received_date="2026-03-01",
            expiry_date="2026-05-01",
        )
    )
    held = int(  # type: ignore[arg-type]
        make_batch(
            store,
            ttc,
            code="CHEM-B3",
            quantity_received=20.0,
            received_date="2026-04-01",
            expiry_date="2027-01-01",
        )
    )
    chemicals.quarantine_batch(store, held, reason="supplier recall")
    binned = int(  # type: ignore[arg-type]
        make_batch(
            store,
            ttc,
            code="CHEM-B4",
            quantity_received=10.0,
            received_date="2022-01-15",
            expiry_date="2026-04-01",
        )
    )
    chemicals.dispose_expired(store, binned, reason="expired, waste route")
    ethanol = int(  # type: ignore[arg-type]
        make_product(
            store,
            code="CHEM-ETOH",
            name="Ethanol 96%",
            cas_number="64-17-5",
            hazard_class="flammable",
            storage_zone="flammables_cabinet",
            unit="ml",
            reorder_level=1000.0,
        )
    )
    spirit = int(  # type: ignore[arg-type]
        make_batch(
            store,
            ethanol,
            code="CHEM-B5",
            quantity_received=1000.0,
            received_date="2026-05-01",
            expiry_date="2027-05-01",
        )
    )
    chemicals.open_batch(store, spirit, opened_date="2026-05-02")
    chemicals.consume(store, spirit, amount=250.0)
    agar = int(  # type: ignore[arg-type]
        make_product(
            store,
            code="CHEM-AGAR",
            name="Agar powder",
            cas_number="",
            hazard_class="none",
            storage_zone="general_store",
            unit="kg",
            reorder_level=0.0,
            sds_reference="",
        )
    )
    return {"ttc": ttc, "ethanol": ethanol, "agar": agar, "expired": expired}


def row_for(rows: list[dict[str, object]], key: str, value: object) -> dict[str, object]:
    """The one report row whose key matches, failing loudly if absent."""
    return next(row for row in rows if row[key] == value)


def test_shelf_valuation_prices_each_fate_apart(store: Store) -> None:
    seed_shelf(store)
    rows = chemicals_economics.shelf_valuation(store, shelf_value_cents_per_unit=10)
    assert [row["product_code"] for row in rows] == ["CHEM-ETOH", "CHEM-TTC", "CHEM-AGAR"]
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["fresh_quantity"] == 60.0 and ttc["expired_quantity"] == 50.0
    assert ttc["quarantined_quantity"] == 20.0 and ttc["on_shelf_quantity"] == 130.0
    assert ttc["fresh_value_cents"] == 600 and ttc["expired_value_cents"] == 500
    assert ttc["quarantined_value_cents"] == 200 and ttc["shelf_value_cents"] == 1300
    assert ttc["fresh_share_percent"] == 46.2 and ttc["fresh_cents_per_unit"] == 10.0
    assert ttc["next_fresh_expiry"] == "2026-12-01" and ttc["as_of"] == "2026-06-01"
    agar = row_for(rows, "product_code", "CHEM-AGAR")
    assert agar["shelf_value_cents"] == 0 and agar["fresh_share_percent"] is None
    assert agar["fresh_cents_per_unit"] is None and agar["next_fresh_expiry"] is None


def test_batch_fate_ledger_partitions_every_delivery(store: Store) -> None:
    seed_shelf(store)
    rows = chemicals_economics.batch_fate_ledger(
        store, fate_value_cents_per_unit=10, fate_disposal_cents_per_batch=700
    )
    assert len(rows) == 5
    for row in rows:
        fates = sum(
            float(str(row[key]))
            for key in (
                "drawn_quantity",
                "fresh_quantity",
                "expired_quantity",
                "quarantined_quantity",
                "disposed_quantity",
            )
        )
        assert fates == row["quantity_received"]
    first = row_for(rows, "batch_code", "CHEM-B1")
    assert first["drawn_quantity"] == 40.0 and first["fresh_quantity"] == 60.0
    assert first["received_value_cents"] == 1000 and first["waste_events"] == 0
    assert first["disposal_handling_cents"] == 0 and first["cabinet_days_held"] == 151
    assert first["days_to_expiry"] == 183 and first["waste_share_percent"] == 0.0
    expired = row_for(rows, "batch_code", "CHEM-B2")
    assert expired["expired_value_cents"] == 500 and expired["waste_events"] == 1
    assert expired["disposal_handling_cents"] == 700 and expired["days_to_expiry"] == -31
    binned = row_for(rows, "batch_code", "CHEM-B4")
    assert binned["disposed_quantity"] == 10.0 and binned["cabinet_days_held"] is None


def test_expiry_waste_cost_adds_value_and_handling(store: Store) -> None:
    seed_shelf(store)
    rows = chemicals_economics.expiry_waste_cost(
        store, waste_value_cents_per_unit=10, waste_disposal_cents_per_batch=700
    )
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["quantity_received"] == 180.0 and ttc["waste_quantity"] == 60.0
    assert ttc["waste_value_cents"] == 600 and ttc["disposal_handling_cents"] == 1400
    assert ttc["waste_total_cents"] == 2000 and ttc["waste_share_percent"] == 33.3
    assert ttc["batches_awaiting_disposal"] == 1 and ttc["batches_disposed"] == 1
    assert ttc["waste_cents_per_received_unit"] == 11.11
    assert ttc["mean_waste_quantity_per_waste_batch"] == 30.0
    assert ttc["median_waste_quantity_per_waste_batch"] == 30.0
    assert ttc["mean_days_past_expiry"] == 31.0 and ttc["median_days_past_expiry"] == 31.0
    agar = row_for(rows, "product_code", "CHEM-AGAR")
    assert agar["waste_total_cents"] == 0 and agar["waste_share_percent"] is None
    assert agar["waste_cents_per_received_unit"] is None
    assert agar["mean_waste_quantity_per_waste_batch"] is None


def test_cabinet_occupancy_counts_batch_days_per_zone(store: Store) -> None:
    seed_shelf(store)
    rows = chemicals_economics.cabinet_occupancy_cost(
        store, cabinet_cents_per_batch_day=2, cabinet_value_cents_per_unit=10
    )
    assert len(rows) == 5
    assert rows[0]["storage_zone"] == "flammables_cabinet"
    desiccator = row_for(rows, "storage_zone", "desiccator")
    assert desiccator["batches_on_shelf"] == 3 and desiccator["batch_days_held"] == 304
    assert desiccator["occupancy_cents"] == 608 and desiccator["shelf_value_cents"] == 1300
    assert desiccator["cabinet_commitment_cents"] == 1908
    assert desiccator["remaining_quantity_by_unit"] == {"g": 130.0}
    assert desiccator["occupancy_cents_per_batch_day"] == 2.0
    assert desiccator["mean_days_held"] == 101.33 and desiccator["median_days_held"] == 92.0
    assert desiccator["longest_held_batch_code"] == "CHEM-B1"
    assert desiccator["longest_held_days"] == 151
    general = row_for(rows, "storage_zone", "general_store")
    assert general["active_products"] == 1 and general["batches_on_shelf"] == 0
    assert general["cabinet_commitment_cents"] == 0
    assert general["occupancy_cents_per_batch_day"] is None
    assert general["mean_days_held"] is None and general["longest_held_batch_code"] is None


def test_quarantine_hold_cost_names_tied_up_money(store: Store) -> None:
    ids = seed_shelf(store)
    rows = chemicals_economics.quarantine_hold_cost(
        store, hold_value_cents_per_unit=10, hold_review_cents_per_batch=150
    )
    assert len(rows) == 1
    ttc = rows[0]
    assert ttc["product_code"] == "CHEM-TTC" and ttc["quarantined_quantity"] == 20.0
    assert ttc["tied_up_value_cents"] == 200 and ttc["review_handling_cents"] == 150
    assert ttc["hold_total_cents"] == 350 and ttc["expired_while_held_batches"] == 0
    assert ttc["mean_days_to_expiry"] == 214.0 and ttc["median_days_to_expiry"] == 214.0
    assert ttc["hold_cents_per_quarantined_unit"] == 17.5
    chemicals.quarantine_batch(store, ids["expired"], reason="doubtful label")
    rows = chemicals_economics.quarantine_hold_cost(store, hold_value_cents_per_unit=10)
    assert rows[0]["quarantined_batches"] == 2 and rows[0]["quarantined_quantity"] == 70.0
    assert rows[0]["expired_while_held_batches"] == 1
    assert rows[0]["expired_while_held_quantity"] == 50.0
    assert rows[0]["hold_total_cents"] is None and rows[0]["unpriced_review_batches"] == 2


def test_reorder_exposure_counts_fresh_cover_only(store: Store) -> None:
    ids = seed_shelf(store)
    rows = chemicals_economics.reorder_exposure(
        store, restock_cents_per_unit=10, restock_handling_cents_per_order=300
    )
    assert [row["product_code"] for row in rows] == ["CHEM-ETOH", "CHEM-TTC"]
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["fresh_quantity"] == 60.0 and ttc["shortfall_quantity"] == 20.0
    assert ttc["cover_percent"] == 75.0 and ttc["orders_needed"] == 1
    assert ttc["restock_value_cents"] == 200 and ttc["exposure_total_cents"] == 500
    assert ttc["exposure_cents_per_shortfall_unit"] == 25.0
    assert ttc["expired_not_cover_quantity"] == 50.0
    assert ttc["quarantined_not_cover_quantity"] == 20.0
    ethanol = row_for(rows, "product_code", "CHEM-ETOH")
    assert ethanol["shortfall_quantity"] == 250.0 and ethanol["exposure_total_cents"] == 2800
    chemicals.withdraw_product(store, ids["ethanol"], reason="protocol retired")
    rows = chemicals_economics.reorder_exposure(store, restock_cents_per_unit=10)
    assert [row["product_code"] for row in rows] == ["CHEM-TTC"]
    shelf = chemicals_economics.shelf_valuation(store, shelf_value_cents_per_unit=10)
    spirit = row_for(shelf, "product_code", "CHEM-ETOH")
    assert spirit["withdrawn"] is True and spirit["fresh_value_cents"] == 7500


def test_draw_economics_prices_consumption_and_stale_tail(store: Store) -> None:
    ids = seed_shelf(store)
    rows = chemicals_economics.draw_economics(store, drawn_value_cents_per_unit=10)
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["drawn_quantity"] == 40.0 and ttc["drawn_value_cents"] == 400
    assert ttc["drawn_share_percent"] == 22.2
    assert ttc["mean_drawn_per_batch"] == 10.0 and ttc["median_drawn_per_batch"] == 0.0
    assert ttc["drawn_cents_per_batch"] == 100.0
    assert ttc["mean_days_receipt_to_opening"] == 31.0 and ttc["stale_opened_batches"] == 0
    agar = row_for(rows, "product_code", "CHEM-AGAR")
    assert agar["drawn_value_cents"] == 0 and agar["drawn_share_percent"] is None
    assert agar["mean_drawn_per_batch"] is None and agar["drawn_cents_per_batch"] is None
    stale = int(  # type: ignore[arg-type]
        make_batch(
            store,
            ids["ttc"],
            code="CHEM-B6",
            quantity_received=30.0,
            received_date="2025-01-01",
            expiry_date="2027-01-01",
        )
    )
    chemicals.open_batch(store, stale, opened_date="2025-02-01")
    chemicals.consume(store, stale, amount=5.0)
    rows = chemicals_economics.draw_economics(store, drawn_value_cents_per_unit=10)
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["stale_opened_batches"] == 1 and ttc["stale_remaining_quantity"] == 25.0
    assert ttc["stale_value_cents"] == 250 and ttc["drawn_quantity"] == 45.0


def test_overview_composes_priced_legs_without_grand_total(store: Store) -> None:
    seed_shelf(store)
    overview = chemicals_economics.economics_overview(
        store,
        overview_value_cents_per_unit=10,
        overview_disposal_cents_per_batch=700,
        overview_storage_cents_per_batch_day=2,
        overview_review_cents_per_batch=150,
        overview_restock_handling_cents_per_order=300,
    )
    assert overview["as_of"] == "2026-06-01" and overview["products"] == 3
    assert overview["batches"] == 5 and overview["batches_on_shelf"] == 4
    assert overview["expired_batches_on_shelf"] == 1
    assert overview["quarantined_batches"] == 1 and overview["products_below_reorder"] == 2
    fates = overview["fate_quantity_by_unit"]
    assert isinstance(fates, dict)
    assert fates["drawn"] == {"ml": 250.0, "g": 40.0}
    assert fates["fresh"] == {"ml": 750.0, "g": 60.0} and fates["expired"] == {"g": 50.0}
    assert fates["quarantined"] == {"g": 20.0} and fates["disposed"] == {"g": 10.0}
    assert overview["fresh_value_cents"] == 8100 and overview["shelf_value_cents"] == 8800
    assert overview["drawn_value_cents"] == 2900 and overview["waste_total_cents"] == 2000
    assert overview["disposal_handling_cents"] == 1400
    assert overview["cabinet_occupancy_cents"] == 670 and overview["batch_days_held"] == 335
    assert overview["quarantine_hold_total_cents"] == 350
    assert overview["reorder_exposure_cents"] == 3300 and overview["unpriced_legs"] == []
    assert overview["mean_shelf_life_days"] == 222.2
    assert overview["median_shelf_life_days"] == 275.0
    assert overview["mean_days_to_expiry_on_shelf"] == 175.0
    assert "grand_total_cents" not in overview


def test_unstated_tariffs_leave_none_and_unpriced_quantities(store: Store) -> None:
    seed_shelf(store)
    shelf = chemicals_economics.shelf_valuation(store)
    ttc = row_for(shelf, "product_code", "CHEM-TTC")
    assert ttc["shelf_value_cents"] is None and ttc["fresh_value_cents"] is None
    assert ttc["unpriced_fresh_quantity"] == 60.0
    assert ttc["unpriced_expired_quantity"] == 50.0
    assert ttc["unpriced_quarantined_quantity"] == 20.0
    assert ttc["fresh_cents_per_unit"] is None
    overview = chemicals_economics.economics_overview(store)
    for key in (
        "fresh_value_cents",
        "shelf_value_cents",
        "drawn_value_cents",
        "waste_total_cents",
        "disposal_handling_cents",
        "cabinet_occupancy_cents",
        "quarantine_hold_total_cents",
        "reorder_exposure_cents",
    ):
        assert overview[key] is None, key
    legs = overview["unpriced_legs"]
    assert isinstance(legs, list) and len(legs) == 5
    by_leg = {str(leg["leg"]): leg for leg in legs if isinstance(leg, dict)}
    assert by_leg["disposal_handling"]["unpriced_waste_events"] == 2
    assert by_leg["cabinet_occupancy"]["unpriced_batch_days"] == 335
    assert by_leg["quarantine_review"]["unpriced_review_batches"] == 1
    assert by_leg["reorder_handling"]["unpriced_orders"] == 2
    reagent = by_leg["reagent_value"]["unpriced_quantity_by_unit"]
    assert isinstance(reagent, dict) and reagent["fresh"] == {"ml": 750.0, "g": 60.0}


def test_negative_tariffs_refuse_and_stated_zero_prices(store: Store) -> None:
    seed_shelf(store)
    calls = [
        lambda: chemicals_economics.shelf_valuation(store, shelf_value_cents_per_unit=-1),
        lambda: chemicals_economics.batch_fate_ledger(store, fate_disposal_cents_per_batch=-5),
        lambda: chemicals_economics.expiry_waste_cost(store, waste_value_cents_per_unit=-2),
        lambda: chemicals_economics.cabinet_occupancy_cost(store, cabinet_cents_per_batch_day=-1),
        lambda: chemicals_economics.quarantine_hold_cost(store, hold_review_cents_per_batch=-3),
        lambda: chemicals_economics.reorder_exposure(store, restock_handling_cents_per_order=-4),
        lambda: chemicals_economics.draw_economics(store, drawn_value_cents_per_unit=-6),
        lambda: chemicals_economics.economics_overview(
            store, overview_storage_cents_per_batch_day=-7
        ),
    ]
    for call in calls:
        with pytest.raises(ValidationError):
            call()
    rows = chemicals_economics.shelf_valuation(store, shelf_value_cents_per_unit=0)
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["shelf_value_cents"] == 0 and ttc["unpriced_fresh_quantity"] == 0.0
    assert ttc["fresh_cents_per_unit"] == 0.0
    agar = row_for(rows, "product_code", "CHEM-AGAR")
    assert agar["fresh_cents_per_unit"] is None


def test_empty_store_reports_zeroes_and_none_rates(store: Store) -> None:
    assert chemicals_economics.shelf_valuation(store) == []
    assert chemicals_economics.batch_fate_ledger(store) == []
    assert chemicals_economics.quarantine_hold_cost(store) == []
    assert chemicals_economics.reorder_exposure(store) == []
    cabinets = chemicals_economics.cabinet_occupancy_cost(store)
    assert len(cabinets) == 5
    assert all(row["cabinet_commitment_cents"] is None for row in cabinets)
    assert all(row["occupancy_cents_per_batch_day"] is None for row in cabinets)
    priced = chemicals_economics.cabinet_occupancy_cost(
        store, cabinet_cents_per_batch_day=2, cabinet_value_cents_per_unit=10
    )
    assert all(row["cabinet_commitment_cents"] == 0 for row in priced)
    overview = chemicals_economics.economics_overview(
        store,
        overview_value_cents_per_unit=10,
        overview_disposal_cents_per_batch=700,
        overview_storage_cents_per_batch_day=2,
        overview_review_cents_per_batch=150,
        overview_restock_handling_cents_per_order=300,
    )
    assert overview["products"] == 0 and overview["fresh_value_cents"] == 0
    assert overview["mean_shelf_life_days"] is None and overview["unpriced_legs"] == []


def test_explicit_today_and_half_cent_rounding(store: Store) -> None:
    ids = seed_shelf(store)
    rows = chemicals_economics.shelf_valuation(
        store, today=datetime.date(2026, 4, 15), shelf_value_cents_per_unit=10
    )
    ttc = row_for(rows, "product_code", "CHEM-TTC")
    assert ttc["fresh_quantity"] == 110.0 and ttc["expired_quantity"] == 0.0
    assert ttc["as_of"] == "2026-04-15"
    make_batch(
        store,
        ids["agar"],
        code="CHEM-B7",
        quantity_received=2.5,
        received_date="2026-05-01",
        expiry_date="2027-05-01",
    )
    ledger = chemicals_economics.batch_fate_ledger(store, fate_value_cents_per_unit=5)
    agar_batch = row_for(ledger, "batch_code", "CHEM-B7")
    assert agar_batch["fresh_value_cents"] == 13
    assert agar_batch["received_value_cents"] == 13
