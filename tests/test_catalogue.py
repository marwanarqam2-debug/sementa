"""Public catalogue editions: curation, publishing, privacy, reports."""

import pytest

from conftest import (
    TODAY,
    make_accession,
    make_taxon,
    make_viability_test,
)
from sementa import catalogue, catalogue_entries
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_edition(store: Store, code: str = "CAT-2026", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code, title="Seed catalogue", version_label="2026.1", editor="Curator"
    )
    return catalogue.create_edition(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def add_accession(
    store: Store, number: str, *, species: str = "durum", family: str = "Poaceae"
) -> int:
    taxon_id = make_taxon(store, species=species, family=family)
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")


def publish(store: Store, edition_id: int, **kwargs: object) -> object:
    catalogue.submit_edition(store, edition_id)
    return catalogue.publish_edition(store, edition_id, **kwargs)  # type: ignore[arg-type]


def featured_entry(store: Store, edition_id: int, accession_id: int) -> object:
    return catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=accession_id,
        featured=True,
        display_name="Bread wheat",
        public_note="Highland landrace",
    )


def published_edition(store: Store, accession_id: int, **overrides: object) -> int:
    edition_id = make_edition(store, **overrides)
    catalogue_entries.curate_entry(store, edition_id, accession_id=accession_id)
    publish(store, edition_id)
    return edition_id


@pytest.mark.parametrize(
    ("seeds", "band"),
    [
        (0, "none"),
        (1, "very_low"),
        (99, "very_low"),
        (100, "low"),
        (999, "low"),
        (1000, "moderate"),
        (4999, "moderate"),
        (5000, "plentiful"),
    ],
)
def test_availability_band_boundaries(seeds: int, band: str) -> None:
    assert catalogue.availability_band(seeds) == band
    with pytest.raises(ValidationError):
        catalogue.availability_band(-1)


def test_create_edition_and_licence_audience_pairing(store: Store) -> None:
    edition_id = make_edition(store)
    edition = catalogue.get_edition(store, edition_id)
    assert edition.status == "draft" and edition.public and edition.editable
    assert catalogue.get_edition_by_code(store, "CAT-2026").id == edition_id
    assert [row.code for row in catalogue.list_editions(store, audience="public")] == ["CAT-2026"]
    with pytest.raises(ConflictError, match="already exists"):
        make_edition(store)
    with pytest.raises(ValidationError, match="does not fit"):
        make_edition(store, "CAT-INT", audience="internal")
    with pytest.raises(ValidationError, match="does not fit"):
        make_edition(store, "CAT-PUB", licence="internal_only")
    internal = make_edition(store, "CAT-INT", audience="internal", licence="internal_only")
    assert catalogue.get_edition(store, internal).audience == "internal"
    with pytest.raises(NotFoundError):
        catalogue.get_edition(store, 9999)


def test_revise_edition_only_in_draft(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store, embargo_until="2026-09-01")
    revised = catalogue.revise_edition(store, edition_id, title="Highland seeds")
    assert revised.title == "Highland seeds" and revised.embargo_until is not None
    cleared = catalogue.revise_edition(store, edition_id, clear_embargo=True)
    assert cleared.embargo_until is None
    with pytest.raises(ValidationError, match="not both"):
        catalogue.revise_edition(store, edition_id, embargo_until="2026-09-01", clear_embargo=True)
    with pytest.raises(ValidationError, match="nothing to revise"):
        catalogue.revise_edition(store, edition_id)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    with pytest.raises(RuleRefusedError, match="only in draft"):
        catalogue.revise_edition(store, edition_id, title="Late change")
    catalogue.return_edition(store, edition_id, reason="title needs work")
    assert catalogue.get_edition(store, edition_id).status == "draft"
    assert catalogue.revise_edition(store, edition_id, title="Final title").title == "Final title"


def test_curate_snapshot_featured_and_ordering(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = featured_entry(store, edition_id, stocked["accession"])
    # 5000 proven seeds snapshot exactly internally, banded for the public.
    assert entry.snapshot_seeds == 5000 and entry.snapshot_band == "plentiful"
    assert entry.snapshot_date == TODAY and entry.display_order == 1 and entry.featured == 1
    other = add_accession(store, "ACC-0002")
    second = catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    assert second.display_order == 2 and second.snapshot_band == "none"
    with pytest.raises(ConflictError, match="already has an entry"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    third = add_accession(store, "ACC-0003", species="spelta")
    with pytest.raises(ConflictError, match="display_order 1 is already used"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=third, display_order=1)
    with pytest.raises(RuleRefusedError, match="featured entry must have orderable"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=third, featured=True)


def test_excluded_entries_need_reason_and_carry_no_snapshot(
    store: Store, stocked: dict[str, int]
) -> None:
    edition_id = make_edition(store)
    with pytest.raises(ValidationError, match="exclusion_reason"):
        catalogue_entries.curate_entry(
            store, edition_id, accession_id=stocked["accession"], decision="excluded"
        )
    entry = catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=stocked["accession"],
        decision="excluded",
        exclusion_reason="donor agreement restricts publication",
    )
    assert entry.snapshot_seeds is None and entry.snapshot_band == ""
    assert entry.display_order == 0 and entry.included is False
    with pytest.raises(ValidationError, match="cannot be featured"):
        catalogue_entries.revise_entry(store, entry.id, featured=True)
    flipped = catalogue_entries.revise_entry(store, entry.id, decision="included")
    assert flipped.exclusion_reason == "" and flipped.snapshot_seeds == 5000
    assert flipped.display_order == 1
    back = catalogue_entries.revise_entry(
        store, entry.id, decision="excluded", exclusion_reason="legal review pending"
    )
    assert back.snapshot_seeds is None and back.featured == 0


def test_curation_refuses_non_active_accessions(store: Store, seeded_ids: dict[str, int]) -> None:
    edition_id = make_edition(store)
    set_accession_status(store, seeded_ids["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="only active accessions"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=seeded_ids["accession"])
    with pytest.raises(NotFoundError):
        catalogue_entries.curate_entry(store, edition_id, accession_id=9999)


def test_remove_entry_and_refresh_snapshots(store: Store, seeded_ids: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = catalogue_entries.curate_entry(store, edition_id, accession_id=seeded_ids["accession"])
    assert entry.snapshot_band == "none"  # lot untested: nothing proven orderable
    make_viability_test(store, seeded_ids["lot"])
    catalogue_entries.refresh_snapshots(store, edition_id)
    refreshed = catalogue.get_entry(store, entry.id)
    assert refreshed.snapshot_seeds == 5000 and refreshed.snapshot_band == "plentiful"
    other = add_accession(store, "ACC-0002")
    mistaken = catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    catalogue_entries.remove_entry(store, mistaken.id)
    assert [row.id for row in catalogue.list_entries(store, edition_id)] == [entry.id]
    with pytest.raises(NotFoundError):
        catalogue.get_entry(store, mistaken.id)


def test_submit_and_publish_refuse_empty_edition(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    with pytest.raises(RuleRefusedError, match="nothing to review"):
        catalogue.submit_edition(store, edition_id)
    with pytest.raises(RuleRefusedError, match="cannot move from draft to published"):
        catalogue.publish_edition(store, edition_id)
    entry = catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    catalogue_entries.remove_entry(store, entry.id)
    with pytest.raises(RuleRefusedError, match="empty catalogue is not published"):
        catalogue.publish_edition(store, edition_id)


def test_publish_freezes_edition_and_snapshot(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = catalogue_entries.curate_entry(
        store, edition_id, accession_id=stocked["accession"], featured=True
    )
    published = publish(store, edition_id)
    assert published.status == "published"  # type: ignore[attr-defined]
    assert published.published_date == TODAY  # type: ignore[attr-defined]
    assert catalogue.get_entry(store, entry.id).snapshot_date == TODAY
    other = add_accession(store, "ACC-0002")
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.revise_entry(store, entry.id, public_note="rewrite history")
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.remove_entry(store, entry.id)
    summary = catalogue.edition_summary(store, edition_id)
    assert summary["included"] == 1 and summary["featured"] == 1
    assert summary["availability_bands"] == {"plentiful": 1}


def test_publish_rechecks_accession_still_active(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    set_accession_status(store, stocked["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="since curation"):
        catalogue.publish_edition(store, edition_id)
