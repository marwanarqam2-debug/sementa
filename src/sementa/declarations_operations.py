"""Operations-era domain vocabularies, split from declarations.py.

Processing through herbarium vouchers: the closed sets the later
operations modules draw from. declarations.py re-exports every name
here, so callers keep one vocabulary home (``declarations.X``) and
the schema/CLI/validation layers cannot drift from each other.
"""

from sementa.declarations import REGENERATION_TRANSITIONS, transitions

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

# Seed processing: cleaning, drying, sorting, treatment, and
# packaging batches between harvest/intake and storage. Drying has a
# moisture target because base storage assumes dry seed; cleaning
# and sorting are judged by purity gain against yield loss.
PROCESSING_STEPS = ("cleaning", "drying", "sorting", "treatment", "packaging")
PROCESSING_STATUSES = ("planned", "in_progress", "completed", "failed")
PROCESSING_TRANSITIONS = transitions(
    "planned>in_progress,failed in_progress>completed,failed completed> failed>"
)
DRYING_TARGET_MOISTURE = 8.0

# Equipment registry and calibration. Processing batches record
# equipment by name; the registry gives that name a status and a
# calibration clock, so a dryer running past its calibration due
# date is visible before its moisture readings are trusted.
EQUIPMENT_KINDS = tuple(
    ("dryer cleaner sorter balance germinator chamber_sensor freezer other").split()
)
EQUIPMENT_STATUSES = ("active", "maintenance", "retired")
CALIBRATION_RESULTS = ("pass", "adjusted", "fail")

# A synonym name pointing at the accepted taxon: homotypic (same type
# specimen), heterotypic (different type, judged same taxon), or a
# misapplied name used in error for this material.
SYNONYM_KINDS = ("homotypic", "heterotypic", "misapplied")

# Risk register vocabularies: hazards a seed bank actually plans
# against, the scope a risk attaches to, and its lifecycle.
RISK_CATEGORIES = tuple(
    (
        "equipment_failure power_loss fire flood pest disease funding staffing "
        "permit_lapse genetic_erosion data_loss supply_chain"
    ).split()
)
RISK_SCOPES = ("collection", "chamber", "accession", "partner_site", "equipment")
RISK_STATUSES = ("open", "mitigating", "monitored", "closed")
RISK_ACTION_STATUSES = ("open", "done", "dropped")

# Origin-environment vocabularies for site profiles. Soil and land
# use are closed so envelope and coverage reports group cleanly;
# free-text detail belongs in profile notes.
SOIL_TYPES = tuple(
    ("clay silt sand loam clay_loam sandy_loam peat chalk volcanic saline unknown").split()
)
LAND_USES = tuple(
    ("cropland grassland forest shrubland wetland desert urban protected fallow " "unknown").split()
)
PROFILE_SOURCES = tuple(
    ("field_observation climate_database soil_survey literature estimated").split()
)

# Operator competencies: assessed skills tied to operations. Level
# order matters -- an assessor may sign off others, a trainee may
# only work supervised, and expired assessments stop counting.
COMPETENCIES = tuple(
    (
        "viability_testing seed_health_testing seed_processing quarantine_inspection "
        "distribution_approval shipment_dispatch chamber_monitoring inventory_audit "
        "regeneration equipment_calibration data_import"
    ).split()
)
COMPETENCY_LEVELS = ("trainee", "competent", "assessor")
COMPETENCY_STATUSES = ("active", "suspended", "revoked")

# Seed longevity modelling. The viability equation (Ellis & Roberts)
# describes orthodox seed death in storage as a normal distribution
# of seed deaths over time: probit viability falls linearly, and
# sigma is the standard deviation of that distribution in years.
# The FAO genebank standard sets the regeneration threshold at 85%
# of initial viability and the monitoring interval at one third of
# the predicted time to reach it.
LONGEVITY_METHODS = ("ellis_roberts", "probit_fit", "comparative", "expert")
LONGEVITY_CONFIDENCE_LEVELS = ("low", "medium", "high")
LONGEVITY_THRESHOLD_FRACTION = 0.85
# No monitoring interval is scheduled beyond this horizon however
# long-lived the lot: chambers, staff, and standards all change
# inside forty years, so the assessment itself must be revisited.
LONGEVITY_MAX_MONITORING_YEARS = 40.0

# Cryopreservation: material that cannot survive drying is held at
# liquid-nitrogen temperature as embryos, shoot tips, dormant buds,
# pollen, callus, or (for intermediate seed) whole seed. Units are
# counted in vials; events consume or count them.
CRYO_MATERIAL_TYPES = ("seed", "embryo", "pollen", "shoot_tip", "callus", "dormant_bud")
CRYO_UNIT_STATUSES = ("stored", "thawed", "discarded", "lost")
CRYO_EVENT_KINDS = ("thaw", "viability_check", "inventory", "transfer")

# Community seed bank links: partner banks borrow seed before
# planting and return seed after harvest, often multiplied.
COMMUNITY_BANK_STATUSES = ("active", "suspended", "closed")
SEED_LOAN_STATUSES = ("outstanding", "returned", "written_off")
SEED_LOAN_PURPOSES = ("planting", "multiplication", "conservation", "education")

# Field trials: one accession, one site, one season, with
# observations for emergence, flowering, pollinator visitation,
# seed set, and yield.
TRIAL_PURPOSES = ("characterization", "evaluation", "regeneration_support")
TRIAL_STATUSES = ("planned", "sown", "growing", "harvested", "failed", "cancelled")
# A trial follows the same grow-out lifecycle as a regeneration
# cycle, so the transition table is shared, not restated.
TRIAL_TRANSITIONS = REGENERATION_TRANSITIONS

# Genebank standards compliance (FAO operationalisation): the
# checks each active accession is judged against, the base-storage
# moisture ceiling, and the minimum live seed quantity.
COMPLIANCE_STANDARDS = tuple(
    (
        "base_storage cryo_backup seed_moisture viability safety_duplication "
        "minimum_quantity documentation regeneration_population"
    ).split()
)
BASE_MOISTURE_CEILING = 8.0
MINIMUM_ACCESSION_SEEDS = 1500

# Distribution feedback: recipient reports in stages after
# shipment -- arrival condition, growing performance, final use.
FEEDBACK_STAGES = ("arrival", "growing", "final")
FEEDBACK_CONDITIONS = ("good", "damaged", "poor", "not_received")
FEEDBACK_OUTCOMES = tuple(
    ("not_yet_used research breeding conservation education commercial failed").split()
)

# Herbarium vouchers: the pressed specimens that anchor an
# accession's identity. Type status follows the nomenclatural code;
# a voucher on loan is physically absent, so loan state and voucher
# status move together and neither is edited independently.
VOUCHER_STATUSES = ("unmounted", "mounted", "on_loan", "damaged", "lost", "deaccessioned")
VOUCHER_TYPE_STATUSES = tuple("none holotype isotype paratype lectotype neotype topotype".split())
DETERMINATION_CONFIDENCES = ("certain", "probable", "possible")
VOUCHER_LOAN_STATUSES = ("out", "returned", "lost")
VOUCHER_LOAN_PURPOSES = ("identification", "research", "exhibition", "imaging", "exchange")
VOUCHER_CONDITIONS = ("good", "damaged", "poor", "lost")
# A determination older than this is stale evidence: taxonomy moves,
# and a sheet named decades ago may no longer carry the accepted name.
DETERMINATION_STALE_YEARS = 25


# Population monitoring: wild populations behind accessions,
# revisited on a census interval and sampled for allele
# frequencies so decline and drift are measured, not assumed.
POPULATION_STATUSES = ("active", "paused", "ended")
CENSUS_METHODS = ("full_count", "transect", "quadrat", "estimate")


# Climate adaptation screening: protocols impose one stress at a
# stated intensity; runs score an accession against a paired
# control. The tolerance index reads 100 at parity with the
# control on either scale direction, so the bands and the
# repeatability ceiling are stated once, here.
STRESS_TYPES = ("drought", "heat", "salinity", "flooding", "frost", "nutrient")
SCREENING_SCALE_DIRECTIONS = ("higher_is_better", "lower_is_better")
SCREENING_PROTOCOL_STATUSES = ("active", "retired")
SCREENING_RUN_STATUSES = ("planned", "running", "scored", "failed", "cancelled")
SCREENING_RUN_TRANSITIONS = transitions(
    "planned>running,cancelled running>scored,failed,cancelled scored> failed> " "cancelled>"
)
SCREENING_ENVIRONMENTS = ("growth_chamber", "greenhouse", "field", "laboratory")
SCREENING_TRAITS = tuple(
    (
        "survival biomass height leaf_damage chlorophyll germination yield root_length "
        "wilting flowering_delay"
    ).split()
)
# Index at or above this reads "tolerant"; below the sensitive
# line the accession bore the stress worse than its control.
SCREENING_TOLERANT_INDEX = 110.0
SCREENING_SENSITIVE_INDEX = 90.0
# Repeat screenings whose indices vary by more than this percent
# of their mean have not characterised the accession yet.
SCREENING_REPEATABILITY_CV_CEILING = 15.0
# Days past a protocol's expected duration before a running run
# counts as overdue rather than merely slow.
SCREENING_OVERDUE_GRACE_DAYS = 7


# Grants and budgets: a funder award divided into category lines.
# Money is integer USD cents everywhere, so the currency vocabulary
# is closed at USD -- a foreign award is converted before entry.
GRANT_STATUSES = ("proposed", "active", "closed", "terminated")
GRANT_TRANSITIONS = transitions(
    "proposed>active,terminated active>closed,terminated closed> terminated>"
)
GRANT_CURRENCIES = ("USD",)
GRANT_REPORT_KINDS = ("interim", "final", "financial", "technical")
GRANT_REPORT_STATUSES = ("pending", "submitted", "waived")
BUDGET_CATEGORIES = tuple("staff fieldwork equipment consumables travel overhead other".split())
EXPENDITURE_STATUSES = ("pending", "approved", "rejected")
COMMITMENT_STATUSES = ("open", "settled", "cancelled")
# Burn-rate pace band, in percentage points of spend vs elapsed
# period; expiry warning horizon; approval-queue staleness.
BURN_VARIANCE_POINTS = 10.0
GRANT_EXPIRY_WARNING_DAYS = 90
EXPENDITURE_STALE_DAYS = 30


# Multi-site federation: partner genebank nodes exchanging sync
# packages. Trust gates conflict waivers (provisional nodes get
# every clash looked at); scope gates which entity kinds a package
# may carry at all. Package lifecycle is direction-aware in the
# domain (outbound is acknowledged, inbound is applied); the table
# states the union of legal moves.
FEDERATION_NODE_STATUSES = ("invited", "active", "suspended", "retired")
FEDERATION_NODE_TRANSITIONS = transitions(
    "invited>active,retired active>suspended,retired suspended>active,retired " "retired>"
)
FEDERATION_TRUST_LEVELS = ("provisional", "standard", "full")
SYNC_ENTITY_KINDS = tuple(
    ("accessions taxa seed_lots viability_tests vouchers characterization").split()
)
FEDERATION_SCOPES = ("passport", "inventory", "identity", "full_collection")
FEDERATION_SCOPE_ENTITIES: dict[str, tuple[str, ...]] = {
    "passport": ("accessions", "taxa"),
    "inventory": ("accessions", "seed_lots", "viability_tests"),
    "identity": ("taxa", "vouchers", "characterization"),
    "full_collection": SYNC_ENTITY_KINDS,
}
SYNC_DIRECTIONS = ("outbound", "inbound")
SYNC_PACKAGE_STATUSES = tuple("prepared sent acknowledged applied rejected failed".split())
SYNC_PACKAGE_TRANSITIONS = transitions(
    "prepared>sent,applied,rejected,failed sent>acknowledged,rejected,failed "
    "acknowledged> applied> rejected> failed>"
)
SYNC_CONFLICT_STATES = ("unresolved", "resolved", "waived")
SYNC_RESOLUTIONS = ("keep_local", "accept_remote", "merge_manual")
# An active node silent longer than this is stale; an inbound
# package waiting longer than this to be applied is a blockage.
FEDERATION_STALE_DAYS = 30
FEDERATION_APPLY_STALE_DAYS = 14


# Public catalogue publishing: curated editions of the collection for
# a named audience under a named licence. Audience drives privacy --
# public editions show availability bands, never exact counts -- and
# licence pairing is enforced both ways (internal material cannot
# carry a reuse licence, public material cannot hide behind
# internal_only). A published edition is immutable; the only moves
# out of published are supersession by a successor edition and
# withdrawal with a reason.
CATALOGUE_AUDIENCES = ("public", "researchers", "internal")
CATALOGUE_LICENCES = tuple(
    ("CC0_1.0 CC_BY_4.0 CC_BY_NC_4.0 all_rights_reserved internal_only").split()
)
CATALOGUE_EDITION_STATUSES = tuple("draft in_review published withdrawn superseded".split())
CATALOGUE_EDITION_TRANSITIONS = transitions(
    "draft>in_review,withdrawn in_review>draft,published,withdrawn "
    "published>superseded,withdrawn withdrawn> superseded>"
)
CATALOGUE_DECISIONS = ("included", "excluded")
# Availability bands for public rendering, least to most stock; the
# ceilings live in catalogue.py beside the banding function.
CATALOGUE_AVAILABILITY_BANDS = ("none", "very_low", "low", "moderate", "plentiful")
CATALOGUE_RELEASE_FORMATS = ("csv", "html", "text")
CATALOGUE_RELEASE_CHANNELS = ("web", "email", "print", "partner", "archive")
# A published edition older than this is stale even if nothing in it
# has visibly broken: its snapshot no longer describes the vault.
CATALOGUE_STALE_DAYS = 365


# Molecular characterization: marker panels fingerprint accessions so
# duplicates, mislabelling, and diversity loss are visible in DNA
# rather than guessed from morphology. A panel is a named locus set
# for one marker technology; samples move tissue -> extract ->
# genotype, and a sample only counts as genotyped when calls cover
# at least MOLECULAR_CALL_MINIMUM_PERCENT of the panel loci, so a
# mostly-empty plate cannot masquerade as a fingerprint.
MOLECULAR_MARKER_TYPES = ("ssr", "snp", "dart", "isozyme", "rflp", "sequencing")
MOLECULAR_PANEL_STATUSES = ("draft", "active", "retired")
MOLECULAR_PANEL_TRANSITIONS = transitions("draft>active,retired active>retired retired>")
MOLECULAR_TISSUES = ("leaf", "seed", "seedling", "root", "embryo", "pollen")
MOLECULAR_SAMPLE_STATUSES = tuple("collected extracted genotyped failed discarded".split())
MOLECULAR_SAMPLE_TRANSITIONS = transitions(
    "collected>extracted,failed,discarded extracted>genotyped,failed,discarded "
    "genotyped> failed>discarded discarded>"
)
MOLECULAR_CALL_MINIMUM_PERCENT = 80.0


# In-vitro culture: recalcitrant and intermediate material that
# cannot be dried into a vault is kept alive as sterile culture
# lines. A line moves explant -> multiplication -> rooting ->
# acclimatisation -> established plants, or dies honestly as
# contaminated or discarded with the reason kept. Subculture is
# the heartbeat: a line not transferred within its interval plus
# INVITRO_SUBCULTURE_OVERDUE_DAYS is overdue and losing vigour.
INVITRO_EXPLANTS = tuple("shoot_tip nodal_segment leaf_disc embryo meristem callus seed".split())
INVITRO_MEDIA = ("ms", "half_ms", "woody_plant", "b5", "n6", "custom")
INVITRO_LINE_STATUSES = tuple(
    ("initiated multiplying rooting acclimatising established contaminated discarded").split()
)
INVITRO_LINE_TRANSITIONS = transitions(
    "initiated>multiplying,contaminated,discarded "
    "multiplying>rooting,contaminated,discarded "
    "rooting>acclimatising,multiplying,contaminated,discarded "
    "acclimatising>established,discarded established> contaminated>discarded "
    "discarded>"
)
INVITRO_ACCLIMATISATION_STATUSES = ("in_progress", "completed", "failed")
INVITRO_ACCLIMATISATION_TRANSITIONS = transitions("in_progress>completed,failed completed> failed>")
INVITRO_SUBCULTURE_OVERDUE_DAYS = 14

# Seed orchards and field genebank blocks: long-lived plantings whose
# crop is seed (or whose trees are themselves the conserved material).
# A block is planned on paper, planted tree by tree, comes into
# bearing, and eventually is retired (standing, no longer harvested)
# or removed (grubbed up, ground released). Planned blocks may be
# abandoned straight to removed; a planted block that fails before
# bearing retires without ever cropping. Nothing moves backwards:
# a retired block that is wanted again is a new block, so the history
# of the old stand is never rewritten.
ORCHARD_PURPOSES = tuple("seed_production field_genebank breeding conservation research".split())
ORCHARD_BLOCK_STATUSES = ("planned", "planted", "bearing", "retired", "removed")
ORCHARD_BLOCK_TRANSITIONS = transitions(
    "planned>planted,removed planted>bearing,retired,removed bearing>retired,removed "
    "retired>removed removed>"
)
# Standing-tree health at last inspection. Dead and missing trees
# still occupy their position until formally removed, because the
# gap in the row is exactly what a replanting decision needs to see.
ORCHARD_TREE_HEALTH_STATUSES = ("healthy", "stressed", "diseased", "dead", "missing")
# One season's crop from one block: recorded at picking, tested for
# germination, then banked as a named lot or rejected with a reason.
ORCHARD_HARVEST_STATUSES = ("recorded", "tested", "banked", "rejected")
ORCHARD_HARVEST_TRANSITIONS = transitions(
    "recorded>tested,rejected tested>banked,rejected banked> rejected>"
)
# A harvest banks only at or above this germination percentage, the
# same floor distribution applies to lots; the schema CHECK mirrors
# the number, so change both together.
ORCHARD_BANKING_GERMINATION_FLOOR = 85.0
# Isolation distance (metres to the nearest compatible pollen source)
# below which a bearing block's seed is treated as contamination-
# prone in audits. A flag, not a creation refusal: temporal
# isolation or a shelter belt may compensate, but the shortfall must
# be visible rather than assumed away.
ORCHARD_ISOLATION_FLOOR_M = 200.0
# Bearing/planted occupancy under this share of positions is a
# thinning stand: gaps cost pollination and invite rogue seedlings.
ORCHARD_LOW_OCCUPANCY_PERCENT = 50.0
# Age from planting year at which a standing block is due a
# retirement review, whatever its current yield.
ORCHARD_AGEING_REVIEW_YEARS = 30
# A recorded harvest still untested after this many days is seed
# losing viability in a sack instead of a decision being made.
ORCHARD_UNTESTED_HARVEST_DAYS = 90

# Passport-data interchange: MCPD-shaped packages exchanged with
# partner genebanks, judged on data quality rather than moved as
# payload. Federation sync carries collection state between trusted
# nodes and transfer export renders files; interchange is the audit
# trail for a declared set of passport records -- what standard it
# claims, how complete each record is against the MCPD core, what
# validation found, and whether the package was fit to send or accept.
# The lifecycle is direction-aware in the domain (outbound packages
# are sent, inbound packages are received; the verdict that follows
# is the partner's for outbound and ours for inbound), so the table
# states the union of legal moves and interchange.py gates the
# direction-specific ones.
INTERCHANGE_DIRECTIONS = ("inbound", "outbound")
INTERCHANGE_STANDARDS = ("MCPD_v2_1", "Genesys", "EURISCO", "DarwinCore")
INTERCHANGE_PACKAGE_STATUSES = tuple(
    ("draft validated sent received accepted rejected archived").split()
)
INTERCHANGE_PACKAGE_TRANSITIONS = transitions(
    "draft>validated,archived validated>draft,sent,received,archived "
    "sent>accepted,rejected received>accepted,rejected accepted>archived "
    "rejected>archived archived>"
)
# "unchecked" is the pre-validation state of a freshly loaded record;
# validation replaces it with one of the three verdicts.
INTERCHANGE_RECORD_STATUSES = ("unchecked", "valid", "warning", "error")
INTERCHANGE_ISSUE_SEVERITIES = ("error", "warning", "info")
INTERCHANGE_ISSUE_STATUSES = ("open", "resolved", "waived")
# Auto issues are regenerated by every validation run; manual issues
# are a curator's own finding and survive re-validation untouched.
INTERCHANGE_ISSUE_ORIGINS = ("auto", "manual")
# The MCPD core a passport record is scored against. Required fields
# missing or malformed are errors; the recommended field missing is
# a warning. Completeness is the share of scored fields present and
# free of error findings, so the two tuples together are the score's
# denominator and must change only with the scoring rule.
INTERCHANGE_REQUIRED_FIELDS = tuple(
    (
        "institute_code accession_number taxon_name country_of_origin biological_status "
        "acquisition_date"
    ).split()
)
INTERCHANGE_RECOMMENDED_FIELDS = ("collecting_number",)
INTERCHANGE_SCORED_FIELDS = INTERCHANGE_REQUIRED_FIELDS + INTERCHANGE_RECOMMENDED_FIELDS
# A validated package not dispatched (or not taken in) within this
# many days is drifting; a sent/received package awaiting its verdict
# longer than the verdict window needs a chase; an open issue older
# than the issue window has outlived the exchange it belongs to.
INTERCHANGE_STALE_DAYS = 14
INTERCHANGE_VERDICT_STALE_DAYS = 30
INTERCHANGE_ISSUE_STALE_DAYS = 30

# Controlled crossing / pollination planning for regeneration: a block
# is one isolated crossing unit (cage, bags, distance plot, or hand
# pollination) whose parents are named lines, not anonymous stand
# plants. Isolation is a state the block enters before any pollen
# moves, so planned -> isolated -> pollinating is never skipped;
# harvested seed closes the block, and cancellation is the only exit
# before harvest, always with a reason on record.
CROSSING_ISOLATION_METHODS = ("cage", "bagging", "distance", "hand")
CROSSING_STATUSES = tuple("planned isolated pollinating harvested closed cancelled".split())
CROSSING_TRANSITIONS = transitions(
    "planned>isolated,cancelled isolated>pollinating,cancelled "
    "pollinating>harvested,cancelled harvested>closed closed> cancelled>"
)
# A parent line may supply pollen, receive it, or do both (the usual
# case in a polycross cage, and the only case in a controlled self).
CROSSING_PARENT_ROLES = ("mother", "father", "both")
# Bench events in the order a season produces them. Seed set is its
# own follow-up kind, counted on the mother after pollination, so a
# pollination record never carries a result nobody could know yet.
CROSSING_EVENT_KINDS = tuple(
    ("emasculation bagging pollination unbagging seed_set inspection").split()
)
# A pollinating block with no recorded event for this long has either
# finished flowering unrecorded or been forgotten; both need a visit.
CROSSING_STALE_EVENT_DAYS = 14
# An isolated block whose last parent stops flowering within this
# window must start pollinating now or lose the season.
CROSSING_FLOWERING_ENDING_DAYS = 7
# Seed set below this share of assessed flowers is flagged: the cross
# may still be worth harvesting, but the combination is not working.
CROSSING_LOW_SEED_SET_PERCENT = 20.0

# Safety-duplication verification: black-box rounds against deposits
# already held at partner sites. A round samples deposits oldest-
# unverified first, the verifier records what is actually on the
# shelf, and any shortfall beyond SAFETY_VERIFICATION_TOLERANCE_PERCENT
# of the expected count -- or any condition worse than intact --
# opens a discrepancy case automatically. Critical cases (a missing
# packet, or a count collapsed past the critical band) block round
# completion until resolved or written off with a reason; minor and
# major cases may outlive the round as follow-up work, because the
# round's job is to surface them, not to wait for every recount.
SAFETY_VERIFICATION_ROUND_STATUSES = tuple(
    ("planned dispatched in_progress completed cancelled").split()
)
SAFETY_VERIFICATION_ROUND_TRANSITIONS = transitions(
    "planned>dispatched,cancelled dispatched>in_progress,cancelled "
    "in_progress>completed,cancelled completed> cancelled>"
)
# Visual rounds inspect seals and labels without opening packets;
# count rounds open and tally; germination rounds draw a test sample
# from the packet; mixed rounds combine seal inspection with counts
# on a subset, recorded item by item in the observation notes.
SAFETY_VERIFICATION_METHODS = ("visual", "germination", "count", "mixed")
SAFETY_VERIFICATION_CONDITIONS = ("intact", "damaged", "missing", "mouldy")
SAFETY_VERIFICATION_VERDICTS = ("pending", "confirmed", "discrepancy")
SAFETY_VERIFICATION_SEVERITIES = ("minor", "major", "critical")
SAFETY_VERIFICATION_CASE_STATUSES = tuple("open investigating resolved written_off".split())
SAFETY_VERIFICATION_CASE_TRANSITIONS = transitions(
    "open>investigating,resolved,written_off investigating>resolved,written_off "
    "resolved> written_off>"
)
# Observed counts within this share of expected confirm the deposit;
# exactly at the boundary still confirms, beyond it a case opens.
SAFETY_VERIFICATION_TOLERANCE_PERCENT = 5.0
# Deviation bands for count-driven severity. Condition can raise the
# band (mouldy is at least major, missing is always critical) but a
# tidy packet never lowers a count collapse back to minor.
SAFETY_VERIFICATION_MAJOR_DEVIATION_PERCENT = 10.0
SAFETY_VERIFICATION_CRITICAL_DEVIATION_PERCENT = 25.0

# Distribution fulfilment depth: what happens when an order line
# cannot be filled from orderable stock today, and how seed that
# does exist is held for one requester against every other claim.
# A backorder is the unfilled remainder of one request line (one
# accession on one request); partial fills accumulate against it
# until it is filled, cancelled with a reason, or expires past its
# needed-by date in a sweep. A stock reservation is a time-boxed
# hold on one lot for one request: held seed is spoken for, so
# later reservations and backorder fills may only draw on what the
# holds leave free. Holds end by release, by consumption when the
# request ships, or by expiry in the same sweep that expires
# backorders -- never by quietly lingering past their date.
FULFILMENT_BACKORDER_STATUSES = tuple("waiting partially_filled filled cancelled expired".split())
FULFILMENT_BACKORDER_TRANSITIONS = transitions(
    "waiting>partially_filled,filled,cancelled,expired "
    "partially_filled>filled,cancelled,expired filled> cancelled> expired>"
)
# The two statuses that still owe a requester seed; queue, ageing,
# and demand reports all read this one definition of "open".
FULFILMENT_OPEN_BACKORDER_STATUSES = ("waiting", "partially_filled")
FULFILMENT_RESERVATION_STATUSES = ("held", "released", "consumed", "expired")
FULFILMENT_RESERVATION_TRANSITIONS = transitions(
    "held>released,consumed,expired released> consumed> expired>"
)
# Priority is the escalation label staff attach when a planting
# season, a treaty obligation, or a partner's trial window makes
# one wait costlier than another. Queue order itself is needed-by
# date then age (see fulfilment_reports.backorder_queue); priority
# colours reports and quality grading rather than jumping the line
# silently, so two curators reading the queue see the same order.
FULFILMENT_PRIORITIES = ("low", "normal", "high", "critical")
# A hold placed without an explicit expiry lasts this long: long
# enough for MTA paperwork and payment to settle, short enough
# that forgotten holds return seed to the pool within a season.
FULFILMENT_RESERVATION_DEFAULT_DAYS = 30
# Holds expiring inside this window are named in the dashboard so
# staff can ship, extend by re-reserving, or release deliberately
# instead of discovering the lapse after promising the seed.
FULFILMENT_EXPIRY_WARNING_DAYS = 7
# An open backorder older than this with no fill at all is stale:
# either regeneration should have produced seed by now or the
# requester deserves a conversation about substitutes.
FULFILMENT_STALE_DAYS = 90

# Seed packaging and container sealing: the physical packets a lot
# is subdivided into. A lot states how much seed exists; packets
# state where that seed actually sits, in what, and whether the
# seal that was supposed to keep chamber air out is still doing
# its job. Packet quantities subdivide the lot quantity -- they
# never deduct from it -- so the live packets of a lot may sum to
# at most the lot quantity, and the remainder is seed still loose
# or not yet packeted. Container words here are deliberately not
# the lot-level CONTAINER_TYPES: a lot's container is a coarse
# storage note (foil_pouch, can), while a packet is one sealed
# unit whose closure can be inspected, so the vocabularies differ
# on purpose and must not be merged for tidiness.
PACKAGING_CONTAINER_TYPES = tuple("foil_packet glass_jar plastic_tub paper_envelope vial".split())
# How the closure was made. The method matters at inspection time:
# a heat seal fails by channel leaks along the seam, a crimp by
# loosening, cap torque by gasket creep, adhesive by embrittlement
# in the cold, wax by cracking when knocked. Recording the method
# lets a compromised-seal cluster point at a sealer setting or a
# consumable batch instead of at "packaging" in general.
PACKAGING_SEAL_METHODS = ("heat_seal", "crimp", "cap_torque", "adhesive", "wax")
# Packet lifecycle. "sealed" is only ever the first seal: once a
# packet has been opened and closed again it is "resealed" for
# life, because a reseal is bench work on seed that has breathed
# room air and the register should never pretend otherwise.
# "quarantined" is a protective hold for a suspect seal, not a
# verdict; it leaves only by resealing after inspection or by
# discard with a reason. An opened packet cannot be quarantined
# -- its seal is already broken by hand, so there is nothing left
# to protect; it is resealed or discarded.
PACKAGING_PACKET_STATUSES = ("sealed", "opened", "resealed", "quarantined", "discarded")
PACKAGING_PACKET_TRANSITIONS = transitions(
    "sealed>opened,quarantined,discarded opened>resealed,discarded "
    "resealed>opened,quarantined,discarded quarantined>resealed,discarded discarded>"
)
# The statuses whose seed still counts against the lot quantity.
# Discarded packets free their share of the lot total, because
# their seed has left the collection and the space in the
# arithmetic belongs to whatever replaces it.
PACKAGING_LIVE_PACKET_STATUSES = ("sealed", "opened", "resealed", "quarantined")
# The statuses where a seal is expected to be holding chamber air
# out right now; inspection-due and seal-age reports read these.
PACKAGING_SEALED_PACKET_STATUSES = ("sealed", "resealed")
# What an inspector found the closure doing. "compromised" means
# the barrier is doubtful (pinched seam, loose cap, cracked wax)
# but seed has not obviously exchanged air for long; "failed"
# means it plainly has. Both quarantine a sealed packet on the
# spot -- the distinction is kept for the reseal-versus-discard
# decision and for spotting a failing sealer early.
PACKAGING_SEAL_CONDITIONS = ("intact", "compromised", "failed")
# What the inspector decided. "reseal" and "relabel" are recorded
# intent: the work happens at the bench and is recorded by its
# own command when done. "quarantine" and "discard" act at once,
# because leaving a suspect packet in circulation while paperwork
# catches up is how one bad seal becomes a shelf of them.
PACKAGING_INSPECTION_ACTIONS = ("none", "reseal", "relabel", "quarantine", "discard")
# Orthodox seed sealed above roughly this moisture content keeps
# respiring and ageing inside its own packet however good the
# chamber is; the seal then preserves the problem instead of the
# seed. Sealing wetter than this needs a recorded waiver (a
# recalcitrant accession, a rescue packet sealed in the field),
# never a silent exception.
PACKAGING_MAX_SEAL_MOISTURE_PERCENT = 8.0
# A sealed packet is looked at at least this often even when
# nothing is suspected: seams creep, labels fade, and a packet
# nobody has touched in years is a packet whose loss would be
# discovered by the person who needed the seed.
PACKAGING_INSPECTION_INTERVAL_DAYS = 365
# Packet weight is a cheap leak detector: a sealed packet gaining
# or losing more than this share of its recorded weight between
# inspections has exchanged something with the room, or the label
# and the packet have parted company. Either way it gets opened
# and counted rather than argued about.
PACKAGING_WEIGHT_DRIFT_PERCENT = 2.0
# An opened packet left unresealed longer than this is bench
# clutter, not work in progress; quality grading docks it and the
# briefing names it, because open seed equilibrates to room air.
PACKAGING_OPEN_STALE_DAYS = 30

# Storage pest management: the traps that watch a chamber, the
# checks that read them, and the treatments that answer a bad
# reading. Stored-seed insects (bruchids, moths, beetles) work
# quietly inside packets, so the register treats trap evidence as
# the early-warning system and a treatment as a chamber-level
# event with a clearance date before seed returns. A trap is a
# placed device with a position a checker can find again; a check
# is one reading of it; a treatment is one intervention against
# one chamber. Keeping the three apart means a high catch can be
# traced to a device, a place, and a response without any of the
# three records pretending to be the others.
# Pheromone traps draw a named species to a lure with a finite
# life; sticky cards and light traps sample whatever flies or
# walks past; pitfall traps catch floor-wandering beetles near
# doors and drains. The type decides what a zero means: a blank
# pheromone trap with a live lure is evidence, a blank one with a
# dead lure is silence.
PEST_TRAP_TYPES = ("pheromone", "sticky", "light", "pitfall")
# Active traps are checked on the interval below. Retired traps
# were taken out deliberately (damaged, replaced, no longer
# needed); lost traps could not be found at their position, which
# is a different audit story and keeps its own status. Both
# closings carry a reason, and neither reopens: a replacement
# device is a new trap with its own installed date, so catch
# history never spans two physical devices under one code.
PEST_TRAP_STATUSES = ("active", "retired", "lost")
PEST_TRAP_TRANSITIONS = transitions("active>retired,lost retired> lost>")
# What the checker decided at the trap. "none" is a reading that
# needed nothing; "replace_lure" swaps the attractant and moves
# the expiry; "escalate" hands the reading to whoever owns pest
# response; "retire_trap" ends the device on the spot, reason
# recorded with the check that condemned it.
PEST_CHECK_ACTIONS = ("none", "replace_lure", "escalate", "retire_trap")
# Interventions a chamber can undergo. Freezing and heat are
# temperature treatments, fumigation and anoxia change the air
# seed sits in, cleaning removes the harbourage (spilled seed,
# dust, webbing) that lets insects persist between packets.
PEST_TREATMENT_TYPES = ("freezing", "fumigation", "heat", "anoxia", "cleaning")
PEST_TREATMENT_STATUSES = ("planned", "in_progress", "completed", "cancelled")
# A treatment is planned before it starts so seed movements can
# be arranged around it; completion stamps both the day the work
# ended and the later clearance day seed may return. Cancelling
# is possible from either live state, always with a reason --
# a planned fumigation quietly abandoned is how a chamber ends
# up believed treated when it never was.
PEST_TREATMENT_TRANSITIONS = transitions(
    "planned>in_progress,cancelled in_progress>completed,cancelled completed> " "cancelled>"
)
# Gas and low-oxygen work needs a named, accountable operator on
# the plan before it starts, not a signature reconstructed after.
PEST_OPERATOR_REQUIRED_TYPES = ("fumigation", "anoxia")
# A single check catching this many insects stops being routine
# monitoring: the reading is flagged wherever traps are reported
# until a later check on that trap reads lower. The check itself
# is still recorded -- refusing the number would lose the very
# evidence the response depends on.
PEST_ESCALATION_CATCH = 10
# Half the escalation count: a chamber whose best trap reading
# reaches this is watched, not yet treated. Two bands keep one
# unlucky moth from reading the same as an established infestation.
PEST_WATCH_CATCH = 5
# Active traps are read at least this often. Monthly reading
# catches a breeding cycle before it compounds; a trap unread
# past the interval is overdue, and its silence proves nothing.
PEST_CHECK_INTERVAL_DAYS = 30
# Lures expiring inside this window are queued for replacement
# while the trap is still attracting, so the swap happens before
# the device goes deaf rather than after a blank check.
PEST_LURE_WARNING_DAYS = 14

# Seed treatment and priming: work done to a drawn aliquot of one lot
# shortly before sowing or distribution, to wake, protect, or make
# seed handleable. This is deliberately not processing: processing
# turns intake seed into storable seed (cleaning, drying, sorting,
# packaging) and is judged on yield and moisture, whereas treatment
# starts from an already-stored lot and is judged on what the seed
# does afterwards -- germination first, contamination second. A
# batch therefore names a protocol and an aliquot size, never an
# input/output pair, and its quantity is not deducted from the lot:
# the lot ledger moves when seed is distributed or sown, and
# deducting at planning would strand seed behind every cancelled
# batch and double-count seed that is treated then dispatched.
#
# The six types split by purpose. Priming, coating, and pelleting
# exist to change germination behaviour, so completion without a
# post-treatment germination figure would be an unjudged claim and
# the domain refuses it. Disinfection, scarification, and
# stratification may legitimately finish on other evidence (a clean
# plate, a breached coat, a cold period served), so their
# germination figure is optional -- but recorded whenever measured,
# because release and uplift reporting read it when present.
SEED_TREATMENT_TYPES = tuple(
    ("priming coating pelleting disinfection scarification stratification").split()
)
# Types whose whole point is germination response; completion
# requires post_germination_percent for these and only these.
SEED_TREATMENT_GERMINATION_REQUIRED_TYPES = ("priming", "coating", "pelleting")
# Lifecycle: planned work is started at the bench, completed when
# the protocol ends, then judged -- released for sowing or
# distribution, or rejected with the reason on record. Cancellation
# is the exit before judgement, from planned or in-progress only;
# a completed batch must be judged, not quietly cancelled away.
SEED_TREATMENT_STATUSES = tuple("planned in_progress completed released rejected cancelled".split())
SEED_TREATMENT_TRANSITIONS = transitions(
    "planned>in_progress,cancelled in_progress>completed,cancelled "
    "completed>released,rejected released> rejected> cancelled>"
)
# Batches still consuming bench attention: not yet started, or
# running. Completed batches await a decision instead, which the
# dashboard counts separately because the remedy differs.
SEED_TREATMENT_ACTIVE_STATUSES = ("planned", "in_progress")
# Judged or abandoned batches; observations and transitions stop.
SEED_TREATMENT_TERMINAL_STATUSES = ("released", "rejected", "cancelled")
# Bench readings taken while a batch runs (and, for a final
# germination count, just after it completes). Moisture,
# germination, and contamination values are percents; temperature
# is degrees Celsius; visual is a written note with no number, so
# a stray figure cannot masquerade as a measurement.
SEED_TREATMENT_OBSERVATION_KINDS = tuple(
    ("moisture temperature germination contamination visual").split()
)
# Release floor for post-treatment germination. Deliberately below
# the 85% distribution viability floor: treatment is often applied
# precisely because a lot is struggling, and an aliquot that
# reaches 80% after priming has earned release even though the
# parent lot would still need a waiver to distribute untreated.
# Below the floor, release needs a waiver reason on the record.
SEED_TREATMENT_RELEASE_FLOOR_PERCENT = 80.0
# A contamination reading strictly above this percent flags the
# batch in reports and blocks release without a waiver, however
# good the germination looks: mouldy seed that germinates in the
# lab still seeds disease in the field. Exactly at the limit does
# not flag; the boundary is stated here so reports, previews, and
# the release gate cannot disagree about it.
SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT = 5.0
# An in-progress batch older than this is stale. One ceiling for
# every type, even though stratification legitimately runs for
# weeks: 45 days covers the longest cold protocol the bench runs,
# so anything beyond it has been forgotten, lost its label, or
# finished unrecorded -- all three need a visit, not patience.
SEED_TREATMENT_STALE_DAYS = 45

# --- Add to __all__ in declarations_operations.py (alphabetical) -----
#     "SEED_TREATMENT_ACTIVE_STATUSES",
#     "SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT",
#     "SEED_TREATMENT_GERMINATION_REQUIRED_TYPES",
#     "SEED_TREATMENT_OBSERVATION_KINDS",
#     "SEED_TREATMENT_RELEASE_FLOOR_PERCENT",
#     "SEED_TREATMENT_STALE_DAYS",
#     "SEED_TREATMENT_STATUSES",
#     "SEED_TREATMENT_TERMINAL_STATUSES",
#     "SEED_TREATMENT_TRANSITIONS",
#     "SEED_TREATMENT_TYPES",
#
# Integration notes (not declarations): declarations.py must re-export
# the SEED_TREATMENT_* names the way it re-exports the FULFILMENT_* ones,
# because validation.field_values and cli_support resolve vocabularies
# as attributes of sementa.declarations. store_tables.KNOWN_TABLES
# gains "treatment_batches" and "treatment_observations" (both carry
# created_at, so TIMESTAMPED_TABLES needs no exception entry).

# Glasshouse compartments and bench bookings: the growing space a
# seed bank actually has, divided into climate-controlled rooms
# whose benches are promised by the day. A compartment is a physical
# room with a fixed bench count; a booking reserves some of those
# benches for one purpose over an inclusive date window. Requested
# bookings are asks, not promises -- they never consume capacity.
# Only confirmed and active bookings fence benches, and confirmation
# is refused when the peak daily overlap (not any pairwise sum)
# would exceed the room. A compartment taken into maintenance or
# closed refuses new confirmations, but plants already growing
# under an active booking stay put and are named in the dashboard
# until they finish or are cancelled with a reason.
GLASSHOUSE_CLIMATE_ZONES = ("tropical", "temperate", "arid", "cold")
GLASSHOUSE_COMPARTMENT_STATUSES = ("open", "maintenance", "closed")
# Rooms move freely between open, maintenance, and closed as works
# are scheduled and finished; the only refused move is the no-op,
# which set_compartment_status rejects as a conflict. What a status
# change gates is confirmation, not the room record itself.
GLASSHOUSE_COMPARTMENT_TRANSITIONS = transitions(
    "open>maintenance,closed maintenance>open,closed closed>open,maintenance"
)
# Why benches are wanted. Regeneration and characterization grow
# accessions out; quarantine isolates incoming material; trial is
# experimental work that must not displace conservation growing by
# stealth; nursery covers seedlings and stock plants with no single
# accession behind them, which is why the accession link is optional.
GLASSHOUSE_BOOKING_PURPOSES = tuple(
    "regeneration characterization quarantine trial nursery".split()
)
GLASSHOUSE_BOOKING_STATUSES = tuple("requested confirmed active completed cancelled".split())
# A request is confirmed or withdrawn; a confirmed booking is
# activated inside its window, cancelled, or -- only once its window
# has fully passed without activation -- completed as elapsed (see
# glasshouse.complete_booking). An active booking completes when the
# benches are cleared or is cancelled with the reason on record.
# Completed and cancelled are terminal: bench history is not edited,
# a new need is a new booking with its own window and requester.
GLASSHOUSE_BOOKING_TRANSITIONS = transitions(
    "requested>confirmed,cancelled confirmed>active,completed,cancelled "
    "active>completed,cancelled completed> cancelled>"
)
# The statuses that fence benches against other confirmations.
# Requested bookings are deliberately absent: an unanswered ask must
# not block a confirmable one, it only shows up as contention.
GLASSHOUSE_CAPACITY_STATUSES = ("confirmed", "active")
# Bookings still in play, for load and queue reporting.
GLASSHOUSE_OPEN_BOOKING_STATUSES = ("requested", "confirmed", "active")
# A confirmed booking starting inside this window is named in the
# dashboard and upcoming-starts report, so benches, compost, labels,
# and isolation can be prepared before the sowing date arrives.
# The same window flags requested bookings still unconfirmed with
# their start approaching -- the decision cannot wait much longer.
GLASSHOUSE_BOOKING_WARNING_DAYS = 14
# Plants overrun: harvest slips, seed matures late, benches clear a
# few days after the booked end. An active booking past its end is
# listed as overdue at once, but only beyond this grace does the
# dashboard treat it as attention-worthy rather than ordinary
# growing variance. The benches stay fenced in reports either way
# until completion or cancellation is recorded.
GLASSHOUSE_OVERDUE_GRACE_DAYS = 7
# A compartment whose peak occupancy reaches this share of its
# benches is crowded: one more confirmation leaves no slack for
# spacing plants out, isolating a suspect tray, or absorbing an
# overrun. Quality grading deducts for it; confirmation itself is
# still allowed up to the hard bench count.
GLASSHOUSE_CROWDED_PERCENT = 90.0

# Seed imaging and phenotyping: a session photographs one sample
# drawn from one lot on one device, and measurements summarise what
# the image analysis found, trait by trait. Imaging describes the
# seed as it looks -- size, shape, colour, visible damage -- which
# complements germination counts (whether seed lives) and health
# tests (what rides on it). A session is evidence about a sample,
# never a substitute for either of those.
#
# Purpose states the question the pictures were taken to answer.
# Sizing sessions feed thousand-seed-weight sanity checks and
# sowing-rate arithmetic; colour sessions watch for ageing or
# harvest immaturity; damage sessions hunt cracked coats and insect
# boreholes before distribution; purity sessions look for foreign
# seed in the frame; identification sessions build the reference
# images staff compare unknown packets against. The purpose is
# fixed at planning because it decides which traits matter, and
# relabelling afterwards would let a thin session borrow the
# authority of a thorough one.
IMAGING_PURPOSES = tuple("sizing colour damage purity identification".split())

# Lifecycle: planned on paper, captured once the image set exists
# and its checksum is recorded, analysed once at least one trait
# summary is on file, then accepted as the lot's imaging evidence
# or rejected with a reason. Acceptance is a judgement, not a
# by-product of analysis: the required traits must be present and
# visible damage must sit under the ceiling (or carry a waiver).
# Rejection is only reachable after capture, because a plan that
# never happened is abandoned paperwork, not a verdict on seed.
IMAGING_STATUSES = tuple("planned captured analysed accepted rejected".split())
IMAGING_TRANSITIONS = transitions(
    "planned>captured captured>analysed,rejected analysed>accepted,rejected " "accepted> rejected>"
)

# Sessions still owing work: a plan awaiting its photograph, a
# capture awaiting trait summaries, an analysis awaiting the
# accept/reject judgement. Ageing and portfolio quality read this
# one definition instead of restating the three statuses.
IMAGING_OPEN_STATUSES = tuple("planned captured analysed".split())

# Trait summaries may be recorded (or re-recorded, replacing the
# earlier summary for that trait) only while the session is
# captured or analysed. Once accepted, the numbers are the
# evidence other decisions cite and stop moving; a better analysis
# is a new session, so the old verdict stays auditable.
IMAGING_MEASURABLE_STATUSES = tuple("captured analysed".split())

# The measured traits, in bench order: two linear dimensions, the
# projected area the camera actually sees, a roundness index
# (1.0 is a circle), a colour score against the session's
# reference card, and the share of imaged seed showing visible
# damage. One summary row per trait per session; the sample count
# on each row says how many seeds that trait was read from, which
# may be fewer than were photographed when segmentation fails.
IMAGING_TRAITS = tuple("length_mm width_mm area_mm2 roundness colour_score damage_percent".split())

# Acceptance demands these three at minimum: length and width
# together describe size (either alone flatters elongated or
# squat seed), and damage is the trait with distribution
# consequences. Area, roundness, and colour enrich a session but
# cannot substitute for a missing required trait.
IMAGING_REQUIRED_TRAITS = tuple("length_mm width_mm damage_percent".split())

# Plausible ranges per trait, enforced on mean, minimum, and
# maximum alike. The bounds are deliberately wide -- a 100 mm seed
# is a coconut-class outlier, not a data-entry slip the range
# should bless -- but they catch unit errors, which are the real
# enemy: centimetres typed as millimetres, fractions typed as
# percents, pixel counts typed as square millimetres. Roundness
# and the two scores are dimensionless by construction.
IMAGING_TRAIT_RANGES: dict[str, tuple[float, float]] = {
    "length_mm": (0.0, 100.0),
    "width_mm": (0.0, 100.0),
    "area_mm2": (0.0, 10000.0),
    "roundness": (0.0, 1.0),
    "colour_score": (0.0, 100.0),
    "damage_percent": (0.0, 100.0),
}

# Unit labels for reports and method notes, so a mean never
# travels without the scale it was measured on.
IMAGING_TRAIT_UNITS: dict[str, str] = {
    "length_mm": "mm",
    "width_mm": "mm",
    "area_mm2": "mm2",
    "roundness": "index 0..1",
    "colour_score": "score 0..100",
    "damage_percent": "percent of imaged seed",
}

# Mean visible damage above this share blocks acceptance unless a
# waiver reason is recorded on the session. Ten percent is where
# cracked and bored seed stops being background noise in a sample
# and starts predicting cleaning losses and distribution
# complaints; the waiver exists for accessions whose damage is
# understood (a known bruchid year, a hard-threshed landrace) and
# accepted with eyes open, never as a quiet override.
IMAGING_DAMAGE_CEILING_PERCENT = 10.0

# Coefficient of variation (stddev as a percent of the mean) above
# this flags a trait as non-uniform. A quarter of the mean is
# wide enough that honest biological spread in a landrace passes,
# and narrow enough that a mixed packet -- two size classes in
# one frame -- stands out. The flag is advisory: it asks for a
# look, it does not refuse acceptance on its own.
IMAGING_CV_FLAG_PERCENT = 25.0

# A planned or captured session older than this is stale. Plans
# age because the lot keeps changing under them (seed leaves,
# moisture shifts, the sample in the tray is no longer the lot);
# captures age because unanalysed images lose their operator,
# their calibration context, and eventually their file path.
IMAGING_STALE_DAYS = 30

# Advisory floor for a sample worth generalising from. Sessions
# below it still record and may still be accepted -- a rare
# accession may only spare thirty seeds for the camera -- but
# quality grading names the thin sample so nobody quotes its
# means with hundred-seed confidence.
IMAGING_SMALL_SAMPLE_SEEDS = 50

# Quality audits and corrective actions (CAPA): the bank examining
# its own work and owing itself fixes. This is deliberately not the
# compliance scorecard (the collection measured against FAO
# standards, accession by accession) and not the risk register
# (losses imagined before they happen). An audit is an event with an
# auditor, a scope, and an outcome; a finding is a defect that event
# proved, owned by a named person, due by a named date, and closed
# only when somebody other than the owner verifies the fix. The
# top-level "audit" command stays the audit log and "quality" stays
# data quality; this domain answers to the CLI group "capa".
#
# Who is asking decides what the outcome costs. An internal audit
# is the bank marking its own homework before anyone else does; an
# external audit is a funder, partner, or regulator reading the
# register; an accreditation audit carries a certificate the bank
# can lose; a partner audit examines a safety-duplication or
# regeneration partner's handling of this bank's material (or theirs
# of ours, recorded here so the findings still get owners).
AUDIT_TYPES = tuple("internal external accreditation partner".split())
# The six places seed-bank work can go wrong in ways an auditor can
# walk, sample, and photograph. Findings reuse the same vocabulary
# for their area, so a storage finding raised under a documentation
# audit still lands in the storage column of the heatmap: scope is
# what the audit set out to examine, area is where the defect lives.
AUDIT_SCOPE_AREAS = tuple("storage viability documentation distribution safety facilities".split())
# An audit is planned, then conducted, then judged. There is no
# direct planned-to-completed move: starting stamps the conducted
# date, and findings, due dates, and ageing all anchor to it.
# Cancellation is available from planned and in_progress alike --
# an auditor falls ill, a partner withdraws access -- with the
# reason kept on the record. Completed and cancelled are terminal;
# a re-audit is a new audit, so outcomes stay comparable over time.
AUDIT_STATUSES = tuple("planned in_progress completed cancelled".split())
AUDIT_TRANSITIONS = transitions(
    "planned>in_progress,cancelled in_progress>completed,cancelled " "completed> cancelled>"
)
# The judgement recorded at completion. Pass means the scope met
# the bar; conditional means it met the bar subject to corrective
# actions landing on schedule; fail means it did not. Which
# unverified findings each outcome tolerates is stated below as
# data, because that rule is the whole point of grading honestly.
AUDIT_OUTCOMES = tuple("pass conditional fail".split())
# Severity is consequence, not embarrassment. An observation is a
# weakness worth naming before it bites; a minor finding is a
# procedure not followed where the seed was not harmed; a major
# finding is a procedure not followed where seed, data, or trust
# was put at risk; a critical finding is harm done or imminent --
# viability lost, identity doubted, material shipped that should
# not have left. Auditors grade; owners do not re-grade their own.
AUDIT_FINDING_SEVERITIES = tuple("observation minor major critical".split())
# Worst-first ordering for every queue and report, stated once so
# overdue lists, heatmaps, and briefings cannot disagree about
# which finding a manager should read first.
AUDIT_SEVERITY_RANK: dict[str, int] = {
    "critical": 0,
    "major": 1,
    "minor": 2,
    "observation": 3,
}
# A finding is raised open, worked in_progress, claimed fixed at
# resolved, and closed only at verified, when someone other than
# the owner has checked the corrective action actually landed.
# Verified is terminal: if the same defect recurs, that is a new
# finding, and the repeat-area report is where recurrence shows.
# Reopening would erase the evidence that verification once passed.
AUDIT_FINDING_STATUSES = tuple("open in_progress resolved verified".split())
AUDIT_FINDING_TRANSITIONS = transitions(
    "open>in_progress in_progress>resolved resolved>verified verified>"
)
# Everything not yet verified still owes the bank something: work,
# a claim, or a check. Overdue, ageing, workload, and the outcome
# gates all read this one definition of outstanding.
AUDIT_UNVERIFIED_FINDING_STATUSES = tuple("open in_progress resolved".split())
# Which unverified severities each outcome refuses to sit beside.
# A pass beside an unverified major or critical finding is a
# contradiction the register will not record; a conditional pass
# tolerates majors on a dated corrective plan but never a
# critical; a fail is always recordable, because refusing to write
# down failure would be the worst finding of all. Observations
# and minors block nothing -- they are the improvement backlog,
# tracked to verification like everything else.
AUDIT_BLOCKING_SEVERITIES: dict[str, tuple[str, ...]] = {
    "pass": ("major", "critical"),
    "conditional": ("critical",),
    "fail": (),
}
# An unverified finding older than this (counted from the audit's
# conducted date, when the defect was proved) is stale: either the
# corrective action is harder than admitted and needs escalation,
# or the finding has been quietly forgotten, which is worse.
AUDIT_FINDING_STALE_DAYS = 60
# Findings due inside this window are named in the due-soon queue
# and dashboard while there is still time to finish, verify, or
# honestly renegotiate the date with the auditor.
AUDIT_DUE_WARNING_DAYS = 14
# An area counts as repeating when findings land in it across at
# least this many distinct audits. One bad audit is an incident;
# the same area failing under different auditors is a system.
AUDIT_REPEAT_AREA_MIN_AUDITS = 2

# Moisture equilibration batches: seed brought down to storage
# moisture and proved stable before sealing. Processing records a
# drying step with before/after moisture; this domain records the
# session itself -- method, target, and the dated readings that
# show the seed stopped giving up water. A single low reading is
# a sample; two readings that agree at or under target are proof.
DRYING_METHODS = tuple("drying_room silica_gel oven freeze_dry ambient_shade".split())
# Drying until proved stable, equilibrated until released to
# storage, then released for good. An equilibrated batch whose
# next reading climbs back over target returns to drying: the
# register follows the seed, not the earlier optimism. Failed
# (mould, heating, spilled) and cancelled close without release.
DRYING_STATUSES = tuple("drying equilibrated released failed cancelled".split())
DRYING_TRANSITIONS = transitions(
    "drying>equilibrated,failed,cancelled "
    "equilibrated>drying,released,failed,cancelled "
    "released> failed> cancelled>"
)
DRYING_ACTIVE_STATUSES = tuple("drying equilibrated".split())
# Equilibration proof: at least this many readings, the last two
# within the tolerance of each other and the latest at or under
# the batch target. Tolerance is in moisture percentage points.
DRYING_MIN_READINGS = 2
DRYING_EQUILIBRATION_TOLERANCE = 0.3
# A batch still drying after this many days, or with no reading
# inside the reading window, is stalled: silica exhausted, room
# full, or label lost -- each needs a visit, not patience.
DRYING_STALE_DAYS = 21
DRYING_READING_STALE_DAYS = 7

# Contract grow-outs: multiplication done outside the fence. Internal
# regeneration sows on bank land under bank eyes; a grow-out ships
# foundation seed to an outside grower who returns a bulk harvest
# months later. The contract is the paper promise for one season,
# the grow-out is one accession planted under it, and the distance
# between the two is exactly why the register tracks both: seed can
# be planned against a draft contract, but nothing may be sown until
# the contract is signed and active, and nothing counts as banked
# until the returned lot's germination clears the floor below.
#
# Who grows decides what supervision looks like. A farm or an
# individual grower is visited; an institute or company reports
# through its own quality system; a cooperative answers through its
# members, so one contract may hide many small plots.
GROWER_TYPES = tuple("farm institute company cooperative individual".split())
# How the grower is paid shapes what the bank must measure. Per-kilo
# terms make returned weight a financial figure, per-lot and fixed
# fee make it merely an agronomic one, and in-kind terms settle in
# seed or produce rather than cash.
GROWER_PAYMENT_TERMS = tuple("per_kg per_lot fixed_fee in_kind".split())
# A contract is drafted, signed into activity, then either runs its
# season to completion or is terminated early with the reason kept.
# There is no draft-to-completed shortcut: a season nobody signed
# for cannot be reported as delivered. Completed and terminated are
# terminal; next season is a new contract, so grower performance
# stays comparable year over year.
GROWER_CONTRACT_STATUSES = tuple("draft active completed terminated".split())
GROWER_CONTRACT_TRANSITIONS = transitions(
    "draft>active,terminated active>completed,terminated completed> terminated>"
)
# One planting under a contract. Planned is paper, sown is seed in
# soil, growing is the long exposed middle, harvested is bulk seed
# sitting in the grower's store, and returned is seed back inside
# the bank with a germination figure attached. Failure can strike
# at any exposed stage, including after harvest (mould in drying,
# a store fire), so harvested may still move to failed; cancelling
# is the earlier, deliberate stop and is not offered once a harvest
# exists to account for. Returned, failed, and cancelled are
# terminal: replanting the accession is a new grow-out.
GROWOUT_STATUSES = tuple("planned sown growing harvested returned failed cancelled".split())
GROWOUT_TRANSITIONS = transitions(
    "planned>sown,failed,cancelled sown>growing,failed,cancelled"
    " growing>harvested,failed,cancelled harvested>returned,failed"
    " returned> failed> cancelled>"
)
# Grow-outs that still owe the bank seed, news, or an explanation.
# Completion gates, workload, and overdue queues all read this one
# definition of outstanding.
GROWOUT_OPEN_STATUSES = tuple("planned sown growing harvested".split())
# Grow-outs whose story is finished, however it ended.
GROWOUT_CLOSED_STATUSES = tuple("returned failed cancelled".split())
# Returned seed below this germination is not bankable stock: the
# return is refused unless a named waiver reason is recorded, so a
# poor lot enters only as a deliberate, attributable decision.
GROWOUT_GERMINATION_FLOOR = 70.0
# Days a harvested crop may sit in the grower's store before the
# missing return is called overdue. Drying and cleaning take time;
# a month is generous without letting viability quietly drain.
GROWOUT_RETURN_GRACE_DAYS = 30
# Grow-outs whose expected harvest falls inside this window are
# named while a phone call can still change the harvest date.
GROWOUT_HARVEST_WARNING_DAYS = 14
# Returned weight under this multiple of the seed sent means the
# planting barely replaced itself; yield reports flag it even when
# germination passed, because multiplication was the point.
GROWOUT_MIN_MULTIPLICATION = 2.0

# Seed destruction and disposal: material leaving the collection for
# good, on purpose, with proof. A lot that no longer germinates, a
# packet under quarantine condemnation, or surplus duplicates beyond
# any sensible safety margin must not drift into a general waste bin
# where viable or infected seed could germinate, spread, or be
# mistaken for stock. An order therefore names why the seed goes and
# how it will be rendered incapable of germination; a second person
# approves it; a witness watches it happen; a certificate reference
# closes the file. Requester, approver, and witness are kept apart
# by the gates in disposal.py, because the whole value of the record
# is that no single pair of hands could quietly make seed disappear.
#
# The reason is the justification an auditor will test first. Dead
# seed (non_viable) and surplus copies (duplicate_excess) are routine
# housekeeping; contaminated and quarantine_condemned material is a
# biosecurity act, where delay itself is a risk; deaccessioned seed
# follows a formal removal decision made elsewhere; expired_treatment
# covers lots whose chemical dressing has aged past safe handling or
# lawful sowing, so keeping them helps nobody.
DESTRUCTION_REASONS = tuple(
    "non_viable contaminated quarantine_condemned deaccessioned"
    " duplicate_excess expired_treatment".split()
)
# How germination is ended, chosen for the material and the reason:
# burning and steam under pressure suit infected lots; burial deep
# enough to prevent emergence suits bulky inert surplus; chemical
# devitalisation suits small packets where heat plant is unavailable;
# sustained composting heat suits clean organic bulk. The method is
# recorded at request time so approval judges the pairing of reason
# and method, not merely the wish to be rid of the seed.
DESTRUCTION_METHODS = tuple(
    "incineration autoclave deep_burial chemical_devitalisation" " composting_heat".split()
)
# An order is asked for, approved, carried out, and certified, in
# that order and no other. Refusal and cancellation are exits before
# any seed is touched: rejected while still only a request, cancelled
# from requested or approved when plans change. Executed and
# certified are facts about the physical world, so neither can be
# cancelled after the event; certified, rejected, and cancelled are
# terminal, and a fresh need is a fresh order.
DESTRUCTION_ORDER_STATUSES = tuple(
    "requested approved executed certified rejected cancelled".split()
)
DESTRUCTION_ORDER_TRANSITIONS = transitions(
    "requested>approved,rejected,cancelled approved>executed,cancelled"
    " executed>certified certified> rejected> cancelled>"
)
# Orders still open to having items attached or amended by adding
# lines: nothing has been destroyed yet, so the manifest may grow.
DESTRUCTION_ATTACHABLE_STATUSES = tuple("requested approved".split())
# Orders whose seed is already gone; their item quantities count as
# destroyed in every report, certified or still awaiting paperwork.
DESTRUCTION_DESTROYED_STATUSES = tuple("executed certified".split())
# Orders that will never move again.
DESTRUCTION_TERMINAL_STATUSES = tuple("certified rejected cancelled".split())
# A request nobody has approved inside a fortnight is either
# contentious or forgotten; either way it is named as stale so the
# seed is not left in limbo between stock and waste.
DISPOSAL_APPROVAL_STALE_DAYS = 14
# Approved destructions due inside this window are listed while
# there is still time to book the incinerator, autoclave, or crew.
DISPOSAL_EXECUTION_WARNING_DAYS = 7
# Executed but uncertified beyond a month means the proof trail is
# cooling: witnesses move on, contractor paperwork gets filed under
# the wrong month, and the certificate stops being obtainable.
DISPOSAL_CERTIFICATE_STALE_DAYS = 30

# Controlled documents: the bank's own procedures under version
# control. A document is not the seed data it governs and not an
# audit finding about it; it is the standing instruction staff are
# expected to follow today, with a named owner, a version label
# people can cite in a notebook, a date it took effect, and a date
# by which somebody must re-read it against current practice.
# Acknowledgements close the loop: an effective procedure nobody
# has read is a filing-cabinet ornament, so each reader signs by
# name and date, and any training the change demands is tracked
# to completion rather than assumed from the signature.
#
# What kind of instruction it is decides how literally it binds.
# A procedure states the approved way a whole task is done; a
# work instruction is the bench-level steps for one part of it;
# a form is the controlled template whose fields are themselves
# the instruction; a policy states a commitment management will
# be held to; a manual gathers procedures into the reference a
# new technician is handed on day one.
DOCUMENT_TYPES = tuple("procedure work_instruction form policy manual".split())
# The same six areas audits scope and findings land in, restated
# as this domain's own vocabulary so document reports can group
# by where the instruction applies without borrowing audit words:
# a storage procedure and a storage finding should meet in the
# same column when a manager asks what governs the vault.
DOCUMENT_AREAS = tuple("storage viability documentation distribution safety facilities".split())
# Drafting, review, then force. Only an in-review document can
# become effective: the review step is where a second reader
# catches the step that works in the author's head and nowhere
# else, so draft-to-effective shortcuts are refused. Review can
# send a document back to draft for rework. An effective document
# leaves force two ways only: superseded by its successor in the
# same transaction that makes the successor effective, or
# withdrawn with the reason kept in its notes. A draft may be
# withdrawn outright; an in-review document is returned to draft
# first, so withdrawal never silently cancels a review somebody
# else is midway through. Superseded and withdrawn are terminal:
# reviving either would rewrite which instruction staff followed
# on a given date, and history is the point of the register.
DOCUMENT_STATUSES = tuple("draft in_review effective superseded withdrawn".split())
DOCUMENT_TRANSITIONS = transitions(
    "draft>in_review,withdrawn in_review>draft,effective "
    "effective>superseded,withdrawn superseded> withdrawn>"
)
# The one status in which a document governs work and may collect
# acknowledgements. Named as data so reports, quality grading,
# and the acknowledgement gate read the same definition of live.
DOCUMENT_LIVE_STATUSES = tuple("effective".split())
# Effective documents whose review falls inside this window join
# the review queue while re-reading is still a diary entry rather
# than an overdue confession. Sixty days suits procedures: long
# enough to consult the bench, trial a wording change, and route
# the successor through review before the old text expires.
DOCUMENT_REVIEW_WARNING_DAYS = 60
# Training owed for longer than this after acknowledgement is
# stale: the reader signed for a change they have not yet been
# taught, and every week widens the gap between the signature
# and the practice it claims.
DOCUMENT_TRAINING_STALE_DAYS = 30

# Laboratory chemical store: the reagents viability and health
# testing consume, kept as products (what the substance is, how it
# may be shelved, when to reorder) and batches (one delivered lot
# with its own expiry clock). The split matters because hazard and
# storage rules belong to the substance, while expiry, opening, and
# depletion belong to the bottle actually on the shelf.
# Hazard is the primary GHS-style class the safety data sheet leads
# with; one class per product keeps the storage gate decidable.
# "none" is a real answer -- agar, distilled water, filter media --
# recorded explicitly so an unassessed reagent cannot masquerade as
# a safe one.
CHEMICAL_HAZARD_CLASSES = tuple(
    "flammable corrosive toxic oxidising irritant environmental none".split()
)
# Worst-first ordering for expiry queues and inventory grids, so a
# flammable bottle expiring Friday outranks an irritant expiring
# the same day. Stated once; reports never re-rank locally.
CHEMICAL_HAZARD_RANK: dict[str, int] = {
    "flammable": 0,
    "corrosive": 1,
    "toxic": 2,
    "oxidising": 3,
    "irritant": 4,
    "environmental": 5,
    "none": 6,
}
# The physical places reagents may sit. A zone is a cabinet or room
# with its own rules, not a shelf label: flammables and acids get
# dedicated cabinets, cold-room stock is temperature-sensitive, and
# the desiccator holds hygroscopic powders that spoil in damp air.
CHEMICAL_STORAGE_ZONES = tuple(
    "flammables_cabinet acids_cabinet general_store cold_room desiccator".split()
)
# Hazard/storage compatibility, stated as data so registration, the
# schema CHECK, and the guidance all enforce the same gate:
# flammables live only in the flammables cabinet and corrosives
# only in the acids cabinet. Other classes may use any zone -- a
# toxic powder in the desiccator or a cold-room enzyme is ordinary
# bench practice, and the register does not invent rules for it.
CHEMICAL_REQUIRED_ZONE: dict[str, str] = {
    "flammable": "flammables_cabinet",
    "corrosive": "acids_cabinet",
}
# Stock is counted in the unit the bench measures in. No conversion
# is attempted between units: a product's reorder level, batches,
# and consumption all speak its one declared unit.
CHEMICAL_UNITS = tuple("ml g litre kg".split())
# A product is active until withdrawn -- discontinued, superseded by
# a safer reagent, or banned by a revised protocol. Withdrawal is
# terminal and reasoned; a reagent that returns is a new product
# record, so the withdrawal stays readable in the history.
CHEMICAL_PRODUCT_STATUSES = tuple("active withdrawn".split())
CHEMICAL_PRODUCT_TRANSITIONS = transitions("active>withdrawn withdrawn>")
# A batch arrives in_stock, is opened for bench use, and ends
# depleted (consumed to zero) or expired_disposed (written off
# through the hazardous-waste route). Quarantine is a hold, not an
# ending: a suspect, damaged, or recalled lot waits there until it
# is released back to the shelf or disposed of. Consumption is
# allowed only from opened, so an unopened bottle's seal is itself
# evidence nobody has drawn from it.
CHEMICAL_BATCH_STATUSES = tuple("in_stock opened depleted expired_disposed quarantined".split())
CHEMICAL_BATCH_TRANSITIONS = transitions(
    "in_stock>opened,quarantined,expired_disposed"
    " opened>depleted,quarantined,expired_disposed"
    " quarantined>in_stock,expired_disposed depleted> expired_disposed>"
)
# Batches that count as usable stock for reorder arithmetic and
# expiry queues. Quarantined stock is physically present but must
# not reassure anyone: it cannot be drawn from until released.
CHEMICAL_USABLE_BATCH_STATUSES = tuple("in_stock opened".split())
# Usable batches expiring inside this window are named in the
# expiring-soon queue while there is still time to use, return, or
# reorder around them. Thirty days matches a monthly stocktake.
CHEMICAL_EXPIRY_WARNING_DAYS = 30
# An opened batch still on the bench after this long is stale:
# seals dry, powders cake, and the opened date stops being a
# reliable guide to what is actually in the bottle.
CHEMICAL_OPENED_STALE_DAYS = 180

# Insect pollination for regeneration cages and plots: colonies
# are living equipment. Crossing records named parents and hand
# pollen transfers; this domain records which insects were put
# where, for which accession's flowering window, and what seed
# set followed. The species list is the set suppliers actually
# ship for cage work: honey bees for large plots, bumble bees
# for cool glasshouse cages, mason bees for early orchard-type
# flowering, and hoverflies or blowflies where bees forage too
# widely or the crop wants flies. Species is stated, never
# inferred from the supplier's name.
POLLINATOR_SPECIES = tuple("honey_bee bumble_bee mason_bee hoverfly blowfly".split())
# Colony strength as inspected, weakest word first. Strength is
# an observation, not a purchase specification: ordering records
# the supplier's expectation, inspection overwrites it with what
# was seen in the cage, and only inspected colonies may change.
POLLINATOR_STRENGTHS = tuple("weak moderate strong".split())
# Weakest-first ordering for queues that should read worst news
# first, stated once so reports cannot disagree on the order.
POLLINATOR_STRENGTH_RANK: dict[str, int] = {"weak": 0, "moderate": 1, "strong": 2}
# A colony is ordered, installed in a cage or plot, activated
# for flowering, then removed alive or found dead. Removal is
# reachable from installed and active alike -- a colony can be
# pulled before it ever works -- but never from ordered, where
# there is no installed date for the removal to follow. Death
# likewise needs an installed date to anchor to. Removed and
# dead are terminal: a replacement colony is a new record, so
# seed set stays attributable to the insects that earned it.
POLLINATOR_COLONY_STATUSES = tuple("ordered installed active removed dead".split())
POLLINATOR_COLONY_TRANSITIONS = transitions(
    "ordered>installed installed>active,removed,dead " "active>removed,dead removed> dead>"
)
# Colonies that may still work, and colonies that never will.
# Assignment creation reads the terminal set; activation reads
# the live set minus ordered, because paper colonies pollinate
# nothing.
POLLINATOR_LIVE_COLONY_STATUSES = tuple("ordered installed active".split())
POLLINATOR_TERMINAL_COLONY_STATUSES = tuple("removed dead".split())
# One colony, one accession, one cage, one flowering window.
# Planned assignments reserve the colony; active ones say the
# insects are on the flowers; completed ones carry the visit
# count and seed set that justify the exercise; cancelled ones
# keep the reason the plan changed. Completed and cancelled
# are terminal -- a second flowering is a second assignment.
POLLINATION_ASSIGNMENT_STATUSES = tuple("planned active completed cancelled".split())
POLLINATION_ASSIGNMENT_TRANSITIONS = transitions(
    "planned>active,cancelled active>completed,cancelled completed> cancelled>"
)
# Assignments that still hold the colony against overlapping
# windows. Completed and cancelled windows are history and
# block nothing, however their dates read.
POLLINATION_OPEN_ASSIGNMENT_STATUSES = tuple("planned active".split())
# Flowering ending inside this window is named while there is
# still time to count visits, extend the cage, or book the
# colony's next plot before the flowers finish.
POLLINATION_ENDING_SOON_DAYS = 7
# Completed seed set below this share is flagged in quality
# grading and the dashboard: either the insects, the timing, or
# the crop choice wants a second look before next season.
POLLINATION_LOW_SEED_SET_PERCENT = 30.0

# Vault power resilience: the sources that keep a seed vault cold
# when the grid does not -- grid feed, generator, UPS, solar -- and
# the events that prove each one would actually carry the load.
# Sources are the plant (kind, rated capacity, fuel tank, battery
# clock, test clock); events are what happened to it (a delivery, a
# test run, an outage, a load reading). Keeping the clocks on the
# source and the evidence in events means "when is the next test
# due" is one field to read, while "show me every test" is a list.
# Kind is stated, never inferred from the name: a box labelled
# GEN-1 that is registered as solar gets no fuel tank and no test
# clock, however its name reads.
ENERGY_SOURCE_KINDS = tuple("grid generator ups solar".split())
# Worst-first ordering for resilience queues: the grid failing is
# the incident, the generator failing is the emergency, the UPS is
# minutes of grace, and solar is a contribution, not a guarantee.
ENERGY_KIND_RANK: dict[str, int] = {
    "grid": 0,
    "generator": 1,
    "ups": 2,
    "solar": 3,
}
# Where the power goes. A source feeding the base vault outranks
# one feeding the office in every queue, so the served zone is
# declared on the source rather than guessed from its location.
ENERGY_SERVED_ZONES = tuple("base_vault active_vault drying_room laboratory whole_site".split())
ENERGY_ZONE_RANK: dict[str, int] = {
    "base_vault": 0,
    "active_vault": 1,
    "drying_room": 2,
    "laboratory": 3,
    "whole_site": 4,
}
# Fuel a generator burns. "none" is a real answer for grid, UPS and
# solar, recorded explicitly so a generator registered without a
# fuel type cannot masquerade as one that needs no deliveries.
ENERGY_FUEL_TYPES = tuple("diesel petrol lpg none".split())
# A source is active until it is taken into maintenance or retired.
# Maintenance is a hold with a reason -- failed test, repair,
# inspection -- and return to service is recorded, never assumed.
# Retirement is terminal and reasoned; a replacement generator is a
# new source record, so outage history stays attributable to the
# machine that actually failed.
ENERGY_SOURCE_STATUSES = tuple("active maintenance retired".split())
ENERGY_SOURCE_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)
# Sources that may still take events. Retired plant records
# nothing new: its history is evidence, not a live log.
ENERGY_LIVE_SOURCE_STATUSES = tuple("active maintenance".split())
# What happened to a source. Fuel deliveries and fuel use move the
# tank level in opposite directions and are kept apart so burn rate
# is never netted against deliveries. A generator test carries
# load, duration and result together or it proves nothing. An
# outage is the only event with a life of its own: opened when
# power is lost, closed only with a cause and a restored time. A
# load reading is a snapshot of demand against rated capacity. A
# battery replacement resets the UPS replacement clock.
ENERGY_EVENT_KINDS = tuple(
    "fuel_delivery fuel_use generator_test outage load_reading" " battery_replacement".split()
)
# Recorded events are complete on entry; outages are open until
# closed with cause and restored time. No other moves exist: a
# closed outage is never reopened -- a second failure is a second
# outage, so durations stay honest.
ENERGY_EVENT_STATUSES = tuple("recorded open closed".split())
ENERGY_EVENT_TRANSITIONS = transitions("recorded> open>closed closed>")
# A test result is pass or fail, nothing between: a generator that
# started but could not hold load failed the only question that
# matters. Marginal running belongs in the notes of a fail.
ENERGY_TEST_RESULTS = tuple("pass fail".split())
# Why power was lost, stated at closure when it is known rather
# than guessed at opening. "unknown" is a real answer -- it keeps
# the outage closable while flagging itself in quality grading --
# but an empty cause is not: closure refuses it.
ENERGY_OUTAGE_CAUSES = tuple(
    "grid_failure equipment_fault fuel_exhaustion maintenance" " weather unknown other".split()
)
# Generators are test-run monthly under load. Thirty days matches
# the fuel and battery checks on the same walk; a generator with
# no test on record is due immediately, not in thirty days.
ENERGY_TEST_INTERVAL_DAYS = 30
# Tests falling due inside this window join the due queue while
# booking the load bank is still a diary entry.
ENERGY_TEST_WARNING_DAYS = 7
# A test shorter than this proves starting, not carrying: vault
# compressors cycle, and five minutes never sees a full cycle.
ENERGY_TEST_MIN_MINUTES = 15
# A test below this share of rated capacity is a light-load run:
# recorded, but flagged, because diesel engines exercised unloaded
# glaze their cylinders and fail under real demand.
ENERGY_TEST_MIN_LOAD_PERCENT = 30.0
# UPS batteries are replaced on a clock, not on failure: three
# years is the conservative service life the vault plans around,
# overridable per replacement when a manufacturer states otherwise.
ENERGY_BATTERY_LIFE_DAYS = 1095
# Batteries due inside this window join the replacement queue
# while procurement is still cheap and unhurried.
ENERGY_BATTERY_WARNING_DAYS = 90
# An outage still open after this many days is stale: either power
# is back and nobody closed the record, or the vault has been on
# backup far beyond any plan. Both want a named human.
ENERGY_OUTAGE_STALE_DAYS = 2
# Load readings above this share of rated capacity are flagged as
# headroom warnings before they become overloads.
ENERGY_LOAD_WARNING_PERCENT = 85.0

# Irrigation and water management for the living collection:
# glasshouse compartments, orchard blocks, and regeneration plots
# drink on schedules, from tanks that empty, through pipes that
# leak. Glasshouse bookings reserve benches and orchard blocks
# reserve ground; neither records water. This domain records the
# zone being watered (with the soil-moisture band it wants), the
# tank or source it drinks from (capacity and current level, so a
# run can be refused before it draws air), the schedule that
# promises water over a window, the run that actually delivered
# it, the moisture readings that judge whether it worked, and
# the leaks that explain why it did not.
IRRIGATION_SITE_KINDS = tuple("glasshouse orchard regeneration nursery field".split())
# A zone is active until paused (fallow, crop lifted, line being
# reworked) and retired when the plot stops being irrigated at
# all. Paused zones keep their schedules and readings readable
# but take no new schedules or runs; retired is terminal, so a
# replanted plot is a new zone and its moisture history never
# mixes with the old crop's.
IRRIGATION_ZONE_STATUSES = tuple("active paused retired".split())
IRRIGATION_ZONE_TRANSITIONS = transitions("active>paused,retired paused>active,retired retired>")
# Zones that may still be watered or read. Quality grading and
# the dry-zone queue read this set; retired zones are history.
IRRIGATION_LIVE_ZONE_STATUSES = tuple("active paused".split())
# Where the water sits before it is drawn. A tank and a reservoir
# have a level that falls; borehole and mains are drawn against a
# notional capacity (the daily abstraction limit), recorded the
# same way so the run gate needs one rule, not four.
IRRIGATION_SOURCE_KINDS = tuple("tank rainwater borehole mains reservoir".split())
# A source is active, taken out for maintenance (cleaning, pump
# repair, liner work), or retired. Maintenance sources refuse
# runs but keep their level; retiring is terminal and reasoned.
IRRIGATION_TANK_STATUSES = tuple("active maintenance retired".split())
IRRIGATION_TANK_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)
# How water reaches the crop. Method decides what a litre means:
# mist wets leaves, drip wets roots, flood wets everything
# including the path, so water-use reports group by method
# rather than pretending litres compare across them.
IRRIGATION_METHODS = tuple("drip sprinkler mist flood hand".split())
# One schedule is one zone's promise over one inclusive window:
# planned, then active while the window runs, then completed or
# cancelled with the reason. Two open schedules for one zone may
# not touch, endpoints included -- a zone cannot follow two
# watering regimes on the boundary day either.
IRRIGATION_SCHEDULE_STATUSES = tuple("planned active completed cancelled".split())
IRRIGATION_SCHEDULE_TRANSITIONS = transitions(
    "planned>active,cancelled active>completed,cancelled completed> cancelled>"
)
# Schedules that still hold the zone against overlapping windows.
IRRIGATION_OPEN_SCHEDULE_STATUSES = tuple("planned active".split())
# One run is one watering: planned against a zone and a source,
# started when the valve opens, completed with the volume that
# actually flowed (which is deducted from the source level), or
# failed/cancelled with the reason. Planned volume is a promise
# checked against capacity; actual volume is the draw itself.
IRRIGATION_RUN_STATUSES = tuple("planned running completed failed cancelled".split())
IRRIGATION_RUN_TRANSITIONS = transitions(
    "planned>running,cancelled running>completed,failed cancelled> completed> failed>"
)
# Runs still owed water, news, or an explanation.
IRRIGATION_OPEN_RUN_STATUSES = tuple("planned running".split())
# How soil moisture was judged. Probe and sensor readings are
# volumetric percents at a stated depth; gravimetric is weighed
# and dried, the slow truth the probes are calibrated against.
IRRIGATION_MOISTURE_METHODS = tuple("probe sensor gravimetric".split())
# Leak severity, worst word last in the tuple and first in the
# queue via the rank: a critical leak is water leaving faster
# than the crop receives it, low is a weeping joint to watch.
IRRIGATION_LEAK_SEVERITIES = tuple("low medium high critical".split())
IRRIGATION_LEAK_SEVERITY_RANK: dict[str, int] = {
    "critical": 0,
    "high": 1,
    "medium": 2,
    "low": 3,
}
# A leak is reported open, investigated, repaired, and closed.
# Closing demands a repair note on the record -- what was done,
# not merely that somebody looked -- so a leak closed straight
# from open must carry the note in the closing call itself.
IRRIGATION_LEAK_STATUSES = tuple("open investigating repaired closed".split())
IRRIGATION_LEAK_TRANSITIONS = transitions(
    "open>investigating,repaired,closed investigating>repaired,closed " "repaired>closed closed>"
)
# Leaks still losing water or still owing a repair note.
IRRIGATION_OPEN_LEAK_STATUSES = tuple("open investigating repaired".split())
# A source at or below this share of capacity is low: named in
# reports while there is still time to refill, order, or ration,
# rather than discovered by a run drawing air mid-window.
IRRIGATION_TANK_LOW_PERCENT = 20.0
# An active zone with no moisture reading inside this window is
# unmeasured, not assumed moist: dry-zone reporting separates
# "read dry" from "not read", because the remedies differ.
IRRIGATION_MOISTURE_STALE_DAYS = 7
# An open leak older than this has outlived a weekly inspection
# round; age is stated beside severity in the leak queue.
IRRIGATION_LEAK_STALE_DAYS = 7
# Schedules ending inside this window are named while the next
# regime can still be planned without a dry gap between them.
IRRIGATION_SCHEDULE_ENDING_SOON_DAYS = 7

# Vehicle fleet for collecting missions and field work: missions
# record where the collectors went and permits record that they
# may, but neither records the vehicle that carried them, who was
# licensed to drive it, or whether it was roadworthy that week.
# This domain records the vehicle (kind, seats, payload, odometer,
# service clocks), the driver (licence category and expiry), the
# trip (booked, approved, driven, completed against the odometer),
# the fuel that trip burned, the maintenance jobs that keep the
# vehicle honest, and the roadworthiness inspections that say it
# may go at all.
FLEET_VEHICLE_KINDS = tuple("motorcycle pickup van truck minibus bus".split())
# The licence category each kind demands. Stated as data, never
# inferred from seats or payload at call time: a minibus with two
# seats removed is still a minibus to the licensing authority.
FLEET_REQUIRED_LICENCE: dict[str, str] = {
    "motorcycle": "a",
    "pickup": "b",
    "van": "b",
    "truck": "c",
    "minibus": "d1",
    "bus": "d",
}
# Licence categories a driver may hold, smallest vehicle first
# within each branch. "a" (motorcycle) is its own branch: no car
# or truck category covers it, and it covers nothing else.
FLEET_LICENCE_CATEGORIES = tuple("a b c1 c d1 d".split())
# For each required category, the held categories that satisfy
# it. Higher categories in a branch cover lower ones (a full
# truck licence drives a pickup; a bus licence drives a
# minibus), but branches do not cross: "c" does not drive a
# minibus and "d" does not drive a truck.
FLEET_LICENCE_SATISFIES: dict[str, tuple[str, ...]] = {
    "a": ("a",),
    "b": ("b", "c1", "c", "d1", "d"),
    "c1": ("c1", "c"),
    "c": ("c",),
    "d1": ("d1", "d"),
    "d": ("d",),
}
# What the tank burns. No electric kind: a fuel log in litres
# cannot describe a charge, and pretending otherwise would poison
# the consumption figures. Charging belongs to a later domain.
FLEET_FUEL_TYPES = tuple("diesel petrol hybrid lpg".split())
# A vehicle is active, held in maintenance (workshop, awaiting
# parts, failed inspection), or retired. Maintenance and retired
# both carry a status_reason; returning to active clears it.
# Retired is terminal: a replacement vehicle is a new record, so
# trip and fuel history stays with the machine that earned it.
FLEET_VEHICLE_STATUSES = tuple("active maintenance retired".split())
FLEET_VEHICLE_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)
# Vehicles that may still be inspected, fuelled, or worked on.
FLEET_LIVE_VEHICLE_STATUSES = tuple("active maintenance".split())
# A driver is active, suspended (licence held, medical lapsed,
# under review), or retired from driving. Suspended and retired
# both carry a status_reason; reinstatement clears it. A driver
# whose licence merely expires stays active and is flagged by
# the expiry queue -- expiry is a date, suspension is a decision.
FLEET_DRIVER_STATUSES = tuple("active suspended retired".split())
FLEET_DRIVER_TRANSITIONS = transitions("active>suspended,retired suspended>active,retired retired>")
# Drivers still on the roster for expiry reporting.
FLEET_LIVE_DRIVER_STATUSES = tuple("active suspended".split())
# Why the vehicle is going. Collecting and field work are the
# seed bank's own journeys; delivery and maintenance runs explain
# the kilometres that collected nothing.
FLEET_TRIP_PURPOSES = tuple("collecting field_work delivery maintenance_run training other".split())
# One trip is one booking of one vehicle and one driver over an
# inclusive date window: booked, approved once every gate holds,
# in progress from the start odometer reading, completed against
# the end reading, or cancelled with the reason. Booked and
# approved trips both hold vehicle and driver against overlapping
# windows, endpoints included -- a vehicle returning Monday is
# not free Monday morning.
FLEET_TRIP_STATUSES = tuple("booked approved in_progress completed cancelled".split())
FLEET_TRIP_TRANSITIONS = transitions(
    "booked>approved,cancelled approved>in_progress,cancelled "
    "in_progress>completed completed> cancelled>"
)
# Trips that still hold vehicle and driver against overlap.
FLEET_OPEN_TRIP_STATUSES = tuple("booked approved in_progress".split())
# What kind of work a maintenance job is. Only "service" resets
# the vehicle's service clocks on completion; a brake repair,
# however thorough, is not a service.
FLEET_JOB_KINDS = tuple("service repair tyre brake engine electrical body other".split())
# Job urgency, worst word last in the tuple and first in the
# queue via the rank. An open critical job blocks trip approval:
# critical means the vehicle should not carry collectors, and
# the register says so before the road does.
FLEET_JOB_PRIORITIES = tuple("low normal high critical".split())
FLEET_JOB_PRIORITY_RANK: dict[str, int] = {
    "critical": 0,
    "high": 1,
    "normal": 2,
    "low": 3,
}
# A job is open, in progress at the workshop, completed with
# date and odometer, or cancelled with the reason (duplicate
# report, fault not found, vehicle retired first).
FLEET_JOB_STATUSES = tuple("open in_progress completed cancelled".split())
FLEET_JOB_TRANSITIONS = transitions(
    "open>in_progress,completed,cancelled " "in_progress>completed,cancelled completed> cancelled>"
)
FLEET_OPEN_JOB_STATUSES = tuple("open in_progress".split())
# Inspections that judge whether the vehicle may go: the annual
# roadworthiness test, a pre-mission safety check, and emissions.
# Only roadworthiness gates trips; the others are evidence.
FLEET_INSPECTION_KINDS = tuple("roadworthiness safety emissions".split())
# Pass or fail, nothing between: an advisory pass is a pass with
# defects recorded, a fail is a vehicle that stays in the yard.
# The latest roadworthiness result governs -- a fail supersedes
# an earlier pass however much validity that pass had left.
FLEET_INSPECTION_RESULTS = tuple("pass fail".split())
# A licence (or medical) expiring inside this window joins the
# expiry queue while renewal is still a diary entry, not a
# cancelled mission.
FLEET_LICENCE_WARNING_DAYS = 60
# Roadworthiness expiring inside this window is named while the
# test can still be booked around the collecting calendar.
FLEET_INSPECTION_WARNING_DAYS = 30
# Service falling due inside this many kilometres, or this many
# days, joins the maintenance-due queue before it is overdue.
FLEET_SERVICE_WARNING_KM = 1000
FLEET_SERVICE_WARNING_DAYS = 30
# Driving-hours discipline: no planned day over this many hours
# at the wheel, and no seventh consecutive driving day -- the
# weekly rest is planned, not taken when somebody collapses.
FLEET_MAX_DRIVING_HOURS_PER_DAY = 9.0
FLEET_MAX_CONSECUTIVE_DRIVING_DAYS = 6
# Fuel consumption between full tanks more than this share above
# the vehicle's expected figure is anomalous: leak, siphoning,
# heavy load, or a log entry that belongs to another vehicle.
FLEET_FUEL_ANOMALY_PERCENT = 25.0

# Growing media for the glasshouse and regeneration benches. A recipe
# states what a mix is (ingredient proportions by volume, summing to
# 100 percent), ingredient lots state what the store actually holds,
# and a mixing batch is where the two meet: mixing deducts real lots
# first-expiry-first-out and records the draw, so a bench of seedlings
# can be traced back to the coir bale it grew in. A batch is not
# usable when mixed -- it must pass a heat treatment at a stated
# temperature for a stated time, then a pH/EC quality test inside the
# crop group's band, before allocations may promise it to a bench or
# trial. Failed treatment or quality quarantines the batch instead
# of quietly letting it through.
SUBSTRATE_INGREDIENT_KINDS = tuple(
    "peat coir bark perlite vermiculite sand loam compost grit".split()
)
# Crop groups carry different pH/EC expectations: seedlings scorch at
# a feed strength a salt-tolerant crop shrugs off, and acid-loving
# material sulks at a pH general compost calls perfect. The group is
# chosen on the recipe and snapshotted, via its band, onto each
# quality test.
SUBSTRATE_CROP_GROUPS = tuple("general seedlings acid_loving salt_tolerant orchids".split())
# Acceptable bands per crop group as (ph_min, ph_max, ec_min, ec_max),
# EC in mS/cm by saturated-media extract. Endpoints pass. These are
# house bands for bench media, deliberately narrower than "the plant
# survived": a batch outside them is quarantined for adjustment or
# disposal, not allocated on hope.
SUBSTRATE_CROP_BANDS: dict[str, tuple[float, float, float, float]] = {
    "general": (5.5, 6.5, 0.8, 2.0),
    "seedlings": (5.5, 6.2, 0.5, 1.2),
    "acid_loving": (4.5, 5.5, 0.5, 1.5),
    "salt_tolerant": (6.0, 7.5, 1.5, 3.5),
    "orchids": (5.5, 6.5, 0.3, 1.0),
}
# A recipe is drafted while proportions are argued over, activated
# only when they sum to 100 percent, and retired when the mix is
# superseded. Active recipes are immutable -- changing proportions
# under batches already mixed would rewrite their traceability -- so
# a revised mix is a new recipe. Retiring is terminal and reasoned;
# draft and active carry no status_reason.
SUBSTRATE_RECIPE_STATUSES = tuple("draft active retired".split())
SUBSTRATE_RECIPE_TRANSITIONS = transitions("draft>active,retired active>retired retired>")
# Where media and ingredients sit. Storage is recorded because a
# batch under a leaking gutter and a batch in the dry store age
# differently, and expiry queues are worked by walking to a place.
SUBSTRATE_STORAGE_KINDS = tuple("dry_store glasshouse cold_store outdoor covered_bay".split())
# One delivered lot of one ingredient. Available lots feed mixing,
# first-expiry-first-out; quarantined lots (wet, contaminated, pest
# signs) are held out with the reason; depleted is arithmetic, set
# when mixing or a stock correction takes the remainder to zero and
# carrying no reason; expired and retired are reasoned endings.
# status_reason is therefore present exactly for quarantined,
# expired, and retired, and the schema CHECK says so.
SUBSTRATE_INGREDIENT_LOT_STATUSES = tuple("available quarantined depleted expired retired".split())
SUBSTRATE_INGREDIENT_LOT_TRANSITIONS = transitions(
    "available>quarantined,depleted,expired,retired "
    "quarantined>available,expired,retired "
    "depleted>available,retired expired>retired retired>"
)
# A mixed batch: mixed (untreated), treated (heat run passed, quality
# test still owed), ready (quality passed, allocatable), quarantined
# (failed treatment or quality, or held by hand -- reason always),
# expired and disposed (reasoned endings). Rework returns a
# quarantined batch to mixed for adjustment and retreatment; nothing
# leaves expired except disposal. status_reason is present exactly
# for quarantined, expired, and disposed.
SUBSTRATE_BATCH_STATUSES = tuple("mixed treated ready quarantined expired disposed".split())
SUBSTRATE_BATCH_TRANSITIONS = transitions(
    "mixed>treated,quarantined,expired,disposed "
    "treated>ready,quarantined,expired,disposed "
    "ready>treated,quarantined,expired,disposed "
    "quarantined>mixed,treated,expired,disposed "
    "expired>disposed disposed>"
)
# Batches that still owe work or may still be allocated; quality
# grading and the expiry queues read this set.
SUBSTRATE_LIVE_BATCH_STATUSES = tuple("mixed treated ready quarantined".split())
# Heat treatments. Steam sterilisation aims to kill nearly
# everything; pasteurisation deliberately stops short, because
# cooking media past the mid-80s releases manganese and ammonia that
# damage seedlings worse than the fungi would have. Solarisation is
# the slow outdoor option, judged at core temperature.
SUBSTRATE_TREATMENT_METHODS = tuple(
    "steam_sterilisation pasteurisation solarisation hot_water".split()
)
# Pass thresholds per method as (min_temp_c, max_temp_c, min_minutes),
# max None where hotter is merely wasteful, not harmful. A completed
# run outside its window fails: too cool or too short leaves pathogens
# alive, too hot in pasteurisation cooks the chemistry. The run
# record keeps the measured temperature and duration either way.
SUBSTRATE_TREATMENT_THRESHOLDS: dict[str, tuple[float, float | None, int]] = {
    "steam_sterilisation": (100.0, None, 30),
    "pasteurisation": (70.0, 85.0, 30),
    "solarisation": (45.0, None, 240),
    "hot_water": (80.0, 90.0, 10),
}
# One treatment run against one batch: planned, then completed inside
# its threshold window, or failed/cancelled with the reason. A run
# that completes below threshold is recorded failed with the measured
# figures in the reason, and quarantines its batch.
SUBSTRATE_TREATMENT_STATUSES = tuple("planned completed failed cancelled".split())
SUBSTRATE_TREATMENT_TRANSITIONS = transitions(
    "planned>completed,failed,cancelled completed> failed> cancelled>"
)
# Where a ready batch is promised: a bench, a trial, a regeneration
# plot, or the glasshouse/nursery floor generally. Destination is a
# kind plus a free-text code matching the bench sign, not a foreign
# key into glasshouse or trial registers.
SUBSTRATE_DESTINATION_KINDS = tuple("bench trial regeneration glasshouse nursery".split())
# One allocation reserves volume from one ready batch. Allocated and
# used volume both count against the batch; returned and cancelled
# release it, with the reason kept. closed_reason is present exactly
# for returned and cancelled.
SUBSTRATE_ALLOCATION_STATUSES = tuple("allocated used returned cancelled".split())
SUBSTRATE_ALLOCATION_TRANSITIONS = transitions(
    "allocated>used,returned,cancelled used> returned> cancelled>"
)
# Allocations still holding batch volume against other promises.
SUBSTRATE_HOLDING_ALLOCATION_STATUSES = tuple("allocated used".split())
# Recipe proportions must land within this many percentage points of
# 100 to activate: a third each of three ingredients is 33.33 thrice,
# and refusing that mix over 0.01 would teach staff to lie a figure.
SUBSTRATE_RECIPE_TOTAL_TOLERANCE = 0.01
# An available ingredient lot at or below this share of its delivered
# volume is low: named while reordering is still cheap, not when a
# mixing batch discovers the bale is mostly air.
SUBSTRATE_LOT_LOW_PERCENT = 20.0
# Lots and batches expiring inside this window join the warning
# queues while they can still be used first or planned around.
SUBSTRATE_EXPIRY_WARNING_DAYS = 14
# A ready batch whose latest passing quality test is older than this
# is stale evidence: pH drifts as media sits, so allocation queues
# name it for retest rather than trusting last month's numbers.
SUBSTRATE_QUALITY_STALE_DAYS = 30


# Crop groups a seed production field is grown for. The group is
# chosen on the field, may be overridden on a panel (a field being
# judged for next season's crop), and selects the interpretation
# bands the panel is flagged against.
SOIL_CROP_GROUPS = tuple(
    "cereals pulses oilseeds vegetables root_tubers forage fibre general".split()
)
# Core analytes every panel must report, in report order. pH and EC
# are soil reaction and salinity; organic matter is the carbon
# engine; nitrogen, phosphorus, and potassium are the macronutrient
# triad seed crops are fed on.
SOIL_CORE_ANALYTES = tuple(
    "ph ec_ds_m organic_matter_percent nitrogen_mg_kg" " phosphorus_mg_kg potassium_mg_kg".split()
)
# Secondary and micronutrients a comprehensive suite adds. They are
# optional on a panel (None means not measured, never zero) and are
# flagged against the shared micro bands below rather than a
# crop-group snapshot, because deficiency thresholds for these move
# far less between crop groups than pH or nitrogen demand does.
SOIL_MICRO_ANALYTES = tuple(
    "calcium_mg_kg magnesium_mg_kg sulphur_mg_kg zinc_mg_kg"
    " boron_mg_kg iron_mg_kg manganese_mg_kg copper_mg_kg".split()
)
SOIL_ANALYTES = SOIL_CORE_ANALYTES + SOIL_MICRO_ANALYTES
# Units stated once so reports, guidance, and the CLI never argue
# about whether phosphorus is mg/kg or kg/ha. Extractable nutrients
# are mg/kg of dry soil; EC is dS/m in a 1:5 soil-water extract.
SOIL_ANALYTE_UNITS: dict[str, str] = {
    "ph": "pH units (1:2.5 soil-water)",
    "ec_ds_m": "dS/m (1:5 extract)",
    "organic_matter_percent": "% by loss on ignition",
    "nitrogen_mg_kg": "mg/kg mineral N",
    "phosphorus_mg_kg": "mg/kg Olsen P",
    "potassium_mg_kg": "mg/kg exchangeable K",
    "calcium_mg_kg": "mg/kg exchangeable Ca",
    "magnesium_mg_kg": "mg/kg exchangeable Mg",
    "sulphur_mg_kg": "mg/kg sulphate S",
    "zinc_mg_kg": "mg/kg DTPA Zn",
    "boron_mg_kg": "mg/kg hot-water B",
    "iron_mg_kg": "mg/kg DTPA Fe",
    "manganese_mg_kg": "mg/kg DTPA Mn",
    "copper_mg_kg": "mg/kg DTPA Cu",
}
# Interpretation bands per crop group as (low, high) per core
# analyte; endpoints are in range. These are house bands for seed
# production -- deliberately narrower than "the crop survived":
# a seed crop short of potassium lodges and fills poorly, and a
# vegetable seed crop on salty soil germinates unevenly, so the
# band is where seed quality is made, not where plants die. The
# band is snapshotted onto each panel, so revising a band never
# rewrites a historical verdict.
SOIL_ANALYTE_BANDS: dict[str, dict[str, tuple[float, float]]] = {
    "cereals": {
        "ph": (6.0, 7.5),
        "ec_ds_m": (0.2, 1.5),
        "organic_matter_percent": (2.0, 6.0),
        "nitrogen_mg_kg": (20.0, 60.0),
        "phosphorus_mg_kg": (15.0, 40.0),
        "potassium_mg_kg": (120.0, 300.0),
    },
    "pulses": {
        "ph": (6.0, 7.8),
        "ec_ds_m": (0.2, 1.2),
        "organic_matter_percent": (2.0, 6.0),
        "nitrogen_mg_kg": (10.0, 40.0),
        "phosphorus_mg_kg": (15.0, 40.0),
        "potassium_mg_kg": (120.0, 300.0),
    },
    "oilseeds": {
        "ph": (6.0, 7.5),
        "ec_ds_m": (0.2, 1.8),
        "organic_matter_percent": (1.8, 5.5),
        "nitrogen_mg_kg": (20.0, 55.0),
        "phosphorus_mg_kg": (15.0, 40.0),
        "potassium_mg_kg": (120.0, 320.0),
    },
    "vegetables": {
        "ph": (6.0, 7.0),
        "ec_ds_m": (0.3, 1.2),
        "organic_matter_percent": (2.5, 7.0),
        "nitrogen_mg_kg": (30.0, 80.0),
        "phosphorus_mg_kg": (25.0, 60.0),
        "potassium_mg_kg": (180.0, 400.0),
    },
    "root_tubers": {
        "ph": (5.5, 7.0),
        "ec_ds_m": (0.2, 1.0),
        "organic_matter_percent": (2.0, 6.0),
        "nitrogen_mg_kg": (20.0, 60.0),
        "phosphorus_mg_kg": (20.0, 50.0),
        "potassium_mg_kg": (180.0, 400.0),
    },
    "forage": {
        "ph": (5.8, 7.5),
        "ec_ds_m": (0.2, 2.0),
        "organic_matter_percent": (2.0, 7.0),
        "nitrogen_mg_kg": (15.0, 50.0),
        "phosphorus_mg_kg": (12.0, 35.0),
        "potassium_mg_kg": (100.0, 300.0),
    },
    "fibre": {
        "ph": (6.0, 8.0),
        "ec_ds_m": (0.3, 2.5),
        "organic_matter_percent": (1.5, 5.0),
        "nitrogen_mg_kg": (20.0, 60.0),
        "phosphorus_mg_kg": (15.0, 40.0),
        "potassium_mg_kg": (150.0, 350.0),
    },
    "general": {
        "potassium_mg_kg": (120.0, 300.0),
        "phosphorus_mg_kg": (15.0, 40.0),
        "nitrogen_mg_kg": (20.0, 60.0),
        "organic_matter_percent": (2.0, 6.0),
        "ec_ds_m": (0.2, 1.5),
        "ph": (6.0, 7.5),
    },
}
# Shared bands for secondary and micronutrients as (low, high) in
# mg/kg. Boron's window is famously narrow -- deficiency and
# toxicity sit close together -- so its high bound matters as much
# as its low one; iron and manganese highs flag waterlogged,
# reducing conditions more than a feeding problem.
SOIL_MICRO_BANDS: dict[str, tuple[float, float]] = {
    "calcium_mg_kg": (800.0, 4000.0),
    "magnesium_mg_kg": (80.0, 400.0),
    "sulphur_mg_kg": (8.0, 40.0),
    "zinc_mg_kg": (0.8, 5.0),
    "boron_mg_kg": (0.5, 2.0),
    "iron_mg_kg": (4.0, 50.0),
    "manganese_mg_kg": (2.0, 30.0),
    "copper_mg_kg": (0.5, 5.0),
}
# Soil texture classes as the field crew names them. Texture
# travels with the field because the same potassium figure means
# different reserves in a sand and in a clay.
SOIL_TEXTURES = tuple("sand loamy_sand sandy_loam loam silt_loam clay_loam clay peat".split())
# How the field is watered; salinity interpretation is meaningless
# without knowing whether salts arrive by irrigation and leave by
# drainage or simply accumulate under rainfed cropping.
SOIL_IRRIGATION_KINDS = tuple("rainfed flood drip sprinkler furrow none".split())
# A production field: active (in the seed rotation), resting
# (fallow or cover-cropped, still sampled), retired (out of seed
# production for good, reason kept). Retired fields refuse new
# samples, plans, and schedules; their history stays readable.
SOIL_FIELD_STATUSES = tuple("active resting retired".split())
SOIL_FIELD_TRANSITIONS = transitions("active>resting,retired resting>active,retired retired>")
SOIL_LIVE_FIELD_STATUSES = tuple("active resting".split())
# Why a sample was taken. Baseline opens a field's record, routine
# keeps it current, diagnostic chases a visible problem, resample
# answers a schedule, and verification proves an amendment worked.
SOIL_SAMPLE_KINDS = tuple("baseline routine diagnostic resample verification".split())
# Moisture at sampling, because a sample pulled from saturated soil
# after irrigation reads nitrogen and EC differently from one
# pulled at field capacity, and the panel deserves that context.
SOIL_MOISTURE_CONDITIONS = tuple("dry moist field_capacity saturated frozen".split())
# One composite sample: collected in the field, received at the
# lab, in_analysis while its batch runs, reported once the batch
# completes with its panel recorded, rejected when the lab refuses
# it (unlabelled, contaminated, too little soil -- reason kept),
# archived when the retained portion is finally discarded.
# status_reason is present exactly for rejected.
SOIL_SAMPLE_STATUSES = tuple("collected received in_analysis reported rejected archived".split())
SOIL_SAMPLE_TRANSITIONS = transitions(
    "collected>received,rejected "
    "received>in_analysis,rejected,archived "
    "in_analysis>received,reported,rejected "
    "reported>archived rejected>archived archived>"
)
# Laboratory suites a batch may run. Basic is pH/EC/organic matter
# only in spirit, but every panel still records the core six --
# the suite names the bench protocol and price, not a licence to
# leave nitrogen blank. Comprehensive adds the micronutrients;
# salinity adds the EC-focused workup for suspect fields.
SOIL_LAB_SUITES = tuple("basic standard comprehensive salinity".split())
# One laboratory run: planned with its samples assigned, running
# once the bench starts, completed only when every assigned sample
# has a panel, failed when the run breaks down (samples return to
# received for a fresh batch), cancelled before it starts.
# closed_reason is present exactly for failed and cancelled.
SOIL_BATCH_STATUSES = tuple("planned running completed failed cancelled".split())
SOIL_BATCH_TRANSITIONS = transitions(
    "planned>running,failed,cancelled running>completed,failed " "completed> failed> cancelled>"
)
# One nutrient panel: recorded by the analyst, verified by a
# second person who is not the analyst, superseded when a rerun
# replaces it (reason kept). Only a verified panel may carry an
# amendment plan or verify one; an unverified panel is evidence
# still being checked, not a basis for spending money.
SOIL_PANEL_STATUSES = tuple("recorded verified superseded".split())
SOIL_PANEL_TRANSITIONS = transitions("recorded>verified,superseded verified>superseded superseded>")
# Amendment materials a plan line may prescribe. Leaching and
# drainage are lines too: excess salt is cured by water and
# drainage, not by a bag, and the plan should say so in the same
# list as the lime.
SOIL_AMENDMENT_KINDS = tuple(
    "lime dolomitic_lime gypsum elemental_sulphur compost manure"
    " cover_crop nitrogen_fertiliser phosphate_fertiliser"
    " potash_fertiliser zinc_sulphate borax epsom_salt"
    " leaching_irrigation drainage_work".split()
)
# How a line is applied; banded phosphate and broadcast phosphate
# at the same rate are different recommendations.
SOIL_AMENDMENT_METHODS = tuple("broadcast incorporated banded foliar fertigation surface".split())
# What a line is trying to move: one analyte, or soil structure
# where the prescription is organic matter and tilth rather than
# a single number.
SOIL_TARGET_ANALYTES = (*SOIL_ANALYTES, "structure")
# One amendment plan against one verified panel: drafted while
# lines are argued over, approved when the lines and cost are
# settled, applied once the material is on the field, verified
# when a later verified panel from the same field proves the
# ground answered, cancelled with the reason. Lines change only
# in draft; an approved plan is a spending commitment.
SOIL_PLAN_STATUSES = tuple("draft approved applied verified cancelled".split())
SOIL_PLAN_TRANSITIONS = transitions(
    "draft>approved,cancelled approved>applied,cancelled " "applied>verified verified> cancelled>"
)
SOIL_OPEN_PLAN_STATUSES = tuple("draft approved applied".split())
# One resampling obligation: scheduled with a due date, completed
# by naming the sample that answered it, missed when the season
# passed without sampling (reason kept), cancelled when the field
# left the rotation. Overdue is judged by date against today,
# never stored as a status somebody must remember to set.
SOIL_SCHEDULE_STATUSES = tuple("scheduled completed missed cancelled".split())
SOIL_SCHEDULE_TRANSITIONS = transitions(
    "scheduled>completed,missed,cancelled completed> missed> cancelled>"
)
# A composite sample built from fewer cores than this is named in
# quality grading: one core beside the gate describes the gate,
# not the field. Fifteen to twenty cores is the usual discipline.
SOIL_MIN_CORES_RECOMMENDED = 15
# A verified panel older than this is stale evidence for a seed
# crop decision; fields join the no-recent-panel queue while
# resampling is still a diary entry, not a missed season.
SOIL_PANEL_STALE_DAYS = 365
# A batch still planned or running this many days past its planned
# date is overdue at the bench; seed sowing dates do not wait for
# a laboratory queue nobody is watching.
SOIL_TURNAROUND_WARNING_DAYS = 14
# Resampling due inside this window joins the due queue while the
# field crew can still plan the walk.
SOIL_DUE_WARNING_DAYS = 30
