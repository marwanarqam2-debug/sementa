"""Catalogue analysis: reach, bands, featuring, and licences.

Reports count editions; analysis asks whether the publishing
programme represents the collection honestly. Audience reach shows
who can see what, band distribution shows how much of the public
catalogue is actually orderable, featured balance checks the shop
window against family breadth, and licence review flags editions
whose terms no longer match their audience.

Reading the analysis:

- A public catalogue mostly banded none is a promise problem.
- Featured clustering misrepresents breadth however complete.
- Licence drift is corrected by supersession, never silent edit.
- Reach without releases is intention, not publication.
- Band distribution is reviewed with regeneration planners present.
- Featured balance is checked before photography is commissioned.
- Licence review findings go to editors, not to web staff.
"""

import datetime
from typing import cast

from sementa import catalogue, declarations, validation
from sementa.store import Store


def audience_reach(store: Store) -> list[dict[str, object]]:
    """Published editions and releases per audience."""
    rows: list[dict[str, object]] = []
    for audience in declarations.CATALOGUE_AUDIENCES:
        editions = catalogue.list_editions(store, audience=audience)
        published = [e for e in editions if e.status in ("published", "superseded")]
        releases = sum(len(catalogue.list_releases(store, e.id)) for e in editions)
        rows.append(
            {
                "audience": audience,
                "editions": len(editions),
                "published": len(published),
                "releases": releases,
                "latest": max(
                    (e.published_date for e in published if e.published_date),
                    default=None,
                ),
            }
        )
    return rows


def band_distribution(store: Store, edition_id: int) -> dict[str, object]:
    """Availability bands across included entries, with a reading."""
    summary = catalogue.edition_summary(store, edition_id)
    bands = cast("dict[str, int]", summary["availability_bands"])
    included = int(str(summary["included"]))
    empty = int(bands.get("none", 0))
    share = validation.percent(empty, included) or 0.0
    if included == 0:
        reading = "no included entries; nothing is being promised"
    elif share >= 50.0:
        reading = "most listed accessions are unorderable; curate or regenerate"
    elif share >= 25.0:
        reading = "a quarter of the listing is unorderable; watch ordering complaints"
    else:
        reading = "the listing mostly describes orderable seed"
    return {
        "edition_id": edition_id,
        "included": included,
        "bands": bands,
        "none_percent": share,
        "reading": reading,
    }


def featured_balance(store: Store, edition_id: int) -> dict[str, object]:
    """Featured entries per family against included breadth."""
    rows = catalogue.entry_detail(store, edition_id)
    included = [row for row in rows if row["decision"] == "included"]
    featured = [row for row in included if row["featured"]]
    families = {str(row["family"]) for row in included}
    featured_families = {str(row["family"]) for row in featured}
    return {
        "edition_id": edition_id,
        "included": len(included),
        "featured": len(featured),
        "families": len(families),
        "featured_families": len(featured_families),
        "unfeatured_families": sorted(families - featured_families),
        "reading": (
            "shop window spans the collection"
            if featured_families == families and families
            else "some families never reach the shop window"
        ),
    }


def licence_review(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Editions whose licence, embargo, or age needs editor attention."""
    day = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for edition in catalogue.list_editions(store):
        flags: list[str] = []
        if edition.public and edition.licence == "all_rights_reserved":
            flags.append("public edition under all-rights-reserved; confirm intent")
        if edition.embargoed_on(day) and edition.status == "published":
            flags.append("published but embargoed; release is blocked")
        if (
            edition.published_date is not None
            and (day - edition.published_date).days > declarations.CATALOGUE_STALE_DAYS
            and edition.status == "published"
        ):
            flags.append("published edition is stale; plan a successor")
        if flags:
            rows.append({"edition_code": edition.code, "status": edition.status, "flags": flags})
    return rows
