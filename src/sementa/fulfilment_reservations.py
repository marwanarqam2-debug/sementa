"""Stock reservations: time-boxed holds fencing seed for one request.

A hold says this seed is spoken for while paperwork settles, so
later reservations and other requests' backorder fills draw only
on what holds leave free. The holder is never blocked by its own
hold, because consuming or filling against it is the point. Holds
end by release with a reason, by consumption when the request
ships, or by expiry in the fulfilment sweep -- never by quietly
lingering past their date while other requesters wait.
Holds exist because paperwork is slower than seed. Material
transfer agreements, payments, and import permits take weeks,
while another requester with finished paperwork could legitimately
take the same lot tomorrow. A reservation fences seed for the
request whose paperwork is moving, with an expiry that forces a
decision when it stops moving. Caps are computed against free
seed, never lot totals, because held seed promised twice is the
exact failure reservations exist to prevent. One live hold per
lot and request keeps the fence readable: topping up is a release
and a new hold with a fresh reason, not a silent extension.
Consumption requires an approved or shipped request because seed
leaving before approval would bypass the commitment point every
other distribution path respects. The sweep closes lapsed holds
and overdue waits together because they are the same management
moment: promises whose dates passed, reviewed in one pass, with
released seed immediately visible to allocation re-runs. Until
the sweep runs, lapsed records still block, so a late fill or a
late consumption is a visible choice rather than a race between
a curator and a cron job nobody remembered scheduling.
Reservation caps are computed at placement and rechecked by the
free-seed arithmetic every later claim uses, so lot quantity
adjustments, discards, and other holds cannot quietly overdraw a
lot. A hold on a discarded lot is refused at placement and
flagged in reports if discard happens later, because fencing seed
that no longer exists protects nobody and blocks everybody.
Expiry dates are required, never open-ended: a hold without a
date is a permanent allocation wearing temporary clothing, and
the queue behind it deserves a decision date. Default duration
follows the paperwork horizon most agreements need, and extending
is release plus a new hold with a fresh reason, so the register
shows how many times seed was fenced and why. Consumption by
request closes every live hold for that request together, since
dispatch is one parcel event, while single-hold consumption
exists for partial shipments recorded deliberately. Released seed
returns to the pool immediately and allocation re-runs should
follow, because the next wait in queue may now be coverable.
Hold reasons are read by strangers: the next curator, an auditor,
a partner asking why seed they need is fenced. Reasons therefore
name the paperwork, trial, or shipment the hold protects, not
internal shorthand. Release reasons teach sizing: holds released
because paperwork stalled, quantities shrank, or substitutes were
accepted each point at a different planning correction. Consumed
holds close with the shipment reference in audit detail so parcel
contents can be traced back to fences that protected them.
Expired holds return seed to the pool in the sweep report by
quantity, letting allocation re-runs start from a number rather
than a hope. A reservation is never extended silently; release
and re-hold keeps the count of fences visible in history.
Reservation pressure is a planning signal before it is a problem:
lots approaching full pressure are where allocation arguments,
paperwork chases, and regeneration decisions concentrate. Holds
placed for trial windows deserve expiry aligned to sowing dates,
not administrative convenience, because seed fenced past its
planting window protects a parcel nobody can use this season.
Releasing such holds early, with the requester told plainly, is
better fulfilment than consuming them into a late shipment.
Sweep timing is policy, not housekeeping. Weekly sweeps with
previews read by a named owner keep lapses visible while recovery
is cheap; monthly sweeps turn expiry into archaeology. Sweeping
before allocation rounds matters most, because released seed
changes what allocation can honestly promise that day. Sweep
results are reported by quantity as well as count, since ten
small holds and one large hold returning to the pool are
different planning events wearing the same record count.
Hold placement checks request liveness, lot liveness, free seed,
one-live-hold, reason, and expiry together because each check
alone has a bypass the others catch. A live request holding seed
from a discarded lot, a dead request holding live seed, and a
second hold quietly doubling a fence are all promises the queue
behind them cannot see until allocation fails. Release and expiry
return seed to the pool with reasons that distinguish paperwork
stalls, quantity changes, substitute acceptance, and simple
forgetting, because each cause has a different prevention.
Consumption records shipment linkage so parcel contents trace to
fences that protected them through paperwork delays.
Free-seed arithmetic excludes the holder's own hold only where
the holder is the claimant, because a request filling against its
own fence is the intended path while every other request must
see that seed as spoken for. Exclusion is by request, not by
curator or recipient, since promises attach to requests with
their own agreements and deadlines. Reports state held and free
without exclusion so pressure readings stay comparable.
"""

import datetime

from sementa import declarations, validation
from sementa.distribution import DistributionRequest, get_request
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.fulfilment import (
    StockReservation,
    _require_open_request,
    free_quantity,
    get_reservation,
    held_quantity,
    list_backorders,
    list_reservations,
)
from sementa.lots import get_lot, require_live_lot
from sementa.store import Store, transactional

_CONSUMABLE_REQUEST_STATUSES = ("approved", "shipped", "received")


@transactional
def reserve_stock(
    store: Store,
    *,
    code: str,
    lot_id: int,
    request_id: int,
    quantity_seeds: int,
    reason: str,
    held_date: str | datetime.date | None = None,
    expires_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> StockReservation:
    """Hold lot seed for one request until an expiry date."""
    request = _require_open_request(store, request_id, "a stock reservation")
    lot = require_live_lot(get_lot(store, lot_id), suffix=" and cannot be reserved")
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    held = (
        validation.parse_past_date("held_date", held_date, today)
        if held_date is not None
        else validation.resolve_today(today)
    )
    expires = validation.optional_date("expires_date", expires_date) or (
        held + datetime.timedelta(days=declarations.FULFILMENT_RESERVATION_DEFAULT_DAYS)
    )
    if expires <= held:
        raise ValidationError(f"expires_date {expires} must fall after held_date {held}")
    duplicate = store.fetch_one(
        "SELECT code FROM stock_reservations WHERE lot_id = ? AND request_id = ?"
        " AND status = 'held'",
        (lot_id, request_id),
    )
    if duplicate is not None:
        raise ConflictError(
            f"lot {lot.code} already held for request {request.code}"
            f" under reservation {duplicate['code']}"
        )
    free = free_quantity(store, lot_id)
    if quantity > free:
        raise RuleRefusedError(
            f"lot {lot.code} has {free} seed free to reserve ({lot.quantity_seeds} in lot,"
            f" {held_quantity(store, lot_id)} held); reservation of {quantity} refused"
        )
    values = validation.field_values("reason:reason notes:opt", reason=reason, notes=notes)
    reservation_id = store.create_coded_record(
        "stock_reservations",
        code,
        {
            **values,
            "lot_id": lot_id,
            "request_id": request_id,
            "quantity_reserved": quantity,
            "status": "held",
            "held_date": held.isoformat(),
            "expires_date": expires.isoformat(),
            "closed_reason": "",
        },
        "stock reservation",
        "fulfilment.reserve",
        "stock_reservation",
    )
    return get_reservation(store, reservation_id)


def _close_reservation(
    store: Store, reservation: StockReservation, target: str, closed_reason: str
) -> StockReservation:
    store.transition_record(
        "stock_reservations",
        reservation,
        target,
        declarations.FULFILMENT_RESERVATION_TRANSITIONS,
        label="stock reservation",
        action=f"fulfilment.reservation_{target}",
        entity="stock_reservation",
        detail=closed_reason,
        extra={"closed_reason": closed_reason},
    )
    return get_reservation(store, reservation.id)


@transactional
def release_reservation(store: Store, reservation_id: int, *, reason: str = "") -> StockReservation:
    """Give held seed back to the pool before its expiry."""
    wording = validation.optional_text("reason", reason, max_length=300)
    return _close_reservation(
        store, get_reservation(store, reservation_id), "released", wording or "released by curator"
    )


def _require_consumable(store: Store, request_id: int) -> DistributionRequest:
    request = get_request(store, request_id)
    if request.status not in _CONSUMABLE_REQUEST_STATUSES:
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; holds consume at dispatch,"
            " after approval"
        )
    return request


@transactional
def consume_reservation(store: Store, reservation_id: int) -> StockReservation:
    """Close one hold because its seed is leaving on the request."""
    reservation = get_reservation(store, reservation_id)
    request = _require_consumable(store, reservation.request_id)
    return _close_reservation(
        store, reservation, "consumed", f"consumed for request {request.code} dispatch"
    )


@transactional
def consume_request_reservations(store: Store, request_id: int) -> dict[str, object]:
    """Consume every live hold on a request, as dispatch should."""
    request = _require_consumable(store, request_id)
    held = list_reservations(store, request_id=request_id, status="held", limit=10000)
    for reservation in held:
        _close_reservation(
            store, reservation, "consumed", f"consumed for request {request.code} dispatch"
        )
    return {
        "request_id": request.id,
        "request_code": request.code,
        "consumed": [reservation.code for reservation in held],
        "quantity_consumed": sum(r.quantity_reserved for r in held),
    }


@transactional
def sweep_expired(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Close lapsed holds and overdue backorders in one pass."""
    as_of = validation.resolve_today(today)
    lapsed = [
        r for r in list_reservations(store, status="held", limit=10000) if r.expires_date < as_of
    ]
    for reservation in lapsed:
        _close_reservation(
            store,
            reservation,
            "expired",
            f"hold expired {reservation.expires_date}; seed returned to the pool",
        )
    overdue = [
        b
        for b in list_backorders(store, limit=10000)
        if b.is_open and b.needed_by is not None and b.needed_by < as_of
    ]
    for backorder in overdue:
        wording = (
            f"needed-by {backorder.needed_by} passed with"
            f" {backorder.remaining_seeds} seed unfilled"
        )
        store.transition_record(
            "backorders",
            backorder,
            "expired",
            declarations.FULFILMENT_BACKORDER_TRANSITIONS,
            label="backorder",
            action="fulfilment.backorder_expired",
            entity="backorder",
            detail=wording,
            extra={"closed_reason": wording},
        )
    return {
        "as_of": as_of.isoformat(),
        "reservations_expired": [r.code for r in lapsed],
        "quantity_released": sum(r.quantity_reserved for r in lapsed),
        "backorders_expired": [b.code for b in overdue],
        "quantity_unfilled": sum(b.remaining_seeds for b in overdue),
    }


__all__ = [
    "consume_request_reservations",
    "consume_reservation",
    "release_reservation",
    "reserve_stock",
    "sweep_expired",
]
