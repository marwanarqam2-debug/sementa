"""CLI handlers for inventory audits: parse, call, format.

Exit-status choices follow the report convention elsewhere: a
variance report with open discrepancies, an overdue list with
entries, and coverage with a chamber due are negative answers
(exit 1), not errors.
"""

from __future__ import annotations

import argparse

from sementa import declarations, inventory, inventory_counts, inventory_variance
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.store import Store


def _audit_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("audit_id", type=int)


def add_inventory_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("inventory", help="inventory audits and cycle counts")
    sub = group.add_subparsers(dest="inventory_command", required=True)
    plan = sub.add_parser("plan", help="plan an audit (one chamber, or all if omitted)")
    plan.add_argument("--code", required=True)
    plan.add_argument("--planned-date", required=True)
    plan.add_argument("--auditor", required=True)
    plan.add_argument("--chamber-id", type=int)
    plan.add_argument("--notes", default="")
    listing = sub.add_parser("list", help="list audits by planned date")
    listing.add_argument("--status", choices=declarations.INVENTORY_AUDIT_STATUSES)
    listing.add_argument("--chamber-id", type=int)
    page_arguments(listing)
    show = sub.add_parser("show", help="one audit by id")
    _audit_argument(show)
    start = sub.add_parser("start", help="start counting; snapshots live lots in scope")
    _audit_argument(start)
    start.add_argument("--started-date", required=True)
    count = sub.add_parser("count", help="record a lot's physical count")
    _audit_argument(count)
    count.add_argument("--lot-id", required=True, type=int)
    count.add_argument("--counted-seeds", required=True, type=int)
    count.add_argument("--counted-by", required=True)
    count.add_argument("--counted-date", required=True)
    progress = sub.add_parser("progress", help="counting progress for one audit")
    _audit_argument(progress)
    counts = sub.add_parser("counts", help="snapshot counts for one audit")
    _audit_argument(counts)
    complete = sub.add_parser("complete", help="complete; waiver covers uncounted lots")
    _audit_argument(complete)
    complete.add_argument("--completed-date", required=True)
    complete.add_argument("--waiver-reason", default="")
    cancel = sub.add_parser("cancel", help="cancel a planned or counting audit")
    _audit_argument(cancel)
    cancel.add_argument("--reason", required=True)
    variance = sub.add_parser("variance", help="variance report (exit 1 if any open)")
    _audit_argument(variance)
    resolve = sub.add_parser("resolve", help="accept, adjust or recount one variance")
    _audit_argument(resolve)
    resolve.add_argument("--lot-id", required=True, type=int)
    resolve.add_argument(
        "--resolution", required=True, choices=declarations.AUDIT_COUNT_RESOLUTIONS[1:]
    )
    resolve.add_argument("--note", required=True)
    overdue = sub.add_parser("overdue", help="audits past planned date (exit 1 if any)")
    overdue.add_argument("--grace-days", type=int, default=0)
    history = sub.add_parser("lot-history", help="every audit count of one lot")
    history.add_argument("--lot-id", required=True, type=int)
    shrinkage = sub.add_parser("shrinkage", help="variance grouped by chamber")
    shrinkage.add_argument("--only-open", action="store_true", help="exit 1 if any open")
    coverage = sub.add_parser("coverage", help="last completed audit per chamber")
    coverage.add_argument("--interval-days", type=int, default=365)


def handle_inventory(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.inventory_command
    if command == "plan":
        return record_result(
            inventory.plan_audit(
                store,
                code=args.code,
                planned_date=args.planned_date,
                auditor=args.auditor,
                chamber_id=args.chamber_id,
                notes=args.notes,
            )
        )
    if command == "list":
        return listing_payload(
            inventory.list_audits(
                store,
                status=args.status,
                chamber_id=args.chamber_id,
                limit=args.limit,
                offset=args.offset,
            )
        )
    if command == "show":
        return record_result(inventory.get_audit(store, args.audit_id))
    if command == "start":
        return record_result(
            inventory.start_audit(store, args.audit_id, started_date=args.started_date)
        )
    if command == "count":
        return record_result(
            inventory_counts.record_count(
                store,
                args.audit_id,
                lot_id=args.lot_id,
                counted_seeds=args.counted_seeds,
                counted_by=args.counted_by,
                counted_date=args.counted_date,
            )
        )
    if command == "progress":
        progress = inventory.audit_progress(store, args.audit_id)
        return progress, 1 if progress["uncounted_lots"] else 0
    if command == "counts":
        return listing_payload(inventory_counts.counts_for_audit(store, args.audit_id))
    if command == "complete":
        return record_result(
            inventory_counts.complete_audit(
                store,
                args.audit_id,
                completed_date=args.completed_date,
                waiver_reason=args.waiver_reason,
            )
        )
    if command == "cancel":
        return record_result(inventory.cancel_audit(store, args.audit_id, reason=args.reason))
    if command == "variance":
        report = inventory_variance.variance_report(store, args.audit_id)
        return report, 1 if report["open_variances"] else 0
    if command == "resolve":
        return record_result(
            inventory_variance.resolve_variance(
                store,
                args.audit_id,
                lot_id=args.lot_id,
                resolution=args.resolution,
                note=args.note,
            )
        )
    if command == "lot-history":
        history = inventory_variance.lot_count_history(store, args.lot_id)
        return history, 1 if history["repeat_disagreement"] else 0
    if command == "shrinkage":
        grouped = inventory_variance.shrinkage_by_chamber(store)
        open_here = sum(int(str(row["open_variances_in_chamber"])) for row in grouped)
        return grouped, 1 if args.only_open and open_here else 0
    if command == "overdue":
        overdue = inventory_variance.overdue_audits(store, grace_days=args.grace_days)
        return overdue, 1 if overdue else 0
    coverage = inventory_variance.chamber_audit_coverage(store, interval_days=args.interval_days)
    return coverage, 1 if any(row["audit_due"] for row in coverage) else 0
