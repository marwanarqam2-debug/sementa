"""Public catalogue publishing: curated, versioned editions of the collection.

Ordering's live catalogue answers a requester today; a published edition
is the opposite -- a frozen, citable statement of what the bank chose to
show, to whom, under what licence, as of a date. Corrections are a new
edition superseding the old, never an edit rewriting what the public was
told. Availability is snapshotted from ordering's orderable-seed figure
at curation and refreshed at publication; public editions render it as a
quantity band, never an exact count (exact holdings of a rare accession
are collection-security information), while researchers and internal
editions under agreement may carry the exact figure. Per-accession
curation lives in catalogue_entries, rendering in catalogue_export.
"""

import datetime
import re

from sementa import declarations, ordering, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store
from sementa.store_factories import (
    make_child_lister,
    make_code_getter,
    make_getter,
    make_lister,
    transactional,
)

# Band ceilings aligned with CATALOGUE_AVAILABILITY_BANDS minus its last
# member: 0 none, 1-99 very_low, 100-999 low, 1000-4999 moderate, 5000+
# plentiful (a full distribution is then no meaningful fraction of holdings).
_BAND_CEILINGS = (0, 99, 999, 4999)
_CHECKSUM = re.compile(r"^[0-9a-f]{64}$")


def availability_band(orderable_seeds: int) -> str:
    """The public quantity band for an exact orderable-seed count."""
    seeds = validation.require_int("orderable_seeds", orderable_seeds, minimum=0)
    for ceiling, band in zip(
        _BAND_CEILINGS, declarations.CATALOGUE_AVAILABILITY_BANDS, strict=False
    ):
        if seeds <= ceiling:
            return band
    return declarations.CATALOGUE_AVAILABILITY_BANDS[-1]


class CatalogueEdition(TimestampedRecord):
    code: str
    title: str
    version_label: str
    audience: str
    status: str
    embargo_until: datetime.date | None
    licence: str
    editor: str
    introduction: str
    supersedes_id: int | None
    published_date: datetime.date | None
    withdrawn_reason: str
    notes: str

    @property
    def editable(self) -> bool:
        return self.status in ("draft", "in_review")

    @property
    def public(self) -> bool:
        return self.audience == "public"

    def embargoed_on(self, day: datetime.date) -> bool:
        return self.embargo_until is not None and day < self.embargo_until

    DERIVED = ("editable", "public")


class CatalogueEntry(TimestampedRecord):
    edition_id: int
    accession_id: int
    decision: str
    exclusion_reason: str
    featured: int
    display_name: str
    public_note: str
    display_order: int
    snapshot_seeds: int | None
    snapshot_band: str
    snapshot_date: datetime.date | None
    notes: str

    @property
    def included(self) -> bool:
        return self.decision == "included"

    DERIVED = ("included",)


class CatalogueRelease(TimestampedRecord):
    edition_id: int
    format: str
    channel: str
    released_date: datetime.date
    released_by: str
    checksum: str
    entry_count: int
    notes: str


get_edition = make_getter("catalogue_editions", "catalogue edition", CatalogueEdition)
get_edition_by_code = make_code_getter("catalogue_editions", "catalogue edition", CatalogueEdition)
list_editions = make_lister(
    "catalogue_editions",
    CatalogueEdition,
    "code",
    {
        "status": declarations.CATALOGUE_EDITION_STATUSES,
        "audience": declarations.CATALOGUE_AUDIENCES,
        "licence": declarations.CATALOGUE_LICENCES,
    },
)
get_entry = make_getter("catalogue_entries", "catalogue entry", CatalogueEntry)
_EDITION = ("catalogue_editions", "catalogue edition", "edition_id")
list_entries = make_child_lister(
    "catalogue_entries", CatalogueEntry, *_EDITION, "decision DESC, display_order, id"
)
list_releases = make_child_lister(
    "catalogue_releases", CatalogueRelease, *_EDITION, "released_date, id"
)


def _check_licence(audience: str, licence: str) -> None:
    """Internal stays internal, public is licensed -- checked both ways."""
    if (audience == "internal") != (licence == "internal_only"):
        raise ValidationError(
            f"licence {licence} does not fit a {audience} edition;"
            " internal editions use internal_only, others a reuse licence"
        )


def require_editable(edition: CatalogueEdition, action: str) -> None:
    if not edition.editable:
        raise RuleRefusedError(
            f"edition {edition.code} is {edition.status} and immutable;"
            f" {action} belongs in a new edition superseding it"
        )


def snapshot_entry(store: Store, accession_id: int, day: datetime.date) -> dict[str, object]:
    seeds = int(str(ordering.availability(store, accession_id)["orderable_seeds"]))
    return {
        "snapshot_seeds": seeds,
        "snapshot_band": availability_band(seeds),
        "snapshot_date": day.isoformat(),
    }


@transactional
def create_edition(
    store: Store,
    *,
    code: str,
    title: str,
    version_label: str,
    audience: str = "public",
    licence: str = "CC_BY_4.0",
    embargo_until: str | None = None,
    editor: str = "",
    introduction: str = "",
    supersedes_id: int | None = None,
    notes: str = "",
) -> CatalogueEdition:
    """Open a draft edition, optionally as successor to a published one.

    A successor keeps its predecessor's audience, and only one successor
    may be in flight per published edition.
    """
    values = validation.field_values(
        "title:text200 version_label:text40 audience@CATALOGUE_AUDIENCES"
        " licence@CATALOGUE_LICENCES embargo_until:opt-date editor:opt120"
        " introduction:opt2000 notes:opt",
        title=title,
        version_label=version_label,
        audience=audience,
        licence=licence,
        embargo_until=embargo_until,
        editor=editor,
        introduction=introduction,
        notes=notes,
    )
    _check_licence(str(values["audience"]), str(values["licence"]))
    if supersedes_id is not None:
        predecessor = get_edition(store, supersedes_id)
        if predecessor.status != "published":
            raise RuleRefusedError(
                f"edition {predecessor.code} is {predecessor.status};"
                " only a published edition can be superseded"
            )
        if predecessor.audience != values["audience"]:
            raise RuleRefusedError(
                f"successor to {predecessor.code} must keep its"
                f" {predecessor.audience} audience, not {values['audience']}"
            )
        rival = store.fetch_one(
            "SELECT code FROM catalogue_editions WHERE supersedes_id = ?"
            " AND status IN ('draft', 'in_review')",
            (supersedes_id,),
        )
        if rival is not None:
            raise ConflictError(
                f"edition {rival['code']} is already the draft successor" f" to {predecessor.code}"
            )
    edition_id = store.create_coded_record(
        "catalogue_editions",
        code,
        {**values, "status": "draft", "supersedes_id": supersedes_id},
        "catalogue edition",
        "catalogue.create",
    )
    return get_edition(store, edition_id)


@transactional
def revise_edition(
    store: Store,
    edition_id: int,
    *,
    title: str | None = None,
    version_label: str | None = None,
    licence: str | None = None,
    embargo_until: str | None = None,
    clear_embargo: bool = False,
    editor: str | None = None,
    introduction: str | None = None,
    notes: str | None = None,
) -> CatalogueEdition:
    """Revise draft metadata; audience/predecessor are identity, never revised."""
    edition = get_edition(store, edition_id)
    if edition.status != "draft":
        raise RuleRefusedError(
            f"edition {edition.code} is {edition.status}; metadata revises"
            " only in draft (return it from review first)"
        )
    if embargo_until is not None and clear_embargo:
        raise ValidationError("give embargo_until or clear_embargo, not both")
    given = {
        "title": title,
        "version_label": version_label,
        "licence": licence,
        "editor": editor,
        "introduction": introduction,
        "notes": notes,
    }
    updates: dict[str, object] = {}
    for name, spec in (
        ("title", "text200"),
        ("version_label", "text40"),
        ("licence", "@CATALOGUE_LICENCES"),
        ("editor", "opt120"),
        ("introduction", "opt2000"),
        ("notes", "opt"),
    ):
        if given[name] is not None:
            token = f"{name}{spec}" if spec.startswith("@") else f"{name}:{spec}"
            updates[name] = validation.field_values(token, **{name: given[name]})[name]
    if embargo_until is not None:
        updates["embargo_until"] = validation.parse_date("embargo_until", embargo_until).isoformat()
    elif clear_embargo:
        updates["embargo_until"] = None
    if not updates:
        raise ValidationError("nothing to revise: name at least one field")
    _check_licence(edition.audience, str(updates.get("licence", edition.licence)))
    with store.transaction():
        for field, value in updates.items():
            store.update_field("catalogue_editions", field, value, edition_id)
        store.audit("catalogue.revise", "catalogue_edition", edition_id, ", ".join(sorted(updates)))
    return get_edition(store, edition_id)


def _transition(
    store: Store, edition: CatalogueEdition, target: str, detail: str = ""
) -> CatalogueEdition:
    validation.require_transition(
        "catalogue edition",
        edition.code,
        edition.status,
        target,
        declarations.CATALOGUE_EDITION_TRANSITIONS,
    )
    store.status_update(
        "catalogue_editions",
        target,
        edition.id,
        f"catalogue.{target}",
        "catalogue_edition",
        detail or f"{edition.status} -> {target}",
    )
    return get_edition(store, edition.id)


@transactional
def submit_edition(store: Store, edition_id: int) -> CatalogueEdition:
    """Send a draft for review; an edition showing nothing is not reviewed."""
    edition = get_edition(store, edition_id)
    if edition.status == "draft" and not store.count(
        "catalogue_entries", "edition_id = ? AND decision = 'included'", (edition_id,)
    ):
        raise RuleRefusedError(
            f"edition {edition.code} includes no accessions; there is nothing to review"
        )
    return _transition(store, edition, "in_review")


@transactional
def return_edition(store: Store, edition_id: int, *, reason: str = "") -> CatalogueEdition:
    """Send an edition back from review to draft for rework."""
    edition = get_edition(store, edition_id)
    return _transition(
        store, edition, "draft", validation.optional_text("reason", reason, max_length=300)
    )


@transactional
def publish_edition(
    store: Store, edition_id: int, *, today: datetime.date | None = None
) -> CatalogueEdition:
    """Publish a reviewed edition, freezing its availability snapshot.

    Publication re-checks what curation promised, because the collection
    moved meanwhile: included accessions still active, featured entries
    still orderable after the snapshot refresh, predecessor still the
    published statement. An embargo does not block publication -- the
    edition is citable internally -- it blocks public release (rendering
    and release records) until its date arrives.
    """
    edition = get_edition(store, edition_id)
    validation.require_transition(
        "catalogue edition",
        edition.code,
        edition.status,
        "published",
        declarations.CATALOGUE_EDITION_TRANSITIONS,
    )
    day = validation.resolve_today(today)
    entries = list_entries(store, edition_id)
    included = [entry for entry in entries if entry.included]
    if not included:
        raise RuleRefusedError(
            f"edition {edition.code} includes no accessions;" " an empty catalogue is not published"
        )
    unexplained = [e for e in entries if not e.included and not e.exclusion_reason]
    if unexplained:
        raise RuleRefusedError(
            f"edition {edition.code} has {len(unexplained)} excluded entr(ies)"
            " with no reason; explain or remove them first"
        )
    predecessor = None
    if edition.supersedes_id is not None:
        predecessor = get_edition(store, edition.supersedes_id)
        if predecessor.status != "published":
            raise RuleRefusedError(
                f"predecessor {predecessor.code} is {predecessor.status},"
                " no longer the published edition to supersede"
            )
    refreshed: list[tuple[CatalogueEntry, dict[str, object]]] = []
    for entry in included:
        accession = get_accession(store, entry.accession_id)
        if accession.status != "active":
            raise RuleRefusedError(
                f"accession {accession.number} is {accession.status} since"
                " curation; exclude or remove it before publishing"
            )
        snapshot = snapshot_entry(store, entry.accession_id, day)
        if entry.featured and snapshot["snapshot_band"] == "none":
            raise RuleRefusedError(
                f"featured accession {accession.number} no longer has orderable"
                " seed; unfeature or exclude it before publishing"
            )
        refreshed.append((entry, snapshot))
    with store.transaction():
        for entry, snapshot in refreshed:
            for field, value in snapshot.items():
                store.update_field("catalogue_entries", field, value, entry.id)
        store.execute(
            "UPDATE catalogue_editions SET status = 'published', published_date = ?"
            " WHERE id = ?",
            (day.isoformat(), edition_id),
        )
        store.audit(
            "catalogue.publish",
            "catalogue_edition",
            edition_id,
            f"{edition.code} {edition.version_label} for {edition.audience},"
            f" {len(included)} included",
        )
        if predecessor is not None:
            store.status_update(
                "catalogue_editions",
                "superseded",
                predecessor.id,
                "catalogue.superseded",
                "catalogue_edition",
                f"superseded by {edition.code}",
            )
    return get_edition(store, edition_id)


@transactional
def withdraw_edition(store: Store, edition_id: int, *, reason: str) -> CatalogueEdition:
    """Withdraw an edition (reason on record); its history stays readable."""
    edition = get_edition(store, edition_id)
    checked = validation.require_reason(reason)
    validation.require_transition(
        "catalogue edition",
        edition.code,
        edition.status,
        "withdrawn",
        declarations.CATALOGUE_EDITION_TRANSITIONS,
    )
    with store.transaction():
        store.execute(
            "UPDATE catalogue_editions SET status = 'withdrawn', withdrawn_reason = ?"
            " WHERE id = ?",
            (checked, edition_id),
        )
        store.audit("catalogue.withdraw", "catalogue_edition", edition_id, checked)
    return get_edition(store, edition_id)


def require_releasable(edition: CatalogueEdition, day: datetime.date) -> None:
    """Gate shared by rendering and release records.

    Only published (or since-superseded, for the archive) editions render,
    and a public edition under embargo renders for nobody until it lifts:
    the artefact is the release the embargo exists to delay.
    """
    if edition.status not in ("published", "superseded"):
        raise RuleRefusedError(
            f"edition {edition.code} is {edition.status};"
            " only a published edition is rendered or released"
        )
    if edition.public and edition.embargoed_on(day):
        raise RuleRefusedError(
            f"edition {edition.code} is embargoed until {edition.embargo_until};"
            " public release waits"
        )


@transactional
def record_release(
    store: Store,
    edition_id: int,
    *,
    format: str,
    channel: str = "web",
    released_by: str = "",
    released_date: str | None = None,
    checksum: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> CatalogueRelease:
    """Record one issued rendering; its checksum binds record to bytes."""
    edition = get_edition(store, edition_id)
    day = validation.resolve_today(today)
    require_releasable(edition, day)
    if edition.status == "superseded":
        raise RuleRefusedError(
            f"edition {edition.code} has been superseded;"
            " release its successor, not the archive copy"
        )
    released = (
        validation.parse_past_date("released_date", released_date, today) if released_date else day
    )
    if edition.published_date is not None and released < edition.published_date:
        raise ValidationError(
            f"released_date {released} predates publication {edition.published_date}"
        )
    checked = validation.optional_text("checksum", checksum, max_length=64)
    if checked and not _CHECKSUM.match(checked):
        raise ValidationError("checksum must be a lowercase sha256 hex digest")
    values = {
        **validation.field_values(
            "format@CATALOGUE_RELEASE_FORMATS channel@CATALOGUE_RELEASE_CHANNELS"
            " released_by:opt120 notes:opt",
            format=format,
            channel=channel,
            released_by=released_by,
            notes=notes,
        ),
        "edition_id": edition_id,
        "released_date": released.isoformat(),
        "checksum": checked,
        "entry_count": store.count(
            "catalogue_entries", "edition_id = ? AND decision = 'included'", (edition_id,)
        ),
    }
    release_id = store.create_record(
        "catalogue_releases",
        values,
        "catalogue.release",
        "catalogue_edition",
        f"{edition.code} as {values['format']} via {values['channel']}",
    )
    row = store.require_row("catalogue release", "catalogue_releases", release_id)
    return record_from_row(CatalogueRelease, row)


def entry_detail(store: Store, edition_id: int) -> list[dict[str, object]]:
    """Entries joined to accession and taxon, in catalogue order.

    The curator's internal view -- exact snapshots, exclusion reasons.
    Public artefacts are built from this by catalogue_export, where
    audience privacy is applied; never render these rows directly.
    """
    get_edition(store, edition_id)
    return store.query_dicts(
        "SELECT entry.id AS entry_id, entry.decision, entry.exclusion_reason,"
        " entry.featured, entry.display_name, entry.public_note,"
        " entry.display_order, entry.snapshot_seeds, entry.snapshot_band,"
        " entry.snapshot_date, acc.id AS accession_id,"
        " acc.number AS accession_number, acc.status AS accession_status,"
        " acc.origin_country, acc.biological_status, taxon.genus, taxon.species,"
        " taxon.authority, taxon.family, taxon.common_name"
        " FROM catalogue_entries AS entry"
        " JOIN accessions AS acc ON acc.id = entry.accession_id"
        " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " WHERE entry.edition_id = ?"
        " ORDER BY (entry.decision = 'excluded'), entry.display_order, acc.number",
        (edition_id,),
    )


def edition_summary(
    store: Store, edition_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One edition with its curation balance and release history."""
    edition = get_edition(store, edition_id)
    rows = entry_detail(store, edition_id)
    included = [row for row in rows if row["decision"] == "included"]
    bands: dict[str, int] = {}
    for row in included:
        bands[str(row["snapshot_band"])] = bands.get(str(row["snapshot_band"]), 0) + 1
    return {
        "edition": edition.as_dict(),
        "included": len(included),
        "excluded": len(rows) - len(included),
        "featured": sum(int(str(row["featured"])) for row in included),
        "families": len({str(row["family"]) for row in included}),
        "availability_bands": bands,
        "embargoed": edition.embargoed_on(validation.resolve_today(today)),
        "entries": rows,
        "releases": [release.as_dict() for release in list_releases(store, edition_id)],
    }
