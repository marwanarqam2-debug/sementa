"""CLI handlers for partner agreements: spec, dispatch, format.

Expiring, coverage, and dashboard are negative answers (exit 1
while instruments need renewal or parties are uncovered), matching
the report convention used across the CLI.
"""

import argparse

from sementa import agreements
from sementa import cli_support as cli
from sementa.store import Store

_COMMANDS = (
    (
        "add",
        "record a partner agreement",
        "--code! --party-kind!@AGREEMENT_PARTY_KINDS --party-id!:int --kind!@AGREEMENT_KINDS"
        " --reference= --status=draft@draft|signed --signed-date --expiry-date --terms=",
    ),
    (
        "list",
        "list partner agreements",
        "--status@PARTNER_AGREEMENT_STATUSES --party-kind@AGREEMENT_PARTY_KINDS"
        " --kind@AGREEMENT_KINDS ...page",
    ),
    ("show", "show one agreement", "agreement_id:int"),
    ("sign", "sign a draft agreement", "agreement_id:int --signed-date! --expiry-date"),
    ("terminate", "terminate an agreement with reason", "agreement_id:int --reason!"),
    (
        "renew",
        "renew a signed or expired agreement",
        "agreement_id:int --code! --signed-date! --expiry-date --reference=",
    ),
    ("party", "agreements for one party", "party_kind@AGREEMENT_PARTY_KINDS party_id:int"),
    ("expiring", "signed agreements expiring soon (exit 1 if any)", "--within-days=90:int"),
    ("expire-overdue", "close signed agreements past expiry (exit 1 if any)"),
    ("coverage", "parties without a live agreement (exit 1 if any)"),
    (
        "dashboard",
        "agreement counts, expiry, coverage (exit 1 if attention)",
        "--within-days=90:int",
    ),
)


def _add(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    agreement = agreements.create_agreement(
        store,
        terms_summary=args.terms,
        **cli.pick(args, "code party_kind party_id kind reference status signed_date expiry_date"),
    )
    return cli.record_result(agreement)


def _coverage(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    coverage = agreements.agreement_coverage(store)
    return cli.flagged(coverage, when=bool(coverage["uncovered_total"]))


def _dashboard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = agreements.agreement_dashboard(store, within_days=args.within_days)
    return cli.flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, cli.Handler] = {
    "add": _add,
    "list": cli.listing(agreements.list_agreements, "status party_kind kind limit offset"),
    "show": cli.record(agreements.get_agreement, by="agreement_id"),
    "sign": cli.record(agreements.sign_agreement, "signed_date expiry_date", by="agreement_id"),
    "terminate": cli.record(agreements.terminate_agreement, "reason", by="agreement_id"),
    "renew": cli.record(
        agreements.renew_agreement, "code signed_date expiry_date reference", by="agreement_id"
    ),
    "party": cli.listing(agreements.party_agreements, by="party_kind", pos="party_id"),
    "expiring": cli.flagged_answer(agreements.expiring_agreements, "within_days"),
    "expire-overdue": lambda s, a: cli.flagged(
        [agreement.as_dict() for agreement in agreements.expire_overdue(s)]
    ),
    "coverage": _coverage,
    "dashboard": _dashboard,
}


GROUP = cli.Group("agreement", "partner agreements", _COMMANDS, _HANDLERS)
