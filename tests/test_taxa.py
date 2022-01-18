import pytest

from sementa.errors import ConflictError, NotFoundError, ValidationError
from sementa.store import Store
from sementa.taxa import count_taxa, create_taxon, find_taxon, get_taxon, list_taxa


def make_wheat(store: Store) -> int:
    taxon = create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        authority="L.",
        common_name="bread wheat",
        life_form="annual",
        mating_system="selfing",
        storage_behaviour="orthodox",
    )
    return taxon.id


def test_create_and_get_taxon(store: Store) -> None:
    taxon_id = make_wheat(store)
    taxon = get_taxon(store, taxon_id)
    assert taxon.binomial == "Triticum aestivum L."
    assert taxon.as_dict()["storage_behaviour"] == "orthodox"
    assert count_taxa(store) == 1
    audit = store.fetch_one("SELECT * FROM audit_log WHERE entity = 'taxon'")
    assert audit["action"] == "taxon.create"
    assert audit["actor"] == "curator"


def test_duplicate_binomial_refused_but_authority_distinguishes(store: Store) -> None:
    make_wheat(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_wheat(store)
    other = create_taxon(
        store, genus="Triticum", species="aestivum", family="Poaceae", authority="Vill."
    )
    assert other.authority == "Vill."
    assert count_taxa(store) == 2


def test_invalid_taxon_input_refused(store: Store) -> None:
    with pytest.raises(ValidationError, match="genus"):
        create_taxon(store, genus="triticum", species="aestivum", family="Poaceae")
    with pytest.raises(ValidationError, match="storage_behaviour"):
        create_taxon(
            store,
            genus="Triticum",
            species="aestivum",
            family="Poaceae",
            storage_behaviour="frozen",
        )
    assert count_taxa(store) == 0


def test_find_and_list_taxa(store: Store) -> None:
    make_wheat(store)
    create_taxon(
        store,
        genus="Mangifera",
        species="indica",
        family="Anacardiaceae",
        common_name="mango",
        storage_behaviour="recalcitrant",
    )
    found = find_taxon(store, "Mangifera", "indica")
    assert found is not None and found.common_name == "mango"
    assert find_taxon(store, "Oryza", "sativa") is None
    assert [t.genus for t in list_taxa(store)] == ["Mangifera", "Triticum"]
    assert [t.genus for t in list_taxa(store, family="Poaceae")] == ["Triticum"]
    assert [t.genus for t in list_taxa(store, storage_behaviour="recalcitrant")] == ["Mangifera"]
    assert [t.genus for t in list_taxa(store, search="wheat")] == ["Triticum"]
    # LIKE wildcards in search are literal, not pattern operators.
    assert list_taxa(store, search="%") == []
    assert [t.genus for t in list_taxa(store, limit=1, offset=1)] == ["Triticum"]


def test_get_missing_taxon_is_typed_not_found(store: Store) -> None:
    with pytest.raises(NotFoundError) as caught:
        get_taxon(store, 42)
    assert caught.value.exit_status == 1
