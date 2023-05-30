"""Taxonomy synonymy: accepted names, synonyms, and renames.

Collections accumulate names faster than taxonomy settles: a taxon
registered under one name is later reclassified, and donor paperwork
keeps arriving under the old name. Synonyms point those names at the
accepted taxon so resolution, duplicate checks, and accession counts
see one biological entity instead of two registry rows.
"""

from sementa import declarations, validation
from sementa.errors import ConflictError
from sementa.records import BinomialName, TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister, transactional
from sementa.taxa import Taxon, find_taxon, get_taxon


class TaxonSynonym(BinomialName, TimestampedRecord):
    taxon_id: int
    genus: str
    species: str
    authority: str
    kind: str
    source: str
    notes: str

    DERIVED = ("binomial",)


@transactional
def add_synonym(
    store: Store,
    *,
    taxon_id: int,
    genus: str,
    species: str,
    authority: str = "",
    kind: str = "heterotypic",
    source: str = "",
    notes: str = "",
) -> TaxonSynonym:
    """Attach a synonym name to its accepted taxon.

    A name that is itself an accepted taxon cannot also be a synonym:
    that is exactly the duplicate-registry-row situation synonymy
    exists to prevent, so it is refused as a conflict.
    """
    accepted = get_taxon(store, taxon_id)
    values = validation.field_values(
        "genus:latin species:epithet authority:opt80 kind@SYNONYM_KINDS" " source:opt160 notes:opt",
        genus=genus,
        species=species,
        authority=authority,
        kind=kind,
        source=source,
        notes=notes,
    )
    if (values["genus"], values["species"]) == (accepted.genus, accepted.species):
        raise ConflictError(f"{accepted.binomial} is the accepted name, not a synonym")
    clash = find_taxon(store, str(values["genus"]), str(values["species"]))
    if clash is not None:
        raise ConflictError(
            f"{clash.binomial} is itself an accepted taxon (id {clash.id});"
            " merge the registry rows instead of synonymising"
        )
    existing = store.fetch_one(
        "SELECT id, taxon_id FROM taxon_synonyms"
        " WHERE genus = ? AND species = ? AND authority = ?",
        (values["genus"], values["species"], values["authority"]),
    )
    if existing is not None:
        raise ConflictError(
            f"synonym {values['genus']} {values['species']} already points at"
            f" taxon {existing['taxon_id']}"
        )
    synonym_id = store.create_record(
        "taxon_synonyms",
        {"taxon_id": taxon_id, **values},
        "taxonomy.synonym_add",
        "taxon",
        f"{values['genus']} {values['species']} -> {accepted.binomial}",
    )
    return get_synonym(store, synonym_id)


get_synonym = make_getter("taxon_synonyms", "taxon synonym", TaxonSynonym)

list_synonyms = make_lister(
    "taxon_synonyms",
    TaxonSynonym,
    "genus, species, id",
    {"taxon_id": None, "kind": declarations.SYNONYM_KINDS},
)


@transactional
def remove_synonym(store: Store, synonym_id: int, *, reason: str) -> dict[str, object]:
    """Remove a synonym recorded in error; the reason stays in audit."""
    synonym = get_synonym(store, synonym_id)
    note = validation.require_reason(reason)
    store.execute("DELETE FROM taxon_synonyms WHERE id = ?", (synonym_id,))
    store.audit("taxonomy.synonym_remove", "taxon", synonym.taxon_id, f"{synonym.binomial}: {note}")
    return {"removed": synonym.binomial, "taxon_id": synonym.taxon_id}


def resolve_name(store: Store, genus: str, species: str) -> dict[str, object]:
    """Resolve any name -- accepted or synonym -- to the accepted taxon."""
    accepted = find_taxon(store, genus, species)
    if accepted is not None:
        return {"accepted": accepted.as_dict(), "via": "accepted_name", "synonym": None}
    row = store.fetch_one(
        "SELECT * FROM taxon_synonyms WHERE genus = ? AND species = ?"
        " ORDER BY authority, id LIMIT 1",
        (
            validation.require_latin_name("genus", genus),
            validation.require_epithet("species", species),
        ),
    )
    if row is None:
        return {"accepted": None, "via": "unknown", "synonym": None}
    synonym = record_from_row(TaxonSynonym, row)
    return {
        "accepted": get_taxon(store, synonym.taxon_id).as_dict(),
        "via": "synonym",
        "synonym": synonym.as_dict(),
    }


@transactional
def rename_taxon(
    store: Store, taxon_id: int, *, genus: str, species: str, authority: str = "", source: str = ""
) -> Taxon:
    """Reclassify a taxon; the old name becomes a homotypic synonym.

    Accessions keep pointing at the same taxon row, so history,
    lots, and distributions follow the material, while paperwork
    under the old name still resolves.
    """
    taxon = get_taxon(store, taxon_id)
    values = validation.field_values(
        "genus:latin species:epithet authority:opt80 source:opt160",
        genus=genus,
        species=species,
        authority=authority,
        source=source,
    )
    if (values["genus"], values["species"], values["authority"]) == (
        taxon.genus,
        taxon.species,
        taxon.authority,
    ):
        raise ConflictError(f"taxon {taxon.binomial} already carries that name")
    clash = find_taxon(store, str(values["genus"]), str(values["species"]))
    if clash is not None and clash.id != taxon_id:
        raise ConflictError(f"{clash.binomial} is already an accepted taxon (id {clash.id})")
    synonym_clash = store.fetch_one(
        "SELECT id, taxon_id FROM taxon_synonyms WHERE genus = ? AND species = ?",
        (values["genus"], values["species"]),
    )
    if synonym_clash is not None and int(str(synonym_clash["taxon_id"])) != taxon_id:
        raise ConflictError(
            f"{values['genus']} {values['species']} is a synonym of taxon"
            f" {synonym_clash['taxon_id']}, not a free name"
        )
    store.execute(
        "UPDATE taxa SET genus = ?, species = ?, authority = ? WHERE id = ?",
        (values["genus"], values["species"], values["authority"], taxon_id),
    )
    if synonym_clash is not None:
        store.execute("DELETE FROM taxon_synonyms WHERE id = ?", (synonym_clash["id"],))
    store.create_record(
        "taxon_synonyms",
        {
            "taxon_id": taxon_id,
            "genus": taxon.genus,
            "species": taxon.species,
            "authority": taxon.authority,
            "kind": "homotypic",
            "source": values["source"],
            "notes": "previous accepted name",
        },
        "taxonomy.rename",
        "taxon",
        f"{taxon.binomial} -> {values['genus']} {values['species']}",
    )
    return get_taxon(store, taxon_id)


# Report functions live in taxonomy_reports; re-exported here so
# existing taxonomy.<report> call sites keep working.
from sementa.taxonomy_reports import (  # noqa: E402
    accepted_name_accessions,
    authority_summary,
    checklist_gaps,
    classification_tree,
    family_classification,
    genera_summary,
    genus_consistency,
    import_checklist_synonyms,
    misapplied_names,
    name_history,
    require_resolved_taxon,
    search_names,
    storage_behaviour_by_family,
    synonym_coverage,
    synonym_duplicates,
    synonym_sources,
    synonymy_export,
    taxonomy_dashboard,
)

__all__ = [
    "accepted_name_accessions",
    "authority_summary",
    "checklist_gaps",
    "classification_tree",
    "family_classification",
    "genera_summary",
    "genus_consistency",
    "import_checklist_synonyms",
    "misapplied_names",
    "name_history",
    "require_resolved_taxon",
    "search_names",
    "storage_behaviour_by_family",
    "synonym_coverage",
    "synonym_duplicates",
    "synonym_sources",
    "synonymy_export",
    "taxonomy_dashboard",
]
