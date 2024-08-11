"""Glasshouse reports: occupancy, utilization, and the queues.

The core module promises benches; these reports read the promises
back as estate management: how full each room is on a date, how
much of the house's bench-days a window used, and the queues that
need a person -- confirmed starts approaching, active bookings
overrunning, requested asks that cannot currently be promised.

Reading the numbers honestly:

- Occupancy counts confirmed and active bookings only. Requested
  benches sit beside them as demand, never inside the reserved
  figure, because an ask is not occupancy.
- Utilization is bench-days over bench-days, clipped to the
  reporting window. Cancelled bookings contribute nothing;
  completed ones do, because the benches really were used.
- The contention queue re-runs the confirmation test for every
  requested booking. An ask that fits is a decision waiting, not
  contention; the dashboard counts the two separately.
- Overdue is active past the booked end. Every overrun lists,
  but only those beyond the grace period escalate the dashboard.
  Overdue bookings no longer fence future confirmations, which is
  why they stay named until completion is recorded.
- Purpose mix and requester load count bench-days, not bookings:
  a two-bench week and a twenty-bench season are not equal claims
  on the house. Shares are of committed bench-days; requested
  demand is stated beside, not inside.
- Active or confirmed bookings in maintenance/closed rooms are
  always named, so nobody schedules fumigation over a quarantine
  grow-out by reading only the room status.
"""

import datetime

from sementa import declarations, glasshouse, validation
from sementa.store import Store


def _all_bookings(store: Store) -> list[glasshouse.BenchBooking]:
    """Every booking, in start-date order, for report arithmetic."""
    return glasshouse.list_bookings(store, limit=10000)


def _booking_row(
    store: Store, booking: glasshouse.BenchBooking, **extra: object
) -> dict[str, object]:
    """One booking as a report row, room and accession named."""
    compartment = glasshouse.get_compartment(store, booking.compartment_id)
    return {
        **booking.as_dict(),
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        **extra,
    }


def occupancy_by_compartment(
    store: Store,
    on_date: str | datetime.date | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Every room on one date: reserved, free, and unanswered demand."""
    day = (
        validation.parse_date("on_date", on_date)
        if on_date is not None
        else validation.resolve_today(today)
    )
    bookings = _all_bookings(store)
    rows: list[dict[str, object]] = []
    for compartment in glasshouse.list_compartments(store, limit=10000):
        covering = [
            booking
            for booking in bookings
            if booking.compartment_id == compartment.id
            and booking.start_date <= day <= booking.end_date
        ]
        reserved = sum(b.benches_reserved for b in covering if b.fences_benches)
        requested = sum(b.benches_reserved for b in covering if b.status == "requested")
        rows.append(
            {
                "compartment_id": compartment.id,
                "compartment_code": compartment.code,
                "climate_zone": compartment.climate_zone,
                "compartment_status": compartment.status,
                "bench_count": compartment.bench_count,
                "reserved_benches": reserved,
                "free_benches": compartment.bench_count - reserved,
                "requested_benches": requested,
                "occupancy_percent": validation.percent(reserved, compartment.bench_count),
                "active_bookings": [b.code for b in covering if b.status == "active"],
                "confirmed_bookings": [b.code for b in covering if b.status == "confirmed"],
            }
        )
    total_benches = sum(int(str(row["bench_count"])) for row in rows)
    total_reserved = sum(int(str(row["reserved_benches"])) for row in rows)
    return {
        "date": day.isoformat(),
        "compartments": rows,
        "totals": {
            "compartments": len(rows),
            "bench_count": total_benches,
            "reserved_benches": total_reserved,
            "free_benches": total_benches - total_reserved,
            "occupancy_percent": validation.percent(total_reserved, total_benches),
        },
    }


def _clipped_bench_days(
    booking: glasshouse.BenchBooking,
    window_start: datetime.date,
    window_end: datetime.date,
) -> int:
    """A booking's bench-days falling inside a reporting window."""
    first = max(booking.start_date, window_start)
    last = min(booking.end_date, window_end)
    if first > last:
        return 0
    return booking.benches_reserved * ((last - first).days + 1)


def utilization(
    store: Store,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> dict[str, object]:
    """Bench-days used against bench-days available, room by room.

    Committed bench-days count confirmed, active, and completed
    bookings clipped to the window; requested bench-days are the
    unanswered demand over the same window, stated separately so a
    quiet room with a long queue reads differently from a quiet
    room nobody wants.
    """
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    window_days = (end - start).days + 1
    bookings = _all_bookings(store)
    rows: list[dict[str, object]] = []
    for compartment in glasshouse.list_compartments(store, limit=10000):
        mine = [b for b in bookings if b.compartment_id == compartment.id]
        committed = sum(
            _clipped_bench_days(b, start, end)
            for b in mine
            if b.status in ("confirmed", "active", "completed")
        )
        requested = sum(_clipped_bench_days(b, start, end) for b in mine if b.status == "requested")
        capacity = compartment.bench_count * window_days
        peak = glasshouse.peak_occupancy(store, compartment.id, start, end)
        rows.append(
            {
                "compartment_id": compartment.id,
                "compartment_code": compartment.code,
                "climate_zone": compartment.climate_zone,
                "compartment_status": compartment.status,
                "bench_count": compartment.bench_count,
                "capacity_bench_days": capacity,
                "committed_bench_days": committed,
                "requested_bench_days": requested,
                "utilization_percent": validation.percent(committed, capacity),
                "peak_benches": peak["peak_benches"],
                "peak_date": peak["peak_date"],
            }
        )
    capacity_total = sum(int(str(row["capacity_bench_days"])) for row in rows)
    committed_total = sum(int(str(row["committed_bench_days"])) for row in rows)
    return {
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "window_days": window_days,
        "compartments": rows,
        "totals": {
            "capacity_bench_days": capacity_total,
            "committed_bench_days": committed_total,
            "utilization_percent": validation.percent(committed_total, capacity_total),
        },
    }


def upcoming_starts(
    store: Store,
    *,
    within_days: int = declarations.GLASSHOUSE_BOOKING_WARNING_DAYS,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Confirmed bookings starting soon, and any awaiting activation.

    A confirmed booking whose start has passed but whose window is
    still running is not upcoming, it is late to activate: plants
    may be on benches unrecorded, or the requester may have
    silently given up. It is listed separately because the phone
    call differs from preparing benches for a future start.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=window)
    starts: list[dict[str, object]] = []
    awaiting: list[dict[str, object]] = []
    for booking in _all_bookings(store):
        if booking.status != "confirmed":
            continue
        if as_of <= booking.start_date <= horizon:
            starts.append(
                _booking_row(
                    store,
                    booking,
                    days_until_start=(booking.start_date - as_of).days,
                )
            )
        elif booking.start_date < as_of <= booking.end_date:
            awaiting.append(
                _booking_row(
                    store,
                    booking,
                    days_since_start=(as_of - booking.start_date).days,
                )
            )
    starts.sort(key=lambda row: (str(row["start_date"]), str(row["code"])))
    awaiting.sort(key=lambda row: (str(row["start_date"]), str(row["code"])))
    return {
        "as_of": as_of.isoformat(),
        "within_days": window,
        "starts": starts,
        "awaiting_activation": awaiting,
    }


def overdue_active(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active bookings past their end date, worst overrun first."""
    as_of = validation.resolve_today(today)
    rows = [
        _booking_row(
            store,
            booking,
            days_overdue=(as_of - booking.end_date).days,
            beyond_grace=(as_of - booking.end_date).days
            > declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS,
        )
        for booking in _all_bookings(store)
        if booking.status == "active" and booking.end_date < as_of
    ]
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["code"])))
    return rows


def purpose_mix(store: Store) -> list[dict[str, object]]:
    """Committed bench-days by purpose, every purpose stated.

    Zero rows are kept: a season with no quarantine growing is a
    fact about the house, and dropping the row would make the mix
    incomparable between seasons.
    """
    bookings = _all_bookings(store)
    committed_total = sum(
        b.bench_days for b in bookings if b.status in ("confirmed", "active", "completed")
    )
    rows: list[dict[str, object]] = []
    for purpose in declarations.GLASSHOUSE_BOOKING_PURPOSES:
        mine = [b for b in bookings if b.purpose == purpose]
        committed = sum(
            b.bench_days for b in mine if b.status in ("confirmed", "active", "completed")
        )
        rows.append(
            {
                "purpose": purpose,
                "bookings": len(mine),
                "open_bookings": sum(1 for b in mine if b.is_open),
                "committed_bench_days": committed,
                "requested_bench_days": sum(b.bench_days for b in mine if b.status == "requested"),
                "cancelled_bookings": sum(1 for b in mine if b.status == "cancelled"),
                "share_percent": validation.percent(committed, committed_total),
            }
        )
    return rows


def requester_load(store: Store) -> list[dict[str, object]]:
    """Who holds the house: open benches and bench-days per requester."""
    grouped: dict[str, list[glasshouse.BenchBooking]] = {}
    for booking in _all_bookings(store):
        if booking.is_open:
            grouped.setdefault(booking.requester, []).append(booking)
    rows: list[dict[str, object]] = []
    for requester, mine in grouped.items():
        fenced = [b for b in mine if b.fences_benches]
        rows.append(
            {
                "requester": requester,
                "open_bookings": len(mine),
                "requested_bookings": sum(1 for b in mine if b.status == "requested"),
                "fenced_benches": sum(b.benches_reserved for b in fenced),
                "fenced_bench_days": sum(b.bench_days for b in fenced),
                "requested_bench_days": sum(b.bench_days for b in mine if b.status == "requested"),
                "next_start": min((b.start_date.isoformat() for b in mine), default=None),
                "compartments": sorted(
                    {glasshouse.get_compartment(store, b.compartment_id).code for b in mine}
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            -int(str(row["fenced_bench_days"])),
            str(row["requester"]),
        )
    )
    return rows


def contention_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Requested bookings that cannot be confirmed as things stand.

    Each ask is re-tested exactly as confirmation would test it:
    the room must be open, and peak fenced overlap plus the ask
    must fit the bench count. The shortfall and peak date are
    stated so the conversation is about shifting a window or
    trimming benches, not about whose need matters more. Requested
    neighbours do not count against each other here -- two asks
    that each fit alone but not together are a decision, and the
    request preview is where that contention is shown.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for booking in _all_bookings(store):
        if booking.status != "requested":
            continue
        compartment = glasshouse.get_compartment(store, booking.compartment_id)
        peak = glasshouse.peak_occupancy(
            store, booking.compartment_id, booking.start_date, booking.end_date
        )
        peak_benches = int(str(peak["peak_benches"]))
        shortfall = peak_benches + booking.benches_reserved - compartment.bench_count
        if compartment.is_open and shortfall <= 0:
            continue
        reason = (
            f"compartment {compartment.code} is {compartment.status}"
            if not compartment.is_open
            else f"peak {peak_benches} benches on {peak['peak_date']}"
            f" leaves {compartment.bench_count - peak_benches} of"
            f" {compartment.bench_count}"
        )
        rows.append(
            _booking_row(
                store,
                booking,
                peak_benches=peak_benches,
                peak_date=peak["peak_date"],
                shortfall_benches=max(shortfall, 0),
                days_to_start=(booking.start_date - as_of).days,
                starting_soon=0
                <= (booking.start_date - as_of).days
                <= declarations.GLASSHOUSE_BOOKING_WARNING_DAYS,
                reason=reason,
            )
        )
    rows.sort(key=lambda row: (str(row["start_date"]), str(row["code"])))
    return rows


def _unavailable_room_bookings(store: Store, statuses: tuple[str, ...]) -> list[dict[str, object]]:
    """Bookings of given statuses sitting in maintenance/closed rooms."""
    rows: list[dict[str, object]] = []
    for booking in _all_bookings(store):
        if booking.status not in statuses:
            continue
        compartment = glasshouse.get_compartment(store, booking.compartment_id)
        if compartment.is_open:
            continue
        rows.append(_booking_row(store, booking))
    rows.sort(key=lambda row: (str(row["compartment_code"]), str(row["code"])))
    return rows


def glasshouse_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading for the house, unhealthy while work waits.

    Attention is deliberately narrow: overruns beyond grace, asks
    that cannot be promised, requests starting soon still
    unconfirmed, confirmed bookings late to activate, and plants
    growing in rooms under maintenance or closed. Ordinary full
    rooms and long queues are workload, not attention; a dashboard
    that cries over workload gets ignored over the rest.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_active(store, today=as_of)
    contention = contention_queue(store, today=as_of)
    upcoming = upcoming_starts(store, today=as_of)
    horizon = as_of + datetime.timedelta(days=declarations.GLASSHOUSE_BOOKING_WARNING_DAYS)
    requested_soon = [
        _booking_row(store, booking, days_to_start=(booking.start_date - as_of).days)
        for booking in _all_bookings(store)
        if booking.status == "requested" and as_of <= booking.start_date <= horizon
    ]
    active_unavailable = _unavailable_room_bookings(store, ("active",))
    confirmed_unavailable = _unavailable_room_bookings(store, ("confirmed",))
    return validation.checked_dashboard(
        (
            sum(1 for row in overdue if row["beyond_grace"]),
            "{n} active booking(s) overrun beyond the"
            f" {declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS}-day grace",
        ),
        (len(contention), "{n} requested booking(s) cannot be confirmed as-is"),
        (
            len(requested_soon),
            "{n} requested booking(s) start within"
            f" {declarations.GLASSHOUSE_BOOKING_WARNING_DAYS} days unconfirmed",
        ),
        (
            len(upcoming["awaiting_activation"]),  # type: ignore[arg-type]
            "{n} confirmed booking(s) past start, not yet activated",
        ),
        (
            len(active_unavailable),
            "{n} active booking(s) growing in maintenance/closed compartments",
        ),
        (
            len(confirmed_unavailable),
            "{n} confirmed booking(s) promised in maintenance/closed compartments",
        ),
        as_of=as_of.isoformat(),
        compartments_by_status=store.grouped_counts("glasshouse_compartments", "status"),
        bookings_by_status=store.grouped_counts("bench_bookings", "status"),
        occupancy_today=occupancy_by_compartment(store, as_of)["totals"],
        upcoming_starts=upcoming["starts"],
        overdue_active=overdue,
        contention_queue=contention,
        requested_starting_soon=requested_soon,
        active_in_unavailable=active_unavailable,
        confirmed_in_unavailable=confirmed_unavailable,
    )


__all__ = [
    "contention_queue",
    "glasshouse_dashboard",
    "occupancy_by_compartment",
    "overdue_active",
    "purpose_mix",
    "requester_load",
    "upcoming_starts",
    "utilization",
]
