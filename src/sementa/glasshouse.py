"""Glasshouse compartments and the bench bookings that fence them.

A compartment is one climate-controlled room with a fixed bench
count; a booking asks for some of those benches over an inclusive
date window, for one purpose, optionally naming the accession
being grown. The lifecycle separates asking from promising:

- ``requested`` bookings consume nothing: they show as contention,
  but an unanswered ask never blocks a confirmable one.
- ``confirmed`` and ``active`` bookings fence benches. Confirmation
  requires fenced bookings plus this one to fit the bench count at
  the *peak* of their daily overlap, swept over clipped edges --
  pairwise sums would refuse neighbours that never share a day.
- Maintenance/closed rooms refuse new confirmations, but active
  bookings keep growing and confirmed promises still activate;
  the dashboard names them until they complete or cancel.
- Activation is inside the window, both dates inclusive.
  Completion is from active anytime, or from confirmed once the
  window fully passed unactivated. Cancellation carries its
  reason; the schema ties ``closed_reason`` to cancelled status.
- The accession link is optional (nursery/trial work often has
  none) but a named accession must be live.

Shared boundary days count for both bookings. An active booking
past its end no longer fences confirmations but is reported
overdue, with grace before escalation, until completion or
cancellation is recorded. Bench area never gates a booking --
count is the capacity rule -- but area per bench exposes rooms
whose records drifted from the physical house.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import require_live_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_code_getter, make_getter, make_lister


class GlasshouseCompartment(TimestampedRecord):
    """One climate-controlled room and the benches it physically has."""

    code: str
    name: str
    climate_zone: str
    bench_count: int
    bench_area_m2: float
    status: str
    notes: str

    @property
    def is_open(self) -> bool:
        return self.status == "open"

    @property
    def area_per_bench_m2(self) -> float:
        return round(self.bench_area_m2 / self.bench_count, 2)

    DERIVED = ("is_open", "area_per_bench_m2")


class BenchBooking(TimestampedRecord):
    """Benches asked for, promised, or occupied over one window."""

    code: str
    compartment_id: int
    accession_id: int | None
    purpose: str
    benches_reserved: int
    start_date: datetime.date
    end_date: datetime.date
    status: str
    requester: str
    closed_reason: str
    notes: str

    @property
    def window_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def bench_days(self) -> int:
        return self.benches_reserved * self.window_days

    @property
    def is_open(self) -> bool:
        return self.status in declarations.GLASSHOUSE_OPEN_BOOKING_STATUSES

    @property
    def fences_benches(self) -> bool:
        return self.status in declarations.GLASSHOUSE_CAPACITY_STATUSES

    DERIVED = ("window_days", "bench_days", "is_open", "fences_benches")


get_compartment = make_getter(
    "glasshouse_compartments", "glasshouse compartment", GlasshouseCompartment
)
get_compartment_by_code = make_code_getter(
    "glasshouse_compartments", "glasshouse compartment", GlasshouseCompartment
)
list_compartments = make_lister(
    "glasshouse_compartments",
    GlasshouseCompartment,
    "code, id",
    {
        "status": declarations.GLASSHOUSE_COMPARTMENT_STATUSES,
        "climate_zone": declarations.GLASSHOUSE_CLIMATE_ZONES,
    },
)
get_booking = make_getter("bench_bookings", "bench booking", BenchBooking)
get_booking_by_code = make_code_getter("bench_bookings", "bench booking", BenchBooking)
list_bookings = make_lister(
    "bench_bookings",
    BenchBooking,
    "start_date, code, id",
    {
        "status": declarations.GLASSHOUSE_BOOKING_STATUSES,
        "purpose": declarations.GLASSHOUSE_BOOKING_PURPOSES,
        "compartment_id": None,
        "accession_id": None,
    },
)


@transactional
def create_compartment(
    store: Store,
    *,
    code: str,
    name: str,
    climate_zone: str,
    bench_count: int,
    bench_area_m2: float,
    status: str = "open",
    notes: str = "",
) -> GlasshouseCompartment:
    """Register one room as it physically stands."""
    values = validation.field_values(
        "name:text160 climate_zone@GLASSHOUSE_CLIMATE_ZONES"
        " bench_count:int1 bench_area_m2:num0..100000"
        " status@GLASSHOUSE_COMPARTMENT_STATUSES notes:opt",
        name=name,
        climate_zone=climate_zone,
        bench_count=bench_count,
        bench_area_m2=bench_area_m2,
        status=status,
        notes=notes,
    )
    if float(str(values["bench_area_m2"])) <= 0:
        raise ValidationError(f"bench_area_m2 must be greater than 0: {values['bench_area_m2']}")
    compartment_id = store.create_coded_record(
        "glasshouse_compartments",
        code,
        values,
        "glasshouse compartment",
        "glasshouse.compartment",
        "glasshouse_compartment",
    )
    return get_compartment(store, compartment_id)


@transactional
def set_compartment_status(store: Store, compartment_id: int, status: str) -> GlasshouseCompartment:
    """Open, maintain, or close a room; bookings keep their benches."""
    target = validation.require_choice(
        "status", status, declarations.GLASSHOUSE_COMPARTMENT_STATUSES
    )
    compartment = get_compartment(store, compartment_id)
    validation.require_status_change(
        "glasshouse compartment", compartment.code, compartment.status, target
    )
    validation.require_transition(
        "glasshouse compartment",
        compartment.code,
        compartment.status,
        target,
        declarations.GLASSHOUSE_COMPARTMENT_TRANSITIONS,
    )
    store.status_update(
        "glasshouse_compartments",
        target,
        compartment_id,
        "glasshouse.compartment_status",
        "glasshouse_compartment",
        f"{compartment.status} -> {target}",
    )
    return get_compartment(store, compartment_id)


def _fenced_bookings(
    store: Store,
    compartment_id: int,
    window_start: datetime.date,
    window_end: datetime.date,
    *,
    exclude_booking_id: int | None = None,
) -> list[BenchBooking]:
    """Confirmed/active bookings sharing at least one day with a window."""
    return [
        booking
        for booking in list_bookings(store, compartment_id=compartment_id, limit=10000)
        if booking.fences_benches
        and booking.id != exclude_booking_id
        and booking.start_date <= window_end
        and booking.end_date >= window_start
    ]


def _peak_from_bookings(
    bookings: list[BenchBooking],
    window_start: datetime.date,
    window_end: datetime.date,
) -> tuple[int, datetime.date | None]:
    """Peak daily fenced benches in a window, and its first date.

    Bookings add benches on their first in-window day and release
    them the day after their last; same-day deltas apply together.
    """
    deltas: dict[datetime.date, int] = {}
    one_day = datetime.timedelta(days=1)
    for booking in bookings:
        first = max(booking.start_date, window_start)
        last = min(booking.end_date, window_end)
        if first > last:
            continue
        deltas[first] = deltas.get(first, 0) + booking.benches_reserved
        release = last + one_day
        if release <= window_end:
            deltas[release] = deltas.get(release, 0) - booking.benches_reserved
    peak = 0
    peak_date: datetime.date | None = None
    running = 0
    for day in sorted(deltas):
        running += deltas[day]
        if running > peak:
            peak, peak_date = running, day
    return peak, peak_date


def peak_occupancy(
    store: Store,
    compartment_id: int,
    window_start: str | datetime.date,
    window_end: str | datetime.date,
    *,
    exclude_booking_id: int | None = None,
) -> dict[str, object]:
    """Busiest day of a window; headroom is whole-window spare benches."""
    compartment = get_compartment(store, compartment_id)
    start = validation.parse_date("window_start", window_start)
    end = validation.parse_date("window_end", window_end)
    validation.require_date_order("window_start", start, "window_end", end)
    bookings = _fenced_bookings(
        store, compartment_id, start, end, exclude_booking_id=exclude_booking_id
    )
    peak, peak_date = _peak_from_bookings(bookings, start, end)
    return {
        "compartment_id": compartment.id,
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "window_days": (end - start).days + 1,
        "bench_count": compartment.bench_count,
        "peak_benches": peak,
        "peak_date": peak_date.isoformat() if peak_date else None,
        "headroom_benches": compartment.bench_count - peak,
        "peak_percent": validation.percent(peak, compartment.bench_count),
        "fenced_bookings": [booking.code for booking in bookings],
    }


def free_benches(
    store: Store,
    compartment_id: int,
    on_date: str | datetime.date | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Benches unpromised on one date, and whether the room takes promises."""
    compartment = get_compartment(store, compartment_id)
    day = (
        validation.parse_date("on_date", on_date)
        if on_date is not None
        else validation.resolve_today(today)
    )
    reserved = sum(
        booking.benches_reserved for booking in _fenced_bookings(store, compartment_id, day, day)
    )
    free = compartment.bench_count - reserved
    return {
        "compartment_id": compartment.id,
        "compartment_code": compartment.code,
        "compartment_status": compartment.status,
        "date": day.isoformat(),
        "bench_count": compartment.bench_count,
        "reserved_benches": reserved,
        "free_benches": free,
        "bookable": compartment.is_open and free > 0,
    }


@transactional
def request_booking(
    store: Store,
    *,
    code: str,
    compartment_id: int,
    purpose: str,
    benches_reserved: int,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
    requester: str,
    accession_id: int | None = None,
    notes: str = "",
) -> BenchBooking:
    """Lodge an ask; it fences nothing until confirmed.

    Maintenance/closed rooms may be asked. Oversized asks,
    deaccessioned accessions, and backwards windows refuse.
    """
    compartment = get_compartment(store, compartment_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    if accession_id is not None:
        require_live_accession(store, accession_id, "and cannot take glasshouse bench space")
    values = validation.field_values(
        "purpose@GLASSHOUSE_BOOKING_PURPOSES benches_reserved:int1 requester:text120 notes:opt",
        purpose=purpose,
        benches_reserved=benches_reserved,
        requester=requester,
        notes=notes,
    )
    if int(str(values["benches_reserved"])) > compartment.bench_count:
        raise ValidationError(
            f"benches_reserved {values['benches_reserved']} exceeds compartment"
            f" {compartment.code} bench_count {compartment.bench_count}"
        )
    booking_id = store.create_coded_record(
        "bench_bookings",
        code,
        {
            **values,
            "compartment_id": compartment_id,
            "accession_id": accession_id,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "status": "requested",
            "closed_reason": "",
        },
        "bench booking",
        "glasshouse.booking",
        "bench_booking",
    )
    return get_booking(store, booking_id)


def _transition(
    store: Store, booking: BenchBooking, target: str, detail: str, **extra: object
) -> BenchBooking:
    """Apply one booking lifecycle move with its audit entry."""
    store.transition_record(
        "bench_bookings",
        booking,
        target,
        declarations.GLASSHOUSE_BOOKING_TRANSITIONS,
        label="bench booking",
        action=f"glasshouse.booking_{target}",
        entity="bench_booking",
        detail=detail,
        extra=dict(extra) or None,
    )
    return get_booking(store, booking.id)


@transactional
def confirm_booking(store: Store, booking_id: int) -> BenchBooking:
    """Promise benches if the room is open and every day fits."""
    booking = get_booking(store, booking_id)
    if booking.status != "requested":
        raise RuleRefusedError(
            f"bench booking {booking.code} is {booking.status}; only requested bookings confirm"
        )
    compartment = get_compartment(store, booking.compartment_id)
    if not compartment.is_open:
        raise RuleRefusedError(
            f"compartment {compartment.code} is {compartment.status};"
            f" booking {booking.code} cannot confirm until it reopens"
        )
    peak = peak_occupancy(
        store,
        booking.compartment_id,
        booking.start_date,
        booking.end_date,
        exclude_booking_id=booking.id,
    )
    peak_benches = int(str(peak["peak_benches"]))
    if peak_benches + booking.benches_reserved > compartment.bench_count:
        raise RuleRefusedError(
            f"booking {booking.code} needs {booking.benches_reserved} benches but"
            f" compartment {compartment.code} peaks at {peak_benches} of"
            f" {compartment.bench_count} benches on {peak['peak_date']};"
            " shift the window or reduce benches"
        )
    return _transition(
        store,
        booking,
        "confirmed",
        f"{booking.benches_reserved} benches in {compartment.code}"
        f" {booking.start_date}..{booking.end_date}",
    )


@transactional
def activate_booking(
    store: Store, booking_id: int, *, today: datetime.date | None = None
) -> BenchBooking:
    """Plants on benches, only inside the window; room status aside."""
    booking = get_booking(store, booking_id)
    if booking.status != "confirmed":
        raise RuleRefusedError(
            f"bench booking {booking.code} is {booking.status}; only confirmed bookings activate"
        )
    as_of = validation.resolve_today(today)
    if as_of < booking.start_date:
        raise RuleRefusedError(
            f"booking {booking.code} starts {booking.start_date}; it cannot activate on {as_of}"
        )
    if as_of > booking.end_date:
        raise RuleRefusedError(
            f"booking {booking.code} ended {booking.end_date};"
            f" it cannot activate on {as_of} -- complete it as elapsed"
            " or cancel it with a reason"
        )
    return _transition(store, booking, "active", f"activated {as_of.isoformat()}")


@transactional
def complete_booking(
    store: Store, booking_id: int, *, today: datetime.date | None = None
) -> BenchBooking:
    """Clear benches: from active, or confirmed once fully elapsed."""
    booking = get_booking(store, booking_id)
    as_of = validation.resolve_today(today)
    if booking.status == "confirmed" and as_of <= booking.end_date:
        raise RuleRefusedError(
            f"booking {booking.code} is confirmed until {booking.end_date};"
            " activate it or cancel it with a reason instead of completing"
        )
    if booking.status not in ("active", "confirmed"):
        raise RuleRefusedError(
            f"bench booking {booking.code} is {booking.status};"
            " only active or elapsed confirmed bookings complete"
        )
    detail = (
        f"elapsed unactivated, window {booking.start_date}..{booking.end_date}"
        if booking.status == "confirmed"
        else f"benches cleared {as_of.isoformat()}"
    )
    return _transition(store, booking, "completed", detail)


@transactional
def cancel_booking(store: Store, booking_id: int, *, reason: str) -> BenchBooking:
    """Withdraw or end a booking early, reason kept on the record."""
    booking = get_booking(store, booking_id)
    recorded = validation.require_reason(reason)
    return _transition(store, booking, "cancelled", recorded, closed_reason=recorded)


__all__ = [
    "BenchBooking",
    "GlasshouseCompartment",
    "activate_booking",
    "cancel_booking",
    "complete_booking",
    "confirm_booking",
    "create_compartment",
    "free_benches",
    "get_booking",
    "get_booking_by_code",
    "get_compartment",
    "get_compartment_by_code",
    "list_bookings",
    "list_compartments",
    "peak_occupancy",
    "request_booking",
    "set_compartment_status",
]
