"""Distribution requests: seed leaving the collection, under rules.

Lifecycle: draft -> submitted -> approved -> shipped -> received,
with rejection and cancellation exits. Approval is the commitment
point: it checks every item against live state (lot quantity,
accession status, latest viability against the distribution floor,
donor agreement, recipient standing) and deducts the seed in the
same transaction. Cancelling an approved request returns the seed.
Shipment additionally requires a signed material transfer agreement
(MTA) and settled payment (paid or explicitly waived). Fees are
integer USD cents; totals are derived, never stored.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.distribution_rules import check_approvable, move_seed
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot
from sementa.parties import get_recipient
from sementa.permits import valid_permit_for
from sementa.phyto import valid_certificate_for
from sementa.records import Record, TimestampedRecord, record_from_row
from sementa.store import Store, make_child_lister, make_code_getter, make_getter, make_lister


@dataclasses.dataclass(frozen=True)
class DistributionRequest(TimestampedRecord):
    code: str
    recipient_id: int
    purpose: str
    status: str
    mta_reference: str
    mta_status: str
    fee_per_item_cents: int
    shipping_cents: int
    payment_status: str
    waiver_reason: str
    requested_date: datetime.date
    shipped_date: datetime.date | None

    def total_cents(self, item_count: int) -> int:
        return item_count * self.fee_per_item_cents + self.shipping_cents

    def as_dict(self, item_count: int | None = None) -> dict[str, object]:
        data = super().as_dict()
        if item_count is not None:
            data["item_count"] = item_count
            data["total_cents"] = self.total_cents(item_count)
            data["total_usd"] = validation.format_money(self.total_cents(item_count))
        return data


@dataclasses.dataclass(frozen=True)
class DistributionItem(Record):
    request_id: int
    lot_id: int
    quantity_seeds: int


def create_request(
    store: Store,
    *,
    code: str,
    recipient_id: int,
    purpose: str,
    requested_date: str,
    fee_per_item: str = "0",
    shipping: str = "0",
    today: datetime.date | None = None,
) -> DistributionRequest:
    requested = validation.parse_past_date("requested_date", requested_date, today)
    values = {
        "recipient_id": validation.require_int("recipient_id", recipient_id, minimum=1),
        "purpose": validation.require_choice(
            "purpose", purpose, declarations.DISTRIBUTION_PURPOSES
        ),
        "status": "draft",
        "mta_reference": "",
        "mta_status": "none",
        "fee_per_item_cents": validation.parse_money_cents("fee_per_item", fee_per_item),
        "shipping_cents": validation.parse_money_cents("shipping", shipping),
        "payment_status": "unpaid",
        "waiver_reason": "",
        "requested_date": requested.isoformat(),
        "shipped_date": None,
    }
    with store.transaction():
        recipient = get_recipient(store, recipient_id)
        if recipient.status != "active":
            raise RuleRefusedError(f"recipient {recipient.code} is {recipient.status}")
        request_id = store.create_coded_record(
            "distribution_requests",
            code,
            values,
            "distribution request",
            "distribution.create",
            "distribution_request",
        )
    return get_request(store, request_id)


get_request = make_getter("distribution_requests", "distribution request", DistributionRequest)


get_request_by_code = make_code_getter(
    "distribution_requests", "distribution request", DistributionRequest
)


list_requests = make_lister(
    "distribution_requests",
    DistributionRequest,
    "requested_date, code, id",
    {"status": declarations.REQUEST_STATUSES, "recipient_id": None},
)


list_items = make_child_lister(
    "distribution_items",
    DistributionItem,
    "distribution_requests",
    "distribution request",
    "request_id",
    "id",
)


def _draft_request(store: Store, request_id: int) -> DistributionRequest:
    """The request, refusing item changes once it leaves draft."""
    request = get_request(store, request_id)
    if request.status != "draft":
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; items change only in draft"
        )
    return request


def add_item(
    store: Store, request_id: int, *, lot_id: int, quantity_seeds: int
) -> DistributionItem:
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    with store.transaction():
        request = _draft_request(store, request_id)
        lot = get_lot(store, lot_id)
        require_live_lot(lot, suffix=" and cannot be distributed")
        if quantity > lot.quantity_seeds:
            raise ValidationError(
                f"quantity {quantity} exceeds lot {lot.code} stock {lot.quantity_seeds}"
            )
        duplicate = store.fetch_one(
            "SELECT id FROM distribution_items WHERE request_id = ? AND lot_id = ?",
            (request_id, lot_id),
        )
        if duplicate is not None:
            raise ConflictError(f"lot {lot.code} is already on request {request.code}")
        item_id = store.insert(
            "distribution_items",
            {"request_id": request_id, "lot_id": lot_id, "quantity_seeds": quantity},
        )
        store.audit(
            "distribution.add_item",
            "distribution_request",
            request_id,
            f"lot={lot.code} quantity={quantity}",
        )
    row = store.require_row("distribution item", "distribution_items", item_id)
    return record_from_row(DistributionItem, row)


def remove_item(store: Store, request_id: int, item_id: int) -> None:
    with store.transaction():
        _draft_request(store, request_id)
        item = record_from_row(
            DistributionItem, store.require_row("distribution item", "distribution_items", item_id)
        )
        if item.request_id != request_id:
            raise NotFoundError("distribution item", item_id)
        store.execute("DELETE FROM distribution_items WHERE id = ?", (item_id,))
        store.audit(
            "distribution.remove_item", "distribution_request", request_id, f"item={item_id}"
        )


def transition_request(
    store: Store,
    request_id: int,
    new_status: str,
    *,
    waiver_reason: str = "",
    today: datetime.date | None = None,
) -> DistributionRequest:
    target = validation.require_choice("status", new_status, declarations.REQUEST_STATUSES)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    effective_today = validation.resolve_today(today)
    with store.transaction():
        request = get_request(store, request_id)
        validation.require_transition(
            "request", request.code, request.status, target, declarations.REQUEST_TRANSITIONS
        )
        if target == "approved":
            store.require_privileged("approve a distribution request")
            store.require_segregated("approve", request_id, "distribution.create")
        elif target == "rejected" or (target == "cancelled" and request.status == "approved"):
            store.require_privileged(f"move a distribution request to {target}")
        if target == "submitted" and not list_items(store, request_id):
            raise RuleRefusedError(f"request {request.code} has no items to submit")
        if target == "approved":
            check_approvable(store, request, list_items(store, request_id), waiver)
            move_seed(store, list_items(store, request_id), sign=-1)
            if waiver:
                store.execute(
                    "UPDATE distribution_requests SET waiver_reason = ? WHERE id = ?",
                    (waiver, request_id),
                )
        if target == "cancelled" and request.status == "approved":
            move_seed(store, list_items(store, request_id), sign=+1)
        if target == "shipped":
            if request.mta_status != "signed":
                raise RuleRefusedError(
                    f"request {request.code} cannot ship without a signed MTA"
                    f" (status: {request.mta_status})"
                )
            if request.payment_status == "unpaid":
                raise RuleRefusedError(
                    f"request {request.code} cannot ship while payment is unpaid"
                )
            recipient = get_recipient(store, request.recipient_id)
            if (
                recipient.country
                and valid_certificate_for(store, request_id, effective_today) is None
            ):
                raise RuleRefusedError(
                    f"request {request.code} ships to {recipient.country} without a"
                    " valid phytosanitary certificate"
                )
            if (
                recipient.country
                and valid_permit_for(store, "export", "request_id", request_id, effective_today)
                is None
            ):
                raise RuleRefusedError(
                    f"request {request.code} ships to {recipient.country} without a"
                    " valid export permit"
                )
            store.execute(
                "UPDATE distribution_requests SET shipped_date = ? WHERE id = ?",
                (effective_today.isoformat(), request_id),
            )
        store.execute(
            "UPDATE distribution_requests SET status = ? WHERE id = ?", (target, request_id)
        )
        store.audit(
            "distribution.transition",
            "distribution_request",
            request_id,
            f"{request.status} -> {target}",
        )
    return get_request(store, request_id)


def set_mta(store: Store, request_id: int, *, reference: str, status: str) -> DistributionRequest:
    target = validation.require_choice("mta_status", status, declarations.MTA_STATUSES)
    mta_reference = validation.optional_text("mta_reference", reference, max_length=120)
    if target == "signed" and not mta_reference:
        raise ValidationError("a signed MTA needs its reference")
    with store.transaction():
        request = get_request(store, request_id)
        if request.status in ("shipped", "received", "rejected", "cancelled"):
            raise RuleRefusedError(f"request {request.code} is {request.status}; MTA is frozen")
        store.execute(
            "UPDATE distribution_requests SET mta_reference = ?, mta_status = ? WHERE id = ?",
            (mta_reference, target, request_id),
        )
        store.audit(
            "distribution.mta",
            "distribution_request",
            request_id,
            f"{request.mta_status} -> {target} ref={mta_reference}",
        )
    return get_request(store, request_id)


def set_payment(store: Store, request_id: int, payment_status: str) -> DistributionRequest:
    target = validation.require_choice(
        "payment_status", payment_status, declarations.PAYMENT_STATUSES
    )
    with store.transaction():
        if target == "waived":
            store.require_privileged("waive a distribution payment")
        request = get_request(store, request_id)
        if request.status in ("shipped", "received", "rejected", "cancelled"):
            raise RuleRefusedError(f"request {request.code} is {request.status}; payment is frozen")
        live_invoice = store.fetch_one(
            "SELECT code FROM invoices WHERE request_id = ? AND status != 'void'",
            (request_id,),
        )
        if live_invoice is not None:
            raise RuleRefusedError(
                f"request {request.code} is billed on invoice {live_invoice['code']};"
                " record payment against the invoice"
            )
        if request.payment_status == target:
            raise ConflictError(f"request {request.code} payment is already {target}")
        store.execute(
            "UPDATE distribution_requests SET payment_status = ? WHERE id = ?", (target, request_id)
        )
        store.audit(
            "distribution.payment",
            "distribution_request",
            request_id,
            f"{request.payment_status} -> {target} total="
            f"{validation.format_money(request.total_cents(len(list_items(store, request_id))))}",
        )
    return get_request(store, request_id)


def request_summary(store: Store, request_id: int) -> dict[str, object]:
    request = get_request(store, request_id)
    items = list_items(store, request_id)
    summary = request.as_dict(item_count=len(items))
    summary["items"] = [item.as_dict() for item in items]
    summary["total_seeds"] = sum(item.quantity_seeds for item in items)
    return summary
