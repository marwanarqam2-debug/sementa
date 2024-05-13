"""Federation history: how exchange accumulated, in order.

Registers answer what exists; history answers how the federation
grew -- when nodes joined, which years carried the packages,
where conflicts clustered, and what the annual report should
say. Curators inherit partnerships whose past is usually oral
tradition; this renders it from the register.

Reading the history:

- Timelines explain a partnership to a new manager in one screen.
- Portfolio years show whether federation is growing or thinning.
- Annual reports quote history figures, not memory.
- Conflict clusters often mark schema or mapping changes.
- Retired nodes remain in history; live exposure excludes them.
- Heartbeat gaps in timelines explain stale findings at a glance.
- Package clusters mark exchange campaigns, not steady flow.
- Conflict years correlate with schema changes worth investigating.
- Annual narrative figures come from the register, never memory.
- New managers read node timelines before their first partner call.
- Portfolio years inform whether to recruit more partners.
"""

import datetime

from sementa import federation, federation_reports, guidance, validation
from sementa.store import Store


def node_timeline(store: Store, node_id: int) -> list[dict[str, object]]:
    """Every dated event for one node, chronological."""
    node = federation.get_node(store, node_id)
    events = [
        guidance.timeline_event(
            node.invited_date, "invited", f"trust {node.trust_level}, scope {node.scope}"
        )
    ]
    for package in federation.list_packages(store, node_id=node_id, limit=10000):
        events.append(
            guidance.timeline_event(
                package.prepared_date,
                f"package_{package.direction}",
                f"{package.code} declared {package.declared_total}, status {package.status}",
            )
        )
        if package.applied_date is not None:
            events.append(
                guidance.timeline_event(
                    package.applied_date,
                    "package_applied",
                    f"{package.code} applied {package.applied_total}",
                )
            )
    for beat in federation.list_heartbeats(store, node_id):
        events.append(
            guidance.timeline_event(
                beat.seen_date,
                "heartbeat",
                beat.note or f"schema {beat.reported_schema_version}",
            )
        )
    return guidance.chronological(events, stamp_key="node_code", stamp=node.code)


def portfolio_history(store: Store) -> dict[str, object]:
    """Federation by year: nodes joined, packages, conflicts."""
    nodes = federation.list_nodes(store, limit=10000)
    packages = federation.list_packages(store, limit=10000)
    conflicts = federation.list_conflicts(store, limit=10000)
    return {
        "total_nodes": len(nodes),
        "active_nodes": sum(1 for node in nodes if node.status == "active"),
        "total_packages": len(packages),
        "total_conflicts": len(conflicts),
        "yearly": guidance.yearly_counts(
            ("nodes_invited", [node.invited_date.year for node in nodes]),
            ("packages", [package.prepared_date.year for package in packages]),
            ("conflicts", [conflict.detected_date.year for conflict in conflicts]),
        ),
    }


def annual_report(store: Store, year: int, *, today: datetime.date | None = None) -> str:
    """Prose annual report for one calendar year of federation."""
    checked_year = validation.require_int("year", year, minimum=1900, maximum=2200)
    as_of = validation.resolve_today(today)
    packages = [
        row
        for row in federation.list_packages(store, limit=10000)
        if row.prepared_date.year == checked_year
    ]
    applied = [row for row in packages if row.status == "applied"]
    failed = [row for row in packages if row.status in {"failed", "rejected"}]
    lines = [
        f"FEDERATION ANNUAL REPORT {checked_year}",
        f"Prepared {as_of.isoformat()} from the federation register.",
        f"Packages prepared in {checked_year}: {len(packages)}.",
        f"Packages applied: {len(applied)}; failed or rejected: {len(failed)}.",
    ]
    for node in federation.list_nodes(store, limit=10000):
        if node.invited_date.year == checked_year:
            lines.append(
                f"New node {node.code} ({node.name}): trust {node.trust_level},"
                f" scope {node.scope}."
            )
    health = federation_reports.node_health(store, today=as_of)
    lines.append(f"Stale active nodes at report date: {health['stale_nodes']}.")
    ageing = federation_reports.conflict_ageing(store, today=as_of)
    lines.append(f"Unresolved conflicts carried forward: {ageing['unresolved']}.")
    coverage = federation_reports.scope_coverage(store)
    lines.append(f"Scope coverage: {coverage}")
    lines.append("Packages travel by trusted channels; federation is the ledger.")
    return "\n".join(lines)
