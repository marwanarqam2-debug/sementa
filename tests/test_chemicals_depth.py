"""Chemical reports, depth, guidance, and the chemicals CLI end to end."""

import pytest

from sementa import chemicals, chemicals_depth, chemicals_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_chemicals import make_agar, make_batch, make_ethanol, make_opened, make_product


def seed_store(store: Store) -> dict[str, int]:
    """TTC low and expiring with an expired lot; ethanol; bare agar."""
    ttc = make_product(store)
    current = make_opened(store, ttc, received_date="2022-01-15", expiry_date="2026-06-20")
    chemicals.consume(store, current, amount=80.0)  # 20 g left, reorder 25
    expired = make_batch(
        store,
        ttc,
        code="BATCH-TTC-OLD",
        lot_reference="LOT-7700",
        quantity_received=40.0,
        received_date="2025-01-10",
        expiry_date="2026-01-10",
    )
    ethanol = make_ethanol(store, reorder_level=500.0, sds_reference="SDS-ETOH-2026")
    make_batch(
        store,
        ethanol,
        code="BATCH-ETOH-1",
        lot_reference="LOT-E55",
        quantity_received=2000.0,
        expiry_date="2027-01-01",
    )
    agar = make_agar(store, reorder_level=0.0, notes="")
    return {"ttc": ttc, "current": current, "expired": expired, "ethanol": ethanol, "agar": agar}


def test_expiry_queues(store: Store) -> None:
    seed_store(store)
    expired = chemicals_reports.expired_in_stock(store)
    assert [row["code"] for row in expired] == ["BATCH-TTC-OLD"]
    assert expired[0]["days_to_expiry"] == -142  # expiry 01-10, today 06-01
    soon = chemicals_reports.expiring_soon_queue(store)
    assert [row["code"] for row in soon] == ["BATCH-TTC-1"]  # 19 days out
    assert soon[0]["days_to_expiry"] == 19 and soon[0]["usable"] is True
    assert chemicals_reports.expiring_soon_queue(store, within_days=7) == []
    with pytest.raises(ValidationError, match="within_days"):
        chemicals_reports.expiring_soon_queue(store, within_days=-1)


def test_expiring_queue_hazard_tiebreak(store: Store) -> None:
    seed_store(store)
    ethanol_batch = chemicals.get_batch_by_code(store, "BATCH-ETOH-1")
    chemicals.quarantine_batch(store, ethanol_batch.id, reason="cap cracked")
    held = chemicals_reports.quarantined_batches(store)
    assert [row["code"] for row in held] == ["BATCH-ETOH-1"]
    assert held[0]["quarantine_reason"] == "cap cracked"
    # Quarantined lots leave the expiring queue: not usable stock.
    assert chemicals_reports.expiring_soon_queue(store, within_days=365) != []
    codes = [row["code"] for row in chemicals_reports.expiring_soon_queue(store, within_days=365)]
    assert "BATCH-ETOH-1" not in codes


def test_low_stock_and_consumption(store: Store) -> None:
    ids = seed_store(store)
    low = chemicals_reports.low_stock_products(store)
    assert [row["product_code"] for row in low] == ["CHEM-TTC"]
    # The expired 40 g lot is not cover: fresh usable is 20 g.
    assert low[0]["usable_quantity"] == 20.0
    assert low[0]["cover_percent"] == 80.0 and low[0]["shortfall"] == 5.0
    consumption = {
        row["product_code"]: row for row in chemicals_reports.consumption_by_product(store)
    }
    ttc = consumption["CHEM-TTC"]
    assert ttc["quantity_received"] == 140.0 and ttc["quantity_remaining"] == 60.0
    assert ttc["consumed_quantity"] == 80.0 and ttc["disposed_remaining"] == 0.0
    assert ttc["consumed_percent"] == 57.1
    assert consumption["CHEM-AGAR"]["consumed_percent"] is None
    chemicals.dispose_expired(store, ids["expired"], reason="past expiry")
    after = {row["product_code"]: row for row in chemicals_reports.consumption_by_product(store)}
    assert after["CHEM-TTC"]["disposed_remaining"] == 40.0
    low_after = chemicals_reports.low_stock_products(store)
    assert low_after[0]["usable_quantity"] == 20.0  # disposal changed nothing


def test_inventory_grid(store: Store) -> None:
    seed_store(store)
    inventory = chemicals_reports.hazard_zone_inventory(store)
    zones = {row["storage_zone"]: row for row in inventory["zones"]}
    assert zones["desiccator"]["irritant"] == 1
    assert zones["desiccator"]["usable_batches"] == 2
    assert zones["flammables_cabinet"]["flammable"] == 1
    assert zones["general_store"]["none"] == 1
    assert zones["acids_cabinet"]["active_products"] == 0  # grid shape stable
    assert inventory["active_by_hazard"]["flammable"] == 1


def test_product_summary_and_dashboard(store: Store) -> None:
    ids = seed_store(store)
    summary = chemicals_reports.product_summary(store, ids["ttc"])
    assert summary["expired_batches"] == 1 and summary["expiring_soon_batches"] == 1
    assert summary["consumed_quantity"] == 80.0
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "expired" in attention and "expiring" in attention
    assert dashboard["products_by_status"] == {"active": 3}
    assert dashboard["batches_by_status"] == {"in_stock": 2, "opened": 1}


def test_dashboard_healthy_when_current(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    chemicals.consume(store, batch_id, amount=10.0)
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_dashboard_flags_withdrawn_stock_and_missing_sds(store: Store) -> None:
    product_id = make_product(store, sds_reference="")
    make_batch(store, product_id)
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["missing_sds"] == ["CHEM-TTC"]
    chemicals.withdraw_product(store, product_id, reason="superseded reagent")
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["withdrawn_with_stock"] == ["CHEM-TTC"]
    assert dashboard["missing_sds"] == []  # withdrawn leaves the SDS check


def test_briefings(store: Store) -> None:
    ids = seed_store(store)
    briefing = chemicals_depth.briefing(store)
    assert briefing["expired_batches"] == 1
    assert "expired" in str(briefing["reading"])
    product_reading = chemicals_depth.product_briefing(store, ids["ttc"])
    assert "expired" in str(product_reading["reading"])
    ethanol_reading = chemicals_depth.product_briefing(store, ids["ethanol"])
    assert "next expiry 2027-01-01" in str(ethanol_reading["reading"])
    agar_reading = chemicals_depth.product_briefing(store, ids["agar"])
    assert "no usable stock" in str(agar_reading["reading"])
