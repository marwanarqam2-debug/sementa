"""CLI handlers for operations: seed lots, viability, reports,
import/export, backup/restore, and the audit trail.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from sementa import declarations, distribution, lots, parties, reports, transfer, viability
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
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
    add_pagination_arguments(seed_lots_parser)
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

    test = subparsers.add_parser("viability", help="viability testing")
    test_sub = test.add_subparsers(dest="viability_command", required=True)
    record = test_sub.add_parser("record", help="record a viability test")
    record.add_argument("--lot-id", required=True, type=int)
    record.add_argument("--test-date", required=True)
    record.add_argument("--seeds-tested", required=True, type=int)
    record.add_argument("--normal-seedlings", required=True, type=int)
    record.add_argument("--replicates", type=int, default=4)
    record.add_argument("--abnormal-seedlings", type=int, default=0)
    record.add_argument("--dormant-seeds", type=int, default=0)
    record.add_argument("--dead-seeds", type=int, default=0)
    record.add_argument("--method", default="germination", choices=declarations.TEST_METHODS)
    record.add_argument("--purpose", default="monitoring", choices=declarations.TEST_PURPOSES)
    record.add_argument("--analyst", required=True)
    record.add_argument("--notes", default="")
    viability_tests_parser = test_sub.add_parser("list", help="list viability tests")
    viability_tests_parser.add_argument("--lot-id", type=int)
    add_pagination_arguments(viability_tests_parser)
    due = test_sub.add_parser("due", help="lots due for retest (exit 1 if any)")
    due.add_argument("--tested-only", action="store_true", help="exclude never-tested lots")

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
    add_pagination_arguments(audit)

    recipient = subparsers.add_parser("recipient", help="manage distribution recipients")
    recipient_sub = recipient.add_subparsers(dest="recipient_command", required=True)
    recipient_add = recipient_sub.add_parser("add", help="register a recipient")
    recipient_add.add_argument("--code", required=True)
    recipient_add.add_argument("--name", required=True)
    recipient_add.add_argument(
        "--type", required=True, choices=declarations.RECIPIENT_TYPES, dest="recipient_type"
    )
    recipient_add.add_argument("--country", default="")
    recipient_add.add_argument("--contact-email", default="")
    recipients_parser = recipient_sub.add_parser("list", help="list recipients")
    recipients_parser.add_argument("--status", choices=declarations.RECIPIENT_STATUSES)
    add_pagination_arguments(recipients_parser)
    recipient_status = recipient_sub.add_parser("status", help="activate or suspend a recipient")
    recipient_status.add_argument("recipient_id", type=int)
    recipient_status.add_argument("status", choices=declarations.RECIPIENT_STATUSES)

    request = subparsers.add_parser("distribution", help="distribution requests")
    request_sub = request.add_subparsers(dest="distribution_command", required=True)
    request_add = request_sub.add_parser("add", help="open a distribution request")
    request_add.add_argument("--code", required=True)
    request_add.add_argument("--recipient-id", required=True, type=int)
    request_add.add_argument("--purpose", required=True, choices=declarations.DISTRIBUTION_PURPOSES)
    request_add.add_argument("--requested-date", required=True)
    request_add.add_argument("--fee-per-item", default="0", help="USD amount, exact cents")
    request_add.add_argument("--shipping", default="0", help="USD amount, exact cents")
    distribution_requests_parser = request_sub.add_parser("list", help="list distribution requests")
    distribution_requests_parser.add_argument("--status", choices=declarations.REQUEST_STATUSES)
    distribution_requests_parser.add_argument("--recipient-id", type=int)
    add_pagination_arguments(distribution_requests_parser)
    request_show = request_sub.add_parser("show", help="show a request with items and total")
    request_show.add_argument("request", help="request id or code")
    item = request_sub.add_parser("add-item", help="add a seed lot to a draft request")
    item.add_argument("request_id", type=int)
    item.add_argument("--lot-id", required=True, type=int)
    item.add_argument("--quantity-seeds", required=True, type=int)
    remove = request_sub.add_parser("remove-item", help="remove an item from a draft")
    remove.add_argument("request_id", type=int)
    remove.add_argument("item_id", type=int)
    transition = request_sub.add_parser("transition", help="move a request's status")
    transition.add_argument("request_id", type=int)
    transition.add_argument("status", choices=declarations.REQUEST_STATUSES)
    transition.add_argument("--waiver-reason", default="")
    mta = request_sub.add_parser("mta", help="record material transfer agreement state")
    mta.add_argument("request_id", type=int)
    mta.add_argument("--reference", default="")
    mta.add_argument("--status", required=True, choices=declarations.MTA_STATUSES)
    payment = request_sub.add_parser("payment", help="record payment state")
    payment.add_argument("request_id", type=int)
    payment.add_argument("payment_status", choices=declarations.PAYMENT_STATUSES)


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


def handle_viability(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.viability_command == "record":
        test = viability.record_test(
            store,
            lot_id=args.lot_id,
            test_date=args.test_date,
            seeds_tested=args.seeds_tested,
            normal_seedlings=args.normal_seedlings,
            replicates=args.replicates,
            abnormal_seedlings=args.abnormal_seedlings,
            dormant_seeds=args.dormant_seeds,
            dead_seeds=args.dead_seeds,
            method=args.method,
            purpose=args.purpose,
            analyst=args.analyst,
            notes=args.notes,
        )
        return record_result(test)
    if args.viability_command == "list":
        tests = viability.list_tests(
            store, lot_id=args.lot_id, limit=args.limit, offset=args.offset
        )
        return listing_payload(tests)
    due = viability.lots_due_for_retest(store, include_untested=not args.tested_only)
    return [item.as_dict() for item in due], 1 if due else 0


def handle_report(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.report_command == "summary":
        return reports.collection_summary(store), 0
    if args.report_command == "chambers":
        return reports.chamber_utilisation(store), 0
    if args.report_command == "below-floor":
        rows = reports.lots_below_viability_floor(store)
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


def handle_recipient(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.recipient_command == "add":
        recipient = parties.create_recipient(
            store,
            code=args.code,
            name=args.name,
            recipient_type=args.recipient_type,
            country=args.country,
            contact_email=args.contact_email,
        )
        return record_result(recipient)
    if args.recipient_command == "list":
        recipients_rows = parties.list_recipients(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(recipients_rows)
    recipient = parties.set_recipient_status(store, args.recipient_id, args.status)
    return record_result(recipient)


def handle_distribution(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.distribution_command == "add":
        request = distribution.create_request(
            store,
            code=args.code,
            recipient_id=args.recipient_id,
            purpose=args.purpose,
            requested_date=args.requested_date,
            fee_per_item=args.fee_per_item,
            shipping=args.shipping,
        )
        return request.as_dict(item_count=0), 0
    if args.distribution_command == "list":
        requests = distribution.list_requests(
            store,
            status=args.status,
            recipient_id=args.recipient_id,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(requests)
    if args.distribution_command == "show":
        request_id = (
            int(args.request)
            if str(args.request).isdigit()
            else distribution.get_request_by_code(store, args.request).id
        )
        return distribution.request_summary(store, request_id), 0
    if args.distribution_command == "add-item":
        item = distribution.add_item(
            store, args.request_id, lot_id=args.lot_id, quantity_seeds=args.quantity_seeds
        )
        return record_result(item)
    if args.distribution_command == "remove-item":
        distribution.remove_item(store, args.request_id, args.item_id)
        return {"removed_item": args.item_id}, 0
    if args.distribution_command == "transition":
        request = distribution.transition_request(
            store, args.request_id, args.status, waiver_reason=args.waiver_reason
        )
        return distribution.request_summary(store, request.id), 0
    if args.distribution_command == "mta":
        request = distribution.set_mta(
            store, args.request_id, reference=args.reference, status=args.status
        )
        return record_result(request)
    request = distribution.set_payment(store, args.request_id, args.payment_status)
    return distribution.request_summary(store, request.id), 0
