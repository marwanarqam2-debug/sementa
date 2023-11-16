"""Catalogue reports: completeness, featuring balance, staleness, embargoes.

An edition is a claim about the collection, and these reports audit
that claim: how much of the active collection an edition actually
decided on, whether featuring spreads across families or clusters on
favourites, whether a published edition has gone stale as accessions
were deaccessioned under it, and which embargoes are holding releases
back or have quietly lapsed with nothing issued.
"""

import datetime

from sementa import declarations, validation
from sementa.catalogue import get_edition
from sementa.store import Store

_ENTRY_JOIN = (
    " FROM catalogue_entries AS entry"
    " JOIN accessions AS acc ON acc.id = entry.accession_id"
    " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
)


def completeness(store: Store, edition_id: int) -> dict[str, object]:
    """How much of the active collection this edition decided on.

    Undecided is the interesting number: accessions neither included
    nor excluded were never considered, which is a different editorial
    position from a reasoned exclusion, and the by-family split shows
    where the considering stopped.
    """
    edition = get_edition(store, edition_id)
    rows = store.query_dicts(
        "SELECT taxon.family AS family, COUNT(DISTINCT acc.id) AS active,"
        " COUNT(DISTINCT CASE WHEN entry.decision = 'included' THEN acc.id END)"
        "  AS included,"
        " COUNT(DISTINCT CASE WHEN entry.decision = 'excluded' THEN acc.id END)"
        "  AS excluded"
        " FROM accessions AS acc"
        " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " LEFT JOIN catalogue_entries AS entry"
        "  ON entry.accession_id = acc.id AND entry.edition_id = ?"
        " WHERE acc.status = 'active'"
        " GROUP BY taxon.family ORDER BY taxon.family",
        (edition_id,),
    )
    totals = {"active": 0, "included": 0, "excluded": 0}
    for row in rows:
        for key in totals:
            totals[key] += int(str(row[key]))
        decided = int(str(row["included"])) + int(str(row["excluded"]))
        row["undecided"] = int(str(row["active"])) - decided
        row["decided_percent"] = validation.percent(decided, int(str(row["active"])))
        row["included_percent"] = validation.percent(
            int(str(row["included"])), int(str(row["active"]))
        )
    decided_total = totals["included"] + totals["excluded"]
    return {
        "edition_code": edition.code,
        "edition_status": edition.status,
        "audience": edition.audience,
        "active_accessions": totals["active"],
        "included": totals["included"],
        "excluded": totals["excluded"],
        "undecided": totals["active"] - decided_total,
        "decided_percent": validation.percent(decided_total, totals["active"]),
        "included_percent": validation.percent(totals["included"], totals["active"]),
        "by_family": rows,
    }


def featured_coverage(store: Store, edition_id: int) -> dict[str, object]:
    """Featuring balance across families in one edition.

    Featured entries are the catalogue's shop window; if they cluster
    in two families the edition misrepresents the collection's breadth
    however complete its listing is. Families present but never
    featured are named, not just counted.
    """
    edition = get_edition(store, edition_id)
    rows = store.query_dicts(
        "SELECT taxon.family AS family, COUNT(*) AS included,"
        " SUM(entry.featured) AS featured"
        + _ENTRY_JOIN
        + " WHERE entry.edition_id = ? AND entry.decision = 'included'"
        " GROUP BY taxon.family ORDER BY featured DESC, taxon.family",
        (edition_id,),
    )
    included = sum(int(str(row["included"])) for row in rows)
    featured = sum(int(str(row["featured"])) for row in rows)
    for row in rows:
        row["featured_percent"] = validation.percent(
            int(str(row["featured"])), int(str(row["included"]))
        )
    return {
        "edition_code": edition.code,
        "included": included,
        "featured": featured,
        "featured_percent": validation.percent(featured, included),
        "families_listed": len(rows),
        "families_featured": sum(1 for row in rows if int(str(row["featured"]))),
        "unfeatured_families": [
            str(row["family"]) for row in rows if not int(str(row["featured"]))
        ],
        "by_family": rows,
    }


def stale_editions(
    store: Store,
    *,
    stale_days: int = declarations.CATALOGUE_STALE_DAYS,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Published editions the collection has moved out from under.

    Two kinds of stale: old (published long ago, snapshot ageing even
    if nothing visibly broke) and contradicted (included accessions
    since deaccessioned or quarantined, so the edition now advertises
    holdings the bank no longer offers). Either is a prompt to publish
    a successor, not to edit history.
    """
    days = validation.require_int("stale_days", stale_days, minimum=1, maximum=36500)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT edition.id AS edition_id, edition.code AS code,"
        " edition.version_label AS version_label, edition.audience AS audience,"
        " edition.published_date AS published_date,"
        " COUNT(entry.id) AS included,"
        " SUM(acc.status != 'active') AS no_longer_active,"
        " SUM(acc.status = 'deaccessioned') AS deaccessioned,"
        " SUM(entry.snapshot_band = 'none') AS unavailable_at_publication"
        " FROM catalogue_editions AS edition"
        " LEFT JOIN catalogue_entries AS entry"
        "  ON entry.edition_id = edition.id AND entry.decision = 'included'"
        " LEFT JOIN accessions AS acc ON acc.id = entry.accession_id"
        " WHERE edition.status = 'published'"
        " GROUP BY edition.id ORDER BY edition.published_date, edition.code"
    )
    stale = []
    for row in rows:
        published = datetime.date.fromisoformat(str(row["published_date"]))
        age = (as_of - published).days
        reasons = []
        if age > days:
            reasons.append(f"published {age} days ago")
        if int(str(row["no_longer_active"] or 0)):
            reasons.append(f"{row['no_longer_active']} included accession(s) no longer active")
        if not reasons:
            continue
        row["age_days"] = age
        row["stale_reasons"] = reasons
        stale.append(row)
    return stale


def embargo_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Editions carrying an embargo, soonest lift first.

    Includes embargoes already lapsed on unpublished or unreleased
    editions: a lifted embargo nobody acted on is a release that
    silently did not happen, which the queue exists to surface.
    """
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT edition.id AS edition_id, edition.code AS code,"
        " edition.title AS title, edition.audience AS audience,"
        " edition.status AS status, edition.embargo_until AS embargo_until,"
        " (SELECT COUNT(*) FROM catalogue_releases AS rel"
        "  WHERE rel.edition_id = edition.id) AS releases"
        " FROM catalogue_editions AS edition"
        " WHERE edition.embargo_until IS NOT NULL"
        " AND edition.status IN ('draft', 'in_review', 'published')"
        " ORDER BY edition.embargo_until, edition.code"
    )
    for row in rows:
        embargo = datetime.date.fromisoformat(str(row["embargo_until"]))
        row["days_until_lift"] = (embargo - as_of).days
        row["lifted"] = embargo <= as_of
        row["awaiting_action"] = bool(row["lifted"]) and (
            row["status"] != "published" or not int(str(row["releases"]))
        )
    return rows


def audience_overview(store: Store) -> list[dict[str, object]]:
    """Latest published edition per audience, with release counts.

    The question a manager asks first -- what is currently public,
    what do researchers see, when did each last change -- answered
    without walking every edition.
    """
    rows = store.query_dicts(
        "SELECT edition.audience AS audience, edition.code AS code,"
        " edition.version_label AS version_label,"
        " edition.published_date AS published_date,"
        " edition.embargo_until AS embargo_until,"
        " (SELECT COUNT(*) FROM catalogue_entries AS entry"
        "  WHERE entry.edition_id = edition.id"
        "  AND entry.decision = 'included') AS included,"
        " (SELECT COUNT(*) FROM catalogue_releases AS rel"
        "  WHERE rel.edition_id = edition.id) AS releases,"
        " (SELECT MAX(rel.released_date) FROM catalogue_releases AS rel"
        "  WHERE rel.edition_id = edition.id) AS last_released"
        " FROM catalogue_editions AS edition"
        " WHERE edition.status = 'published'"
        " ORDER BY edition.audience, edition.published_date DESC, edition.id DESC"
    )
    latest: dict[str, dict[str, object]] = {}
    for row in rows:
        latest.setdefault(str(row["audience"]), row)
    return [latest[audience] for audience in declarations.CATALOGUE_AUDIENCES if audience in latest]


def catalogue_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    as_of = validation.resolve_today(today)
    stale = stale_editions(store, today=as_of)
    queue = embargo_queue(store, today=as_of)
    contradicted = sum(int(str(row["no_longer_active"] or 0)) for row in stale)
    awaiting = [row for row in queue if row["awaiting_action"]]
    embargoed_public = [
        row
        for row in queue
        if row["audience"] == "public" and row["status"] == "published" and not row["lifted"]
    ]
    return validation.checked_dashboard(
        (contradicted, "{n} published entr(ies) no longer active accessions"),
        (len(stale), "{n} published edition(s) stale"),
        (len(awaiting), "{n} lifted embargo(es) awaiting publication or release"),
        (
            store.count("catalogue_editions", "status = 'in_review'"),
            "{n} edition(s) awaiting review outcome",
        ),
        as_of=as_of.isoformat(),
        editions=store.count("catalogue_editions"),
        by_status=store.grouped_counts("catalogue_editions", "status"),
        by_audience=store.grouped_counts("catalogue_editions", "audience"),
        entries_by_decision=store.grouped_counts("catalogue_entries", "decision"),
        releases=store.count("catalogue_releases"),
        embargoed_public=embargoed_public,
        embargo_queue=queue,
        stale_editions=stale,
        current_by_audience=audience_overview(store),
    )
