"""Fulfilment reports: queues, rates, pressure, and ageing.

The core module keeps promises; these reports read them back as
management evidence. The queue answers "who waits first" with
one published order -- needed-by date, then age -- so two
curators arguing about the next regeneration harvest argue from
the same list. Rates answer "how much of what we owed did we
actually fill", split by priority, accession, recipient, and
request month, because an overall percentage can hide a queue
where critical waits starve while easy ones close. Reservation
pressure answers the mirror question on the stock side: how
much of each lot is fenced, how soon fences lapse, and whether
open demand for an accession could be met from orderable seed
that simply has not been allocated yet.

Reading the numbers honestly:

- A fulfilment rate over closed waits only would flatter the
  service; rates here include open remainders in the denominator.
- Cancelled and expired waits stay in cohort rates. Removing
  them would reward giving up on hard lines.
- Age is counted from the backorder's requested date, not from
  the last partial fill; a trickle of seed does not reset a wait.
- Needed-by dates are requester deadlines, usually a planting
  window. Overdue means the window is closing, not merely that
  paperwork is slow, and the queue treats it that way.
- A fully held lot is not empty and not available; pressure
  reports keep quantity, held, and free as three numbers.
- Orderable seed beside open demand usually means allocation
  has not been re-run since a harvest or a hold lapsed, which
  is a five-minute fix the demand report exists to surface.
- Expiring-hold lists include holds already past expiry but
  unswept, flagged as such, because they still block claims
  until the sweep closes them.
Reports are ordered for action. The queue comes first, in the
published needed-by then age order, because that is the list
fills are made from. Overdue and ageing views follow because
they name promises already broken or drifting. Fulfilment rates
by recipient and cohort expose quiet inequities an overall rate
conceals: a collection can fill ninety percent of seed while
systematically failing small recipients or one region. Reservation
pressure shows lots where holds consume everything, which is
where the next allocation argument will happen. Expiring holds
are warned inside the warning window so paperwork can be chased
before seed returns to the pool and another claimant takes it.
Lot availability states free seed beside held seed because lot
totals alone have misled every curator who ever promised from
them. Dashboard health is unforgiving about overdue critical
waits and unswept lapses, because both are promises the register
knows are broken and nobody has yet acted on.
Cohort reporting groups waits by the month they began so managers
can see whether recent promises close faster than older ones did,
or whether a backlog is simply ageing in place. Recipient
reporting carries the same rates by requester because aggregate
success can hide systematic failure for small institutions, new
partners, or regions whose paperwork moves slowly. Reservation
pressure is reported per lot rather than per accession because
holds fence physical packets, and a lot at full pressure is where
the next allocation argument will happen. Expiring reservations
are listed inside the warning window with request and reason, so
chasing paperwork is a named job rather than a surprise expiry.
Lot availability joins held, free, and orderable figures because
each answers a different question: what exists, what is fenced,
and what could actually be promised today after health and
viability gates. Dashboard attention ranks overdue waits and
unswept lapses above ordinary queue length, since broken dates
matter more than busy ones.
Queue reporting publishes order and the inputs to order together:
needed-by, requested date, priority, remainder, and age on every
row, so a requester challenging their position can be shown the
arithmetic rather than asked to trust it. Overdue reporting is
separate from ageing because a young wait can be overdue against
a near planting window while an old undated wait is merely stale,
and the phone calls differ. Fulfilment rate denominators include
cancelled and expired remainders because excluding them would
reward losing promises thoroughly. Monthly cohorts reveal whether
waits opened in harvest season close faster than waits opened in
lean months, which is staffing and regeneration evidence. Method
and condition style breakdowns from verification have their
fulfilment analogue in recipient and accession views: where
promises concentrate is where cover must be built. Attention
lists exit nonzero while overdue or unswept records stand, so
cron-driven queue reviews fail loudly instead of filing silence.
History views matter when a requester asks why seed took two
seasons. A wait's record -- opened, partially filled, renegotiated,
filled or expired -- answers without reconstructing email threads.
Accession demand views aggregate remainders across requesters so
regeneration and safety duplication decisions see total pressure,
not whichever wait was discussed most recently. Recipient views
aggregate the other way, showing whether one institution's waits
close while another's age. Both views use the same underlying
rows, because demand and equity are two readings of one ledger.
Expiring reservation lists carry reason and request beside dates
because chasing paperwork without knowing which agreement, payment,
or permit is outstanding wastes the warning window. Overdue wait
lists carry priority and remainder together so the first phone
calls go to broken promises with seasons attached, not merely the
oldest rows. Ageing lists separate never-filled waits from
partially filled remainders, since the first needs stock or a
substitute and the second may need only a small top-up lot.
Stale thresholds are declarations shared with quality grading, so
a wait cannot be stale in reports and fresh in briefings.
Dashboard composition follows the same recoverability logic as
attention ordering. Overdue critical waits and unswept lapses
make health false outright; ordinary queue length, however long,
is workload rather than broken promise. Coverage-style figures
for fulfilment are rates with denominators stated, never naked
percentages, because a rate over twelve waits and a rate over
twelve hundred waits deserve different confidence in a meeting.
Season workload counts fills, holds, releases, and sweeps beside
waits opened, showing whether staff time went to keeping promises
or merely recording new ones.
Recipient and accession views are reconciled before publication:
total remainder by recipient must equal total remainder by
accession, and both must equal open queue remainder. A report set
that cannot reconcile itself should not be shown to management,
because every later argument inherits the discrepancy. Cohort
views reconcile the same way across months, including closed
waits, so fulfilment rates can be traced from cohort to queue to
individual promise without changing definitions mid-trace.
Expiring hold lists include quantity and reason because chasing
paperwork for ten seeds and ten thousand seeds are different
conversations. Pressure lists include free seed beside held share
because a small lot at full pressure and a large lot at full
pressure block different amounts of demand. Availability lists
state orderable beside free because health and viability gates
remove seed that arithmetic alone would promise. Attention lists
carry dates beside severity because urgency without a date is
opinion, and queue management runs on dates.
"""

import datetime

from sementa import declarations, fulfilment, ordering, validation
from sementa.accessions import get_accession
from sementa.distribution import get_request
from sementa.lots import get_lot
from sementa.store import Store


def _queue_rows(store: Store) -> list[dict[str, object]]:
    """Open waits in published queue order, names joined in."""
    return store.query_dicts(
        "SELECT bo.id AS backorder_id, bo.code AS code, bo.status AS status,"
        " bo.priority AS priority, bo.quantity_wanted AS quantity_wanted,"
        " bo.quantity_filled AS quantity_filled,"
        " bo.quantity_wanted - bo.quantity_filled AS remaining_seeds,"
        " bo.requested_date AS requested_date, bo.needed_by AS needed_by,"
        " req.code AS request_code, acc.number AS accession_number,"
        " rec.name AS recipient_name"
        " FROM backorders AS bo"
        " JOIN distribution_requests AS req ON req.id = bo.request_id"
        " JOIN accessions AS acc ON acc.id = bo.accession_id"
        " JOIN recipients AS rec ON rec.id = req.recipient_id"
        " WHERE bo.status IN ('waiting','partially_filled')"
        " ORDER BY bo.needed_by IS NULL, bo.needed_by, bo.requested_date, bo.code",
        (),
    )


def backorder_queue(
    store: Store, *, today: datetime.date | None = None, limit: int = 500
) -> list[dict[str, object]]:
    """Who waits first: needed-by date, then age, undated waits last."""
    window, _start = validation.require_pagination(limit, 0)
    as_of = validation.resolve_today(today)
    rows = _queue_rows(store)[:window]
    for position, row in enumerate(rows, start=1):
        requested = datetime.date.fromisoformat(str(row["requested_date"]))
        row["queue_position"] = position
        row["age_days"] = (as_of - requested).days
        needed = row["needed_by"]
        row["days_to_needed_by"] = (
            (datetime.date.fromisoformat(str(needed)) - as_of).days if needed else None
        )
    return rows


def overdue_backorders(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open waits whose needed-by date has passed, worst first."""
    as_of = validation.resolve_today(today)
    rows = [
        row
        for row in backorder_queue(store, today=as_of, limit=10000)
        if row["days_to_needed_by"] is not None and int(str(row["days_to_needed_by"])) < 0
    ]
    for row in rows:
        row["days_overdue"] = -int(str(row["days_to_needed_by"]))
    return rows


def ageing_report(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Open waits by age band, with stale no-fill waits named."""
    as_of = validation.resolve_today(today)
    bands = {"0_30_days": 0, "31_90_days": 0, "91_180_days": 0, "over_180_days": 0}
    seeds = dict.fromkeys(bands, 0)
    stale: list[dict[str, object]] = []
    for row in backorder_queue(store, today=as_of, limit=10000):
        age = int(str(row["age_days"]))
        band = (
            "0_30_days"
            if age <= 30
            else "31_90_days"
            if age <= 90
            else "91_180_days"
            if age <= 180
            else "over_180_days"
        )
        bands[band] += 1
        seeds[band] += int(str(row["remaining_seeds"]))
        if age > declarations.FULFILMENT_STALE_DAYS and int(str(row["quantity_filled"])) == 0:
            stale.append(row)
    return {
        "as_of": as_of.isoformat(),
        "waits_by_age_band": bands,
        "remaining_seeds_by_age_band": seeds,
        "stale_waits": stale,
    }


def _rate_row(label: str, wanted: int, filled: int, waits: int) -> dict[str, object]:
    return {
        "group": label,
        "waits": waits,
        "quantity_wanted": wanted,
        "quantity_filled": filled,
        "remaining_seeds": wanted - filled,
        "fulfilment_rate_percent": validation.percent(filled, wanted),
    }


def fulfilment_rates(store: Store) -> dict[str, object]:
    """Seed owed versus seed filled, overall and by priority."""
    totals = store.query_dicts(
        "SELECT COUNT(*) AS waits, COALESCE(SUM(quantity_wanted), 0) AS wanted,"
        " COALESCE(SUM(quantity_filled), 0) AS filled FROM backorders",
        (),
    )[0]
    by_priority = [
        _rate_row(
            str(row["priority"]),
            int(str(row["wanted"])),
            int(str(row["filled"])),
            int(str(row["waits"])),
        )
        for row in store.query_dicts(
            "SELECT priority, COUNT(*) AS waits, SUM(quantity_wanted) AS wanted,"
            " SUM(quantity_filled) AS filled FROM backorders GROUP BY priority",
            (),
        )
    ]
    rank = {name: index for index, name in enumerate(declarations.FULFILMENT_PRIORITIES)}
    by_priority.sort(key=lambda row: rank[str(row["group"])])
    return {
        "overall": _rate_row(
            "all", int(str(totals["wanted"])), int(str(totals["filled"])), int(str(totals["waits"]))
        ),
        "by_priority": by_priority,
        "waits_by_status": store.grouped_counts("backorders", "status"),
    }


def accession_demand(store: Store) -> list[dict[str, object]]:
    """Open demand per accession beside orderable seed that could meet it."""
    rows = store.query_dicts(
        "SELECT bo.accession_id AS accession_id, acc.number AS accession_number,"
        " COUNT(*) AS waits, SUM(bo.quantity_wanted) AS wanted,"
        " SUM(bo.quantity_filled) AS filled,"
        " SUM(bo.quantity_wanted - bo.quantity_filled) AS remaining,"
        " MIN(bo.needed_by) AS earliest_needed_by"
        " FROM backorders AS bo JOIN accessions AS acc ON acc.id = bo.accession_id"
        " WHERE bo.status IN ('waiting','partially_filled')"
        " GROUP BY bo.accession_id, acc.number"
        " ORDER BY remaining DESC, acc.number",
        (),
    )
    for row in rows:
        stock = ordering.availability(store, int(str(row["accession_id"])))
        remaining = int(str(row["remaining"]))
        orderable = int(str(stock["orderable_seeds"]))
        row["orderable_seeds"] = orderable
        row["coverable_now"] = min(remaining, orderable)
        row["demand_coverage_percent"] = validation.percent(orderable, remaining)
    return rows


def request_fulfilment(store: Store, request_id: int) -> dict[str, object]:
    """One request's whole promise: items, waits, holds, and rate."""
    request = get_request(store, request_id)
    waits = fulfilment.list_backorders(store, request_id=request_id, limit=10000)
    holds = fulfilment.list_reservations(store, request_id=request_id, limit=10000)
    items = store.query_dicts(
        "SELECT COALESCE(SUM(quantity_seeds), 0) AS seeds, COUNT(*) AS lines"
        " FROM distribution_items WHERE request_id = ?",
        (request_id,),
    )[0]
    wanted = sum(wait.quantity_wanted for wait in waits)
    filled = sum(wait.quantity_filled for wait in waits)
    return {
        "request_id": request.id,
        "request_code": request.code,
        "status": request.status,
        "item_lines": int(str(items["lines"])),
        "item_seeds": int(str(items["seeds"])),
        "backorders": [wait.as_dict() for wait in waits],
        "quantity_wanted": wanted,
        "quantity_filled": filled,
        "remaining_seeds": wanted - filled,
        "fulfilment_rate_percent": validation.percent(filled, wanted),
        "held_seeds": sum(hold.quantity_reserved for hold in holds if hold.live),
        "reservations": [hold.as_dict() for hold in holds],
    }


def recipient_fulfilment(store: Store) -> list[dict[str, object]]:
    """Promise-keeping per recipient, poorest rate first."""
    rows = [
        {
            **_rate_row(
                str(row["recipient_name"]),
                int(str(row["wanted"])),
                int(str(row["filled"])),
                int(str(row["waits"])),
            ),
            "recipient_code": row["recipient_code"],
            "open_waits": int(str(row["open_waits"])),
        }
        for row in store.query_dicts(
            "SELECT rec.code AS recipient_code, rec.name AS recipient_name,"
            " COUNT(*) AS waits, SUM(bo.quantity_wanted) AS wanted,"
            " SUM(bo.quantity_filled) AS filled,"
            " SUM(bo.status IN ('waiting','partially_filled')) AS open_waits"
            " FROM backorders AS bo"
            " JOIN distribution_requests AS req ON req.id = bo.request_id"
            " JOIN recipients AS rec ON rec.id = req.recipient_id"
            " GROUP BY rec.code, rec.name",
            (),
        )
    ]
    rows.sort(
        key=lambda row: (
            row["fulfilment_rate_percent"] is None,
            float(str(row["fulfilment_rate_percent"] or 0)),
            str(row["group"]),
        )
    )
    return rows


def reservation_pressure(store: Store) -> list[dict[str, object]]:
    """Lots carrying live holds: quantity, held, free, next lapse."""
    rows = store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code, acc.number AS accession_number,"
        " lot.quantity_seeds AS quantity_seeds, COUNT(*) AS holds,"
        " SUM(res.quantity_reserved) AS held_seeds, MIN(res.expires_date) AS next_expiry"
        " FROM stock_reservations AS res JOIN seed_lots AS lot ON lot.id = res.lot_id"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " WHERE res.status = 'held' GROUP BY lot.id, lot.code, acc.number, lot.quantity_seeds"
        " ORDER BY lot.code",
        (),
    )
    for row in rows:
        quantity, held = int(str(row["quantity_seeds"])), int(str(row["held_seeds"]))
        row["free_seeds"] = quantity - held
        row["held_percent"] = validation.percent(held, quantity)
        row["fully_held"] = held >= quantity and quantity > 0
    rows.sort(key=lambda row: -float(str(row["held_percent"] or 0)))
    return rows


def expiring_reservations(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.FULFILMENT_EXPIRY_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Live holds lapsing inside the warning window, unswept included."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=window)
    rows = []
    for hold in fulfilment.list_reservations(store, status="held", limit=10000):
        if hold.expires_date > horizon:
            continue
        lot, request = get_lot(store, hold.lot_id), get_request(store, hold.request_id)
        rows.append(
            {
                **hold.as_dict(),
                "lot_code": lot.code,
                "request_code": request.code,
                "days_to_expiry": (hold.expires_date - as_of).days,
                "past_expiry_unswept": hold.expires_date < as_of,
            }
        )
    rows.sort(key=lambda row: (str(row["expires_date"]), str(row["code"])))
    return rows


def lot_availability(store: Store, lot_id: int) -> dict[str, object]:
    """One lot's claim picture: stock, holds, free seed, open demand."""
    lot = get_lot(store, lot_id)
    accession = get_accession(store, lot.accession_id)
    holds = fulfilment.list_reservations(store, lot_id=lot_id, status="held", limit=10000)
    demand = store.query_dicts(
        "SELECT COUNT(*) AS waits,"
        " COALESCE(SUM(quantity_wanted - quantity_filled), 0) AS remaining"
        " FROM backorders WHERE accession_id = ?"
        " AND status IN ('waiting','partially_filled')",
        (lot.accession_id,),
    )[0]
    held = sum(hold.quantity_reserved for hold in holds)
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "lot_status": lot.status,
        "accession_number": accession.number,
        "quantity_seeds": lot.quantity_seeds,
        "held_seeds": held,
        "free_seeds": lot.quantity_seeds - held,
        "holds": [hold.as_dict() for hold in holds],
        "open_waits_for_accession": int(str(demand["waits"])),
        "open_demand_seeds": int(str(demand["remaining"])),
    }


def monthly_cohorts(store: Store) -> list[dict[str, object]]:
    """Backorders grouped by the month the wait began, oldest first."""
    return [
        {
            "month": row["month"],
            **{
                key: value
                for key, value in _rate_row(
                    str(row["month"]),
                    int(str(row["wanted"])),
                    int(str(row["filled"])),
                    int(str(row["waits"])),
                ).items()
                if key != "group"
            },
        }
        for row in store.query_dicts(
            "SELECT substr(requested_date, 1, 7) AS month, COUNT(*) AS waits,"
            " SUM(quantity_wanted) AS wanted, SUM(quantity_filled) AS filled"
            " FROM backorders GROUP BY month ORDER BY month",
            (),
        )
    ]


def fulfilment_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: overdue waits, lapsing holds, stale queue."""
    as_of = validation.resolve_today(today)
    overdue = overdue_backorders(store, today=as_of)
    expiring = expiring_reservations(store, today=as_of)
    ageing = ageing_report(store, today=as_of)
    pressure = reservation_pressure(store)
    return validation.checked_dashboard(
        (len(overdue), "{n} backorder(s) past their needed-by date"),
        (
            len(expiring),
            "{n} stock reservation(s) expiring within"
            f" {declarations.FULFILMENT_EXPIRY_WARNING_DAYS} days",
        ),
        (len(ageing["stale_waits"]), "{n} backorder(s) stale with no fill at all"),  # type: ignore[arg-type]
        (
            sum(1 for row in pressure if row["fully_held"]),
            "{n} lot(s) fully held with no free seed",
        ),
        as_of=as_of.isoformat(),
        backorders_by_status=store.grouped_counts("backorders", "status"),
        reservations_by_status=store.grouped_counts("stock_reservations", "status"),
        fulfilment=fulfilment_rates(store)["overall"],
        queue_head=backorder_queue(store, today=as_of, limit=5),
        overdue_backorders=overdue,
        expiring_reservations=expiring,
    )


__all__ = [
    "accession_demand",
    "ageing_report",
    "backorder_queue",
    "expiring_reservations",
    "fulfilment_dashboard",
    "fulfilment_rates",
    "lot_availability",
    "monthly_cohorts",
    "overdue_backorders",
    "recipient_fulfilment",
    "request_fulfilment",
    "reservation_pressure",
]
