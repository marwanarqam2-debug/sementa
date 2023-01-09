"""CLI handlers for safety duplication: spec, dispatch, format.

Coverage exits 1 while active accessions exist in only one place,
and overdue exits 1 while partner verifications are past their
interval; both are designed to gate a scheduled check.
"""

import argparse

from sementa import cli_support as cli
from sementa import safety
from sementa.store import Store

_SAFETY_COMMANDS = (
    (
        "add-site",
        "register a partner site",
        "--code! --name! --country! --contact-email= --agreement-status=pending@AGREEMENT_STATUSES"
        " --storage-conditions=",
    ),
    ("sites", "list partner sites", "--agreement-status@AGREEMENT_STATUSES ...page"),
    (
        "site-agreement",
        "set a site's agreement status",
        "site_id:int agreement_status@AGREEMENT_STATUSES",
    ),
    (
        "plan",
        "plan a safety deposit",
        "--code! --accession-id!:int --lot-id!:int --site-id!:int --quantity-seeds!:int"
        " --agreement-reference=",
    ),
    (
        "list",
        "list safety deposits",
        "--status@DEPOSIT_STATUSES --accession-id:int --site-id:int ...page",
    ),
    ("show", "show one deposit with site and accession", "deposit_id:int"),
    ("ship", "ship a planned deposit", "deposit_id:int --shipped-date!"),
    ("store", "confirm partner storage", "deposit_id:int --stored-date!"),
    ("verify", "record partner verification", "deposit_id:int --verified-date!"),
    (
        "return",
        "return a deposit into a fresh lot",
        "deposit_id:int --new-lot-code! --chamber-id:int",
    ),
    ("lost", "mark a deposit lost", "deposit_id:int --reason!"),
    ("cancel", "cancel a planned deposit", "deposit_id:int --reason!"),
    ("coverage", "safety coverage across active accessions"),
    ("overdue", "deposits overdue verification (exit 1 if any)", "--interval-years=5:int"),
)


def _coverage(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    coverage = safety.safety_coverage(store)
    return cli.flagged(coverage, when=bool(coverage["without_deposit"]))


_SAFETY_HANDLERS: dict[str, cli.Handler] = {
    "add-site": cli.record(
        safety.create_site, "code name country contact_email agreement_status storage_conditions"
    ),
    "sites": cli.listing(safety.list_sites, "limit offset", by="agreement_status"),
    "site-agreement": cli.record(safety.set_site_agreement, by="site_id", pos="agreement_status"),
    "plan": cli.record(
        safety.plan_deposit, "code accession_id lot_id site_id quantity_seeds agreement_reference"
    ),
    "list": cli.listing(safety.list_deposits, "accession_id site_id limit offset", by="status"),
    "show": cli.answer(safety.deposit_summary, by="deposit_id"),
    "ship": cli.record(safety.ship_deposit, "shipped_date", by="deposit_id"),
    "store": cli.record(safety.confirm_stored, "stored_date", by="deposit_id"),
    "verify": cli.record(safety.verify_deposit, "verified_date", by="deposit_id"),
    "return": cli.record(safety.return_deposit, "new_lot_code chamber_id", by="deposit_id"),
    "lost": cli.record(safety.mark_lost, "reason", by="deposit_id"),
    "cancel": cli.record(safety.cancel_deposit, "reason", by="deposit_id"),
    "coverage": _coverage,
    "overdue": cli.flagged_answer(safety.overdue_verifications, "interval_years"),
}


GROUP = cli.Group(
    "safety", "safety duplication at partner sites", _SAFETY_COMMANDS, _SAFETY_HANDLERS
)
