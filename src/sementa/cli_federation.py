"""CLI handlers for federation nodes, sync packages, and conflicts."""

import argparse

from sementa import cli_support as cli
from sementa import (
    declarations,
    federation,
    federation_analysis,
    federation_briefing,
    federation_checklist,
    federation_conflicts,
    federation_export,
    federation_history,
    federation_methods,
    federation_quality,
    federation_reports,
    federation_scenarios,
)
from sementa.store import Store

_FEDERATION_COMMANDS = (
    (
        "invite",
        "register a partner genebank as an invited node",
        "--code! --name! --country= --endpoint-reference= --contact-email="
        " --trust=provisional@FEDERATION_TRUST_LEVELS>trust_level"
        " --scope=passport@FEDERATION_SCOPES --scope-detail="
        " --partner-site-id:int --invited-date ...notes",
    ),
    (
        "nodes",
        "list federation nodes",
        "--status@FEDERATION_NODE_STATUSES --trust-level@FEDERATION_TRUST_LEVELS"
        " --scope@FEDERATION_SCOPES --country ...page",
    ),
    ("node", "one node with its traffic and freshness", "node_id:int"),
    (
        "node-status",
        "activate, suspend, or retire a node",
        "node_id:int --status!@FEDERATION_NODE_STATUSES ...reason",
    ),
    (
        "heartbeat",
        "record that a node was heard from",
        "node_id:int --seen-date --reported-schema-version:int --note=",
    ),
    ("heartbeats", "heartbeat history of one node", "node_id:int"),
    (
        "prepare",
        "register an outbound or inbound sync package",
        "--code! --node-id!:int --direction!@SYNC_DIRECTIONS --checksum!"
        " --schema-version:int --prepared-date --accessions=0:int --taxa=0:int"
        " --seed-lots=0:int --viability-tests=0:int --vouchers=0:int"
        " --characterization=0:int ...notes",
    ),
    (
        "packages",
        "list sync packages",
        "--node-id:int --direction@SYNC_DIRECTIONS --status@SYNC_PACKAGE_STATUSES ...page",
    ),
    ("package", "one package with counts and conflicts", "package_id:int"),
    ("send", "mark an outbound package sent", "package_id:int --sent-date"),
    (
        "acknowledge",
        "close an outbound package on the partner's word",
        "package_id:int --applied-count:int --acknowledged-date",
    ),
    (
        "apply",
        "mark an inbound package applied",
        "package_id:int --applied-accessions:int --applied-taxa:int"
        " --applied-seed-lots:int --applied-viability-tests:int"
        " --applied-vouchers:int --applied-characterization:int"
        " --waiver-reason= --waived-by= --applied-date",
    ),
    ("reject", "reject a package with a reason", "package_id:int ...reason"),
    ("fail", "fail a package with a reason", "package_id:int ...reason"),
    (
        "conflict",
        "log an inbound record clashing with a local one",
        "package_id:int --entity!@SYNC_ENTITY_KINDS --record-key!"
        " --local-summary! --remote-summary! --detected-date ...notes",
    ),
    (
        "conflicts",
        "list sync conflicts",
        "--package-id:int --state@SYNC_CONFLICT_STATES --entity@SYNC_ENTITY_KINDS ...page",
    ),
    (
        "resolve",
        "settle a conflict: keep local, accept remote, or merge",
        "conflict_id:int --resolution!@SYNC_RESOLUTIONS --resolved-by! --resolved-date",
    ),
    (
        "waive",
        "waive a conflict with a reason",
        "conflict_id:int --waived-by! --waived-date ...reason",
    ),
    ("health", "node freshness and schema lag", "--stale-days=30:int"),
    ("stale", "active nodes silent too long (exit 1 if any)", "--stale-days=30:int"),
    ("performance", "throughput and failure rate per node"),
    ("throughput", "declared versus applied records per entity"),
    ("unresolved", "open conflicts oldest first (exit 1 if any)", "...limit"),
    ("ageing", "unresolved conflicts by age band"),
    ("coverage", "entity kinds the active federation shares"),
    ("pipeline", "packages in flight and how long they have waited"),
    ("briefing", "one partner node on one page", "node_id:int"),
    ("manifest", "manifest travelling with one package", "package_id:int"),
    ("docket", "unresolved conflicts as a worklist"),
    ("reliability", "partners by package success"),
    ("balance", "inbound against outbound per node"),
    ("schema-drift", "partner schema lag and lead"),
    ("trust-review", "trust levels against behaviour"),
    ("export-nodes", "every node as CSV"),
    ("export-packages", "every package as CSV"),
    ("export-conflicts", "every conflict as CSV"),
    ("certificate", "node position statement", "node_id:int"),
    ("checklist", "exchange checklist for one phase", "phase"),
    ("scope-guidance", "sharing guidance for one scope", "scope@FEDERATION_SCOPES"),
    ("glossary", "federation terms as used here"),
    ("faq", "federation questions answered once"),
    ("timeline", "dated events for one node", "node_id:int"),
    ("history", "federation portfolio by year"),
    ("annual", "prose annual federation report", "year:int"),
    ("methods", "what the exchange numbers mean"),
    ("quality", "audit-readiness grade for one node", "node_id:int"),
    ("portfolio-quality", "live nodes by audit readiness"),
    (
        "preview-promotion",
        "whether trust promotion is earned",
        "node_id:int --trust!@FEDERATION_TRUST_LEVELS>target_trust",
    ),
    (
        "preview-scope",
        "what a scope change would share",
        "node_id:int --scope!@FEDERATION_SCOPES>target_scope",
    ),
    ("preview-retirement", "what retirement would strand", "node_id:int"),
    ("dashboard", "federation health (exit 1 if attention)"),
)


def _counts(args: argparse.Namespace, prefix: str) -> dict[str, int]:
    """Per-entity count options as the domain's counts mapping.

    Prepare options default to zero and are dropped by the domain;
    apply options default to absent, and giving any one of them
    makes the omitted entities count as zero applied.
    """
    counts: dict[str, int] = {}
    for entity in declarations.SYNC_ENTITY_KINDS:
        value = getattr(args, f"{prefix}{entity}")
        if value is not None:
            counts[entity] = int(value)
    return counts


def _prepare(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    package = federation.prepare_package(
        store,
        code=args.code,
        node_id=args.node_id,
        direction=args.direction,
        checksum=args.checksum,
        counts=_counts(args, ""),
        schema_version=args.schema_version,
        prepared_date=args.prepared_date,
        notes=args.notes,
    )
    return cli.record_result(package)


def _apply(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    applied = _counts(args, "applied_")
    package = federation_conflicts.apply_package(
        store,
        args.package_id,
        applied_counts=applied or None,
        waiver_reason=args.waiver_reason,
        waived_by=args.waived_by,
        applied_date=args.applied_date,
    )
    return cli.record_result(package)


def _close(outcome: str) -> cli.Handler:
    def handle(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
        package = federation.close_package(
            store, args.package_id, outcome=outcome, reason=args.reason
        )
        return cli.record_result(package)

    return handle


_FEDERATION_HANDLERS: dict[str, cli.Handler] = {
    "invite": cli.record(
        federation.invite_node,
        "code name country endpoint_reference contact_email trust_level scope"
        " scope_detail partner_site_id invited_date notes",
    ),
    "nodes": cli.listing(federation.list_nodes, "status trust_level scope country limit offset"),
    "node": cli.answer(federation_reports.node_summary, by="node_id"),
    "node-status": cli.record(federation.set_node_status, "status reason", by="node_id"),
    "heartbeat": cli.record(
        federation_conflicts.record_heartbeat,
        "seen_date reported_schema_version note",
        by="node_id",
    ),
    "heartbeats": cli.listing(federation.list_heartbeats, by="node_id"),
    "prepare": _prepare,
    "packages": cli.listing(federation.list_packages, "node_id direction status limit offset"),
    "package": cli.answer(federation_reports.package_summary, by="package_id"),
    "send": cli.record(federation.send_package, "sent_date", by="package_id"),
    "acknowledge": cli.record(
        federation.acknowledge_package, "applied_count acknowledged_date", by="package_id"
    ),
    "apply": _apply,
    "reject": _close("rejected"),
    "fail": _close("failed"),
    "conflict": cli.record(
        federation_conflicts.log_conflict,
        "entity record_key local_summary remote_summary detected_date notes",
        by="package_id",
    ),
    "conflicts": cli.listing(federation.list_conflicts, "package_id state entity limit offset"),
    "resolve": cli.record(
        federation_conflicts.resolve_conflict,
        "resolution resolved_by resolved_date",
        by="conflict_id",
    ),
    "waive": cli.record(
        federation_conflicts.waive_conflict, "reason waived_by waived_date", by="conflict_id"
    ),
    "health": cli.answer(federation_reports.node_health, "stale_days"),
    "stale": cli.flagged_answer(federation_reports.stale_nodes, "stale_days"),
    "performance": cli.answer(federation_reports.sync_performance),
    "throughput": cli.answer(federation_reports.throughput_by_entity),
    "unresolved": cli.flagged_answer(federation_reports.unresolved_conflicts, "limit"),
    "ageing": cli.answer(federation_reports.conflict_ageing),
    "coverage": cli.answer(federation_reports.scope_coverage),
    "pipeline": cli.answer(federation_reports.package_pipeline),
    "briefing": cli.answer(federation_briefing.node_briefing, by="node_id"),
    "manifest": cli.answer(federation_briefing.package_manifest, by="package_id"),
    "docket": cli.answer(federation_briefing.conflict_docket),
    "reliability": cli.answer(federation_analysis.node_reliability),
    "balance": cli.answer(federation_analysis.exchange_balance),
    "schema-drift": cli.answer(federation_analysis.schema_drift),
    "trust-review": cli.answer(federation_analysis.trust_review),
    "export-nodes": cli.answer(federation_export.nodes_csv),
    "export-packages": cli.answer(federation_export.packages_csv),
    "export-conflicts": cli.answer(federation_export.conflicts_csv),
    "certificate": cli.answer(federation_export.node_certificate, by="node_id"),
    "checklist": cli.answer(federation_checklist.checklist, pos="phase"),
    "scope-guidance": cli.answer(federation_checklist.scope_guidance, pos="scope"),
    "glossary": cli.answer(federation_checklist.glossary),
    "faq": cli.answer(federation_checklist.frequently_asked),
    "timeline": cli.answer(federation_history.node_timeline, by="node_id"),
    "history": cli.answer(federation_history.portfolio_history),
    "annual": cli.answer(federation_history.annual_report, pos="year"),
    "methods": cli.answer(federation_methods.method_notes),
    "quality": cli.answer(federation_quality.node_quality, by="node_id"),
    "portfolio-quality": cli.answer(federation_quality.portfolio_quality),
    "preview-promotion": cli.answer(
        federation_scenarios.promotion_preview, "target_trust", by="node_id"
    ),
    "preview-scope": cli.answer(federation_scenarios.scope_preview, "target_scope", by="node_id"),
    "preview-retirement": cli.answer(federation_scenarios.retirement_preview, by="node_id"),
    "dashboard": cli.dashboard(federation_reports.federation_dashboard),
}


GROUP = cli.Group(
    "federation",
    "multi-site federation and sync packages",
    _FEDERATION_COMMANDS,
    _FEDERATION_HANDLERS,
)
