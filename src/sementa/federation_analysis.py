"""Federation analysis: reliability, trust, and exchange balance.

Throughput reports count packages; analysis judges the
federation -- which partners are reliable, whether trust levels
match behaviour, whether exchange is reciprocal or one-way, and
where schema drift threatens the next package.

Reading the analysis:

- Reliability ranks behaviour, not intentions or agreement age.
- Exchange balance flags one-way flows before partners resent them.
- Schema drift is discussed before it becomes refused packages.
- Trust review recommendations need a season of evidence.
"""

import statistics
from typing import cast

from sementa import federation, federation_reports, validation
from sementa.store import Store


def node_reliability(store: Store) -> list[dict[str, object]]:
    """Partners ranked by package success and conflict behaviour."""
    rows: list[dict[str, object]] = []
    for node in federation.list_nodes(store, limit=10000):
        packages = federation.list_packages(store, node_id=node.id, limit=10000)
        closed = [row for row in packages if row.status in {"applied", "acknowledged"}]
        failed = [row for row in packages if row.status in {"failed", "rejected"}]
        conflicts = [
            row
            for row in federation.list_conflicts(store, limit=10000)
            if federation.get_package(store, row.package_id).node_id == node.id
        ]
        waived = [row for row in conflicts if row.state == "waived"]
        rows.append(
            {
                "node_code": node.code,
                "trust_level": node.trust_level,
                "status": node.status,
                "packages": len(packages),
                "success_percent": validation.percent(len(closed), len(closed) + len(failed)),
                "conflicts": len(conflicts),
                "conflicts_per_package": (
                    round(len(conflicts) / len(packages), 2) if packages else None
                ),
                "waived_conflicts": len(waived),
                "reliability": (
                    "unproven"
                    if not closed and not failed
                    else "reliable"
                    if not failed and len(conflicts) <= len(packages)
                    else "watch"
                    if len(failed) <= len(closed)
                    else "unreliable"
                ),
            }
        )
    rows.sort(key=lambda row: str(row["node_code"]))
    return rows


def exchange_balance(store: Store) -> list[dict[str, object]]:
    """Inbound against outbound records per node: reciprocity check."""
    rows: list[dict[str, object]] = []
    for node in federation.list_nodes(store, limit=10000):
        packages = federation.list_packages(store, node_id=node.id, limit=10000)
        inbound = sum(row.declared_total for row in packages if row.direction == "inbound")
        outbound = sum(row.declared_total for row in packages if row.direction == "outbound")
        rows.append(
            {
                "node_code": node.code,
                "inbound_records": inbound,
                "outbound_records": outbound,
                "net_records": inbound - outbound,
                "balance": (
                    "balanced"
                    if inbound and outbound and 0.5 <= inbound / outbound <= 2.0
                    else "receiving_only"
                    if inbound and not outbound
                    else "sending_only"
                    if outbound and not inbound
                    else "lopsided"
                    if inbound or outbound
                    else "no_exchange"
                ),
            }
        )
    return rows


def schema_drift(store: Store) -> dict[str, object]:
    """How far partner schemas lag or lead the local schema."""
    health = federation_reports.node_health(store)
    nodes = cast("list[dict[str, object]]", health["nodes"])
    lags = [int(str(row["schema_lag"])) for row in nodes if row["schema_lag"] is not None]
    return {
        "local_schema_version": store.schema_version,
        "nodes_reporting": len(lags),
        "median_lag": statistics.median(lags) if lags else None,
        "worst_lag": max(lags) if lags else None,
        "nodes_ahead": sum(1 for row in nodes if row["schema_ahead"]),
        "nodes_current": sum(1 for lag in lags if lag == 0),
        "reading": (
            "partners ahead of local schema will have packages refused"
            if any(row["schema_ahead"] for row in nodes)
            else "no partner is ahead of the local schema"
        ),
    }


def trust_review(store: Store) -> list[dict[str, object]]:
    """Whether trust levels match observed partner behaviour."""
    reviews: list[dict[str, object]] = []
    for row in node_reliability(store):
        trust = str(row["trust_level"])
        reliability = str(row["reliability"])
        if trust == "provisional" and reliability == "reliable":
            recommendation = "consider_standard_trust"
        elif trust in {"standard", "full"} and reliability == "unreliable":
            recommendation = "consider_demotion"
        elif trust == "full" and int(str(row["waived_conflicts"])) > 5:
            recommendation = "review_waiver_habit"
        else:
            recommendation = "trust_matches_behaviour"
        reviews.append({**row, "recommendation": recommendation})
    return reviews
