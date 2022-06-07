"""CLI handlers for safety duplication: spec, dispatch, format."""

from __future__ import annotations

import argparse

from sementa import safety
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

_COMMANDS = (
    cmd(
        "add-site",
        "register a partner site",
        "--code! --name! --country! --contact-email="
        " --agreement-status=pending@AGREEMENT_STATUSES --storage-conditions=",
    ),
    cmd("sites", "list partner sites", "--agreement-status@AGREEMENT_STATUSES ...page"),
    cmd(
        "site-agreement",
        "set a site's agreement status",
        "site_id:int agreement_status@AGREEMENT_STATUSES",
    ),
    cmd(
        "plan",
        "plan a safety deposit",
        "--code! --accession-id!:int --lot-id!:int --site-id!:int"
        " --quantity-seeds!:int --agreement-reference=",
    ),
    cmd(
        "list",
        "list safety deposits",
        "--status@DEPOSIT_STATUSES --accession-id:int --site-id:int ...page",
    ),
    cmd("show", "show one deposit with site and accession", "deposit_id:int"),
    cmd("ship", "ship a planned deposit", "deposit_id:int --shipped-date!"),
    cmd("store", "confirm partner storage", "deposit_id:int --stored-date!"),
    cmd("verify", "record partner verification", "deposit_id:int --verified-date!"),
    cmd(
        "return",
        "return a deposit into a fresh lot",
        "deposit_id:int --new-lot-code! --chamber-id:int",
    ),
    cmd("lost", "mark a deposit lost", "deposit_id:int --reason!"),
    cmd("cancel", "cancel a planned deposit", "deposit_id:int --reason!"),
    cmd("coverage", "safety coverage across active accessions"),
    cmd("overdue", "deposits overdue verification (exit 1 if any)", "--interval-years=5:int"),
)


def add_safety_commands(subparsers: Subparsers) -> None:
    add_group(
        subparsers, "safety", "safety duplication at partner sites", "safety_command", _COMMANDS
    )


def _coverage(store: Store, args: argparse.Namespace) -> HandlerResult:
    coverage = safety.safety_coverage(store)
    return flagged(coverage, when=bool(coverage["without_deposit"]))


_HANDLERS: dict[str, Handler] = {
    "add-site": lambda s, a: record_result(
        safety.create_site(
            s, **pick(a, "code name country contact_email agreement_status storage_conditions")
        )
    ),
    "sites": lambda s, a: listing_payload(
        safety.list_sites(s, a.agreement_status, a.limit, a.offset)
    ),
    "site-agreement": lambda s, a: record_result(
        safety.set_site_agreement(s, a.site_id, a.agreement_status)
    ),
    "plan": lambda s, a: record_result(
        safety.plan_deposit(
            s, **pick(a, "code accession_id lot_id site_id quantity_seeds agreement_reference")
        )
    ),
    "list": lambda s, a: listing_payload(
        safety.list_deposits(s, a.status, a.accession_id, a.site_id, a.limit, a.offset)
    ),
    "show": lambda s, a: (safety.deposit_summary(s, a.deposit_id), 0),
    "ship": lambda s, a: record_result(
        safety.ship_deposit(s, a.deposit_id, shipped_date=a.shipped_date)
    ),
    "store": lambda s, a: record_result(
        safety.confirm_stored(s, a.deposit_id, stored_date=a.stored_date)
    ),
    "verify": lambda s, a: record_result(
        safety.verify_deposit(s, a.deposit_id, verified_date=a.verified_date)
    ),
    "return": lambda s, a: record_result(
        safety.return_deposit(s, a.deposit_id, new_lot_code=a.new_lot_code, chamber_id=a.chamber_id)
    ),
    "lost": lambda s, a: record_result(safety.mark_lost(s, a.deposit_id, reason=a.reason)),
    "cancel": lambda s, a: record_result(safety.cancel_deposit(s, a.deposit_id, reason=a.reason)),
    "coverage": _coverage,
    "overdue": lambda s, a: flagged(
        safety.overdue_verifications(s, interval_years=a.interval_years)
    ),
}


def handle_safety(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.safety_command, _HANDLERS, store, args)
