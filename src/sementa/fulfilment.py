"""Distribution fulfilment depth: backorders and stock reservations.

Ordering answers "what can be picked today" and distribution
records seed leaving under an MTA; this module owns the promises
between those moments. A backorder is the unfilled remainder of
one request line, kept as a first-class wait with a needed-by
date and a priority. A stock reservation is a time-boxed hold on
one lot for one request, so earmarked seed cannot be promised
twice while paperwork settles.

- A backorder is born from a shortfall; both shortfall
  computations live here so the number backordered is the number
  the reports use.
- Fills accumulate, merging into ``distribution_items`` -- the
  single ledger of seed promised to a request. Before approval a
  fill only allocates (approval deducts); after approval it
  deducts at once. Fill lots pass approval's seed-health and
  viability gates, waiver wording included.
- Holds block: new reservations and other requests' fills draw
  only on lot quantity minus seed already held. The holder is
  never blocked by its own hold; draft items alone do not block.
- Lapsed holds and overdue waits close in one sweep, reason on
  record; until it runs they stay open, so a late fill is a
  visible choice rather than a race with a cron job.
- Queue order is needed-by date then age, published in the
  reports so every curator argues from the same list;
  priority labels consequence without reordering silently.
- Cancelling a backorder cancels the remainder only. Shipped or
  closed requests take no new promises: a second parcel is a new
  request with its own MTA, payment, and phytosanitary checks.
Shortfall arithmetic is stated twice on purpose, from two
directions. Allocation shortfall asks what orderable stock cannot
cover for an accession today, which is the regeneration and
purchasing question. Request-line shortfall asks what one request
still owes after allocated items and open waits, which is the
promise question. Opening a backorder from either number without
the other invites double-promising: seed allocated on paper to
one requester and backordered to another, or a wait opened for
seed already sitting in draft items. Fills merge into distribution
items because seed promised to a request must live in one ledger
whatever route it arrived by; a separate fill ledger would let
pick lists, approval deductions, and shipment reconciliation each
tell a different story about the same parcel. Approval timing
decides deduction because approval is the commitment point the
whole distribution module already recognises. Fill gates reuse
approval's seed-health and viability rules, waiver wording
included, so a backorder cannot become a side door around checks
a direct allocation would face. Cancelling closes the remainder
only because filled seed is already the requester's in every
sense that matters, and shipped requests take no new promises
because a second parcel needs its own agreement, payment, and
phytosanitary evidence attached to seed that actually leaves.
Backorder identity is the request line, not a distribution item,
because the shortfall exists precisely when no lot could cover
the line. The optional item link is provenance stamped from the
first fill, letting auditors trace which ledger row a wait fed
without making the wait depend on a row that may not exist yet.
Partial unique indexing enforces one open wait per line in the
schema, so two curators opening the same shortfall concurrently
cannot create twin promises with separate queue positions.
Priority is not queue order: mechanical ordering is defensible
to every requester, while priority records consequence for
escalation discussions and quality grading.
Requested date never resets on partial fill, renegotiation, or
priority change, because ageing is evidence about the promise as
originally made. Needed-by may move by agreement, and that move
is recorded, but the wait's age continues to tell the truth about
how long this requester has been waiting for seed.
Fill lot eligibility mirrors approval exactly: live lot, right
accession, seed-health clear, viability at floor or waiver
recorded. A backorder must never become the route by which seed
that direct allocation refused reaches a requester with less
scrutiny because everyone feels sorry about the wait. Quantity
caps check remainder, lot quantity, and other requests' holds
together, because each cap alone has a failure mode the others
catch. Pre-approval fills also respect the existing item claim so
allocated seed is not promised twice inside one request; emptied lots read depleted.
"""

import datetime

from sementa import declarations, ordering, validation
from sementa.accessions import get_accession
from sementa.distribution import DistributionRequest, get_request
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot, status_after_quantity
from sementa.records import TimestampedRecord
from sementa.seed_health import distribution_blockers
from sementa.store import Store, transactional
from sementa.store_factories import make_code_getter, make_getter, make_lister
from sementa.viability import latest_test

# Shipped/received requests have closed their seed account;
# rejected/cancelled ones never opened it. Consuming a hold means
# seed is leaving, so it additionally requires approval to have run.
_OPEN_REQUEST_STATUSES = ("draft", "submitted", "approved")


class Backorder(TimestampedRecord):
    """Unfilled remainder of one request line, waiting on stock."""

    code: str
    request_id: int
    accession_id: int
    distribution_item_id: int | None
    quantity_wanted: int
    quantity_filled: int
    status: str
    priority: str
    requested_date: datetime.date
    needed_by: datetime.date | None
    closed_reason: str
    notes: str

    @property
    def remaining_seeds(self) -> int:
        return self.quantity_wanted - self.quantity_filled

    @property
    def is_open(self) -> bool:
        return self.status in declarations.FULFILMENT_OPEN_BACKORDER_STATUSES

    @property
    def fill_percent(self) -> float:
        return round(100.0 * self.quantity_filled / self.quantity_wanted, 1)

    DERIVED = ("remaining_seeds", "is_open", "fill_percent")


class StockReservation(TimestampedRecord):
    """A time-boxed hold fencing one lot's seed for one request."""

    code: str
    lot_id: int
    request_id: int
    quantity_reserved: int
    status: str
    held_date: datetime.date
    expires_date: datetime.date
    reason: str
    closed_reason: str
    notes: str

    @property
    def live(self) -> bool:
        return self.status == "held"

    DERIVED = ("live",)


get_backorder = make_getter("backorders", "backorder", Backorder)
get_backorder_by_code = make_code_getter("backorders", "backorder", Backorder)
list_backorders = make_lister(
    "backorders",
    Backorder,
    "requested_date, code, id",
    {
        "status": declarations.FULFILMENT_BACKORDER_STATUSES,
        "priority": declarations.FULFILMENT_PRIORITIES,
        "request_id": None,
        "accession_id": None,
    },
)
get_reservation = make_getter("stock_reservations", "stock reservation", StockReservation)
get_reservation_by_code = make_code_getter(
    "stock_reservations", "stock reservation", StockReservation
)
list_reservations = make_lister(
    "stock_reservations",
    StockReservation,
    "expires_date, code, id",
    {"status": declarations.FULFILMENT_RESERVATION_STATUSES, "lot_id": None, "request_id": None},
)


def _require_open_request(store: Store, request_id: int, action: str) -> DistributionRequest:
    """The request, refusing new promises once its account closes."""
    request = get_request(store, request_id)
    if request.status not in _OPEN_REQUEST_STATUSES:
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; {action} needs a live request"
        )
    return request


def held_quantity(store: Store, lot_id: int, *, exclude_request_id: int | None = None) -> int:
    """Seed on one lot currently fenced off by live holds."""
    row = store.fetch_one(
        "SELECT COALESCE(SUM(quantity_reserved), 0) AS held FROM stock_reservations"
        " WHERE lot_id = ? AND status = 'held' AND (? IS NULL OR request_id != ?)",
        (lot_id, exclude_request_id, exclude_request_id),
    )
    return int(row["held"]) if row is not None else 0


def free_quantity(store: Store, lot_id: int, *, exclude_request_id: int | None = None) -> int:
    """Lot seed a new claim may draw on: quantity minus other holds."""
    lot = get_lot(store, lot_id)
    return lot.quantity_seeds - held_quantity(store, lot_id, exclude_request_id=exclude_request_id)


def allocation_shortfall(
    store: Store, accession_id: int, quantity_seeds: int, *, allow_untested: bool = False
) -> dict[str, object]:
    """How much of one order line today's orderable stock cannot cover."""
    plan = ordering.allocation_plan(
        store, accession_id, quantity_seeds, allow_untested=allow_untested
    )
    return {**plan, "fully_allocatable": plan["shortfall_seeds"] == 0}


def request_line_shortfall(
    store: Store, request_id: int, accession_id: int, quantity_wanted: int
) -> dict[str, object]:
    """One request line's gap: wanted minus allocated minus backordered."""
    wanted = validation.require_int("quantity_wanted", quantity_wanted, minimum=1)
    request, accession = get_request(store, request_id), get_accession(store, accession_id)
    allocated = store.fetch_one(
        "SELECT COALESCE(SUM(item.quantity_seeds), 0) AS seeds FROM distribution_items AS item"
        " JOIN seed_lots AS lot ON lot.id = item.lot_id"
        " WHERE item.request_id = ? AND lot.accession_id = ?",
        (request_id, accession_id),
    )
    waiting = store.fetch_one(
        "SELECT COALESCE(SUM(quantity_wanted - quantity_filled), 0) AS seeds FROM backorders"
        " WHERE request_id = ? AND accession_id = ?"
        " AND status IN ('waiting','partially_filled')",
        (request_id, accession_id),
    )
    allocated_seeds = int(allocated["seeds"]) if allocated is not None else 0
    waiting_seeds = int(waiting["seeds"]) if waiting is not None else 0
    return {
        "request_id": request.id,
        "request_code": request.code,
        "accession_id": accession.id,
        "accession_number": accession.number,
        "quantity_wanted": wanted,
        "allocated_seeds": allocated_seeds,
        "backordered_seeds": waiting_seeds,
        "shortfall_seeds": max(0, wanted - allocated_seeds - waiting_seeds),
    }


@transactional
def create_backorder(
    store: Store,
    *,
    code: str,
    request_id: int,
    accession_id: int,
    quantity_wanted: int,
    priority: str = "normal",
    requested_date: str | datetime.date | None = None,
    needed_by: str | datetime.date | None = None,
    distribution_item_id: int | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> Backorder:
    """Open a wait for seed one request line could not be allocated."""
    request = _require_open_request(store, request_id, "a backorder")
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(f"accession {accession.number} is deaccessioned; no stock is coming")
    requested = (
        validation.parse_past_date("requested_date", requested_date, today)
        if requested_date is not None
        else request.requested_date
    )
    needed = validation.optional_date("needed_by", needed_by)
    if needed is not None:
        validation.require_date_order("requested_date", requested, "needed_by", needed)
    if distribution_item_id is not None:
        item = store.fetch_one(
            "SELECT item.request_id AS request_id, lot.accession_id AS accession_id"
            " FROM distribution_items AS item JOIN seed_lots AS lot ON lot.id = item.lot_id"
            " WHERE item.id = ?",
            (distribution_item_id,),
        )
        if item is None or int(item["request_id"]) != request_id:
            raise ValidationError(
                f"distribution item {distribution_item_id} is not on request {request.code}"
            )
        if int(item["accession_id"]) != accession_id:
            raise ValidationError(
                f"distribution item {distribution_item_id} is not accession {accession.number} seed"
            )
    duplicate = store.fetch_one(
        "SELECT code FROM backorders WHERE request_id = ? AND accession_id = ?"
        " AND status IN ('waiting','partially_filled')",
        (request_id, accession_id),
    )
    if duplicate is not None:
        raise ConflictError(
            f"request {request.code} already waits on backorder {duplicate['code']}"
            f" for accession {accession.number}"
        )
    values = validation.field_values(
        "quantity_wanted:int1 priority@FULFILMENT_PRIORITIES notes:opt",
        quantity_wanted=quantity_wanted,
        priority=priority,
        notes=notes,
    )
    backorder_id = store.create_coded_record(
        "backorders",
        code,
        {
            **values,
            "request_id": request_id,
            "accession_id": accession_id,
            "distribution_item_id": distribution_item_id,
            "quantity_filled": 0,
            "status": "waiting",
            "requested_date": requested.isoformat(),
            "needed_by": needed.isoformat() if needed else None,
            "closed_reason": "",
        },
        "backorder",
        "fulfilment.backorder",
        "backorder",
    )
    return get_backorder(store, backorder_id)


@transactional
def open_backorder_for_shortfall(
    store: Store,
    *,
    code: str,
    request_id: int,
    accession_id: int,
    line_quantity: int,
    priority: str = "normal",
    needed_by: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> Backorder:
    """Backorder exactly the unpromised gap on one request line."""
    gap = request_line_shortfall(store, request_id, accession_id, line_quantity)
    shortfall = int(str(gap["shortfall_seeds"]))
    if shortfall == 0:
        raise RuleRefusedError(
            f"request {gap['request_code']} line for {gap['accession_number']} is already"
            f" covered: {gap['allocated_seeds']} allocated, {gap['backordered_seeds']}"
            f" backordered of {line_quantity} wanted"
        )
    return create_backorder(
        store,
        code=code,
        request_id=request_id,
        accession_id=accession_id,
        quantity_wanted=shortfall,
        priority=priority,
        needed_by=needed_by,
        notes=notes,
        today=today,
    )


@transactional
def fill_backorder(
    store: Store,
    backorder_id: int,
    *,
    lot_id: int,
    quantity_seeds: int,
    waiver_reason: str = "",
) -> Backorder:
    """Fill part or all of a wait from one lot, accumulating partials."""
    backorder = get_backorder(store, backorder_id)
    if not backorder.is_open:
        raise RuleRefusedError(
            f"backorder {backorder.code} is {backorder.status}; only open waits fill"
        )
    request = _require_open_request(store, backorder.request_id, "a backorder fill")
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    if quantity > backorder.remaining_seeds:
        raise ValidationError(
            f"fill {quantity} exceeds backorder {backorder.code}"
            f" remainder {backorder.remaining_seeds}"
        )
    lot = get_lot(store, lot_id)
    if lot.accession_id != backorder.accession_id:
        accession = get_accession(store, backorder.accession_id)
        raise ValidationError(
            f"lot {lot.code} is not accession {accession.number} seed"
            f" and cannot fill backorder {backorder.code}"
        )
    require_live_lot(lot, suffix=" and cannot fill a backorder")
    blockers = distribution_blockers(store, lot.id)
    if blockers:
        raise RuleRefusedError(
            f"lot {lot.code} is blocked for distribution: " + "; ".join(blockers)
        )
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    test = latest_test(store, lot.id)
    germination = None if test is None else test.germination_percent
    if not waiver and (
        germination is None or germination < declarations.DISTRIBUTION_VIABILITY_FLOOR
    ):
        evidence = (
            "no viability test on record"
            if germination is None
            else (
                f"germination {germination:.1f}% under the"
                f" {declarations.DISTRIBUTION_VIABILITY_FLOOR:.0f}% distribution floor"
            )
        )
        raise RuleRefusedError(
            f"lot {lot.code} cannot fill backorder {backorder.code}: {evidence};"
            " test or regenerate it, or record a waiver reason"
        )
    item = store.fetch_one(
        "SELECT id, quantity_seeds FROM distribution_items WHERE request_id = ? AND lot_id = ?",
        (backorder.request_id, lot_id),
    )
    # Before approval the existing item is an undeducted claim on
    # this lot and narrows the fill; after approval its seed has
    # already left the lot quantity and must not count twice.
    claimed = (
        int(item["quantity_seeds"])
        if item is not None and request.status in ("draft", "submitted")
        else 0
    )
    free = free_quantity(store, lot_id, exclude_request_id=backorder.request_id) - claimed
    if quantity > free:
        raise RuleRefusedError(
            f"lot {lot.code} has {free} seed free for backorder {backorder.code}"
            f" ({lot.quantity_seeds} in lot, other holds and claims excluded);"
            f" fill of {quantity} refused"
        )
    if item is not None:
        store.execute(
            "UPDATE distribution_items SET quantity_seeds = quantity_seeds + ? WHERE id = ?",
            (quantity, int(item["id"])),
        )
        item_id = int(item["id"])
    else:
        item_id = store.insert(
            "distribution_items",
            {"request_id": backorder.request_id, "lot_id": lot_id, "quantity_seeds": quantity},
        )
    if request.status == "approved":
        new_quantity = lot.quantity_seeds - quantity
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = ?, status = ? WHERE id = ?",
            (new_quantity, status_after_quantity(lot, new_quantity), lot.id),
        )
    filled = backorder.quantity_filled + quantity
    status = "filled" if filled == backorder.quantity_wanted else "partially_filled"
    store.execute(
        "UPDATE backorders SET quantity_filled = ?, status = ?,"
        " distribution_item_id = COALESCE(distribution_item_id, ?) WHERE id = ?",
        (filled, status, item_id, backorder_id),
    )
    store.audit(
        "fulfilment.fill",
        "backorder",
        backorder_id,
        f"lot={lot.code} quantity={quantity} filled={filled}/{backorder.quantity_wanted}"
        + (f" waiver={waiver}" if waiver else ""),
    )
    return get_backorder(store, backorder_id)


@transactional
def cancel_backorder(store: Store, backorder_id: int, *, reason: str) -> Backorder:
    """Close the unfilled remainder with a reason; filled seed stays."""
    backorder = get_backorder(store, backorder_id)
    store.transition_record(
        "backorders",
        backorder,
        "cancelled",
        declarations.FULFILMENT_BACKORDER_TRANSITIONS,
        label="backorder",
        action="fulfilment.backorder_cancelled",
        entity="backorder",
        detail=validation.require_reason(reason),
        extra={"closed_reason": validation.require_reason(reason)},
    )
    return get_backorder(store, backorder_id)


__all__ = [
    "Backorder",
    "StockReservation",
    "allocation_shortfall",
    "cancel_backorder",
    "create_backorder",
    "fill_backorder",
    "free_quantity",
    "get_backorder",
    "get_backorder_by_code",
    "get_reservation",
    "get_reservation_by_code",
    "held_quantity",
    "list_backorders",
    "list_reservations",
    "open_backorder_for_shortfall",
    "request_line_shortfall",
]
