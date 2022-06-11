"""CLI handlers for permits and invoicing: spec, dispatch, format.

Expiring permits and overdue invoices exit 1 while any need action;
forecast and aging are planning views and always exit 0.
"""

from sementa import cli_support as cli
from sementa import invoices, permits

_PERMIT = (
    (
        "create",
        "record an issued permit",
        "--code! --type!@PERMIT_TYPES>permit_type --issuing-authority! --country! --issued-date!"
        " --expiry-date! --mission-id:int --accession-id:int --request-id:int --conditions=",
    ),
    ("list", "list permits", "--type@PERMIT_TYPES>permit_type --status@PERMIT_STATUSES ...page"),
    (
        "status",
        "suspend, revoke, or reinstate a permit",
        "permit_id:int status@PERMIT_STATUSES ...reason",
    ),
    ("expiring", "permits expiring soon (exit 1 if any)", "--within-days=30:int"),
    ("stats", "permit load by type and status"),
    ("forecast", "permit expiries by month", "--months=12:int"),
)
_INVOICE = (
    (
        "issue",
        "issue an invoice for a request total",
        "--code! --request-id!:int --issued-date! --due-date! ...notes",
    ),
    ("list", "list invoices", "--status@INVOICE_STATUSES --request-id:int ...page"),
    ("show", "show an invoice with payments and balance", "invoice_id:int"),
    (
        "pay",
        "record a payment against an invoice",
        "invoice_id:int --paid-date! --amount!~usd --method!@PAYMENT_METHODS --reference=",
    ),
    ("void", "void an unpaid invoice", "invoice_id:int --reason!"),
    ("overdue", "unsettled invoices past due (exit 1 if any)"),
    ("receivables", "outstanding receivables, current vs overdue"),
    ("aging", "open balances by age band"),
)

_PERMIT_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        permits.create_permit,
        "code permit_type issuing_authority country issued_date expiry_date mission_id "
        "accession_id request_id conditions",
    ),
    "list": cli.listing(permits.list_permits, by="permit_type", pos="status limit offset"),
    "status": cli.record(permits.set_permit_status, "reason", by="permit_id", pos="status"),
    "expiring": cli.flagged_answer(permits.expiring_permits, "within_days"),
    "forecast": cli.answer(permits.renewal_forecast, "months"),
    "stats": cli.answer(permits.permit_summary, ""),
}
_INVOICE_HANDLERS: dict[str, cli.Handler] = {
    "issue": cli.record(invoices.issue_invoice, "code request_id issued_date due_date notes"),
    "list": cli.listing(invoices.list_invoices, by="status", pos="request_id limit offset"),
    "show": cli.answer(invoices.invoice_summary, by="invoice_id"),
    "pay": cli.record(
        invoices.record_payment, "paid_date amount method reference", by="invoice_id"
    ),
    "void": cli.record(invoices.void_invoice, "reason", by="invoice_id"),
    "overdue": cli.flagged_answer(invoices.overdue_invoices, ""),
    "aging": cli.answer(invoices.aging_buckets, ""),
    "receivables": cli.answer(invoices.receivables_summary, ""),
}

PERMIT = cli.Group("permit", "collecting, import, and export permits", _PERMIT, _PERMIT_HANDLERS)
INVOICE = cli.Group("invoice", "distribution invoicing and payments", _INVOICE, _INVOICE_HANDLERS)
