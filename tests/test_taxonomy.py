"""Taxonomy synonymy: resolution, rename lineage, duplicate signals."""

import pytest

from conftest import make_taxon, run, run_json, run_ok_line
from sementa import taxonomy
from sementa.errors import ConflictError, RuleRefusedError
from sementa.store import Store


def _seed_wheat_cli(db: str) -> None:
    run_ok_line(db, "taxon add --genus Triticum --species aestivum --family Poaceae")


def test_add_and_resolve_synonym(store: Store) -> None:
    taxon_id = make_taxon(store)
    synonym = taxonomy.add_synonym(
        store,
        taxon_id=taxon_id,
        genus="Triticum",
        species="vulgare",
        authority="Vill.",
        source="Flora Europaea",
    )
    assert synonym.binomial == "Triticum vulgare Vill."
    resolved = taxonomy.resolve_name(store, "Triticum", "vulgare")
    assert resolved["via"] == "synonym"
    assert resolved["accepted"]["id"] == taxon_id
    accepted = taxonomy.resolve_name(store, "Triticum", "aestivum")
    assert accepted["via"] == "accepted_name"
    assert taxonomy.resolve_name(store, "Zea", "mays")["via"] == "unknown"
    assert taxonomy.require_resolved_taxon(store, "Triticum", "vulgare").id == taxon_id
    with pytest.raises(RuleRefusedError):
        taxonomy.require_resolved_taxon(store, "Zea", "mays")
    with pytest.raises(ConflictError):
        taxonomy.add_synonym(
            store, taxon_id=taxon_id, genus="Triticum", species="vulgare", authority="Vill."
        )
    with pytest.raises(ConflictError):
        taxonomy.add_synonym(store, taxon_id=taxon_id, genus="Triticum", species="aestivum")


def test_synonym_cannot_shadow_accepted_taxon(store: Store) -> None:
    wheat = make_taxon(store)
    maize = make_taxon(store, genus="Zea", species="mays", family="Poaceae", common_name="maize")
    with pytest.raises(ConflictError, match="accepted taxon"):
        taxonomy.add_synonym(store, taxon_id=wheat, genus="Zea", species="mays")
    assert taxonomy.list_synonyms(store, taxon_id=maize) == []


def test_rename_keeps_old_name_resolvable(store: Store, seeded_ids: dict[str, int]) -> None:
    renamed = taxonomy.rename_taxon(
        store,
        seeded_ids["taxon"],
        genus="Triticum",
        species="sativum",
        source="reclassification 2022",
    )
    assert renamed.binomial == "Triticum sativum"
    resolved = taxonomy.resolve_name(store, "Triticum", "aestivum")
    assert resolved["via"] == "synonym"
    assert resolved["accepted"]["species"] == "sativum"
    synonyms = taxonomy.list_synonyms(store, taxon_id=seeded_ids["taxon"])
    assert synonyms[0].kind == "homotypic"
    assert synonyms[0].notes == "previous accepted name"
    coverage = taxonomy.synonym_coverage(store)
    assert coverage[0]["synonyms"] == 1 and coverage[0]["accessions"] == 1
    with pytest.raises(ConflictError):
        taxonomy.rename_taxon(store, seeded_ids["taxon"], genus="Triticum", species="sativum")


def test_remove_synonym_and_dashboard(store: Store) -> None:
    taxon_id = make_taxon(store)
    synonym = taxonomy.add_synonym(store, taxon_id=taxon_id, genus="Triticum", species="vulgare")
    dashboard = taxonomy.taxonomy_dashboard(store)
    assert dashboard["synonyms"] == 1 and dashboard["healthy"] is True
    assert dashboard["synonym_kinds"] == {"heterotypic": 1}
    removed = taxonomy.remove_synonym(store, synonym.id, reason="recorded in error")
    assert removed["removed"] == "Triticum vulgare"
    assert taxonomy.taxonomy_dashboard(store)["synonyms"] == 0
    families = taxonomy.family_classification(store)
    assert families[0]["family"] == "Poaceae" and families[0]["taxa"] == 1


def test_duplicate_signals(store: Store) -> None:
    make_taxon(store)
    make_taxon(store, authority="L.", common_name="bread wheat")
    signals = taxonomy.synonym_duplicates(store)
    assert signals[0]["signal"] == "same binomial, multiple authorities"
    dashboard = taxonomy.taxonomy_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["duplicate_signals"] == 1


def test_taxonomy_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed_wheat_cli(db)
    run_ok_line(
        db,
        "taxonomy add-synonym --taxon-id 1 --genus Triticum"
        " --species vulgare --source 'Flora Europaea'",
    )
    code, payload = run_json(db, capsys, "taxonomy", "resolve", "Triticum", "vulgare")
    assert code == 0 and payload["via"] == "synonym"
    assert run(db, "taxonomy", "resolve", "Zea", "mays") == 1
    assert run(db, "taxonomy", "dashboard") == 0
    run_ok_line(db, "taxonomy rename 1 --genus Triticum --species sativum")
    code, payload = run_json(db, capsys, "taxonomy", "synonyms", "--taxon-id", "1")
    assert code == 0 and len(payload) == 2
    code, payload = run_json(db, capsys, "taxonomy", "coverage")
    assert code == 0 and payload[0]["synonyms"] == 2


def test_import_under_synonym_name_lands_on_accepted(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    taxonomy.add_synonym(store, taxon_id=seeded_ids["taxon"], genus="Triticum", species="vulgare")
    from sementa.transfer_import import _find_taxon_id

    assert _find_taxon_id(store, "Triticum", "vulgare", "") == seeded_ids["taxon"]
    assert _find_taxon_id(store, "Triticum", "aestivum", "") == seeded_ids["taxon"]
    assert _find_taxon_id(store, "Zea", "mays", "") is None


def test_name_history_search_and_genera(store: Store, seeded_ids: dict[str, int]) -> None:
    taxonomy.rename_taxon(store, seeded_ids["taxon"], genus="Triticum", species="sativum")
    history = taxonomy.name_history(store, seeded_ids["taxon"])
    assert history[0]["role"] == "accepted"
    assert history[1]["name"] == "Triticum aestivum"
    found = taxonomy.search_names(store, "aestivum")
    assert found[0]["role"].startswith("synonym")
    assert taxonomy.search_names(store, "sativum")[0]["role"] == "accepted"
    genera = taxonomy.genera_summary(store)
    assert genera[0]["genus"] == "Triticum" and genera[0]["accessions"] == 1


def test_accepted_name_accessions(store: Store, seeded_ids: dict[str, int]) -> None:
    taxonomy.add_synonym(store, taxon_id=seeded_ids["taxon"], genus="Triticum", species="vulgare")
    rows = taxonomy.accepted_name_accessions(store)
    assert rows[0]["accepted_name"] == "Triticum aestivum"
    assert rows[0]["synonym_names"] == ["Triticum vulgare"]
    assert rows[0]["accessions"] == 1


def test_classification_tree(store: Store, seeded_ids: dict[str, int]) -> None:
    tree = taxonomy.classification_tree(store)
    assert tree[0]["family"] == "Poaceae"
    assert tree[0]["genera"][0]["genus"] == "Triticum"
    assert tree[0]["genera"][0]["species"][0]["accessions"] == 1


def test_misapplied_names_and_sources(store: Store, seeded_ids: dict[str, int]) -> None:
    taxonomy.add_synonym(
        store,
        taxon_id=seeded_ids["taxon"],
        genus="Triticum",
        species="durum",
        kind="misapplied",
        source="donor paperwork 2019",
    )
    rows = taxonomy.misapplied_names(store)
    assert rows[0]["species"] == "durum" and rows[0]["accessions"] == 1
    sources = taxonomy.synonym_sources(store)
    assert sources[0]["source"] == "donor paperwork 2019"


def test_taxonomy_report_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed_wheat_cli(db)
    for command in ("tree", "misapplied", "sources", "accepted", "genera", "families"):
        code, payload = run_json(db, capsys, "taxonomy", command)
        assert code == 0, command
        assert isinstance(payload, list), command


def test_checklist_gaps_and_authorities(store: Store) -> None:
    make_taxon(store, common_name="")
    gaps = taxonomy.checklist_gaps(store)
    assert gaps[0]["species"] == "aestivum"
    authorities = taxonomy.authority_summary(store)
    assert authorities[0]["taxa"] == 1 and authorities[0]["genera"] == 1


def test_genus_consistency_and_storage_mix(store: Store) -> None:
    make_taxon(store)
    make_taxon(store, species="durum", family="Gramineae", common_name="durum")
    rows = taxonomy.genus_consistency(store)
    assert rows[0]["genus"] == "Triticum" and rows[0]["families"] == 2
    mix = taxonomy.storage_behaviour_by_family(store)
    assert {row["family"] for row in mix} == {"Poaceae", "Gramineae"}


def test_import_checklist_synonyms(store: Store, seeded_ids: dict[str, int]) -> None:
    result = taxonomy.import_checklist_synonyms(
        store,
        [
            {
                "accepted_genus": "Triticum",
                "accepted_species": "aestivum",
                "genus": "Triticum",
                "species": "vulgare",
                "source": "checklist 2022",
            },
            {
                "accepted_genus": "Zea",
                "accepted_species": "mays",
                "genus": "Zea",
                "species": "americana",
            },
            {
                "accepted_genus": "Triticum",
                "accepted_species": "aestivum",
                "genus": "Triticum",
                "species": "aestivum",
            },
        ],
    )
    assert result["attached"] == ["Triticum vulgare"]
    assert len(result["refused"]) == 2


def test_synonymy_export(store: Store, seeded_ids: dict[str, int]) -> None:
    taxonomy.add_synonym(
        store,
        taxon_id=seeded_ids["taxon"],
        genus="Triticum",
        species="vulgare",
        source="checklist",
    )
    rows = taxonomy.synonymy_export(store)
    assert rows[0]["accepted_species"] == "aestivum"
    assert rows[0]["synonym_species"] == "vulgare"
    assert rows[0]["family"] == "Poaceae"


def test_taxonomy_export_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed_wheat_cli(db)
    run_ok_line(db, "taxonomy add-synonym --taxon-id 1 --genus Triticum --species vulgare")
    code, payload = run_json(db, capsys, "taxonomy", "export")
    assert code == 0 and payload[0]["synonym_species"] == "vulgare"
    assert run(db, "taxonomy", "consistency") == 0
    code, payload = run_json(db, capsys, "taxonomy", "gaps")
    assert code == 0 and payload == []


def test_search_names_wildcards_are_literal(store: Store, seeded_ids: dict[str, int]) -> None:
    assert taxonomy.search_names(store, "%") == []
    assert taxonomy.search_names(store, "Tritic_m") == []
    assert taxonomy.search_names(store, "Triticum")[0]["genus"] == "Triticum"
