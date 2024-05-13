"""Fulfilment reporting suites split from test_fulfilment.

Queue order, rates, demand, pressure, ageing, and dashboard
suites read the waits and holds the lifecycle suite opens and
fills; helpers live in test_fulfilment.
"""

import datetime

from conftest import make_lot
from sementa import fulfilment, fulfilment_reports
from sementa import fulfilment_reservations as reservations
from sementa.store import Store
from test_fulfilment import make_req, make_wait

TODAY = datetime.date(2026, 6, 1)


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
