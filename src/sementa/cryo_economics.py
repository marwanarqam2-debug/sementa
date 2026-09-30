"""Cryopreservation economics: a thermal-budget ledger for the tanks.

The cryo register is a custody record, not a ledger.  A unit knows
its accession, material, protocol, vessel and position, how many
vials it holds and (sometimes) how many propagules each vial
carries, when it went into the cold, and when its next viability
check falls due.  Its events know what left the tank and when: a
thaw or a viability check consumes vials, an inventory states a
physical count, a transfer moves the unit.  Neither record knows
what a year at liquid-nitrogen temperature costs, what preparing a
vial of shoot tips charges, or what replacing a lost unit would
take.  Every money leg here is therefore a caller tariff in
integer cents, and an unstated tariff leaves its leg ``None`` with
the unpriced quantity named beside it -- never a silent zero that
would make an unpriced tank look free.  A stated zero is honoured
as a price of nothing; a negative tariff refuses.

The organising idea is a thermal budget, kept as a step-function
integral.  A unit's vial level starts at its initial count --
today's vials plus every vial an event consumed, since the count
only ever changes through an event -- and steps down on each
dated thaw or check.  Integrating that level over time gives the
vial-days the cold chain actually carried: a stored unit accrues
to today, a thawed-out unit stops at the event that emptied it,
and a discarded or lost unit accrues only to its last dated event,
because no closure date is recorded.  The vial-days between that
last evidence and today are named as a closure gap, a ceiling on
the unmeasured tail, and are never priced.  Deposits (units
stored), withdrawals (thaws and checks), audits (inventories and
transfers), and write-offs (discarded and lost units) are the
ledger's four movements, and the vessel row is where the budget
is balanced.

Quantities are never summed across unlike units: vial-days,
vials, propagules, checks, thaws, inventories, and transfers stay
in separate columns, and only cents -- each priced by its own
caller tariff -- are ever added, and then only within one leg
family.  The overview therefore states the legs side by side and
refuses a grand total: thermal carrying, preparation, checking,
thawing, auditing, and replacing answer different questions about
the same cold material.

Register gaps are stated, not papered over.  No nitrogen volume,
fill, temperature, or vapour-versus-liquid phase is recorded, and
no vessel capacity either, so there is no evidenced litre or
phase quantity to price: the vial-year is the carrying unit, and
utilisation against capacity cannot be stated.  A transfer event
records no destination vessel or position, so a unit's whole
thermal history is attributed to the vessel it sits in today and
its transfers are counted beside the row as the caveat.  No
preparation date separate from ``stored_date``, no reagent or
labour quantity per protocol, and no recovery outcome after a
thaw are recorded, so preparation prices initial vials and known
propagules as counts, and a thaw prices vials withdrawn, never
plants recovered.  ``propagules_per_vial`` is optional; where it
is absent the propagules are unknown, named as uncounted vials,
and never estimated.  A rate over zero quantity is ``None``,
never zero.
"""

import datetime
import typing

from sementa import accessions, cryo, declarations, validation
from sementa.store import Store

Tariff = int | None

_READ_LIMIT = 10000
_DAYS_IN_YEAR = 365.25
_CLOSED_STATUSES = ("thawed", "discarded", "lost")
_STRANDED_STATUSES = ("discarded", "lost")


class _Account(typing.NamedTuple):
    """One unit as a thermal account: level steps and their integral."""

    unit: cryo.CryoUnit
    events: tuple[cryo.CryoEvent, ...]
    level_before: tuple[int, ...]
    initial_vials: int
    consumed_vials: int
    vial_days: int
    closure_gap_vial_days: int

    @property
    def stranded_vials(self) -> int:
        return self.unit.vials if self.unit.status in _STRANDED_STATUSES else 0

    @property
    def known_propagules(self) -> int | None:
        """Initial propagules, or None where the vial density is unstated."""
        density = self.unit.propagules_per_vial
        return None if density is None else self.initial_vials * density


class _TankBook(typing.NamedTuple):
    """Every account read once, with the census day and accession names."""

    day: datetime.date
    accounts: tuple[_Account, ...]
    accession_number: dict[int, str]


def _integrate(
    unit: cryo.CryoUnit, events: tuple[cryo.CryoEvent, ...], day: datetime.date
) -> _Account:
    """Step the vial level down through dated events, integrating as we go.

    The level before each event is kept beside it, so an inventory
    can be compared with the count the register held that day and
    a thaw can be told from the thaw that emptied the unit.
    """
    consumed = sum(event.vials_used for event in events)
    level = unit.vials + consumed
    initial = level
    cursor = unit.stored_date
    vial_days = 0
    levels: list[int] = []
    for event in events:
        vial_days += level * max(0, (event.event_date - cursor).days)
        cursor = max(cursor, event.event_date)
        levels.append(level)
        level -= event.vials_used
    gap = 0
    if unit.status == "stored":
        vial_days += level * max(0, (day - cursor).days)
    elif unit.status in _STRANDED_STATUSES:
        gap = level * max(0, (day - cursor).days)
    return _Account(unit, events, tuple(levels), initial, consumed, vial_days, gap)


def _read_book(store: Store, today: datetime.date | None) -> _TankBook:
    """Units, their events, and accession numbers in one pass."""
    day = validation.resolve_today(today)
    events_by_unit: dict[int, list[cryo.CryoEvent]] = {}
    for event in cryo.list_events(store, limit=_READ_LIMIT):
        events_by_unit.setdefault(event.unit_id, []).append(event)
    accounts = []
    for unit in cryo.list_units(store, limit=_READ_LIMIT):
        own = tuple(
            sorted(
                events_by_unit.get(unit.id, []),
                key=lambda event: (event.event_date, event.id),
            )
        )
        accounts.append(_integrate(unit, own, day))
    numbers = {
        accession.id: accession.number
        for accession in accessions.list_accessions(store, limit=_READ_LIMIT)
    }
    return _TankBook(day, tuple(accounts), numbers)


def _charge(quantity: float, tariff: Tariff) -> int | None:
    """A measured quantity priced into whole cents, or unpriced."""
    if tariff is None:
        return None
    return validation.priced_cents(quantity, tariff)


def _flat(count: int, tariff: Tariff) -> int | None:
    """A per-unit, per-event, or per-vial leg, or unpriced."""
    return None if tariff is None else count * tariff


def _owing_years(vial_days: int, tariff: Tariff) -> float:
    """Vial-years left unvalued because no carrying tariff was stated."""
    return round(vial_days / _DAYS_IN_YEAR, 4) if tariff is None else 0.0


def _owing_count(count: int, tariff: Tariff) -> int:
    return count if tariff is None else 0


def _years(vial_days: int) -> float:
    return round(vial_days / _DAYS_IN_YEAR, 4)


def _per(cents: int | None, quantity: float) -> float | None:
    """Cents per unit of quantity; None unpriced or over no quantity."""
    return validation.unit_rate(None if cents is None else float(cents), quantity)


def _order(rows: list[dict[str, object]], money: str, label: str) -> list[dict[str, object]]:
    """Priced rows richest first; unpriced rows trail in label order."""

    def rank(row: dict[str, object]) -> tuple[bool, int, str]:
        cents = row[money]
        return (cents is None, -int(str(cents)) if cents is not None else 0, str(row[label]))

    return sorted(rows, key=rank)


def _tally(accounts: typing.Iterable[_Account], status: str) -> int:
    return sum(1 for account in accounts if account.unit.status == status)


def _distinct(accounts: typing.Iterable[_Account], field: str) -> int:
    return len({str(getattr(account.unit, field)) for account in accounts})


def _events_of(account: _Account, kind: str) -> list[cryo.CryoEvent]:
    return [event for event in account.events if event.kind == kind]


def _column(rows: list[dict[str, object]], key: str, priced: bool) -> int | None:
    """One money column totalled, ``None`` while its tariff is absent."""
    if not priced:
        return None
    return sum(int(str(row[key])) for row in rows if row[key] is not None)


def _counted(rows: list[dict[str, object]], key: str) -> int:
    return sum(int(str(row[key])) for row in rows)


def _stored_span(accounts: list[_Account]) -> tuple[str | None, str | None]:
    """Earliest and latest deposit dates, both None over no units."""
    if not accounts:
        return None, None
    dates = [account.unit.stored_date for account in accounts]
    return min(dates).isoformat(), max(dates).isoformat()


def vessel_thermal_ledger(
    store: Store,
    *,
    today: datetime.date | None = None,
    vessel_cents_per_vial_year: Tariff = None,
    vessel_intake_cents_per_unit: Tariff = None,
) -> list[dict[str, object]]:
    """Each vessel as a thermal account: deposits, balance, carrying.

    Carrying prices the evidenced vial-days integral at the
    vial-year tariff; intake prices every unit ever deposited in
    the vessel.  A transfer records no destination, so history
    sits with today's vessel and transfer events are counted as
    the caveat.  No capacity or nitrogen quantity is recorded, so
    no utilisation or litre leg is stated.  Richest ledger first.
    """
    year_tariff = validation.tariff("vessel_cents_per_vial_year", vessel_cents_per_vial_year)
    intake_tariff = validation.tariff("vessel_intake_cents_per_unit", vessel_intake_cents_per_unit)
    book = _read_book(store, today)
    by_vessel: dict[str, list[_Account]] = {}
    for account in book.accounts:
        by_vessel.setdefault(account.unit.vessel, []).append(account)
    rows: list[dict[str, object]] = []
    for vessel, own in by_vessel.items():
        vial_days = sum(account.vial_days for account in own)
        thermal = _charge(vial_days / _DAYS_IN_YEAR, year_tariff)
        intake = _flat(len(own), intake_tariff)
        stored = [account for account in own if account.unit.status == "stored"]
        event_dates = [event.event_date for account in own for event in account.events]
        rows.append(
            {
                "vessel": vessel,
                "units_on_record": len(own),
                "stored_units": len(stored),
                "thawed_units": _tally(own, "thawed"),
                "discarded_units": _tally(own, "discarded"),
                "lost_units": _tally(own, "lost"),
                "accessions_represented": len({a.unit.accession_id for a in own}),
                "material_types_represented": _distinct(own, "material_type"),
                "protocols_represented": _distinct(own, "protocol"),
                "initial_vials": sum(account.initial_vials for account in own),
                "stored_vials": sum(account.unit.vials for account in stored),
                "consumed_vials": sum(account.consumed_vials for account in own),
                "stranded_vials": sum(account.stranded_vials for account in own),
                "evidenced_vial_days": vial_days,
                "evidenced_vial_years": _years(vial_days),
                "closure_gap_vial_days": sum(a.closure_gap_vial_days for a in own),
                "open_ended_units": _tally(own, "discarded") + _tally(own, "lost"),
                "thermal_cents": thermal,
                "unpriced_vial_years": _owing_years(vial_days, year_tariff),
                "intake_cents": intake,
                "unpriced_intake_units": _owing_count(len(own), intake_tariff),
                "ledger_total_cents": validation.sum_legs([thermal, intake]),
                "thermal_cents_per_stored_vial": _per(
                    thermal, float(sum(a.unit.vials for a in stored))
                ),
                "mean_vial_days_per_unit": validation.mean_or_none(
                    [float(a.vial_days) for a in own]
                ),
                "median_vial_days_per_unit": validation.median_or_none(
                    [float(a.vial_days) for a in own]
                ),
                "positioned_stored_units": sum(1 for a in stored if a.unit.position),
                "unpositioned_stored_units": sum(1 for a in stored if not a.unit.position),
                "transfer_events": sum(len(_events_of(a, "transfer")) for a in own),
                "earliest_stored_date": min(a.unit.stored_date for a in own).isoformat(),
                "latest_event_date": max(event_dates).isoformat() if event_dates else None,
                "as_of": book.day.isoformat(),
            }
        )
    return _order(rows, "ledger_total_cents", "vessel")


def material_preparation_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    preparation_cents_per_initial_vial: Tariff = None,
    preparation_cents_per_propagule: Tariff = None,
) -> list[dict[str, object]]:
    """What putting each material into the cold cost to prepare.

    Every declared material is named, empties included.  The vial
    leg prices initial vials -- today's count plus every vial an
    event consumed -- because preparation was paid for what went
    in, not for what survives.  The propagule leg prices only
    units whose vial density is stated, at that density held
    constant; initial vials without a stated density are named
    uncounted, never estimated.  No preparation date or reagent
    quantity is recorded, so both legs price counts, not spend.
    """
    vial_tariff = validation.tariff(
        "preparation_cents_per_initial_vial", preparation_cents_per_initial_vial
    )
    propagule_tariff = validation.tariff(
        "preparation_cents_per_propagule", preparation_cents_per_propagule
    )
    book = _read_book(store, today)
    rows: list[dict[str, object]] = []
    for material in declarations.CRYO_MATERIAL_TYPES:
        own = [a for a in book.accounts if a.unit.material_type == material]
        initial = sum(account.initial_vials for account in own)
        known = [account.known_propagules for account in own]
        known_propagules = sum(value for value in known if value is not None)
        uncounted_vials = sum(
            account.initial_vials for account in own if account.known_propagules is None
        )
        vial_cents = _flat(initial, vial_tariff)
        propagule_cents = _flat(known_propagules, propagule_tariff)
        total = validation.sum_legs([vial_cents, propagule_cents])
        densities = [
            float(a.unit.propagules_per_vial) for a in own if a.unit.propagules_per_vial is not None
        ]
        deposited = _stored_span(own)
        rows.append(
            {
                "material_type": material,
                "units_on_record": len(own),
                "stored_units": _tally(own, "stored"),
                "protocols_represented": _distinct(own, "protocol"),
                "vessels_represented": _distinct(own, "vessel"),
                "initial_vials": initial,
                "stored_vials": sum(a.unit.vials for a in own if a.unit.status == "stored"),
                "consumed_vials": sum(account.consumed_vials for account in own),
                "known_initial_propagules": known_propagules,
                "units_without_propagule_count": sum(1 for value in known if value is None),
                "initial_vials_without_propagule_count": uncounted_vials,
                "vial_preparation_cents": vial_cents,
                "unpriced_initial_vials": _owing_count(initial, vial_tariff),
                "propagule_preparation_cents": propagule_cents,
                "unpriced_known_propagules": _owing_count(known_propagules, propagule_tariff),
                "preparation_total_cents": total,
                "preparation_cents_per_initial_vial": _per(total, float(initial)),
                "mean_initial_vials_per_unit": validation.mean_or_none(
                    [float(a.initial_vials) for a in own]
                ),
                "median_initial_vials_per_unit": validation.median_or_none(
                    [float(a.initial_vials) for a in own]
                ),
                "mean_propagules_per_vial": validation.mean_or_none(densities),
                "earliest_stored_date": deposited[0],
                "latest_stored_date": deposited[1],
            }
        )
    return _order(rows, "preparation_total_cents", "material_type")


def viability_check_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    viability_cents_per_check: Tariff = None,
    viability_cents_per_vial_consumed: Tariff = None,
) -> list[dict[str, object]]:
    """Checking that the cold kept its promise, per material.

    The sunk legs price checks on record and the vials they
    consumed -- a check is bench labour plus material destroyed
    to prove the rest lives.  The forward leg prices stored units
    whose next check is already overdue at the same per-check
    tariff, stated apart from the sunk total because it is work
    still to buy; how many vials that check will consume is not
    recorded in advance, so no forward vial leg is invented.
    Viability readings are summarised, never priced per point.
    """
    check_tariff = validation.tariff("viability_cents_per_check", viability_cents_per_check)
    vial_tariff = validation.tariff(
        "viability_cents_per_vial_consumed", viability_cents_per_vial_consumed
    )
    book = _read_book(store, today)
    rows: list[dict[str, object]] = []
    for material in declarations.CRYO_MATERIAL_TYPES:
        own = [a for a in book.accounts if a.unit.material_type == material]
        checks = [event for account in own for event in _events_of(account, "viability_check")]
        check_vials = sum(event.vials_used for event in checks)
        readings = [
            event.viability_percent for event in checks if event.viability_percent is not None
        ]
        latest_readings = []
        gaps: list[float] = []
        for account in own:
            own_checks = _events_of(account, "viability_check")
            if own_checks and own_checks[-1].viability_percent is not None:
                latest_readings.append(own_checks[-1].viability_percent)
            cursor = account.unit.stored_date
            for event in own_checks:
                gaps.append(float((event.event_date - cursor).days))
                cursor = event.event_date
        stored = [account for account in own if account.unit.status == "stored"]
        overdue = [
            a for a in stored if a.unit.next_check_date and a.unit.next_check_date < book.day
        ]
        due_gaps = [
            float((a.unit.next_check_date - book.day).days)
            for a in stored
            if a.unit.next_check_date is not None
        ]
        check_cents = _flat(len(checks), check_tariff)
        vial_cents = _flat(check_vials, vial_tariff)
        sunk = validation.sum_legs([check_cents, vial_cents])
        rows.append(
            {
                "material_type": material,
                "units_on_record": len(own),
                "stored_units": len(stored),
                "checks_on_record": len(checks),
                "units_checked": sum(1 for a in own if _events_of(a, "viability_check")),
                "vials_consumed_by_checks": check_vials,
                "check_cents": check_cents,
                "unpriced_checks": _owing_count(len(checks), check_tariff),
                "check_vial_cents": vial_cents,
                "unpriced_check_vials": _owing_count(check_vials, vial_tariff),
                "sunk_check_total_cents": sunk,
                "sunk_cents_per_check": _per(sunk, float(len(checks))),
                "mean_viability_percent": validation.mean_or_none(readings),
                "median_viability_percent": validation.median_or_none(readings),
                "lowest_viability_percent": min(readings) if readings else None,
                "mean_latest_viability_percent": validation.mean_or_none(latest_readings),
                "mean_days_between_checks": validation.mean_or_none(gaps),
                "median_days_between_checks": validation.median_or_none(gaps),
                "overdue_check_units": len(overdue),
                "forward_overdue_check_cents": _flat(len(overdue), check_tariff),
                "unpriced_overdue_checks": _owing_count(len(overdue), check_tariff),
                "stored_units_without_check_date": sum(
                    1 for a in stored if a.unit.next_check_date is None
                ),
                "mean_days_to_next_check": validation.mean_or_none(due_gaps),
                "soonest_next_check_date": (
                    min(
                        a.unit.next_check_date for a in stored if a.unit.next_check_date is not None
                    ).isoformat()
                    if due_gaps
                    else None
                ),
            }
        )
    return _order(rows, "sunk_check_total_cents", "material_type")


def thaw_withdrawal_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    thaw_cents_per_event: Tariff = None,
    thaw_cents_per_vial: Tariff = None,
) -> list[dict[str, object]]:
    """Withdrawals from the cold, per accession that has thawed.

    Only accessions with a thaw on record appear.  Handling prices
    each thaw event and the vial leg prices what came out; vials
    spent on viability checks are named beside the row so the
    withdrawal share is not flattered.  No recovery outcome is
    recorded, so the leg prices vials thawed, never plants
    regrown.  A unit emptied by a thaw is told from one emptied
    by a check through the level standing before each event.
    """
    event_tariff = validation.tariff("thaw_cents_per_event", thaw_cents_per_event)
    vial_tariff = validation.tariff("thaw_cents_per_vial", thaw_cents_per_vial)
    book = _read_book(store, today)
    by_accession: dict[int, list[_Account]] = {}
    for account in book.accounts:
        by_accession.setdefault(account.unit.accession_id, []).append(account)
    rows: list[dict[str, object]] = []
    for accession_id, own in by_accession.items():
        thaws = [event for account in own for event in _events_of(account, "thaw")]
        if not thaws:
            continue
        thawed_vials = sum(event.vials_used for event in thaws)
        initial = sum(account.initial_vials for account in own)
        emptied = sum(
            1
            for account in own
            for event, level in zip(account.events, account.level_before, strict=True)
            if event.kind == "thaw" and level - event.vials_used == 0
        )
        event_cents = _flat(len(thaws), event_tariff)
        vial_cents = _flat(thawed_vials, vial_tariff)
        total = validation.sum_legs([event_cents, vial_cents])
        rows.append(
            {
                "accession_id": accession_id,
                "accession_number": book.accession_number.get(accession_id, ""),
                "units_on_record": len(own),
                "stored_units": _tally(own, "stored"),
                "units_emptied_by_thaw": emptied,
                "thaw_events": len(thaws),
                "vials_thawed": thawed_vials,
                "vials_spent_on_checks": sum(
                    event.vials_used
                    for account in own
                    for event in _events_of(account, "viability_check")
                ),
                "initial_vials": initial,
                "stored_vials_remaining": sum(
                    a.unit.vials for a in own if a.unit.status == "stored"
                ),
                "thaw_share_percent": validation.percent(float(thawed_vials), float(initial)),
                "thaw_event_cents": event_cents,
                "unpriced_thaw_events": _owing_count(len(thaws), event_tariff),
                "thaw_vial_cents": vial_cents,
                "unpriced_thawed_vials": _owing_count(thawed_vials, vial_tariff),
                "thaw_total_cents": total,
                "thaw_cents_per_thawed_vial": _per(total, float(thawed_vials)),
                "mean_vials_per_thaw": validation.mean_or_none(
                    [float(event.vials_used) for event in thaws]
                ),
                "median_vials_per_thaw": validation.median_or_none(
                    [float(event.vials_used) for event in thaws]
                ),
                "performers_represented": len({event.performed_by for event in thaws}),
                "first_thaw_date": min(event.event_date for event in thaws).isoformat(),
                "latest_thaw_date": max(event.event_date for event in thaws).isoformat(),
            }
        )
    return _order(rows, "thaw_total_cents", "accession_number")


def audit_transfer_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    audit_cents_per_inventory: Tariff = None,
    audit_cents_per_transfer: Tariff = None,
) -> list[dict[str, object]]:
    """Opening the tank to count or move, per pair of hands.

    Only performers with an inventory or a transfer appear; the
    blank performer is kept as its own row because unnamed work
    is still work.  An inventory's variance is measured against
    the level the register held on that day, rebuilt from the
    event steps, not against today's count.  Variance vials are
    named, never priced and never silently adjusted: the record
    keeps its count until a human decides.  A transfer states no
    destination, so the leg prices the move, not a route.
    """
    inventory_tariff = validation.tariff("audit_cents_per_inventory", audit_cents_per_inventory)
    transfer_tariff = validation.tariff("audit_cents_per_transfer", audit_cents_per_transfer)
    book = _read_book(store, today)
    hands: dict[str, list[tuple[_Account, cryo.CryoEvent, int]]] = {}
    for account in book.accounts:
        for event, level in zip(account.events, account.level_before, strict=True):
            if event.kind in ("inventory", "transfer"):
                hands.setdefault(event.performed_by, []).append((account, event, level))
    rows: list[dict[str, object]] = []
    for performer, entries in hands.items():
        inventories = [entry for entry in entries if entry[1].kind == "inventory"]
        transfers = [entry for entry in entries if entry[1].kind == "transfer"]
        variances = [
            (entry[1].counted_vials or 0) - entry[2]
            for entry in inventories
            if entry[1].counted_vials is not None
        ]
        mismatches = sum(1 for variance in variances if variance != 0)
        inventory_cents = _flat(len(inventories), inventory_tariff)
        transfer_cents = _flat(len(transfers), transfer_tariff)
        total = validation.sum_legs([inventory_cents, transfer_cents])
        event_dates = [entry[1].event_date for entry in entries]
        rows.append(
            {
                "performed_by": performer,
                "inventory_events": len(inventories),
                "transfer_events": len(transfers),
                "units_touched": len({entry[0].unit.id for entry in entries}),
                "vessels_touched": len({entry[0].unit.vessel for entry in entries}),
                "counted_vials": sum(entry[1].counted_vials or 0 for entry in inventories),
                "net_variance_vials": sum(variances),
                "absolute_variance_vials": sum(abs(variance) for variance in variances),
                "mismatch_events": mismatches,
                "exact_match_events": len(variances) - mismatches,
                "mismatch_share_percent": validation.percent(
                    float(mismatches), float(len(variances))
                ),
                "inventory_cents": inventory_cents,
                "unpriced_inventories": _owing_count(len(inventories), inventory_tariff),
                "transfer_cents": transfer_cents,
                "unpriced_transfers": _owing_count(len(transfers), transfer_tariff),
                "audit_total_cents": total,
                "audit_cents_per_event": _per(total, float(len(entries))),
                "mean_absolute_variance_vials": validation.mean_or_none(
                    [float(abs(variance)) for variance in variances]
                ),
                "median_absolute_variance_vials": validation.median_or_none(
                    [float(abs(variance)) for variance in variances]
                ),
                "first_event_date": min(event_dates).isoformat(),
                "latest_event_date": max(event_dates).isoformat(),
            }
        )
    return _order(rows, "audit_total_cents", "performed_by")


def closure_writeoff_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    closure_replacement_cents_per_stranded_vial: Tariff = None,
    closure_handling_cents_per_unit: Tariff = None,
) -> list[dict[str, object]]:
    """Units that left the cold for good, by how they left.

    Thawed, discarded, and lost rows always appear.  Replacement
    prices stranded vials -- material still on the record of a
    discarded or lost unit; a thawed-out unit strands nothing,
    its vials were withdrawn on purpose.  Handling prices each
    closed unit.  No closure date or reason field is recorded
    (the reason lives in the audit trail), so age is stated at
    census as a ceiling and the unmeasured thermal tail is named
    as closure-gap vial-days, never priced.
    """
    replacement_tariff = validation.tariff(
        "closure_replacement_cents_per_stranded_vial",
        closure_replacement_cents_per_stranded_vial,
    )
    handling_tariff = validation.tariff(
        "closure_handling_cents_per_unit", closure_handling_cents_per_unit
    )
    book = _read_book(store, today)
    rows: list[dict[str, object]] = []
    for status in _CLOSED_STATUSES:
        own = [account for account in book.accounts if account.unit.status == status]
        stranded = sum(account.stranded_vials for account in own)
        known_stranded = sum(
            account.stranded_vials * (account.unit.propagules_per_vial or 0)
            for account in own
            if account.unit.propagules_per_vial is not None
        )
        replacement = _flat(stranded, replacement_tariff)
        handling = _flat(len(own), handling_tariff)
        total = validation.sum_legs([replacement, handling])
        ages = [float((book.day - account.unit.stored_date).days) for account in own]
        carried = [float(account.vial_days) for account in own]
        closed_span = _stored_span(own)
        rows.append(
            {
                "status": status,
                "units": len(own),
                "accessions_represented": len({a.unit.accession_id for a in own}),
                "vessels_represented": _distinct(own, "vessel"),
                "initial_vials": sum(account.initial_vials for account in own),
                "consumed_vials": sum(account.consumed_vials for account in own),
                "stranded_vials": stranded,
                "known_stranded_propagules": known_stranded,
                "stranded_vials_without_propagule_count": sum(
                    account.stranded_vials
                    for account in own
                    if account.unit.propagules_per_vial is None
                ),
                "evidenced_vial_days": sum(account.vial_days for account in own),
                "closure_gap_vial_days": sum(a.closure_gap_vial_days for a in own),
                "replacement_cents": replacement,
                "unpriced_stranded_vials": _owing_count(stranded, replacement_tariff),
                "handling_cents": handling,
                "unpriced_closed_units": _owing_count(len(own), handling_tariff),
                "closure_total_cents": total,
                "closure_cents_per_unit": _per(total, float(len(own))),
                "mean_age_days_at_census": validation.mean_or_none(ages),
                "median_age_days_at_census": validation.median_or_none(ages),
                "mean_vial_days_per_unit": validation.mean_or_none(carried),
                "median_vial_days_per_unit": validation.median_or_none(carried),
                "earliest_stored_date": closed_span[0],
                "latest_stored_date": closed_span[1],
            }
        )
    return _order(rows, "closure_total_cents", "status")


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    overview_cents_per_vial_year: Tariff = None,
    overview_preparation_cents_per_initial_vial: Tariff = None,
    overview_viability_cents_per_check: Tariff = None,
    overview_thaw_cents_per_vial: Tariff = None,
    overview_audit_cents_per_inventory: Tariff = None,
    overview_replacement_cents_per_stranded_vial: Tariff = None,
) -> dict[str, object]:
    """The cold chain's money on one page, legs kept apart.

    Totals are composed from the vessel, material, viability,
    thaw, audit, and closure reports at the same main tariffs, so
    the overview cannot disagree with the detail.  No grand total
    is offered: carrying, preparing, checking, thawing, auditing,
    and replacing price the same vials at different moments of
    their cold life, and adding them would bill one vial several
    times for being one vial.
    """
    year_tariff = validation.tariff("overview_cents_per_vial_year", overview_cents_per_vial_year)
    preparation_tariff = validation.tariff(
        "overview_preparation_cents_per_initial_vial",
        overview_preparation_cents_per_initial_vial,
    )
    check_tariff = validation.tariff(
        "overview_viability_cents_per_check", overview_viability_cents_per_check
    )
    thaw_tariff = validation.tariff("overview_thaw_cents_per_vial", overview_thaw_cents_per_vial)
    audit_tariff = validation.tariff(
        "overview_audit_cents_per_inventory", overview_audit_cents_per_inventory
    )
    replacement_tariff = validation.tariff(
        "overview_replacement_cents_per_stranded_vial",
        overview_replacement_cents_per_stranded_vial,
    )
    book = _read_book(store, today)
    vessel_rows = vessel_thermal_ledger(
        store, today=book.day, vessel_cents_per_vial_year=year_tariff
    )
    material_rows = material_preparation_cost(
        store,
        today=book.day,
        preparation_cents_per_initial_vial=preparation_tariff,
    )
    viability_rows = viability_check_cost(
        store, today=book.day, viability_cents_per_check=check_tariff
    )
    thaw_rows = thaw_withdrawal_cost(store, today=book.day, thaw_cents_per_vial=thaw_tariff)
    audit_rows = audit_transfer_cost(store, today=book.day, audit_cents_per_inventory=audit_tariff)
    closure_rows = closure_writeoff_cost(
        store,
        today=book.day,
        closure_replacement_cents_per_stranded_vial=replacement_tariff,
    )
    vial_days = _counted(vessel_rows, "evidenced_vial_days")
    unpriced: list[dict[str, object]] = []
    if year_tariff is None:
        unpriced.append({"leg": "thermal_carrying", "unpriced_vial_years": _years(vial_days)})
    if preparation_tariff is None:
        unpriced.append(
            {
                "leg": "preparation",
                "unpriced_initial_vials": _counted(material_rows, "unpriced_initial_vials"),
            }
        )
    if check_tariff is None:
        unpriced.append(
            {
                "leg": "viability_checks",
                "unpriced_checks": _counted(viability_rows, "checks_on_record"),
            }
        )
    if thaw_tariff is None:
        unpriced.append(
            {
                "leg": "thaw_withdrawals",
                "unpriced_thawed_vials": _counted(thaw_rows, "vials_thawed"),
            }
        )
    if audit_tariff is None:
        unpriced.append(
            {
                "leg": "inventory_audits",
                "unpriced_inventories": _counted(audit_rows, "inventory_events"),
            }
        )
    if replacement_tariff is None:
        unpriced.append(
            {
                "leg": "stranded_replacement",
                "unpriced_stranded_vials": _counted(closure_rows, "stranded_vials"),
            }
        )
    stored = [account for account in book.accounts if account.unit.status == "stored"]
    return {
        "as_of": book.day.isoformat(),
        "units_on_record": len(book.accounts),
        "stored_units": len(stored),
        "thawed_units": _tally(book.accounts, "thawed"),
        "discarded_units": _tally(book.accounts, "discarded"),
        "lost_units": _tally(book.accounts, "lost"),
        "vessels": len(vessel_rows),
        "accessions_represented": len({a.unit.accession_id for a in book.accounts}),
        "initial_vials": _counted(material_rows, "initial_vials"),
        "stored_vials": sum(account.unit.vials for account in stored),
        "consumed_vials": sum(account.consumed_vials for account in book.accounts),
        "stranded_vials": _counted(closure_rows, "stranded_vials"),
        "evidenced_vial_days": vial_days,
        "evidenced_vial_years": _years(vial_days),
        "closure_gap_vial_days": _counted(vessel_rows, "closure_gap_vial_days"),
        "checks_on_record": _counted(viability_rows, "checks_on_record"),
        "overdue_check_units": _counted(viability_rows, "overdue_check_units"),
        "vials_thawed": _counted(thaw_rows, "vials_thawed"),
        "inventory_events": _counted(audit_rows, "inventory_events"),
        "transfer_events": _counted(audit_rows, "transfer_events"),
        "thermal_carrying_cents": _column(vessel_rows, "thermal_cents", year_tariff is not None),
        "preparation_cents": _column(
            material_rows, "vial_preparation_cents", preparation_tariff is not None
        ),
        "viability_check_cents": _column(viability_rows, "check_cents", check_tariff is not None),
        "thaw_withdrawal_cents": _column(thaw_rows, "thaw_vial_cents", thaw_tariff is not None),
        "inventory_audit_cents": _column(audit_rows, "inventory_cents", audit_tariff is not None),
        "stranded_replacement_cents": _column(
            closure_rows, "replacement_cents", replacement_tariff is not None
        ),
        "unpriced_legs": unpriced,
        "mean_stored_age_days": validation.mean_or_none(
            [float((book.day - account.unit.stored_date).days) for account in stored]
        ),
        "median_stored_age_days": validation.median_or_none(
            [float((book.day - account.unit.stored_date).days) for account in stored]
        ),
        "mean_vial_days_per_unit": validation.mean_or_none(
            [float(account.vial_days) for account in book.accounts]
        ),
        "median_vial_days_per_unit": validation.median_or_none(
            [float(account.vial_days) for account in book.accounts]
        ),
        "additivity_note": (
            "thermal carrying, preparation, viability checking, thaw withdrawal, "
            "inventory auditing, and stranded replacement price the same vials "
            "at different moments of their cold life and must not be added "
            "together; vessel intake, propagule preparation, check vials, thaw "
            "handling, transfers, closure handling, and forward overdue checks "
            "are priced only in the detail reports"
        ),
    }


__all__ = [
    "Tariff",
    "audit_transfer_cost",
    "closure_writeoff_cost",
    "economics_overview",
    "material_preparation_cost",
    "thaw_withdrawal_cost",
    "vessel_thermal_ledger",
    "viability_check_cost",
]
