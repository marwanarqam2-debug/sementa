"""Seed destruction: condemned material ended provably, never binned.

A seed bank accumulates material it must not keep: lots that no
longer germinate, packets a quarantine officer has condemned,
duplicates far beyond any safety margin, accessions formally
removed from the collection. Tipping such seed into ordinary waste
risks germination where it fell, infection where it landed, and a
register that cannot say what became of it. This module makes
destruction a witnessed, certified act instead. An order states the
reason and the method; items name the lots and seed counts; someone
other than the requester approves; someone other than the requester
watches it carried out; a certificate reference closes the file.

The separations are the substance, not ceremony:

- Approval needs an approver who is not the requester, compared
  case-insensitively, and a scheduled date to approve against. The
  date may be named at request time or supplied at approval, but an
  approved order without one would be permission without a plan.
- Items attach only while an order is requested or approved. Once
  seed has been destroyed the manifest is history, and history does
  not accept extra lines. One line per lot per order, and a line
  never claims more seed than the lot holds -- checked when the
  line is added and again at execution, because stock moves.
- Execution needs at least one item, a witness who is not the
  requester, and an executed date that has actually happened. It
  may fall before or after the scheduled date; the variance stays
  on the record rather than being tidied away.
- Certification needs the certificate reference itself. Executed
  without it is a claim awaiting its paperwork, and the reports
  keep naming it until the reference lands.
- Rejection and cancellation keep their reasons appended to the
  notes, so a refused or abandoned order still explains itself to
  whoever finds the seed still sitting in the vault.

Executing an order does not decrement lot quantities or discard
lots: stock corrections stay with the recorded lot adjustments and
discards that own them, and a partial destruction leaves the
remainder's fate to those tools. This module proves what was
destroyed, by whom, and under whose eyes.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import (
    make_child_lister,
    make_code_getter,
    make_getter,
    make_lister,
)


class DestructionOrder(TimestampedRecord):
    """One authorised ending of seed, from request to certificate."""

    code: str
    reason: str
    method: str
    requested_by: str
    approved_by: str | None
    scheduled_date: datetime.date | None
    executed_date: datetime.date | None
    witness: str | None
    certificate_reference: str | None
    status: str
    notes: str

    @property
    def awaiting_approval(self) -> bool:
        """Asked for, not yet judged by a second person."""
        return self.status == "requested"

    @property
    def awaiting_execution(self) -> bool:
        """Approved and dated; the seed is still physically present."""
        return self.status == "approved"

    @property
    def awaiting_certificate(self) -> bool:
        """Destroyed in fact, unproven on paper until certified."""
        return self.status == "executed"

    @property
    def terminal(self) -> bool:
        """Certified, rejected, or cancelled: no further moves exist."""
        return self.status in declarations.DESTRUCTION_TERMINAL_STATUSES

    @property
    def schedule_variance_days(self) -> int | None:
        """Executed minus scheduled; negative means it ran early."""
        if self.executed_date is None or self.scheduled_date is None:
            return None
        return (self.executed_date - self.scheduled_date).days

    DERIVED = (
        "awaiting_approval",
        "awaiting_execution",
        "awaiting_certificate",
        "terminal",
        "schedule_variance_days",
    )


class DestructionItem(TimestampedRecord):
    """One lot's contribution to an order, counted in seeds."""

    code: str
    order_id: int
    lot_id: int
    quantity_seeds: int
    notes: str


get_order = make_getter("destruction_orders", "destruction order", DestructionOrder)
get_order_by_code = make_code_getter("destruction_orders", "destruction order", DestructionOrder)
list_orders = make_lister(
    "destruction_orders",
    DestructionOrder,
    "scheduled_date, code, id",
    "status@DESTRUCTION_ORDER_STATUSES reason@DESTRUCTION_REASONS"
    " method@DESTRUCTION_METHODS requested_by approved_by",
)
get_item = make_getter("destruction_items", "destruction item", DestructionItem)
get_item_by_code = make_code_getter("destruction_items", "destruction item", DestructionItem)
list_items = make_lister(
    "destruction_items",
    DestructionItem,
    "code, id",
    "order_id lot_id",
)
order_items = make_child_lister(
    "destruction_items",
    DestructionItem,
    "destruction_orders",
    "destruction order",
    "order_id",
    "code, id",
)

_move_order = make_transition(
    "destruction_orders",
    declarations.DESTRUCTION_ORDER_TRANSITIONS,
    "destruction order",
    "destruction_order",
    get_order,
)


def effective_scheduled_date(
    order: DestructionOrder, scheduled_date: str | datetime.date | None
) -> datetime.date | None:
    """The date approval would commit: supplied date wins over stored."""
    if scheduled_date is not None:
        return validation.parse_date("scheduled_date", scheduled_date)
    return order.scheduled_date


def requested_on(order: DestructionOrder) -> datetime.date:
    """The day the request entered the register, from its stamp.

    There is deliberately no separate requested_date column to drift
    from the creation stamp; ageing queues read the stamp itself.
    """
    return datetime.date.fromisoformat(order.created_at[:10])


def items_by_order(store: Store, order_id: int) -> list[DestructionItem]:
    """One order's manifest lines, in code order."""
    return order_items(store, order_id)


def order_seed_total(store: Store, order_id: int) -> int:
    """Seeds named on one order's manifest, summed over its items."""
    return sum(item.quantity_seeds for item in order_items(store, order_id))


def open_orders(store: Store) -> list[DestructionOrder]:
    """Orders still owing a decision, an execution, or a certificate."""
    rows = [
        order
        for order in list_orders(store, limit=10000)
        if order.status not in declarations.DESTRUCTION_TERMINAL_STATUSES
    ]
    rows.sort(key=lambda order: (order.scheduled_date or requested_on(order), order.code))
    return rows


def approval_blockers(
    store: Store,
    order: DestructionOrder,
    *,
    approved_by: str = "",
    scheduled_date: str | datetime.date | None = None,
) -> list[str]:
    """Why this order cannot be approved as proposed, if it cannot.

    Shared by approval and its preview so rehearsal and refusal
    cannot disagree; an empty list means approval would land. The
    store argument keeps the signature uniform with the execution
    blockers, which do read the manifest.
    """
    blockers: list[str] = []
    if order.status != "requested":
        blockers.append(f"order is {order.status}; only a requested order can be approved")
    approver = approved_by.strip()
    if not approver:
        blockers.append("approved_by is required; approval is a named second person")
    elif approver.casefold() == order.requested_by.strip().casefold():
        blockers.append(
            f"{approver} requested this destruction and cannot approve it;"
            " approval needs another person"
        )
    effective = effective_scheduled_date(order, scheduled_date)
    if effective is None:
        blockers.append(
            "no scheduled_date on the order or the approval;"
            " an approved destruction needs a date to happen on"
        )
    return blockers


def execution_blockers(
    store: Store,
    order: DestructionOrder,
    *,
    witness: str = "",
    executed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> list[str]:
    """Why this order cannot be executed as proposed, if it cannot.

    Covers the empty manifest, the witness separation, a future
    execution date, and manifest lines the lots no longer cover --
    stock may have moved since approval, and destroying seed the
    register says is elsewhere would falsify the certificate.
    """
    blockers: list[str] = []
    if order.status != "approved":
        blockers.append(f"order is {order.status}; only an approved order can be executed")
    items = order_items(store, order.id)
    if not items:
        blockers.append("order has no items; there is no seed on the manifest to destroy")
    watcher = witness.strip()
    if not watcher:
        blockers.append("witness is required; unwitnessed destruction proves nothing")
    elif watcher.casefold() == order.requested_by.strip().casefold():
        blockers.append(
            f"{watcher} requested this destruction and cannot witness it;"
            " the witness must be another person"
        )
    if executed_date is not None:
        executed = validation.parse_date("executed_date", executed_date)
        if executed > validation.resolve_today(today):
            blockers.append(f"executed_date {executed} is in the future")
    for item in items:
        lot = get_lot(store, item.lot_id)
        if item.quantity_seeds > lot.quantity_seeds:
            blockers.append(
                f"item {item.code} claims {item.quantity_seeds} seeds of lot"
                f" {lot.code}, which now holds {lot.quantity_seeds}"
            )
    return blockers


@transactional
def request_order(
    store: Store,
    *,
    code: str,
    reason: str,
    method: str,
    requested_by: str,
    scheduled_date: str | datetime.date | None = None,
    notes: str = "",
) -> DestructionOrder:
    """Ask for seed to be destroyed, stating why and by what means.

    The scheduled date may wait until approval; everything else --
    reason, method, requester -- is fixed now, because approval
    judges exactly this proposal.
    """
    values = validation.field_values(
        "reason@DESTRUCTION_REASONS method@DESTRUCTION_METHODS"
        " requested_by:text120 scheduled_date:opt-date notes:opt",
        locals(),
    )
    order_id = store.create_coded_record(
        "destruction_orders",
        code,
        {
            **values,
            "approved_by": None,
            "executed_date": None,
            "witness": None,
            "certificate_reference": None,
            "status": "requested",
        },
        "destruction order",
        "disposal.order_requested",
        "destruction_order",
    )
    return get_order(store, order_id)


@transactional
def add_item(
    store: Store,
    *,
    code: str,
    order_id: int,
    lot_id: int,
    quantity_seeds: int,
    notes: str = "",
) -> DestructionItem:
    """Put one lot's seed on an order's manifest.

    Only while the order is requested or approved, one line per lot,
    and never more seed than the lot holds. A discarded lot is
    refused outright: its seed is already accounted as gone, and
    destroying it again would double-count the loss.
    """
    order = get_order(store, order_id)
    if order.status not in declarations.DESTRUCTION_ATTACHABLE_STATUSES:
        raise RuleRefusedError(
            f"destruction order {order.code} is {order.status};"
            " items attach only while an order is requested or approved"
        )
    lot = get_lot(store, lot_id)
    if lot.status == "discarded":
        raise RuleRefusedError(
            f"lot {lot.code} is discarded; its seed is already accounted as gone"
        )
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    if quantity > lot.quantity_seeds:
        raise ValidationError(
            f"quantity_seeds {quantity} exceeds lot {lot.code}" f" quantity {lot.quantity_seeds}"
        )
    if any(item.lot_id == lot_id for item in order_items(store, order_id)):
        raise ConflictError(
            f"lot {lot.code} is already on destruction order {order.code};"
            " amend the plan with a new order rather than a second line"
        )
    values = validation.field_values(
        "order_id:int1 lot_id:int1 quantity_seeds:int1 notes:opt",
        locals(),
    )
    item_id = store.create_coded_record(
        "destruction_items",
        code,
        values,
        "destruction item",
        "disposal.item_added",
        "destruction_item",
    )
    return get_item(store, item_id)


@transactional
def approve_order(
    store: Store,
    order_id: int,
    *,
    approved_by: str,
    scheduled_date: str | datetime.date | None = None,
) -> DestructionOrder:
    """A second person authorises the destruction, with a date set.

    The approver cannot be the requester however the name is spelt,
    and a scheduled date supplied here replaces any earlier one --
    approval is the moment the plan becomes a commitment.
    """
    order = get_order(store, order_id)
    approver = validation.require_text("approved_by", approved_by, max_length=120)
    blockers = approval_blockers(store, order, approved_by=approver, scheduled_date=scheduled_date)
    if blockers:
        raise RuleRefusedError(
            f"destruction order {order.code} cannot be approved: " + "; ".join(blockers)
        )
    effective = effective_scheduled_date(order, scheduled_date)
    if effective is None:  # approval_blockers already refused this
        raise RuleRefusedError(f"destruction order {order.code} has no scheduled_date")
    return _move_order(
        store,
        order,
        "approved",
        action="disposal.order_approved",
        detail=f"approved_by={approver} scheduled={effective}"
        f" items={len(order_items(store, order_id))}",
        extra={"approved_by": approver, "scheduled_date": effective.isoformat()},
    )


def _close_with_reason(
    store: Store, order_id: int, status: str, reason: str, *, detail_suffix: str = ""
) -> DestructionOrder:
    """Reject or cancel: reason recorded, manifest left standing."""
    order = get_order(store, order_id)
    recorded = validation.require_reason(reason)
    return _move_order(
        store,
        order,
        status,
        action=f"disposal.order_{status}",
        detail=recorded + detail_suffix,
        extra={"notes": validation.append_note(order.notes, f"{status}: {recorded}")},
    )


@transactional
def reject_order(store: Store, order_id: int, *, reason: str) -> DestructionOrder:
    """Refuse a request, keeping the grounds on the record.

    Only a requested order can be rejected; once approved, stopping
    the destruction is a cancellation, which says something different
    about how far the plan had travelled.
    """
    return _close_with_reason(store, order_id, "rejected", reason)


@transactional
def cancel_order(store: Store, order_id: int, *, reason: str) -> DestructionOrder:
    """Call a destruction off before it happens, reason on record.

    Available from requested and approved alike -- a duplicate lot
    turns out to be the last viable copy, the incinerator contract
    lapses. The manifest lines stay, showing what was spared.
    """
    return _close_with_reason(
        store,
        order_id,
        "cancelled",
        reason,
        detail_suffix=f" items={len(order_items(store, order_id))}",
    )


@transactional
def execute_order(
    store: Store,
    order_id: int,
    *,
    witness: str,
    executed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> DestructionOrder:
    """Record the destruction as done, watched by a named witness.

    The witness cannot be the requester, the date cannot be in the
    future, and the manifest cannot be empty or claim seed the lots
    no longer hold. Early and late executions both record honestly;
    the scheduled date stays for the variance.
    """
    order = get_order(store, order_id)
    watcher = validation.require_text("witness", witness, max_length=120)
    executed = validation.optional_past_date("executed_date", executed_date, today)
    blockers = execution_blockers(
        store, order, witness=watcher, executed_date=executed, today=today
    )
    if blockers:
        raise RuleRefusedError(
            f"destruction order {order.code} cannot be executed: " + "; ".join(blockers)
        )
    return _move_order(
        store,
        order,
        "executed",
        action="disposal.order_executed",
        detail=f"executed={executed} witness={watcher}"
        f" seeds={order_seed_total(store, order_id)}",
        extra={"executed_date": executed.isoformat(), "witness": watcher},
    )


@transactional
def certify_order(
    store: Store,
    order_id: int,
    *,
    certificate_reference: str,
    notes: str = "",
) -> DestructionOrder:
    """Close the file with the certificate that proves the act.

    The reference -- contractor certificate, quarantine release,
    internal destruction certificate number -- is required in full;
    an executed order without it remains an open claim in every
    report until this step lands.
    """
    order = get_order(store, order_id)
    reference = validation.require_text(
        "certificate_reference", certificate_reference, max_length=120
    )
    extra: dict[str, object] = {"certificate_reference": reference}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(order.notes, addition)
    return _move_order(
        store,
        order,
        "certified",
        action="disposal.order_certified",
        detail=f"certificate={reference}",
        extra=extra,
    )


__all__ = [
    "DestructionItem",
    "DestructionOrder",
    "add_item",
    "approval_blockers",
    "approve_order",
    "cancel_order",
    "certify_order",
    "execute_order",
    "execution_blockers",
    "get_item",
    "get_item_by_code",
    "get_order",
    "get_order_by_code",
    "items_by_order",
    "list_items",
    "list_orders",
    "open_orders",
    "order_items",
    "order_seed_total",
    "reject_order",
    "request_order",
    "requested_on",
]
