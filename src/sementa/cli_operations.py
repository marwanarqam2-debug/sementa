"""CLI handlers for operations: seed lots, reports,
import/export, backup/restore, and the audit trail.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from sementa import declarations, lots, reports, transfer, viability_stats
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.errors import ValidationError
from sementa.store import Store, write_owner_only_text


def add_operation_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    lot = subparsers.add_parser("lot", help="manage seed lots")
    lot_sub = lot.add_subparsers(dest="lot_command", required=True)
    lot_add = lot_sub.add_parser("add", help="register a seed lot")
    lot_add.add_argument("--code", required=True)
    lot_add.add_argument("--accession-id", required=True, type=int)
    lot_add.add_argument("--harvest-year", required=True, type=int)
    lot_add.add_argument("--quantity-seeds", required=True, type=int)
    lot_add.add_argument("--chamber-id", type=int)
    lot_add.add_argument("--thousand-seed-weight-g", type=float)
    lot_add.add_argument("--moisture-percent", type=float)
    lot_add.add_argument(
        "--container-type", default="foil_pouch", choices=declarations.CONTAINER_TYPES
    )
    seed_lots_parser = lot_sub.add_parser("list", help="list seed lots")
    seed_lots_parser.add_argument("--accession-id", type=int)
    seed_lots_parser.add_argument("--chamber-id", type=int)
    seed_lots_parser.add_argument("--status", choices=declarations.LOT_STATUSES)
    page_arguments(seed_lots_parser)
    lot_show = lot_sub.add_parser("show", help="show one seed lot by code")
    lot_show.add_argument("code")
    split = lot_sub.add_parser("split", help="split off a child lot")
    split.add_argument("lot_id", type=int)
    split.add_argument("--new-code", required=True)
    split.add_argument("--quantity-seeds", required=True, type=int)
    split.add_argument("--chamber-id", type=int)
    adjust = lot_sub.add_parser("adjust", help="recorded quantity adjustment")
    adjust.add_argument("lot_id", type=int)
    adjust.add_argument("--delta", required=True, type=int)
    adjust.add_argument("--reason", required=True)
    move = lot_sub.add_parser("move", help="move a lot to another chamber")
    move.add_argument("lot_id", type=int)
    move.add_argument("--chamber-id", type=int)
    discard = lot_sub.add_parser("discard", help="discard a lot with a reason")
    discard.add_argument("lot_id", type=int)
    discard.add_argument("--reason", required=True)

    report = subparsers.add_parser("report", help="collection reports")
    report_sub = report.add_subparsers(dest="report_command", required=True)
    report_sub.add_parser("summary", help="headline collection numbers")
    report_sub.add_parser("chambers", help="chamber utilisation")
    report_sub.add_parser("below-floor", help="lots below the viability floor")
    report_sub.add_parser("without-lots", help="active accessions with no live seed")
    report_sub.add_parser("compliance", help="compliance dashboard (exit 1 if attention needed)")

    export = subparsers.add_parser("export", help="export accessions as CSV")
    export.add_argument("--output", help="write to this file instead of stdout")
    importing = subparsers.add_parser("import", help="import accessions from CSV")
    importing.add_argument("input", help="CSV file path, or - for stdin")
    importing.add_argument("--donor-id", type=int)

    backup = subparsers.add_parser("backup", help="snapshot the database")
    backup.add_argument("destination")
    restore = subparsers.add_parser("restore", help="restore a backup to a new file")
    restore.add_argument("source")
    restore.add_argument("destination")

    audit = subparsers.add_parser("audit", help="audit trail")
    audit.add_argument("--entity")
    audit.add_argument("--by-actor", help="only entries by this actor")
    page_arguments(audit)


def handle_lot(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.lot_command == "add":
        lot = lots.create_lot(
            store,
            code=args.code,
            accession_id=args.accession_id,
            harvest_year=args.harvest_year,
            quantity_seeds=args.quantity_seeds,
            chamber_id=args.chamber_id,
            thousand_seed_weight_g=args.thousand_seed_weight_g,
            moisture_percent=args.moisture_percent,
            container_type=args.container_type,
        )
        return record_result(lot)
    if args.lot_command == "list":
        lots_rows = lots.list_lots(
            store,
            accession_id=args.accession_id,
            chamber_id=args.chamber_id,
            status=args.status,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(lots_rows)
    if args.lot_command == "show":
        return record_result(lots.get_lot_by_code(store, args.code))
    if args.lot_command == "split":
        lot = lots.split_lot(
            store,
            args.lot_id,
            new_code=args.new_code,
            quantity_seeds=args.quantity_seeds,
            chamber_id=args.chamber_id,
        )
        return record_result(lot)
    if args.lot_command == "adjust":
        lot = lots.adjust_lot_quantity(store, args.lot_id, delta=args.delta, reason=args.reason)
        return record_result(lot)
    if args.lot_command == "move":
        return record_result(lots.move_lot(store, args.lot_id, args.chamber_id))
    lot = lots.discard_lot(store, args.lot_id, reason=args.reason)
    return record_result(lot)


def handle_report(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.report_command == "summary":
        return reports.collection_summary(store), 0
    if args.report_command == "chambers":
        return reports.chamber_utilisation(store), 0
    if args.report_command == "below-floor":
        rows = viability_stats.lots_below_viability_floor(store)
        return rows, 1 if rows else 0
    if args.report_command == "compliance":
        dashboard = reports.compliance_dashboard(store)
        return dashboard, 0 if dashboard["compliant"] else 1
    rows = reports.accessions_without_live_lots(store)
    return rows, 1 if rows else 0


def handle_export(store: Store, args: argparse.Namespace) -> HandlerResult:
    text = transfer.export_accessions_csv(store)
    if args.output:
        try:
            # Exports carry collection data; created owner-only so
            # there is no world-readable window (see store.py).
            written = write_owner_only_text(pathlib.Path(args.output), text)
        except OSError as exc:
            raise ValidationError(f"cannot write export file: {exc}") from exc
        return {"output": args.output, "bytes": written}, 0
    return text.rstrip("\n"), 0


def handle_import(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.input == "-":
        text = sys.stdin.read()
    else:
        try:
            text = pathlib.Path(args.input).read_text(encoding="utf-8")
        except OSError as exc:
            raise ValidationError(f"cannot read import file: {exc}") from exc
    result = transfer.import_accessions_csv(store, text, donor_id=args.donor_id)
    return result.as_dict(), 1 if result.partial else 0


def handle_backup(store: Store, args: argparse.Namespace) -> HandlerResult:
    target = transfer.backup_database(store, args.destination)
    return {"backup": str(target)}, 0


def handle_restore(store: Store, args: argparse.Namespace) -> HandlerResult:
    target = transfer.restore_database(args.source, args.destination)
    return {"restored": str(target)}, 0


def handle_audit(store: Store, args: argparse.Namespace) -> HandlerResult:
    rows = reports.audit_trail(
        store, entity=args.entity, actor=args.by_actor, limit=args.limit, offset=args.offset
    )
    return rows, 0
