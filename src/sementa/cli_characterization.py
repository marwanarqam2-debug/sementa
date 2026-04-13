"""CLI handlers for characterization: spec, dispatch, format.

Guidance commands answer from the depth module without writing.
Gaps exits 1 while active accessions miss a core trait, so descriptor
completeness can gate an export or a distribution round.
"""

import argparse

from sementa import characterization, characterization_depth
from sementa import cli_support as cli
from sementa.store import Store

_CHARACTERIZATION_COMMANDS = (
    (
        "define-trait",
        "define a trait and its scale or range",
        "--code! --name! --type!@TRAIT_TYPES>trait_type --unit= --minimum-value:float"
        " --maximum-value:float --scale-values=~scale-values --core+~core-trait",
    ),
    ("traits", "list trait definitions", "--type@TRAIT_TYPES>trait_type ...page"),
    ("trait", "show one trait with its scale", "trait_id:int"),
    (
        "observe",
        "record an observation",
        "--accession-id!:int --trait-id!:int --observed-date! --numeric-value:float --text-value="
        " --sample-size=1:int --observer! --method= --cycle-id:int",
    ),
    ("observations", "list observations", "--accession-id:int --trait-id:int ...page"),
    ("summary", "latest trait values for an accession", "accession_id:int"),
    ("stats", "trait distribution across the collection", "trait_id:int"),
    ("gaps", "accessions missing core traits (exit 1 if any)"),
    ("checklist", "ordered steps for one characterization phase", "phase"),
    ("glossary", "characterization terms in teaching order"),
    ("faq", "questions new scorers ask first"),
    ("methods", "characterization definitions and thresholds"),
)


def _define_trait(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    scale = [part.strip() for part in args.scale_values.split(",") if part.strip()]
    trait = characterization.define_trait(
        store,
        scale_values=scale,
        is_core=args.core,
        **cli.pick(args, "code name trait_type unit minimum_value maximum_value"),
    )
    return characterization.trait_summary(store, trait.id), 0


_CHARACTERIZATION_HANDLERS: dict[str, cli.Handler] = {
    "define-trait": _define_trait,
    "traits": cli.listing(characterization.list_traits, "trait_type limit offset"),
    "trait": cli.answer(characterization.trait_summary, by="trait_id"),
    "observe": cli.record(
        characterization.record_observation,
        "accession_id trait_id observed_date numeric_value text_value"
        " sample_size observer method cycle_id",
    ),
    "observations": cli.listing(
        characterization.list_observations, "accession_id trait_id limit offset"
    ),
    "summary": cli.answer(characterization.accession_characterization, by="accession_id"),
    "stats": cli.answer(characterization.trait_statistics, by="trait_id"),
    "gaps": cli.flagged_answer(characterization.core_trait_gaps),
    "checklist": cli.answer(characterization_depth.checklist, "phase"),
    "glossary": cli.answer(characterization_depth.glossary),
    "faq": cli.answer(characterization_depth.frequently_asked),
    "methods": cli.answer(characterization_depth.method_notes),
}

GROUP = cli.Group(
    "characterization",
    "trait characterization",
    _CHARACTERIZATION_COMMANDS,
    _CHARACTERIZATION_HANDLERS,
)
