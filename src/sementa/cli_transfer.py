# ===== src/sementa/cli_transfer.py =====
"""CLI handlers for import/export, backup/restore, and audit.

Extracted from cli_operations so the transfer surface (formats,
manifests, dry runs) can grow without pushing that module past its
size budget. The legacy spellings keep working unchanged:
``export [--output FILE]`` is still the accession CSV and
``import FILE [--donor-id N]`` still the accession CSV import.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import typing
from collections.abc import Callable

from sementa import reports, transfer, transfer_formats, transfer_import
from sementa.accessions import count_accessions
from sementa.cli_support import HandlerResult, page_arguments
from sementa.errors import ValidationError
from sementa.store import Store, write_owner_only_text
from sementa.transfer import ACCESSION_COLUMNS
from sementa.transfer_manifest import ExportBundle, bundle_for, verify_manifest

EXPORT_FORMATS = ("csv", "mcpd", "json", "lots", "viability", "dwc")
_BUNDLE_EXPORTS: dict[str, Callable[[Store], ExportBundle]] = {
    "mcpd": transfer_formats.export_accessions_mcpd,
    "json": transfer_formats.export_accessions_json,
    "lots": transfer_formats.export_lots_csv,
    "viability": transfer_formats.export_viability_csv,
    "dwc": transfer_formats.export_occurrences_dwc,
}


def add_transfer_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    export = subparsers.add_parser("export", help="export collection data")
    export.add_argument(
        "--format",
        default="csv",
        choices=EXPORT_FORMATS,
        help="csv (default), mcpd, json, lots, viability, or dwc",
    )
    export.add_argument("--output", help="write to this file instead of stdout")
    export.add_argument(
        "--manifest-output", help="write the sha256/row-count manifest to this file"
    )
    importing = subparsers.add_parser("import", help="import accessions")
    importing.add_argument("input", help="input file path, or - for stdin")
    importing.add_argument("--format", default="csv", choices=("csv", "json"))
    importing.add_argument(
        "--donor-id", type=int, help="donor for donation rows without a donor code"
    )
    importing.add_argument(
        "--dry-run", action="store_true", help="validate against this database, write nothing"
    )
    verify = subparsers.add_parser(
        "verify-export", help="check an export file against its manifest"
    )
    verify.add_argument("input", help="export file path")
    verify.add_argument("manifest", help="manifest JSON file path")

    backup = subparsers.add_parser("backup", help="snapshot the database")
    backup.add_argument("destination")
    restore = subparsers.add_parser("restore", help="restore a backup to a new file")
    restore.add_argument("source")
    restore.add_argument("destination")

    audit = subparsers.add_parser("audit", help="audit trail")
    audit.add_argument("--entity")
    audit.add_argument("--by-actor", help="only entries by this actor")
    page_arguments(audit)


def _export_bundle(store: Store, format_name: str) -> ExportBundle:
    if format_name == "csv":
        return bundle_for(
            store,
            "accessions-csv",
            transfer.export_accessions_csv(store),
            count_accessions(store),
            columns=ACCESSION_COLUMNS,
        )
    return _BUNDLE_EXPORTS[format_name](store)


def _write(path: str, text: str, label: str) -> int:
    try:
        # Exports carry collection data; created owner-only so there
        # is no world-readable window (see store.py).
        return write_owner_only_text(pathlib.Path(path), text)
    except OSError as exc:
        raise ValidationError(f"cannot write {label} file: {exc}") from exc


def handle_export(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.output and args.output == args.manifest_output:
        raise ValidationError("--output and --manifest-output must differ")
    bundle = _export_bundle(store, args.format)
    if args.manifest_output:
        _write(args.manifest_output, bundle.manifest_text(), "manifest")
    if not args.output:
        # Stdout stays pipe-clean export text, manifest or not.
        return bundle.text.rstrip("\n"), 0
    written = _write(args.output, bundle.text, "export")
    payload: dict[str, object] = {
        "output": args.output,
        "bytes": written,
        "format": bundle.format_name,
        "rows": bundle.row_count,
        "sha256": bundle.sha256,
        "schema_version": bundle.schema_version,
    }
    if args.manifest_output:
        payload["manifest_output"] = args.manifest_output
    return payload, 0


def _read_input(path: str, label: str) -> str:
    if path == "-":
        return sys.stdin.read()
    try:
        return pathlib.Path(path).read_text(encoding="utf-8")
    except OSError as exc:
        raise ValidationError(f"cannot read {label} file: {exc}") from exc


def handle_import(store: Store, args: argparse.Namespace) -> HandlerResult:
    text = _read_input(args.input, "import")
    if args.dry_run:
        report = transfer_import.dry_run_import(store, args.format, text, donor_id=args.donor_id)
        return report.as_dict(), 1 if report.partial else 0
    if args.format == "json":
        report = transfer_import.import_accessions_json(store, text, donor_id=args.donor_id)
        return report.as_dict(), 1 if report.partial else 0
    result = transfer.import_accessions_csv(store, text, donor_id=args.donor_id)
    return result.as_dict(), 1 if result.partial else 0


def handle_verify_export(store: Store, args: argparse.Namespace) -> HandlerResult:
    text = _read_input(args.input, "export")
    try:
        parsed: object = json.loads(_read_input(args.manifest, "manifest"))
    except json.JSONDecodeError as exc:
        raise ValidationError(f"manifest is not valid JSON: {exc}") from exc
    if not isinstance(parsed, dict):
        raise ValidationError("manifest must be a JSON object")
    manifest = verify_manifest(text, typing.cast(dict[str, object], parsed))
    return {
        "verified": True,
        "format": manifest["format"],
        "rows": manifest["row_count"],
        "sha256": manifest["sha256"],
        "schema_version": manifest["schema_version"],
    }, 0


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
