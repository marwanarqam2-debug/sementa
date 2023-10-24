"""Catalogue curation: deciding each accession's place in an edition.

Split from catalogue.py at the edition/entry seam, as herbarium splits
vouchers from reports: catalogue.py owns the edition lifecycle, this
module owns the per-accession decisions that fill an edition while it
is editable. Every decision -- included or excluded -- is a row, so
what an edition left out, and why, is as auditable as what it shows.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.catalogue import (
    CatalogueEdition,
    CatalogueEntry,
    get_edition,
    get_entry,
    list_entries,
    require_editable,
    snapshot_entry,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store
from sementa.store_factories import transactional


def _entry_values(
    store: Store,
    edition: CatalogueEdition,
    accession_id: int,
    *,
    decision: str,
    exclusion_reason: str,
    featured: bool,
    display_name: str,
    public_note: str,
    display_order: int | None,
    notes: str,
    day: datetime.date,
    entry_id: int | None = None,
) -> dict[str, object]:
    """Validated entry fields shared by curation and revision."""
    checked = validation.require_choice("decision", decision, declarations.CATALOGUE_DECISIONS)
    reason = validation.optional_text("exclusion_reason", exclusion_reason, max_length=300)
    if checked == "excluded" and not reason:
        raise ValidationError("an excluded entry needs an exclusion_reason")
    if checked == "included" and reason:
        raise ValidationError("an included entry carries no exclusion_reason")
    if featured and checked == "excluded":
        raise ValidationError("an excluded entry cannot be featured")
    values: dict[str, object] = {
        **validation.field_values(
            "display_name:opt160 public_note:opt500 notes:opt",
            display_name=display_name,
            public_note=public_note,
            notes=notes,
        ),
        "decision": checked,
        "exclusion_reason": reason,
        "featured": 1 if featured else 0,
    }
    if checked == "excluded":
        values.update(display_order=0, snapshot_seeds=None, snapshot_band="", snapshot_date=None)
        return values
    if display_order is None:
        row = store.fetch_one(
            "SELECT COALESCE(MAX(display_order), 0) AS top FROM catalogue_entries"
            " WHERE edition_id = ? AND decision = 'included'",
            (edition.id,),
        )
        order = int(row["top"]) + 1 if row is not None else 1
    else:
        order = validation.require_int("display_order", display_order, minimum=1)
    clash = store.fetch_one(
        "SELECT id FROM catalogue_entries WHERE edition_id = ?"
        " AND decision = 'included' AND display_order = ? AND id != ?",
        (edition.id, order, entry_id or 0),
    )
    if clash is not None:
        raise ConflictError(
            f"display_order {order} is already used in edition {edition.code};"
            " ordering is explicit, so renumber rather than tie"
        )
    snapshot = snapshot_entry(store, accession_id, day)
    if featured and snapshot["snapshot_band"] == "none":
        raise RuleRefusedError(
            "a featured entry must have orderable seed; featuring an"
            " unavailable accession advertises what cannot be supplied"
        )
    values.update(display_order=order, **snapshot)
    return values


@transactional
def curate_entry(
    store: Store,
    edition_id: int,
    *,
    accession_id: int,
    decision: str = "included",
    exclusion_reason: str = "",
    featured: bool = False,
    display_name: str = "",
    public_note: str = "",
    display_order: int | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> CatalogueEntry:
    """Decide one accession's place in an edition, either way.

    Only active accessions are curated -- quarantine material is not the
    bank's to advertise, deaccessioned material is no longer held -- and
    one accession gets one decision per edition, revised, never duplicated.
    """
    edition = get_edition(store, edition_id)
    require_editable(edition, "curation")
    accession = get_accession(store, accession_id)
    if accession.status != "active":
        raise RuleRefusedError(
            f"accession {accession.number} is {accession.status};"
            " only active accessions are curated into an edition"
        )
    if (
        store.fetch_one(
            "SELECT id FROM catalogue_entries WHERE edition_id = ? AND accession_id = ?",
            (edition_id, accession_id),
        )
        is not None
    ):
        raise ConflictError(
            f"accession {accession.number} already has an entry in edition"
            f" {edition.code}; revise that entry instead"
        )
    values = _entry_values(
        store,
        edition,
        accession_id,
        decision=decision,
        exclusion_reason=exclusion_reason,
        featured=featured,
        display_name=display_name,
        public_note=public_note,
        display_order=display_order,
        notes=notes,
        day=validation.resolve_today(today),
    )
    entry_id = store.create_record(
        "catalogue_entries",
        {"edition_id": edition_id, "accession_id": accession_id, **values},
        "catalogue.curate",
        "catalogue_edition",
        f"{accession.number} {values['decision']} in {edition.code}",
    )
    return get_entry(store, entry_id)


@transactional
def revise_entry(
    store: Store,
    entry_id: int,
    *,
    decision: str | None = None,
    exclusion_reason: str | None = None,
    featured: bool | None = None,
    display_name: str | None = None,
    public_note: str | None = None,
    display_order: int | None = None,
    notes: str | None = None,
    today: datetime.date | None = None,
) -> CatalogueEntry:
    """Change a curation decision while its edition is still editable.

    Flipping to excluded clears featuring, ordering, and snapshot in the
    same write; flipping back re-snapshots and appends unless placed.
    """
    entry = get_entry(store, entry_id)
    edition = get_edition(store, entry.edition_id)
    require_editable(edition, "entry revision")
    accession = get_accession(store, entry.accession_id)
    target = decision if decision is not None else entry.decision
    if target == "included" and accession.status != "active":
        raise RuleRefusedError(
            f"accession {accession.number} is {accession.status}; it cannot be included now"
        )
    values = _entry_values(
        store,
        edition,
        entry.accession_id,
        decision=target,
        exclusion_reason=(
            exclusion_reason
            if exclusion_reason is not None
            else entry.exclusion_reason
            if target == "excluded"
            else ""
        ),
        featured=featured if featured is not None else bool(entry.featured),
        display_name=display_name if display_name is not None else entry.display_name,
        public_note=public_note if public_note is not None else entry.public_note,
        display_order=(
            display_order
            if display_order is not None
            else entry.display_order
            if entry.included
            else None
        ),
        notes=notes if notes is not None else entry.notes,
        day=validation.resolve_today(today),
        entry_id=entry_id,
    )
    assignments = ", ".join(f"{field} = ?" for field in values)
    with store.transaction():
        store.execute(
            f"UPDATE catalogue_entries SET {assignments} WHERE id = ?",  # noqa: S608
            (*values.values(), entry_id),
        )
        store.audit(
            "catalogue.revise_entry",
            "catalogue_entry",
            entry_id,
            f"{accession.number} {values['decision']} in {edition.code}",
        )
    return get_entry(store, entry_id)


@transactional
def remove_entry(store: Store, entry_id: int) -> CatalogueEdition:
    """Drop an entry outright, rather than recording an exclusion.

    Removal is for curation mistakes; a considered exclusion stays as an
    excluded entry with its reason, because that decision is the record.
    """
    entry = get_entry(store, entry_id)
    edition = get_edition(store, entry.edition_id)
    require_editable(edition, "entry removal")
    accession = get_accession(store, entry.accession_id)
    with store.transaction():
        store.execute("DELETE FROM catalogue_entries WHERE id = ?", (entry_id,))
        store.audit(
            "catalogue.remove_entry",
            "catalogue_edition",
            edition.id,
            f"{accession.number} removed from {edition.code}",
        )
    return get_edition(store, edition.id)


@transactional
def refresh_snapshots(
    store: Store, edition_id: int, *, today: datetime.date | None = None
) -> CatalogueEdition:
    """Re-snapshot included entries against live orderable stock."""
    edition = get_edition(store, edition_id)
    require_editable(edition, "snapshot refresh")
    day = validation.resolve_today(today)
    with store.transaction():
        for entry in list_entries(store, edition_id):
            if entry.included:
                for field, value in snapshot_entry(store, entry.accession_id, day).items():
                    store.update_field("catalogue_entries", field, value, entry.id)
        store.audit("catalogue.refresh", "catalogue_edition", edition_id, day.isoformat())
    return get_edition(store, edition_id)
