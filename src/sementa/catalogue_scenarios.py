"""Catalogue scenarios: previews before publishing decisions.

Superseding, widening audience, and withdrawing are decisions with
consequences easier to see before they are recorded. These models
run the checks without writing anything: what a successor must
re-decide, what a wider audience would expose, and what withdrawal
would strand.

Using previews well:

- Preview audience widening before promising partners access.
- Count releases stranded before withdrawing an edition.
- Treat previews as discussion aids, not approvals.
"""

from sementa import catalogue, catalogue_reports, declarations, validation
from sementa.store import Store


def successor_preview(store: Store, edition_id: int) -> dict[str, object]:
    """What a successor edition would inherit and must re-decide."""
    edition = catalogue.get_edition(store, edition_id)
    completeness = catalogue_reports.completeness(store, edition_id)
    return {
        "edition_code": edition.code,
        "status": edition.status,
        "included": completeness["included"],
        "excluded": completeness["excluded"],
        "undecided": completeness["undecided"],
        "reading": (
            "successor inherits a complete curation"
            if completeness["undecided"] == 0
            else "successor must first decide the undecided accessions"
        ),
    }


def audience_preview(store: Store, edition_id: int, audience: str) -> dict[str, object]:
    """What changing audience would expose or hide."""
    edition = catalogue.get_edition(store, edition_id)
    target = validation.require_choice("audience", audience, declarations.CATALOGUE_AUDIENCES)
    order = declarations.CATALOGUE_AUDIENCES
    widening = order.index(target) < order.index(edition.audience)
    return {
        "edition_code": edition.code,
        "from": edition.audience,
        "to": target,
        "widening": widening,
        "exact_counts_visible": target != "public",
        "reading": (
            "widening exposes this edition to a broader audience; "
            "a new edition is required, audiences never edit in place"
            if widening
            else "narrowing or lateral move; still a new edition, "
            "published audiences are part of the citation"
        ),
    }


def withdrawal_preview(store: Store, edition_id: int) -> dict[str, object]:
    """What withdrawing one edition would strand."""
    edition = catalogue.get_edition(store, edition_id)
    releases = catalogue.list_releases(store, edition_id)
    return {
        "edition_code": edition.code,
        "status": edition.status,
        "releases_issued": len(releases),
        "channels": sorted({release.channel for release in releases}),
        "reading": (
            "no rendering issued; withdrawal strands nothing"
            if not releases
            else "issued renderings stay in circulation; notify channels"
        ),
    }
