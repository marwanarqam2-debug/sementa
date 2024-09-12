"""Glasshouse reports: occupancy, utilization, contention, dashboard."""

import datetime

import pytest

from sementa import glasshouse, glasshouse_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_glasshouse import TODAY, confirmed, make_booking, make_room


def test_occupancy_report(store: Store) -> None:
    room_id = make_room(store)
    other_id = make_room(store, "GH-2", climate_zone="tropical", bench_count=4, bench_area_m2=8.0)
    growing = confirmed(store, room_id, "BK-1", benches_reserved=6)
    glasshouse.activate_booking(store, growing, today=TODAY)
    make_booking(store, room_id, "BK-2", benches_reserved=3, purpose="trial")
    confirmed(store, other_id, "BK-3", benches_reserved=4)
    report = glasshouse_reports.occupancy_by_compartment(store, "2026-06-15")
    rows = {
        row["compartment_code"]: row  # type: ignore[union-attr]
        for row in report["compartments"]
    }  # type: ignore[union-attr]
    assert rows["GH-1"]["reserved_benches"] == 6
    assert rows["GH-1"]["requested_benches"] == 3
    assert rows["GH-1"]["free_benches"] == 4
    assert rows["GH-1"]["active_bookings"] == ["BK-1"]
    assert rows["GH-2"]["occupancy_percent"] == 100.0
    totals = report["totals"]
    assert totals["bench_count"] == 14 and totals["reserved_benches"] == 10  # type: ignore[index]


def test_utilization_clips_to_window(store: Store) -> None:
    room_id = make_room(store)
    confirmed(
        store,
        room_id,
        "BK-1",
        benches_reserved=5,
        start_date="2026-05-15",
        end_date="2026-06-15",
    )
    make_booking(
        store,
        room_id,
        "BK-2",
        benches_reserved=2,
        start_date="2026-06-01",
        end_date="2026-06-10",
    )
    report = glasshouse_reports.utilization(store, "2026-06-01", "2026-06-30")
    row = report["compartments"][0]  # type: ignore[index]
    # 5 benches x 15 in-window days; capacity 10 x 30.
    assert row["committed_bench_days"] == 75
    assert row["capacity_bench_days"] == 300
    assert row["utilization_percent"] == 25.0
    assert row["requested_bench_days"] == 20
    assert row["peak_benches"] == 5 and row["peak_date"] == "2026-06-01"
    with pytest.raises(ValidationError, match="predates"):
        glasshouse_reports.utilization(store, "2026-06-30", "2026-06-01")


def test_upcoming_and_awaiting_activation(store: Store) -> None:
    room_id = make_room(store)
    confirmed(
        store,
        room_id,
        "BK-SOON",
        benches_reserved=1,
        start_date="2026-06-15",
        end_date="2026-07-15",
    )
    confirmed(
        store, room_id, "BK-FAR", benches_reserved=1, start_date="2026-06-16", end_date="2026-07-16"
    )
    confirmed(
        store,
        room_id,
        "BK-LATE",
        benches_reserved=1,
        start_date="2026-05-20",
        end_date="2026-06-20",
    )
    report = glasshouse_reports.upcoming_starts(store, today=TODAY)
    assert [row["code"] for row in report["starts"]] == ["BK-SOON"]  # type: ignore[union-attr]
    assert report["starts"][0]["days_until_start"] == 14  # type: ignore[index]
    awaiting = report["awaiting_activation"]
    assert [row["code"] for row in awaiting] == ["BK-LATE"]  # type: ignore[union-attr]
    assert awaiting[0]["days_since_start"] == 12  # type: ignore[index]
    wider = glasshouse_reports.upcoming_starts(store, within_days=30, today=TODAY)
    assert len(wider["starts"]) == 2  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="within_days"):
        glasshouse_reports.upcoming_starts(store, within_days=400, today=TODAY)


def test_overdue_active_grace_boundary(store: Store) -> None:
    room_id = make_room(store)
    for code, end in (("BK-GRACE", "2026-05-25"), ("BK-LATE", "2026-05-24")):
        booking_id = confirmed(
            store,
            room_id,
            code,
            benches_reserved=1,
            start_date="2026-05-01",
            end_date=end,
        )
        glasshouse.activate_booking(store, booking_id, today=datetime.date(2026, 5, 1))
    rows = glasshouse_reports.overdue_active(store, today=TODAY)
    assert [row["code"] for row in rows] == ["BK-LATE", "BK-GRACE"]
    assert rows[0]["days_overdue"] == 8 and rows[0]["beyond_grace"] is True
    assert rows[1]["days_overdue"] == 7 and rows[1]["beyond_grace"] is False


def test_purpose_mix_and_requester_load(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=5, requester="ana")
    confirmed(
        store,
        room_id,
        "BK-2",
        benches_reserved=5,
        purpose="trial",
        requester="ben",
        start_date="2026-07-01",
        end_date="2026-07-10",
    )
    make_booking(
        store,
        room_id,
        "BK-3",
        benches_reserved=2,
        purpose="quarantine",
        requester="ana",
        start_date="2026-08-01",
        end_date="2026-08-10",
    )
    mix = {row["purpose"]: row for row in glasshouse_reports.purpose_mix(store)}
    assert mix["regeneration"]["committed_bench_days"] == 150
    assert mix["trial"]["committed_bench_days"] == 50
    assert mix["regeneration"]["share_percent"] == 75.0
    assert mix["quarantine"]["requested_bench_days"] == 20
    assert mix["nursery"]["bookings"] == 0 and mix["nursery"]["share_percent"] == 0.0
    load = glasshouse_reports.requester_load(store)
    assert load[0]["requester"] == "ana"
    assert load[0]["fenced_bench_days"] == 150
    assert load[0]["requested_bookings"] == 1
    assert load[0]["compartments"] == ["GH-1"]
    assert load[1]["requester"] == "ben" and load[1]["next_start"] == "2026-07-01"


def test_contention_reasons_and_fitting_asks(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=8)
    make_booking(store, room_id, "BK-FITS", benches_reserved=2)
    make_booking(
        store,
        room_id,
        "BK-TIGHT",
        benches_reserved=3,
        start_date="2026-06-05",
        end_date="2026-06-20",
    )
    closed_id = make_room(store, "GH-2", status="closed")
    make_booking(store, closed_id, "BK-CLOSED", benches_reserved=1)
    queue = glasshouse_reports.contention_queue(store, today=TODAY)
    codes = [row["code"] for row in queue]
    assert "BK-FITS" not in codes
    tight = next(row for row in queue if row["code"] == "BK-TIGHT")
    assert tight["shortfall_benches"] == 1 and tight["starting_soon"] is True
    shut = next(row for row in queue if row["code"] == "BK-CLOSED")
    assert "closed" in str(shut["reason"]) and shut["shortfall_benches"] == 0


def test_dashboard_healthy_and_attention(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=4)
    dashboard = glasshouse_reports.glasshouse_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is True and dashboard["attention"] == []
    make_booking(
        store, room_id, "BK-2", benches_reserved=9, start_date="2026-06-10", end_date="2026-06-20"
    )
    dashboard = glasshouse_reports.glasshouse_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "cannot be confirmed" in attention
    assert "unconfirmed" in attention
