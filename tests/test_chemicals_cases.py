"""Chemicals lifecycle cases."""

import datetime

import pytest

from sementa import chemicals
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_chemicals import TODAY, make_batch, make_ethanol, make_opened, make_product


def test_open_batch_rules(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_batch(store, product_id)
    with pytest.raises(ValidationError, match="predates received_date"):
        chemicals.open_batch(store, batch_id, opened_date="2026-04-30")
    with pytest.raises(ValidationError, match="in the future"):
        chemicals.open_batch(store, batch_id, opened_date="2026-06-02")
    opened = chemicals.open_batch(store, batch_id)  # defaults to frozen today
    assert opened.status == "opened" and opened.opened_date == TODAY
    with pytest.raises(RuleRefusedError, match="cannot move"):
        chemicals.open_batch(store, batch_id)


def test_open_expired_refused(store: Store) -> None:
    product_id = make_product(store)
    stale = make_batch(
        store,
        product_id,
        code="BATCH-OLD",
        received_date="2025-01-10",
        expiry_date="2026-05-31",  # yesterday against frozen today
    )
    with pytest.raises(RuleRefusedError, match="expired"):
        chemicals.open_batch(store, stale)
    # Expiring today is still usable today.
    last_day = make_batch(
        store,
        product_id,
        code="BATCH-LAST",
        received_date="2025-06-02",
        expiry_date="2026-06-01",
    )
    assert chemicals.open_batch(store, last_day).status == "opened"


def test_consume_requires_opened(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_batch(store, product_id)
    with pytest.raises(RuleRefusedError, match="only an opened batch"):
        chemicals.consume(store, batch_id, amount=10.0)
    chemicals.open_batch(store, batch_id, opened_date="2026-05-10")
    drawn = chemicals.consume(store, batch_id, amount=30.0)
    assert drawn.status == "opened" and drawn.quantity_remaining == 70.0
    assert drawn.consumed_quantity == 30.0


def test_consume_amount_rules(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    with pytest.raises(RuleRefusedError, match="greater than zero"):
        chemicals.consume(store, batch_id, amount=0.0)
    with pytest.raises(RuleRefusedError, match="exceeds remaining"):
        chemicals.consume(store, batch_id, amount=100.5)
    chemicals.consume(store, batch_id, amount=99.5)
    with pytest.raises(RuleRefusedError, match="exceeds remaining"):
        chemicals.consume(store, batch_id, amount=1.0)
    depleted = chemicals.consume(store, batch_id, amount=0.5)
    assert depleted.status == "depleted" and depleted.quantity_remaining == 0.0
    assert not depleted.usable
    with pytest.raises(RuleRefusedError, match="only an opened batch"):
        chemicals.consume(store, batch_id, amount=0.1)


def test_consume_expired_refused(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id, received_date="2025-06-10", expiry_date="2026-06-10")
    chemicals.consume(store, batch_id, amount=10.0, today=datetime.date(2026, 6, 10))
    with pytest.raises(RuleRefusedError, match="expired"):
        chemicals.consume(store, batch_id, amount=10.0, today=datetime.date(2026, 6, 11))


def test_quarantine_and_release(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    with pytest.raises(ValidationError, match="reason"):
        chemicals.quarantine_batch(store, batch_id, reason=" ")
    held = chemicals.quarantine_batch(store, batch_id, reason="label water-damaged")
    assert held.status == "quarantined" and not held.usable
    assert chemicals.usable_quantity(store, product_id) == 0.0
    with pytest.raises(RuleRefusedError, match="only an opened batch"):
        chemicals.consume(store, batch_id, amount=1.0)
    with pytest.raises(ValidationError, match="reason"):
        chemicals.release_batch(store, batch_id, reason="")
    released = chemicals.release_batch(store, batch_id, reason="label reprinted, lot verified")
    assert released.status == "in_stock" and released.quarantine_reason == ""
    assert "released: label reprinted" in released.notes
    # The original opened date stands; re-opening keeps it.
    assert released.opened_date == datetime.date(2026, 5, 10)
    with pytest.raises(ValidationError, match="original opened date"):
        chemicals.open_batch(store, batch_id, opened_date="2026-06-01")
    reopened = chemicals.open_batch(store, batch_id)
    assert reopened.status == "opened"
    assert reopened.opened_date == datetime.date(2026, 5, 10)
    assert chemicals.consume(store, batch_id, amount=5.0).quantity_remaining == 95.0


def test_dispose_rules(store: Store) -> None:
    product_id = make_product(store)
    live = make_batch(store, product_id)
    with pytest.raises(RuleRefusedError, match="live stock is not disposed"):
        chemicals.dispose_expired(store, live, reason="tidying")
    with pytest.raises(ValidationError, match="reason"):
        chemicals.dispose_expired(store, live, reason=" ")
    expired = make_batch(
        store,
        product_id,
        code="BATCH-EXP",
        received_date="2025-01-10",
        expiry_date="2026-01-10",
        quantity_received=40.0,
    )
    disposed = chemicals.dispose_expired(store, expired, reason="past expiry, waste route")
    assert disposed.status == "expired_disposed"
    assert disposed.quantity_remaining == 40.0  # waste stays on record
    with pytest.raises(RuleRefusedError, match="nothing remains"):
        chemicals.dispose_expired(store, expired, reason="again")


def test_dispose_quarantined_in_date(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_batch(store, product_id)
    chemicals.quarantine_batch(store, batch_id, reason="supplier recall R-221")
    disposed = chemicals.dispose_expired(store, batch_id, reason="recalled lot destroyed")
    assert disposed.status == "expired_disposed"
    assert disposed.quarantine_reason == "" and disposed.disposal_reason


def test_withdraw_product(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    with pytest.raises(ValidationError, match="reason"):
        chemicals.withdraw_product(store, product_id, reason=" ")
    withdrawn = chemicals.withdraw_product(
        store, product_id, reason="protocol moved to germination counts"
    )
    assert withdrawn.status == "withdrawn" and withdrawn.withdrawn
    with pytest.raises(RuleRefusedError, match="cannot move"):
        chemicals.withdraw_product(store, product_id, reason="again")
    with pytest.raises(RuleRefusedError, match="withdrawn"):
        make_batch(store, product_id, code="BATCH-NEW")
    with pytest.raises(RuleRefusedError, match="withdrawn"):
        chemicals.consume(store, batch_id, amount=1.0)
    # Clearing routes stay open for the remaining stock.
    chemicals.quarantine_batch(store, batch_id, reason="awaiting waste collection")
    assert chemicals.dispose_expired(store, batch_id, reason="cleared").status == (
        "expired_disposed"
    )


def test_listing_filters_and_helpers(store: Store) -> None:
    ttc = make_product(store)
    ethanol = make_ethanol(store, reorder_level=500.0)
    make_batch(store, ttc, code="BATCH-A", expiry_date="2026-12-01")
    held = make_batch(store, ttc, code="BATCH-B", expiry_date="2026-09-01")
    chemicals.quarantine_batch(store, held, reason="doubtful seal")
    make_batch(store, ethanol, code="BATCH-C", quantity_received=2000.0)
    assert [p.code for p in chemicals.list_products(store, hazard_class="flammable")] == [
        "CHEM-ETOH"
    ]
    assert len(chemicals.list_batches(store, product_id=ttc)) == 2
    assert [b.code for b in chemicals.list_batches(store, status="quarantined")] == ["BATCH-B"]
    assert chemicals.batches_by_status(store, ttc) == {
        "in_stock": 1,
        "opened": 0,
        "depleted": 0,
        "expired_disposed": 0,
        "quarantined": 1,
    }
    assert chemicals.usable_quantity(store, ttc) == 100.0  # held lot excluded
    with pytest.raises(ValidationError, match="hazard_class"):
        chemicals.list_products(store, hazard_class="spicy")


def test_records_render_derived(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    chemicals.consume(store, batch_id, amount=12.5)
    product_row = chemicals.get_product(store, product_id).as_dict()
    assert product_row["withdrawn"] is False and product_row["required_zone"] is None
    batch_row = chemicals.get_batch(store, batch_id).as_dict()
    assert batch_row["opened_date"] == "2026-05-10"
    assert batch_row["consumed_quantity"] == 12.5 and batch_row["usable"] is True
