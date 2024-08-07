import pytest

from conftest import (
    make_accession,
    make_donor,
    make_taxon,
)
from sementa.accessions import set_accession_status
from sementa.data_quality import (
    accession_completeness,
    duplicate_accession_candidates,
    duplicate_taxon_candidates,
    orphan_entities,
    stale_accessions,
)
from sementa.errors import ValidationError
from sementa.store import Store
from sementa.taxa import create_taxon


def seed(store: Store) -> tuple[int, int]:
    return make_taxon(store), make_donor(store)


def add(store: Store, taxon_id: int, donor_id: int | None, number: str, **overrides: object) -> int:
    return make_accession(store, taxon_id, donor_id, number=number, **overrides)  # type: ignore[arg-type]


def duplicate_pair(store: Store) -> tuple[int, int]:
    """Two accessions sharing collecting number, origin, and date."""
    taxon_id, donor_id = seed(store)
    fields = {
        "collecting_number": "COL-123",
        "origin_country": "ET",
        "acquisition_date": "2020-01-15",
    }
    first = add(store, taxon_id, donor_id, "ACC-0001", **fields)
    second = add(store, taxon_id, donor_id, "ACC-0002", **fields)
    return first, second


def collecting_pair(store: Store, second_number: str) -> None:
    taxon_id, donor_id = seed(store)
    add(store, taxon_id, donor_id, "ACC-0001", collecting_number="COL-AB1234")
    add(
        store,
        taxon_id,
        donor_id,
        "ACC-0002",
        collecting_number=second_number,
        acquisition_date="2026-02-01",
    )


def complete_accession(store: Store, taxon_id: int, donor_id: int, number: str) -> int:
    return add(
        store,
        taxon_id,
        donor_id,
        number,
        origin_country="ET",
        collecting_number="COL-1",
        latitude=9.0,
        longitude=38.7,
        biological_status="wild",
    )


def test_exact_collecting_number_merges_reasons(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    add(store, taxon_id, donor_id, "ACC-0001", collecting_number="COL-123", origin_country="ET")
    add(store, taxon_id, donor_id, "ACC-0002", collecting_number="col 123", origin_country="ET")
    candidates = duplicate_accession_candidates(store)
    assert len(candidates) == 1
    assert candidates[0]["left_number"] == "ACC-0001"
    assert candidates[0]["severity"] == "high"
    assert candidates[0]["score"] == 1.0
    assert candidates[0]["reasons"] == [
        "same_taxon_collecting_number",
        "same_taxon_origin_acquisition_date",
    ]


def test_origin_and_date_only_is_medium(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    add(store, taxon_id, donor_id, "ACC-0001", origin_country="ET")
    add(store, taxon_id, donor_id, "ACC-0002", origin_country="ET")
    add(store, taxon_id, donor_id, "ACC-0003", origin_country="KE")
    candidates = duplicate_accession_candidates(store)
    assert [(c["left_number"], c["right_number"]) for c in candidates] == [("ACC-0001", "ACC-0002")]
    assert candidates[0]["severity"] == "medium"
    assert candidates[0]["reasons"] == ["same_taxon_origin_acquisition_date"]


def test_same_collecting_number_other_taxon_not_flagged(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    other_id = make_taxon(store, genus="Hordeum", species="vulgare")
    add(store, taxon_id, donor_id, "ACC-0001", collecting_number="COL-123")
    add(store, other_id, donor_id, "ACC-0002", collecting_number="COL-123")
    assert duplicate_accession_candidates(store) == []


def test_fuzzy_collecting_number_transposition(store: Store) -> None:
    collecting_pair(store, "COL-AB1324")
    candidates = duplicate_accession_candidates(store)
    assert len(candidates) == 1
    assert candidates[0]["severity"] == "low"
    assert candidates[0]["reasons"] == ["similar_collecting_number"]
    assert duplicate_accession_candidates(store, similarity=0.95) == []


def test_sequential_collecting_numbers_not_fuzzy_flagged(store: Store) -> None:
    collecting_pair(store, "COL-AB1235")
    assert duplicate_accession_candidates(store) == []


def test_deaccessioned_accession_excluded_everywhere(store: Store) -> None:
    _first, gone_id = duplicate_pair(store)
    set_accession_status(store, gone_id, "deaccessioned", reason="duplicate of ACC-0001")
    assert duplicate_accession_candidates(store) == []
    assert [row["number"] for row in accession_completeness(store)] == ["ACC-0001"]
    assert [row["number"] for row in stale_accessions(store)] == ["ACC-0001"]
    # The donor is still used: deaccessioned history counts as a reference.
    assert orphan_entities(store)["donors_without_accessions"] == []


def test_duplicate_arguments_validated(store: Store) -> None:
    with pytest.raises(ValidationError, match="similarity"):
        duplicate_accession_candidates(store, similarity=0.2)
    with pytest.raises(ValidationError, match="similarity"):
        duplicate_taxon_candidates(store, similarity=1.5)
    with pytest.raises(ValidationError, match="limit"):
        duplicate_accession_candidates(store, limit=0)
    taxon_id, donor_id = seed(store)
    add(store, taxon_id, donor_id, "ACC-0001", collecting_number="COL-123")
    add(
        store,
        taxon_id,
        donor_id,
        "ACC-0002",
        collecting_number="COL-123",
        acquisition_date="2026-02-01",
    )
    add(
        store,
        taxon_id,
        donor_id,
        "ACC-0003",
        collecting_number="COL-123",
        acquisition_date="2026-03-01",
    )
    assert len(duplicate_accession_candidates(store, limit=2)) == 2
    assert len(duplicate_accession_candidates(store, limit=None)) == 3


def test_taxon_same_binomial_different_authority_and_family(store: Store) -> None:
    make_taxon(store, authority="L.")
    create_taxon(store, genus="Triticum", species="aestivum", family="Gramineae", authority="Vill.")
    candidates = duplicate_taxon_candidates(store)
    assert len(candidates) == 1
    assert candidates[0]["severity"] == "high"
    assert candidates[0]["reasons"] == ["same_binomial_different_authority", "different_family"]
    assert {candidates[0]["left_family"], candidates[0]["right_family"]} == {"Poaceae", "Gramineae"}


def test_taxon_near_spellings(store: Store) -> None:
    make_taxon(store)
    make_taxon(store, species="aestivus")
    make_taxon(store, genus="Tritcum")
    candidates = duplicate_taxon_candidates(store)
    reasons = {tuple(c["reasons"]) for c in candidates}  # type: ignore[arg-type]
    assert ("similar_species_spelling",) in reasons
    assert ("similar_genus_spelling",) in reasons
    assert all(c["severity"] == "medium" for c in candidates)
