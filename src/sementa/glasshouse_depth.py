"""Glasshouse depth: briefings, room quality, and previews.

Reports state occupancy; this module adds judgement. The briefing
translates the house into sentences a manager can repeat -- how
full, what starts soon, what cannot be promised, what is growing
in a room under maintenance. Compartment quality grades how
trustworthy a room's bench picture is: a room can be legitimately
full and still grade badly if its records hide overdue plants,
unanswered asks, or benches whose recorded area cannot be real.
Previews rehearse the two consequential decisions -- confirming a
booking and lodging a request -- with the same peak arithmetic the
operations use, so arguing about bench space happens with numbers
before anyone is promised anything.

Quality grading in practice:

- Grade rooms before the sowing season, not during it.
- Active plants in a maintenance or closed room cost most: the
  works schedule and the growing schedule are in conflict and
  somebody must reconcile them by name.
- Overdue active bookings beyond grace cost next; inside grace
  they are ordinary growing variance and cost nothing.
- Requested asks that cannot confirm cost points because an
  unanswered need is a decision deferred, and asks starting inside
  the warning window cost more because the decision is now urgent.
- A crowded peak -- at or beyond the crowded share of benches --
  costs a little: the room still works, but one overrun or one
  isolation move has nowhere to go.
- Implausible area per bench costs points because every later
  judgement about what the room can grow reads that record.
- Missing notes on a room with bookings cost a little; the next
  curator inherits obstructions nobody wrote down.
- Closed and maintenance rooms with nothing promised grade clean:
  an empty room under repair is the system working, not failing.

Previews never write. Confirm preview and the confirmation itself
share the peak computation, so a preview that says a booking fits
and a confirmation that refuses is a bug in one of them. Request
preview additionally shows rival requested demand, because two
asks that each fit alone are the contention a confirmer must
decide openly rather than discover after promising the first.
"""

import datetime
import typing

from sementa import (
    declarations,
    glasshouse,
    glasshouse_guidance,
    glasshouse_reports,
    guidance,
    validation,
)
from sementa.store import Store

# Bench discipline lives in glasshouse_guidance; accessors are
# re-exported here because the CLI asks the depth module.
checklist = glasshouse_guidance.checklist
glossary = glasshouse_guidance.glossary
frequently_asked = glasshouse_guidance.frequently_asked


def glasshouse_briefing(
    store: Store,
    compartment_id: int | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """The house, or one room, as managers read it."""
    as_of = validation.resolve_today(today)
    if compartment_id is not None:
        return _compartment_briefing(store, compartment_id, as_of)
    occupancy = glasshouse_reports.occupancy_by_compartment(store, as_of)
    dashboard = glasshouse_reports.glasshouse_dashboard(store, today=as_of)
    totals = typing.cast(dict[str, object], occupancy["totals"])
    return {
        "as_of": as_of.isoformat(),
        "occupancy_today": totals,
        "compartments": occupancy["compartments"],
        "bookings_by_status": dashboard["bookings_by_status"],
        "attention": dashboard["attention"],
        "healthy": dashboard["healthy"],
        "reading": _estate_reading(totals, dashboard),
    }


def _estate_reading(totals: dict[str, object], dashboard: dict[str, object]) -> str:
    """One sentence for the meeting: fullness, then what needs a person."""
    reserved = totals["reserved_benches"]
    benches = totals["bench_count"]
    attention = typing.cast(list[object], dashboard["attention"])
    if not benches:
        return "no compartments registered; the house has no benches to promise"
    if attention:
        return (
            f"{reserved} of {benches} benches promised today;"
            f" {len(attention)} attention item(s) need a decision"
        )
    return f"{reserved} of {benches} benches promised today; nothing needs chasing"


def _compartment_briefing(
    store: Store, compartment_id: int, as_of: datetime.date
) -> dict[str, object]:
    """One room: today's load, its queue, and its quality grade."""
    compartment = glasshouse.get_compartment(store, compartment_id)
    free = glasshouse.free_benches(store, compartment_id, as_of)
    horizon = as_of + datetime.timedelta(days=30)
    peak = glasshouse.peak_occupancy(store, compartment_id, as_of, horizon)
    mine = [
        booking
        for booking in glasshouse.list_bookings(store, compartment_id=compartment_id, limit=10000)
        if booking.is_open
    ]
    return {
        "as_of": as_of.isoformat(),
        "compartment": compartment.as_dict(),
        "today": free,
        "peak_next_30_days": peak,
        "open_bookings": [booking.as_dict() for booking in mine],
        "quality": compartment_quality(store, compartment_id, today=as_of),
        "reading": _room_reading(compartment, free, mine),
    }


def _room_reading(
    compartment: glasshouse.GlasshouseCompartment,
    free: dict[str, object],
    open_bookings: list[glasshouse.BenchBooking],
) -> str:
    """A room in one sentence, status first when it gates promises."""
    active = sum(1 for booking in open_bookings if booking.status == "active")
    requested = sum(1 for booking in open_bookings if booking.status == "requested")
    if not compartment.is_open:
        return (
            f"{compartment.code} is {compartment.status}: no new confirmations,"
            f" {active} active booking(s) still growing"
        )
    return (
        f"{compartment.code} has {free['free_benches']} of"
        f" {compartment.bench_count} benches free today,"
        f" {requested} request(s) awaiting a decision"
    )


def compartment_quality(
    store: Store, compartment_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one room's bench picture, with reasons."""
    as_of = validation.resolve_today(today)
    compartment = glasshouse.get_compartment(store, compartment_id)
    mine = glasshouse.list_bookings(store, compartment_id=compartment_id, limit=10000)
    grade = guidance.Deductions()
    active = [b for b in mine if b.status == "active"]
    grade.deduct(
        25.0,
        f"{len(active)} active booking(s) growing while compartment"
        f" is {compartment.status}: {', '.join(b.code for b in active)}",
        when=not compartment.is_open and bool(active),
    )
    overdue = [
        b for b in active if (as_of - b.end_date).days > declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS
    ]
    grade.deduct(
        20.0,
        f"{len(overdue)} active booking(s) overrun beyond the"
        f" {declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS}-day grace:"
        f" {', '.join(b.code for b in overdue)}",
        when=bool(overdue),
    )
    contention = [
        row
        for row in glasshouse_reports.contention_queue(store, today=as_of)
        if row["compartment_id"] == compartment_id
    ]
    grade.deduct(
        15.0,
        f"{len(contention)} requested booking(s) cannot confirm as-is",
        when=bool(contention),
    )
    soon = [
        b
        for b in mine
        if b.status == "requested"
        and 0 <= (b.start_date - as_of).days <= declarations.GLASSHOUSE_BOOKING_WARNING_DAYS
    ]
    grade.deduct(
        10.0,
        f"{len(soon)} requested booking(s) start within"
        f" {declarations.GLASSHOUSE_BOOKING_WARNING_DAYS} days unconfirmed",
        when=bool(soon),
    )
    horizon = as_of + datetime.timedelta(days=30)
    peak = glasshouse.peak_occupancy(store, compartment_id, as_of, horizon)
    peak_percent = peak["peak_percent"]
    grade.deduct(
        10.0,
        f"peak occupancy {peak_percent:.0f}% of benches in the next"
        " 30 days leaves no slack for overruns or isolation"
        if isinstance(peak_percent, float)
        else "",
        when=(
            isinstance(peak_percent, float)
            and peak_percent >= declarations.GLASSHOUSE_CROWDED_PERCENT
        ),
    )
    grade.deduct(
        10.0,
        f"area per bench {compartment.area_per_bench_m2} m2 is implausible; re-measure the room",
        when=not 0.5 <= compartment.area_per_bench_m2 <= 10.0,
    )
    grade.deduct(
        5.0,
        "no compartment notes; obstructions and quirks unrecorded",
        when=bool(mine) and not compartment.notes,
    )
    return grade.payload(
        "compartment_code",
        compartment.code,
        status=compartment.status,
        climate_zone=compartment.climate_zone,
        bench_count=compartment.bench_count,
        open_bookings=sum(1 for b in mine if b.is_open),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every compartment graded, worst first: the works-and-growing list."""
    return guidance.portfolio(
        store,
        glasshouse.list_compartments(store, limit=10000),
        compartment_quality,
        today=today,
    )


def _rival_requested(
    store: Store,
    compartment_id: int,
    start: datetime.date,
    end: datetime.date,
    *,
    exclude_booking_id: int | None = None,
) -> list[glasshouse.BenchBooking]:
    """Requested asks sharing days with a window: the decision queue."""
    return [
        booking
        for booking in glasshouse.list_bookings(
            store, compartment_id=compartment_id, status="requested", limit=10000
        )
        if booking.id != exclude_booking_id
        and booking.start_date <= end
        and booking.end_date >= start
    ]


def confirm_preview(
    store: Store, booking_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether confirming one booking would land, writing nothing."""
    booking = glasshouse.get_booking(store, booking_id)
    compartment = glasshouse.get_compartment(store, booking.compartment_id)
    peak = glasshouse.peak_occupancy(
        store,
        booking.compartment_id,
        booking.start_date,
        booking.end_date,
        exclude_booking_id=booking.id,
    )
    peak_benches = int(str(peak["peak_benches"]))
    blockers: list[str] = []
    if booking.status != "requested":
        blockers.append(f"booking is {booking.status}, not requested")
    if not compartment.is_open:
        blockers.append(f"compartment {compartment.code} is {compartment.status}")
    if peak_benches + booking.benches_reserved > compartment.bench_count:
        blockers.append(
            f"peak {peak_benches} benches on {peak['peak_date']} plus"
            f" {booking.benches_reserved} exceeds {compartment.bench_count}"
        )
    rivals = _rival_requested(
        store,
        booking.compartment_id,
        booking.start_date,
        booking.end_date,
        exclude_booking_id=booking.id,
    )
    return {
        "booking_code": booking.code,
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "benches_reserved": booking.benches_reserved,
        "window_start": booking.start_date.isoformat(),
        "window_end": booking.end_date.isoformat(),
        "peak_benches": peak_benches,
        "peak_date": peak["peak_date"],
        "headroom_after": compartment.bench_count - peak_benches - booking.benches_reserved,
        "rival_requested": [rival.code for rival in rivals],
        "rival_requested_benches": sum(r.benches_reserved for r in rivals),
        "fits": not blockers,
        "blockers": blockers,
        "reading": (
            "confirmation would land as previewed"
            if not blockers
            else "confirmation would refuse: " + "; ".join(blockers)
        ),
    }


def request_preview(
    store: Store,
    *,
    compartment_id: int,
    benches_reserved: int,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> dict[str, object]:
    """Whether a hypothetical ask could confirm, and who else wants it.

    Requesting itself is never refused for capacity or room status,
    so blockers here describe confirmation, not lodging the ask.
    Rival requested benches are the contention a confirmer would
    have to decide between if this ask joins the queue.
    """
    compartment = glasshouse.get_compartment(store, compartment_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    benches = validation.require_int("benches_reserved", benches_reserved, minimum=1)
    peak = glasshouse.peak_occupancy(store, compartment_id, start, end)
    peak_benches = int(str(peak["peak_benches"]))
    blockers: list[str] = []
    if benches > compartment.bench_count:
        blockers.append(
            f"{benches} benches exceeds compartment {compartment.code}"
            f" bench_count {compartment.bench_count}; the request itself"
            " would refuse"
        )
    if not compartment.is_open:
        blockers.append(
            f"compartment {compartment.code} is {compartment.status};"
            " the ask may lodge but cannot confirm until it reopens"
        )
    if peak_benches + benches > compartment.bench_count:
        blockers.append(
            f"peak {peak_benches} benches on {peak['peak_date']} leaves"
            f" {compartment.bench_count - peak_benches} of"
            f" {compartment.bench_count} for this window"
        )
    rivals = _rival_requested(store, compartment_id, start, end)
    return {
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "benches_reserved": benches,
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "peak_benches": peak_benches,
        "peak_date": peak["peak_date"],
        "headroom_after": compartment.bench_count - peak_benches - benches,
        "rival_requested": [rival.code for rival in rivals],
        "rival_requested_benches": sum(r.benches_reserved for r in rivals),
        "would_confirm": not blockers,
        "blockers": blockers,
        "reading": (
            "this ask could confirm today if lodged"
            if not blockers
            else "lodging is allowed, confirmation is not: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the glasshouse reports."""
    return {
        "booking_warning_days": declarations.GLASSHOUSE_BOOKING_WARNING_DAYS,
        "overdue_grace_days": declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS,
        "crowded_percent": declarations.GLASSHOUSE_CROWDED_PERCENT,
        "thresholds": {
            "capacity": "peak daily confirmed+active overlap plus the"
            " candidate, against bench_count, every day of the window",
            "requested": "fences nothing; shown as contention and demand",
            "windows": "inclusive at both ends; shared days count twice",
            "utilization": "committed bench-days clipped to the window"
            " over bench_count times window days",
            "overdue": "active past end_date; dashboard escalates beyond"
            f" {declarations.GLASSHOUSE_OVERDUE_GRACE_DAYS} days",
            "starting_soon": f"start within {declarations.GLASSHOUSE_BOOKING_WARNING_DAYS} days",
        },
        "notes": [
            "Confirmation tests the peak day, never a pairwise sum.",
            "Requested asks block nothing; they queue for a decision.",
            "Maintenance stops new promises, never growing plants.",
            "Confirmed promises activate even if works have since begun.",
            "Activation only inside the window, both dates inclusive.",
            "Elapsed confirmed bookings complete; forgotten ones stay visible.",
            "Cancellation always carries its reason on the record.",
            "Bench area informs judgement; bench count is the capacity rule.",
            "Utilization clips bench-days to the reporting window.",
            "Purpose and requester shares count bench-days, not bookings.",
            "Contention re-runs the confirmation test for every ask.",
            "Overdue benches stop fencing but stay named until cleared.",
            "Quality grades rooms, worst first, deductions published here.",
            "Previews write nothing and share the operations' arithmetic.",
            "Rival requested asks are shown before a promise is made.",
            "A named accession must be live; nursery work may name none.",
            "Asking for more benches than the room has refuses at request.",
            "Dashboard attention is decisions waiting, not ordinary fullness.",
            "Free benches today say nothing about the peak next month.",
            "Split plots across rooms only where isolation still holds.",
        ],
    }


__all__ = [
    "checklist",
    "compartment_quality",
    "confirm_preview",
    "frequently_asked",
    "glasshouse_briefing",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "request_preview",
]
