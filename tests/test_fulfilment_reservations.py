"""Fulfilment reservations: holds, caps, consumption, sweep.

Split from test_fulfilment so backorder waits and stock holds
each fit in one file; shared makers stay imported."""

import datetime

import pytest

from conftest import approve_request, make_lot
from sementa import fulfilment
from sementa import fulfilment_reservations as reservations
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import discard_lot
from sementa.store import Store
from test_fulfilment import TODAY, make_req, make_wait


def test_reservation_caps_and_release(store: Store, stocked: dict[str, int]) -> None:
    first, second = make_req(store, stocked), make_req(store, stocked, "REQ-2")
    hold = reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=first,
        quantity_seeds=4000,
        reason="MTA paperwork",
    )
    assert hold.held_date == TODAY
    assert hold.expires_date == datetime.date(2026, 7, 1)  # default 30 days
    assert fulfilment.held_quantity(store, stocked["lot"]) == 4000
    assert fulfilment.free_quantity(store, stocked["lot"]) == 1000
    with pytest.raises(ConflictError, match="already held"):
        reservations.reserve_stock(
            store,
            code="RSV-2",
            lot_id=stocked["lot"],
            request_id=first,
            quantity_seeds=10,
            reason="more",
        )
    with pytest.raises(RuleRefusedError, match="1000 seed free"):
        reservations.reserve_stock(
            store,
            code="RSV-2",
            lot_id=stocked["lot"],
            request_id=second,
            quantity_seeds=1500,
            reason="trial window",
        )
    reservations.reserve_stock(
        store,
        code="RSV-2",
        lot_id=stocked["lot"],
        request_id=second,
        quantity_seeds=1000,
        reason="trial window",
    )
    assert fulfilment.free_quantity(store, stocked["lot"]) == 0
    released = reservations.release_reservation(store, hold.id, reason="MTA stalled")
    assert released.status == "released" and released.closed_reason == "MTA stalled"
    assert fulfilment.free_quantity(store, stocked["lot"]) == 4000
    with pytest.raises(RuleRefusedError, match="cannot move"):
        reservations.release_reservation(store, hold.id)


def test_reservation_validation(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    attempts: list[dict[str, object]] = [
        dict(reason="paperwork", expires_date="2026-06-01"),
        dict(reason=""),
    ]
    for overrides in attempts:
        with pytest.raises(ValidationError):
            reservations.reserve_stock(
                store,
                code="RSV-1",
                lot_id=stocked["lot"],
                request_id=request_id,
                quantity_seeds=12,
                **overrides,  # type: ignore[arg-type]
            )
    discard_lot(store, stocked["lot"], reason="mould found in store")
    with pytest.raises(RuleRefusedError, match="discarded"):
        reservations.reserve_stock(
            store,
            code="RSV-9",
            lot_id=stocked["lot"],
            request_id=request_id,
            quantity_seeds=25,
            reason="too late for this lot",
        )


def test_holds_block_other_fills_not_the_holder(store: Store, stocked: dict[str, int]) -> None:
    holder, waiter = make_req(store, stocked), make_req(store, stocked, "REQ-2")
    reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=holder,
        quantity_seeds=4800,
        reason="export permit pending",
    )
    blocked = make_wait(store, stocked, waiter, code="BO-B", quantity_wanted=500)
    with pytest.raises(RuleRefusedError, match="200 seed free"):
        fulfilment.fill_backorder(store, blocked, lot_id=stocked["lot"], quantity_seeds=300)
    fulfilment.fill_backorder(store, blocked, lot_id=stocked["lot"], quantity_seeds=200)
    own = make_wait(store, stocked, holder, code="BO-H", quantity_wanted=300)
    filled = fulfilment.fill_backorder(store, own, lot_id=stocked["lot"], quantity_seeds=300)
    assert filled.status == "filled"


def test_consume_reservations_at_dispatch(store: Store, stocked: dict[str, int]) -> None:
    from sementa.distribution import add_item

    request_id = make_req(store, stocked)
    add_item(store, request_id, lot_id=stocked["lot"], quantity_seeds=200)
    hold = reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=request_id,
        quantity_seeds=200,
        reason="payment settling",
    )
    with pytest.raises(RuleRefusedError, match="consume at dispatch"):
        reservations.consume_reservation(store, hold.id)
    approve_request(store, request_id)
    consumed = reservations.consume_reservation(store, hold.id)
    assert consumed.status == "consumed"
    assert fulfilment.held_quantity(store, stocked["lot"]) == 0
    second_lot = make_lot(
        store, stocked["accession"], stocked["chamber"], code="LOT-2", quantity_seeds=800
    )
    reservations.reserve_stock(
        store,
        code="RSV-2",
        lot_id=second_lot,
        request_id=request_id,
        quantity_seeds=100,
        reason="second parcel",
    )
    summary = reservations.consume_request_reservations(store, request_id)
    assert summary["consumed"] == ["RSV-2"] and summary["quantity_consumed"] == 100
    assert reservations.consume_request_reservations(store, request_id)["consumed"] == []


def test_sweep_expires_holds_and_waits(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=request_id,
        quantity_seeds=700,
        reason="paperwork",
        expires_date="2026-06-10",
    )
    wait_id = make_wait(store, stocked, request_id, needed_by="2026-06-15")
    # Expiring today is still live today.
    assert (
        reservations.sweep_expired(store, today=datetime.date(2026, 6, 10))["reservations_expired"]
        == []
    )
    swept = reservations.sweep_expired(store, today=datetime.date(2026, 6, 16))
    assert swept["reservations_expired"] == ["RSV-1"]
    assert swept["quantity_released"] == 700
    assert swept["backorders_expired"] == ["BO-1"]
    assert swept["quantity_unfilled"] == 300
    assert fulfilment.get_backorder(store, wait_id).status == "expired"
    assert fulfilment.free_quantity(store, stocked["lot"]) == 5000
    again = reservations.sweep_expired(store, today=datetime.date(2026, 6, 20))
    assert again["reservations_expired"] == [] and again["backorders_expired"] == []
