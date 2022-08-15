"""Germplasm ordering: catalogue honesty, allocation, shipment tracking."""

import datetime

import pytest

from conftest import (
    approve_request,
    certify_request,
    make_chamber,
    make_lot,
    make_viability_test,
    run,
    run_json,
)
from sementa import ordering
from sementa.distribution import get_request, set_mta, set_payment, transition_request
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def order(store: Store, stocked: dict[str, int], quantity: int = 300, **kw: object) -> dict:
    return ordering.create_order(
        store,
        code=str(kw.pop("code", "ORD-1")),
        recipient_id=stocked["recipient"],
        purpose="research",
        requested_date="2026-05-20",
        lines=[(stocked["accession"], quantity)],
        **kw,  # type: ignore[arg-type]
    )


def test_catalogue_only_promises_proven_seed(store: Store, stocked: dict[str, int]) -> None:
    entries = ordering.catalogue(store, family="Poaceae")
    assert [e["accession_number"] for e in entries] == ["ACC-0001"]
    assert entries[0]["orderable_seeds"] == 5000
    assert ordering.catalogue(store, genus="Zea") == []
    assert ordering.catalogue(store, min_seeds=6000) == []
    stock = ordering.availability(store, stocked["accession"])
    assert stock["orderable_seeds"] == 5000
    assert stock["untested_seeds"] == 0


def test_untested_and_below_floor_seed_is_not_orderable(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    stock = ordering.availability(store, seeded_ids["accession"])
    assert stock["orderable_seeds"] == 0
    assert stock["untested_seeds"] == 5000
    plan = ordering.allocation_plan(store, seeded_ids["accession"], 100)
    assert plan["shortfall_seeds"] == 100
    allowed = ordering.allocation_plan(store, seeded_ids["accession"], 100, allow_untested=True)
    assert allowed["allocated_seeds"] == 100
    make_viability_test(store, seeded_ids["lot"], normal_seedlings=100)
    stock = ordering.availability(store, seeded_ids["accession"])
    assert stock["below_floor_seeds"] == 5000
    assert ordering.catalogue(store) == []


def test_allocation_prefers_active_stock_and_splits(store: Store, stocked: dict[str, int]) -> None:
    active = make_chamber(
        store,
        code="ACT-1",
        name="Active",
        chamber_type="active",
        temperature_c=5.0,
        relative_humidity=30.0,
        capacity_lots=50,
    )
    working = make_lot(
        store,
        stocked["accession"],
        active,
        code="LOT-W",
        quantity_seeds=120,
        harvest_year=2024,
    )
    make_viability_test(store, working, seeds_tested=100, normal_seedlings=92)
    plan = ordering.allocation_plan(store, stocked["accession"], 200)
    picks = plan["picks"]
    assert isinstance(picks, list)
    assert [(p["lot_code"], p["allocated_seeds"]) for p in picks] == [
        ("LOT-W", 120),
        ("LOT-1", 80),
    ]
    assert plan["shortfall_seeds"] == 0


def test_create_order_shortfall_and_partial(store: Store, stocked: dict[str, int]) -> None:
    with pytest.raises(RuleRefusedError, match="short 1000"):
        order(store, stocked, 6000)
    assert store.count("distribution_requests") == 0
    summary = order(store, stocked, 6000, allow_partial=True)
    assert summary["backorder_seeds"] == 1000
    assert summary["total_seeds"] == 5000
    with pytest.raises(ValidationError, match="at least one line"):
        ordering.create_order(
            store,
            code="ORD-2",
            recipient_id=stocked["recipient"],
            purpose="research",
            requested_date="2026-05-20",
            lines=[],
        )


def approve(store: Store, request_id: int) -> None:
    approve_request(store, request_id)
    set_mta(store, request_id, reference="MTA-1", status="signed")
    set_payment(store, request_id, "paid")
    certify_request(store, request_id)


def test_pick_dispatch_deliver_lifecycle(store: Store, stocked: dict[str, int]) -> None:
    summary = order(store, stocked)
    request_id = int(summary["id"])
    with pytest.raises(RuleRefusedError, match="picking starts"):
        ordering.pick_list(store, request_id)
    approve(store, request_id)
    picks = ordering.pick_list(store, request_id)
    assert picks["total_seeds"] == 300
    assert picks["chambers"] == ["BASE-1"]
    shipment = ordering.record_shipment(
        store,
        code="SHP-1",
        request_id=request_id,
        carrier="DHL",
        tracking_reference="TRK-9",
        dispatched_date="2026-06-01",
        expected_date="2026-06-05",
        packages=2,
        weight_grams=450.0,
    )
    assert get_request(store, request_id).status == "shipped"
    assert ordering.overdue_deliveries(store, today=datetime.date(2026, 6, 4)) == []
    overdue = ordering.overdue_deliveries(store, today=datetime.date(2026, 6, 8))
    assert overdue[0]["days_overdue"] == 3
    dashboard = ordering.order_dashboard(store, today=datetime.date(2026, 6, 8))
    assert dashboard["healthy"] is False
    moved = ordering.update_shipment(store, shipment.id, "in_transit")
    assert moved.status == "in_transit"
    delivered = ordering.update_shipment(
        store,
        shipment.id,
        "delivered",
        delivered_date="2026-06-09",
        today=datetime.date(2026, 6, 9),
    )
    assert delivered.delivered_date == datetime.date(2026, 6, 9)
    assert get_request(store, request_id).status == "received"
    with pytest.raises(RuleRefusedError):
        ordering.update_shipment(store, shipment.id, "lost")


def test_dispatch_refusal_rolls_back_shipment(store: Store, stocked: dict[str, int]) -> None:
    summary = order(store, stocked)
    request_id = int(summary["id"])
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "approved")
    # No MTA/payment: dispatch must refuse and leave no parcel behind.
    with pytest.raises(RuleRefusedError, match="signed MTA"):
        ordering.record_shipment(store, code="SHP-1", request_id=request_id)
    assert store.count("shipments") == 0
    assert get_request(store, request_id).status == "approved"
    set_mta(store, request_id, reference="MTA-1", status="signed")
    set_payment(store, request_id, "paid")
    certify_request(store, request_id)
    with pytest.raises(ValidationError, match="expected_date"):
        ordering.record_shipment(
            store,
            code="SHP-2",
            request_id=request_id,
            dispatched_date="2026-06-01",
            expected_date="2026-05-01",
        )


def test_order_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "order", "catalogue") == 1
    code, payload = run_json(db, capsys, "order", "dashboard")
    assert code == 0
    assert isinstance(payload, dict) and payload["catalogue_accessions"] == 0
    assert run(db, "order", "overdue") == 0
    code, _ = run_json(
        db,
        capsys,
        "order",
        "create",
        "--code",
        "ORD-1",
        "--recipient-id",
        "1",
        "--purpose",
        "research",
        "--requested-date",
        "2026-05-20",
        "--lines",
        "bogus",
    )
    assert code == 2


def test_shipment_returned_and_lost_flag_dashboard(store: Store, stocked: dict[str, int]) -> None:
    summary = order(store, stocked, code="ORD-7")
    request_id = int(summary["id"])
    approve(store, request_id)
    shipment = ordering.record_shipment(
        store, code="SHP-7", request_id=request_id, dispatched_date="2026-06-01"
    )
    returned = ordering.update_shipment(store, shipment.id, "returned")
    assert returned.delivered_date is None
    dashboard = ordering.order_dashboard(store)
    assert dashboard["shipments_by_status"] == {"returned": 1}
    assert dashboard["healthy"] is False
    assert [s.code for s in ordering.list_shipments(store, status="returned")] == ["SHP-7"]


def test_catalogue_filters_and_pick_weight(store: Store, stocked: dict[str, int]) -> None:
    assert ordering.catalogue(store, origin_country="ET") == []
    entries = ordering.catalogue(store, genus="Triticum", limit=1, offset=0)
    assert entries[0]["genus"] == "Triticum"
    summary = order(store, stocked, code="ORD-8")
    request_id = int(summary["id"])
    transition_request(store, request_id, "submitted")
    picks = ordering.pick_list(store, request_id)
    assert picks["estimated_weight_g"] is None  # lot has no thousand-seed weight
    assert picks["picks"][0]["container_type"]
