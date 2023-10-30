"""Catalogue briefings: edition, release, and curation readings.

A published edition is a public promise; briefings keep editors,
curators, and communications staff reading the same promise. The
edition briefing states audience, licence, embargo, and curation
balance; the release manifest lists every issued rendering with its
checksum; the curation docket lists exclusions still needing a
second look before publication.

Reading briefings:

- Audience and licence lines open every briefing; privacy first.
- Embargo state is stated with its lift date, never implied.
- Exclusions appear in dockets, never in public renderings.
- Featured entries with thinning bands are flagged early.
- Manifests travel with partner correspondence so checksum and
  edition cannot be separated in an inbox.
- Dockets are worked before submission, while revision is cheap.
- A briefing that surprises the editor means curation drifted.
"""

import datetime

from sementa import catalogue, catalogue_reports, validation
from sementa.store import Store


def edition_briefing(store: Store, edition_id: int, *, today: datetime.date | None = None) -> str:
    """One edition as an editor reads it before sign-off."""
    edition = catalogue.get_edition(store, edition_id)
    day = validation.resolve_today(today)
    summary = catalogue.edition_summary(store, edition_id)
    completeness = catalogue_reports.completeness(store, edition_id)
    lines = [
        f"EDITION {edition.code} -- {edition.title} ({edition.version_label})",
        f"Audience {edition.audience}; licence {edition.licence}; "
        f"status {edition.status}; editor {edition.editor or 'unnamed'}.",
    ]
    if edition.embargo_until is not None:
        state = "embargoed" if edition.embargoed_on(day) else "embargo lifted"
        lines.append(f"Embargo until {edition.embargo_until.isoformat()} ({state}).")
    if edition.published_date is not None:
        lines.append(f"Published {edition.published_date.isoformat()}.")
    lines.append(
        f"Entries: {summary['included']} included, {summary['excluded']} excluded, "
        f"{summary['featured']} featured; completeness "
        f"{completeness['decided_percent']}% of active accessions decided."
    )
    if edition.public:
        lines.append("Public rendering shows availability bands, never exact counts.")
    if edition.status == "withdrawn":
        lines.append(f"Withdrawn: {edition.withdrawn_reason}")
    return "\n".join(lines)


def release_manifest(store: Store, edition_id: int) -> str:
    """Every issued rendering of one edition, with checksums."""
    edition = catalogue.get_edition(store, edition_id)
    releases = catalogue.list_releases(store, edition_id)
    lines = [f"RELEASE MANIFEST {edition.code} ({len(releases)} releases)"]
    for release in releases:
        lines.append(
            f"{release.released_date.isoformat()} {release.format} via "
            f"{release.channel} by {release.released_by or 'unnamed'}: "
            f"{release.entry_count} entries, sha256 {release.checksum[:12]}..."
        )
    if not releases:
        lines.append("No rendering has been issued yet.")
    return "\n".join(lines)


def curation_docket(store: Store, edition_id: int, *, today: datetime.date | None = None) -> str:
    """Exclusions and thin featured entries needing a second look."""
    edition = catalogue.get_edition(store, edition_id)
    entries = catalogue.entry_detail(store, edition_id)
    lines = [f"CURATION DOCKET {edition.code}"]
    excluded = [row for row in entries if row["decision"] == "excluded"]
    for row in excluded:
        lines.append(f"EXCLUDED {row['accession_number']}: {row['exclusion_reason']}")
    thin = [
        row for row in entries if row["featured"] and row["snapshot_band"] in ("none", "very_low")
    ]
    for row in thin:
        lines.append(f"FEATURED THIN {row['accession_number']}: band {row['snapshot_band']}")
    if len(lines) == 1:
        lines.append("No exclusions or thin featured entries.")
    return "\n".join(lines)
