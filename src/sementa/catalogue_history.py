"""Catalogue history: edition timelines and annual publishing.

Editions are citable, so their history is part of the citation.
Timelines reconstruct one edition from creation through releases;
portfolio history shows publishing cadence by year; the annual
report narrates what the bank showed the world and under what
terms.

Reading history:

- Superseded editions remain citable; history keeps them visible.
- Release clusters mark campaigns, not steady publishing.
- Embargo years correlate with external commitments worth naming.
- Annual figures come from the register, never from memory.
- New editors read the last three timelines before curating.
- Withdrawal entries keep their reason in every rendering.
- Portfolio gaps are planning inputs, not embarrassments.
- Release channels show where readers actually are.
"""

import datetime

from sementa import catalogue, validation
from sementa.store import Store


def edition_timeline(store: Store, edition_id: int) -> list[dict[str, object]]:
    """One edition's life as dated events."""
    edition = catalogue.get_edition(store, edition_id)
    events: list[dict[str, object]] = [
        {
            "date": str(edition.created_at)[:10],
            "event": "created",
            "detail": f"{edition.code} opened for {edition.audience}",
        }
    ]
    if edition.published_date is not None:
        events.append(
            {
                "date": edition.published_date.isoformat(),
                "event": "published",
                "detail": f"licence {edition.licence}",
            }
        )
    for release in catalogue.list_releases(store, edition_id):
        events.append(
            {
                "date": release.released_date.isoformat(),
                "event": "released",
                "detail": f"{release.format} via {release.channel}",
            }
        )
    if edition.status == "withdrawn":
        events.append({"date": "", "event": "withdrawn", "detail": edition.withdrawn_reason})
    return sorted(events, key=lambda row: str(row["date"]))


def portfolio_history(store: Store) -> dict[str, object]:
    """Publishing cadence across years and audiences."""
    editions = catalogue.list_editions(store)
    by_year: dict[int, int] = {}
    for edition in editions:
        if edition.published_date is not None:
            year = edition.published_date.year
            by_year[year] = by_year.get(year, 0) + 1
    return {
        "total_editions": len(editions),
        "published_by_year": [
            {"year": year, "published": by_year[year]} for year in sorted(by_year)
        ],
        "audiences": sorted({e.audience for e in editions}),
    }


def annual_report(store: Store, year: int, *, today: datetime.date | None = None) -> str:
    """The publishing year as a narrative for the annual report."""
    checked = validation.require_int("year", year, minimum=1900, maximum=2100)
    editions = catalogue.list_editions(store)
    published = [
        e for e in editions if e.published_date is not None and e.published_date.year == checked
    ]
    releases = [
        release
        for edition in editions
        for release in catalogue.list_releases(store, edition.id)
        if release.released_date.year == checked
    ]
    lines = [
        f"CATALOGUE ANNUAL REPORT {checked}",
        f"Editions published in {checked}: {len(published)}.",
        f"Renderings released in {checked}: {len(releases)}.",
    ]
    for edition in published:
        lines.append(f"- {edition.code} for {edition.audience} under {edition.licence}.")
    if not published:
        lines.append("No edition was published this year.")
    return "\n".join(lines)
