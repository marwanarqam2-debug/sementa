"""Domain vocabularies: the closed sets every status field draws from.

These tuples are the single home for each vocabulary. The schema
mirrors them in CHECK constraints, the CLI builds its choices from
them, and validation refuses anything outside them, so a status can
never exist in one layer and be unknown in another.
"""

from __future__ import annotations

STORAGE_BEHAVIOURS = ("orthodox", "recalcitrant", "intermediate", "unknown")
MATING_SYSTEMS = ("selfing", "outcrossing", "mixed", "apomictic", "unknown")
LIFE_FORMS = ("annual", "biennial", "perennial", "unknown")

DONOR_TYPES = ("institution", "person", "expedition", "company")
AGREEMENT_STATUSES = ("none", "pending", "signed", "expired")

MISSION_STATUSES = ("planned", "active", "completed", "cancelled")
MISSION_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("active", "cancelled"),
    "active": ("completed", "cancelled"),
    "completed": (),
    "cancelled": (),
}

BIOLOGICAL_STATUSES = (
    "wild",
    "weedy",
    "landrace",
    "cultivar",
    "breeding_line",
    "research_material",
    "unknown",
)
ACCESSION_STATUSES = ("active", "quarantine", "deaccessioned")
ACQUISITION_SOURCES = ("collecting", "donation", "exchange", "purchase", "regeneration")

CHAMBER_TYPES = ("base", "active", "temporary", "drying")
CHAMBER_STATUSES = ("operational", "maintenance", "decommissioned")

LOT_STATUSES = ("available", "reserved", "depleted", "discarded")
CONTAINER_TYPES = ("foil_pouch", "glass_jar", "plastic_box", "paper_envelope", "can")

TEST_METHODS = ("germination", "tetrazolium", "cut_test", "xray")
TEST_PURPOSES = ("initial", "monitoring", "pre_distribution", "post_regeneration")

# Viability at or above this percentage is distributable; below it a
# lot is flagged for regeneration. The FAO genebank standard uses 85%
# of initial viability as the regeneration threshold; Sementa applies
# the stricter absolute floor for distribution decisions and reports
# both numbers so curators see the distinction.
DISTRIBUTION_VIABILITY_FLOOR = 85.0
REGENERATION_VIABILITY_FLOOR = 85.0
