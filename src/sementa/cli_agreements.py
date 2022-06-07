"""CLI handlers for partner agreements: spec, dispatch, format."""

from __future__ import annotations

import argparse

from sementa import agreements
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
        "add",
        "record a partner agreement",
        "--code! --party-kind!@AGREEMENT_PARTY_KINDS --party-id!:int --kind!@AGREEMENT_KINDS"
        " --reference= --status=draft@draft|signed --signed-date --expiry-date --terms=",
    ),
    cmd(
        "list",
        "list partner agreements",
        "--status@PARTNER_AGREEMENT_STATUSES --party-kind@AGREEMENT_PARTY_KINDS"
        " --kind@AGREEMENT_KINDS ...page",
    ),
    cmd("show", "show one agreement", "agreement_id:int"),
    cmd("sign", "sign a draft agreement", "agreement_id:int --signed-date! --expiry-date"),
    cmd("terminate", "terminate an agreement with reason", "agreement_id:int --reason!"),
    cmd(
        "renew",
        "renew a signed or expired agreement",
        "agreement_id:int --code! --signed-date! --expiry-date --reference=",
    ),
    cmd("party", "agreements for one party", "party_kind@AGREEMENT_PARTY_KINDS party_id:int"),
    cmd("expiring", "signed agreements expiring soon (exit 1 if any)", "--within-days=90:int"),
    cmd("expire-overdue", "close signed agreements past expiry (exit 1 if any)"),
    cmd("coverage", "parties without a live agreement (exit 1 if any)"),
    cmd(
        "dashboard",
        "agreement counts, expiry, coverage (exit 1 if attention)",
        "--within-days=90:int",
    ),
)


def add_agreement_commands(subparsers: Subparsers) -> None:
    add_group(subparsers, "agreement", "partner agreements", "agreement_command", _COMMANDS)


def _add(store: Store, args: argparse.Namespace) -> HandlerResult:
    agreement = agreements.create_agreement(
        store,
        terms_summary=args.terms,
        **pick(args, "code party_kind party_id kind reference status signed_date expiry_date"),
    )
    return record_result(agreement)


def _coverage(store: Store, args: argparse.Namespace) -> HandlerResult:
    coverage = agreements.agreement_coverage(store)
    return flagged(coverage, when=bool(coverage["uncovered_total"]))


def _dashboard(store: Store, args: argparse.Namespace) -> HandlerResult:
    dashboard = agreements.agreement_dashboard(store, within_days=args.within_days)
    return flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, Handler] = {
    "add": _add,
    "list": lambda s, a: listing_payload(
        agreements.list_agreements(s, **pick(a, "status party_kind kind limit offset"))
    ),
    "show": lambda s, a: record_result(agreements.get_agreement(s, a.agreement_id)),
    "sign": lambda s, a: record_result(
        agreements.sign_agreement(s, a.agreement_id, **pick(a, "signed_date expiry_date"))
    ),
    "terminate": lambda s, a: record_result(
        agreements.terminate_agreement(s, a.agreement_id, reason=a.reason)
    ),
    "renew": lambda s, a: record_result(
        agreements.renew_agreement(
            s, a.agreement_id, **pick(a, "code signed_date expiry_date reference")
        )
    ),
    "party": lambda s, a: listing_payload(agreements.party_agreements(s, a.party_kind, a.party_id)),
    "expiring": lambda s, a: flagged(agreements.expiring_agreements(s, within_days=a.within_days)),
    "expire-overdue": lambda s, a: flagged(
        [agreement.as_dict() for agreement in agreements.expire_overdue(s)]
    ),
    "coverage": _coverage,
    "dashboard": _dashboard,
}


def handle_agreement(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.agreement_command, _HANDLERS, store, args)
