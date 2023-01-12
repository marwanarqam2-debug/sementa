"""CLI handlers for taxonomy synonymy: spec, dispatch, format.

Resolve exits 1 for an unknown name and dashboard exits 1 while
duplicate signals await review, so name hygiene is scriptable.
"""

import argparse

from sementa import cli_support as cli
from sementa import taxonomy
from sementa.store import Store

_TAXONOMY_COMMANDS = (
    (
        "add-synonym",
        "attach a synonym to its accepted taxon",
        "--taxon-id!:int --genus! --species! --authority= --kind=heterotypic@SYNONYM_KINDS"
        " --source= ...notes",
    ),
    ("synonyms", "list synonyms", "--taxon-id:int --kind@SYNONYM_KINDS ...page"),
    ("remove-synonym", "remove a synonym recorded in error", "synonym_id:int ...reason"),
    ("resolve", "resolve a name to its accepted taxon (exit 1 if unknown)", "genus species"),
    (
        "rename",
        "reclassify a taxon; old name becomes a synonym",
        "taxon_id:int --genus! --species! --authority= --source=",
    ),
    ("coverage", "taxa with synonym and accession counts"),
    ("families", "collection shape by family"),
    ("duplicates", "possible duplicate or unrecorded-synonym signals"),
    ("dashboard", "synonymy health (exit 1 if attention)"),
    ("history", "every name a taxon has carried", "taxon_id:int"),
    ("search", "search accepted and synonym names", "text"),
    ("genera", "genera ranked by accessions held"),
    ("tree", "family to genus to species classification tree"),
    ("misapplied", "misapplied names needing curator review"),
    ("sources", "synonymy assertions by source and kind"),
    ("accepted", "accessions per accepted name with its synonyms"),
    ("export", "flat accepted/synonym pairs for exchange"),
    ("gaps", "taxa with no synonymy or common name recorded"),
    ("consistency", "genera recorded under more than one family"),
)


def _resolve(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    resolved = taxonomy.resolve_name(store, args.genus, args.species)
    return cli.flagged(resolved, when=resolved["accepted"] is None)


_TAXONOMY_HANDLERS: dict[str, cli.Handler] = {
    "add-synonym": cli.record(
        taxonomy.add_synonym, "taxon_id genus species authority kind source notes"
    ),
    "synonyms": cli.listing(taxonomy.list_synonyms, "taxon_id kind limit offset"),
    "remove-synonym": cli.answer(taxonomy.remove_synonym, "reason", by="synonym_id"),
    "resolve": _resolve,
    "rename": cli.record(taxonomy.rename_taxon, "genus species authority source", by="taxon_id"),
    "coverage": cli.answer(taxonomy.synonym_coverage),
    "families": cli.answer(taxonomy.family_classification),
    "duplicates": cli.answer(taxonomy.synonym_duplicates),
    "dashboard": cli.dashboard(taxonomy.taxonomy_dashboard),
    "history": cli.answer(taxonomy.name_history, by="taxon_id"),
    "search": cli.answer(taxonomy.search_names, "text"),
    "genera": cli.answer(taxonomy.genera_summary),
    "tree": cli.answer(taxonomy.classification_tree),
    "misapplied": cli.answer(taxonomy.misapplied_names),
    "sources": cli.answer(taxonomy.synonym_sources),
    "accepted": cli.answer(taxonomy.accepted_name_accessions),
    "export": cli.answer(taxonomy.synonymy_export),
    "gaps": cli.answer(taxonomy.checklist_gaps),
    "consistency": cli.flagged_answer(taxonomy.genus_consistency),
}

GROUP = cli.Group("taxonomy", "synonymy and accepted names", _TAXONOMY_COMMANDS, _TAXONOMY_HANDLERS)
