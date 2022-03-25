"""CLI handlers for safety duplication: parse, call, format."""

from __future__ import annotations

import argparse

from sementa import declarations, safety
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
from sementa.store import Store


def add_safety_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    group = subparsers.add_parser("safety", help="safety duplication at partner sites")
    sub = group.add_subparsers(dest="safety_command", required=True)
    site = sub.add_parser("add-site", help="register a partner site")
    site.add_argument("--code", required=True)
    site.add_argument("--name", required=True)
    site.add_argument("--country", required=True)
    site.add_argument("--contact-email", default="")
    site.add_argument(
        "--agreement-status", default="pending", choices=declarations.AGREEMENT_STATUSES
    )
    site.add_argument("--storage-conditions", default="")
    sites = sub.add_parser("sites", help="list partner sites")
    sites.add_argument("--agreement-status", choices=declarations.AGREEMENT_STATUSES)
    add_pagination_arguments(sites)
    deposit_site_agreement = sub.add_parser("site-agreement", help="set a site's agreement status")
    deposit_site_agreement.add_argument("site_id", type=int)
    deposit_site_agreement.add_argument("agreement_status", choices=declarations.AGREEMENT_STATUSES)
    deposit_plan = sub.add_parser("plan", help="plan a safety deposit")
    deposit_plan.add_argument("--code", required=True)
    deposit_plan.add_argument("--accession-id", required=True, type=int)
    deposit_plan.add_argument("--lot-id", required=True, type=int)
    deposit_plan.add_argument("--site-id", required=True, type=int)
    deposit_plan.add_argument("--quantity-seeds", required=True, type=int)
    deposit_plan.add_argument("--agreement-reference", default="")
    safety_deposits_parser = sub.add_parser("list", help="list safety deposits")
    safety_deposits_parser.add_argument("--status", choices=declarations.DEPOSIT_STATUSES)
    safety_deposits_parser.add_argument("--accession-id", type=int)
    safety_deposits_parser.add_argument("--site-id", type=int)
    add_pagination_arguments(safety_deposits_parser)
    deposit_show = sub.add_parser("show", help="show one deposit with site and accession")
    deposit_show.add_argument("deposit_id", type=int)
    ship = sub.add_parser("ship", help="ship a planned deposit")
    ship.add_argument("deposit_id", type=int)
    ship.add_argument("--shipped-date", required=True)
    store_cmd = sub.add_parser("store", help="confirm partner storage")
    store_cmd.add_argument("deposit_id", type=int)
    store_cmd.add_argument("--stored-date", required=True)
    verify = sub.add_parser("verify", help="record partner verification")
    verify.add_argument("deposit_id", type=int)
    verify.add_argument("--verified-date", required=True)
    returned = sub.add_parser("return", help="return a deposit into a fresh lot")
    returned.add_argument("deposit_id", type=int)
    returned.add_argument("--new-lot-code", required=True)
    returned.add_argument("--chamber-id", type=int)
    lost = sub.add_parser("lost", help="mark a deposit lost")
    lost.add_argument("deposit_id", type=int)
    lost.add_argument("--reason", required=True)
    cancel = sub.add_parser("cancel", help="cancel a planned deposit")
    cancel.add_argument("deposit_id", type=int)
    cancel.add_argument("--reason", required=True)
    sub.add_parser("coverage", help="safety coverage across active accessions")
    overdue = sub.add_parser("overdue", help="deposits overdue verification (exit 1 if any)")
    overdue.add_argument("--interval-years", type=int, default=5)


def handle_safety(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.safety_command
    if command == "add-site":
        site = safety.create_site(
            store,
            code=args.code,
            name=args.name,
            country=args.country,
            contact_email=args.contact_email,
            agreement_status=args.agreement_status,
            storage_conditions=args.storage_conditions,
        )
        return record_result(site)
    if command == "sites":
        sites = safety.list_sites(store, args.agreement_status, args.limit, args.offset)
        return listing_payload(sites)
    if command == "site-agreement":
        return record_result(safety.set_site_agreement(store, args.site_id, args.agreement_status))
    if command == "plan":
        deposit = safety.plan_deposit(
            store,
            code=args.code,
            accession_id=args.accession_id,
            lot_id=args.lot_id,
            site_id=args.site_id,
            quantity_seeds=args.quantity_seeds,
            agreement_reference=args.agreement_reference,
        )
        return record_result(deposit)
    if command == "list":
        deposits = safety.list_deposits(
            store, args.status, args.accession_id, args.site_id, args.limit, args.offset
        )
        return listing_payload(deposits)
    if command == "show":
        return safety.deposit_summary(store, args.deposit_id), 0
    if command == "ship":
        return record_result(
            safety.ship_deposit(store, args.deposit_id, shipped_date=args.shipped_date)
        )
    if command == "store":
        return record_result(
            safety.confirm_stored(store, args.deposit_id, stored_date=args.stored_date)
        )
    if command == "verify":
        return record_result(
            safety.verify_deposit(store, args.deposit_id, verified_date=args.verified_date)
        )
    if command == "return":
        return record_result(
            safety.return_deposit(
                store, args.deposit_id, new_lot_code=args.new_lot_code, chamber_id=args.chamber_id
            )
        )
    if command == "lost":
        return record_result(safety.mark_lost(store, args.deposit_id, reason=args.reason))
    if command == "cancel":
        return record_result(safety.cancel_deposit(store, args.deposit_id, reason=args.reason))
    if command == "coverage":
        coverage = safety.safety_coverage(store)
        return coverage, 1 if coverage["without_deposit"] else 0
    overdue = safety.overdue_verifications(store, interval_years=args.interval_years)
    return overdue, 1 if overdue else 0
