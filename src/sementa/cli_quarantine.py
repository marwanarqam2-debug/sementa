"""CLI handlers for quarantine cases and phyto certificates."""

from __future__ import annotations

import argparse

from sementa import phyto, quarantine, reports
from sementa.cli_support import (
    Handler,
    HandlerResult,
    Subparsers,
    add_group,
    cmd,
    dispatch,
    flagged,
    listing_payload,
    pick,
    record_result,
)
from sementa.store import Store

_QUARANTINE = (
    cmd(
        "open",
        "open a case and quarantine the accession",
        "--code! --accession-id!:int --lot-id:int --reason!@QUARANTINE_REASONS"
        " --organism= --inspector! --opened-date! ...notes",
    ),
    cmd("list", "list quarantine cases", "--status@QUARANTINE_STATUSES --accession-id:int ...page"),
    cmd("show", "show a case with inspections and treatments", "case_id:int"),
    cmd(
        "inspect",
        "record an inspection",
        "case_id:int --inspection-date! --inspector! --method!@INSPECTION_METHODS"
        " --result!@INSPECTION_RESULTS --findings=",
    ),
    cmd(
        "treat",
        "record a treatment",
        "case_id:int --treatment-date! --type!@TREATMENT_TYPES>treatment_type"
        " --details! --applied-by! --withholding-days=0:int",
    ),
    cmd("clear", "clear a case on a negative inspection", "case_id:int --cleared-date!"),
    cmd("condemn", "condemn the material in a case", "case_id:int --reason! --closed-date!"),
    cmd("stale", "open cases ageing unresolved (exit 1 if any)", "--older-than-days=90:int"),
    cmd("stats", "quarantine case load and clearance rate"),
)
_PHYTO = (
    cmd(
        "issue",
        "record an issued certificate",
        "--code! --request-id!:int --issuing-authority! --issued-date! --expiry-date!",
    ),
    cmd("list", "list certificates", "--request-id:int ...page"),
    cmd("revoke", "revoke a certificate", "certificate_id:int --reason!"),
    cmd("expiring", "certificates expiring soon", "--within-days=14:int"),
)


def add_quarantine_commands(subparsers: Subparsers) -> None:
    add_group(subparsers, "quarantine", "quarantine cases", "quarantine_command", _QUARANTINE)
    add_group(subparsers, "phyto", "phytosanitary certificates", "phyto_command", _PHYTO)


_QUARANTINE_HANDLERS: dict[str, Handler] = {
    "open": lambda s, a: record_result(
        quarantine.open_case(
            s, **pick(a, "code accession_id lot_id reason organism inspector opened_date notes")
        )
    ),
    "list": lambda s, a: listing_payload(
        quarantine.list_cases(s, a.status, a.accession_id, a.limit, a.offset)
    ),
    "show": lambda s, a: (quarantine.case_summary(s, a.case_id), 0),
    "inspect": lambda s, a: record_result(
        quarantine.record_inspection(
            s, a.case_id, **pick(a, "inspection_date inspector method result findings")
        )
    ),
    "treat": lambda s, a: record_result(
        quarantine.record_treatment(
            s,
            a.case_id,
            **pick(a, "treatment_date treatment_type details applied_by withholding_days"),
        )
    ),
    "clear": lambda s, a: record_result(
        quarantine.clear_case(s, a.case_id, cleared_date=a.cleared_date)
    ),
    "condemn": lambda s, a: record_result(
        quarantine.condemn_case(s, a.case_id, reason=a.reason, closed_date=a.closed_date)
    ),
    "stats": lambda s, a: (reports.quarantine_summary(s), 0),
    "stale": lambda s, a: flagged(quarantine.stale_cases(s, older_than_days=a.older_than_days)),
}
_PHYTO_HANDLERS: dict[str, Handler] = {
    "issue": lambda s, a: record_result(
        phyto.issue_certificate(
            s, **pick(a, "code request_id issuing_authority issued_date expiry_date")
        )
    ),
    "list": lambda s, a: listing_payload(
        phyto.list_certificates(s, **pick(a, "request_id limit offset"))
    ),
    "expiring": lambda s, a: flagged(phyto.expiring_certificates(s, within_days=a.within_days)),
    "revoke": lambda s, a: record_result(
        phyto.revoke_certificate(s, a.certificate_id, reason=a.reason)
    ),
}


def handle_quarantine(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.quarantine_command, _QUARANTINE_HANDLERS, store, args)


def handle_phyto(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.phyto_command, _PHYTO_HANDLERS, store, args)
