"""Pollination economics: insects, cages, and the seed they set.

The pollination register records biology and no money at all:
colonies state species, supplier, strength, and installed and
removed dates; assignments state cage, crop, flowering window,
and -- once completed -- visits observed and seed set percent.
Hand-isolation crossing blocks record the rival technology
event by event.  Neither register prices any of it, so every
money leg below is a caller tariff in integer cents, named by
the unit it buys:

- ``colony_cents_per_day``: one colony hired and fed for one
  day, over flowering days or installed service days.
- ``cage_cents_per_day``: one cage or tunnel rented for one
  day, over the window or the cage's whole erected span.
- ``handling_cents_per_assignment``: labour around one
  assignment -- installing, inspecting, counting, completing.
- ``colony_purchase_cents``: flat price of one colony.
- ``hand_cents_per_flower`` / ``hand_cents_per_event``: hand
  work by flower treated and by emasculation/pollination event.

Conventions held across every report:

- A tariff the caller does not state is not zero.  Its leg
  comes back ``None``, any total containing it stays ``None``
  beside a priced-legs subtotal, and the unpriced quantity --
  colony-days, cage-days, assignments, flowers, events -- is
  counted next to it.
- A rate over zero quantity is ``None``: a cage with no visits
  has no cents per visit and must not sort as the cheapest
  pollination of the season; a colony that set no seed has no
  cost per seed-set point, however little it cost to buy.
- Only completed assignments carry visits and seed set, so
  outcome rates divide by completed work alone.  Planned and
  active windows are commitments, priced as such; cancelled
  windows are named where waste is counted and excluded from
  pooled outcome money elsewhere.
- Assignment seed set is a percent per cage, so pooled insect
  output is summed seed-set points; hand seed set is a pooled
  percent of assessed flowers.  The denominators are labelled,
  never blended into one rate.

The reports, in the order a season asks them: assignment
visit costs, colony seed-set costs, cage utilisation,
species comparison, wasted cost, hand against insect, and
the seasonal overview gathering years, fleet, and hands.
"""

import collections
import datetime
import statistics
import typing

from sementa import crossing, declarations, pollination, validation
from sementa.store import Store

Row = dict[str, object]
Rows = list[Row]
Tariff = int | None

_LIMIT = 10000
_OPEN = declarations.POLLINATION_OPEN_ASSIGNMENT_STATUSES
_TERMINAL = declarations.POLLINATOR_TERMINAL_COLONY_STATUSES
_LOW = declarations.POLLINATION_LOW_SEED_SET_PERCENT


class _HandWork(typing.NamedTuple):
    """Hand-isolation crossing work, tallied once for two reports."""

    blocks: int
    cancelled_blocks: int
    emasculation_events: int
    pollination_events: int
    flowers_pollinated: int
    flowers_assessed: int
    flowers_set: int

    @property
    def labour_events(self) -> int:
        """Bench events the per-event tariff pays for."""
        return self.emasculation_events + self.pollination_events

    @property
    def seed_set_percent(self) -> float | None:
        """Set flowers as a share of assessed, None unassessed."""
        return validation.percent(self.flowers_set, self.flowers_assessed, digits=2)


def _checked(name: str, value: Tariff) -> Tariff:
    """One caller tariff: absent stays absent, negative refuses."""
    return None if value is None else validation.require_int(name, value, minimum=0)


def _day_tariffs(colony: Tariff, cage: Tariff, handling: Tariff) -> tuple[Tariff, Tariff, Tariff]:
    """The three assignment tariffs validated in colony-cage-labour order."""
    return (
        _checked("colony_cents_per_day", colony),
        _checked("cage_cents_per_day", cage),
        _checked("handling_cents_per_assignment", handling),
    )


def _leg(quantity: int, tariff: Tariff) -> int | None:
    """One quantity priced at its tariff, or None when unstated."""
    return None if tariff is None else quantity * tariff


def _money(
    colony_days: int,
    cage_days: int,
    handling_count: int,
    colony_tariff: Tariff,
    cage_tariff: Tariff,
    handling_tariff: Tariff,
) -> Row:
    """The three assignment money legs for one bundle of quantities.

    Colony-days and cage-days differ where a cage report rents
    the erected span while colonies occupy windows inside it.
    """
    colony_cents = _leg(colony_days, colony_tariff)
    cage_cents = _leg(cage_days, cage_tariff)
    handling_cents = _leg(handling_count, handling_tariff)
    legs = (colony_cents, cage_cents, handling_cents)
    return {
        "colony_cents": colony_cents,
        "cage_cents": cage_cents,
        "handling_cents": handling_cents,
        "total_cents": _sum_legs(legs),
        "priced_legs_subtotal_cents": sum(leg for leg in legs if leg is not None),
        "unpriced_colony_days": colony_days if colony_tariff is None else 0,
        "unpriced_cage_days": cage_days if cage_tariff is None else 0,
        "unpriced_handling_assignments": handling_count if handling_tariff is None else 0,
        "priced": all(leg is not None for leg in legs),
    }


def _sum_legs(legs: tuple[int | None, ...]) -> int | None:
    """Sum of the legs, or None while any leg remains unpriced."""
    if any(leg is None for leg in legs):
        return None
    return sum(leg for leg in legs if leg is not None)


def _rate(cents: int | None, quantity: float) -> float | None:
    """Cents per unit of quantity; None when there is no quantity."""
    if cents is None or quantity <= 0:
        return None
    return round(cents / quantity, 2)


def _total(row: Row) -> int | None:
    """The stated total of a money row, None while any leg is unpriced."""
    value = row["total_cents"]
    return value if isinstance(value, int) else None


def _order(rows: Rows, field: str, label: str, *, descending: bool = False) -> Rows:
    """Sort by a rate with unpriced rows last, whichever way rates run."""
    rows.sort(
        key=lambda row: (
            row[field] is None,
            -float(str(row[field] or 0.0)) if descending else float(str(row[field] or 0.0)),
            str(row[label]),
        )
    )
    return rows


def _colonies(store: Store) -> list[pollination.PollinatorColony]:
    """Every colony on record, terminal included: history still cost money."""
    return pollination.list_colonies(store, limit=_LIMIT)


def _assignments(store: Store) -> list[pollination.PollinationAssignment]:
    """Every assignment in flowering order, cancelled included."""
    return pollination.list_assignments(store, limit=_LIMIT)


def _done(
    assignments: list[pollination.PollinationAssignment],
) -> list[pollination.PollinationAssignment]:
    """Completed assignments: the only rows carrying visits and seed set."""
    return [row for row in assignments if row.status == "completed"]


def _live_windows(
    assignments: list[pollination.PollinationAssignment],
) -> list[pollination.PollinationAssignment]:
    """Assignments that were not called off, planned ones included."""
    return [row for row in assignments if row.status != "cancelled"]


def _visits(assignments: list[pollination.PollinationAssignment]) -> int:
    """Observed insect visits summed over the given assignments."""
    return sum(row.visits_observed or 0 for row in assignments)


def _seed_points(assignments: list[pollination.PollinationAssignment]) -> float:
    """Seed-set percents summed over completed assignments, as points."""
    return round(sum(row.seed_set_percent or 0.0 for row in _done(assignments)), 2)


def _average_seed_set(assignments: list[pollination.PollinationAssignment]) -> float | None:
    """Mean seed set percent over completed assignments, None if none."""
    done = _done(assignments)
    if not done:
        return None
    return round(_seed_points(done) / len(done), 2)


def _outcome_fields(done: list[pollination.PollinationAssignment], total: int | None) -> Row:
    """Completed-work quantities and rates, stated the same everywhere.

    Visits and seed-set points are the denominators; every rate
    is ``None`` while the total is unpriced or the denominator
    is zero, whichever report asks.
    """
    visits = _visits(done)
    points = _seed_points(done)
    return {
        "completed_assignments": len(done),
        "visits_observed": visits,
        "seed_set_points": points,
        "cents_per_visit": _rate(total, visits),
        "cents_per_seed_set_point": _rate(total, points),
        "cents_per_completed_assignment": _rate(total, len(done)),
    }


def _low_seed_count(done: list[pollination.PollinationAssignment]) -> int:
    """Completed assignments under the low seed-set line."""
    return sum(
        1 for row in done if row.seed_set_percent is not None and row.seed_set_percent < _LOW
    )


def _window_identity(
    assignment: pollination.PollinationAssignment,
    colony: pollination.PollinatorColony | None,
) -> Row:
    """Assignment and colony identity shared by window-shaped rows."""
    return {
        "assignment_id": assignment.id,
        "assignment_code": assignment.code,
        "colony_code": colony.code if colony else None,
        "species": colony.species if colony else None,
        "crop_name": assignment.crop_name,
        "cage_code": assignment.cage_code,
        "status": assignment.status,
        "flowering_start": assignment.flowering_start.isoformat(),
        "flowering_end": assignment.flowering_end.isoformat(),
        "flowering_days": assignment.flowering_days,
        "visits_observed": assignment.visits_observed,
        "seed_set_percent": assignment.seed_set_percent,
    }


def _flowering_days(assignments: list[pollination.PollinationAssignment]) -> int:
    """Inclusive flowering days summed over the given assignments."""
    return sum(row.flowering_days for row in assignments)


def _service_days(colony: pollination.PollinatorColony, as_of: datetime.date) -> int:
    """Days the colony stood installed, to removal or to today.

    An ordered colony has stood nowhere yet and reads zero --
    a known quantity, priced at zero when a tariff is stated,
    which is a different fact from an unstated tariff.
    """
    if colony.installed_date is None:
        return 0
    end = colony.removed_date or as_of
    return max((end - colony.installed_date).days, 0)


def _union_days(windows: list[tuple[datetime.date, datetime.date]]) -> int:
    """Calendar days covered by at least one window, overlaps merged."""
    covered = 0
    start: datetime.date | None = None
    end: datetime.date | None = None
    for first, last in sorted(windows):
        if start is None or end is None:
            start, end = first, last
        elif first <= end + datetime.timedelta(days=1):
            end = max(end, last)
        else:
            covered += (end - start).days + 1
            start, end = first, last
    if start is not None and end is not None:
        covered += (end - start).days + 1
    return covered


def _hand_work(store: Store) -> _HandWork:
    """Hand-isolation blocks and their bench events, cancelled apart.

    Emasculation and pollination are the labour events;
    seed-set counting is assessment inside the per-flower leg.
    Cancelled blocks contribute only their count.
    """
    blocks = cancelled = emasculations = pollinations = 0
    pollinated = assessed = set_flowers = 0
    for block in crossing.list_blocks(store, limit=_LIMIT, isolation_method="hand"):
        if block.status == "cancelled":
            cancelled += 1
            continue
        blocks += 1
        for event in crossing.list_events(store, block.id):
            if event.kind == "emasculation":
                emasculations += 1
            elif event.kind == "pollination":
                pollinations += 1
                pollinated += event.flowers_treated
            elif event.kind == "seed_set":
                assessed += event.flowers_treated
                set_flowers += event.seed_set_count or 0
    return _HandWork(
        blocks, cancelled, emasculations, pollinations, pollinated, assessed, set_flowers
    )


def _visit_rates(
    done: list[pollination.PollinationAssignment],
    colony_day_price: Tariff,
    cage_day_price: Tariff,
    handling_price: Tariff,
) -> list[float]:
    """Priced cents-per-visit for each completed window that had visits."""
    rates: list[float] = []
    for row in done:
        days = row.flowering_days
        window = _money(days, days, 1, colony_day_price, cage_day_price, handling_price)
        rate = _rate(_total(window), row.visits_observed or 0)
        if rate is not None:
            rates.append(rate)
    return rates


def assignment_visit_costs(
    store: Store,
    *,
    colony_cents_per_day: Tariff = None,
    cage_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
) -> Rows:
    """What one flowering window cost, per visit and per seed set.

    Every assignment appears, cancelled included and labelled.
    Colony and cage legs run over inclusive flowering days;
    handling is flat.  Outcome rates exist only where
    completion recorded them.  A completed cage with zero
    visits or zero seed set keeps ``None`` rates and sorts
    last, dearest priced visit first among the rest.
    """
    colony_t, cage_t, handling_t = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    colonies = {colony.id: colony for colony in _colonies(store)}
    rows: Rows = []
    for assignment in _assignments(store):
        colony = colonies.get(assignment.colony_id)
        money = _money(
            assignment.flowering_days, assignment.flowering_days, 1, colony_t, cage_t, handling_t
        )
        total = _total(money)
        completed = assignment.status == "completed"
        rows.append(
            {
                **_window_identity(assignment, colony),
                "visits_per_flowering_day": (
                    round((assignment.visits_observed or 0) / assignment.flowering_days, 2)
                    if completed
                    else None
                ),
                "low_seed_set": bool(
                    completed
                    and assignment.seed_set_percent is not None
                    and assignment.seed_set_percent < _LOW
                ),
                **money,
                "cents_per_flowering_day": _rate(total, assignment.flowering_days),
                "cents_per_visit": (
                    _rate(total, assignment.visits_observed or 0) if completed else None
                ),
                "cents_per_seed_set_point": (
                    _rate(total, assignment.seed_set_percent or 0.0) if completed else None
                ),
            }
        )
    return _order(rows, "cents_per_visit", "assignment_code", descending=True)


def colony_seed_set_costs(
    store: Store,
    *,
    today: datetime.date | None = None,
    colony_purchase_cents: Tariff = None,
    colony_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
) -> Rows:
    """One colony's whole bill spread over the seed set it earned.

    Purchase is flat; the day leg runs over installed service
    days, to removal or death where terminal and to today
    where standing; handling charges per assignment that
    actually started (active or completed).  Cheapest
    seed-set point first; colonies that completed or set
    nothing carry ``None`` rates and sort last.
    """
    purchase_t = _checked("colony_purchase_cents", colony_purchase_cents)
    colony_t = _checked("colony_cents_per_day", colony_cents_per_day)
    handling_t = _checked("handling_cents_per_assignment", handling_cents_per_assignment)
    colony_day = validation.resolve_today(today)
    by_colony: dict[int, list[pollination.PollinationAssignment]] = collections.defaultdict(list)
    for assignment in _assignments(store):
        by_colony[assignment.colony_id].append(assignment)
    rows: Rows = []
    for colony in _colonies(store):
        mine = by_colony.get(colony.id, [])
        done = _done(mine)
        started = [row for row in mine if row.status in ("active", "completed")]
        service = _service_days(colony, colony_day)
        purchase_cents = _leg(1, purchase_t)
        service_cents = _leg(service, colony_t)
        handling_cents = _leg(len(started), handling_t)
        legs = (purchase_cents, service_cents, handling_cents)
        total = _sum_legs(legs)
        rows.append(
            {
                "colony_id": colony.id,
                "colony_code": colony.code,
                "species": colony.species,
                "supplier": colony.supplier,
                "strength": colony.strength,
                "status": colony.status,
                "terminal": colony.status in _TERMINAL,
                "installed_date": (
                    colony.installed_date.isoformat() if colony.installed_date else None
                ),
                "removed_date": colony.removed_date.isoformat() if colony.removed_date else None,
                "service_days": service,
                "assignments": len(mine),
                "open_assignments": sum(1 for row in mine if row.status in _OPEN),
                "cancelled_assignments": sum(1 for row in mine if row.status == "cancelled"),
                "completed_flowering_days": _flowering_days(done),
                "average_seed_set_percent": _average_seed_set(mine),
                "purchase_cents": purchase_cents,
                "service_cents": service_cents,
                "handling_cents": handling_cents,
                "total_cents": total,
                "priced_legs_subtotal_cents": sum(leg for leg in legs if leg is not None),
                "unpriced_colonies": 1 if purchase_t is None else 0,
                "unpriced_service_days": service if colony_t is None else 0,
                "unpriced_handling_assignments": len(started) if handling_t is None else 0,
                "priced": all(leg is not None for leg in legs),
                "cents_per_service_day": _rate(total, service),
                **_outcome_fields(done, total),
            }
        )
    return _order(rows, "cents_per_seed_set_point", "colony_code")


def cage_utilisation_costs(
    store: Store,
    *,
    cage_cents_per_day: Tariff = None,
    colony_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
) -> Rows:
    """Cages and tunnels as rented ground: occupied against idle.

    A cage is paid for across its erected span -- first
    flowering start to last end among non-cancelled
    assignments -- while colonies occupy only their windows
    inside it.  Occupied days merge overlaps, so a shared day
    rents once; idle days (span minus occupied) are priced at
    the cage tariff.  Worst utilisation first.
    """
    colony_day_tariff, cage_day_tariff, handling_fee = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    by_cage: dict[str, list[pollination.PollinationAssignment]] = collections.defaultdict(list)
    for assignment in _live_windows(_assignments(store)):
        by_cage[assignment.cage_code].append(assignment)
    rows: Rows = []
    for cage_code, mine in by_cage.items():
        first = min(row.flowering_start for row in mine)
        last = max(row.flowering_end for row in mine)
        span = (last - first).days + 1
        occupied = _union_days([(row.flowering_start, row.flowering_end) for row in mine])
        assignment_days = _flowering_days(mine)
        done = _done(mine)
        money = _money(
            assignment_days, span, len(mine), colony_day_tariff, cage_day_tariff, handling_fee
        )
        total = _total(money)
        rows.append(
            {
                "cage_code": cage_code,
                "assignments": len(mine),
                "open_assignments": sum(1 for row in mine if row.status in _OPEN),
                "colonies": len({row.colony_id for row in mine}),
                "crops": sorted({row.crop_name for row in mine}),
                "first_flowering_start": first.isoformat(),
                "last_flowering_end": last.isoformat(),
                "span_days": span,
                "occupied_days": occupied,
                "idle_days": span - occupied,
                "assignment_days": assignment_days,
                "overlap_days": assignment_days - occupied,
                "utilisation_percent": validation.percent(occupied, span, digits=2),
                **money,
                "idle_cage_cents": _leg(span - occupied, cage_day_tariff),
                "cents_per_occupied_day": _rate(total, occupied),
                **_outcome_fields(done, total),
            }
        )
    return _order(rows, "utilisation_percent", "cage_code")


def species_cost_comparison(
    store: Store,
    *,
    handling_cents_per_assignment: Tariff = None,
    colony_cents_per_day: Tariff = None,
    cage_cents_per_day: Tariff = None,
) -> Rows:
    """Pollinator species pooled: which insect buys seed cheapest.

    Pooling is outcome-weighted -- total cents over total
    visits and seed-set points -- so one lucky cage cannot
    outrank a season of steady work; the median completed
    assignment's cents per visit sits beside the pooled rate.
    Every declared species appears, rates ``None`` where no
    work stands.  Cheapest pooled visit first.
    """
    species_colony_t, species_cage_t, species_handling_t = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    colonies = _colonies(store)
    owner = {colony.id: colony.species for colony in colonies}
    mine: dict[str, list[pollination.PollinationAssignment]] = {
        species: [] for species in declarations.POLLINATOR_SPECIES
    }
    for assignment in _live_windows(_assignments(store)):
        species = owner.get(assignment.colony_id)
        if species in mine:
            mine[species].append(assignment)
    rows: Rows = []
    for species in declarations.POLLINATOR_SPECIES:
        assignments = mine[species]
        done = _done(assignments)
        days = _flowering_days(assignments)
        money = _money(
            days, days, len(assignments), species_colony_t, species_cage_t, species_handling_t
        )
        total = _total(money)
        per_visit = _visit_rates(done, species_colony_t, species_cage_t, species_handling_t)
        rows.append(
            {
                "species": species,
                "colonies": sum(1 for colony in colonies if colony.species == species),
                "live_colonies": sum(
                    1
                    for colony in colonies
                    if colony.species == species
                    and colony.status in declarations.POLLINATOR_LIVE_COLONY_STATUSES
                ),
                "dead_colonies": sum(
                    1
                    for colony in colonies
                    if colony.species == species and colony.status == "dead"
                ),
                "assignments": len(assignments),
                "flowering_days": days,
                "average_seed_set_percent": _average_seed_set(assignments),
                "low_seed_set_assignments": _low_seed_count(done),
                **money,
                **_outcome_fields(done, total),
                "median_assignment_cents_per_visit": (
                    round(statistics.median(per_visit), 2) if per_visit else None
                ),
            }
        )
    return _order(rows, "cents_per_visit", "species")


def wasted_pollination_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    colony_cents_per_day: Tariff = None,
    cage_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
) -> Rows:
    """Money committed to windows that produced nothing countable.

    Five ways a window wastes its spend, each named on the
    row: cancelled, planned past flowering end unstarted,
    completed with zero visits, completed below the low
    seed-set line, and open against a terminal colony.  One
    row per assignment, priced over its full window.
    Dearest waste first, unpriced last.
    """
    waste_colony_t, waste_cage_t, waste_handling_t = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    waste_day = validation.resolve_today(today)
    colonies = {colony.id: colony for colony in _colonies(store)}
    rows: Rows = []
    for assignment in _assignments(store):
        colony = colonies.get(assignment.colony_id)
        kinds: list[str] = []
        if assignment.status == "cancelled":
            kinds.append("cancelled")
        if assignment.status == "planned" and assignment.flowering_end < waste_day:
            kinds.append("missed_planned")
        if assignment.status == "completed" and not assignment.visits_observed:
            kinds.append("zero_visits")
        if (
            assignment.status == "completed"
            and assignment.seed_set_percent is not None
            and assignment.seed_set_percent < _LOW
        ):
            kinds.append("low_seed_set")
        if assignment.status in _OPEN and colony is not None and colony.status in _TERMINAL:
            kinds.append("stranded_open")
        if not kinds:
            continue
        money = _money(
            assignment.flowering_days,
            assignment.flowering_days,
            1,
            waste_colony_t,
            waste_cage_t,
            waste_handling_t,
        )
        rows.append(
            {
                **_window_identity(assignment, colony),
                "colony_status": colony.status if colony else None,
                "waste_kinds": kinds,
                "days_past_flowering_end": max((waste_day - assignment.flowering_end).days, 0),
                **money,
            }
        )
    return _order(rows, "total_cents", "assignment_code", descending=True)


def hand_vs_insect_comparison(
    store: Store,
    *,
    hand_cents_per_flower: Tariff = None,
    hand_cents_per_event: Tariff = None,
    colony_cents_per_day: Tariff = None,
    cage_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
) -> Row:
    """Hands against insects, each in the units its register keeps.

    The hand side pools non-cancelled hand-isolation blocks;
    the insect side pools completed assignments and states
    open commitments separately, so money still in the field
    is not charged against seed already counted.  Hand rates
    divide by flowers, insect rates by visits and summed
    seed-set points; no winner field blends the two.
    """
    flower_t = _checked("hand_cents_per_flower", hand_cents_per_flower)
    event_t = _checked("hand_cents_per_event", hand_cents_per_event)
    colony_t, cage_t, handling_t = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    hand = _hand_work(store)
    flower_cents = _leg(hand.flowers_pollinated, flower_t)
    event_cents = _leg(hand.labour_events, event_t)
    hand_legs = (flower_cents, event_cents)
    hand_total = _sum_legs(hand_legs)
    assignments = _assignments(store)
    done = _done(assignments)
    open_rows = [row for row in assignments if row.status in _OPEN]
    done_days = _flowering_days(done)
    insect_money = _money(done_days, done_days, len(done), colony_t, cage_t, handling_t)
    insect_total = _total(insect_money)
    open_days = _flowering_days(open_rows)
    open_money = _money(open_days, open_days, len(open_rows), colony_t, cage_t, handling_t)
    return {
        "hand": {
            "method": "hand",
            "blocks": hand.blocks,
            "cancelled_blocks": hand.cancelled_blocks,
            "emasculation_events": hand.emasculation_events,
            "pollination_events": hand.pollination_events,
            "labour_events": hand.labour_events,
            "flowers_pollinated": hand.flowers_pollinated,
            "flowers_assessed": hand.flowers_assessed,
            "flowers_set": hand.flowers_set,
            "seed_set_percent": hand.seed_set_percent,
            "flower_cents": flower_cents,
            "event_cents": event_cents,
            "total_cents": hand_total,
            "priced_legs_subtotal_cents": sum(leg for leg in hand_legs if leg is not None),
            "unpriced_flowers": hand.flowers_pollinated if flower_t is None else 0,
            "unpriced_events": hand.labour_events if event_t is None else 0,
            "priced": all(leg is not None for leg in hand_legs),
            "cents_per_flower_pollinated": _rate(hand_total, hand.flowers_pollinated),
            "cents_per_pollination_event": _rate(hand_total, hand.pollination_events),
            "cents_per_seed_set_flower": _rate(hand_total, hand.flowers_set),
        },
        "insect": {
            "method": "insect",
            "open_assignments": len(open_rows),
            "cancelled_assignments": sum(1 for row in assignments if row.status == "cancelled"),
            "completed_flowering_days": done_days,
            "average_seed_set_percent": _average_seed_set(assignments),
            **insect_money,
            **_outcome_fields(done, insect_total),
            "open_commitment_cents": _total(open_money),
            "open_priced_legs_subtotal_cents": open_money["priced_legs_subtotal_cents"],
            "open_unpriced_colony_days": open_money["unpriced_colony_days"],
            "open_unpriced_cage_days": open_money["unpriced_cage_days"],
            "open_unpriced_handling_assignments": open_money["unpriced_handling_assignments"],
        },
    }


def seasonal_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    colony_purchase_cents: Tariff = None,
    colony_cents_per_day: Tariff = None,
    cage_cents_per_day: Tariff = None,
    handling_cents_per_assignment: Tariff = None,
    hand_cents_per_flower: Tariff = None,
    hand_cents_per_event: Tariff = None,
) -> Row:
    """The pollination season whole: years, colonies, cages, hands.

    Assignments group by flowering-start year.  Year money
    pools non-cancelled windows; outcome rates divide by
    completed visits and seed-set points inside the year.
    Totals repeat the pooling over every year, and the hand
    summary carries its own tariffs on the same page.
    """
    purchase_t = _checked("colony_purchase_cents", colony_purchase_cents)
    colony_t, cage_t, handling_t = _day_tariffs(
        colony_cents_per_day, cage_cents_per_day, handling_cents_per_assignment
    )
    flower_t = _checked("hand_cents_per_flower", hand_cents_per_flower)
    event_t = _checked("hand_cents_per_event", hand_cents_per_event)
    season_day = validation.resolve_today(today)
    colonies = _colonies(store)
    assignments = _assignments(store)
    live = _live_windows(assignments)
    by_year: dict[int, list[pollination.PollinationAssignment]] = collections.defaultdict(list)
    for assignment in assignments:
        by_year[assignment.flowering_start.year].append(assignment)
    years: Rows = []
    for year in sorted(by_year):
        mine = by_year[year]
        kept = _live_windows(mine)
        done = _done(mine)
        days = _flowering_days(kept)
        money = _money(days, days, len(kept), colony_t, cage_t, handling_t)
        total = _total(money)
        years.append(
            {
                "flowering_year": year,
                "assignments": len(mine),
                "open_assignments": sum(1 for row in mine if row.status in _OPEN),
                "cancelled_assignments": sum(1 for row in mine if row.status == "cancelled"),
                "colonies_used": len({row.colony_id for row in kept}),
                "cages_used": len({row.cage_code for row in kept}),
                "flowering_days": days,
                "average_seed_set_percent": _average_seed_set(mine),
                **money,
                **_outcome_fields(done, total),
            }
        )
    done_all = _done(assignments)
    live_days = _flowering_days(live)
    totals_money = _money(live_days, live_days, len(live), colony_t, cage_t, handling_t)
    grand_total = _total(totals_money)
    purchase_cents = _leg(len(colonies), purchase_t)
    hand = _hand_work(store)
    hand_flower_cents = _leg(hand.flowers_pollinated, flower_t)
    hand_event_cents = _leg(hand.labour_events, event_t)
    hand_legs = (hand_flower_cents, hand_event_cents)
    visit_rows = assignment_visit_costs(
        store,
        colony_cents_per_day=colony_t,
        cage_cents_per_day=cage_t,
        handling_cents_per_assignment=handling_t,
    )
    priced_visits = [row for row in visit_rows if row["cents_per_visit"] is not None]
    return {
        "as_of": season_day.isoformat(),
        "colonies": len(colonies),
        "colonies_by_status": validation.status_counts(
            declarations.POLLINATOR_COLONY_STATUSES, colonies
        ),
        "assignments": len(assignments),
        "assignments_by_status": validation.status_counts(
            declarations.POLLINATION_ASSIGNMENT_STATUSES, assignments
        ),
        "cages_used": len({row.cage_code for row in live}),
        "flowering_days": live_days,
        "completed_flowering_days": _flowering_days(done_all),
        "visits_observed": _visits(done_all),
        "seed_set_points": _seed_points(done_all),
        "average_seed_set_percent": _average_seed_set(assignments),
        "low_seed_set_assignments": _low_seed_count(done_all),
        **totals_money,
        "cents_per_visit": _rate(grand_total, _visits(done_all)),
        "cents_per_seed_set_point": _rate(grand_total, _seed_points(done_all)),
        "dearest_assignment_by_visit": (
            priced_visits[0]["assignment_code"] if priced_visits else None
        ),
        "cheapest_assignment_by_visit": (
            priced_visits[-1]["assignment_code"] if priced_visits else None
        ),
        "colony_purchase_cents": purchase_cents,
        "unpriced_colonies": len(colonies) if purchase_t is None else 0,
        "hand_blocks": hand.blocks,
        "hand_pollination_events": hand.pollination_events,
        "hand_flowers_pollinated": hand.flowers_pollinated,
        "hand_flowers_set": hand.flowers_set,
        "hand_seed_set_percent": hand.seed_set_percent,
        "hand_total_cents": _sum_legs(hand_legs),
        "unpriced_hand_flowers": hand.flowers_pollinated if flower_t is None else 0,
        "unpriced_hand_events": hand.labour_events if event_t is None else 0,
        "by_flowering_year": years,
    }


__all__ = [
    "assignment_visit_costs",
    "cage_utilisation_costs",
    "colony_seed_set_costs",
    "hand_vs_insect_comparison",
    "seasonal_overview",
    "species_cost_comparison",
    "wasted_pollination_cost",
]
