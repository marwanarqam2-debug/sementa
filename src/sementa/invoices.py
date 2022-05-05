"""Invoicing for distribution requests: bills, payments, arrears.

An invoice snapshots the request total at issue time (fees can be
renegotiated later; the bill the recipient saw must not move).
Payments are rows, so partial payment is a sum, not a status someone
typed. The request's payment_status is kept in step by this module:
paid exactly when the invoice is settled, never by hand while a live
invoice exists. Money is integer USD cents throughout.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.distribution import get_request, list_items
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_child_lister, make_getter, make_lister

LIVE_INVOICE_STATUSES = ("draft", "issued", "partially_paid", "paid")


@dataclasses.dataclass(frozen=True)
class Invoice(TimestampedRecord):
    code: str
    request_id: int
    issued_date: datetime.date
    due_date: datetime.date
    amount_cents: int
    status: str
    notes: str


@dataclasses.dataclass(frozen=True)
class InvoicePayment(TimestampedRecord):
    invoice_id: int
    paid_date: datetime.date
    amount_cents: int
    method: str
    reference: str


def issue_invoice(
    store: Store,
    *,
    code: str,
    request_id: int,
    issued_date: str,
    due_date: str,
    notes: str = "",
    today: datetime.date | None = None,
) -> Invoice:
    issued = validation.parse_past_date("issued_date", issued_date, today)
    due = validation.parse_date("due_date", due_date)
    validation.require_date_order("issued_date", issued, "due_date", due)
    with store.transaction():
        request = get_request(store, request_id)
        if request.status in ("draft", "rejected", "cancelled"):
            raise RuleRefusedError(
                f"request {request.code} is {request.status}; nothing to invoice yet"
            )
        if request.payment_status == "waived":
            raise RuleRefusedError(f"request {request.code} payment was waived; no invoice")
        live = store.fetch_one(
            "SELECT code FROM invoices WHERE request_id = ? AND status != 'void'",
            (request_id,),
        )
        if live is not None:
            raise ConflictError(f"request {request.code} already has live invoice {live['code']}")
        amount = request.total_cents(len(list_items(store, request_id)))
        if amount <= 0:
            raise RuleRefusedError(f"request {request.code} total is zero; waive, do not invoice")
        values = {
            "request_id": request_id,
            "issued_date": issued.isoformat(),
            "due_date": due.isoformat(),
            "amount_cents": amount,
            "status": "issued",
            "notes": validation.optional_text("notes", notes, max_length=500),
        }
        invoice_id = store.create_coded_record("invoices", code, values, "invoice", "invoice.issue")
    return get_invoice(store, invoice_id)


get_invoice = make_getter("invoices", "invoice", Invoice)


list_invoices = make_lister(
    "invoices",
    Invoice,
    "due_date, code, id",
    {"status": declarations.INVOICE_STATUSES, "request_id": None},
)


payments_for = make_child_lister(
    "invoice_payments",
    InvoicePayment,
    "invoices",
    "invoice",
    "invoice_id",
    "paid_date, id",
)


def paid_cents(store: Store, invoice_id: int) -> int:
    row = store.fetch_one(
        "SELECT COALESCE(SUM(amount_cents), 0) AS paid FROM invoice_payments"
        " WHERE invoice_id = ?",
        (invoice_id,),
    )
    return int(row["paid"]) if row is not None else 0


def record_payment(
    store: Store,
    invoice_id: int,
    *,
    paid_date: str,
    amount: str,
    method: str,
    reference: str = "",
    today: datetime.date | None = None,
) -> Invoice:
    paid_on = validation.parse_past_date("paid_date", paid_date, today)
    cents = validation.parse_money_cents("amount", amount)
    if cents <= 0:
        raise ValidationError("payment amount must be positive")
    channel = validation.require_choice("method", method, declarations.PAYMENT_METHODS)
    with store.transaction():
        invoice = get_invoice(store, invoice_id)
        if invoice.status not in ("issued", "partially_paid"):
            raise RuleRefusedError(f"invoice {invoice.code} is {invoice.status}; no payment due")
        if paid_on < invoice.issued_date:
            raise ValidationError(f"paid_date {paid_on} predates issue {invoice.issued_date}")
        already = paid_cents(store, invoice_id)
        if already + cents > invoice.amount_cents:
            raise ValidationError(
                f"payment {validation.format_money(cents)} exceeds balance"
                f" {validation.format_money(invoice.amount_cents - already)}"
                f" on invoice {invoice.code}"
            )
        store.insert(
            "invoice_payments",
            {
                "invoice_id": invoice_id,
                "paid_date": paid_on.isoformat(),
                "amount_cents": cents,
                "method": channel,
                "reference": validation.optional_text("reference", reference, max_length=120),
            },
        )
        settled = already + cents == invoice.amount_cents
        new_status = "paid" if settled else "partially_paid"
        store.update_field("invoices", "status", new_status, invoice_id)
        if settled:
            store.execute(
                "UPDATE distribution_requests SET payment_status = 'paid' WHERE id = ?",
                (invoice.request_id,),
            )
        store.audit(
            "invoice.payment",
            "invoice",
            invoice_id,
            f"{validation.format_money(cents)} via {channel} -> {new_status}",
        )
    return get_invoice(store, invoice_id)


def void_invoice(store: Store, invoice_id: int, *, reason: str) -> Invoice:
    note = validation.require_reason(reason)
    with store.transaction():
        store.require_privileged("void an invoice")
        invoice = get_invoice(store, invoice_id)
        if invoice.status == "void":
            raise ConflictError(f"invoice {invoice.code} is already void")
        if paid_cents(store, invoice_id) > 0:
            raise RuleRefusedError(f"invoice {invoice.code} has payments; refund before voiding")
        store.status_update("invoices", "void", invoice_id, "invoice.void", "invoice", note)
    return get_invoice(store, invoice_id)


def invoice_summary(store: Store, invoice_id: int) -> dict[str, object]:
    invoice = get_invoice(store, invoice_id)
    paid = paid_cents(store, invoice_id)
    summary = invoice.as_dict()
    summary["amount_usd"] = validation.format_money(invoice.amount_cents)
    summary["paid_cents"] = paid
    summary["balance_cents"] = invoice.amount_cents - paid
    summary["balance_usd"] = validation.format_money(invoice.amount_cents - paid)
    summary["request_code"] = get_request(store, invoice.request_id).code
    summary["payments"] = [payment.as_dict() for payment in payments_for(store, invoice_id)]
    return summary


def overdue_invoices(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Unsettled invoices past due, with age and balance, oldest first."""
    effective = validation.resolve_today(today)
    return store.query_dicts(
        "SELECT inv.code AS code, req.code AS request_code,"
        " inv.due_date AS due_date,"
        " CAST(julianday(?) - julianday(inv.due_date) AS INTEGER) AS days_overdue,"
        " inv.amount_cents - COALESCE((SELECT SUM(p.amount_cents)"
        "  FROM invoice_payments AS p WHERE p.invoice_id = inv.id), 0)"
        "  AS balance_cents"
        " FROM invoices AS inv"
        " JOIN distribution_requests AS req ON req.id = inv.request_id"
        " WHERE inv.status IN ('issued','partially_paid') AND inv.due_date < ?"
        " ORDER BY inv.due_date, inv.code",
        (effective.isoformat(), effective.isoformat()),
    )


def receivables_summary(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Outstanding receivables split current vs overdue, in cents."""
    effective = validation.resolve_today(today)
    row = store.fetch_one(
        "SELECT"
        " COALESCE(SUM(CASE WHEN due_date >= ? THEN balance ELSE 0 END), 0) AS current_cents,"
        " COALESCE(SUM(CASE WHEN due_date < ? THEN balance ELSE 0 END), 0) AS overdue_cents,"
        " COUNT(*) AS open_invoices"
        " FROM (SELECT inv.due_date AS due_date,"
        "  inv.amount_cents - COALESCE((SELECT SUM(p.amount_cents)"
        "   FROM invoice_payments AS p WHERE p.invoice_id = inv.id), 0) AS balance"
        "  FROM invoices AS inv WHERE inv.status IN ('issued','partially_paid'))",
        (effective.isoformat(), effective.isoformat()),
    )
    current = int(row["current_cents"]) if row is not None else 0
    overdue = int(row["overdue_cents"]) if row is not None else 0
    return {
        "open_invoices": int(row["open_invoices"]) if row is not None else 0,
        "current_cents": current,
        "overdue_cents": overdue,
        "outstanding_cents": current + overdue,
        "outstanding_usd": validation.format_money(current + overdue),
    }


def aging_buckets(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Open balances by age band, the classic receivables ledger view.

    Bands are current (not yet due), 1-30, 31-60, 61-90, and over
    90 days past due; each band carries its invoice count and the
    outstanding cents, so collection effort can be aimed at the
    oldest money first.
    """
    effective = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT CASE"
        "  WHEN inv.due_date >= ? THEN 'current'"
        "  WHEN inv.due_date >= date(?, '-30 days') THEN '1_30'"
        "  WHEN inv.due_date >= date(?, '-60 days') THEN '31_60'"
        "  WHEN inv.due_date >= date(?, '-90 days') THEN '61_90'"
        "  ELSE 'over_90' END AS band,"
        " COUNT(*) AS invoices,"
        " SUM(inv.amount_cents - COALESCE((SELECT SUM(p.amount_cents)"
        "  FROM invoice_payments AS p WHERE p.invoice_id = inv.id), 0))"
        "  AS balance_cents"
        " FROM invoices AS inv"
        " WHERE inv.status IN ('issued','partially_paid')"
        " GROUP BY band",
        (effective.isoformat(),) * 4,
    )
    bands = {
        str(row["band"]): {
            "invoices": int(str(row["invoices"])),
            "balance_cents": int(str(row["balance_cents"])),
        }
        for row in rows
    }
    for band in ("current", "1_30", "31_60", "61_90", "over_90"):
        bands.setdefault(band, {"invoices": 0, "balance_cents": 0})
    return {
        "generated_on": effective.isoformat(),
        "bands": bands,
        "total_balance_cents": sum(band["balance_cents"] for band in bands.values()),
    }
