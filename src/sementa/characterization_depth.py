"""Characterization depth: guidance accessors and method notes.

The founding depth slice for descriptor work: the checklist,
glossary, and question accessors the CLI answers from, plus the
definitions and thresholds behind the characterization reports,
so a scorer can read the rules the gates enforce without opening
the core module.
"""

from sementa import characterization_guidance, declarations
from sementa.store import Store

# Guidance words live in characterization_guidance; accessors
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = characterization_guidance.checklist
glossary = characterization_guidance.glossary
frequently_asked = characterization_guidance.frequently_asked


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the characterization reports."""
    return {
        "trait_types": declarations.TRAIT_TYPES,
        "sample_size_range": [1, 100000],
        "minimum_scale_states": 2,
        "thresholds": {
            "quantitative": "unit plus minimum_value < maximum_value, bounds inclusive",
            "qualitative": "closed scale of at least two states, matched exactly",
            "duplicate": "same accession, trait, date, observer, and value conflicts",
            "cycle_link": "cycle must have grown the same accession; status unchecked",
            "profile": "latest observation per trait by observed date, then entry order",
            "core_gaps": "active accessions only; quarantine gaps are not listed",
            "statistics": "aggregated over observations, not accession means",
        },
        "notes": [
            "Descriptor sets age: review states against current germplasm every few seasons, "
            "because new material often exposes states the original list never imagined.",
            "Photograph scored extremes with a scale bar and accession label; a reference "
            "image settles scorer arguments a written state cannot.",
            "Score at the stage the descriptor specifies, not when labour is free; "
            "days-to-flowering taken weekly is a different trait from the same name taken daily.",
            "Keep raw plant-level scores in field sheets even when the database holds the "
            "plot mean, so variance can be recovered when a mean looks wrong.",
            "Colour traits need a named reference chart and consistent light; unanchored "
            "colour words are the least repeatable scores in any collection.",
            "A trait scored on regenerated seed describes that generation; selection or drift "
            "during regeneration can move the profile away from the original sample.",
            "Missing data coded as zero poisons every statistic; leave unscored traits "
            "absent so gaps stay visible in coverage reports.",
            "Train new scorers on the check accessions and compare their states with the "
            "reference before trusting them with the collection.",
            "Trait codes are permanent identifiers in exports; never recycle a retired code "
            "for a new trait, however similar.",
            "Characterization supports distribution decisions but never replaces viability or "
            "health data; a well-described dead accession is still dead.",
        ],
    }


__all__ = ["checklist", "frequently_asked", "glossary", "method_notes"]
