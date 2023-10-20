"""Federation exports: partner-ready tables and node certificates.

Partners reconcile in spreadsheets. These exports render nodes,
packages, and conflicts as flat CSV, plus a certificate stating
one node's federation position for attachment to partner
correspondence. Checksums render in full; truncating them would
defeat the point of recording them.

Export discipline:

- Send nodes CSV for partner reviews, packages CSV for exchange
  reconciliation, and conflicts CSV for curator dockets.
- Keep filenames carrying the node code and export date.
- Never edit exported checksums in a spreadsheet and re-import
  them; the register is the record, exports are views.
- Attach the node certificate to partner correspondence so the
  position statement and tables cannot be separated.
- Verify checksums from the manifest, not from email bodies.
"""

from typing import cast

from sementa import federation, federation_reports, guidance
from sementa.store import Store


def nodes_csv(store: Store) -> str:
    """Every federation node with trust, scope, and freshness."""
    health = federation_reports.node_health(store)
    rows = [
        {
            "code": row["code"],
            "name": row["name"],
            "status": row["status"],
            "trust_level": row["trust_level"],
            "scope": row["scope"],
            "last_seen_date": row["last_seen_date"] or "",
            "days_since_seen": row["days_since_seen"],
            "stale": row["stale"],
            "heartbeats": row["heartbeats"],
            "in_flight": row["in_flight"],
        }
        for row in cast("list[dict[str, object]]", health["nodes"])
    ]
    return guidance.render_csv(
        [
            "code",
            "name",
            "status",
            "trust_level",
            "scope",
            "last_seen_date",
            "days_since_seen",
            "stale",
            "heartbeats",
            "in_flight",
        ],
        rows,
    )


def packages_csv(store: Store) -> str:
    """Every sync package with direction, counts, and checksum."""
    rows = []
    for package in federation.list_packages(store, limit=10000):
        node = federation.get_node(store, package.node_id)
        rows.append(
            {
                "code": package.code,
                "node_code": node.code,
                "direction": package.direction,
                "status": package.status,
                "checksum": package.checksum,
                "schema_version": package.schema_version,
                "declared_total": package.declared_total,
                "applied_total": package.applied_total,
                "prepared_date": package.prepared_date.isoformat(),
            }
        )
    return guidance.render_csv(
        [
            "code",
            "node_code",
            "direction",
            "status",
            "checksum",
            "schema_version",
            "declared_total",
            "applied_total",
            "prepared_date",
        ],
        rows,
    )


def conflicts_csv(store: Store) -> str:
    """Every sync conflict with state and resolution."""
    rows = []
    for conflict in federation.list_conflicts(store, limit=10000):
        package = federation.get_package(store, conflict.package_id)
        rows.append(
            {
                "package_code": package.code,
                "entity": conflict.entity,
                "record_key": conflict.record_key,
                "state": conflict.state,
                "resolution": conflict.resolution or "",
                "resolved_by": conflict.resolved_by,
                "detected_date": conflict.detected_date.isoformat(),
                "waiver_reason": conflict.waiver_reason,
            }
        )
    return guidance.render_csv(
        [
            "package_code",
            "entity",
            "record_key",
            "state",
            "resolution",
            "resolved_by",
            "detected_date",
            "waiver_reason",
        ],
        rows,
    )


def node_certificate(store: Store, node_id: int) -> str:
    """Statement of one node's federation position for partners."""
    node = federation.get_node(store, node_id)
    summary = federation_reports.node_summary(store, node_id)
    return "\n".join(
        [
            "FEDERATION NODE CERTIFICATE",
            f"Node: {node.code} -- {node.name} ({node.country or 'country unrecorded'})",
            f"Status: {node.status}; trust: {node.trust_level}; scope: {node.scope}",
            f"Endpoint reference: {node.endpoint_reference or 'none recorded'}",
            f"Last seen: {node.last_seen_date.isoformat() if node.last_seen_date else 'never'}",
            f"Packages by status: {summary['packages_by_status']}",
            f"Unresolved conflicts: {summary['unresolved_conflicts']}",
            "Packages travel by trusted channels; this registry is the ledger,",
            "not the transport, and carries no payload itself.",
        ]
    )
