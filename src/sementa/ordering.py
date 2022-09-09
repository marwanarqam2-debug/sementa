"""Germplasm ordering: catalogue, allocation, picking, shipment.

Distribution requests record seed leaving under an MTA; ordering is
the requester-facing front of that system. The catalogue answers
"what can actually be ordered" -- active accessions whose live lots
pass the same viability floor and seed-health blockers approval
will enforce later, so the catalogue never promises seed approval
would refuse. Allocation picks lots oldest-harvest first from
active storage before touching base-chamber reserve, splitting a
line across lots when one lot cannot cover it.

An order becomes a draft distribution request with allocated items;
approval, MTA, payment, phytosanitary, and permit rules stay in
distribution.py and are never bypassed here. Shipment records the
physical parcel (carrier, tracking, packages, weight) and drives
the request shipped -> received through the same transitions.
"""

import datetime
import typing

from sementa import competency, declarations, validation
from sementa.accessions import get_accession
from sementa.distribution import (
    add_item,
    create_request,
    get_request,
    request_summary,
    transition_request,
)
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot, list_lots
from sementa.records import TimestampedRecord
from sementa.seed_health import distribution_blockers
from sementa.store import Store, make_getter, make_lister, transactional
from sementa.viability import latest_test

# Chamber types in allocation preference order: working stock first,
# base reserve only when nothing else can cover the line.
_CHAMBER_RANK = {"active": 0, "temporary": 1, "drying": 2, "base": 3}


class Shipment(TimestampedRecord):
    code: str
    request_id: int
    carrier: str
    tracking_reference: str
    status: str
    dispatched_date: datetime.date
    expected_date: datetime.date | None
    delivered_date: datetime.date | None
    packages: int
    weight_grams: float | None
    notes: str


get_shipment = make_getter("shipments", "shipment", Shipment)
list_shipments = make_lister(
    "shipments",
    Shipment,
    "dispatched_date, code, id",
    {"status": declarations.SHIPMENT_STATUSES, "request_id": None},
)


def _lot_offer(store: Store, lot_id: int) -> dict[str, object] | None:
    """One lot as orderable stock, or None when approval would refuse it."""
    lot = get_lot(store, lot_id)
    if lot.status not in declarations.LIVE_LOT_STATUSES or lot.quantity_seeds <= 0:
        return None
    if distribution_blockers(store, lot.id):
        return None
    test = latest_test(store, lot.id)
    germination = None if test is None else round(test.germination_percent, 2)
    chamber_type = "temporary"
    if lot.chamber_id is not None:
        row = store.fetch_one("SELECT chamber_type FROM chambers WHERE id = ?", (lot.chamber_id,))
        chamber_type = str(row["chamber_type"]) if row is not None else chamber_type
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "chamber_type": chamber_type,
        "harvest_year": lot.harvest_year,
        "quantity_seeds": lot.quantity_seeds,
        "germination_percent": germination,
        "meets_floor": germination is not None
        and germination >= declarations.DISTRIBUTION_VIABILITY_FLOOR,
    }


def _offers(store: Store, accession_id: int) -> list[dict[str, object]]:
    offers = []
    for lot in list_lots(store, accession_id=accession_id, limit=10000):
        offer = _lot_offer(store, lot.id)
        if offer is not None:
            offers.append(offer)
    offers.sort(
        key=lambda o: (
            _CHAMBER_RANK.get(str(o["chamber_type"]), 1),
            int(str(o["harvest_year"])),
            str(o["lot_code"]),
        )
    )
    return offers


def availability(store: Store, accession_id: int) -> dict[str, object]:
    """Orderable seed for one accession, split by evidence strength."""
    accession = get_accession(store, accession_id)
    offers = _offers(store, accession_id)
    proven = sum(int(str(o["quantity_seeds"])) for o in offers if o["meets_floor"])
    untested = sum(
        int(str(o["quantity_seeds"])) for o in offers if o["germination_percent"] is None
    )
    below = sum(
        int(str(o["quantity_seeds"]))
        for o in offers
        if o["germination_percent"] is not None and not o["meets_floor"]
    )
    return {
        "accession_id": accession.id,
        "accession_number": accession.number,
        "status": accession.status,
        "orderable_seeds": proven if accession.status == "active" else 0,
        "untested_seeds": untested,
        "below_floor_seeds": below,
        "lots": offers,
    }


def catalogue(
    store: Store,
    *,
    family: str | None = None,
    genus: str | None = None,
    origin_country: str | None = None,
    min_seeds: int = 1,
    limit: int = 500,
    offset: int = 0,
) -> list[dict[str, object]]:
    """Active accessions with proven orderable seed, for requesters."""
    window, start = validation.require_pagination(limit, offset)
    minimum = validation.require_int("min_seeds", min_seeds, minimum=1)
    filters = tuple(
        None if value is None else validation.require_text(name, value, max_length=120)
        for name, value in (
            ("family", family),
            ("genus", genus),
            ("origin_country", origin_country),
        )
    )
    rows = store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " tax.genus AS genus, tax.species AS species, tax.family AS family,"
        " acc.origin_country AS origin_country, acc.biological_status AS biological_status"
        " FROM accessions AS acc JOIN taxa AS tax ON tax.id = acc.taxon_id"
        " WHERE acc.status = 'active'"
        " AND (? IS NULL OR tax.family = ?)"
        " AND (? IS NULL OR tax.genus = ?)"
        " AND (? IS NULL OR acc.origin_country = ?)"
        " ORDER BY tax.family, tax.genus, acc.number",
        tuple(value for item in filters for value in (item, item)),
    )
    entries = []
    for row in rows:
        stock = availability(store, int(str(row["accession_id"])))
        if int(str(stock["orderable_seeds"])) >= minimum:
            entries.append({**row, "orderable_seeds": stock["orderable_seeds"]})
    return entries[start : start + window]


def allocation_plan(
    store: Store, accession_id: int, quantity_seeds: int, *, allow_untested: bool = False
) -> dict[str, object]:
    """How one order line would be picked, without reserving anything."""
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    accession = get_accession(store, accession_id)
    if accession.status != "active":
        raise RuleRefusedError(
            f"accession {accession.number} is {accession.status} and cannot be ordered"
        )
    picks: list[dict[str, object]] = []
    remaining = quantity
    for offer in _offers(store, accession_id):
        if remaining == 0:
            break
        if not offer["meets_floor"] and not (
            allow_untested and offer["germination_percent"] is None
        ):
            continue
        take = min(remaining, int(str(offer["quantity_seeds"])))
        picks.append({**offer, "allocated_seeds": take})
        remaining -= take
    return {
        "accession_id": accession.id,
        "accession_number": accession.number,
        "requested_seeds": quantity,
        "allocated_seeds": quantity - remaining,
        "shortfall_seeds": remaining,
        "picks": picks,
    }


@transactional
def create_order(
    store: Store,
    lines: list[tuple[int, int]],
    *,
    recipient_id: int,
    requested_date: str,
    purpose: str,
    code: str,
    shipping: str = "0",
    fee_per_item: str = "0",
    allow_partial: bool = False,
    allow_untested: bool = False,
) -> dict[str, object]:
    """Open a draft request with every line allocated to real lots.

    All lines are planned before anything is written; a shortfall
    refuses the whole order unless allow_partial, in which case the
    shortfall is reported as a backorder on the returned summary.
    """
    if not lines:
        raise ValidationError("an order needs at least one line (accession_id:quantity)")
    plans = [
        allocation_plan(store, accession_id, quantity, allow_untested=allow_untested)
        for accession_id, quantity in lines
    ]
    short = [plan for plan in plans if int(str(plan["shortfall_seeds"])) > 0]
    if short and not allow_partial:
        detail = ", ".join(
            f"{plan['accession_number']} short {plan['shortfall_seeds']}" for plan in short
        )
        raise RuleRefusedError(f"order cannot be filled from orderable stock: {detail}")
    if all(int(str(plan["allocated_seeds"])) == 0 for plan in plans):
        raise RuleRefusedError("order allocates no seed at all; nothing to open")
    request = create_request(
        store,
        code=code,
        recipient_id=recipient_id,
        purpose=purpose,
        requested_date=requested_date,
        fee_per_item=fee_per_item,
        shipping=shipping,
    )
    for plan in plans:
        picks = typing.cast(list[dict[str, object]], plan["picks"])
        for pick in picks:
            add_item(
                store,
                request.id,
                lot_id=int(str(pick["lot_id"])),
                quantity_seeds=int(str(pick["allocated_seeds"])),
            )
    summary = request_summary(store, request.id)
    summary["allocations"] = plans
    summary["backorder_seeds"] = sum(int(str(plan["shortfall_seeds"])) for plan in plans)
    return summary


def pick_list(store: Store, request_id: int) -> dict[str, object]:
    """What to pull from which chamber for one request, grouped for staff."""
    request = get_request(store, request_id)
    if request.status in ("draft", "rejected", "cancelled"):
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; picking starts after submission"
        )
    rows = store.query_dicts(
        "SELECT item.lot_id AS lot_id, lot.code AS lot_code,"
        " acc.number AS accession_number, item.quantity_seeds AS quantity_seeds,"
        " lot.container_type AS container_type,"
        " lot.thousand_seed_weight_g AS thousand_seed_weight_g,"
        " COALESCE(ch.code, '(no chamber)') AS chamber_code"
        " FROM distribution_items AS item"
        " JOIN seed_lots AS lot ON lot.id = item.lot_id"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " LEFT JOIN chambers AS ch ON ch.id = lot.chamber_id"
        " WHERE item.request_id = ? ORDER BY chamber_code, lot.code",
        (request_id,),
    )
    weight = 0.0
    weighed = 0
    for row in rows:
        tsw = row["thousand_seed_weight_g"]
        row["estimated_weight_g"] = (
            round(int(str(row["quantity_seeds"])) * float(str(tsw)) / 1000.0, 2)
            if tsw is not None
            else None
        )
        if row["estimated_weight_g"] is not None:
            weight += float(str(row["estimated_weight_g"]))
            weighed += 1
    return {
        "request_id": request.id,
        "request_code": request.code,
        "status": request.status,
        "picks": rows,
        "total_seeds": sum(int(str(row["quantity_seeds"])) for row in rows),
        "estimated_weight_g": round(weight, 2) if weighed == len(rows) and rows else None,
        "chambers": sorted({str(row["chamber_code"]) for row in rows}),
    }


@transactional
def record_shipment(
    store: Store,
    *,
    code: str,
    request_id: int,
    carrier: str = "",
    tracking_reference: str = "",
    dispatched_date: str | None = None,
    expected_date: str | None = None,
    packages: int = 1,
    weight_grams: float | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> Shipment:
    """Dispatch an approved request as a tracked parcel.

    The request transition runs in the same transaction, so MTA,
    payment, phytosanitary, and permit refusals roll the shipment
    record back with them -- no parcel exists for seed that did
    not legally leave.
    """
    competency.require_for_operation(store, "dispatch_shipment")
    request = get_request(store, request_id)
    if request.status != "approved":
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; only approved requests dispatch"
        )
    dispatched = (
        validation.parse_past_date("dispatched_date", dispatched_date, today)
        if dispatched_date
        else validation.resolve_today(today)
    )
    expected = validation.optional_date("expected_date", expected_date)
    if expected is not None and expected < dispatched:
        raise ValidationError("expected_date is before dispatched_date")
    values = {
        **validation.field_values(
            "carrier:opt120 tracking_reference:opt120 packages:int1 notes:opt",
            carrier=carrier,
            tracking_reference=tracking_reference,
            packages=packages,
            notes=notes,
        ),
        "request_id": request_id,
        "status": "dispatched",
        "dispatched_date": dispatched.isoformat(),
        "expected_date": expected.isoformat() if expected else None,
        "delivered_date": None,
        "weight_grams": validation.optional_number(
            "weight_grams", weight_grams, minimum=0.01, maximum=1_000_000.0
        ),
    }
    shipment_id = store.create_coded_record(
        "shipments", code, values, "shipment", "shipment.dispatch", "shipment"
    )
    transition_request(store, request_id, "shipped", today=dispatched)
    return get_shipment(store, shipment_id)


@transactional
def update_shipment(
    store: Store,
    shipment_id: int,
    status: str,
    *,
    delivered_date: str | None = None,
    today: datetime.date | None = None,
) -> Shipment:
    """Track a parcel; delivery confirms the request as received."""
    target = validation.require_choice("status", status, declarations.SHIPMENT_STATUSES)
    shipment = get_shipment(store, shipment_id)
    validation.require_transition(
        "shipment", shipment.code, shipment.status, target, declarations.SHIPMENT_TRANSITIONS
    )
    delivered = None
    if target == "delivered":
        delivered = (
            validation.parse_past_date("delivered_date", delivered_date, today)
            if delivered_date
            else validation.resolve_today(today)
        )
        if delivered < shipment.dispatched_date:
            raise ValidationError("delivered_date is before dispatched_date")
    store.execute(
        "UPDATE shipments SET status = ?, delivered_date = ? WHERE id = ?",
        (target, delivered.isoformat() if delivered else None, shipment_id),
    )
    store.audit("shipment.transition", "shipment", shipment_id, f"{shipment.status} -> {target}")
    if target == "delivered":
        transition_request(store, shipment.request_id, "received", today=delivered)
    return get_shipment(store, shipment_id)


def overdue_deliveries(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Parcels past their expected delivery date and still travelling."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT ship.id AS shipment_id, ship.code AS code, ship.carrier AS carrier,"
        " ship.tracking_reference AS tracking_reference, ship.status AS status,"
        " ship.dispatched_date AS dispatched_date, ship.expected_date AS expected_date,"
        " req.code AS request_code"
        " FROM shipments AS ship"
        " JOIN distribution_requests AS req ON req.id = ship.request_id"
        " WHERE ship.status IN ('dispatched','in_transit')"
        " AND ship.expected_date IS NOT NULL AND ship.expected_date < ?"
        " ORDER BY ship.expected_date, ship.code",
        (as_of.isoformat(),),
    )
    for row in rows:
        expected = datetime.date.fromisoformat(str(row["expected_date"]))
        row["days_overdue"] = (as_of - expected).days
    return rows


def order_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    overdue = overdue_deliveries(store, today=today)
    attention = validation.attention_lines(
        (len(overdue), "{n} shipment(s) overdue for delivery"),
        (
            store.count("shipments", "status IN ('returned','lost')"),
            "{n} shipment(s) returned or lost",
        ),
    )
    return validation.dashboard(
        attention,
        as_of=validation.resolve_today(today).isoformat(),
        requests_by_status=store.grouped_counts("distribution_requests", "status"),
        shipments_by_status=store.grouped_counts("shipments", "status"),
        catalogue_accessions=len(catalogue(store, limit=10000)),
        overdue_deliveries=overdue,
    )
