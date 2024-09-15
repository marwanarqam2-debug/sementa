"""Glasshouse: compartments, bench bookings, and peak capacity."""

import datetime

import pytest

from conftest import run_json_line, run_ok_line
from sementa import glasshouse, glasshouse_reports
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


def test_peak_triple_overlap_and_shared_boundary_day(store: Store) -> None:
    room_id = make_room(store)
    confirmed(
        store, room_id, "BK-A", benches_reserved=5, start_date="2026-06-01", end_date="2026-06-10"
    )
    confirmed(
        store, room_id, "BK-B", benches_reserved=5, start_date="2026-06-10", end_date="2026-06-20"
    )
    # 10 June is shared by both: the peak day, fully fenced.
    peak = glasshouse.peak_occupancy(store, room_id, "2026-06-01", "2026-06-20")
    assert peak["peak_benches"] == 10 and peak["peak_date"] == "2026-06-10"
    squeezed = make_booking(
        store,
        room_id,
        "BK-C",
        benches_reserved=1,
        start_date="2026-06-10",
        end_date="2026-06-10",
    )
    with pytest.raises(RuleRefusedError, match="2026-06-10"):
        glasshouse.confirm_booking(store, squeezed)
    after = make_booking(
        store,
        room_id,
        "BK-D",
        benches_reserved=5,
        start_date="2026-06-11",
        end_date="2026-06-12",
    )
    assert glasshouse.confirm_booking(store, after).status == "confirmed"


def test_requested_bookings_do_not_block(store: Store) -> None:
    room_id = make_room(store)
    first = make_booking(store, room_id, "BK-1", benches_reserved=10)
    second = make_booking(store, room_id, "BK-2", benches_reserved=10)
    assert glasshouse.free_benches(store, room_id, "2026-06-15")["free_benches"] == 10
    glasshouse.confirm_booking(store, first)
    with pytest.raises(RuleRefusedError, match="peaks at 10"):
        glasshouse.confirm_booking(store, second)
    queue = glasshouse_reports.contention_queue(store, today=TODAY)
    assert [row["code"] for row in queue] == ["BK-2"]
    assert queue[0]["shortfall_benches"] == 10


def test_cancel_and_complete_free_capacity(store: Store) -> None:
    room_id = make_room(store)
    first = confirmed(store, room_id, "BK-1", benches_reserved=10)
    second = make_booking(store, room_id, "BK-2", benches_reserved=10)
    glasshouse.cancel_booking(store, first, reason="seed lot failed health test")
    cancelled = glasshouse.get_booking(store, first)
    assert cancelled.status == "cancelled"
    assert cancelled.closed_reason == "seed lot failed health test"
    glasshouse.confirm_booking(store, second)
    glasshouse.activate_booking(store, second, today=datetime.date(2026, 6, 10))
    glasshouse.complete_booking(store, second, today=datetime.date(2026, 6, 20))
    third = make_booking(store, room_id, "BK-3", benches_reserved=10)
    assert glasshouse.confirm_booking(store, third).status == "confirmed"


def test_cancel_rules(store: Store) -> None:
    room_id = make_room(store)
    booking_id = make_booking(store, room_id)
    with pytest.raises(ValidationError, match="reason"):
        glasshouse.cancel_booking(store, booking_id, reason="")
    glasshouse.cancel_booking(store, booking_id, reason="no longer needed")
    with pytest.raises(RuleRefusedError, match="cannot move from cancelled"):
        glasshouse.cancel_booking(store, booking_id, reason="again")
    done = confirmed(store, room_id, "BK-2")
    glasshouse.activate_booking(store, done, today=TODAY)
    glasshouse.complete_booking(store, done, today=TODAY)
    with pytest.raises(RuleRefusedError, match="cannot move from completed"):
        glasshouse.cancel_booking(store, done, reason="too late")


def test_activate_window_boundaries(store: Store) -> None:
    room_id = make_room(store)
    booking_id = confirmed(store, room_id, "BK-1", start_date="2026-06-10", end_date="2026-06-20")
    with pytest.raises(RuleRefusedError, match="cannot activate"):
        glasshouse.activate_booking(store, booking_id, today=datetime.date(2026, 6, 9))
    active = glasshouse.activate_booking(store, booking_id, today=datetime.date(2026, 6, 10))
    assert active.status == "active"
    with pytest.raises(RuleRefusedError, match="only confirmed"):
        glasshouse.activate_booking(store, booking_id, today=datetime.date(2026, 6, 11))
    last_day = confirmed(
        store,
        room_id,
        "BK-2",
        benches_reserved=1,
        start_date="2026-06-10",
        end_date="2026-06-20",
    )
    assert (
        glasshouse.activate_booking(store, last_day, today=datetime.date(2026, 6, 20)).status
        == "active"
    )
    missed = confirmed(
        store,
        room_id,
        "BK-3",
        benches_reserved=1,
        start_date="2026-05-01",
        end_date="2026-05-31",
    )
    with pytest.raises(RuleRefusedError, match="ended 2022-05-31"):
        glasshouse.activate_booking(store, missed, today=TODAY)
    requested = make_booking(store, room_id, "BK-4", benches_reserved=1)
    with pytest.raises(RuleRefusedError, match="only confirmed"):
        glasshouse.activate_booking(store, requested, today=TODAY)


def test_complete_rules(store: Store) -> None:
    room_id = make_room(store)
    active = confirmed(store, room_id, "BK-1")
    glasshouse.activate_booking(store, active, today=TODAY)
    done = glasshouse.complete_booking(store, active, today=datetime.date(2026, 6, 5))
    assert done.status == "completed" and done.closed_reason == ""
    pending = confirmed(store, room_id, "BK-2", benches_reserved=1)
    with pytest.raises(RuleRefusedError, match="activate it or cancel"):
        glasshouse.complete_booking(store, pending, today=datetime.date(2026, 6, 30))
    elapsed = glasshouse.complete_booking(store, pending, today=datetime.date(2026, 7, 1))
    assert elapsed.status == "completed"
    requested = make_booking(store, room_id, "BK-3", benches_reserved=1)
    with pytest.raises(RuleRefusedError, match="only active or elapsed"):
        glasshouse.complete_booking(store, requested, today=datetime.date(2026, 8, 1))
    with pytest.raises(RuleRefusedError, match="only active or elapsed"):
        glasshouse.complete_booking(store, active, today=TODAY)


def test_active_survives_maintenance_and_activates(store: Store) -> None:
    room_id = make_room(store)
    growing = confirmed(store, room_id, "BK-1", benches_reserved=3)
    glasshouse.activate_booking(store, growing, today=TODAY)
    promised = confirmed(store, room_id, "BK-2", benches_reserved=3)
    glasshouse.set_compartment_status(store, room_id, "maintenance")
    # The promise made while open is honoured; new promises refuse.
    assert glasshouse.activate_booking(store, promised, today=TODAY).status == "active"
    dashboard = glasshouse_reports.glasshouse_dashboard(store, today=TODAY)
    named = [row["code"] for row in dashboard["active_in_unavailable"]]  # type: ignore[union-attr]
    assert named == ["BK-1", "BK-2"]
    assert dashboard["healthy"] is False
    glasshouse.complete_booking(store, growing, today=TODAY)
    glasshouse.complete_booking(store, promised, today=TODAY)
    assert glasshouse_reports.glasshouse_dashboard(store, today=TODAY)["healthy"]


def test_free_benches_and_peak_empty_room(store: Store) -> None:
    room_id = make_room(store)
    free = glasshouse.free_benches(store, room_id, today=TODAY)
    assert free["free_benches"] == 10 and free["bookable"] is True
    peak = glasshouse.peak_occupancy(store, room_id, "2026-06-01", "2026-06-30")
    assert peak["peak_benches"] == 0 and peak["peak_date"] is None
    assert peak["peak_percent"] == 0.0
    with pytest.raises(ValidationError, match="predates"):
        glasshouse.peak_occupancy(store, room_id, "2026-06-30", "2026-06-01")
    confirmed(store, room_id, "BK-1", benches_reserved=7)
    free = glasshouse.free_benches(store, room_id, "2026-06-15")
    assert free["reserved_benches"] == 7 and free["free_benches"] == 3
    outside = glasshouse.free_benches(store, room_id, "2026-08-01")
    assert outside["free_benches"] == 10


def test_cli_glasshouse_flow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok_line(
        db,
        "glasshouse compartment-create --code GH-1 --name 'Temperate house'"
        " --climate-zone temperate --bench-count 10 --bench-area-m2 24",
    )
    run_ok_line(
        db,
        "glasshouse booking-request --code BK-1 --compartment-id 1"
        " --purpose regeneration --benches-reserved 6"
        " --start-date 2022-06-01 --end-date 2022-06-30 --requester ana",
    )
    code, payload = run_json_line(db, capsys, "glasshouse preview-confirm 1")
    assert code == 0 and payload["fits"] is True  # type: ignore[index]
    run_ok_line(db, "glasshouse confirm 1")
    run_ok_line(db, "glasshouse activate 1")
    code, payload = run_json_line(db, capsys, "glasshouse occupancy")
    assert payload["totals"]["reserved_benches"] == 6  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse dashboard")
    assert code == 0 and payload["healthy"] is True  # type: ignore[index]
    run_ok_line(db, "glasshouse complete 1")
    code, payload = run_json_line(db, capsys, "glasshouse booking-show 1")
    assert payload["status"] == "completed"  # type: ignore[index]
    code, _payload = run_json_line(db, capsys, "glasshouse contention")
    assert code == 0
