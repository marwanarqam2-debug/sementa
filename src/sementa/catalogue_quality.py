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
    grade = guidance.Deductions()
    undecided = int(str(completeness["undecided"]))
    grade.deduct(
        min(40.0, undecided * 2.0),
        f"{undecided} active accessions undecided",
        when=bool(undecided),
    )
    grade.deduct(30.0, "no included entries", when=int(str(summary["included"])) == 0)
    grade.deduct(
        10.0,
        "published under embargo; release blocked",
        when=edition.embargoed_on(day) and edition.status == "published",
    )
    grade.deduct(5.0, "no named editor", when=not edition.editor)
    return grade.payload("edition_code", edition.code)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every edition graded, worst first."""
    return guidance.portfolio(store, catalogue.list_editions(store), edition_quality, today)
