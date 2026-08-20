"""Glasshouse economics: benches rented by the day, heated by area.

Compartments state benches and bench area; bookings state
benches, purpose, and dates.  No register prices a bench-day,
meters heating, charges a booking turnround, or counts plants
on a bench, so every money leg is a caller tariff in integer
cents and plant/tray densities are caller statements:

- ``bench_cents_per_bench_day``: one bench held for one day.
- ``heating_cents_per_m2_day``: warmth by area.  A room is
  heated whole, so compartment reports charge its full bench
  area for the window and split reserved from idle warmth;
  booking reports charge only the area their benches reserve.
- ``handling_cents_per_booking``: set-up and clear-down, once
  per booking however long it runs.
- ``plants_per_bench`` / ``trays_per_bench``: places per bench.
  Unstated, the places and unit costs are ``None``, not guessed.

Committed bench-days are confirmed, active, and completed
bookings clipped to the window; requested bench-days are
quoted demand stated beside them; cancelled bookings occupy
nothing and are excluded, counted once in the overview.  Idle
is capacity minus committed, floored at zero, with any excess
named overcommitted.  An unstated tariff is not zero: its
money is ``None``, an all-in total needs every leg priced,
priced legs keep a subtotal, and the unpriced quantity is
counted beside it.  A rate over zero quantity is ``None``.
Negative tariffs and densities raise ``ValidationError``; a
stated zero density leaves per-plant/tray rates ``None``.
"""

import collections
import dataclasses
import datetime

from sementa import accessions, declarations, glasshouse, validation
from sementa.errors import ValidationError
from sementa.store import Store

Row = dict[str, object]
Rows = list[Row]
Tariff = int | None

_LIMIT = 10000
_COMMITTED = frozenset({"confirmed", "active", "completed"})
_QUOTED = frozenset({"requested", "confirmed", "active", "completed"})


@dataclasses.dataclass(frozen=True)
class _PriceBook:
    """The three caller tariffs, checked once and priced many times.

    Each leg answers ``None`` when its tariff was never stated.
    Heating rounds to the nearest cent, reserved area being
    fractional; the other legs are exact integer products.
    """

    bench_day_cents: Tariff
    heated_metre_day_cents: Tariff
    turnround_cents: Tariff

    @classmethod
    def stated(cls, bench: Tariff, heating: Tariff, handling: Tariff) -> "_PriceBook":
        """Validate the stated tariffs; absent stays absent."""
        checked: dict[str, Tariff] = {}
        for field, value in (
            ("bench_cents_per_bench_day", bench),
            ("heating_cents_per_m2_day", heating),
            ("handling_cents_per_booking", handling),
        ):
            checked[field] = (
                None
                if value is None
                else validation.require_int(field, value, minimum=0, maximum=100000000)
            )
        return cls(
            bench_day_cents=checked["bench_cents_per_bench_day"],
            heated_metre_day_cents=checked["heating_cents_per_m2_day"],
            turnround_cents=checked["handling_cents_per_booking"],
        )

    def space(self, bench_days: int) -> int | None:
        """Bench rent for a bundle of bench-days, or unstated."""
        if self.bench_day_cents is None:
            return None
        return bench_days * self.bench_day_cents

    def warmth(self, square_metre_days: float) -> int | None:
        """Heating money for an area held over days, or unstated."""
        if self.heated_metre_day_cents is None:
            return None
        return round(square_metre_days * self.heated_metre_day_cents)

    def turnround(self, bookings: int) -> int | None:
        """Set-up and clear-down money for some bookings."""
        if self.turnround_cents is None:
            return None
        return bookings * self.turnround_cents

    def echo(self) -> Row:
        """The tariffs as stated, for rows that must show them."""
        return {
            "bench_cents_per_bench_day": self.bench_day_cents,
            "heating_cents_per_m2_day": self.heated_metre_day_cents,
            "handling_cents_per_booking": self.turnround_cents,
        }


def _density(field: str, value: int | None) -> int | None:
    """A stated plants/trays-per-bench density, checked like a tariff."""
    if value is None:
        return None
    return validation.require_int(field, value, minimum=0, maximum=100000)


def _unit(cents: int | None, quantity: float) -> float | None:
    """Cents carried by each unit of quantity, None over none of it."""
    if cents is None or quantity <= 0:
        return None
    return round(cents / quantity, 2)


def _all_in(legs: list[int | None]) -> int | None:
    """A total only when every leg is priced; otherwise honestly None."""
    if any(leg is None for leg in legs):
        return None
    return sum(leg or 0 for leg in legs)


def _money_block(
    book: _PriceBook,
    *,
    bench_days: int,
    square_metre_days: float,
    turnrounds: int,
) -> Row:
    """Space, warmth, and turnround money for one bundle of quantities.

    Shared so a booking, purpose, accession, season, and quoted
    request price the same bench-days the same way.  Unpriced
    quantities sit beside the legs they would have priced.
    """
    space_cents = book.space(bench_days)
    heating_cents = book.warmth(square_metre_days)
    handling_cents = book.turnround(turnrounds)
    legs = [space_cents, heating_cents, handling_cents]
    return {
        "bench_space_cents": space_cents,
        "heating_cents": heating_cents,
        "handling_cents": handling_cents,
        "all_in_cents": _all_in(legs),
        "priced_legs_cents": sum(leg for leg in legs if leg is not None),
        "unpriced_bench_days": bench_days if space_cents is None else 0,
        "unpriced_heating_m2_days": (round(square_metre_days, 2) if heating_cents is None else 0.0),
        "unpriced_bookings": turnrounds if handling_cents is None else 0,
    }


def _registers(
    store: Store,
) -> tuple[
    list[glasshouse.GlasshouseCompartment],
    dict[int, glasshouse.GlasshouseCompartment],
    list[glasshouse.BenchBooking],
]:
    """Every compartment and booking, rooms indexed for area shares."""
    rooms = glasshouse.list_compartments(store, limit=_LIMIT)
    bookings = glasshouse.list_bookings(store, limit=_LIMIT)
    return rooms, {room.id: room for room in rooms}, bookings


def _span(
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> tuple[datetime.date, datetime.date, int]:
    """A reporting window parsed, ordered, and counted in days."""
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    return start, end, (end - start).days + 1


def _overlap_days(
    booking: glasshouse.BenchBooking,
    start: datetime.date,
    end: datetime.date,
) -> int:
    """Days of one booking falling inside a window, zero outside it."""
    first = max(booking.start_date, start)
    last = min(booking.end_date, end)
    return (last - first).days + 1 if first <= last else 0


def _reserved_metre_days(
    room: glasshouse.GlasshouseCompartment,
    booking: glasshouse.BenchBooking,
    days: int,
) -> float:
    """Heated area-days a booking's benches reserve over some days.

    Bench area is shared in proportion to benches held, so half
    the benches carry half the room's warmth each day.
    """
    return room.bench_area_m2 * booking.benches_reserved / room.bench_count * days


def _places(benches: int, density: int | None) -> int | None:
    """Plant or tray places on some benches, None when unstated."""
    return None if density is None else benches * density


def compartment_bench_costs(
    store: Store,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
    *,
    bench_cents_per_bench_day: Tariff = None,
    heating_cents_per_m2_day: Tariff = None,
) -> Rows:
    """What each room cost over a window, idle benches included.

    Capacity is benches times window days; committed is
    confirmed/active/completed bench-days clipped in; the rest
    is idle, priced so empty space has its own number.  Heating
    charges the whole bench area for the whole window, split
    reserved/idle.  The room total (capacity space plus heating)
    over committed bench-days spreads idle cost over the crops
    that grew.  Rooms sort emptiest first.
    """
    room_book = _PriceBook.stated(bench_cents_per_bench_day, heating_cents_per_m2_day, None)
    start, end, window_days = _span(start_date, end_date)
    rooms, _, bookings = _registers(store)
    rows: Rows = []
    for room in rooms:
        mine = [booking for booking in bookings if booking.compartment_id == room.id]
        committed = [booking for booking in mine if booking.status in _COMMITTED]
        capacity_days = room.bench_count * window_days
        committed_days = sum(
            booking.benches_reserved * _overlap_days(booking, start, end) for booking in committed
        )
        requested_days = sum(
            booking.benches_reserved * _overlap_days(booking, start, end)
            for booking in mine
            if booking.status == "requested"
        )
        idle_days = max(capacity_days - committed_days, 0)
        whole_metre_days = room.bench_area_m2 * window_days
        reserved_metre_days = sum(
            _reserved_metre_days(room, booking, _overlap_days(booking, start, end))
            for booking in committed
        )
        idle_metre_days = max(whole_metre_days - reserved_metre_days, 0.0)
        capacity_space = room_book.space(capacity_days)
        heating = room_book.warmth(whole_metre_days)
        room_total = _all_in([capacity_space, heating])
        peak = glasshouse.peak_occupancy(store, room.id, start, end)
        rows.append(
            {
                "compartment_id": room.id,
                "compartment_code": room.code,
                "climate_zone": room.climate_zone,
                "compartment_status": room.status,
                "bench_count": room.bench_count,
                "bench_area_m2": room.bench_area_m2,
                "area_per_bench_m2": room.area_per_bench_m2,
                "window_start": start.isoformat(),
                "window_end": end.isoformat(),
                "window_days": window_days,
                "capacity_bench_days": capacity_days,
                "committed_bench_days": committed_days,
                "requested_bench_days": requested_days,
                "idle_bench_days": idle_days,
                "overcommitted_bench_days": max(committed_days - capacity_days, 0),
                "utilisation_percent": validation.percent(committed_days, capacity_days, digits=2),
                "peak_benches": peak["peak_benches"],
                "peak_date": peak["peak_date"],
                "committed_bookings": sum(
                    1 for booking in committed if _overlap_days(booking, start, end)
                ),
                "heating_m2_days": round(whole_metre_days, 2),
                "reserved_heating_m2_days": round(reserved_metre_days, 2),
                "idle_heating_m2_days": round(idle_metre_days, 2),
                "bench_cents_per_bench_day": room_book.bench_day_cents,
                "heating_cents_per_m2_day": room_book.heated_metre_day_cents,
                "capacity_space_cents": capacity_space,
                "committed_space_cents": room_book.space(committed_days),
                "idle_space_cents": room_book.space(idle_days),
                "heating_cents": heating,
                "idle_heating_cents": room_book.warmth(idle_metre_days),
                "room_total_cents": room_total,
                "cents_per_capacity_bench_day": _unit(room_total, capacity_days),
                "cents_per_committed_bench_day": _unit(room_total, committed_days),
                "unpriced_capacity_bench_days": (capacity_days if capacity_space is None else 0),
                "unpriced_heating_m2_days": (
                    round(whole_metre_days, 2) if heating is None else 0.0
                ),
            }
        )
    return sorted(
        rows,
        key=lambda row: (-int(str(row["idle_bench_days"])), str(row["compartment_code"])),
    )


def booking_unit_costs(
    store: Store,
    *,
    bench_cents_per_bench_day: Tariff = None,
    heating_cents_per_m2_day: Tariff = None,
    handling_cents_per_booking: Tariff = None,
    plants_per_bench: int | None = None,
    trays_per_bench: int | None = None,
) -> Rows:
    """Each booking priced whole, down to cents per plant and tray.

    Requested bookings show their quoted cost beside committed
    ones; cancelled bookings never occupied a bench and do not
    appear.  Turnround is charged once, so a short booking shows
    a dearer bench-day than a season-long one.  Plant/tray
    places need the caller's densities.  Register order kept.
    """
    prices = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    plants_each = _density("plants_per_bench", plants_per_bench)
    trays_each = _density("trays_per_bench", trays_per_bench)
    _, rooms_by_id, bookings = _registers(store)
    rows: Rows = []
    for booking in bookings:
        if booking.status not in _QUOTED:
            continue
        room = rooms_by_id[booking.compartment_id]
        metre_days = _reserved_metre_days(room, booking, booking.window_days)
        legs = _money_block(
            prices,
            bench_days=booking.bench_days,
            square_metre_days=metre_days,
            turnrounds=1,
        )
        booking_total = legs["all_in_cents"]
        total = booking_total if isinstance(booking_total, int) else None
        plant_places = _places(booking.benches_reserved, plants_each)
        tray_places = _places(booking.benches_reserved, trays_each)
        rows.append(
            {
                "booking_id": booking.id,
                "booking_code": booking.code,
                "compartment_code": room.code,
                "climate_zone": room.climate_zone,
                "accession_id": booking.accession_id,
                "purpose": booking.purpose,
                "requester": booking.requester,
                "status": booking.status,
                "start_date": booking.start_date.isoformat(),
                "end_date": booking.end_date.isoformat(),
                "window_days": booking.window_days,
                "benches_reserved": booking.benches_reserved,
                "bench_days": booking.bench_days,
                "reserved_area_m2": round(
                    room.bench_area_m2 * booking.benches_reserved / room.bench_count, 2
                ),
                "heating_m2_days": round(metre_days, 2),
                **prices.echo(),
                **legs,
                "cents_per_bench_day": _unit(total, booking.bench_days),
                "plants_per_bench": plants_each,
                "plant_places": plant_places,
                "cents_per_plant": _unit(total, plant_places or 0),
                "cents_per_plant_day": _unit(total, (plant_places or 0) * booking.window_days),
                "trays_per_bench": trays_each,
                "tray_places": tray_places,
                "cents_per_tray": _unit(total, tray_places or 0),
            }
        )
    return rows


def purpose_cost_mix(
    store: Store,
    *,
    plants_per_bench: int | None = None,
    bench_cents_per_bench_day: Tariff = None,
    heating_cents_per_m2_day: Tariff = None,
    handling_cents_per_booking: Tariff = None,
) -> Rows:
    """Committed bench-days and legs by purpose, every purpose stated.

    Zero rows are kept -- a season with no quarantine work is a
    fact -- requested bench-days sit beside committed as demand
    still asking, and shares are of committed bench-days so the
    mix stays comparable as tariffs change.
    """
    tariffs = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    density = _density("plants_per_bench", plants_per_bench)
    _, rooms_by_id, bookings = _registers(store)
    committed_total = sum(b.bench_days for b in bookings if b.status in _COMMITTED)
    rows: Rows = []
    for purpose in declarations.GLASSHOUSE_BOOKING_PURPOSES:
        mine = [booking for booking in bookings if booking.purpose == purpose]
        committed = [booking for booking in mine if booking.status in _COMMITTED]
        bench_days = sum(booking.bench_days for booking in committed)
        metre_days = sum(
            _reserved_metre_days(rooms_by_id[booking.compartment_id], booking, booking.window_days)
            for booking in committed
        )
        legs = _money_block(
            tariffs,
            bench_days=bench_days,
            square_metre_days=metre_days,
            turnrounds=len(committed),
        )
        purpose_total = legs["all_in_cents"]
        plant_places = _places(sum(booking.benches_reserved for booking in committed), density)
        rows.append(
            {
                "purpose": purpose,
                "committed_bookings": len(committed),
                "requested_bookings": sum(1 for b in mine if b.status == "requested"),
                "cancelled_bookings": sum(1 for b in mine if b.status == "cancelled"),
                "committed_bench_days": bench_days,
                "requested_bench_days": sum(b.bench_days for b in mine if b.status == "requested"),
                "share_percent": validation.percent(bench_days, committed_total, digits=2),
                "heating_m2_days": round(metre_days, 2),
                **tariffs.echo(),
                **legs,
                "cents_per_bench_day": _unit(
                    purpose_total if isinstance(purpose_total, int) else None, bench_days
                ),
                "plants_per_bench": density,
                "plant_places": plant_places,
                "cents_per_plant_place": _unit(
                    purpose_total if isinstance(purpose_total, int) else None, plant_places or 0
                ),
            }
        )
    return sorted(
        rows,
        key=lambda row: (-int(str(row["committed_bench_days"])), str(row["purpose"])),
    )


def accession_costs(
    store: Store,
    *,
    heating_cents_per_m2_day: Tariff = None,
    handling_cents_per_booking: Tariff = None,
    bench_cents_per_bench_day: Tariff = None,
    plants_per_bench: int | None = None,
) -> Rows:
    """What growing each accession cost, unattributed work last.

    Committed bookings pool by accession, rooms and purposes
    listed; bookings naming none gather in a final row with
    ``accession_id``/``accession_number`` ``None`` rather than
    being spread over accessions that never claimed them.
    """
    price_book = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    per_bench = _density("plants_per_bench", plants_per_bench)
    _, rooms_by_id, bookings = _registers(store)
    grouped: dict[int | None, list[glasshouse.BenchBooking]] = collections.defaultdict(list)
    for booking in bookings:
        if booking.status in _COMMITTED:
            grouped[booking.accession_id].append(booking)
    rows: Rows = []
    for accession_id, mine in grouped.items():
        bench_days = sum(booking.bench_days for booking in mine)
        metre_days = sum(
            _reserved_metre_days(rooms_by_id[booking.compartment_id], booking, booking.window_days)
            for booking in mine
        )
        crop_money = _money_block(
            price_book,
            bench_days=bench_days,
            square_metre_days=metre_days,
            turnrounds=len(mine),
        )
        crop_total = crop_money["all_in_cents"]
        total = crop_total if isinstance(crop_total, int) else None
        plant_places = _places(sum(booking.benches_reserved for booking in mine), per_bench)
        rows.append(
            {
                "accession_id": accession_id,
                "accession_number": (
                    accessions.get_accession(store, accession_id).number
                    if accession_id is not None
                    else None
                ),
                "committed_bookings": len(mine),
                "booking_codes": sorted(booking.code for booking in mine),
                "compartments": sorted({rooms_by_id[b.compartment_id].code for b in mine}),
                "purposes": sorted({booking.purpose for booking in mine}),
                "first_start": min(b.start_date for b in mine).isoformat(),
                "last_end": max(b.end_date for b in mine).isoformat(),
                "committed_bench_days": bench_days,
                "heating_m2_days": round(metre_days, 2),
                **price_book.echo(),
                **crop_money,
                "cents_per_bench_day": _unit(total, bench_days),
                "plants_per_bench": per_bench,
                "plant_places": plant_places,
                "cents_per_plant_place": _unit(total, plant_places or 0),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["accession_id"] is None,
            -int(str(row["committed_bench_days"])),
            str(row["accession_number"] or ""),
        ),
    )


def unmet_demand_value(
    store: Store,
    *,
    today: datetime.date | None = None,
    handling_cents_per_booking: Tariff = None,
    bench_cents_per_bench_day: Tariff = None,
    heating_cents_per_m2_day: Tariff = None,
) -> Rows:
    """Requested bookings at quoted value, fittable or not.

    Each ask is priced as if confirmed and tested as
    confirmation tests it: room open, peak fenced overlap plus
    the ask inside the bench count.  Shortfall is stated in
    benches; requested neighbours do not count against each
    other.  ``starting_soon`` uses the house warning window.
    """
    quotes = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    as_of = validation.resolve_today(today)
    _, rooms_by_id, bookings = _registers(store)
    rows: Rows = []
    for booking in bookings:
        if booking.status != "requested":
            continue
        room = rooms_by_id[booking.compartment_id]
        peak = glasshouse.peak_occupancy(
            store, booking.compartment_id, booking.start_date, booking.end_date
        )
        peak_benches = int(str(peak["peak_benches"]))
        shortfall = peak_benches + booking.benches_reserved - room.bench_count
        quoted_metre_days = _reserved_metre_days(room, booking, booking.window_days)
        quote = _money_block(
            quotes,
            bench_days=booking.bench_days,
            square_metre_days=quoted_metre_days,
            turnrounds=1,
        )
        quoted_cents = quote["all_in_cents"]
        days_to_start = (booking.start_date - as_of).days
        rows.append(
            {
                "booking_id": booking.id,
                "booking_code": booking.code,
                "compartment_code": room.code,
                "compartment_status": room.status,
                "accession_id": booking.accession_id,
                "purpose": booking.purpose,
                "requester": booking.requester,
                "start_date": booking.start_date.isoformat(),
                "end_date": booking.end_date.isoformat(),
                "days_to_start": days_to_start,
                "starting_soon": (
                    0 <= days_to_start <= declarations.GLASSHOUSE_BOOKING_WARNING_DAYS
                ),
                "benches_reserved": booking.benches_reserved,
                "bench_days": booking.bench_days,
                "heating_m2_days": round(quoted_metre_days, 2),
                "confirmable": room.is_open and shortfall <= 0,
                "shortfall_benches": max(shortfall, 0),
                "peak_benches": peak_benches,
                "peak_date": peak["peak_date"],
                **quotes.echo(),
                **quote,
                "quoted_cents_per_bench_day": _unit(
                    quoted_cents if isinstance(quoted_cents, int) else None, booking.bench_days
                ),
            }
        )
    return sorted(rows, key=lambda row: (str(row["start_date"]), str(row["booking_code"])))


def _quarter_bounds(day: datetime.date) -> tuple[datetime.date, datetime.date, str]:
    """Calendar quarter containing a day: bounds and its label."""
    first_month = 3 * ((day.month - 1) // 3) + 1
    start = datetime.date(day.year, first_month, 1)
    if first_month == 10:
        end = datetime.date(day.year, 12, 31)
    else:
        end = datetime.date(day.year, first_month + 3, 1) - datetime.timedelta(days=1)
    return start, end, f"{day.year}-Q{(day.month - 1) // 3 + 1}"


def seasonal_economics(
    store: Store,
    *,
    heating_cents_per_m2_day: Tariff = None,
    bench_cents_per_bench_day: Tariff = None,
    handling_cents_per_booking: Tariff = None,
) -> Rows:
    """Committed bench quarter_money by calendar quarter, chronological.

    Bookings clip at quarter boundaries; turnround lands in the
    starting quarter.  Capacity is every bench for every day of
    the quarter, so utilisation compares quarters alike even
    when the register starts mid-quarter.  Warmth is the
    reserved share only; idle warmth belongs to the compartment
    report.  Empty quarters inside the span still appear.
    """
    rates = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    rooms, rooms_by_id, bookings = _registers(store)
    committed = [booking for booking in bookings if booking.status in _COMMITTED]
    if not committed:
        return []
    total_benches = sum(room.bench_count for room in rooms)
    cursor, _, _ = _quarter_bounds(min(booking.start_date for booking in committed))
    last_start, _, _ = _quarter_bounds(max(booking.end_date for booking in committed))
    rows: Rows = []
    while cursor <= last_start:
        quarter_start, quarter_end, label = _quarter_bounds(cursor)
        quarter_days = (quarter_end - quarter_start).days + 1
        capacity_days = total_benches * quarter_days
        committed_days = sum(
            booking.benches_reserved * _overlap_days(booking, quarter_start, quarter_end)
            for booking in committed
        )
        metre_days = sum(
            _reserved_metre_days(
                rooms_by_id[booking.compartment_id],
                booking,
                _overlap_days(booking, quarter_start, quarter_end),
            )
            for booking in committed
        )
        starting = sum(
            1 for booking in committed if quarter_start <= booking.start_date <= quarter_end
        )
        quarter_money = _money_block(
            rates,
            bench_days=committed_days,
            square_metre_days=metre_days,
            turnrounds=starting,
        )
        quarter_total = quarter_money["all_in_cents"]
        idle_days = max(capacity_days - committed_days, 0)
        rows.append(
            {
                "season": label,
                "window_start": quarter_start.isoformat(),
                "window_end": quarter_end.isoformat(),
                "window_days": quarter_days,
                "bench_count": total_benches,
                "capacity_bench_days": capacity_days,
                "committed_bench_days": committed_days,
                "requested_bench_days": sum(
                    booking.benches_reserved * _overlap_days(booking, quarter_start, quarter_end)
                    for booking in bookings
                    if booking.status == "requested"
                ),
                "idle_bench_days": idle_days,
                "utilisation_percent": validation.percent(committed_days, capacity_days, digits=2),
                "bookings_starting": starting,
                "heating_m2_days": round(metre_days, 2),
                **rates.echo(),
                **quarter_money,
                "idle_space_cents": rates.space(idle_days),
                "cents_per_committed_bench_day": _unit(
                    quarter_total if isinstance(quarter_total, int) else None, committed_days
                ),
            }
        )
        cursor = quarter_end + datetime.timedelta(days=1)
    return rows


def economics_overview(
    store: Store,
    *,
    start_date: str | datetime.date | None = None,
    end_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    plants_per_bench: int | None = None,
    trays_per_bench: int | None = None,
    bench_cents_per_bench_day: Tariff = None,
    heating_cents_per_m2_day: Tariff = None,
    handling_cents_per_booking: Tariff = None,
) -> Row:
    """The house and its money on one page, over one window.

    The window defaults to the committed span, or today alone
    when nothing is committed; a caller window states both
    dates.  Room money pools the compartment report; turnround
    counts committed bookings overlapping the window.  All-in
    needs space, warmth, and turnround all priced, with the
    priced subtotal and unpriced quantities beside it.  Dearest
    and cheapest rooms rank by cost per committed bench-day.
    """
    book = _PriceBook.stated(
        bench_cents_per_bench_day, heating_cents_per_m2_day, handling_cents_per_booking
    )
    plant_density = _density("plants_per_bench", plants_per_bench)
    tray_density = _density("trays_per_bench", trays_per_bench)
    as_of = validation.resolve_today(today)
    rooms, _, bookings = _registers(store)
    committed = [booking for booking in bookings if booking.status in _COMMITTED]
    if (start_date is None) != (end_date is None):
        raise ValidationError("start_date and end_date must be stated together")
    if start_date is not None and end_date is not None:
        start, end, window_days = _span(start_date, end_date)
    elif committed:
        start = min(booking.start_date for booking in committed)
        end = max(booking.end_date for booking in committed)
        window_days = (end - start).days + 1
    else:
        start = end = as_of
        window_days = 1
    room_rows = compartment_bench_costs(
        store,
        start,
        end,
        bench_cents_per_bench_day=bench_cents_per_bench_day,
        heating_cents_per_m2_day=heating_cents_per_m2_day,
    )
    overlapping = [booking for booking in committed if _overlap_days(booking, start, end)]
    capacity_days = sum(int(str(row["capacity_bench_days"])) for row in room_rows)
    committed_days = sum(int(str(row["committed_bench_days"])) for row in room_rows)
    idle_days = sum(int(str(row["idle_bench_days"])) for row in room_rows)
    capacity_space = book.space(capacity_days)
    heating = _all_in(
        [
            row["heating_cents"] if isinstance(row["heating_cents"], int) else None
            for row in room_rows
        ]
    )
    if not room_rows:
        heating = book.warmth(0.0)
    handling = book.turnround(len(overlapping))
    room_total = _all_in([capacity_space, heating])
    all_in = _all_in([capacity_space, heating, handling])
    plant_places = _places(sum(booking.benches_reserved for booking in overlapping), plant_density)
    tray_places = _places(sum(booking.benches_reserved for booking in overlapping), tray_density)
    ranked = [row for row in room_rows if isinstance(row["cents_per_committed_bench_day"], float)]
    ranked.sort(key=lambda row: float(str(row["cents_per_committed_bench_day"])))
    quoted = unmet_demand_value(
        store,
        today=as_of,
        bench_cents_per_bench_day=bench_cents_per_bench_day,
        heating_cents_per_m2_day=heating_cents_per_m2_day,
        handling_cents_per_booking=handling_cents_per_booking,
    )
    quoted_total = (
        sum(int(str(row["all_in_cents"])) for row in quoted)
        if all(isinstance(row["all_in_cents"], int) for row in quoted)
        else None
    )
    cancelled = [booking for booking in bookings if booking.status == "cancelled"]
    return {
        "as_of": as_of.isoformat(),
        "window_start": start.isoformat(),
        "window_end": end.isoformat(),
        "window_days": window_days,
        "compartments": len(rooms),
        "bench_count": sum(room.bench_count for room in rooms),
        "bookings_by_status": {
            status: sum(1 for booking in bookings if booking.status == status)
            for status in declarations.GLASSHOUSE_BOOKING_STATUSES
        },
        "capacity_bench_days": capacity_days,
        "committed_bench_days": committed_days,
        "requested_bench_days": sum(int(str(row["requested_bench_days"])) for row in room_rows),
        "idle_bench_days": idle_days,
        "utilisation_percent": validation.percent(committed_days, capacity_days, digits=2),
        **book.echo(),
        "capacity_space_cents": capacity_space,
        "committed_space_cents": book.space(committed_days),
        "idle_space_cents": book.space(idle_days),
        "heating_cents": heating,
        "idle_heating_cents": _all_in(
            [
                row["idle_heating_cents"] if isinstance(row["idle_heating_cents"], int) else None
                for row in room_rows
            ]
        )
        if room_rows
        else book.warmth(0.0),
        "handling_cents": handling,
        "room_total_cents": room_total,
        "all_in_cents": all_in,
        "priced_legs_cents": sum(
            leg for leg in (capacity_space, heating, handling) if leg is not None
        ),
        "cents_per_capacity_bench_day": _unit(room_total, capacity_days),
        "cents_per_committed_bench_day": _unit(all_in, committed_days),
        "plants_per_bench": plant_density,
        "plant_places": plant_places,
        "cents_per_plant_place": _unit(all_in, plant_places or 0),
        "trays_per_bench": tray_density,
        "tray_places": tray_places,
        "cents_per_tray_place": _unit(all_in, tray_places or 0),
        "cheapest_compartment": ranked[0]["compartment_code"] if ranked else None,
        "dearest_compartment": ranked[-1]["compartment_code"] if ranked else None,
        "unpriced_capacity_bench_days": capacity_days if capacity_space is None else 0,
        "unpriced_heating_m2_days": round(
            sum(float(str(row["unpriced_heating_m2_days"])) for row in room_rows), 2
        ),
        "unpriced_bookings": len(overlapping) if handling is None else 0,
        "requested_bookings": len(quoted),
        "quoted_requested_cents": quoted_total,
        "unpriced_requested_bench_days": sum(
            int(str(row["unpriced_bench_days"])) for row in quoted
        ),
        "cancelled_bookings": len(cancelled),
        "cancelled_bench_days": sum(booking.bench_days for booking in cancelled),
    }


__all__ = [
    "accession_costs",
    "booking_unit_costs",
    "compartment_bench_costs",
    "economics_overview",
    "purpose_cost_mix",
    "seasonal_economics",
    "unmet_demand_value",
]
