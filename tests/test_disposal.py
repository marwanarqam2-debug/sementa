"""Seed destruction orders: lifecycle, gates, segregation, manifest."""

import datetime

import pytest

from conftest import maker
from sementa import disposal, lots
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


make_order = maker(
    disposal.request_order,
    code="DST-2026-01",
    reason="non_viable",
    method="incineration",
    requested_by="S. Okafor",
    scheduled_date="2026-06-10",
    notes="germination 2 percent on retest",
)
make_item = maker(
    disposal.add_item, "order_id", "lot_id", code="DST-2026-01-A", quantity_seeds=1200
)


def make_approved(store: Store, lot_id: int, **kw: object) -> int:
    order_id = make_order(store, **kw)
    make_item(store, order_id, lot_id)
    disposal.approve_order(store, order_id, approved_by="M. Haddad")
    return order_id


def make_executed(store: Store, lot_id: int, **kw: object) -> int:
    order_id = make_approved(store, lot_id, **kw)
    disposal.execute_order(store, order_id, witness="J. Lind", executed_date="2026-05-30")
    return order_id


def second_lot(store: Store, seeded_ids: dict[str, int], code: str = "LOT-2") -> int:
    return lots.create_lot(
        store,
        code=code,
        accession_id=seeded_ids["accession"],
        chamber_id=seeded_ids["chamber"],
        harvest_year=2024,
        quantity_seeds=800,
    ).id


def test_request_defaults_and_derived(store: Store) -> None:
    order_id = make_order(store)
    order = disposal.get_order_by_code(store, "DST-2026-01")
    assert order.id == order_id and order.status == "requested"
    assert order.approved_by is None and order.executed_date is None
    assert order.witness is None and order.certificate_reference is None
    assert order.awaiting_approval and not order.terminal
    assert order.schedule_variance_days is None
    undated = disposal.request_order(
        store,
        code="DST-2026-02",
        reason="duplicate_excess",
        method="deep_burial",
        requested_by="S. Okafor",
    )
    assert undated.scheduled_date is None  # may wait until approval


def test_request_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="reason"):
        make_order(store, reason="bored_of_it")
    with pytest.raises(ValidationError, match="method"):
        make_order(store, method="general_waste")
    with pytest.raises(ValidationError, match="requested_by"):
        make_order(store, requested_by="  ")
    with pytest.raises(ValidationError, match="scheduled_date"):
        make_order(store, scheduled_date="10/06/2026")
    make_order(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_order(store)


def test_full_lifecycle_to_certified(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_approved(store, seeded_ids["lot"])
    approved = disposal.get_order(store, order_id)
    assert approved.status == "approved" and approved.approved_by == "M. Haddad"
    assert approved.awaiting_execution
    executed = disposal.execute_order(
        store, order_id, witness="J. Lind", executed_date="2026-06-01"
    )
    assert executed.status == "executed" and executed.awaiting_certificate
    assert executed.schedule_variance_days == -9  # ran early, plan kept
    certified = disposal.certify_order(
        store, order_id, certificate_reference="CERT-8841", notes="ash to contractor"
    )
    assert certified.status == "certified" and certified.terminal
    assert certified.certificate_reference == "CERT-8841"
    assert certified.notes.endswith("ash to contractor")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        disposal.cancel_order(store, order_id, reason="too late")
