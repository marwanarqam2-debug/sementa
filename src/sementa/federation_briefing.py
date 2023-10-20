"""Federation briefings: node and package pages for partner calls.

Reports return rows; briefings return pages -- the node summary
read before a partner call, the package manifest that travels
with a sync package, and the conflict docket a curator works
through. Trust, scope, and staleness are stated plainly because
federation decisions are trust decisions.

Reading briefings:

- Node briefings open partner calls; stale and schema lines first.
- Manifests travel with packages so partners verify before applying.
- Dockets are worked oldest first, in the open, with resolvers named.
- Provisional trust warnings appear wherever waivers are discussed.
"""

import datetime
from typing import cast

from sementa import declarations, federation, federation_reports
from sementa.store import Store


def node_briefing(store: Store, node_id: int, *, today: datetime.date | None = None) -> str:
    """One partner node on one page: trust, scope, traffic, freshness."""
    node = federation.get_node(store, node_id)
    summary = federation_reports.node_summary(store, node_id, today=today)
    lines = [
        f"NODE {node.code} -- {node.name} ({node.country or 'country unrecorded'})",
        f"Status {node.status}; trust {node.trust_level}; scope {node.scope}",
        f"Endpoint {node.endpoint_reference or 'none recorded'}",
        f"Contact {node.contact_email or 'unrecorded'}",
        f"Invited {node.invited_date.isoformat()};"
        f" last seen {node.last_seen_date.isoformat() if node.last_seen_date else 'never'}",
        f"Days since seen: {summary['days_since_seen']}; stale: {summary['stale']}",
        f"Reported schema {node.last_schema_version}; local schema {store.schema_version}",
        f"Scope entities: {', '.join(cast('list[str]', summary['scope_entities']))}",
        f"Packages by status: {summary['packages_by_status']}",
        f"Packages by direction: {summary['packages_by_direction']}",
        f"Unresolved conflicts: {summary['unresolved_conflicts']};"
        f" heartbeats recorded: {summary['heartbeats']}",
    ]
    if summary["partner_site_code"]:
        lines.append(f"Also safety-duplication site {summary['partner_site_code']}")
    if node.trust_level == "provisional":
        lines.append("Provisional trust: conflicts must be resolved, never waived.")
    if summary["schema_ahead"]:
        lines.append("Node reports a newer schema; packages may be refused until upgrade.")
    if node.notes:
        lines.append(f"Notes: {node.notes}")
    return "\n".join(lines)


def package_manifest(store: Store, package_id: int) -> str:
    """Manifest travelling with one sync package."""
    summary = federation_reports.package_summary(store, package_id)
    package = federation.get_package(store, package_id)
    node = federation.get_node(store, package.node_id)
    lines = [
        f"SYNC PACKAGE MANIFEST {package.code}",
        f"Node {node.code} ({node.name}); direction {package.direction}",
        f"Status {package.status}; prepared {package.prepared_date.isoformat()}",
        f"Checksum sha256:{package.checksum}",
        f"Schema version {package.schema_version} (local {store.schema_version})",
        f"Declared total {package.declared_total} records",
    ]
    for count in cast("list[dict[str, object]]", summary["counts"]):
        lines.append(
            f"  {count['entity']}: declared {count['declared_count']},"
            f" applied {count['applied_count']}"
        )
    if package.applied_total is not None:
        lines.append(
            f"Applied total {package.applied_total}"
            f" ({summary['applied_percent']} percent of declared)"
        )
    if summary["unresolved_conflicts"]:
        lines.append(f"Unresolved conflicts: {summary['unresolved_conflicts']}")
    if package.failure_reason:
        lines.append(f"Failure reason: {package.failure_reason}")
    lines.append("Verify the checksum before applying; counts never exceed declared.")
    return "\n".join(lines)


def conflict_docket(store: Store, *, today: datetime.date | None = None) -> str:
    """Unresolved conflicts as a curator worklist, oldest first."""
    rows = federation_reports.unresolved_conflicts(store, today=today)
    if not rows:
        return "No unresolved federation conflicts."
    lines = [f"UNRESOLVED CONFLICTS: {len(rows)}"]
    for row in rows:
        lines.append(
            f"#{row['conflict_id']} {row['entity']} {row['record_key']}"
            f" from {row['node_code']} package {row['package_code']}"
            f" ({row['age_days']} days old)"
        )
        lines.append(f"  local: {row['local_summary']}")
        lines.append(f"  remote: {row['remote_summary']}")
    lines.append(
        f"Waivers are refused for provisional nodes; stale threshold"
        f" {declarations.FEDERATION_STALE_DAYS} days applies to nodes, not conflicts."
    )
    return "\n".join(lines)
