"""Catalogue quality: audit-readiness grading for editions.

An edition can be published and still be poor: undecided accessions,
featured entries without stock, stale snapshots, embargoes nobody
lifted. Quality grading turns those hygiene findings into one score
editors can track between editions.

Using quality well:

- Grade before submission, not after publication.
- Findings name the fix; scores only rank the work.
- Attach the grade to editorial review minutes.
- Grades are hygiene, not scholarship; a ready edition can still
  feature the wrong accessions beautifully.
- Score movement between editions is the management signal.
"""

import datetime

from sementa import catalogue, catalogue_reports, guidance, validation
from sementa.store import Store


def edition_quality(
    store: Store, edition_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness score and findings for one edition."""
    edition = catalogue.get_edition(store, edition_id)
    day = validation.resolve_today(today)
    completeness = catalogue_reports.completeness(store, edition_id)
    summary = catalogue.edition_summary(store, edition_id)
    findings: list[str] = []
    score = 100.0
    undecided = int(str(completeness["undecided"]))
    if undecided:
        score -= min(40.0, undecided * 2.0)
        findings.append(f"{undecided} active accessions undecided")
    if int(str(summary["included"])) == 0:
        score -= 30.0
        findings.append("no included entries")
    if edition.embargoed_on(day) and edition.status == "published":
        score -= 10.0
        findings.append("published under embargo; release blocked")
    if not edition.editor:
        score -= 5.0
        findings.append("no named editor")
    score = max(0.0, score)
    if not findings:
        findings.append("no audit hygiene findings")
    return {
        "edition_code": edition.code,
        "score": score,
        "grade": guidance.audit_grade(score),
        "findings": findings,
    }


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every edition graded, worst first."""
    rows = [
        edition_quality(store, edition.id, today=today)
        for edition in catalogue.list_editions(store)
    ]
    return sorted(rows, key=lambda row: float(str(row["score"])))
