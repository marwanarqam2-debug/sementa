"""Drying economics: pricing sessions the moisture register never priced.

A drying batch knows its lot, method, operator, target, the wet
moisture it arrived with, and the dated readings that prove (or
refuse to prove) stability.  It does not know what a day in the
drying room costs, what a reading costs in bench time, what
removing a kilogram of water costs in silica, heat, or
freeze-dryer hours, or what a spoiled session threw away.  Every
money leg here is therefore a caller tariff in integer cents --
per evidenced session-day, per reading, per kilogram of water
removed, per moisture point shed, per climb back over target, or
per batch handled -- and an unstated tariff leaves its leg
``None`` with the unpriced quantity named beside it, never a
silent zero.  A stated zero is priced as zero, which is a
different statement entirely.

Three register gaps shape every number, stated rather than
papered over.  No chamber is recorded, only the method, so
occupancy is priced per session-day grouped by method, the
closest thing to a room the register names.  No batch quantity
is recorded, only the lot behind it, so kilograms of water are
estimated from the lot's current estimated mass (seeds times
thousand-seed weight) times points shed, only where a
thousand-seed weight exists -- a proxy, since the lot may have
been drawn down since and moisture percent is wet-basis -- and
rows carry their mass basis.  No end date is recorded for a
failed or cancelled session and no equilibration date for a
proved one, so those occupancies are evidenced floors: start to
release, start to today while active, start to the last reading
where a session closed unreleased, and today minus the latest
proof reading for holding.  Floors are labelled as floors.

Rework is read off the reading sequence: a climb-back is a
reading over target after an earlier reading at or under it,
the event that reopens an equilibrated batch.  Points shed sum
only as point-sessions, and kilograms, points, days, readings,
and climbs never add to one another.  Only cents add, inside
one question: the overview states its legs side by side and
refuses a grand total, because occupancy already contains the
holding days and the water leg prices the same drying the day
leg rented.  A rate over zero quantity is ``None``.
"""

import collections
import dataclasses
import datetime
import typing

from sementa import declarations, drying, lots, validation
from sementa.store import Store

Tariff = int | None
LedgerRow = dict[str, object]

_SESSION_LIMIT = 10000
_CLOSED_UNRELEASED = ("failed", "cancelled")


@dataclasses.dataclass(frozen=True)
class _Session:
    """One drying batch with every evidenced quantity precomputed.

    The profile is built once per call from the batch, its
    readings in date order, and its lot, so the seven reports
    below are projections of one reading of the register and
    cannot disagree about what a session did.  Quantities the
    register cannot evidence stay ``None`` here, at the source,
    instead of being reconstructed differently per report.
    """

    batch: drying.DryingBatch
    lot_code: str
    lot_seeds: int
    lot_weight_kg: float | None
    readings: tuple[drying.MoistureReading, ...]
    evidenced_end: datetime.date
    end_recorded: bool
    evidenced_days: int
    latest_moisture: float | None
    shed_points: float | None
    water_kg: float | None
    climb_events: int
    regained_points: float
    worst_climb_points: float
    first_at_target_date: datetime.date | None
    readings_after_first_at_target: int
    holding_floor_days: int | None

    @property
    def code(self) -> str:
        """The batch code, the name every row is filed under."""
        return self.batch.code

    @property
    def method(self) -> str:
        """The drying method, the register's proxy for a room."""
        return self.batch.method

    @property
    def status(self) -> str:
        """Where the session stands in its lifecycle today."""
        return self.batch.status

    @property
    def excess_points(self) -> float | None:
        """Latest reading over target; negative means headroom."""
        if self.latest_moisture is None:
            return None
        return round(self.latest_moisture - self.batch.target_moisture_percent, 3)

    @property
    def stale_excess_days(self) -> int:
        """Active days past the stale ceiling, zero while young."""
        if not self.batch.active:
            return 0
        return max(0, self.evidenced_days - declarations.DRYING_STALE_DAYS)


def _climb_scan(
    batch: drying.DryingBatch, readings: tuple[drying.MoistureReading, ...]
) -> tuple[int, float, float, datetime.date | None, int]:
    """Climb-backs read off one session's reading sequence.

    A climb is a reading over target whose predecessor sat at or
    under it; regained points sum the upward steps of those
    climbs alone, so ordinary noise while still wet is not
    billed as rework.  The first at-target date and the readings
    taken after it state how long proof has been chased.
    """
    climbs = 0
    regained = 0.0
    worst = 0.0
    first_at_target: datetime.date | None = None
    after_first = 0
    previous: float | None = None
    for reading in readings:
        if first_at_target is not None:
            after_first += 1
        elif reading.moisture_percent <= batch.target_moisture_percent:
            first_at_target = reading.reading_date
        if (
            previous is not None
            and previous <= batch.target_moisture_percent
            and reading.moisture_percent > batch.target_moisture_percent
        ):
            climbs += 1
            step = round(reading.moisture_percent - previous, 3)
            regained = round(regained + step, 3)
            worst = max(worst, step)
        previous = reading.moisture_percent
    return climbs, regained, worst, first_at_target, after_first


def _evidenced_end(
    batch: drying.DryingBatch,
    readings: tuple[drying.MoistureReading, ...],
    day: datetime.date,
) -> tuple[datetime.date, bool]:
    """The last date the register proves this session occupied.

    Released sessions end on their release date and active ones
    run to today; both ends are recorded facts.  A session that
    failed or was cancelled has no closing date, so its floor
    ends at its last reading -- or at its start, evidencing no
    days at all, when nobody ever measured it.
    """
    if batch.released_date is not None:
        return batch.released_date, True
    if batch.active:
        return day, True
    if readings:
        return readings[-1].reading_date, False
    return batch.started_date, False


def _profiles(store: Store, day: datetime.date) -> tuple[_Session, ...]:
    """Every session profiled once, batches in register order."""
    batches = drying.list_batches(store, limit=_SESSION_LIMIT)
    readings_by_batch: dict[int, list[drying.MoistureReading]] = collections.defaultdict(list)
    for reading in drying.list_readings(store, limit=_SESSION_LIMIT):
        readings_by_batch[reading.batch_id].append(reading)
    lot_by_id = {lot.id: lot for lot in lots.list_lots(store, limit=_SESSION_LIMIT)}
    profiles: list[_Session] = []
    for batch in batches:
        own = tuple(readings_by_batch.get(batch.id, ()))
        lot = lot_by_id[batch.lot_id]
        weight_g = lot.estimated_weight_g
        weight_kg = round(weight_g / 1000.0, 6) if weight_g is not None else None
        settled = batch.final_moisture_percent
        if settled is None and own:
            settled = own[-1].moisture_percent
        shed = round(batch.initial_moisture_percent - settled, 3) if settled is not None else None
        water = (
            round(weight_kg * shed / 100.0, 6)
            if weight_kg is not None and shed is not None
            else None
        )
        end, recorded = _evidenced_end(batch, own, day)
        climbs, regained, worst, first_at, after_first = _climb_scan(batch, own)
        holding = None
        if batch.status == "equilibrated" and own:
            holding = max(0, (day - own[-1].reading_date).days)
        profiles.append(
            _Session(
                batch=batch,
                lot_code=lot.code,
                lot_seeds=lot.quantity_seeds,
                lot_weight_kg=weight_kg,
                readings=own,
                evidenced_end=end,
                end_recorded=recorded,
                evidenced_days=max(0, (end - batch.started_date).days),
                latest_moisture=settled,
                shed_points=shed,
                water_kg=water,
                climb_events=climbs,
                regained_points=regained,
                worst_climb_points=worst,
                first_at_target_date=first_at,
                readings_after_first_at_target=after_first,
                holding_floor_days=holding,
            )
        )
    return tuple(profiles)


def _measured_leg(label: str, quantity: float | None, tariff_cents: Tariff, unit: str) -> LedgerRow:
    """One measured quantity priced, or named unpriced/unmeasured.

    Three states stay distinct: priced (cents stated, unpriced
    quantity zero), unpriced (tariff absent, cents ``None``, the
    quantity named), and unmeasured (quantity itself unknown,
    both ``None`` -- there is nothing to price or to name).
    """
    if quantity is None:
        return {f"{label}_cents": None, f"unpriced_{label}_{unit}": None}
    if tariff_cents is None:
        return {f"{label}_cents": None, f"unpriced_{label}_{unit}": round(quantity, 6)}
    priced = validation.priced_cents(quantity, tariff_cents)
    return {f"{label}_cents": priced, f"unpriced_{label}_{unit}": 0.0}


def _counted_leg(label: str, count: int, tariff_cents: Tariff, unit: str) -> LedgerRow:
    """One counted quantity -- days, readings, climbs -- priced."""
    if tariff_cents is None:
        return {f"{label}_cents": None, f"unpriced_{label}_{unit}": count}
    return {f"{label}_cents": count * tariff_cents, f"unpriced_{label}_{unit}": 0}


def _identity(session: _Session) -> LedgerRow:
    """The filing columns every per-session row opens with."""
    return {
        "batch_id": session.batch.id,
        "batch_code": session.code,
        "lot_code": session.lot_code,
        "method": session.method,
        "operator": session.batch.operator,
        "status": session.status,
        "started_date": session.batch.started_date.isoformat(),
    }


def _by_method(
    profiles: tuple[_Session, ...],
) -> dict[str, tuple[_Session, ...]]:
    """Sessions pooled under every declared method, empty ones kept."""
    pooled: dict[str, list[_Session]] = {method: [] for method in declarations.DRYING_METHODS}
    for session in profiles:
        pooled[session.method].append(session)
    return {method: tuple(group) for method, group in pooled.items()}


def _column_total(rows: list[LedgerRow], key: str, priced: bool) -> int | None:
    """Sum one money column, ``None`` while its tariff is unstated."""
    if not priced:
        return None
    return sum(int(str(row[key])) for row in rows if row[key] is not None)


def _money_rank(row: LedgerRow, key: str, label: str) -> tuple[bool, float, str]:
    """Richest priced row first; unpriced rows last, never first."""
    value = row[key]
    return (value is None, -float(str(value)) if value is not None else 0.0, str(row[label]))


def room_occupancy_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    occupancy_cents_per_session_day: Tariff = None,
    occupancy_reading_cents_each: Tariff = None,
) -> list[LedgerRow]:
    """Each method as rented room: session-days, readings, rent.

    No chamber is recorded, so the method stands in for the room
    it implies; every declared method is listed even when empty.
    Days are evidenced days split active, released, and the
    floor-only days of sessions closed unreleased, so a reader
    sees how much rent rests on a floor.  Stale excess names
    active days past the stale ceiling.  Legs add only while
    both are priced.
    """
    day_tariff = validation.tariff(
        "occupancy_cents_per_session_day", occupancy_cents_per_session_day
    )
    reading_tariff = validation.tariff("occupancy_reading_cents_each", occupancy_reading_cents_each)
    occupancy_day = validation.resolve_today(today)
    profiles = _profiles(store, occupancy_day)
    total_days = sum(session.evidenced_days for session in profiles)
    rows: list[LedgerRow] = []
    for method, group in _by_method(profiles).items():
        evidenced = sum(session.evidenced_days for session in group)
        readings_taken = sum(len(session.readings) for session in group)
        occupancy_leg = _counted_leg("occupancy", evidenced, day_tariff, "session_days")
        reading_leg = _counted_leg("reading", readings_taken, reading_tariff, "readings")
        longest = max(group, key=lambda s: (s.evidenced_days, s.code), default=None)
        rows.append(
            {
                "method": method,
                "sessions": len(group),
                "active_sessions": sum(1 for s in group if s.batch.active),
                "released_sessions": sum(1 for s in group if s.status == "released"),
                "closed_unreleased_sessions": sum(
                    1 for s in group if s.status in _CLOSED_UNRELEASED
                ),
                "evidenced_session_days": evidenced,
                "active_session_days": sum(s.evidenced_days for s in group if s.batch.active),
                "released_session_days": sum(
                    s.evidenced_days for s in group if s.status == "released"
                ),
                "floor_only_session_days": sum(
                    s.evidenced_days for s in group if not s.end_recorded
                ),
                "end_date_unrecorded_sessions": sum(1 for s in group if not s.end_recorded),
                "readings_taken": readings_taken,
                "stale_excess_days": sum(s.stale_excess_days for s in group),
                **occupancy_leg,
                **reading_leg,
                "room_total_cents": validation.sum_legs(
                    [
                        typing.cast("int | None", occupancy_leg["occupancy_cents"]),
                        typing.cast("int | None", reading_leg["reading_cents"]),
                    ]
                ),
                "share_of_evidenced_days_percent": validation.percent(evidenced, total_days),
                "mean_evidenced_days": validation.mean_or_none(
                    [float(s.evidenced_days) for s in group]
                ),
                "median_evidenced_days": validation.median_or_none(
                    [float(s.evidenced_days) for s in group]
                ),
                "longest_session_code": longest.code if longest else None,
                "longest_session_days": longest.evidenced_days if longest else None,
                "as_of": occupancy_day.isoformat(),
            }
        )
    rows.sort(key=lambda row: _money_rank(row, "room_total_cents", "method"))
    return rows


def moisture_removal_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    removal_cents_per_kg_water: Tariff = None,
    removal_cents_per_point: Tariff = None,
) -> list[LedgerRow]:
    """What shedding the water cost, session by session, two ways.

    The kilogram leg prices water removed, estimated from lot
    mass where a thousand-seed weight exists; the point leg
    prices points shed, which every measured session can state.
    They are alternative pricings of the same drying and never
    add together; each row states the implied rate of each in
    the other's unit.  An unmeasured session leaves both legs
    ``None``.  Deepest shed first, unmeasured last.
    """
    kg_tariff = validation.tariff("removal_cents_per_kg_water", removal_cents_per_kg_water)
    point_tariff = validation.tariff("removal_cents_per_point", removal_cents_per_point)
    removal_day = validation.resolve_today(today)
    rows: list[LedgerRow] = []
    for session in _profiles(store, removal_day):
        batch = session.batch
        kg_leg = _measured_leg("water_removal", session.water_kg, kg_tariff, "kg_water")
        point_leg = _measured_leg("point_removal", session.shed_points, point_tariff, "points")
        if session.shed_points is None:
            basis = "unmeasured"
        elif session.lot_weight_kg is None:
            basis = "thousand_seed_weight_absent"
        else:
            basis = "lot_mass_proxy"
        kg_cents = kg_leg["water_removal_cents"]
        point_cents = point_leg["point_removal_cents"]
        rows.append(
            {
                **_identity(session),
                "initial_moisture_percent": batch.initial_moisture_percent,
                "target_moisture_percent": batch.target_moisture_percent,
                "settled_moisture_percent": session.latest_moisture,
                "shed_points": session.shed_points,
                "lot_seeds": session.lot_seeds,
                "lot_weight_kg": session.lot_weight_kg,
                "water_removed_kg": session.water_kg,
                "mass_basis": basis,
                **kg_leg,
                **point_leg,
                "point_leg_cents_per_kg_water": validation.unit_rate(
                    float(str(point_cents)) if point_cents is not None else None,
                    session.water_kg or 0.0,
                ),
                "kg_leg_cents_per_point": validation.unit_rate(
                    float(str(kg_cents)) if kg_cents is not None else None,
                    session.shed_points or 0.0,
                ),
                "evidenced_days": session.evidenced_days,
                "points_per_evidenced_day": validation.unit_rate(
                    session.shed_points, float(session.evidenced_days), digits=3
                ),
                "readings_taken": len(session.readings),
                "excess_points": session.excess_points,
            }
        )
    rows.sort(
        key=lambda row: (
            row["shed_points"] is None,
            -float(str(row["shed_points"])) if row["shed_points"] is not None else 0.0,
            str(row["batch_code"]),
        )
    )
    return rows


def climb_back_rework_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    rework_cents_per_climb: Tariff = None,
    rework_cents_per_regained_point: Tariff = None,
    rework_cents_per_extra_reading: Tariff = None,
) -> list[LedgerRow]:
    """Sessions that climbed back over target, priced as rework.

    Only sessions with a climb appear.  Three legs price the
    waste: the climb as a reopened session, the regained points
    to shed a second time, and readings after first reaching
    target -- bench time re-proving what was proved once.  The
    total needs every leg priced; worst rework first.
    """
    climb_tariff = validation.tariff("rework_cents_per_climb", rework_cents_per_climb)
    regained_tariff = validation.tariff(
        "rework_cents_per_regained_point", rework_cents_per_regained_point
    )
    extra_tariff = validation.tariff(
        "rework_cents_per_extra_reading", rework_cents_per_extra_reading
    )
    rework_day = validation.resolve_today(today)
    rows: list[LedgerRow] = []
    for session in _profiles(store, rework_day):
        if session.climb_events == 0:
            continue
        climb_leg = _counted_leg("climb", session.climb_events, climb_tariff, "climbs")
        regained_leg = _measured_leg("regained", session.regained_points, regained_tariff, "points")
        extra_leg = _counted_leg(
            "extra_reading",
            session.readings_after_first_at_target,
            extra_tariff,
            "readings",
        )
        legs = [
            typing.cast("int | None", climb_leg["climb_cents"]),
            typing.cast("int | None", regained_leg["regained_cents"]),
            typing.cast("int | None", extra_leg["extra_reading_cents"]),
        ]
        total = validation.sum_legs(legs)
        rows.append(
            {
                **_identity(session),
                "climb_events": session.climb_events,
                "regained_points": session.regained_points,
                "worst_climb_points": session.worst_climb_points,
                "first_at_target_date": (
                    session.first_at_target_date.isoformat()
                    if session.first_at_target_date
                    else None
                ),
                "readings_after_first_at_target": session.readings_after_first_at_target,
                "readings_taken": len(session.readings),
                "latest_moisture_percent": session.latest_moisture,
                "excess_points": session.excess_points,
                "evidenced_days": session.evidenced_days,
                **climb_leg,
                **regained_leg,
                **extra_leg,
                "rework_total_cents": total,
                "rework_cents_per_climb_event": validation.unit_rate(
                    float(total) if total is not None else None,
                    float(session.climb_events),
                ),
                "still_over_target": bool(
                    session.excess_points is not None and session.excess_points > 0
                ),
            }
        )
    rows.sort(key=lambda row: _money_rank(row, "rework_total_cents", "batch_code"))
    return rows


def proof_holding_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    holding_cents_per_day: Tariff = None,
    holding_release_handling_cents: Tariff = None,
) -> list[LedgerRow]:
    """Proved-stable seed still sitting in the room, priced by day.

    Only equilibrated sessions appear: proved seed, a waiting
    vault, and rent plus risk with no drying left to show for
    it.  Holding days are a floor, today minus the latest proof
    reading, since no equilibration date is recorded.  The
    handling leg prices the release still to come.  Longest
    evidenced wait first.
    """
    holding_tariff = validation.tariff("holding_cents_per_day", holding_cents_per_day)
    handling_tariff = validation.tariff(
        "holding_release_handling_cents", holding_release_handling_cents
    )
    holding_day = validation.resolve_today(today)
    rows: list[LedgerRow] = []
    for session in _profiles(store, holding_day):
        if session.status != "equilibrated":
            continue
        floor_days = session.holding_floor_days or 0
        holding_leg = _counted_leg("holding", floor_days, holding_tariff, "floor_days")
        handling_leg = _counted_leg("release_handling", 1, handling_tariff, "sessions")
        total = validation.sum_legs(
            [
                typing.cast("int | None", holding_leg["holding_cents"]),
                typing.cast("int | None", handling_leg["release_handling_cents"]),
            ]
        )
        proof_date = session.readings[-1].reading_date if session.readings else None
        rows.append(
            {
                **_identity(session),
                "proof_evidenced_by": proof_date.isoformat() if proof_date else None,
                "holding_floor_days": floor_days,
                "evidenced_days": session.evidenced_days,
                "holding_share_of_session_percent": validation.percent(
                    floor_days, session.evidenced_days
                ),
                "latest_moisture_percent": session.latest_moisture,
                "margin_under_target_points": (
                    round(-session.excess_points, 3) if session.excess_points is not None else None
                ),
                "readings_taken": len(session.readings),
                **holding_leg,
                **handling_leg,
                "holding_total_cents": total,
                "holding_cents_per_floor_day": validation.unit_rate(
                    float(total) if total is not None else None, float(floor_days)
                ),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["holding_floor_days"])), str(row["batch_code"])))
    return rows


def closed_without_release_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    sunk_cents_per_session_day: Tariff = None,
    sunk_reading_cents_each: Tariff = None,
    sunk_handling_cents_per_batch: Tariff = None,
) -> list[LedgerRow]:
    """What failed and cancelled sessions sank, kept apart.

    Spoiled seed and a session called off are different
    decisions, so both statuses are priced as separate rows,
    always named even at zero.  Days are the evidenced floor to
    the last reading.  Points shed before closing are stated as
    point-sessions over measured sessions, unmeasured counted
    beside them.  Legs add only while all three are priced.
    """
    day_tariff = validation.tariff("sunk_cents_per_session_day", sunk_cents_per_session_day)
    reading_tariff = validation.tariff("sunk_reading_cents_each", sunk_reading_cents_each)
    handling_tariff = validation.tariff(
        "sunk_handling_cents_per_batch", sunk_handling_cents_per_batch
    )
    sunk_day = validation.resolve_today(today)
    profiles = _profiles(store, sunk_day)
    rows: list[LedgerRow] = []
    for status in _CLOSED_UNRELEASED:
        group = tuple(session for session in profiles if session.status == status)
        floor_days = sum(session.evidenced_days for session in group)
        readings_taken = sum(len(session.readings) for session in group)
        measured = [s for s in group if s.shed_points is not None]
        day_leg = _counted_leg("sunk_occupancy", floor_days, day_tariff, "floor_days")
        reading_leg = _counted_leg("sunk_reading", readings_taken, reading_tariff, "readings")
        handling_leg = _counted_leg("sunk_handling", len(group), handling_tariff, "batches")
        total = validation.sum_legs(
            [
                typing.cast("int | None", day_leg["sunk_occupancy_cents"]),
                typing.cast("int | None", reading_leg["sunk_reading_cents"]),
                typing.cast("int | None", handling_leg["sunk_handling_cents"]),
            ]
        )
        rows.append(
            {
                "status": status,
                "sessions": len(group),
                "share_of_all_sessions_percent": validation.percent(len(group), len(profiles)),
                "evidenced_floor_days": floor_days,
                "readings_taken": readings_taken,
                "shed_point_sessions": round(sum(s.shed_points or 0.0 for s in measured), 3),
                "measured_sessions": len(measured),
                "unmeasured_sessions": len(group) - len(measured),
                "methods_present": sorted({session.method for session in group}),
                "operators_present": sorted({s.batch.operator for s in group}),
                **day_leg,
                **reading_leg,
                **handling_leg,
                "sunk_total_cents": total,
                "sunk_cents_per_session": validation.unit_rate(
                    float(total) if total is not None else None, float(len(group))
                ),
                "mean_floor_days": validation.mean_or_none(
                    [float(s.evidenced_days) for s in group]
                ),
                "median_floor_days": validation.median_or_none(
                    [float(s.evidenced_days) for s in group]
                ),
                "climb_events_before_closing": sum(s.climb_events for s in group),
            }
        )
    return rows


def method_economics_comparison(
    store: Store,
    *,
    today: datetime.date | None = None,
    method_cents_per_session_day: Tariff = None,
    method_reading_cents_each: Tariff = None,
) -> list[LedgerRow]:
    """Every method priced on the same tariffs, failures included.

    One day tariff and one reading tariff for all five methods,
    so the ranking is the register's doing: a fast method that
    spoils a third of its sessions carries those days in its
    cost per released batch.  Denominators are stated beside
    every rate, and no releases means a ``None`` released rate,
    not a bargain.  Richest method first, unpriced last.
    """
    day_tariff = validation.tariff("method_cents_per_session_day", method_cents_per_session_day)
    reading_tariff = validation.tariff("method_reading_cents_each", method_reading_cents_each)
    method_day = validation.resolve_today(today)
    profiles = _profiles(store, method_day)
    rows: list[LedgerRow] = []
    for method, group in _by_method(profiles).items():
        evidenced = sum(session.evidenced_days for session in group)
        readings_taken = sum(len(session.readings) for session in group)
        released = [session for session in group if session.status == "released"]
        measured = [s for s in group if s.shed_points is not None]
        mass_known = [s for s in group if s.water_kg is not None]
        point_sessions = round(sum(s.shed_points or 0.0 for s in measured), 3)
        water_kg = round(sum(s.water_kg or 0.0 for s in mass_known), 6)
        day_leg = _counted_leg("method_occupancy", evidenced, day_tariff, "session_days")
        reading_leg = _counted_leg("method_reading", readings_taken, reading_tariff, "readings")
        total = validation.sum_legs(
            [
                typing.cast("int | None", day_leg["method_occupancy_cents"]),
                typing.cast("int | None", reading_leg["method_reading_cents"]),
            ]
        )
        total_float = float(total) if total is not None else None
        rows.append(
            {
                "method": method,
                "sessions": len(group),
                "sessions_by_status": dict(
                    collections.Counter(session.status for session in group)
                ),
                "release_rate_percent": validation.percent(len(released), len(group)),
                "failure_rate_percent": validation.percent(
                    sum(1 for s in group if s.status == "failed"), len(group)
                ),
                "evidenced_session_days": evidenced,
                "readings_taken": readings_taken,
                "shed_point_sessions": point_sessions,
                "measured_sessions": len(measured),
                "water_removed_kg": water_kg,
                "mass_known_sessions": len(mass_known),
                "climb_events": sum(session.climb_events for session in group),
                "regained_points": round(sum(session.regained_points for session in group), 3),
                **day_leg,
                **reading_leg,
                "method_total_cents": total,
                "cents_per_released_batch": validation.unit_rate(total_float, float(len(released))),
                "cents_per_point_session": validation.unit_rate(total_float, point_sessions),
                "cents_per_kg_water": validation.unit_rate(total_float, water_kg),
                "median_days_to_release": validation.median_or_none(
                    [float(s.batch.days_to_release or 0) for s in released]
                ),
                "mean_shed_points_released": validation.mean_or_none(
                    [s.shed_points or 0.0 for s in released], digits=3
                ),
            }
        )
    rows.sort(key=lambda row: _money_rank(row, "method_total_cents", "method"))
    return rows


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    overview_cents_per_session_day: Tariff = None,
    overview_reading_cents_each: Tariff = None,
    overview_cents_per_kg_water: Tariff = None,
    overview_cents_per_climb: Tariff = None,
    overview_holding_cents_per_day: Tariff = None,
    overview_handling_cents_per_batch: Tariff = None,
) -> LedgerRow:
    """The drying room's money on one page, legs kept apart.

    Totals compose from the detail reports at the same tariffs,
    so the overview cannot disagree with the rows behind it.
    No grand total: occupancy already contains the holding and
    sunk floor days, readings sit inside the method comparison,
    and water and climb legs price sessions the day leg rented.
    Unstated tariffs are named in ``unpriced_legs`` with their
    quantities; the water leg covers mass-known sessions only.
    """
    day_tariff = validation.tariff("overview_cents_per_session_day", overview_cents_per_session_day)
    reading_tariff = validation.tariff("overview_reading_cents_each", overview_reading_cents_each)
    kg_tariff = validation.tariff("overview_cents_per_kg_water", overview_cents_per_kg_water)
    climb_tariff = validation.tariff("overview_cents_per_climb", overview_cents_per_climb)
    holding_tariff = validation.tariff(
        "overview_holding_cents_per_day", overview_holding_cents_per_day
    )
    handling_tariff = validation.tariff(
        "overview_handling_cents_per_batch", overview_handling_cents_per_batch
    )
    overview_day = validation.resolve_today(today)
    profiles = _profiles(store, overview_day)
    occupancy_rows = room_occupancy_cost(
        store,
        today=overview_day,
        occupancy_cents_per_session_day=day_tariff,
        occupancy_reading_cents_each=reading_tariff,
    )
    removal_rows = moisture_removal_cost(
        store, today=overview_day, removal_cents_per_kg_water=kg_tariff
    )
    rework_rows = climb_back_rework_cost(
        store, today=overview_day, rework_cents_per_climb=climb_tariff
    )
    holding_rows = proof_holding_cost(
        store, today=overview_day, holding_cents_per_day=holding_tariff
    )
    closed_rows = closed_without_release_cost(
        store, today=overview_day, sunk_handling_cents_per_batch=handling_tariff
    )
    evidenced_days = sum(session.evidenced_days for session in profiles)
    readings_taken = sum(len(session.readings) for session in profiles)
    climb_events = sum(session.climb_events for session in profiles)
    holding_floor = sum(session.holding_floor_days or 0 for session in profiles)
    closed_sessions = sum(1 for s in profiles if s.status in _CLOSED_UNRELEASED)
    measured_water = round(sum(s.water_kg or 0.0 for s in profiles), 6)
    unpriced: list[LedgerRow] = []
    for leg_name, tariff_cents, quantity, unit in (
        ("room_occupancy", day_tariff, evidenced_days, "session_days"),
        ("moisture_readings", reading_tariff, readings_taken, "readings"),
        ("climb_back_rework", climb_tariff, climb_events, "climbs"),
        ("proof_holding", holding_tariff, holding_floor, "floor_days"),
        ("closed_session_handling", handling_tariff, closed_sessions, "batches"),
    ):
        if tariff_cents is None:
            unpriced.append({"leg": leg_name, f"unpriced_{unit}": quantity})
    if kg_tariff is None:
        unpriced.append({"leg": "water_removal", "unpriced_kg_water": measured_water})
    return {
        "as_of": overview_day.isoformat(),
        "sessions": len(profiles),
        "sessions_by_status": {
            status: sum(1 for s in profiles if s.status == status)
            for status in declarations.DRYING_STATUSES
        },
        "sessions_by_method": {
            method: len(group) for method, group in _by_method(profiles).items()
        },
        "active_sessions": sum(1 for s in profiles if s.batch.active),
        "evidenced_session_days": evidenced_days,
        "floor_only_sessions": sum(1 for s in profiles if not s.end_recorded),
        "readings_taken": readings_taken,
        "shed_point_sessions": round(
            sum(s.shed_points or 0.0 for s in profiles if s.shed_points is not None), 3
        ),
        "unmeasured_sessions": sum(1 for s in profiles if s.shed_points is None),
        "water_removed_kg_measured": measured_water,
        "mass_unknown_sessions": sum(
            1 for s in profiles if s.shed_points is not None and s.water_kg is None
        ),
        "climb_events": climb_events,
        "regained_points": round(sum(s.regained_points for s in profiles), 3),
        "equilibrated_sessions": sum(1 for s in profiles if s.status == "equilibrated"),
        "proof_holding_floor_days": holding_floor,
        "closed_without_release_sessions": closed_sessions,
        "occupancy_cents": _column_total(occupancy_rows, "occupancy_cents", day_tariff is not None),
        "reading_cents": _column_total(occupancy_rows, "reading_cents", reading_tariff is not None),
        "measured_water_removal_cents": _column_total(
            removal_rows, "water_removal_cents", kg_tariff is not None
        ),
        "climb_rework_cents": _column_total(rework_rows, "climb_cents", climb_tariff is not None),
        "proof_holding_cents": _column_total(
            holding_rows, "holding_cents", holding_tariff is not None
        ),
        "closed_handling_cents": _column_total(
            closed_rows, "sunk_handling_cents", handling_tariff is not None
        ),
        "release_rate_percent": validation.percent(
            sum(1 for s in profiles if s.status == "released"), len(profiles)
        ),
        "mean_evidenced_days": validation.mean_or_none([float(s.evidenced_days) for s in profiles]),
        "median_evidenced_days": validation.median_or_none(
            [float(s.evidenced_days) for s in profiles]
        ),
        "unpriced_legs": unpriced,
        "additivity_note": (
            "occupancy already contains the proof-holding and sunk floor "
            "days, readings are already inside the method comparison, and "
            "water removal and climb rework price the same sessions the "
            "day leg rented; the legs answer different questions and "
            "must not be added into a grand total"
        ),
    }


__all__ = [
    "Tariff",
    "climb_back_rework_cost",
    "closed_without_release_cost",
    "economics_overview",
    "method_economics_comparison",
    "moisture_removal_cost",
    "proof_holding_cost",
    "room_occupancy_cost",
]
