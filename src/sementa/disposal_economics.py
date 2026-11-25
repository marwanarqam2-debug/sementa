"""Disposal economics: what provable destruction costs to prove.

The disposal register is a proof trail, not a price list.  An order
knows why seed must end, by what method, who asked, who approved,
when it was scheduled and carried out, who watched, and which
certificate closed the file; its manifest lines know which lots
contributed and how many seeds each claimed.  Neither record knows
what an incinerator slot charges, what a witness's afternoon is
worth, or what a thousand condemned seeds were worth on the shelf.
Every money leg is therefore a caller tariff in integer cents, and
an unstated tariff leaves its leg ``None`` with the unpriced
quantity named beside it -- never a silent zero.  A stated zero is
honoured as a price of nothing; a negative tariff refuses.

The organising idea is the witness chain.  Seed here is not merely
destroyed; it is destroyed *provably*, through gates no single pair
of hands controls: a requester states reason and method, a second
person approves against a date, a witness who is not the requester
watches, and a certificate reference closes the file.  Money
follows that chain: the method route prices the physical ending,
the reason the value written off, witness rows the watching, queue
rows condemned seed waiting at a gate, certificate rows proof
filed against proof owing, and spared rows paperwork sunk into
refusals and cancellations.  An order joins a leg only where the
register evidences that gate was crossed: destroyed means executed
or certified, witnessed means a witness is named, proven means a
certificate reference stands on the record.

Quantities are never summed across unlike units: orders, manifest
items, seeds, kilograms, held seed-days, and unproven seed-days
stay separate, and only cents -- each priced by its own tariff --
are added, within one leg family.  The overview states the legs
side by side and refuses a grand total: route, write-off, witness,
wait, proof, and sparing price the same seed at different gates.

Register gaps are stated, not papered over.  No contractor
invoice, fuel, autoclave cycle, burial plot, reagent volume, or
composting duration is recorded, so the route prices destroyed
orders plus kilograms thousand-seed weights evidence; seed on lots
without a stated weight is named unweighed, never estimated.  No
approval or certification date is recorded, so waits measure from
the request stamp, scheduled date, and executed date alone.  No
seed price or shelf rent is recorded, so write-off and holding
price counts and seed-days.  Execution does not decrement lot
quantities, so present lot quantity is never a remainder.  A rate
over zero quantity is ``None``, never zero.
"""

import datetime
import typing

from sementa import declarations, disposal, lots, validation
from sementa.store import Store

Tariff = int | None

_READ_LIMIT = 10000
_DESTROYED = declarations.DESTRUCTION_DESTROYED_STATUSES
_SPARED = ("rejected", "cancelled")


class _Case(typing.NamedTuple):
    """One order with its manifest gathered beside it."""

    order: disposal.DestructionOrder
    items: tuple[disposal.DestructionItem, ...]

    @property
    def seeds(self) -> int:
        return sum(item.quantity_seeds for item in self.items)

    @property
    def destroyed(self) -> bool:
        return self.order.status in _DESTROYED

    @property
    def proven(self) -> bool:
        return self.order.status == "certified" and bool(self.order.certificate_reference)


class _Register(typing.NamedTuple):
    """Every case read once, the census day, and lots by id."""

    day: datetime.date
    cases: tuple[_Case, ...]
    lot_by_id: dict[int, lots.SeedLot]


def _read_register(store: Store, today: datetime.date | None) -> _Register:
    """Orders, manifest lines, and lots in one pass each."""
    day = validation.resolve_today(today)
    lines: dict[int, list[disposal.DestructionItem]] = {}
    for item in disposal.list_items(store, limit=_READ_LIMIT):
        lines.setdefault(item.order_id, []).append(item)
    cases = tuple(
        _Case(order, tuple(lines.get(order.id, ())))
        for order in disposal.list_orders(store, limit=_READ_LIMIT)
    )
    lot_by_id = {lot.id: lot for lot in lots.list_lots(store, limit=_READ_LIMIT)}
    return _Register(day, cases, lot_by_id)


def _flat(count: int, tariff: Tariff) -> int | None:
    """A per-order, per-item, or per-certificate leg, or unpriced."""
    return None if tariff is None else count * tariff


def _per_thousand(seeds: int, tariff: Tariff) -> int | None:
    """Seeds priced by the thousand, halves rounded up, or unpriced."""
    if tariff is None:
        return None
    return validation.priced_cents(seeds / 1000.0, tariff)


def _owing(count: int, tariff: Tariff) -> int:
    """Quantity left unvalued because its tariff was not stated."""
    return count if tariff is None else 0


def _rate(cents: int | None, quantity: float) -> float | None:
    """Cents per unit of quantity; None unpriced or over nothing."""
    return validation.unit_rate(None if cents is None else float(cents), quantity)


def _ranked(rows: list[dict[str, object]], money: str, label: str) -> list[dict[str, object]]:
    """Priced rows richest first; unpriced rows trail by label."""

    def key(row: dict[str, object]) -> tuple[bool, int, str]:
        cents = row[money]
        return (
            cents is None,
            -int(str(cents)) if cents is not None else 0,
            str(row[label]),
        )

    return sorted(rows, key=key)


def _status_tally(cases: typing.Iterable[_Case], status: str) -> int:
    return sum(1 for case in cases if case.order.status == status)


def _kilograms(register: _Register, cases: list[_Case]) -> tuple[float, int]:
    """Evidenced kilograms destroyed, and seeds lacking a weight.

    A manifest line weighs only where its lot states a
    thousand-seed weight; the rest is counted in seeds and left
    unweighed, because a borrowed weight would invent the very
    quantity the route tariff then prices.
    """
    grams = 0.0
    unweighed = 0
    for case in cases:
        for item in case.items:
            lot = register.lot_by_id.get(item.lot_id)
            weight = None if lot is None else lot.thousand_seed_weight_g
            if weight is None:
                unweighed += item.quantity_seeds
            else:
                grams += item.quantity_seeds * weight / 1000.0
    return grams / 1000.0, unweighed


def _accessions(register: _Register, cases: list[_Case]) -> int:
    """Distinct accessions behind the manifest lines of these cases."""
    found = {
        register.lot_by_id[item.lot_id].accession_id
        for case in cases
        for item in case.items
        if item.lot_id in register.lot_by_id
    }
    return len(found)


def _executed_span(cases: list[_Case]) -> tuple[str | None, str | None]:
    """Earliest and latest execution dates, both None over none."""
    dates = [c.order.executed_date for c in cases if c.order.executed_date is not None]
    if not dates:
        return None, None
    return min(dates).isoformat(), max(dates).isoformat()


def method_route_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    method_cents_per_destroyed_order: Tariff = None,
    method_cents_per_kilogram_destroyed: Tariff = None,
) -> list[dict[str, object]]:
    """The physical ending priced by route, every method named.

    Every method keeps a row even at zero.  The order leg prices
    destructions actually carried out (executed or certified);
    the weight leg prices only the kilograms thousand-seed
    weights evidence, with seeds lacking a weight named beside
    the row rather than folded in at a guessed density.  No fuel,
    cycle, plot, or reagent quantity is recorded, so nothing
    finer than order and evidenced kilogram is claimed.  Orders
    still requested or approved are counted as route demand not
    yet bought, and refused or cancelled orders as demand the
    route never had to serve.
    """
    order_tariff = validation.tariff(
        "method_cents_per_destroyed_order", method_cents_per_destroyed_order
    )
    kilo_tariff = validation.tariff(
        "method_cents_per_kilogram_destroyed", method_cents_per_kilogram_destroyed
    )
    register = _read_register(store, today)
    all_destroyed_seeds = sum(case.seeds for case in register.cases if case.destroyed)
    rows: list[dict[str, object]] = []
    for method in declarations.DESTRUCTION_METHODS:
        mine = [case for case in register.cases if case.order.method == method]
        gone = [case for case in mine if case.destroyed]
        seeds_gone = sum(case.seeds for case in gone)
        kilograms, unweighed = _kilograms(register, gone)
        order_cents = _flat(len(gone), order_tariff)
        weight_cents = (
            None if kilo_tariff is None else validation.priced_cents(kilograms, kilo_tariff)
        )
        route_total = validation.sum_legs([order_cents, weight_cents])
        variances = [
            float(case.order.schedule_variance_days)
            for case in gone
            if case.order.schedule_variance_days is not None
        ]
        span = _executed_span(gone)
        rows.append(
            {
                "method": method,
                "orders_on_record": len(mine),
                "requested_orders": _status_tally(mine, "requested"),
                "approved_orders": _status_tally(mine, "approved"),
                "executed_orders": _status_tally(mine, "executed"),
                "certified_orders": _status_tally(mine, "certified"),
                "rejected_orders": _status_tally(mine, "rejected"),
                "cancelled_orders": _status_tally(mine, "cancelled"),
                "destroyed_orders": len(gone),
                "manifest_items_destroyed": sum(len(case.items) for case in gone),
                "seeds_destroyed": seeds_gone,
                "accessions_destroyed_from": _accessions(register, gone),
                "evidenced_kilograms_destroyed": round(kilograms, 4),
                "seeds_without_weight_evidence": unweighed,
                "share_of_seeds_destroyed_percent": validation.percent(
                    seeds_gone, all_destroyed_seeds
                ),
                "route_order_cents": order_cents,
                "unpriced_destroyed_orders": _owing(len(gone), order_tariff),
                "route_weight_cents": weight_cents,
                "unpriced_kilograms_destroyed": (
                    round(kilograms, 4) if kilo_tariff is None else 0.0
                ),
                "route_total_cents": route_total,
                "route_cents_per_destroyed_order": _rate(route_total, float(len(gone))),
                "route_cents_per_thousand_seeds_destroyed": _rate(route_total, seeds_gone / 1000.0),
                "mean_seeds_per_destroyed_order": validation.mean_or_none(
                    [float(case.seeds) for case in gone]
                ),
                "median_seeds_per_destroyed_order": validation.median_or_none(
                    [float(case.seeds) for case in gone]
                ),
                "mean_schedule_variance_days": validation.mean_or_none(variances),
                "late_executions": sum(1 for days in variances if days > 0),
                "earliest_executed_date": span[0],
                "latest_executed_date": span[1],
                "as_of": register.day.isoformat(),
            }
        )
    return _ranked(rows, "route_total_cents", "method")


def reason_writeoff_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    reason_cents_per_thousand_seeds_written_off: Tariff = None,
    reason_cents_per_destroyed_order: Tariff = None,
) -> list[dict[str, object]]:
    """Why seed left, priced as value written off per reason.

    Every declared reason keeps a row.  The seed leg prices
    destroyed seed by
    the thousand at the caller's write-off value -- the register
    records no seed price, so the value is stated by whoever asks
    -- and the order leg prices the handling each destroyed order
    took.  Seed on refused or cancelled orders under the same
    reason is named as spared, because a reason that mostly gets
    refused tells a different story from one that mostly burns.
    """
    seed_tariff = validation.tariff(
        "reason_cents_per_thousand_seeds_written_off",
        reason_cents_per_thousand_seeds_written_off,
    )
    handling_tariff = validation.tariff(
        "reason_cents_per_destroyed_order", reason_cents_per_destroyed_order
    )
    register = _read_register(store, today)
    destroyed_seeds = sum(case.seeds for case in register.cases if case.destroyed)
    rows: list[dict[str, object]] = []
    for reason in declarations.DESTRUCTION_REASONS:
        mine = [case for case in register.cases if case.order.reason == reason]
        gone = [case for case in mine if case.destroyed]
        spared = [case for case in mine if case.order.status in _SPARED]
        open_cases = [case for case in mine if not case.order.terminal]
        written_off = sum(case.seeds for case in gone)
        seed_cents = _per_thousand(written_off, seed_tariff)
        handling_cents = _flat(len(gone), handling_tariff)
        writeoff_total = validation.sum_legs([seed_cents, handling_cents])
        methods_used = sorted({case.order.method for case in gone})
        rows.append(
            {
                "reason": reason,
                "orders_on_record": len(mine),
                "destroyed_orders": len(gone),
                "certified_orders": _status_tally(mine, "certified"),
                "open_orders": len(open_cases),
                "spared_orders": len(spared),
                "seeds_written_off": written_off,
                "seeds_on_open_orders": sum(case.seeds for case in open_cases),
                "seeds_spared": sum(case.seeds for case in spared),
                "accessions_written_off_from": _accessions(register, gone),
                "methods_used": methods_used,
                "share_of_seeds_written_off_percent": validation.percent(
                    written_off, destroyed_seeds
                ),
                "writeoff_seed_cents": seed_cents,
                "unpriced_seeds_written_off": _owing(written_off, seed_tariff),
                "writeoff_handling_cents": handling_cents,
                "unpriced_destroyed_orders": _owing(len(gone), handling_tariff),
                "writeoff_total_cents": writeoff_total,
                "writeoff_cents_per_destroyed_order": _rate(writeoff_total, float(len(gone))),
                "mean_seeds_written_off_per_order": validation.mean_or_none(
                    [float(case.seeds) for case in gone]
                ),
                "median_seeds_written_off_per_order": validation.median_or_none(
                    [float(case.seeds) for case in gone]
                ),
                "distinct_requesters": len({case.order.requested_by for case in mine}),
                "distinct_witnesses": len(
                    {case.order.witness for case in gone if case.order.witness}
                ),
            }
        )
    return _ranked(rows, "writeoff_total_cents", "reason")


def witness_chain_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    witness_cents_per_order: Tariff = None,
    witness_cents_per_thousand_seeds: Tariff = None,
) -> list[dict[str, object]]:
    """The watching priced per witness, segregation kept visible.

    Only people named as witness on a destroyed order appear; the
    gate already refuses a witness who requested the destruction,
    and the row counts any such overlap anyway so legacy or
    imported records cannot hide it.  A witness who also approved
    is counted separately -- allowed by the gates, worth seeing
    where one pair of eyes both authorised and watched.  The legs
    price orders watched and seed watched by the thousand.
    Certified share states how much of what this witness saw has
    since been proven on paper; uncertified seed they watched is
    the proof still owing behind their name.  No witness hours
    are recorded, so attendance prices as counts, never time.
    """
    order_tariff = validation.tariff("witness_cents_per_order", witness_cents_per_order)
    seed_tariff = validation.tariff(
        "witness_cents_per_thousand_seeds", witness_cents_per_thousand_seeds
    )
    register = _read_register(store, today)
    by_witness: dict[str, list[_Case]] = {}
    for case in register.cases:
        if case.destroyed and case.order.witness:
            by_witness.setdefault(case.order.witness, []).append(case)
    rows: list[dict[str, object]] = []
    for witness, mine in by_witness.items():
        watched_seeds = sum(case.seeds for case in mine)
        proven = [case for case in mine if case.proven]
        order_cents = _flat(len(mine), order_tariff)
        seed_cents = _per_thousand(watched_seeds, seed_tariff)
        chain_total = validation.sum_legs([order_cents, seed_cents])
        span = _executed_span(mine)
        rows.append(
            {
                "witness": witness,
                "orders_witnessed": len(mine),
                "certified_orders_witnessed": len(proven),
                "uncertified_orders_witnessed": len(mine) - len(proven),
                "seeds_witnessed": watched_seeds,
                "seeds_proven": sum(case.seeds for case in proven),
                "seeds_unproven": watched_seeds - sum(case.seeds for case in proven),
                "certified_share_percent": validation.percent(len(proven), len(mine)),
                "distinct_requesters": len({case.order.requested_by for case in mine}),
                "distinct_approvers": len(
                    {case.order.approved_by for case in mine if case.order.approved_by}
                ),
                "also_approver_orders": sum(
                    1
                    for case in mine
                    if case.order.approved_by
                    and case.order.approved_by.casefold() == witness.casefold()
                ),
                "also_requester_orders": sum(
                    1 for case in mine if case.order.requested_by.casefold() == witness.casefold()
                ),
                "witness_order_cents": order_cents,
                "unpriced_orders_witnessed": _owing(len(mine), order_tariff),
                "witness_seed_cents": seed_cents,
                "unpriced_seeds_witnessed": _owing(watched_seeds, seed_tariff),
                "witness_total_cents": chain_total,
                "witness_cents_per_order_watched": _rate(chain_total, float(len(mine))),
                "mean_seeds_per_witnessed_order": validation.mean_or_none(
                    [float(case.seeds) for case in mine]
                ),
                "median_seeds_per_witnessed_order": validation.median_or_none(
                    [float(case.seeds) for case in mine]
                ),
                "earliest_witnessed_date": span[0],
                "latest_witnessed_date": span[1],
            }
        )
    return _ranked(rows, "witness_total_cents", "witness")


def queue_holding_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    holding_cents_per_thousand_seed_days: Tariff = None,
    holding_cents_per_open_order: Tariff = None,
) -> list[dict[str, object]]:
    """Condemned seed waiting at each gate, priced by the wait.

    Three rows always stand, one per open gate.  Approval and
    execution waits measure holding from the request stamp (plus
    the overdue slice past the scheduled date); the certificate
    gate measures unproven seed-days since execution, kept apart
    because that seed is gone.  Held seed-days and unproven
    seed-days are never summed into one quantity; the tariff
    prices whichever quantity its row evidences, named in
    ``priced_quantity_kind``, and the per-order leg prices the
    chasing each open file takes.  Stale counts use the register's
    own thresholds.  No approval or certification date exists to
    split the wait finer, so none is invented.
    """
    day_tariff = validation.tariff(
        "holding_cents_per_thousand_seed_days", holding_cents_per_thousand_seed_days
    )
    chase_tariff = validation.tariff("holding_cents_per_open_order", holding_cents_per_open_order)
    register = _read_register(store, today)
    day = register.day
    gates = (
        ("awaiting_approval", "requested", declarations.DISPOSAL_APPROVAL_STALE_DAYS),
        (
            "awaiting_execution",
            "approved",
            declarations.DISPOSAL_EXECUTION_WARNING_DAYS,
        ),
        (
            "awaiting_certificate",
            "executed",
            declarations.DISPOSAL_CERTIFICATE_STALE_DAYS,
        ),
    )
    rows: list[dict[str, object]] = []
    for gate, status, threshold in gates:
        mine = [case for case in register.cases if case.order.status == status]
        waits: list[float] = []
        held_seed_days = 0
        unproven_seed_days = 0
        overdue_seed_days = 0
        stale = 0
        empty_manifests = 0
        for case in mine:
            order = case.order
            if gate == "awaiting_certificate":
                anchor = order.executed_date or day
                waited = max(0, (day - anchor).days)
                unproven_seed_days += case.seeds * waited
            else:
                waited = max(0, (day - disposal.requested_on(order)).days)
                held_seed_days += case.seeds * waited
                if order.scheduled_date is not None and order.scheduled_date < day:
                    overdue_seed_days += case.seeds * (day - order.scheduled_date).days
            waits.append(float(waited))
            stale += 1 if waited > threshold else 0
            empty_manifests += 1 if not case.items else 0
        priced_days = unproven_seed_days if gate == "awaiting_certificate" else held_seed_days
        day_cents = _per_thousand(priced_days, day_tariff)
        chase_cents = _flat(len(mine), chase_tariff)
        holding_total = validation.sum_legs([day_cents, chase_cents])
        rows.append(
            {
                "gate": gate,
                "status": status,
                "open_orders": len(mine),
                "seeds_waiting": sum(case.seeds for case in mine),
                "held_seed_days": held_seed_days,
                "unproven_seed_days": unproven_seed_days,
                "overdue_seed_days": overdue_seed_days,
                "priced_quantity_kind": (
                    "unproven_seed_days" if gate == "awaiting_certificate" else "held_seed_days"
                ),
                "priced_seed_days": priced_days,
                "stale_orders": stale,
                "empty_manifest_orders": empty_manifests,
                "mean_wait_days": validation.mean_or_none(waits),
                "median_wait_days": validation.median_or_none(waits),
                "longest_wait_days": int(max(waits)) if waits else None,
                "holding_day_cents": day_cents,
                "unpriced_seed_days": _owing(priced_days, day_tariff),
                "holding_chase_cents": chase_cents,
                "unpriced_open_orders": _owing(len(mine), chase_tariff),
                "holding_total_cents": holding_total,
                "holding_cents_per_open_order": _rate(holding_total, float(len(mine))),
                "as_of": day.isoformat(),
            }
        )
    return rows


def certificate_proof_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    certificate_cents_per_order: Tariff = None,
    certificate_cents_per_thousand_seeds: Tariff = None,
) -> list[dict[str, object]]:
    """Proof filed against proof owing, two rows always standing.

    The certified row prices certificates on record and the seed
    they prove; the executed row prices the same legs forward --
    what closing the unproven files would cost at the same
    tariffs -- stated apart so sunk proof and owing proof never
    blend.  Distinct certificate references are counted, since
    one contractor certificate may close several orders and the
    register allows the reference to repeat.  Days since
    execution age the owing row; no certification date is
    recorded, so the filed row states no filing lag and the gap
    is named here rather than estimated.  Stale owing orders pass
    the register's certificate threshold.
    """
    order_tariff = validation.tariff("certificate_cents_per_order", certificate_cents_per_order)
    seed_tariff = validation.tariff(
        "certificate_cents_per_thousand_seeds", certificate_cents_per_thousand_seeds
    )
    register = _read_register(store, today)
    groups = (
        ("certified", [case for case in register.cases if case.proven]),
        (
            "executed_uncertified",
            [c for c in register.cases if c.order.status == "executed"],
        ),
    )
    destroyed_orders = sum(1 for case in register.cases if case.destroyed)
    rows: list[dict[str, object]] = []
    for label, mine in groups:
        seeds = sum(case.seeds for case in mine)
        order_cents = _flat(len(mine), order_tariff)
        seed_cents = _per_thousand(seeds, seed_tariff)
        proof_total = validation.sum_legs([order_cents, seed_cents])
        ages = [
            float(max(0, (register.day - case.order.executed_date).days))
            for case in mine
            if case.order.executed_date is not None
        ]
        references = {
            case.order.certificate_reference for case in mine if case.order.certificate_reference
        }
        rows.append(
            {
                "proof_state": label,
                "orders": len(mine),
                "seeds": seeds,
                "manifest_items": sum(len(case.items) for case in mine),
                "distinct_certificate_references": len(references),
                "share_of_destroyed_orders_percent": validation.percent(
                    len(mine), destroyed_orders
                ),
                "stale_orders": sum(
                    1
                    for age in ages
                    if label == "executed_uncertified"
                    and age > declarations.DISPOSAL_CERTIFICATE_STALE_DAYS
                ),
                "mean_days_since_execution": validation.mean_or_none(ages),
                "median_days_since_execution": validation.median_or_none(ages),
                "longest_days_since_execution": int(max(ages)) if ages else None,
                "proof_order_cents": order_cents,
                "unpriced_orders": _owing(len(mine), order_tariff),
                "proof_seed_cents": seed_cents,
                "unpriced_seeds": _owing(seeds, seed_tariff),
                "proof_total_cents": proof_total,
                "proof_cents_per_order": _rate(proof_total, float(len(mine))),
                "mean_seeds_per_order": validation.mean_or_none(
                    [float(case.seeds) for case in mine]
                ),
                "as_of": register.day.isoformat(),
            }
        )
    return rows


def spared_seed_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    spared_cents_per_order: Tariff = None,
    spared_cents_per_manifest_item: Tariff = None,
) -> list[dict[str, object]]:
    """Destructions refused or called off: paperwork sunk, seed kept.

    Rejected and cancelled rows always stand.  The legs price the
    administration each closed-without-destruction order absorbed
    and the manifest lines assembled for an ending that never
    happened.  Seeds spared are the manifest quantities left
    standing; lot quantities today are not read back into the
    story, because execution never decrements them and stock has
    moved for other reasons since.  A cancellation after approval
    travelled further than a rejection at request, so approved
    cancellations -- approver named on a cancelled order -- are
    counted where the register evidences them.
    """
    order_tariff = validation.tariff("spared_cents_per_order", spared_cents_per_order)
    item_tariff = validation.tariff(
        "spared_cents_per_manifest_item", spared_cents_per_manifest_item
    )
    register = _read_register(store, today)
    rows: list[dict[str, object]] = []
    for status in _SPARED:
        mine = [case for case in register.cases if case.order.status == status]
        items = sum(len(case.items) for case in mine)
        spared_seeds = sum(case.seeds for case in mine)
        order_cents = _flat(len(mine), order_tariff)
        item_cents = _flat(items, item_tariff)
        spared_total = validation.sum_legs([order_cents, item_cents])
        rows.append(
            {
                "status": status,
                "orders": len(mine),
                "manifest_items": items,
                "seeds_spared": spared_seeds,
                "lots_spared": len({item.lot_id for case in mine for item in case.items}),
                "accessions_spared": _accessions(register, mine),
                "approved_before_closing": sum(1 for case in mine if case.order.approved_by),
                "distinct_requesters": len({case.order.requested_by for case in mine}),
                "spared_order_cents": order_cents,
                "unpriced_orders": _owing(len(mine), order_tariff),
                "spared_item_cents": item_cents,
                "unpriced_manifest_items": _owing(items, item_tariff),
                "spared_total_cents": spared_total,
                "spared_cents_per_order": _rate(spared_total, float(len(mine))),
                "spared_cents_per_thousand_seeds_spared": _rate(
                    spared_total, spared_seeds / 1000.0
                ),
                "mean_seeds_spared_per_order": validation.mean_or_none(
                    [float(case.seeds) for case in mine]
                ),
                "median_seeds_spared_per_order": validation.median_or_none(
                    [float(case.seeds) for case in mine]
                ),
            }
        )
    return rows


def _leg_total(rows: list[dict[str, object]], key: str, stated: bool) -> int | None:
    """A detail money column gathered for the overview, or unpriced."""
    gathered = 0
    for row in rows:
        if row[key] is not None:
            gathered += int(str(row[key]))
    return gathered if stated else None


def _sum_field(rows: list[dict[str, object]], key: str) -> int:
    """One quantity column added across detail rows of one unit."""
    total = 0
    for row in rows:
        total += int(str(row[key]))
    return total


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    overview_cents_per_destroyed_order: Tariff = None,
    overview_cents_per_thousand_seeds_written_off: Tariff = None,
    overview_cents_per_witnessed_order: Tariff = None,
    overview_cents_per_thousand_seed_days_held: Tariff = None,
    overview_cents_per_certificate: Tariff = None,
    overview_cents_per_spared_order: Tariff = None,
) -> dict[str, object]:
    """The witness chain's money on one page, legs kept apart.

    Totals are composed from the method, reason, witness, queue,
    certificate, and spared reports at the same main tariffs, so
    the overview cannot disagree with the detail.  No grand total
    is offered: the route, the write-off, the watching, the wait,
    the proof, and the sparing price the same seed at different
    gates of its ending.  The certificate leg counts certified
    orders only; the forward cost of closing unproven files lives
    in the certificate report.  Held and unproven seed-days stay
    in separate fields even here.
    """
    route_tariff = validation.tariff(
        "overview_cents_per_destroyed_order", overview_cents_per_destroyed_order
    )
    writeoff_tariff = validation.tariff(
        "overview_cents_per_thousand_seeds_written_off",
        overview_cents_per_thousand_seeds_written_off,
    )
    witness_tariff = validation.tariff(
        "overview_cents_per_witnessed_order", overview_cents_per_witnessed_order
    )
    holding_tariff = validation.tariff(
        "overview_cents_per_thousand_seed_days_held",
        overview_cents_per_thousand_seed_days_held,
    )
    certificate_tariff = validation.tariff(
        "overview_cents_per_certificate", overview_cents_per_certificate
    )
    spared_tariff = validation.tariff(
        "overview_cents_per_spared_order", overview_cents_per_spared_order
    )
    register = _read_register(store, today)
    day = register.day
    method_rows = method_route_cost(store, today=day, method_cents_per_destroyed_order=route_tariff)
    reason_rows = reason_writeoff_cost(
        store,
        today=day,
        reason_cents_per_thousand_seeds_written_off=writeoff_tariff,
    )
    witness_rows = witness_chain_cost(store, today=day, witness_cents_per_order=witness_tariff)
    queue_rows = queue_holding_cost(
        store, today=day, holding_cents_per_thousand_seed_days=holding_tariff
    )
    proof_rows = certificate_proof_cost(
        store, today=day, certificate_cents_per_order=certificate_tariff
    )
    spared_rows = spared_seed_cost(store, today=day, spared_cents_per_order=spared_tariff)
    certified_row = proof_rows[0]
    unpriced: list[dict[str, object]] = []
    if route_tariff is None:
        unpriced.append(
            {
                "leg": "method_route",
                "unpriced_destroyed_orders": _sum_field(method_rows, "unpriced_destroyed_orders"),
            }
        )
    if writeoff_tariff is None:
        unpriced.append(
            {
                "leg": "reason_writeoff",
                "unpriced_seeds_written_off": _sum_field(reason_rows, "unpriced_seeds_written_off"),
            }
        )
    if witness_tariff is None:
        unpriced.append(
            {
                "leg": "witness_chain",
                "unpriced_orders_witnessed": _sum_field(witness_rows, "unpriced_orders_witnessed"),
            }
        )
    if holding_tariff is None:
        unpriced.append(
            {
                "leg": "queue_holding",
                "unpriced_seed_days": _sum_field(queue_rows, "unpriced_seed_days"),
            }
        )
    if certificate_tariff is None:
        unpriced.append(
            {
                "leg": "certificate_proof",
                "unpriced_orders": int(str(certified_row["unpriced_orders"])),
            }
        )
    if spared_tariff is None:
        unpriced.append(
            {
                "leg": "spared_seed",
                "unpriced_orders": _sum_field(spared_rows, "unpriced_orders"),
            }
        )
    cases = register.cases
    return {
        "as_of": day.isoformat(),
        "orders_on_record": len(cases),
        "requested_orders": _status_tally(cases, "requested"),
        "approved_orders": _status_tally(cases, "approved"),
        "executed_orders": _status_tally(cases, "executed"),
        "certified_orders": _status_tally(cases, "certified"),
        "rejected_orders": _status_tally(cases, "rejected"),
        "cancelled_orders": _status_tally(cases, "cancelled"),
        "destroyed_orders": sum(1 for case in cases if case.destroyed),
        "seeds_destroyed": sum(case.seeds for case in cases if case.destroyed),
        "seeds_spared": _sum_field(spared_rows, "seeds_spared"),
        "seeds_waiting_open": _sum_field(queue_rows, "seeds_waiting"),
        "held_seed_days": _sum_field(queue_rows, "held_seed_days"),
        "unproven_seed_days": _sum_field(queue_rows, "unproven_seed_days"),
        "method_route_cents": _leg_total(
            method_rows, "route_order_cents", route_tariff is not None
        ),
        "reason_writeoff_cents": _leg_total(
            reason_rows, "writeoff_seed_cents", writeoff_tariff is not None
        ),
        "witness_chain_cents": _leg_total(
            witness_rows, "witness_order_cents", witness_tariff is not None
        ),
        "queue_holding_cents": _leg_total(
            queue_rows, "holding_day_cents", holding_tariff is not None
        ),
        "certificate_proof_cents": (
            int(str(certified_row["proof_order_cents"])) if certificate_tariff is not None else None
        ),
        "spared_seed_cents": _leg_total(
            spared_rows, "spared_order_cents", spared_tariff is not None
        ),
        "unpriced_legs": unpriced,
        "mean_seeds_per_destroyed_order": validation.mean_or_none(
            [float(case.seeds) for case in cases if case.destroyed]
        ),
        "median_seeds_per_destroyed_order": validation.median_or_none(
            [float(case.seeds) for case in cases if case.destroyed]
        ),
        "additivity_note": (
            "method route, reason write-off, witness chain, queue holding, "
            "certificate proof, and spared seed price the same seed at "
            "different gates of its ending and must not be added together; "
            "route weight, write-off handling, witnessed seed, queue "
            "chasing, proof seed, forward certificate closing, and spared "
            "manifest items are priced only in the detail reports"
        ),
    }


__all__ = [
    "Tariff",
    "certificate_proof_cost",
    "economics_overview",
    "method_route_cost",
    "queue_holding_cost",
    "reason_writeoff_cost",
    "spared_seed_cost",
    "witness_chain_cost",
]
