"""Federation quality: audit readiness of partner exchange.

A federation can look connected and still fail an audit: stale
nodes, ageing conflicts, packages stuck in flight, schema drift.
Quality scoring grades each node on the hygiene a partner review
checks first, so cleanup happens before the annual meeting.

How to use the grades in practice:

- Run portfolio quality before every partner review round.
- Treat stale active nodes as the first cleanup queue.
- Clear ageing conflicts before discussing scope widening.
- Chase packages in flight past the apply-stale threshold.
- Never let schema drift coexist with a new exchange agreement.
- Re-grade after cleanup; the score should move visibly.
- Attach the quality grade to internal federation reviews.
- Grades are hygiene, not science; a ready node can still send
  records that clash, and a risky node can be scientifically vital.
- Score movement after cleanup is the management signal.
"""

import datetime

from sementa import declarations, federation, federation_reports, guidance, validation
from sementa.store import Store


def node_quality(
    store: Store, node_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one node, with findings."""
    node = federation.get_node(store, node_id)
    as_of = validation.resolve_today(today)
    summary = federation_reports.node_summary(store, node_id, today=as_of)
    score = 100.0
    findings: list[str] = []
    if summary["stale"]:
        score -= 30.0
        findings.append("active node is stale or never heard from")
    unresolved = int(str(summary["unresolved_conflicts"]))
    if unresolved:
        score -= min(25.0, 5.0 * unresolved)
        findings.append(f"{unresolved} unresolved conflict(s) block application")
    if summary["schema_ahead"]:
        score -= 20.0
        findings.append("node schema ahead of local; packages may be refused")
    packages = federation.list_packages(store, node_id=node_id, limit=10000)
    stuck = [
        row
        for row in packages
        if row.status in {"prepared", "sent"}
        and (as_of - row.prepared_date).days > declarations.FEDERATION_APPLY_STALE_DAYS
    ]
    if stuck:
        score -= min(15.0, 5.0 * len(stuck))
        findings.append(f"{len(stuck)} package(s) in flight past threshold")
    failed = [row for row in packages if row.status in {"failed", "rejected"}]
    if failed:
        score -= min(10.0, 2.0 * len(failed))
        findings.append(f"{len(failed)} failed or rejected package(s) on record")
    if not findings:
        findings.append("no audit hygiene findings")
    grade = guidance.audit_grade(score)
    return {
        "node_code": node.code,
        "grade": grade,
        "score": round(max(score, 0.0), 1),
        "findings": findings,
        "packages_checked": len(packages),
    }


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live node graded, worst audit readiness first."""
    rows = [
        node_quality(store, node.id, today=today)
        for node in federation.list_nodes(store, limit=10000)
        if node.status in {"invited", "active", "suspended"}
    ]
    rows.sort(key=lambda row: float(str(row["score"])))
    return rows
