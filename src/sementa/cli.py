"""Sementa command-line entry point.

Exit-code contract (every handler, no exceptions):
0 = answered, 1 = negative or partial answer, 2 = unusable input
or environment. Typed domain errors carry their own exit status;
argparse usage errors exit 2, matching the contract.
"""

import argparse
import logging
import sys
import time
from collections.abc import Callable, Sequence

from sementa import (
    __version__,
    access_control,
    cli_access,
    cli_agreements,
    cli_analytics,
    cli_blending,
    cli_budget,
    cli_capa,
    cli_catalogue,
    cli_certification,
    cli_characterization,
    cli_chemicals,
    cli_climate,
    cli_community,
    cli_competency,
    cli_compliance,
    cli_crossing,
    cli_cryo,
    cli_disposal,
    cli_distribution,
    cli_documents,
    cli_drying,
    cli_energy,
    cli_environment,
    cli_equipment,
    cli_federation,
    cli_feedback,
    cli_fleet,
    cli_fulfilment,
    cli_glasshouse,
    cli_growout,
    cli_health,
    cli_herbarium,
    cli_imaging,
    cli_interchange,
    cli_inventory,
    cli_invitro,
    cli_irrigation,
    cli_longevity,
    cli_missions,
    cli_molecular,
    cli_monitoring,
    cli_nursery,
    cli_operations,
    cli_orchard,
    cli_ordering,
    cli_packaging,
    cli_permits,
    cli_pest,
    cli_pollination,
    cli_population,
    cli_processing,
    cli_quality,
    cli_quarantine,
    cli_regeneration,
    cli_registry,
    cli_risk,
    cli_safety,
    cli_safety_verification,
    cli_scheduling,
    cli_soil,
    cli_substrate,
    cli_taxonomy,
    cli_transfer,
    cli_treatment,
    cli_trials,
    cli_viability,
    diagnostics,
    error_tracking,
    observability,
)
from sementa.cli_support import HandlerResult
from sementa.errors import SementaError
from sementa.render import render_json, render_payload
from sementa.store import Store

Handler = Callable[[Store, argparse.Namespace], HandlerResult]

# Every command group binds its spec and dispatch table in one Group;
# this tuple is the single registry build_parser and main walk, so a
# new group is one entry here, not a handler row plus a register row.
# Transfer commands are top-level (export/import/backup/...), so they
# register and dispatch separately below.
GROUPS = (
    cli_registry.TAXON,
    cli_registry.DONOR,
    cli_registry.ACCESSION,
    cli_registry.CHAMBER,
    cli_missions.GROUP,
    cli_operations.LOT,
    cli_operations.REPORT,
    cli_distribution.RECIPIENT,
    cli_distribution.DISTRIBUTION,
    cli_regeneration.GROUP,
    cli_characterization.GROUP,
    cli_quarantine.QUARANTINE,
    cli_quarantine.PHYTO,
    cli_safety.GROUP,
    cli_permits.PERMIT,
    cli_permits.INVOICE,
    cli_monitoring.GROUP,
    cli_viability.GROUP,
    cli_health.GROUP,
    cli_access.GROUP,
    cli_inventory.GROUP,
    cli_quality.GROUP,
    cli_agreements.GROUP,
    cli_scheduling.GROUP,
    cli_processing.GROUP,
    cli_equipment.GROUP,
    cli_taxonomy.GROUP,
    cli_risk.GROUP,
    cli_ordering.GROUP,
    cli_environment.GROUP,
    cli_competency.GROUP,
    cli_analytics.GROUP,
    cli_longevity.GROUP,
    cli_cryo.GROUP,
    cli_community.GROUP,
    cli_trials.GROUP,
    cli_compliance.GROUP,
    cli_feedback.GROUP,
    cli_herbarium.GROUP,
    cli_catalogue.GROUP,
    cli_population.GROUP,
    cli_climate.GROUP,
    cli_budget.GROUP,
    cli_federation.GROUP,
    cli_molecular.GROUP,
    cli_invitro.GROUP,
    cli_orchard.GROUP,
    cli_interchange.GROUP,
    cli_crossing.GROUP,
    cli_safety_verification.GROUP,
    cli_fulfilment.GROUP,
    cli_packaging.GROUP,
    cli_pest.GROUP,
    cli_treatment.GROUP,
    cli_glasshouse.GROUP,
    cli_imaging.GROUP,
    cli_capa.GROUP,
    cli_drying.GROUP,
    cli_growout.GROUP,
    cli_disposal.GROUP,
    cli_documents.GROUP,
    cli_chemicals.GROUP,
    cli_pollination.GROUP,
    cli_energy.GROUP,
    cli_irrigation.GROUP,
    cli_fleet.GROUP,
    cli_soil.GROUP,
    cli_certification.GROUP,
    cli_blending.GROUP,
    cli_nursery.GROUP,
    cli_substrate.GROUP,
)

HANDLERS: dict[str, Handler] = {
    **{group.name: group.handle for group in GROUPS},
    "export": cli_transfer.handle_export,
    "import": cli_transfer.handle_import,
    "backup": cli_transfer.handle_backup,
    "restore": cli_transfer.handle_restore,
    "audit": cli_transfer.handle_audit,
    "verify-export": cli_transfer.handle_verify_export,
}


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
    parser.add_argument(
        "--log-level",
        choices=sorted(observability.LEVELS),
        default=None,
        help="operational log level on stderr (default warning, or SEMENTA_LOG_LEVEL)",
    )
    parser.add_argument(
        "--log-format",
        choices=observability.FORMATS,
        default=None,
        help="operational log format (default text, or SEMENTA_LOG_FORMAT)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("init", help="create or migrate the database")
    subparsers.add_parser(
        "health", help="probe integrity, foreign keys, and schema (exit 1 if degraded)"
    )
    subparsers.add_parser("status", help="health plus collection and storage metrics")
    for group in GROUPS:
        group.register(subparsers)
    cli_transfer.add_transfer_commands(subparsers)
    return parser


def _emit(payload: object, *, as_json: bool) -> None:
    print(render_json(payload) if as_json else render_payload(payload))


def _run(args: argparse.Namespace) -> int:
    """Execute one parsed command; logging and errors live in main."""
    with Store(args.db, actor=args.actor, strict_actor=args.strict_actor) as store:
        if args.command == "init":
            payload: object = {
                "database": str(store.path),
                "schema_version": store.schema_version,
                "version": __version__,
                "status": "ok",
            }
            _emit(payload, as_json=args.json)
            return 0
        if args.command in ("health", "status"):
            report = (
                diagnostics.health_report(store)
                if args.command == "health"
                else diagnostics.status_report(store)
            )
            _emit(report, as_json=args.json)
            return 0 if report["status"] == "ok" else 1
        if not (args.command == "operator" and args.operator_command in ("whoami", "check")):
            access_control.require_known_actor(store)
        handler = HANDLERS[args.command]
        payload, exit_status = handler(store, args)
        _emit(payload, as_json=args.json)
        return exit_status


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        logger = observability.configure_logging(args.log_level, args.log_format)
    except ValueError as exc:  # bad SEMENTA_LOG_* environment value
        print(f"error [validation]: {exc}", file=sys.stderr)
        return 2
    started = time.perf_counter()
    observability.log_event(
        logger, logging.INFO, "command_started", command=args.command, actor=args.actor
    )
    try:
        exit_status = _run(args)
    except SementaError as exc:
        # Lifecycle records are info: at the default warning level
        # stderr must stay exactly the documented error shape, so
        # --json consumers can parse it without filtering log lines.
        observability.log_event(
            logger,
            logging.INFO,
            "command_failed",
            command=args.command,
            actor=args.actor,
            exit_status=exc.exit_status,
            duration_ms=(time.perf_counter() - started) * 1000,
            error_code=exc.code.value,
        )
        error_tracking.record_error(exc.code.value, command=args.command, actor=args.actor)
        if args.json:
            print(render_json(exc.as_dict()), file=sys.stderr)
        else:
            print(f"error [{exc.code.value}]: {exc.message}", file=sys.stderr)
        return exc.exit_status
    except BrokenPipeError:  # pragma: no cover - shell pipeline closed early
        return 0
    observability.log_event(
        logger,
        logging.INFO,
        "command_finished",
        command=args.command,
        actor=args.actor,
        exit_status=exit_status,
        duration_ms=(time.perf_counter() - started) * 1000,
    )
    return exit_status


if __name__ == "__main__":
    raise SystemExit(main())
