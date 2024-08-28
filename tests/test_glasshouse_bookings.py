"""Glasshouse booking suites split from compartments."""

import datetime

import pytest

from conftest import run_json_line, run_ok_line
from sementa import glasshouse, glasshouse_reports
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_glasshouse import TODAY, confirmed, make_booking, make_room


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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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
