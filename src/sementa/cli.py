"""Sementa command-line entry point.

Exit-code contract (every handler, no exceptions):
0 = answered, 1 = negative or partial answer, 2 = unusable input
or environment. Typed domain errors carry their own exit status;
argparse usage errors exit 2, matching the contract.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence

from sementa import (
    __version__,
    access_control,
    cli_access,
    cli_agreements,
    cli_characterization,
    cli_distribution,
    cli_health,
    cli_inventory,
    cli_missions,
    cli_monitoring,
    cli_operations,
    cli_permits,
    cli_quality,
    cli_quarantine,
    cli_regeneration,
    cli_registry,
    cli_safety,
    cli_transfer,
    cli_viability,
)
from sementa.cli_support import HandlerResult
from sementa.errors import SementaError
from sementa.render import render_json, render_payload
from sementa.store import Store

Handler = Callable[[Store, argparse.Namespace], HandlerResult]

HANDLERS: dict[str, Handler] = {
    "taxon": cli_registry.handle_taxon,
    "donor": cli_registry.handle_donor,
    "mission": cli_missions.handle_mission,
    "accession": cli_registry.handle_accession,
    "chamber": cli_registry.handle_chamber,
    "lot": cli_operations.handle_lot,
    "viability": cli_viability.handle_viability,
    "report": cli_operations.handle_report,
    "export": cli_transfer.handle_export,
    "import": cli_transfer.handle_import,
    "backup": cli_transfer.handle_backup,
    "restore": cli_transfer.handle_restore,
    "audit": cli_transfer.handle_audit,
    "recipient": cli_distribution.handle_recipient,
    "distribution": cli_distribution.handle_distribution,
    "regeneration": cli_regeneration.handle_regeneration,
    "characterization": cli_characterization.handle_characterization,
    "quarantine": cli_quarantine.handle_quarantine,
    "phyto": cli_quarantine.handle_phyto,
    "safety": cli_safety.handle_safety,
    "permit": cli_permits.handle_permit,
    "invoice": cli_permits.handle_invoice,
    "monitoring": cli_monitoring.handle_monitoring,
    "seed-health": cli_health.handle_seed_health,
    "verify-export": cli_transfer.handle_verify_export,
    "operator": cli_access.handle_operator,
    "inventory": cli_inventory.handle_inventory,
    "quality": cli_quality.handle_quality,
    "agreement": cli_agreements.handle_agreement,
}


# Every command group registers its own subparsers; build_parser
# walks this table so a new group is one entry here plus its
# HANDLERS row, not another copy of the registration call.
COMMAND_GROUPS = (
    cli_registry.add_registry_commands,
    cli_missions.add_mission_commands,
    cli_operations.add_operation_commands,
    cli_distribution.add_distribution_commands,
    cli_regeneration.add_regeneration_commands,
    cli_characterization.add_characterization_commands,
    cli_quarantine.add_quarantine_commands,
    cli_safety.add_safety_commands,
    cli_permits.add_permit_commands,
    cli_monitoring.add_monitoring_commands,
    cli_viability.add_viability_commands,
    cli_health.add_seed_health_commands,
    cli_transfer.add_transfer_commands,
    cli_access.add_access_commands,
    cli_inventory.add_inventory_commands,
    cli_quality.add_quality_commands,
    cli_agreements.add_agreement_commands,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sementa", description="Seed bank and plant genetic resources operations."
    )
    parser.add_argument("--version", action="version", version=f"sementa {__version__}")
    parser.add_argument("--db", default="sementa.db", help="database path (default sementa.db)")
    parser.add_argument(
        "--actor",
        default="local",
        help="actor in the audit trail; an operator code in strict mode (default local)",
    )
    parser.add_argument(
        "--strict-actor",
        action="store_true",
        help="require --actor to be an enrolled active operator for this run",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init", help="create or migrate the database")
    subparsers.add_parser("health", help="report database and schema status")
    for register in COMMAND_GROUPS:
        register(subparsers)
    return parser


def _emit(payload: object, *, as_json: bool) -> None:
    print(render_json(payload) if as_json else render_payload(payload))


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        with Store(args.db, actor=args.actor, strict_actor=args.strict_actor) as store:
            if args.command in ("init", "health"):
                payload: object = {
                    "database": str(store.path),
                    "schema_version": store.schema_version,
                    "version": __version__,
                    "status": "ok",
                }
                _emit(payload, as_json=args.json)
                return 0
            if not (args.command == "operator" and args.operator_command in ("whoami", "check")):
                access_control.require_known_actor(store)
            handler = HANDLERS[args.command]
            payload, exit_status = handler(store, args)
            _emit(payload, as_json=args.json)
            return exit_status
    except SementaError as exc:
        if args.json:
            print(render_json(exc.as_dict()), file=sys.stderr)
        else:
            print(f"error [{exc.code.value}]: {exc.message}", file=sys.stderr)
        return exc.exit_status
    except BrokenPipeError:  # pragma: no cover - shell pipeline closed early
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
