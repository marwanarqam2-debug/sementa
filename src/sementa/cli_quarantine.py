"""CLI handlers for quarantine cases and phyto certificates."""

from __future__ import annotations

import argparse

from sementa import declarations, phyto, quarantine, reports
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
from sementa.store import Store


def add_quarantine_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("quarantine", help="quarantine cases")
    sub = group.add_subparsers(dest="quarantine_command", required=True)
    open_case = sub.add_parser("open", help="open a case and quarantine the accession")
    open_case.add_argument("--code", required=True)
    open_case.add_argument("--accession-id", required=True, type=int)
    open_case.add_argument("--lot-id", type=int)
    open_case.add_argument("--reason", required=True, choices=declarations.QUARANTINE_REASONS)
    open_case.add_argument("--organism", default="")
    open_case.add_argument("--inspector", required=True)
    open_case.add_argument("--opened-date", required=True)
    open_case.add_argument("--notes", default="")
    quarantine_cases_parser = sub.add_parser("list", help="list quarantine cases")
    quarantine_cases_parser.add_argument("--status", choices=declarations.QUARANTINE_STATUSES)
    quarantine_cases_parser.add_argument("--accession-id", type=int)
    add_pagination_arguments(quarantine_cases_parser)
    case_show = sub.add_parser("show", help="show a case with inspections and treatments")
    case_show.add_argument("case_id", type=int)
    inspect = sub.add_parser("inspect", help="record an inspection")
    inspect.add_argument("case_id", type=int)
    inspect.add_argument("--inspection-date", required=True)
    inspect.add_argument("--inspector", required=True)
    inspect.add_argument("--method", required=True, choices=declarations.INSPECTION_METHODS)
    inspect.add_argument("--result", required=True, choices=declarations.INSPECTION_RESULTS)
    inspect.add_argument("--findings", default="")
    treat = sub.add_parser("treat", help="record a treatment")
    treat.add_argument("case_id", type=int)
    treat.add_argument("--treatment-date", required=True)
    treat.add_argument(
        "--type", required=True, choices=declarations.TREATMENT_TYPES, dest="treatment_type"
    )
    treat.add_argument("--details", required=True)
    treat.add_argument("--applied-by", required=True)
    treat.add_argument("--withholding-days", type=int, default=0)
    clear = sub.add_parser("clear", help="clear a case on a negative inspection")
    clear.add_argument("case_id", type=int)
    clear.add_argument("--cleared-date", required=True)
    condemn = sub.add_parser("condemn", help="condemn the material in a case")
    condemn.add_argument("case_id", type=int)
    condemn.add_argument("--reason", required=True)
    condemn.add_argument("--closed-date", required=True)
    stale = sub.add_parser("stale", help="open cases ageing unresolved (exit 1 if any)")
    stale.add_argument("--older-than-days", type=int, default=90)
    sub.add_parser("stats", help="quarantine case load and clearance rate")

    cert = subparsers.add_parser("phyto", help="phytosanitary certificates")
    cert_sub = cert.add_subparsers(dest="phyto_command", required=True)
    phyto_issue = cert_sub.add_parser("issue", help="record an issued certificate")
    phyto_issue.add_argument("--code", required=True)
    phyto_issue.add_argument("--request-id", required=True, type=int)
    phyto_issue.add_argument("--issuing-authority", required=True)
    phyto_issue.add_argument("--issued-date", required=True)
    phyto_issue.add_argument("--expiry-date", required=True)
    certs = cert_sub.add_parser("list", help="list certificates")
    certs.add_argument("--request-id", type=int)
    add_pagination_arguments(certs)
    revoke = cert_sub.add_parser("revoke", help="revoke a certificate")
    revoke.add_argument("certificate_id", type=int)
    revoke.add_argument("--reason", required=True)
    expiring = cert_sub.add_parser("expiring", help="certificates expiring soon")
    expiring.add_argument("--within-days", type=int, default=14)


def handle_quarantine(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.quarantine_command
    if command == "open":
        case = quarantine.open_case(
            store,
            code=args.code,
            accession_id=args.accession_id,
            lot_id=args.lot_id,
            reason=args.reason,
            organism=args.organism,
            inspector=args.inspector,
            opened_date=args.opened_date,
            notes=args.notes,
        )
        return record_result(case)
    if command == "list":
        cases = quarantine.list_cases(
            store, args.status, args.accession_id, args.limit, args.offset
        )
        return listing_payload(cases)
    if command == "show":
        return quarantine.case_summary(store, args.case_id), 0
    if command == "inspect":
        inspection = quarantine.record_inspection(
            store,
            args.case_id,
            inspection_date=args.inspection_date,
            inspector=args.inspector,
            method=args.method,
            result=args.result,
            findings=args.findings,
        )
        return record_result(inspection)
    if command == "treat":
        treatment = quarantine.record_treatment(
            store,
            args.case_id,
            treatment_date=args.treatment_date,
            treatment_type=args.treatment_type,
            details=args.details,
            applied_by=args.applied_by,
            withholding_days=args.withholding_days,
        )
        return record_result(treatment)
    if command == "clear":
        return record_result(
            quarantine.clear_case(store, args.case_id, cleared_date=args.cleared_date)
        )
    if command == "condemn":
        return record_result(
            quarantine.condemn_case(
                store, args.case_id, reason=args.reason, closed_date=args.closed_date
            )
        )
    if command == "stats":
        return reports.quarantine_summary(store), 0
    stale = quarantine.stale_cases(store, older_than_days=args.older_than_days)
    return stale, 1 if stale else 0


def handle_phyto(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.phyto_command == "issue":
        certificate = phyto.issue_certificate(
            store,
            code=args.code,
            request_id=args.request_id,
            issuing_authority=args.issuing_authority,
            issued_date=args.issued_date,
            expiry_date=args.expiry_date,
        )
        return record_result(certificate)
    if args.phyto_command == "list":
        certificates = phyto.list_certificates(
            store, request_id=args.request_id, limit=args.limit, offset=args.offset
        )
        return listing_payload(certificates)
    if args.phyto_command == "expiring":
        expiring = phyto.expiring_certificates(store, within_days=args.within_days)
        return expiring, 1 if expiring else 0
    return record_result(phyto.revoke_certificate(store, args.certificate_id, reason=args.reason))
