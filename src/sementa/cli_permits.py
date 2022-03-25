"""CLI handlers for permits and invoicing: parse, call, format."""

from __future__ import annotations

import argparse

from sementa import declarations, invoices, permits
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
from sementa.store import Store


def add_permit_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    group = subparsers.add_parser("permit", help="collecting, import, and export permits")
    sub = group.add_subparsers(dest="permit_command", required=True)
    permit_create = sub.add_parser("create", help="record an issued permit")
    permit_create.add_argument("--code", required=True)
    permit_create.add_argument(
        "--type", required=True, choices=declarations.PERMIT_TYPES, dest="permit_type"
    )
    permit_create.add_argument("--issuing-authority", required=True)
    permit_create.add_argument("--country", required=True)
    permit_create.add_argument("--issued-date", required=True)
    permit_create.add_argument("--expiry-date", required=True)
    permit_create.add_argument("--mission-id", type=int)
    permit_create.add_argument("--accession-id", type=int)
    permit_create.add_argument("--request-id", type=int)
    permit_create.add_argument("--conditions", default="")
    permit_listing = sub.add_parser("list", help="list permits")
    permit_listing.add_argument("--type", choices=declarations.PERMIT_TYPES, dest="permit_type")
    permit_listing.add_argument("--status", choices=declarations.PERMIT_STATUSES)
    add_pagination_arguments(permit_listing)
    permit_status = sub.add_parser("status", help="suspend, revoke, or reinstate a permit")
    permit_status.add_argument("permit_id", type=int)
    permit_status.add_argument("status", choices=declarations.PERMIT_STATUSES)
    permit_status.add_argument("--reason", default="")
    expiring = sub.add_parser("expiring", help="permits expiring soon (exit 1 if any)")
    expiring.add_argument("--within-days", type=int, default=30)
    sub.add_parser("stats", help="permit load by type and status")
    forecast = sub.add_parser("forecast", help="permit expiries by month")
    forecast.add_argument("--months", type=int, default=12)

    billing = subparsers.add_parser("invoice", help="distribution invoicing and payments")
    bill = billing.add_subparsers(dest="invoice_command", required=True)
    invoice_issue = bill.add_parser("issue", help="issue an invoice for a request total")
    invoice_issue.add_argument("--code", required=True)
    invoice_issue.add_argument("--request-id", required=True, type=int)
    invoice_issue.add_argument("--issued-date", required=True)
    invoice_issue.add_argument("--due-date", required=True)
    invoice_issue.add_argument("--notes", default="")
    invoice_listing = bill.add_parser("list", help="list invoices")
    invoice_listing.add_argument("--status", choices=declarations.INVOICE_STATUSES)
    invoice_listing.add_argument("--request-id", type=int)
    add_pagination_arguments(invoice_listing)
    invoice_show = bill.add_parser("show", help="show an invoice with payments and balance")
    invoice_show.add_argument("invoice_id", type=int)
    pay = bill.add_parser("pay", help="record a payment against an invoice")
    pay.add_argument("invoice_id", type=int)
    pay.add_argument("--paid-date", required=True)
    pay.add_argument("--amount", required=True, help="USD amount, exact cents")
    pay.add_argument("--method", required=True, choices=declarations.PAYMENT_METHODS)
    pay.add_argument("--reference", default="")
    void = bill.add_parser("void", help="void an unpaid invoice")
    void.add_argument("invoice_id", type=int)
    void.add_argument("--reason", required=True)
    bill.add_parser("overdue", help="unsettled invoices past due (exit 1 if any)")
    bill.add_parser("receivables", help="outstanding receivables, current vs overdue")
    bill.add_parser("aging", help="open balances by age band")


def handle_permit(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.permit_command
    if command == "create":
        permit = permits.create_permit(
            store,
            code=args.code,
            permit_type=args.permit_type,
            issuing_authority=args.issuing_authority,
            country=args.country,
            issued_date=args.issued_date,
            expiry_date=args.expiry_date,
            mission_id=args.mission_id,
            accession_id=args.accession_id,
            request_id=args.request_id,
            conditions=args.conditions,
        )
        return record_result(permit)
    if command == "list":
        permit_rows = permits.list_permits(
            store, args.permit_type, args.status, args.limit, args.offset
        )
        return listing_payload(permit_rows)
    if command == "status":
        return record_result(
            permits.set_permit_status(store, args.permit_id, args.status, reason=args.reason)
        )
    if command == "expiring":
        expiring = permits.expiring_permits(store, within_days=args.within_days)
        return expiring, 1 if expiring else 0
    if command == "forecast":
        return permits.renewal_forecast(store, months=args.months), 0
    return permits.permit_summary(store), 0


def handle_invoice(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.invoice_command
    if command == "issue":
        invoice = invoices.issue_invoice(
            store,
            code=args.code,
            request_id=args.request_id,
            issued_date=args.issued_date,
            due_date=args.due_date,
            notes=args.notes,
        )
        return record_result(invoice)
    if command == "list":
        invoice_rows = invoices.list_invoices(
            store, args.status, args.request_id, args.limit, args.offset
        )
        return listing_payload(invoice_rows)
    if command == "show":
        return invoices.invoice_summary(store, args.invoice_id), 0
    if command == "pay":
        return record_result(
            invoices.record_payment(
                store,
                args.invoice_id,
                paid_date=args.paid_date,
                amount=args.amount,
                method=args.method,
                reference=args.reference,
            )
        )
    if command == "void":
        return record_result(invoices.void_invoice(store, args.invoice_id, reason=args.reason))
    if command == "overdue":
        overdue = invoices.overdue_invoices(store)
        return overdue, 1 if overdue else 0
    if command == "aging":
        return invoices.aging_buckets(store), 0
    return invoices.receivables_summary(store), 0
