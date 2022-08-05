"""Taxonomy synonymy: accepted names, synonyms, and renames.

Collections accumulate names faster than taxonomy settles: a taxon
registered under one name is later reclassified, and donor paperwork
keeps arriving under the old name. Synonyms point those names at the
accepted taxon so resolution, duplicate checks, and accession counts
see one biological entity instead of two registry rows.
"""

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError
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


def synonym_coverage(store: Store) -> list[dict[str, object]]:
    """Accepted taxa with synonym and accession counts, widest first."""
    return store.query_dicts(
        "SELECT t.id AS taxon_id, t.genus AS genus, t.species AS species,"
        " t.family AS family, COUNT(DISTINCT s.id) AS synonyms,"
        " COUNT(DISTINCT a.id) AS accessions"
        " FROM taxa AS t"
        " LEFT JOIN taxon_synonyms AS s ON s.taxon_id = t.id"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " GROUP BY t.id ORDER BY synonyms DESC, accessions DESC, t.genus, t.species"
    )


def family_classification(store: Store) -> list[dict[str, object]]:
    """Collection shape by family: genera, taxa, synonyms, accessions."""
    return store.query_dicts(
        "SELECT t.family AS family, COUNT(DISTINCT t.genus) AS genera,"
        " COUNT(DISTINCT t.id) AS taxa, COUNT(DISTINCT s.id) AS synonyms,"
        " COUNT(DISTINCT a.id) AS accessions"
        " FROM taxa AS t"
        " LEFT JOIN taxon_synonyms AS s ON s.taxon_id = t.id"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " GROUP BY t.family ORDER BY accessions DESC, t.family"
    )


def synonym_duplicates(store: Store) -> list[dict[str, object]]:
    """Names that look like unrecorded synonymy or duplicate rows.

    Two accepted taxa sharing genus and species under different
    authorities, or a synonym whose epithet matches another accepted
    taxon in a different genus, both deserve curator review.
    """
    shared = store.query_dicts(
        "SELECT genus, species, COUNT(*) AS taxa,"
        " GROUP_CONCAT(authority, '; ') AS authorities"
        " FROM taxa GROUP BY genus, species HAVING taxa > 1"
        " ORDER BY genus, species"
    )
    rows: list[dict[str, object]] = [
        {**row, "signal": "same binomial, multiple authorities"} for row in shared
    ]
    epithets = store.query_dicts(
        "SELECT s.genus AS synonym_genus, s.species AS species,"
        " t.genus AS accepted_genus, s.taxon_id AS taxon_id"
        " FROM taxon_synonyms AS s"
        " JOIN taxa AS t ON t.species = s.species AND t.genus != s.genus"
        " AND t.id != s.taxon_id"
        " ORDER BY s.species, s.genus"
    )
    rows.extend(
        {**row, "signal": "synonym epithet matches another accepted genus"} for row in epithets
    )
    return rows


def taxonomy_dashboard(store: Store) -> dict[str, object]:
    """Synonymy health: coverage, unreviewed duplicate signals."""
    taxa = store.count("taxa")
    synonyms = store.count("taxon_synonyms")
    with_synonyms = store.count("taxa", "id IN (SELECT taxon_id FROM taxon_synonyms)")
    duplicates = synonym_duplicates(store)
    attention = validation.attention_lines(
        (len(duplicates), "{n} possible duplicate/synonym signal(s) to review"),
    )
    return {
        "taxa": taxa,
        "synonyms": synonyms,
        "taxa_with_synonyms": with_synonyms,
        "synonym_kinds": store.grouped_counts("taxon_synonyms", "kind"),
        "duplicate_signals": len(duplicates),
        "attention": attention,
        "healthy": not attention,
    }


def require_resolved_taxon(store: Store, genus: str, species: str) -> Taxon:
    """Accepted taxon for a name, refusing unknown names outright."""
    resolved = resolve_name(store, genus, species)
    accepted = resolved["accepted"]
    if not isinstance(accepted, dict):
        raise RuleRefusedError(f"name {genus} {species} is neither an accepted taxon nor a synonym")
    return get_taxon(store, int(str(accepted["id"])))


def name_history(store: Store, taxon_id: int) -> list[dict[str, object]]:
    """Every name this taxon has carried, from synonymy and audit."""
    taxon = get_taxon(store, taxon_id)
    history: list[dict[str, object]] = [{"name": taxon.binomial, "role": "accepted", "source": ""}]
    for synonym in list_synonyms(store, taxon_id=taxon_id, limit=500):
        history.append(
            {
                "name": synonym.binomial,
                "role": f"synonym ({synonym.kind})",
                "source": synonym.source,
                "recorded_at": synonym.created_at,
            }
        )
    return history


def search_names(store: Store, text: str) -> list[dict[str, object]]:
    """Search accepted and synonym names together, one result shape."""
    needle = validation.require_text("search", text, max_length=80)
    pattern = f"%{needle.replace('%', '').replace('_', '')}%"
    accepted = store.query_dicts(
        "SELECT id AS taxon_id, genus, species, authority,"
        " 'accepted' AS role FROM taxa"
        " WHERE genus LIKE ? OR species LIKE ? OR common_name LIKE ?"
        " ORDER BY genus, species",
        (pattern, pattern, pattern),
    )
    synonyms = store.query_dicts(
        "SELECT taxon_id, genus, species, authority,"
        " 'synonym (' || kind || ')' AS role FROM taxon_synonyms"
        " WHERE genus LIKE ? OR species LIKE ? ORDER BY genus, species",
        (pattern, pattern),
    )
    return accepted + synonyms


def genera_summary(store: Store) -> list[dict[str, object]]:
    """Genera ranked by accessions held, with species and synonym counts."""
    return store.query_dicts(
        "SELECT t.genus AS genus, t.family AS family,"
        " COUNT(DISTINCT t.id) AS species, COUNT(DISTINCT s.id) AS synonyms,"
        " COUNT(DISTINCT a.id) AS accessions"
        " FROM taxa AS t"
        " LEFT JOIN taxon_synonyms AS s ON s.taxon_id = t.id"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " GROUP BY t.genus, t.family"
        " ORDER BY accessions DESC, t.genus"
    )


def accepted_name_accessions(store: Store) -> list[dict[str, object]]:
    """Accessions per accepted name, with the names that resolve to it.

    Reporting under accepted names only is what makes collection
    statistics comparable across reclassifications.
    """
    rows = store.query_dicts(
        "SELECT t.id AS taxon_id, t.genus AS genus, t.species AS species,"
        " t.authority AS authority, t.family AS family,"
        " COUNT(DISTINCT a.id) AS accessions,"
        " GROUP_CONCAT(DISTINCT s.genus || ' ' || s.species) AS synonym_names"
        " FROM taxa AS t"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " LEFT JOIN taxon_synonyms AS s ON s.taxon_id = t.id"
        " GROUP BY t.id ORDER BY accessions DESC, t.genus, t.species"
    )
    for row in rows:
        names = row["synonym_names"]
        row["synonym_names"] = sorted(str(names).split(",")) if names else []
        authority = row["authority"]
        row["accepted_name"] = f"{row['genus']} {row['species']} {authority}".strip()
    return rows


def classification_tree(store: Store) -> list[dict[str, object]]:
    """Family -> genus -> accepted species tree with accession counts."""
    rows = store.query_dicts(
        "SELECT t.family AS family, t.genus AS genus, t.species AS species,"
        " t.authority AS authority, COUNT(DISTINCT a.id) AS accessions,"
        " COUNT(DISTINCT s.id) AS synonyms"
        " FROM taxa AS t"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " LEFT JOIN taxon_synonyms AS s ON s.taxon_id = t.id"
        " GROUP BY t.id ORDER BY t.family, t.genus, t.species"
    )
    tree: dict[str, dict[str, list[dict[str, object]]]] = {}
    for row in rows:
        tree.setdefault(str(row["family"]), {}).setdefault(str(row["genus"]), []).append(
            {
                "species": row["species"],
                "authority": row["authority"],
                "accessions": row["accessions"],
                "synonyms": row["synonyms"],
            }
        )
    return [
        {
            "family": family,
            "genera": [
                {"genus": genus, "species": species} for genus, species in sorted(genera.items())
            ],
        }
        for family, genera in sorted(tree.items())
    ]


def misapplied_names(store: Store) -> list[dict[str, object]]:
    """Misapplied names: material filed under the wrong taxon.

    These are the dangerous synonyms -- the name belongs to another
    taxon but was used for this material -- so curators review them
    separately from ordinary synonymy.
    """
    return store.query_dicts(
        "SELECT s.genus AS genus, s.species AS species,"
        " s.authority AS authority, s.source AS source,"
        " t.genus AS accepted_genus, t.species AS accepted_species,"
        " COUNT(DISTINCT a.id) AS accessions"
        " FROM taxon_synonyms AS s"
        " JOIN taxa AS t ON t.id = s.taxon_id"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " WHERE s.kind = 'misapplied'"
        " GROUP BY s.id ORDER BY s.genus, s.species"
    )


def synonym_sources(store: Store) -> list[dict[str, object]]:
    """Where synonymy assertions came from, by source and kind."""
    return store.query_dicts(
        "SELECT source, kind, COUNT(*) AS synonyms FROM taxon_synonyms"
        " GROUP BY source, kind ORDER BY synonyms DESC, source, kind"
    )


def checklist_gaps(store: Store) -> list[dict[str, object]]:
    """Taxa with no synonymy recorded and no common name.

    A taxon known by exactly one name and nothing else is where
    unrecorded synonymy hides; these are the checklist-review queue.
    """
    return store.query_dicts(
        "SELECT t.id AS taxon_id, t.genus AS genus, t.species AS species,"
        " t.family AS family, COUNT(DISTINCT a.id) AS accessions"
        " FROM taxa AS t"
        " LEFT JOIN accessions AS a ON a.taxon_id = t.id"
        " WHERE t.common_name = ''"
        " AND NOT EXISTS (SELECT 1 FROM taxon_synonyms AS s WHERE s.taxon_id = t.id)"
        " GROUP BY t.id ORDER BY accessions DESC, t.genus, t.species"
    )


def authority_summary(store: Store) -> list[dict[str, object]]:
    """Accepted names grouped by naming authority."""
    return store.query_dicts(
        "SELECT authority, COUNT(*) AS taxa,"
        " COUNT(DISTINCT family) AS families, COUNT(DISTINCT genus) AS genera"
        " FROM taxa GROUP BY authority ORDER BY taxa DESC, authority"
    )


def genus_consistency(store: Store) -> list[dict[str, object]]:
    """Genera recorded under more than one family.

    A genus sits in exactly one family; two families for one genus
    means a registration error or an unrecorded reclassification.
    """
    return store.query_dicts(
        "SELECT genus, COUNT(DISTINCT family) AS families,"
        " GROUP_CONCAT(DISTINCT family) AS family_names, COUNT(*) AS taxa"
        " FROM taxa GROUP BY genus HAVING families > 1 ORDER BY genus"
    )


def storage_behaviour_by_family(store: Store) -> list[dict[str, object]]:
    """Storage behaviour mix per family, for chamber planning."""
    return store.query_dicts(
        "SELECT family, storage_behaviour, COUNT(*) AS taxa,"
        " COUNT(DISTINCT genus) AS genera FROM taxa"
        " GROUP BY family, storage_behaviour"
        " ORDER BY family, storage_behaviour"
    )


def import_checklist_synonyms(store: Store, rows: list[dict[str, str]]) -> dict[str, object]:
    """Bulk-attach synonyms from a checklist export.

    Each row names the accepted taxon and one synonym; rows that
    cannot attach are reported with their reason instead of aborting
    the whole checklist, matching transfer-import behaviour.
    """
    attached: list[str] = []
    refused: list[dict[str, str]] = []
    for row in rows:
        accepted = resolve_name(
            store, row.get("accepted_genus", ""), row.get("accepted_species", "")
        )
        target = accepted["accepted"]
        if not isinstance(target, dict):
            refused.append(
                {
                    "synonym": f"{row.get('genus', '')} {row.get('species', '')}",
                    "reason": "accepted name does not resolve",
                }
            )
            continue
        try:
            synonym = add_synonym(
                store,
                taxon_id=int(str(target["id"])),
                genus=row.get("genus", ""),
                species=row.get("species", ""),
                authority=row.get("authority", ""),
                kind=row.get("kind", "heterotypic") or "heterotypic",
                source=row.get("source", ""),
            )
        except Exception as exc:  # per-row refusal, checklist continues
            refused.append(
                {
                    "synonym": f"{row.get('genus', '')} {row.get('species', '')}",
                    "reason": str(exc),
                }
            )
        else:
            attached.append(synonym.binomial)
    return {"attached": attached, "refused": refused}


def synonymy_export(store: Store) -> list[dict[str, object]]:
    """Flat accepted/synonym pairs for exchange with other collections."""
    return store.query_dicts(
        "SELECT t.genus AS accepted_genus, t.species AS accepted_species,"
        " t.authority AS accepted_authority, t.family AS family,"
        " s.genus AS synonym_genus, s.species AS synonym_species,"
        " s.authority AS synonym_authority, s.kind AS kind, s.source AS source"
        " FROM taxon_synonyms AS s JOIN taxa AS t ON t.id = s.taxon_id"
        " ORDER BY t.family, t.genus, t.species, s.genus, s.species"
    )
