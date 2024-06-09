"""CLI handlers for inventory audits: spec, dispatch, format.

Exit-status choices follow the report convention elsewhere: a
variance report with open discrepancies, an overdue list with
entries, and coverage with a chamber due are negative answers
(exit 1), not errors.
"""

import argparse

from sementa import cli_support as cli
from sementa import inventory, inventory_counts, inventory_variance
from sementa.store import Store

_INVENTORY_COMMANDS = (
    (
        "plan",
        "plan an audit (one chamber, or all if omitted)",
        "--code! --planned-date! --auditor! --chamber-id:int ...notes",
    ),
    (
        "list",
        "list audits by planned date",
        "--status@INVENTORY_AUDIT_STATUSES --chamber-id:int ...page",
    ),
    ("show", "one audit by id", "audit_id:int"),
    ("start", "start counting; snapshots live lots in scope", "audit_id:int --started-date!"),
    (
        "count",
        "record a lot's physical count",
        "audit_id:int --lot-id!:int --counted-seeds!:int --counted-by! --counted-date!",
    ),
    ("progress", "counting progress for one audit", "audit_id:int"),
    ("counts", "snapshot counts for one audit", "audit_id:int"),
    (
        "complete",
        "complete; waiver covers uncounted lots",
        "audit_id:int --completed-date! --waiver-reason=",
    ),
    ("cancel", "cancel a planned or counting audit", "audit_id:int --reason!"),
    ("variance", "variance report (exit 1 if any open)", "audit_id:int"),
    (
        "resolve",
        "accept, adjust or recount one variance",
        "audit_id:int --lot-id!:int --resolution!@accepted|adjusted|recount --note!",
    ),
    ("overdue", "audits past planned date (exit 1 if any)", "--grace-days=0:int"),
    ("lot-history", "every audit count of one lot", "--lot-id!:int"),
    ("shrinkage", "variance grouped by chamber", "--only-open+~only-open"),
    ("coverage", "last completed audit per chamber", "--interval-days=365:int"),
)


def _flagged_when(key: str, func: object) -> cli.Handler:
    def handle(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
        payload = func(store, args.audit_id)  # type: ignore[operator]
        return cli.flagged(payload, when=bool(payload[key]))

    return handle


def _shrinkage(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    grouped = inventory_variance.shrinkage_by_chamber(store)
    open_here = sum(int(str(row["open_variances_in_chamber"])) for row in grouped)
    return cli.flagged(grouped, when=bool(args.only_open and open_here))


def _coverage(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    coverage = inventory_variance.chamber_audit_coverage(store, interval_days=args.interval_days)
    return cli.flagged(coverage, when=any(row["audit_due"] for row in coverage))


def _lot_history(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    history = inventory_variance.lot_count_history(store, args.lot_id)
    return cli.flagged(history, when=bool(history["repeat_disagreement"]))


_INVENTORY_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(inventory.plan_audit, "code planned_date auditor chamber_id notes"),
    "list": cli.listing(inventory.list_audits, "status chamber_id limit offset"),
    "show": cli.record(inventory.get_audit, by="audit_id"),
    "start": cli.record(inventory.start_audit, "started_date", by="audit_id"),
    "count": cli.record(
        inventory_counts.record_count, "lot_id counted_seeds counted_by counted_date", by="audit_id"
    ),
    "progress": _flagged_when("uncounted_lots", inventory.audit_progress),
    "counts": cli.listing(inventory_counts.counts_for_audit, by="audit_id"),
    "complete": cli.record(
        inventory_counts.complete_audit, "completed_date waiver_reason", by="audit_id"
    ),
    "cancel": cli.record(inventory.cancel_audit, "reason", by="audit_id"),
    "variance": _flagged_when("open_variances", inventory_variance.variance_report),
    "resolve": cli.record(
        inventory_variance.resolve_variance, "lot_id resolution note", by="audit_id"
    ),
    "lot-history": _lot_history,
    "shrinkage": _shrinkage,
    "overdue": cli.flagged_answer(inventory_variance.overdue_audits, "grace_days"),
    "coverage": _coverage,
}

GROUP = cli.Group(
    "inventory", "inventory audits and cycle counts", _INVENTORY_COMMANDS, _INVENTORY_HANDLERS
)
