"""Budget quality: audit readiness of the grant portfolio.

A grant can be inside its lines and still fail an audit: missing
references, stale commitments, undecided spend, reports overdue.
Quality scoring grades each grant on the hygiene an auditor
checks first, so cleanup happens before the funder asks.

How to use the grades in practice:

- Run portfolio quality before every funder reporting round.
- Treat missing invoice references as the first cleanup queue.
- Clear stale pending spend before discussing new commitments.
- Release or chase commitments past their expected dates.
- Never let an overdue report coexist with a new proposal.
- Allocate remaining award headroom or explain it to the funder.
- Re-grade after cleanup; the score should move visibly.
- Attach the quality grade to internal grant reviews.
"""

import datetime

from sementa import budget, budget_reports, budget_spend, declarations, validation
from sementa.store import Store


def grant_quality(
    store: Store, grant_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one grant, with reasons."""
    grant = budget.get_grant(store, grant_id)
    as_of = validation.resolve_today(today)
    lines = budget.list_lines(store, grant_id=grant_id, limit=10000)
    line_ids = {line.id for line in lines}
    expenditures = [
        row for row in budget_spend.list_expenditures(store, limit=10000) if row.line_id in line_ids
    ]
    commitments = [
        row for row in budget_spend.list_commitments(store, limit=10000) if row.line_id in line_ids
    ]
    score = 100.0
    findings: list[str] = []
    missing_references = [
        row for row in expenditures if row.status == "approved" and not row.reference
    ]
    if missing_references:
        score -= min(25.0, 5.0 * len(missing_references))
        findings.append(
            f"{len(missing_references)} approved expenditure(s) lack invoice references"
        )
    stale_pending = [
        row
        for row in expenditures
        if row.status == "pending"
        and (as_of - row.spent_date).days > declarations.EXPENDITURE_STALE_DAYS
    ]
    if stale_pending:
        score -= min(20.0, 4.0 * len(stale_pending))
        findings.append(f"{len(stale_pending)} pending expenditure(s) are stale")
    stale_commitments = [
        row
        for row in commitments
        if row.status == "open" and row.expected_date is not None and row.expected_date < as_of
    ]
    if stale_commitments:
        score -= min(15.0, 5.0 * len(stale_commitments))
        findings.append(f"{len(stale_commitments)} commitment(s) past expected date")
    overdue_reports = [
        row
        for row in budget.list_deadlines(store, grant_id)
        if row.status == "pending" and row.due_date < as_of
    ]
    if overdue_reports:
        score -= min(25.0, 10.0 * len(overdue_reports))
        findings.append(f"{len(overdue_reports)} funder report(s) overdue")
    summary = budget_reports.grant_summary(store, grant_id)
    if int(str(summary["unallocated_cents"])) > 0 and grant.status == "active":
        score -= 5.0
        findings.append("part of the award is still unallocated to lines")
    if not findings:
        findings.append("no audit hygiene findings")
    grade = (
        "audit_ready"
        if score >= 90.0
        else "minor_cleanup"
        if score >= 75.0
        else "needs_work"
        if score >= 55.0
        else "audit_risk"
    )
    return {
        "grant_code": grant.code,
        "grade": grade,
        "score": round(max(score, 0.0), 1),
        "findings": findings,
        "expenditures_checked": len(expenditures),
        "commitments_checked": len(commitments),
    }


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live grant graded, worst audit readiness first."""
    rows = [
        grant_quality(store, grant.id, today=today)
        for grant in budget.list_grants(store, limit=10000)
        if grant.is_live
    ]
    rows.sort(key=lambda row: float(str(row["score"])))
    return rows
