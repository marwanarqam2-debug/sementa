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
from sementa.lots import get_lot
from sementa.phyto import valid_certificate_for
from sementa.recipients import get_recipient
from sementa.records import Record, record_from_row, records_from_rows
from sementa.store import Store, utc_now


@dataclasses.dataclass(frozen=True)
class DistributionRequest(Record):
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
    created_at: str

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
    requested = validation.parse_date("requested_date", requested_date)
    effective_today = validation.resolve_today(today)
    if requested > effective_today:
        raise ValidationError(f"requested_date {requested} is in the future")
    values = {
        "code": validation.require_code("code", code),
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
        "created_at": utc_now(),
    }
    with store.transaction():
        recipient = get_recipient(store, recipient_id)
        if recipient.status != "active":
            raise RuleRefusedError(f"recipient {recipient.code} is {recipient.status}")
        request_id = store.create_coded_record(
            "distribution_requests",
            values,
            "distribution request",
            "distribution.create",
            "distribution_request",
        )
    return get_request(store, request_id)


def get_request(store: Store, request_id: int) -> DistributionRequest:
    return store.record(
        "distribution_requests", "distribution request", DistributionRequest, request_id
    )


def get_request_by_code(store: Store, code: str) -> DistributionRequest:
    return store.record_by_code(
        "distribution_requests", "distribution request", DistributionRequest, code
    )


def list_requests(
    store: Store,
    *,
    status: str | None = None,
    recipient_id: int | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[DistributionRequest]:
    return store.list_records(
        "distribution_requests",
        DistributionRequest,
        {
            "status": validation.optional_choice("status", status, declarations.REQUEST_STATUSES),
            "recipient_id": recipient_id,
        },
        "requested_date, code, id",
        limit,
        offset,
    )


def list_items(store: Store, request_id: int) -> list[DistributionItem]:
    get_request(store, request_id)
    rows = store.fetch_all(
        "SELECT * FROM distribution_items WHERE request_id = ? ORDER BY id", (request_id,)
    )
    return records_from_rows(DistributionItem, rows)


def add_item(
    store: Store, request_id: int, *, lot_id: int, quantity_seeds: int
) -> DistributionItem:
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    with store.transaction():
        request = get_request(store, request_id)
        if request.status != "draft":
            raise RuleRefusedError(
                f"request {request.code} is {request.status}; items change only in draft"
            )
        lot = get_lot(store, lot_id)
        if lot.status not in ("available", "reserved"):
            raise RuleRefusedError(f"lot {lot.code} is {lot.status} and cannot be distributed")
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
        request = get_request(store, request_id)
        if request.status != "draft":
            raise RuleRefusedError(
                f"request {request.code} is {request.status}; items change only in draft"
            )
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
        allowed = declarations.REQUEST_TRANSITIONS[request.status]
        if target not in allowed:
            raise RuleRefusedError(
                f"request {request.code} cannot move from {request.status} to {target}"
            )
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
        request = get_request(store, request_id)
        if request.status in ("shipped", "received", "rejected", "cancelled"):
            raise RuleRefusedError(f"request {request.code} is {request.status}; payment is frozen")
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
