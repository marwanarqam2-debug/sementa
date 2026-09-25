"""Federation reports: node health, throughput, conflict ageing.

The registry answers what was exchanged; these reports answer
whether the federation is actually alive -- which active nodes have
gone quiet, which partners' packages keep failing, how long clashes
have sat unresolved, and whether the shared scopes between them
cover the collection or only its passport data.
"""

import datetime
import typing

from sementa import declarations, federation, validation
from sementa.store import Store


def node_summary(
    store: Store, node_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One node with its site link, traffic, and freshness."""
    node = federation.get_node(store, node_id)
    as_of = validation.resolve_today(today)
    days = None if node.last_seen_date is None else (as_of - node.last_seen_date).days
    site_code = None
    if node.partner_site_id is not None:
        site = store.require_row("partner site", "partner_sites", node.partner_site_id)
        site_code = str(site["code"])
    return {
        "node": node.as_dict(),
        "partner_site_code": site_code,
        "scope_entities": list(declarations.FEDERATION_SCOPE_ENTITIES[node.scope]),
        "packages_by_status": store.grouped_counts(
            "sync_packages", "status", "node_id = ?", (node_id,)
        ),
        "packages_by_direction": store.grouped_counts(
            "sync_packages", "direction", "node_id = ?", (node_id,)
        ),
        "unresolved_conflicts": store.count_query(
            "SELECT COUNT(*) FROM sync_conflicts"
            " WHERE state = 'unresolved' AND package_id IN"
            " (SELECT id FROM sync_packages WHERE node_id = ?)",
            (node_id,),
        ),
        "heartbeats": store.count("node_heartbeats", "node_id = ?", (node_id,)),
        "days_since_seen": days,
        "stale": node.status == "active"
        and (days is None or days > declarations.FEDERATION_STALE_DAYS),
        "schema_ahead": node.last_schema_version is not None
        and node.last_schema_version > store.schema_version,
    }


def package_summary(store: Store, package_id: int) -> dict[str, object]:
    """One package with its counts by entity and its conflicts."""
    package = federation.get_package(store, package_id)
    conflicts = federation.list_conflicts(store, package_id=package_id, limit=10000)
    return {
        "package": package.as_dict(),
        "node_code": federation.get_node(store, package.node_id).code,
        "counts": [row.as_dict() for row in federation.list_package_counts(store, package_id)],
        "conflicts": [row.as_dict() for row in conflicts],
        "unresolved_conflicts": sum(1 for row in conflicts if row.open),
        "applied_percent": (
            None
            if package.applied_total is None
            else validation.percent(package.applied_total, package.declared_total)
        ),
    }


def node_health(
    store: Store,
    *,
    stale_days: int = declarations.FEDERATION_STALE_DAYS,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Every node with its freshness, stalest active node first.

    Silence means different things by status: an invited node has
    not started, a suspended node is expected quiet, but an active
    node past the stale threshold -- or never heard from at all --
    is a partner whose packages will start failing without warning.
    """
    threshold = validation.require_int("stale_days", stale_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT node.id AS node_id, node.code AS code, node.name AS name,"
        " node.status AS status, node.trust_level AS trust_level, node.scope AS scope,"
        " node.last_seen_date AS last_seen_date,"
        " node.last_schema_version AS last_schema_version,"
        " (SELECT COUNT(*) FROM node_heartbeats AS beat WHERE beat.node_id = node.id)"
        "  AS heartbeats,"
        " (SELECT COUNT(*) FROM sync_packages AS pkg WHERE pkg.node_id = node.id"
        "   AND pkg.status IN ('prepared', 'sent')) AS in_flight"
        " FROM federation_nodes AS node ORDER BY node.code"
    )
    for row in rows:
        seen = row["last_seen_date"]
        days = None if seen is None else (as_of - datetime.date.fromisoformat(str(seen))).days
        row["days_since_seen"] = days
        row["stale"] = row["status"] == "active" and (days is None or days > threshold)
        reported = row["last_schema_version"]
        row["schema_ahead"] = reported is not None and int(str(reported)) > store.schema_version
        row["schema_lag"] = None if reported is None else store.schema_version - int(str(reported))
    rows.sort(key=lambda row: (not row["stale"], -(int(str(row["days_since_seen"] or 10**6)))))
    return {
        "as_of": as_of.isoformat(),
        "stale_days": threshold,
        "local_schema_version": store.schema_version,
        "nodes": rows,
        "stale_nodes": sum(1 for row in rows if row["stale"]),
        "never_seen_active": sum(
            1 for row in rows if row["status"] == "active" and row["last_seen_date"] is None
        ),
        "by_status": store.grouped_counts("federation_nodes", "status"),
    }


def stale_nodes(
    store: Store,
    *,
    stale_days: int = declarations.FEDERATION_STALE_DAYS,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Active nodes silent past the threshold (exit 1 if any)."""
    health = node_health(store, stale_days=stale_days, today=today)
    nodes = typing.cast(list[dict[str, object]], health["nodes"])
    return [row for row in nodes if row["stale"]]


def sync_performance(store: Store) -> list[dict[str, object]]:
    """Throughput and failure rate per node, both directions.

    Failure rate is over closed packages only: a package still in
    flight has not succeeded or failed yet, and counting it either
    way would flatter or condemn a partner for packages in transit.
    Rejected and failed both count against the rate but stay
    separate columns, because a partner who rejects cleanly is a
    different problem from a channel that corrupts files.
    """
    rows = store.query_dicts(
        "SELECT node.code AS code, node.status AS status, node.trust_level AS trust_level,"
        " COUNT(pkg.id) AS packages,"
        " COALESCE(SUM(pkg.direction = 'outbound'), 0) AS outbound,"
        " COALESCE(SUM(pkg.direction = 'inbound'), 0) AS inbound,"
        " COALESCE(SUM(pkg.status IN ('acknowledged', 'applied')), 0) AS completed,"
        " COALESCE(SUM(pkg.status = 'rejected'), 0) AS rejected,"
        " COALESCE(SUM(pkg.status = 'failed'), 0) AS failed,"
        " COALESCE(SUM(pkg.status IN ('prepared', 'sent')), 0) AS in_flight,"
        " COALESCE(SUM(pkg.declared_total), 0) AS declared_records,"
        " COALESCE(SUM(pkg.applied_total), 0) AS applied_records,"
        " AVG(CASE WHEN pkg.applied_date IS NOT NULL"
        "     THEN julianday(pkg.applied_date) - julianday(pkg.prepared_date)"
        "     WHEN pkg.acknowledged_date IS NOT NULL"
        "     THEN julianday(pkg.acknowledged_date) - julianday(pkg.prepared_date) END)"
        "  AS mean_days_to_close"
        " FROM federation_nodes AS node"
        " LEFT JOIN sync_packages AS pkg ON pkg.node_id = node.id"
        " GROUP BY node.id ORDER BY node.code"
    )
    for row in rows:
        closed = int(str(row["completed"])) + int(str(row["rejected"])) + int(str(row["failed"]))
        row["closed_packages"] = closed
        row["failure_rate_percent"] = validation.percent(
            int(str(row["rejected"])) + int(str(row["failed"])), closed
        )
        row["applied_percent"] = validation.percent(
            int(str(row["applied_records"])), int(str(row["declared_records"]))
        )
    return validation.round_row_fields(rows, "mean_days_to_close")


def throughput_by_entity(store: Store) -> list[dict[str, object]]:
    """Declared versus applied records per entity kind, all nodes."""
    rows = store.query_dicts(
        "SELECT entity, COUNT(DISTINCT package_id) AS packages,"
        " SUM(declared_count) AS declared_records,"
        " COALESCE(SUM(applied_count), 0) AS applied_records,"
        " SUM(applied_count IS NOT NULL) AS settled_packages"
        " FROM sync_package_counts GROUP BY entity ORDER BY entity"
    )
    seen = {str(row["entity"]) for row in rows}
    for entity in declarations.SYNC_ENTITY_KINDS:
        if entity not in seen:
            rows.append(
                {
                    "entity": entity,
                    "packages": 0,
                    "declared_records": 0,
                    "applied_records": 0,
                    "settled_packages": 0,
                }
            )
    for row in rows:
        row["applied_percent"] = validation.percent(
            int(str(row["applied_records"])), int(str(row["declared_records"]))
        )
    rows.sort(key=lambda row: str(row["entity"]))
    return rows


def unresolved_conflicts(
    store: Store, *, limit: int = 500, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open clashes oldest first, with the node that sent them."""
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT conflict.id AS conflict_id, pkg.code AS package_code,"
        " node.code AS node_code, conflict.entity AS entity,"
        " conflict.record_key AS record_key, conflict.local_summary AS local_summary,"
        " conflict.remote_summary AS remote_summary,"
        " conflict.detected_date AS detected_date"
        " FROM sync_conflicts AS conflict"
        " JOIN sync_packages AS pkg ON pkg.id = conflict.package_id"
        " JOIN federation_nodes AS node ON node.id = pkg.node_id"
        " WHERE conflict.state = 'unresolved'"
        " ORDER BY conflict.detected_date, conflict.id LIMIT ?",
        (window,),
    )
    for row in rows:
        detected = datetime.date.fromisoformat(str(row["detected_date"]))
        row["age_days"] = (as_of - detected).days
    return rows


def conflict_ageing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Unresolved clashes bucketed by age, split by entity and node.

    An unresolved conflict blocks its package, so ageing here is
    also the age of the oldest data the collection has refused to
    absorb; the buckets reuse the loan-ageing bands so a curator
    reads one ageing language across the whole application.
    """
    as_of = validation.resolve_today(today)
    ages = [
        (as_of - datetime.date.fromisoformat(str(row["detected_date"]))).days
        for row in store.query_dicts(
            "SELECT detected_date FROM sync_conflicts WHERE state = 'unresolved'"
        )
    ]
    return {
        "as_of": as_of.isoformat(),
        "unresolved": len(ages),
        "buckets": validation.overdue_buckets(ages),
        "oldest_age_days": max(ages) if ages else None,
        "by_entity": store.grouped_counts("sync_conflicts", "entity", "state = 'unresolved'"),
        "by_resolution": store.grouped_counts("sync_conflicts", "resolution", "state = 'resolved'"),
        "waived": store.count("sync_conflicts", "state = 'waived'"),
    }


def scope_coverage(store: Store) -> dict[str, object]:
    """Which entity kinds the active federation actually shares.

    A federation of passport-only nodes looks connected while
    viability and inventory data never move; coverage per entity
    kind, over active nodes only, is the honest picture.
    """
    active = federation.list_nodes(store, status="active", limit=10000)
    coverage = []
    for entity in declarations.SYNC_ENTITY_KINDS:
        covering = [
            node.code
            for node in active
            if entity in declarations.FEDERATION_SCOPE_ENTITIES[node.scope]
        ]
        coverage.append(
            {
                "entity": entity,
                "active_nodes_covering": len(covering),
                "node_codes": covering,
                "coverage_percent": validation.percent(len(covering), len(active)),
            }
        )
    return {
        "active_nodes": len(active),
        "by_scope": store.grouped_counts("federation_nodes", "scope", "status = 'active'"),
        "by_trust_level": store.grouped_counts(
            "federation_nodes", "trust_level", "status = 'active'"
        ),
        "entities": coverage,
        "uncovered_entities": [
            row["entity"] for row in coverage if not row["active_nodes_covering"]
        ],
    }


def package_pipeline(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Packages in flight, and how long the oldest have waited."""
    as_of = validation.resolve_today(today)
    waiting = store.query_dicts(
        "SELECT pkg.code AS code, node.code AS node_code, pkg.direction AS direction,"
        " pkg.status AS status, pkg.prepared_date AS prepared_date,"
        " pkg.declared_total AS declared_total"
        " FROM sync_packages AS pkg"
        " JOIN federation_nodes AS node ON node.id = pkg.node_id"
        " WHERE pkg.status IN ('prepared', 'sent')"
        " ORDER BY pkg.prepared_date, pkg.code"
    )
    for row in waiting:
        prepared = datetime.date.fromisoformat(str(row["prepared_date"]))
        row["waiting_days"] = (as_of - prepared).days
    return {
        "as_of": as_of.isoformat(),
        "by_status": store.grouped_counts("sync_packages", "status"),
        "by_direction": store.grouped_counts("sync_packages", "direction"),
        "in_flight": waiting,
        "awaiting_application": sum(1 for row in waiting if row["direction"] == "inbound"),
        "awaiting_acknowledgement": sum(
            1 for row in waiting if row["direction"] == "outbound" and row["status"] == "sent"
        ),
    }


def federation_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Federation health: silence, blockages, and recent failures."""
    as_of = validation.resolve_today(today)
    health = node_health(store, today=as_of)
    ageing = conflict_ageing(store, today=as_of)
    pipeline = package_pipeline(store, today=as_of)
    in_flight = typing.cast(list[dict[str, object]], pipeline["in_flight"])
    stale_apply = sum(
        1
        for row in in_flight
        if row["direction"] == "inbound"
        and int(str(row["waiting_days"])) > declarations.FEDERATION_APPLY_STALE_DAYS
    )
    recent_failures = store.count(
        "sync_packages",
        "status IN ('failed', 'rejected') AND prepared_date >= ?",
        ((as_of - datetime.timedelta(days=30)).isoformat(),),
    )
    return validation.checked_dashboard(
        (int(str(health["stale_nodes"])), "{n} active node(s) silent past the stale threshold"),
        (int(str(ageing["unresolved"])), "{n} sync conflict(s) unresolved"),
        (stale_apply, "{n} inbound package(s) awaiting application too long"),
        (recent_failures, "{n} package(s) failed or rejected in the last 30 days"),
        nodes=store.count("federation_nodes"),
        packages=store.count("sync_packages"),
        health=health,
        performance=sync_performance(store),
        throughput_by_entity=throughput_by_entity(store),
        conflict_ageing=ageing,
        scope_coverage=scope_coverage(store),
        pipeline=pipeline,
    )
