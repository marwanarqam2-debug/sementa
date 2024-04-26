"""Fulfilment: backorder waits, fills, holds, and the expiry sweep."""

import datetime

import pytest

from conftest import approve_request, make_accession, make_lot, make_viability_test
from sementa import fulfilment, fulfilment_reports
from sementa import fulfilment_reservations as reservations
from sementa.accessions import set_accession_status
from sementa.distribution import create_request, list_items, transition_request
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import discard_lot, get_lot
from sementa.seed_health import record_health_test
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_req(store: Store, stocked: dict[str, int], code: str = "REQ-1") -> int:
    return create_request(
        store,
        code=code,
        recipient_id=stocked["recipient"],
        purpose="research",
        requested_date="2026-05-20",
    ).id


def make_wait(store: Store, stocked: dict[str, int], request_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="BO-1",
        request_id=request_id,
        accession_id=stocked["accession"],
        quantity_wanted=300,
        needed_by="2026-09-01",
        notes="planting window",
    )
    return fulfilment.create_backorder(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def test_shortfall_computations(store: Store, stocked: dict[str, int]) -> None:
    plan = fulfilment.allocation_shortfall(store, stocked["accession"], 6000)
    assert plan["shortfall_seeds"] == 1000
    assert plan["fully_allocatable"] is False
    assert (
        fulfilment.allocation_shortfall(store, stocked["accession"], 300)["fully_allocatable"]
        is True
    )
    request_id = make_req(store, stocked)
    from sementa.distribution import add_item

    add_item(store, request_id, lot_id=stocked["lot"], quantity_seeds=200)
    gap = fulfilment.request_line_shortfall(store, request_id, stocked["accession"], 500)
    assert gap["allocated_seeds"] == 200
    assert gap["shortfall_seeds"] == 300
    wait = fulfilment.open_backorder_for_shortfall(
        store,
        code="BO-1",
        request_id=request_id,
        accession_id=stocked["accession"],
        line_quantity=500,
        needed_by="2026-09-01",
    )
    assert wait.quantity_wanted == 300 and wait.status == "waiting"
    assert (
        fulfilment.request_line_shortfall(store, request_id, stocked["accession"], 500)[
            "shortfall_seeds"
        ]
        == 0
    )
    with pytest.raises(RuleRefusedError, match="already covered"):
        fulfilment.open_backorder_for_shortfall(
            store,
            code="BO-2",
            request_id=request_id,
            accession_id=stocked["accession"],
            line_quantity=500,
        )


def test_create_backorder_rules(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(store, stocked, request_id, priority="high")
    wait = fulfilment.get_backorder_by_code(store, "BO-1")
    assert wait.id == wait_id
    assert wait.priority == "high" and wait.remaining_seeds == 300
    assert wait.requested_date == datetime.date(2026, 5, 20)  # inherits the request's
    assert wait.is_open and wait.fill_percent == 0.0
    with pytest.raises(ConflictError, match="already waits"):
        make_wait(store, stocked, request_id, code="BO-2")
    other = make_req(store, stocked, "REQ-2")
    with pytest.raises(ValidationError, match="priority"):
        make_wait(store, stocked, other, code="BO-3", priority="whenever")
    with pytest.raises(ValidationError, match="needed_by"):
        make_wait(store, stocked, other, code="BO-3", needed_by="2026-05-01")
    with pytest.raises(ValidationError, match="quantity_wanted"):
        make_wait(store, stocked, other, code="BO-3", quantity_wanted=0)
    with pytest.raises(ValidationError, match="not on request"):
        make_wait(store, stocked, other, code="BO-3", distribution_item_id=999)
    from sementa.distribution import add_item

    item = add_item(store, other, lot_id=stocked["lot"], quantity_seeds=50)
    foreign = make_accession(store, stocked["taxon"], stocked["donor"], number="ACC-0007")
    with pytest.raises(ValidationError, match="not accession"):
        make_wait(
            store, stocked, other, code="BO-3", accession_id=foreign, distribution_item_id=item.id
        )
    set_accession_status(store, stocked["accession"], "deaccessioned", reason="material lost")
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        make_wait(store, stocked, other, code="BO-3")


def test_partial_fills_accumulate_in_draft(store: Store, stocked: dict[str, int]) -> None:
    from sementa.distribution import add_item

    request_id = make_req(store, stocked)
    add_item(store, request_id, lot_id=stocked["lot"], quantity_seeds=200)
    wait_id = make_wait(store, stocked, request_id)
    filled = fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=120)
    assert filled.status == "partially_filled" and filled.remaining_seeds == 180
    # Draft fill allocates only: lot untouched, item merged 200 + 120.
    assert get_lot(store, stocked["lot"]).quantity_seeds == 5000
    assert [item.quantity_seeds for item in list_items(store, request_id)] == [320]
    with pytest.raises(ValidationError, match="exceeds backorder"):
        fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=181)
    done = fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=180)
    assert done.status == "filled" and done.fill_percent == 100.0
    assert [item.quantity_seeds for item in list_items(store, request_id)] == [500]
    with pytest.raises(RuleRefusedError, match="only open waits"):
        fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=1)
    # Approval deducts the merged item exactly once.
    approve_request(store, request_id)
    assert get_lot(store, stocked["lot"]).quantity_seeds == 4500


def test_fill_gates(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(store, stocked, request_id)
    other_accession = make_accession(store, stocked["taxon"], stocked["donor"], number="ACC-0002")
    foreign = make_lot(store, other_accession, stocked["chamber"], code="LOT-F", quantity_seeds=900)
    make_viability_test(store, foreign)
    with pytest.raises(ValidationError, match="not accession"):
        fulfilment.fill_backorder(store, wait_id, lot_id=foreign, quantity_seeds=10)
    untested = make_lot(
        store, stocked["accession"], stocked["chamber"], code="LOT-U", quantity_seeds=900
    )
    with pytest.raises(RuleRefusedError, match="no viability test"):
        fulfilment.fill_backorder(store, wait_id, lot_id=untested, quantity_seeds=10)
    waived = fulfilment.fill_backorder(
        store, wait_id, lot_id=untested, quantity_seeds=10, waiver_reason="only surviving sample"
    )
    assert waived.quantity_filled == 10
    weak = make_lot(
        store, stocked["accession"], stocked["chamber"], code="LOT-W", quantity_seeds=900
    )
    make_viability_test(store, weak, normal_seedlings=100)
    with pytest.raises(RuleRefusedError, match="under the 85%"):
        fulfilment.fill_backorder(store, wait_id, lot_id=weak, quantity_seeds=10)
    record_health_test(
        store,
        lot_id=stocked["lot"],
        test_date="2026-05-28",
        organism="Ustilago tritici",
        method="blotter",
        seeds_tested=300,
        infected_seeds=5,
        analyst="lab",
    )
    with pytest.raises(RuleRefusedError, match="blocked for distribution"):
        fulfilment.fill_backorder(
            store, wait_id, lot_id=stocked["lot"], quantity_seeds=10, waiver_reason="urgent"
        )


def test_fill_after_approval_deducts_and_cancel_returns(
    store: Store, stocked: dict[str, int]
) -> None:
    from sementa.distribution import add_item

    request_id = make_req(store, stocked)
    add_item(store, request_id, lot_id=stocked["lot"], quantity_seeds=200)
    approve_request(store, request_id)
    assert get_lot(store, stocked["lot"]).quantity_seeds == 4800
    wait_id = make_wait(store, stocked, request_id)
    fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=300)
    assert get_lot(store, stocked["lot"]).quantity_seeds == 4500
    assert [item.quantity_seeds for item in list_items(store, request_id)] == [500]
    transition_request(store, request_id, "cancelled")
    assert get_lot(store, stocked["lot"]).quantity_seeds == 5000


def test_closed_request_takes_no_promises(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(store, stocked, request_id)
    transition_request(store, request_id, "cancelled")
    with pytest.raises(RuleRefusedError, match="needs a live request"):
        fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=10)
    with pytest.raises(RuleRefusedError, match="needs a live request"):
        make_wait(store, stocked, request_id, code="BO-2")
    with pytest.raises(RuleRefusedError, match="needs a live request"):
        reservations.reserve_stock(
            store,
            code="RSV-1",
            lot_id=stocked["lot"],
            request_id=request_id,
            quantity_seeds=10,
            reason="paperwork",
        )


def test_cancel_backorder(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(store, stocked, request_id)
    with pytest.raises(ValidationError):
        fulfilment.cancel_backorder(store, wait_id, reason="")
    cancelled = fulfilment.cancel_backorder(
        store, wait_id, reason="requester accepted a substitute"
    )
    assert cancelled.status == "cancelled"
    assert cancelled.closed_reason == "requester accepted a substitute"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        fulfilment.cancel_backorder(store, wait_id, reason="again")
    # The line is free to wait again under a new code.
    assert make_wait(store, stocked, request_id, code="BO-2") != wait_id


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


def test_queue_order_needed_by_then_age(store: Store, stocked: dict[str, int]) -> None:
    specs = [
        ("BO-LATE", "2026-05-01", "2026-10-01", "normal"),
        ("BO-SOON", "2026-05-25", "2026-07-01", "low"),
        ("BO-UNDATED", "2026-04-01", None, "critical"),
        ("BO-SOON-OLDER", "2026-05-10", "2026-07-01", "normal"),
    ]
    for index, (code, requested, needed, priority) in enumerate(specs):
        request_id = make_req(store, stocked, f"REQ-{index}")
        make_wait(
            store,
            stocked,
            request_id,
            code=code,
            requested_date=requested,
            needed_by=needed,
            priority=priority,
        )
    queue = fulfilment_reports.backorder_queue(store, today=TODAY)
    assert [row["code"] for row in queue] == ["BO-SOON-OLDER", "BO-SOON", "BO-LATE", "BO-UNDATED"]
    assert queue[0]["queue_position"] == 1 and queue[0]["age_days"] == 22
    assert queue[-1]["days_to_needed_by"] is None
    overdue = fulfilment_reports.overdue_backorders(store, today=datetime.date(2026, 7, 5))
    assert [row["days_overdue"] for row in overdue] == [4, 4]


def test_rates_demand_recipients_cohorts(store: Store, stocked: dict[str, int]) -> None:
    first, second = make_req(store, stocked), make_req(store, stocked, "REQ-2")
    wait_id = make_wait(store, stocked, first, quantity_wanted=400, priority="critical")
    fulfilment.fill_backorder(store, wait_id, lot_id=stocked["lot"], quantity_seeds=100)
    make_wait(store, stocked, second, code="BO-2", quantity_wanted=600, requested_date="2026-04-15")
    rates = fulfilment_reports.fulfilment_rates(store)
    overall = rates["overall"]
    assert isinstance(overall, dict)
    assert overall["quantity_wanted"] == 1000 and overall["quantity_filled"] == 100
    assert overall["fulfilment_rate_percent"] == 10.0
    demand = fulfilment_reports.accession_demand(store)
    assert demand[0]["remaining"] == 900 and demand[0]["orderable_seeds"] == 5000
    assert demand[0]["coverable_now"] == 900
    recipients = fulfilment_reports.recipient_fulfilment(store)
    assert recipients[0]["open_waits"] == 2
    cohorts = fulfilment_reports.monthly_cohorts(store)
    assert [row["month"] for row in cohorts] == ["2026-04", "2026-05"]
    summary = fulfilment_reports.request_fulfilment(store, first)
    assert summary["remaining_seeds"] == 300
    assert summary["fulfilment_rate_percent"] == 25.0


def test_pressure_expiring_and_lot_availability(store: Store, stocked: dict[str, int]) -> None:
    first, second = make_req(store, stocked), make_req(store, stocked, "REQ-2")
    reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=first,
        quantity_seeds=5000,
        reason="whole lot earmarked",
        expires_date="2026-06-05",
    )
    make_wait(store, stocked, second, quantity_wanted=250)
    pressure = fulfilment_reports.reservation_pressure(store)
    assert pressure[0]["fully_held"] is True and pressure[0]["free_seeds"] == 0
    far_lot = make_lot(
        store, stocked["accession"], stocked["chamber"], code="LOT-FAR", quantity_seeds=400
    )
    reservations.reserve_stock(
        store,
        code="RSV-FAR",
        lot_id=far_lot,
        request_id=second,
        quantity_seeds=10,
        reason="next season",
        expires_date="2026-12-01",
    )
    expiring = fulfilment_reports.expiring_reservations(store, today=TODAY)
    assert [row["code"] for row in expiring] == ["RSV-1"]
    assert expiring[0]["days_to_expiry"] == 4
    late = fulfilment_reports.expiring_reservations(store, today=datetime.date(2026, 6, 8))
    assert late[0]["past_expiry_unswept"] is True
    availability = fulfilment_reports.lot_availability(store, stocked["lot"])
    assert availability["held_seeds"] == 5000 and availability["free_seeds"] == 0
    assert availability["open_demand_seeds"] == 250


def test_ageing_and_dashboard(store: Store, stocked: dict[str, int]) -> None:
    assert fulfilment_reports.fulfilment_dashboard(store, today=TODAY)["healthy"] is True
    request_id = make_req(store, stocked)
    make_wait(store, stocked, request_id, requested_date="2026-01-10", needed_by="2026-05-01")
    ancient = make_req(store, stocked, "REQ-OLD")
    make_wait(
        store, stocked, ancient, code="BO-OLD", requested_date="2025-10-01", needed_by="2026-12-01"
    )
    ageing = fulfilment_reports.ageing_report(store, today=TODAY)
    assert ageing["waits_by_age_band"]["91_180_days"] == 1  # type: ignore[index]
    assert ageing["waits_by_age_band"]["over_180_days"] == 1  # type: ignore[index]
    assert len(ageing["stale_waits"]) == 2  # type: ignore[arg-type]
    dashboard = fulfilment_reports.fulfilment_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list) and any("needed-by" in line for line in attention)


def test_records_and_listing(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(store, stocked, request_id)
    hold = reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=request_id,
        quantity_seeds=300,
        reason="paperwork",
    )
    wait = fulfilment.get_backorder(store, wait_id)
    assert wait.as_dict()["remaining_seeds"] == 300
    assert fulfilment.free_quantity(store, stocked["lot"]) == 4700
    assert [w.code for w in fulfilment.list_backorders(store, status="waiting")] == ["BO-1"]
    assert [h.code for h in fulfilment.list_reservations(store, status="held")] == ["RSV-1"]
    assert fulfilment.get_reservation_by_code(store, "RSV-1").id == hold.id


def test_partial_order_backorder_end_to_end(store: Store, stocked: dict[str, int]) -> None:
    from sementa import ordering

    summary = ordering.create_order(
        store,
        code="ORD-1",
        recipient_id=stocked["recipient"],
        purpose="research",
        requested_date="2026-05-20",
        lines=[(stocked["accession"], 6000)],
        allow_partial=True,
    )
    assert summary["backorder_seeds"] == 1000
    request_id = int(summary["id"])
    wait = fulfilment.open_backorder_for_shortfall(
        store,
        code="BO-1",
        request_id=request_id,
        accession_id=stocked["accession"],
        line_quantity=6000,
        needed_by="2026-09-01",
        priority="high",
    )
    assert wait.quantity_wanted == 1000
    harvest = make_lot(
        store,
        stocked["accession"],
        stocked["chamber"],
        code="LOT-H",
        quantity_seeds=1500,
        harvest_year=2026,
    )
    make_viability_test(store, harvest)
    filled = fulfilment.fill_backorder(store, wait.id, lot_id=harvest, quantity_seeds=1000)
    assert filled.status == "filled"
    approve_request(store, request_id)
    assert get_lot(store, stocked["lot"]).quantity_seeds == 0
    assert get_lot(store, harvest).quantity_seeds == 500
