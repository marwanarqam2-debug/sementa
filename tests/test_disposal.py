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


def test_approve_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_order(store, scheduled_date=None)
    make_item(store, order_id, seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="scheduled_date"):
        disposal.approve_order(store, order_id, approved_by="M. Haddad")
    with pytest.raises(RuleRefusedError, match="cannot approve"):
        disposal.approve_order(
            store, order_id, approved_by="s. okafor", scheduled_date="2026-06-10"
        )
    with pytest.raises(ValidationError, match="approved_by"):
        disposal.approve_order(store, order_id, approved_by=" ")
    approved = disposal.approve_order(
        store, order_id, approved_by="M. Haddad", scheduled_date="2026-06-12"
    )
    assert approved.scheduled_date == datetime.date(2026, 6, 12)
    with pytest.raises(RuleRefusedError, match="only a requested order"):
        disposal.approve_order(store, order_id, approved_by="J. Lind")


def test_approve_reschedules(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_order(store)  # scheduled 2022-06-10 at request
    disposal.approve_order(store, order_id, approved_by="M. Haddad", scheduled_date="2026-06-20")
    assert disposal.get_order(store, order_id).scheduled_date == datetime.date(2026, 6, 20)


def test_reject_and_cancel_keep_reasons(store: Store, seeded_ids: dict[str, int]) -> None:
    rejected_id = make_order(store)
    with pytest.raises(ValidationError, match="reason"):
        disposal.reject_order(store, rejected_id, reason=" ")
    rejected = disposal.reject_order(
        store, rejected_id, reason="retest first; viability borderline"
    )
    assert rejected.status == "rejected" and rejected.terminal
    assert "rejected: retest first" in rejected.notes
    with pytest.raises(RuleRefusedError, match="only a requested order"):
        disposal.approve_order(store, rejected_id, approved_by="M. Haddad")

    cancelled_id = make_approved(store, seeded_ids["lot"], code="DST-2026-02")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        disposal.reject_order(store, cancelled_id, reason="changed mind")
    cancelled = disposal.cancel_order(
        store, cancelled_id, reason="lot is the last viable copy after all"
    )
    assert cancelled.status == "cancelled"
    assert "cancelled: lot is the last viable copy" in cancelled.notes
    assert len(disposal.order_items(store, cancelled_id)) == 1  # spared, on record

    requested_id = make_order(store, code="DST-2026-03")
    assert disposal.cancel_order(store, requested_id, reason="duplicate request").terminal


def test_add_item_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_order(store)
    item_id = make_item(store, order_id, seeded_ids["lot"])
    assert disposal.get_item_by_code(store, "DST-2026-01-A").id == item_id
    with pytest.raises(ConflictError, match="already on destruction order"):
        make_item(store, order_id, seeded_ids["lot"], code="DST-2026-01-B")
    other = second_lot(store, seeded_ids)
    with pytest.raises(ValidationError, match="exceeds lot"):
        make_item(store, order_id, other, code="DST-2026-01-C", quantity_seeds=801)
    with pytest.raises(ValidationError, match="quantity_seeds"):
        make_item(store, order_id, other, code="DST-2026-01-C", quantity_seeds=0)
    whole = make_item(store, order_id, other, code="DST-2026-01-C", quantity_seeds=800)
    assert disposal.get_item(store, whole).quantity_seeds == 800  # whole lot allowed
    with pytest.raises(ConflictError, match="already on destruction order"):
        make_item(store, order_id, other, code="DST-2026-01-C", quantity_seeds=10)


def test_add_item_refused_states_and_discarded_lot(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    executed_id = make_executed(store, seeded_ids["lot"])
    spare = second_lot(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="requested or approved"):
        make_item(store, executed_id, spare, code="DST-LATE")
    rejected_id = make_order(store, code="DST-2026-09")
    disposal.reject_order(store, rejected_id, reason="not justified")
    with pytest.raises(RuleRefusedError, match="requested or approved"):
        make_item(store, rejected_id, spare, code="DST-LATE")

    lots.discard_lot(store, spare, reason="mould contamination")
    fresh_id = make_order(store, code="DST-2026-10")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_item(store, fresh_id, spare, code="DST-LATE")


def test_items_attach_while_approved(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_approved(store, seeded_ids["lot"])
    spare = second_lot(store, seeded_ids)
    make_item(store, order_id, spare, code="DST-2026-01-B", quantity_seeds=100)
    assert disposal.order_seed_total(store, order_id) == 1300


def test_execute_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    empty_id = make_order(store)
    disposal.approve_order(store, empty_id, approved_by="M. Haddad")
    with pytest.raises(RuleRefusedError, match="no items"):
        disposal.execute_order(store, empty_id, witness="J. Lind")

    order_id = make_approved(store, seeded_ids["lot"], code="DST-2026-02")
    with pytest.raises(ValidationError, match="witness"):
        disposal.execute_order(store, order_id, witness=" ")
    with pytest.raises(RuleRefusedError, match="cannot witness"):
        disposal.execute_order(store, order_id, witness="S. OKAFOR")
    with pytest.raises(ValidationError, match="in the future"):
        disposal.execute_order(store, order_id, witness="J. Lind", executed_date="2026-06-02")
    executed = disposal.execute_order(store, order_id, witness="J. Lind")
    assert executed.executed_date == TODAY  # defaults to frozen today
    with pytest.raises(RuleRefusedError, match="only an approved order"):
        disposal.execute_order(store, order_id, witness="J. Lind")


def test_execute_before_approval_refused(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_order(store)
    make_item(store, order_id, seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="only an approved order"):
        disposal.execute_order(store, order_id, witness="J. Lind")


def test_execute_rechecks_lot_quantity(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_approved(store, seeded_ids["lot"])  # claims 1200 of 5000
    lots.adjust_lot_quantity(store, seeded_ids["lot"], delta=-4500, reason="distribution drawdown")
    blockers = disposal.execution_blockers(
        store, disposal.get_order(store, order_id), witness="J. Lind"
    )
    assert any("now holds 500" in line for line in blockers)
    with pytest.raises(RuleRefusedError, match="now holds 500"):
        disposal.execute_order(store, order_id, witness="J. Lind")


def test_certify_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    approved_id = make_approved(store, seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="cannot move"):
        disposal.certify_order(store, approved_id, certificate_reference="CERT-1")
    disposal.execute_order(store, approved_id, witness="J. Lind")
    with pytest.raises(ValidationError, match="certificate_reference"):
        disposal.certify_order(store, approved_id, certificate_reference="  ")
    certified = disposal.certify_order(store, approved_id, certificate_reference="CERT-1")
    assert certified.certificate_reference == "CERT-1"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        disposal.certify_order(store, approved_id, certificate_reference="CERT-2")


def test_blockers_shared_wording(store: Store, seeded_ids: dict[str, int]) -> None:
    order_id = make_order(store, scheduled_date=None)
    order = disposal.get_order(store, order_id)
    blockers = disposal.approval_blockers(store, order, approved_by="S. Okafor")
    assert len(blockers) == 2  # self-approval and missing date
    assert (
        disposal.approval_blockers(
            store, order, approved_by="M. Haddad", scheduled_date="2026-06-10"
        )
        == []
    )
    make_item(store, order_id, seeded_ids["lot"])
    disposal.approve_order(store, order_id, approved_by="M. Haddad", scheduled_date="2026-06-10")
    approved = disposal.get_order(store, order_id)
    assert disposal.execution_blockers(store, approved, witness="J. Lind") == []
    future = disposal.execution_blockers(
        store, approved, witness="J. Lind", executed_date="2026-07-01"
    )
    assert any("in the future" in line for line in future)


def test_listing_filters_and_helpers(store: Store, seeded_ids: dict[str, int]) -> None:
    first = make_approved(store, seeded_ids["lot"])
    second = make_order(
        store,
        code="DST-2026-02",
        reason="contaminated",
        method="autoclave",
        requested_by="J. Lind",
    )
    spare = second_lot(store, seeded_ids)
    make_item(store, second, spare, code="DST-2026-02-A", quantity_seeds=50)
    assert [o.code for o in disposal.list_orders(store, method="autoclave")] == ["DST-2026-02"]
    assert len(disposal.list_orders(store, status="approved")) == 1
    assert len(disposal.list_items(store, lot_id=seeded_ids["lot"])) == 1
    assert disposal.order_seed_total(store, first) == 1200
    assert {o.code for o in disposal.open_orders(store)} == {
        "DST-2026-01",
        "DST-2026-02",
    }
    with pytest.raises(ValidationError, match="reason"):
        disposal.list_orders(store, reason="spicy")
    row = disposal.get_order(store, first).as_dict()
    assert row["awaiting_execution"] is True and row["approved_by"] == "M. Haddad"
