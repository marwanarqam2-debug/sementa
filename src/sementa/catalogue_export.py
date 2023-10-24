"""Rendering a published edition: CSV, a standalone HTML page, plain text.

These artefacts are the release, so this module is where audience
privacy is enforced, once, for every format: excluded entries never
render, exclusion reasons and curator notes never render, and a public
edition carries availability bands with no exact-count column at all --
a blanked column could be unblanked by a later edit, an absent one
cannot leak. Researchers and internal editions add the exact snapshot
and its date. This complements transfer_formats (machine interchange
of the whole collection) and ordering's live catalogue (today's
orderable stock): an edition rendering is a dated, licensed,
human-facing statement, frozen at publication.
"""

import csv
import datetime
import html
import io

from sementa import declarations, validation
from sementa.catalogue import CatalogueEdition, entry_detail, get_edition, require_releasable
from sementa.store import Store
from sementa.transfer_manifest import ExportBundle, bundle_for

# Public columns; exact snapshot columns join only for non-public
# audiences, appended so public consumers see a stable prefix.
PUBLIC_COLUMNS = (
    "accession_number",
    "display_name",
    "scientific_name",
    "family",
    "common_name",
    "origin_country",
    "biological_status",
    "featured",
    "availability_band",
    "public_note",
)
EXACT_COLUMNS = ("snapshot_seeds", "snapshot_date")

_BAND_LABELS = {
    "none": "not currently available",
    "very_low": "very limited",
    "low": "limited",
    "moderate": "moderate stock",
    "plentiful": "plentiful stock",
}


def _renderable(
    store: Store, edition_id: int, today: datetime.date | None
) -> tuple[CatalogueEdition, list[dict[str, object]]]:
    """Edition plus its included rows, gated for release, privacy applied."""
    edition = get_edition(store, edition_id)
    require_releasable(edition, validation.resolve_today(today))
    rows = []
    for row in entry_detail(store, edition_id):
        if row["decision"] != "included":
            continue
        name = f"{row['genus']} {row['species']}"
        if row["authority"]:
            name = f"{name} {row['authority']}"
        rendered: dict[str, object] = {
            "accession_number": row["accession_number"],
            "display_name": row["display_name"] or row["common_name"] or name,
            "scientific_name": name,
            "family": row["family"],
            "common_name": row["common_name"],
            "origin_country": row["origin_country"],
            "biological_status": row["biological_status"],
            "featured": "yes" if row["featured"] else "",
            "availability_band": row["snapshot_band"],
            "public_note": row["public_note"],
        }
        if not edition.public:
            rendered["snapshot_seeds"] = row["snapshot_seeds"]
            rendered["snapshot_date"] = row["snapshot_date"]
        rows.append(rendered)
    return edition, rows


def _columns(edition: CatalogueEdition) -> tuple[str, ...]:
    return PUBLIC_COLUMNS if edition.public else PUBLIC_COLUMNS + EXACT_COLUMNS


def edition_csv(
    store: Store, edition_id: int, *, today: datetime.date | None = None
) -> ExportBundle:
    """The edition as CSV, manifest-carrying like every other export."""
    edition, rows = _renderable(store, edition_id, today)
    columns = _columns(edition)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(columns), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({c: ("" if row.get(c) is None else row.get(c)) for c in columns})
    return bundle_for(
        store,
        f"catalogue-{edition.code.lower()}-csv",
        buffer.getvalue(),
        len(rows),
        columns=columns,
    )


def _heading_lines(edition: CatalogueEdition) -> list[str]:
    lines = [
        f"{edition.title} ({edition.version_label})",
        f"Audience: {edition.audience} | Licence: {edition.licence}"
        f" | Published: {edition.published_date}",
    ]
    if edition.status == "superseded":
        lines.append("Status: superseded -- a newer edition replaces this one.")
    if edition.editor:
        lines.append(f"Editor: {edition.editor}")
    if edition.introduction:
        lines.append(edition.introduction)
    return lines


def edition_text(store: Store, edition_id: int, *, today: datetime.date | None = None) -> str:
    """Plain-text summary: heading, balance by family/band, entry lines.

    The format for email, print, and partners without web access; it
    carries exactly the CSV's fields, so no format tells a richer
    story than the audience is entitled to.
    """
    edition, rows = _renderable(store, edition_id, today)
    families: dict[str, int] = {}
    bands: dict[str, int] = {}
    for row in rows:
        families[str(row["family"])] = families.get(str(row["family"]), 0) + 1
        band = str(row["availability_band"])
        bands[band] = bands.get(band, 0) + 1
    lines = _heading_lines(edition)
    lines.append(f"Accessions listed: {len(rows)} in {len(families)} families")
    lines.append(
        "By family: " + ", ".join(f"{family} {count}" for family, count in sorted(families.items()))
    )
    lines.append(
        "Availability: "
        + ", ".join(f"{_BAND_LABELS[band]} {count}" for band, count in sorted(bands.items()))
    )
    featured = [row for row in rows if row["featured"]]
    if featured:
        lines.append(
            "Featured: "
            + ", ".join(f"{row['display_name']} ({row['accession_number']})" for row in featured)
        )
    lines.append("")
    for row in rows:
        marker = "* " if row["featured"] else "- "
        detail = f"{row['scientific_name']}, {row['family']}"
        if row["origin_country"]:
            detail = f"{detail}, origin {row['origin_country']}"
        availability = _BAND_LABELS[str(row["availability_band"])]
        if not edition.public:
            availability = f"{availability} ({row['snapshot_seeds']} seeds at snapshot)"
        line = (
            f"{marker}{row['accession_number']} {row['display_name']}"
            f" -- {detail}; {availability}"
        )
        if row["public_note"]:
            line = f"{line}. {row['public_note']}"
        lines.append(line)
    return "\n".join(lines) + "\n"


# Inline style only: the page must render identically from a file, an
# email attachment, or a static host, with no external asset to rot,
# track readers, or break the embargo by being fetched early.
_PAGE_STYLE = (
    "body{font-family:Georgia,serif;margin:2rem auto;max-width:56rem;"
    "padding:0 1rem;color:#1c2a1c;background:#fdfdf8}"
    "h1{font-size:1.6rem;margin-bottom:.2rem}"
    ".meta{color:#556055;font-size:.9rem}"
    "table{border-collapse:collapse;width:100%;margin-top:1rem}"
    "th,td{border-bottom:1px solid #ccd4cc;padding:.4rem .5rem;text-align:left;"
    "vertical-align:top}"
    "th{background:#eef2ea}.featured{font-weight:bold}"
    ".badge{background:#2e5d33;color:#fff;border-radius:.6rem;"
    "padding:.05rem .5rem;font-size:.75rem}"
    "footer{margin-top:1.5rem;color:#556055;font-size:.85rem}"
)


def edition_html(store: Store, edition_id: int, *, today: datetime.date | None = None) -> str:
    """A simple standalone HTML page; every value escaped, no assets.

    Display names and notes are curator free text, so escaping is not
    decoration: an unescaped ``<script>`` in a public note would be
    stored cross-site scripting on the bank's own catalogue page.
    """
    edition, rows = _renderable(store, edition_id, today)
    esc = html.escape
    head = [f"<h1>{esc(edition.title)}</h1>"]
    meta = (
        f"Version {esc(edition.version_label)} &middot; {esc(edition.audience)}"
        f" &middot; Licence {esc(edition.licence)}"
        f" &middot; Published {edition.published_date}"
    )
    if edition.status == "superseded":
        meta += " &middot; Superseded by a newer edition"
    head.append(f'<p class="meta">{meta}</p>')
    if edition.editor:
        head.append(f'<p class="meta">Editor: {esc(edition.editor)}</p>')
    if edition.introduction:
        head.append(f"<p>{esc(edition.introduction)}</p>")
    exact_head = "" if edition.public else "<th>Seeds at snapshot</th>"
    body_rows = []
    for row in rows:
        badge = ' <span class="badge">Featured</span>' if row["featured"] else ""
        css = ' class="featured"' if row["featured"] else ""
        exact = "" if edition.public else f"<td>{row['snapshot_seeds']}</td>"
        note = f"<br>{esc(str(row['public_note']))}" if row["public_note"] else ""
        origin = esc(str(row["origin_country"])) or "&mdash;"
        body_rows.append(
            f"<tr{css}><td>{esc(str(row['accession_number']))}</td>"
            f"<td>{esc(str(row['display_name']))}{badge}{note}</td>"
            f"<td><i>{esc(str(row['scientific_name']))}</i></td>"
            f"<td>{esc(str(row['family']))}</td><td>{origin}</td>"
            f"<td>{esc(_BAND_LABELS[str(row['availability_band'])])}</td>{exact}</tr>"
        )
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        f"<title>{esc(edition.title)} ({esc(edition.version_label)})</title>\n"
        f"<style>{_PAGE_STYLE}</style>\n</head>\n<body>\n"
        + "\n".join(head)
        + "\n<table>\n<thead><tr><th>Accession</th><th>Name</th>"
        "<th>Scientific name</th><th>Family</th><th>Origin</th>"
        f"<th>Availability</th>{exact_head}</tr></thead>\n<tbody>\n"
        + "\n".join(body_rows)
        + "\n</tbody>\n</table>\n"
        f"<footer>{len(rows)} accessions listed. Availability is a banded"
        " snapshot at publication; ordering confirms current stock."
        f" Licensed under {esc(edition.licence)}.</footer>\n"
        "</body>\n</html>\n"
    )


def render_edition(
    store: Store, edition_id: int, format: str, *, today: datetime.date | None = None
) -> str:
    """Render one format by name, for release checksums and the CLI."""
    checked = validation.require_choice("format", format, declarations.CATALOGUE_RELEASE_FORMATS)
    if checked == "csv":
        return edition_csv(store, edition_id, today=today).text
    if checked == "html":
        return edition_html(store, edition_id, today=today)
    return edition_text(store, edition_id, today=today)
