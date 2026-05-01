# ruff: noqa: F405
"""Operations-era domain vocabularies, split from declarations.py.

Processing through herbarium vouchers: the closed sets the later
operations modules draw from. declarations.py re-exports every name
here, so callers keep one vocabulary home (``declarations.X``) and
the schema/CLI/validation layers cannot drift from each other.
"""

from sementa.declarations import transitions
from sementa.declarations_operations_b import *  # noqa: F403
from sementa.declarations_operations_c import *  # noqa: F403
from sementa.declarations_operations_d import *  # noqa: F403

# Seed classes in generation order, strictest first. The order is
# the downgrade ladder: a decision may award the class asked for
# or any class after it, never one before it, because no amount of
# paperwork promotes seed a generation.
CERT_SEED_CLASSES = tuple("pre_basic basic certified".split())
CERT_SEED_CLASS_RANK: dict[str, int] = {
    seed_class: rank for rank, seed_class in enumerate(CERT_SEED_CLASSES)
}
# Official label colours follow the OECD convention: pre-basic is
# white with a diagonal violet stripe, basic is white, certified
# is blue. The colour is stated on the class standard and copied
# onto every label batch, so a printed label can be checked
# against the register at a glance.
CERT_LABEL_COLOURS: dict[str, str] = {
    "pre_basic": "white_violet_stripe",
    "basic": "white",
    "certified": "blue",
}
# Crop groups a scheme may govern. A scheme is usually drawn for
# one group because isolation and purity standards differ by
# pollination biology; "general" is the house scheme that takes
# any crop at the default standards.
CERT_CROP_GROUPS = tuple(
    "cereals pulses oilseeds vegetables root_tubers forage fibre general".split()
)

# Default class standards a new scheme starts from, editable while
# the scheme is still draft. These are house standards in the
# spirit of OECD/ISTA practice, deliberately stated as numbers a
# curator can argue with: isolation in metres from contaminating
# pollen, off-types per 10,000 plants examined, weeds per square
# metre, seed-borne disease as a percentage of plants, then the
# laboratory triad -- analytical purity and germination floors,
# moisture ceiling -- plus other-crop seed and weed seed limits.
# Every inspection and lab test snapshots the row it was judged
# against, so revising a standard never rewrites a past verdict.
CERT_DEFAULT_STANDARDS: dict[str, dict[str, float]] = {
    "pre_basic": {
        "min_isolation_m": 200.0,
        "max_off_types_per_10000": 5.0,
        "max_weeds_per_m2": 0.5,
        "max_disease_percent": 0.1,
        "min_purity_percent": 99.5,
        "min_germination_percent": 90.0,
        "max_moisture_percent": 12.0,
        "max_other_seed_percent": 0.05,
        "max_weed_seeds_per_kg": 1.0,
    },
    "basic": {
        "min_isolation_m": 100.0,
        "max_off_types_per_10000": 10.0,
        "max_weeds_per_m2": 1.0,
        "max_disease_percent": 0.5,
        "min_purity_percent": 99.0,
        "min_germination_percent": 85.0,
        "max_moisture_percent": 13.0,
        "max_other_seed_percent": 0.1,
        "max_weed_seeds_per_kg": 3.0,
    },
    "certified": {
        "min_isolation_m": 50.0,
        "max_off_types_per_10000": 25.0,
        "max_weeds_per_m2": 3.0,
        "max_disease_percent": 2.0,
        "min_purity_percent": 98.0,
        "min_germination_percent": 80.0,
        "max_moisture_percent": 14.0,
        "max_other_seed_percent": 0.3,
        "max_weed_seeds_per_kg": 10.0,
    },
}

# A scheme is drafted (standards editable), activated (standards
# frozen for applications), suspended (no new applications while
# the authority investigates itself), reinstated, or retired once
# no open application depends on it.
CERT_SCHEME_STATUSES = tuple("draft active suspended retired".split())
CERT_SCHEME_TRANSITIONS = transitions(
    "draft>active,retired active>suspended,retired" " suspended>active,retired retired>"
)
# An application is drafted, submitted (the decision clock
# starts), in progress once evidence arrives, and decided by a
# decision record. Withdrawn and expired are the applicant-side
# and clock-side endings; an overturned appeal returns a decided
# application to in_progress for a fresh decision.
CERT_APPLICATION_STATUSES = tuple("draft submitted in_progress decided withdrawn expired".split())
CERT_APPLICATION_TRANSITIONS = transitions(
    "draft>submitted,withdrawn submitted>in_progress,decided,withdrawn,expired"
    " in_progress>decided,withdrawn,expired decided>in_progress"
    " withdrawn> expired>"
)
CERT_APPLICATION_OPEN_STATUSES = tuple("draft submitted in_progress".split())
# Field inspections are timed to the crop: before flowering
# (isolation and volunteers), at flowering (off-types show their
# flowers), and before harvest (weeds, disease, lodging).
CERT_INSPECTION_KINDS = tuple("pre_flowering flowering pre_harvest".split())
# Evidence -- inspections and lab tests alike -- is recorded,
# verified by a second person, or superseded by a rerun with the
# reason kept. Only verified evidence carries a decision.
CERT_EVIDENCE_STATUSES = tuple("recorded verified superseded".split())
CERT_EVIDENCE_TRANSITIONS = transitions(
    "recorded>verified,superseded verified>superseded superseded>"
)
CERT_VERDICTS = tuple("pass fail".split())
# A decision certifies at the requested class, downgrades to a
# lower class the evidence meets, or rejects. It stands issued,
# is appealed (labels frozen meanwhile), and is superseded when
# an appeal overturns it; a superseded decision is history, never
# edited back to life.
CERT_DECISION_KINDS = tuple("certify downgrade reject".split())
CERT_FAVOURABLE_DECISIONS = tuple("certify downgrade".split())
CERT_DECISION_STATUSES = tuple("issued appealed superseded".split())
CERT_DECISION_TRANSITIONS = transitions(
    "issued>appealed,superseded appealed>issued,superseded superseded>"
)
# Labels are official (authority-issued, class-coloured) or
# supplier labels printed under licence. A batch is issued in a
# serial range, partly voided as labels spoil or lots shrink,
# fully voided, or exhausted by use; counts, not deletions, tell
# the story.
CERT_LABEL_KINDS = tuple("official supplier".split())
CERT_LABEL_STATUSES = tuple("issued partially_voided voided exhausted".split())
CERT_LABEL_TRANSITIONS = transitions(
    "issued>partially_voided,voided,exhausted"
    " partially_voided>voided,exhausted voided> exhausted>"
)
# An appeal is lodged inside the window, taken under review by a
# reviewer who did not decide, and upheld, overturned, or
# withdrawn. Overturning is the only road back to a fresh
# decision; there is no quiet edit.
CERT_APPEAL_STATUSES = tuple("lodged under_review upheld overturned withdrawn".split())
CERT_APPEAL_TRANSITIONS = transitions(
    "lodged>under_review,withdrawn under_review>upheld,overturned,withdrawn"
    " upheld> overturned> withdrawn>"
)
CERT_APPEAL_OPEN_STATUSES = tuple("lodged under_review".split())

# A submitted application is owed a decision inside this window;
# past it, the application joins the overdue queue and may be
# expired rather than left to rot in submitted.
CERT_DECISION_DUE_DAYS = 30
# Appeals must be lodged inside this window from the decision
# date; after it the decision is final however unhappy the
# applicant, because seed moves on a season, not a grievance.
CERT_APPEAL_WINDOW_DAYS = 30
# An open appeal older than this is overdue for review; labels
# stay frozen while it waits, so delay is a commercial harm.
CERT_APPEAL_REVIEW_DAYS = 45
# A favourable decision's certificate runs this long by default;
# labels may not be issued after expiry without a fresh decision.
CERT_CERTIFICATE_VALIDITY_DAYS = 365
# Verified evidence older than this is stale for quality grading:
# last season's germination does not certify this season's lot.
CERT_EVIDENCE_STALE_DAYS = 180


# What kind of mixture the recipe formulates. A variety mixture
# blends varieties of one crop for resilience; a species mixture
# blends species (a forage or cover-crop cocktail); lot
# consolidation merges lots of one variety into one dispatchable
# lot; a formulated coating carries seed in a coating or carrier
# matrix, where additive weight is part of the formulation; a
# restoration mix is drawn to an ecological recipe where the
# proportions, not any single lot, are the product.
BLEND_KINDS = tuple(
    "variety_mixture species_mixture lot_consolidation"
    " formulated_coating restoration_mix".split()
)
# Why the blended lot exists. Purpose gates nothing by itself; it
# is stated so reports can separate commercial production from
# conservation distribution and research trials, whose tolerance
# for a failed homogeneity gate should differ in conversation
# even where the arithmetic is the same.
BLEND_PURPOSES = tuple(
    "commercial_sowing conservation_distribution research_trial"
    " restoration certified_production internal_stock".split()
)
# The part a component plays. Primary and secondary components
# carry the formulation's identity; a companion is sown alongside
# for agronomy; filler bulks a tiny-seeded lot to a sowable
# weight; carrier is the inert matrix of a formulated coating.
# Roles are stated, never inferred from proportion, because a
# 5 percent primary and a 5 percent filler are different claims.
BLEND_COMPONENT_ROLES = tuple("primary secondary companion filler carrier".split())
# A component lot is usable only while the lots module calls it
# live: available or reserved, with seed still counted in it.
# Depleted and discarded lots refuse at recipe activation, at
# run creation, and again at run start, because a lot can be
# drawn down between the recipe and the run.
BLEND_USABLE_LOT_STATUSES = tuple("available reserved".split())

# A recipe is drafted (components and proportions editable),
# activated once its proportions sum to 100 over at least two
# usable component lots (then frozen), suspended when a component
# lot is questioned, reinstated, or retired once no open run
# depends on it. A changed formulation is a new recipe.
BLEND_RECIPE_STATUSES = tuple("draft active suspended retired".split())
BLEND_RECIPE_TRANSITIONS = transitions(
    "draft>active,retired active>suspended,retired" " suspended>active,retired retired>"
)
# A component is included in the formulation or removed from it
# while the recipe is draft, reason kept. Removal is a status,
# never a delete, so a recipe's drafting history stays readable;
# a removed lot may be re-included in draft with a fresh
# proportion.
BLEND_COMPONENT_STATUSES = tuple("included removed".split())
BLEND_COMPONENT_TRANSITIONS = transitions("included>removed removed>included")
# A run is planned against an active recipe (draws seeded from
# the components), in progress once blending starts, and blended
# once every component draw is recorded inside tolerance and the
# output is weighed. From blended, a release decision releases,
# quarantines, or rejects it. A quarantined run may return to in
# progress for a further blending round -- draws and samples are
# round-stamped, so the new round must earn its own evidence --
# or be rejected. Cancelled is the planned/in-progress ending
# with a reason; released and rejected are terminal.
BLEND_RUN_STATUSES = tuple(
    "planned in_progress blended quarantined released rejected cancelled".split()
)
BLEND_RUN_TRANSITIONS = transitions(
    "planned>in_progress,cancelled"
    " in_progress>blended,quarantined,cancelled"
    " blended>released,quarantined,rejected,in_progress"
    " quarantined>in_progress,rejected"
    " released>blended rejected>blended cancelled>"
)
BLEND_RUN_OPEN_STATUSES = tuple("planned in_progress blended quarantined".split())
# A draw is seeded planned when its run is created, recorded
# with the weight actually drawn from the component lot, or
# superseded by a corrected draw with the reason kept. Only a
# recorded draw in the run's current round counts toward
# completion; a planned draw is a promise, not seed moved.
BLEND_DRAW_STATUSES = tuple("planned recorded superseded".split())
BLEND_DRAW_TRANSITIONS = transitions("planned>recorded,superseded recorded>superseded superseded>")
# Where in the run a homogeneity sample was taken. Samples must
# span the run -- start, middle, and end at least in spirit --
# because a blend that is uniform only where it was sampled is
# the failure homogeneity testing exists to catch.
BLEND_SAMPLE_POINTS = tuple("start quarter middle three_quarter end discharge retained".split())
# Samples are recorded, verified by a second person, or
# superseded by a resample with the reason kept. Only verified
# samples in the current round carry the homogeneity gate.
BLEND_SAMPLE_STATUSES = tuple("recorded verified superseded".split())
BLEND_SAMPLE_TRANSITIONS = transitions(
    "recorded>verified,superseded verified>superseded superseded>"
)
BLEND_VERDICTS = tuple("pass fail".split())
# A release decision releases the blended lot for its stated
# purpose, quarantines it for a further round or investigation,
# or rejects it. It stands issued until superseded with a
# reason, which returns the run to blended for a fresh decision;
# there is no quiet edit of a release that lost.
BLEND_RELEASE_DECISIONS = tuple("release quarantine reject".split())
BLEND_RELEASE_STATUSES = tuple("issued superseded".split())
BLEND_RELEASE_TRANSITIONS = transitions("issued>superseded superseded>")

# Component proportions must sum to 100 percent within this
# tolerance at activation. The tolerance absorbs two-decimal
# rounding of thirds; it is not room for a missing component.
BLEND_SUM_TOLERANCE_PERCENT = 0.01
# One lot is not a blend. Consolidation still names at least two
# source lots, or it is a rename wearing a recipe's clothes.
BLEND_MIN_COMPONENTS = 2
# House defaults a new recipe starts from, stated per recipe so
# a curator can argue with them: actual component proportions
# within two percentage points of target, homogeneity samples
# whose marker coefficient of variation stays under five
# percent, and at least five verified samples before release.
BLEND_DEFAULT_TOLERANCE_PERCENT = 2.0
BLEND_DEFAULT_MAX_CV_PERCENT = 5.0
BLEND_DEFAULT_MIN_SAMPLES = 5
# A planned run is owed completion inside this window; past it
# the run joins the overdue queue, because component lots were
# reserved against a blending date, not indefinitely.
BLEND_RUN_DUE_DAYS = 14
# A released blend's release runs this long by default; after it
# the lot wants fresh homogeneity evidence, not a memory.
BLEND_RELEASE_VALIDITY_DAYS = 180
# Verified samples older than this are stale for quality
# grading: last season's uniformity does not release this
# season's run.
BLEND_SAMPLE_STALE_DAYS = 90


__all__ = [
    "AUDIT_BLOCKING_SEVERITIES",
    "AUDIT_DUE_WARNING_DAYS",
    "AUDIT_FINDING_SEVERITIES",
    "AUDIT_FINDING_STALE_DAYS",
    "AUDIT_FINDING_STATUSES",
    "AUDIT_FINDING_TRANSITIONS",
    "AUDIT_OUTCOMES",
    "AUDIT_REPEAT_AREA_MIN_AUDITS",
    "AUDIT_SCOPE_AREAS",
    "AUDIT_SEVERITY_RANK",
    "AUDIT_STATUSES",
    "AUDIT_TRANSITIONS",
    "AUDIT_TYPES",
    "AUDIT_UNVERIFIED_FINDING_STATUSES",
    "BASE_MOISTURE_CEILING",
    "BLEND_COMPONENT_ROLES",
    "BLEND_COMPONENT_STATUSES",
    "BLEND_COMPONENT_TRANSITIONS",
    "BLEND_DEFAULT_MAX_CV_PERCENT",
    "BLEND_DEFAULT_MIN_SAMPLES",
    "BLEND_DEFAULT_TOLERANCE_PERCENT",
    "BLEND_DRAW_STATUSES",
    "BLEND_DRAW_TRANSITIONS",
    "BLEND_KINDS",
    "BLEND_MIN_COMPONENTS",
    "BLEND_PURPOSES",
    "BLEND_RECIPE_STATUSES",
    "BLEND_RECIPE_TRANSITIONS",
    "BLEND_RELEASE_DECISIONS",
    "BLEND_RELEASE_STATUSES",
    "BLEND_RELEASE_TRANSITIONS",
    "BLEND_RELEASE_VALIDITY_DAYS",
    "BLEND_RUN_DUE_DAYS",
    "BLEND_RUN_OPEN_STATUSES",
    "BLEND_RUN_STATUSES",
    "BLEND_RUN_TRANSITIONS",
    "BLEND_SAMPLE_POINTS",
    "BLEND_SAMPLE_STALE_DAYS",
    "BLEND_SAMPLE_STATUSES",
    "BLEND_SAMPLE_TRANSITIONS",
    "BLEND_SUM_TOLERANCE_PERCENT",
    "BLEND_USABLE_LOT_STATUSES",
    "BLEND_VERDICTS",
    "BUDGET_CATEGORIES",
    "BURN_VARIANCE_POINTS",
    "CALIBRATION_RESULTS",
    "CATALOGUE_AUDIENCES",
    "CATALOGUE_AVAILABILITY_BANDS",
    "CATALOGUE_DECISIONS",
    "CATALOGUE_EDITION_STATUSES",
    "CATALOGUE_EDITION_TRANSITIONS",
    "CATALOGUE_LICENCES",
    "CATALOGUE_RELEASE_CHANNELS",
    "CATALOGUE_RELEASE_FORMATS",
    "CATALOGUE_STALE_DAYS",
    "CENSUS_METHODS",
    "CERT_APPEAL_OPEN_STATUSES",
    "CERT_APPEAL_REVIEW_DAYS",
    "CERT_APPEAL_STATUSES",
    "CERT_APPEAL_TRANSITIONS",
    "CERT_APPEAL_WINDOW_DAYS",
    "CERT_APPLICATION_OPEN_STATUSES",
    "CERT_APPLICATION_STATUSES",
    "CERT_APPLICATION_TRANSITIONS",
    "CERT_CERTIFICATE_VALIDITY_DAYS",
    "CERT_CROP_GROUPS",
    "CERT_DECISION_DUE_DAYS",
    "CERT_DECISION_KINDS",
    "CERT_DECISION_STATUSES",
    "CERT_DECISION_TRANSITIONS",
    "CERT_DEFAULT_STANDARDS",
    "CERT_EVIDENCE_STALE_DAYS",
    "CERT_EVIDENCE_STATUSES",
    "CERT_EVIDENCE_TRANSITIONS",
    "CERT_FAVOURABLE_DECISIONS",
    "CERT_INSPECTION_KINDS",
    "CERT_LABEL_COLOURS",
    "CERT_LABEL_KINDS",
    "CERT_LABEL_STATUSES",
    "CERT_LABEL_TRANSITIONS",
    "CERT_SCHEME_STATUSES",
    "CERT_SCHEME_TRANSITIONS",
    "CERT_SEED_CLASSES",
    "CERT_SEED_CLASS_RANK",
    "CERT_VERDICTS",
    "CHEMICAL_BATCH_STATUSES",
    "CHEMICAL_BATCH_TRANSITIONS",
    "CHEMICAL_EXPIRY_WARNING_DAYS",
    "CHEMICAL_HAZARD_CLASSES",
    "CHEMICAL_HAZARD_RANK",
    "CHEMICAL_OPENED_STALE_DAYS",
    "CHEMICAL_PRODUCT_STATUSES",
    "CHEMICAL_PRODUCT_TRANSITIONS",
    "CHEMICAL_REQUIRED_ZONE",
    "CHEMICAL_STORAGE_ZONES",
    "CHEMICAL_UNITS",
    "CHEMICAL_USABLE_BATCH_STATUSES",
    "COMMITMENT_STATUSES",
    "COMMUNITY_BANK_STATUSES",
    "COMPETENCIES",
    "COMPETENCY_LEVELS",
    "COMPETENCY_STATUSES",
    "COMPLIANCE_STANDARDS",
    "CROSSING_EVENT_KINDS",
    "CROSSING_FLOWERING_ENDING_DAYS",
    "CROSSING_ISOLATION_METHODS",
    "CROSSING_LOW_SEED_SET_PERCENT",
    "CROSSING_PARENT_ROLES",
    "CROSSING_STALE_EVENT_DAYS",
    "CROSSING_STATUSES",
    "CROSSING_TRANSITIONS",
    "CRYO_EVENT_KINDS",
    "CRYO_MATERIAL_TYPES",
    "CRYO_UNIT_STATUSES",
    "DESTRUCTION_ATTACHABLE_STATUSES",
    "DESTRUCTION_DESTROYED_STATUSES",
    "DESTRUCTION_METHODS",
    "DESTRUCTION_ORDER_STATUSES",
    "DESTRUCTION_ORDER_TRANSITIONS",
    "DESTRUCTION_REASONS",
    "DESTRUCTION_TERMINAL_STATUSES",
    "DETERMINATION_CONFIDENCES",
    "DETERMINATION_STALE_YEARS",
    "DISPOSAL_APPROVAL_STALE_DAYS",
    "DISPOSAL_CERTIFICATE_STALE_DAYS",
    "DISPOSAL_EXECUTION_WARNING_DAYS",
    "DOCUMENT_AREAS",
    "DOCUMENT_LIVE_STATUSES",
    "DOCUMENT_REVIEW_WARNING_DAYS",
    "DOCUMENT_STATUSES",
    "DOCUMENT_TRAINING_STALE_DAYS",
    "DOCUMENT_TRANSITIONS",
    "DOCUMENT_TYPES",
    "DRYING_ACTIVE_STATUSES",
    "DRYING_EQUILIBRATION_TOLERANCE",
    "DRYING_METHODS",
    "DRYING_MIN_READINGS",
    "DRYING_READING_STALE_DAYS",
    "DRYING_STALE_DAYS",
    "DRYING_STATUSES",
    "DRYING_TARGET_MOISTURE",
    "DRYING_TRANSITIONS",
    "ENERGY_BATTERY_LIFE_DAYS",
    "ENERGY_BATTERY_WARNING_DAYS",
    "ENERGY_EVENT_KINDS",
    "ENERGY_EVENT_STATUSES",
    "ENERGY_EVENT_TRANSITIONS",
    "ENERGY_FUEL_TYPES",
    "ENERGY_KIND_RANK",
    "ENERGY_LIVE_SOURCE_STATUSES",
    "ENERGY_LOAD_WARNING_PERCENT",
    "ENERGY_OUTAGE_CAUSES",
    "ENERGY_OUTAGE_STALE_DAYS",
    "ENERGY_SERVED_ZONES",
    "ENERGY_SOURCE_KINDS",
    "ENERGY_SOURCE_STATUSES",
    "ENERGY_SOURCE_TRANSITIONS",
    "ENERGY_TEST_INTERVAL_DAYS",
    "ENERGY_TEST_MIN_LOAD_PERCENT",
    "ENERGY_TEST_MIN_MINUTES",
    "ENERGY_TEST_RESULTS",
    "ENERGY_TEST_WARNING_DAYS",
    "ENERGY_ZONE_RANK",
    "EQUIPMENT_KINDS",
    "EQUIPMENT_STATUSES",
    "EXPENDITURE_STALE_DAYS",
    "EXPENDITURE_STATUSES",
    "FEDERATION_APPLY_STALE_DAYS",
    "FEDERATION_NODE_STATUSES",
    "FEDERATION_NODE_TRANSITIONS",
    "FEDERATION_SCOPES",
    "FEDERATION_SCOPE_ENTITIES",
    "FEDERATION_STALE_DAYS",
    "FEDERATION_TRUST_LEVELS",
    "FEEDBACK_CONDITIONS",
    "FEEDBACK_OUTCOMES",
    "FEEDBACK_STAGES",
    "FLEET_DRIVER_STATUSES",
    "FLEET_DRIVER_TRANSITIONS",
    "FLEET_FUEL_ANOMALY_PERCENT",
    "FLEET_FUEL_TYPES",
    "FLEET_INSPECTION_KINDS",
    "FLEET_INSPECTION_RESULTS",
    "FLEET_INSPECTION_WARNING_DAYS",
    "FLEET_JOB_KINDS",
    "FLEET_JOB_PRIORITIES",
    "FLEET_JOB_PRIORITY_RANK",
    "FLEET_JOB_STATUSES",
    "FLEET_JOB_TRANSITIONS",
    "FLEET_LICENCE_CATEGORIES",
    "FLEET_LICENCE_SATISFIES",
    "FLEET_LICENCE_WARNING_DAYS",
    "FLEET_LIVE_DRIVER_STATUSES",
    "FLEET_LIVE_VEHICLE_STATUSES",
    "FLEET_MAX_CONSECUTIVE_DRIVING_DAYS",
    "FLEET_MAX_DRIVING_HOURS_PER_DAY",
    "FLEET_OPEN_JOB_STATUSES",
    "FLEET_OPEN_TRIP_STATUSES",
    "FLEET_REQUIRED_LICENCE",
    "FLEET_SERVICE_WARNING_DAYS",
    "FLEET_SERVICE_WARNING_KM",
    "FLEET_TRIP_PURPOSES",
    "FLEET_TRIP_STATUSES",
    "FLEET_TRIP_TRANSITIONS",
    "FLEET_VEHICLE_KINDS",
    "FLEET_VEHICLE_STATUSES",
    "FLEET_VEHICLE_TRANSITIONS",
    "FULFILMENT_BACKORDER_STATUSES",
    "FULFILMENT_BACKORDER_TRANSITIONS",
    "FULFILMENT_EXPIRY_WARNING_DAYS",
    "FULFILMENT_OPEN_BACKORDER_STATUSES",
    "FULFILMENT_PRIORITIES",
    "FULFILMENT_RESERVATION_DEFAULT_DAYS",
    "FULFILMENT_RESERVATION_STATUSES",
    "FULFILMENT_RESERVATION_TRANSITIONS",
    "FULFILMENT_STALE_DAYS",
    "GLASSHOUSE_BOOKING_PURPOSES",
    "GLASSHOUSE_BOOKING_STATUSES",
    "GLASSHOUSE_BOOKING_TRANSITIONS",
    "GLASSHOUSE_BOOKING_WARNING_DAYS",
    "GLASSHOUSE_CAPACITY_STATUSES",
    "GLASSHOUSE_CLIMATE_ZONES",
    "GLASSHOUSE_COMPARTMENT_STATUSES",
    "GLASSHOUSE_COMPARTMENT_TRANSITIONS",
    "GLASSHOUSE_CROWDED_PERCENT",
    "GLASSHOUSE_OPEN_BOOKING_STATUSES",
    "GLASSHOUSE_OVERDUE_GRACE_DAYS",
    "GRANT_CURRENCIES",
    "GRANT_EXPIRY_WARNING_DAYS",
    "GRANT_REPORT_KINDS",
    "GRANT_REPORT_STATUSES",
    "GRANT_STATUSES",
    "GRANT_TRANSITIONS",
    "GROWER_CONTRACT_STATUSES",
    "GROWER_CONTRACT_TRANSITIONS",
    "GROWER_PAYMENT_TERMS",
    "GROWER_TYPES",
    "GROWOUT_CLOSED_STATUSES",
    "GROWOUT_GERMINATION_FLOOR",
    "GROWOUT_HARVEST_WARNING_DAYS",
    "GROWOUT_MIN_MULTIPLICATION",
    "GROWOUT_OPEN_STATUSES",
    "GROWOUT_RETURN_GRACE_DAYS",
    "GROWOUT_STATUSES",
    "GROWOUT_TRANSITIONS",
    "IMAGING_CV_FLAG_PERCENT",
    "IMAGING_DAMAGE_CEILING_PERCENT",
    "IMAGING_MEASURABLE_STATUSES",
    "IMAGING_OPEN_STATUSES",
    "IMAGING_PURPOSES",
    "IMAGING_REQUIRED_TRAITS",
    "IMAGING_SMALL_SAMPLE_SEEDS",
    "IMAGING_STALE_DAYS",
    "IMAGING_STATUSES",
    "IMAGING_TRAITS",
    "IMAGING_TRAIT_RANGES",
    "IMAGING_TRAIT_UNITS",
    "IMAGING_TRANSITIONS",
    "INTERCHANGE_DIRECTIONS",
    "INTERCHANGE_ISSUE_ORIGINS",
    "INTERCHANGE_ISSUE_SEVERITIES",
    "INTERCHANGE_ISSUE_STALE_DAYS",
    "INTERCHANGE_ISSUE_STATUSES",
    "INTERCHANGE_PACKAGE_STATUSES",
    "INTERCHANGE_PACKAGE_TRANSITIONS",
    "INTERCHANGE_RECOMMENDED_FIELDS",
    "INTERCHANGE_RECORD_STATUSES",
    "INTERCHANGE_REQUIRED_FIELDS",
    "INTERCHANGE_SCORED_FIELDS",
    "INTERCHANGE_STALE_DAYS",
    "INTERCHANGE_STANDARDS",
    "INTERCHANGE_VERDICT_STALE_DAYS",
    "INVITRO_ACCLIMATISATION_STATUSES",
    "INVITRO_ACCLIMATISATION_TRANSITIONS",
    "INVITRO_EXPLANTS",
    "INVITRO_LINE_STATUSES",
    "INVITRO_LINE_TRANSITIONS",
    "INVITRO_MEDIA",
    "INVITRO_SUBCULTURE_OVERDUE_DAYS",
    "IRRIGATION_LEAK_SEVERITIES",
    "IRRIGATION_LEAK_SEVERITY_RANK",
    "IRRIGATION_LEAK_STALE_DAYS",
    "IRRIGATION_LEAK_STATUSES",
    "IRRIGATION_LEAK_TRANSITIONS",
    "IRRIGATION_LIVE_ZONE_STATUSES",
    "IRRIGATION_METHODS",
    "IRRIGATION_MOISTURE_METHODS",
    "IRRIGATION_MOISTURE_STALE_DAYS",
    "IRRIGATION_OPEN_LEAK_STATUSES",
    "IRRIGATION_OPEN_RUN_STATUSES",
    "IRRIGATION_OPEN_SCHEDULE_STATUSES",
    "IRRIGATION_RUN_STATUSES",
    "IRRIGATION_RUN_TRANSITIONS",
    "IRRIGATION_SCHEDULE_ENDING_SOON_DAYS",
    "IRRIGATION_SCHEDULE_STATUSES",
    "IRRIGATION_SCHEDULE_TRANSITIONS",
    "IRRIGATION_SITE_KINDS",
    "IRRIGATION_SOURCE_KINDS",
    "IRRIGATION_TANK_LOW_PERCENT",
    "IRRIGATION_TANK_STATUSES",
    "IRRIGATION_TANK_TRANSITIONS",
    "IRRIGATION_ZONE_STATUSES",
    "IRRIGATION_ZONE_TRANSITIONS",
    "LAND_USES",
    "LONGEVITY_CONFIDENCE_LEVELS",
    "LONGEVITY_MAX_MONITORING_YEARS",
    "LONGEVITY_METHODS",
    "LONGEVITY_THRESHOLD_FRACTION",
    "MINIMUM_ACCESSION_SEEDS",
    "MOLECULAR_CALL_MINIMUM_PERCENT",
    "MOLECULAR_MARKER_TYPES",
    "MOLECULAR_PANEL_STATUSES",
    "MOLECULAR_PANEL_TRANSITIONS",
    "MOLECULAR_SAMPLE_STATUSES",
    "MOLECULAR_SAMPLE_TRANSITIONS",
    "MOLECULAR_TISSUES",
    "ORCHARD_AGEING_REVIEW_YEARS",
    "ORCHARD_BANKING_GERMINATION_FLOOR",
    "ORCHARD_BLOCK_STATUSES",
    "ORCHARD_BLOCK_TRANSITIONS",
    "ORCHARD_HARVEST_STATUSES",
    "ORCHARD_HARVEST_TRANSITIONS",
    "ORCHARD_ISOLATION_FLOOR_M",
    "ORCHARD_LOW_OCCUPANCY_PERCENT",
    "ORCHARD_PURPOSES",
    "ORCHARD_TREE_HEALTH_STATUSES",
    "ORCHARD_UNTESTED_HARVEST_DAYS",
    "PACKAGING_CONTAINER_TYPES",
    "PACKAGING_INSPECTION_ACTIONS",
    "PACKAGING_INSPECTION_INTERVAL_DAYS",
    "PACKAGING_LIVE_PACKET_STATUSES",
    "PACKAGING_MAX_SEAL_MOISTURE_PERCENT",
    "PACKAGING_OPEN_STALE_DAYS",
    "PACKAGING_PACKET_STATUSES",
    "PACKAGING_PACKET_TRANSITIONS",
    "PACKAGING_SEALED_PACKET_STATUSES",
    "PACKAGING_SEAL_CONDITIONS",
    "PACKAGING_SEAL_METHODS",
    "PACKAGING_WEIGHT_DRIFT_PERCENT",
    "PEST_CHECK_ACTIONS",
    "PEST_CHECK_INTERVAL_DAYS",
    "PEST_ESCALATION_CATCH",
    "PEST_LURE_WARNING_DAYS",
    "PEST_OPERATOR_REQUIRED_TYPES",
    "PEST_TRAP_STATUSES",
    "PEST_TRAP_TRANSITIONS",
    "PEST_TRAP_TYPES",
    "PEST_TREATMENT_STATUSES",
    "PEST_TREATMENT_TRANSITIONS",
    "PEST_TREATMENT_TYPES",
    "PEST_WATCH_CATCH",
    "POLLINATION_ASSIGNMENT_STATUSES",
    "POLLINATION_ASSIGNMENT_TRANSITIONS",
    "POLLINATION_ENDING_SOON_DAYS",
    "POLLINATION_LOW_SEED_SET_PERCENT",
    "POLLINATION_OPEN_ASSIGNMENT_STATUSES",
    "POLLINATOR_COLONY_STATUSES",
    "POLLINATOR_COLONY_TRANSITIONS",
    "POLLINATOR_LIVE_COLONY_STATUSES",
    "POLLINATOR_SPECIES",
    "POLLINATOR_STRENGTHS",
    "POLLINATOR_STRENGTH_RANK",
    "POLLINATOR_TERMINAL_COLONY_STATUSES",
    "POPULATION_STATUSES",
    "PROCESSING_STATUSES",
    "PROCESSING_STEPS",
    "PROCESSING_TRANSITIONS",
    "PROFILE_SOURCES",
    "RISK_ACTION_STATUSES",
    "RISK_CATEGORIES",
    "RISK_SCOPES",
    "RISK_STATUSES",
    "SAFETY_VERIFICATION_CASE_STATUSES",
    "SAFETY_VERIFICATION_CASE_TRANSITIONS",
    "SAFETY_VERIFICATION_CONDITIONS",
    "SAFETY_VERIFICATION_CRITICAL_DEVIATION_PERCENT",
    "SAFETY_VERIFICATION_MAJOR_DEVIATION_PERCENT",
    "SAFETY_VERIFICATION_METHODS",
    "SAFETY_VERIFICATION_ROUND_STATUSES",
    "SAFETY_VERIFICATION_ROUND_TRANSITIONS",
    "SAFETY_VERIFICATION_SEVERITIES",
    "SAFETY_VERIFICATION_TOLERANCE_PERCENT",
    "SAFETY_VERIFICATION_VERDICTS",
    "SCREENING_ENVIRONMENTS",
    "SCREENING_OVERDUE_GRACE_DAYS",
    "SCREENING_PROTOCOL_STATUSES",
    "SCREENING_REPEATABILITY_CV_CEILING",
    "SCREENING_RUN_STATUSES",
    "SCREENING_RUN_TRANSITIONS",
    "SCREENING_SCALE_DIRECTIONS",
    "SCREENING_SENSITIVE_INDEX",
    "SCREENING_TOLERANT_INDEX",
    "SCREENING_TRAITS",
    "SEED_LOAN_PURPOSES",
    "SEED_LOAN_STATUSES",
    "SEED_TREATMENT_ACTIVE_STATUSES",
    "SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT",
    "SEED_TREATMENT_GERMINATION_REQUIRED_TYPES",
    "SEED_TREATMENT_OBSERVATION_KINDS",
    "SEED_TREATMENT_RELEASE_FLOOR_PERCENT",
    "SEED_TREATMENT_STALE_DAYS",
    "SEED_TREATMENT_STATUSES",
    "SEED_TREATMENT_TERMINAL_STATUSES",
    "SEED_TREATMENT_TRANSITIONS",
    "SEED_TREATMENT_TYPES",
    "SOIL_AMENDMENT_KINDS",
    "SOIL_AMENDMENT_METHODS",
    "SOIL_ANALYTES",
    "SOIL_ANALYTE_BANDS",
    "SOIL_ANALYTE_UNITS",
    "SOIL_BATCH_STATUSES",
    "SOIL_BATCH_TRANSITIONS",
    "SOIL_CORE_ANALYTES",
    "SOIL_CROP_GROUPS",
    "SOIL_DUE_WARNING_DAYS",
    "SOIL_FIELD_STATUSES",
    "SOIL_FIELD_TRANSITIONS",
    "SOIL_IRRIGATION_KINDS",
    "SOIL_LAB_SUITES",
    "SOIL_LIVE_FIELD_STATUSES",
    "SOIL_MICRO_ANALYTES",
    "SOIL_MICRO_BANDS",
    "SOIL_MIN_CORES_RECOMMENDED",
    "SOIL_MOISTURE_CONDITIONS",
    "SOIL_OPEN_PLAN_STATUSES",
    "SOIL_PANEL_STALE_DAYS",
    "SOIL_PANEL_STATUSES",
    "SOIL_PANEL_TRANSITIONS",
    "SOIL_PLAN_STATUSES",
    "SOIL_PLAN_TRANSITIONS",
    "SOIL_SAMPLE_KINDS",
    "SOIL_SAMPLE_STATUSES",
    "SOIL_SAMPLE_TRANSITIONS",
    "SOIL_SCHEDULE_STATUSES",
    "SOIL_SCHEDULE_TRANSITIONS",
    "SOIL_TARGET_ANALYTES",
    "SOIL_TEXTURES",
    "SOIL_TURNAROUND_WARNING_DAYS",
    "SOIL_TYPES",
    "STRESS_TYPES",
    "SUBSTRATE_ALLOCATION_STATUSES",
    "SUBSTRATE_ALLOCATION_TRANSITIONS",
    "SUBSTRATE_BATCH_STATUSES",
    "SUBSTRATE_BATCH_TRANSITIONS",
    "SUBSTRATE_CROP_BANDS",
    "SUBSTRATE_CROP_GROUPS",
    "SUBSTRATE_DESTINATION_KINDS",
    "SUBSTRATE_EXPIRY_WARNING_DAYS",
    "SUBSTRATE_HOLDING_ALLOCATION_STATUSES",
    "SUBSTRATE_INGREDIENT_KINDS",
    "SUBSTRATE_INGREDIENT_LOT_STATUSES",
    "SUBSTRATE_INGREDIENT_LOT_TRANSITIONS",
    "SUBSTRATE_LIVE_BATCH_STATUSES",
    "SUBSTRATE_LOT_LOW_PERCENT",
    "SUBSTRATE_QUALITY_STALE_DAYS",
    "SUBSTRATE_RECIPE_STATUSES",
    "SUBSTRATE_RECIPE_TOTAL_TOLERANCE",
    "SUBSTRATE_RECIPE_TRANSITIONS",
    "SUBSTRATE_STORAGE_KINDS",
    "SUBSTRATE_TREATMENT_METHODS",
    "SUBSTRATE_TREATMENT_STATUSES",
    "SUBSTRATE_TREATMENT_THRESHOLDS",
    "SUBSTRATE_TREATMENT_TRANSITIONS",
    "SYNC_CONFLICT_STATES",
    "SYNC_DIRECTIONS",
    "SYNC_ENTITY_KINDS",
    "SYNC_PACKAGE_STATUSES",
    "SYNC_PACKAGE_TRANSITIONS",
    "SYNC_RESOLUTIONS",
    "SYNONYM_KINDS",
    "TRIAL_PURPOSES",
    "TRIAL_STATUSES",
    "TRIAL_TRANSITIONS",
    "VOUCHER_CONDITIONS",
    "VOUCHER_LOAN_PURPOSES",
    "VOUCHER_LOAN_STATUSES",
    "VOUCHER_STATUSES",
    "VOUCHER_TYPE_STATUSES",
]
