"""Glasshouse: compartments, bench bookings, and peak capacity."""

import datetime

import pytest

from sementa import glasshouse
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_room(store: Store, code: str = "GH-1", **kw: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        name="Temperate house",
        climate_zone="temperate",
        bench_count=10,
        bench_area_m2=24.0,
        notes="north bench shaded",
    )
    return glasshouse.create_compartment(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_booking(store: Store, room_id: int, code: str = "BK-1", **kw: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        compartment_id=room_id,
        purpose="regeneration",
        benches_reserved=4,
        start_date="2026-06-01",
        end_date="2026-06-30",
        requester="curator-a",
    )
    return glasshouse.request_booking(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def confirmed(store: Store, room_id: int, code: str, **kw: object) -> int:
    booking_id = make_booking(store, room_id, code, **kw)
    glasshouse.confirm_booking(store, booking_id)
    return booking_id


def test_create_compartment_rules(store: Store) -> None:
    room_id = make_room(store)
    room = glasshouse.get_compartment_by_code(store, "GH-1")
    assert room.id == room_id and room.is_open
    assert room.area_per_bench_m2 == 2.4
    assert room.as_dict()["climate_zone"] == "temperate"
    with pytest.raises(ConflictError, match="already exists"):
        make_room(store)
    with pytest.raises(ValidationError, match="bench_count"):
        make_room(store, "GH-2", bench_count=0)
    with pytest.raises(ValidationError, match="bench_area_m2"):
        make_room(store, "GH-2", bench_area_m2=0)
    with pytest.raises(ValidationError, match="climate_zone"):
        make_room(store, "GH-2", climate_zone="tundra")
    with pytest.raises(ValidationError, match="status"):
        make_room(store, "GH-2", status="ajar")
    closed = glasshouse.create_compartment(
        store,
        code="GH-9",
        name="Cold store annex",
        climate_zone="cold",
        bench_count=2,
        bench_area_m2=3.0,
        status="closed",
    )
    assert not closed.is_open
    assert [r.code for r in glasshouse.list_compartments(store, status="closed")] == ["GH-9"]
    assert len(glasshouse.list_compartments(store, climate_zone="temperate")) == 1


def test_compartment_status_moves(store: Store) -> None:
    room_id = make_room(store)
    with pytest.raises(ConflictError, match="already open"):
        glasshouse.set_compartment_status(store, room_id, "open")
    room = glasshouse.set_compartment_status(store, room_id, "maintenance")
    assert room.status == "maintenance" and not room.is_open
    room = glasshouse.set_compartment_status(store, room_id, "closed")
    assert room.status == "closed"
    room = glasshouse.set_compartment_status(store, room_id, "open")
    assert room.is_open
    with pytest.raises(ValidationError, match="status"):
        glasshouse.set_compartment_status(store, room_id, "ajar")


def test_request_booking_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    room_id = make_room(store)
    booking_id = make_booking(store, room_id, accession_id=seeded_ids["accession"])
    booking = glasshouse.get_booking_by_code(store, "BK-1")
    assert booking.id == booking_id and booking.status == "requested"
    assert booking.window_days == 30 and booking.bench_days == 120
    assert booking.is_open and not booking.fences_benches
    nursery = make_booking(store, room_id, "BK-2", purpose="nursery", accession_id=None)
    assert glasshouse.get_booking(store, nursery).accession_id is None
    with pytest.raises(ValidationError, match="exceeds compartment"):
        make_booking(store, room_id, "BK-3", benches_reserved=11)
    with pytest.raises(ValidationError, match="benches_reserved"):
        make_booking(store, room_id, "BK-3", benches_reserved=0)
    with pytest.raises(ValidationError, match="predates"):
        make_booking(store, room_id, "BK-3", start_date="2026-07-01", end_date="2026-06-01")
    with pytest.raises(ValidationError, match="purpose"):
        make_booking(store, room_id, "BK-3", purpose="storage")
    with pytest.raises(ValidationError, match="requester"):
        make_booking(store, room_id, "BK-3", requester="  ")
    with pytest.raises(NotFoundError):
        make_booking(store, room_id, "BK-3", accession_id=999)
    with pytest.raises(NotFoundError):
        make_booking(store, 999, "BK-3")
    set_accession_status(store, seeded_ids["accession"], "deaccessioned", reason="lost")
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        make_booking(store, room_id, "BK-3", accession_id=seeded_ids["accession"])
    rows = glasshouse.list_bookings(store, compartment_id=room_id, status="requested")
    assert [row.code for row in rows] == ["BK-1", "BK-2"]


def test_request_allowed_in_maintenance_but_confirm_refused(store: Store) -> None:
    room_id = make_room(store, status="maintenance")
    booking_id = make_booking(store, room_id)
    with pytest.raises(RuleRefusedError, match="maintenance"):
        glasshouse.confirm_booking(store, booking_id)
    glasshouse.set_compartment_status(store, room_id, "open")
    assert glasshouse.confirm_booking(store, booking_id).status == "confirmed"
    with pytest.raises(RuleRefusedError, match="only requested"):
        glasshouse.confirm_booking(store, booking_id)


def test_confirm_exact_capacity_and_one_over(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=6)
    exact = make_booking(store, room_id, "BK-2", benches_reserved=4)
    assert glasshouse.confirm_booking(store, exact).fences_benches
    over = make_booking(store, room_id, "BK-3", benches_reserved=1)
    with pytest.raises(RuleRefusedError, match="peaks at 10 of 10"):
        glasshouse.confirm_booking(store, over)


def test_peak_is_not_pairwise_sum(store: Store) -> None:
    # Neighbours on disjoint days never stack: each pairwise sum with
    # the candidate is 10, but no single day exceeds 6 + 4.
    room_id = make_room(store)
    confirmed(
        store, room_id, "BK-A", benches_reserved=6, start_date="2026-06-01", end_date="2026-06-10"
    )
    confirmed(
        store, room_id, "BK-B", benches_reserved=6, start_date="2026-06-11", end_date="2026-06-20"
    )
    candidate = make_booking(
        store,
        room_id,
        "BK-C",
        benches_reserved=4,
        start_date="2026-06-05",
        end_date="2026-06-15",
    )
    peak = glasshouse.peak_occupancy(store, room_id, "2026-06-05", "2026-06-15")
    assert peak["peak_benches"] == 6 and peak["headroom_benches"] == 4
    assert glasshouse.confirm_booking(store, candidate).status == "confirmed"
