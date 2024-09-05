"""Operations-era domain vocabularies, split from declarations.py.

Processing through herbarium vouchers: the closed sets the later
operations modules draw from. declarations.py re-exports every name
here, so callers keep one vocabulary home (``declarations.X``) and
the schema/CLI/validation layers cannot drift from each other.
"""

from sementa.declarations import transitions

# Seed classes in generation order, strictest first. The order is
# the downgrade ladder: a decision may award the class asked for
# or any class after it, never one before it, because no amount of
# paperwork promotes seed a generation.
CERT_SEED_CLASSES = tuple(["pre_basic", "basic", "certified"])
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
    ["cereals", "pulses", "oilseeds", "vegetables", "root_tubers", "forage", "fibre", "general"]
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
CERT_SCHEME_STATUSES = tuple(["draft", "active", "suspended", "retired"])
CERT_SCHEME_TRANSITIONS = transitions(
    "draft>active,retired active>suspended,retired suspended>active,retired retired>"
)
# An application is drafted, submitted (the decision clock
# starts), in progress once evidence arrives, and decided by a
# decision record. Withdrawn and expired are the applicant-side
# and clock-side endings; an overturned appeal returns a decided
# application to in_progress for a fresh decision.
CERT_APPLICATION_STATUSES = tuple(
    ["draft", "submitted", "in_progress", "decided", "withdrawn", "expired"]
)
CERT_APPLICATION_TRANSITIONS = transitions(
    "draft>submitted,withdrawn submitted>in_progress,decided,withdrawn,expired"
    " in_progress>decided,withdrawn,expired decided>in_progress"
    " withdrawn> expired>"
)
CERT_APPLICATION_OPEN_STATUSES = tuple(["draft", "submitted", "in_progress"])
# Field inspections are timed to the crop: before flowering
# (isolation and volunteers), at flowering (off-types show their
# flowers), and before harvest (weeds, disease, lodging).
CERT_INSPECTION_KINDS = tuple(["pre_flowering", "flowering", "pre_harvest"])
# Evidence -- inspections and lab tests alike -- is recorded,
# verified by a second person, or superseded by a rerun with the
# reason kept. Only verified evidence carries a decision.
CERT_EVIDENCE_STATUSES = tuple(["recorded", "verified", "superseded"])
CERT_EVIDENCE_TRANSITIONS = transitions(
    "recorded>verified,superseded verified>superseded superseded>"
)
CERT_VERDICTS = tuple(["pass", "fail"])
# A decision certifies at the requested class, downgrades to a
# lower class the evidence meets, or rejects. It stands issued,
# is appealed (labels frozen meanwhile), and is superseded when
# an appeal overturns it; a superseded decision is history, never
# edited back to life.
CERT_DECISION_KINDS = tuple(["certify", "downgrade", "reject"])
CERT_FAVOURABLE_DECISIONS = tuple(["certify", "downgrade"])
CERT_DECISION_STATUSES = tuple(["issued", "appealed", "superseded"])
CERT_DECISION_TRANSITIONS = transitions(
    "issued>appealed,superseded appealed>issued,superseded superseded>"
)
# Labels are official (authority-issued, class-coloured) or
# supplier labels printed under licence. A batch is issued in a
# serial range, partly voided as labels spoil or lots shrink,
# fully voided, or exhausted by use; counts, not deletions, tell
# the story.
CERT_LABEL_KINDS = tuple(["official", "supplier"])
CERT_LABEL_STATUSES = tuple(["issued", "partially_voided", "voided", "exhausted"])
CERT_LABEL_TRANSITIONS = transitions(
    "issued>partially_voided,voided,exhausted partially_voided>voided,exhausted voided> exhausted>"
)
# An appeal is lodged inside the window, taken under review by a
# reviewer who did not decide, and upheld, overturned, or
# withdrawn. Overturning is the only road back to a fresh
# decision; there is no quiet edit.
CERT_APPEAL_STATUSES = tuple(["lodged", "under_review", "upheld", "overturned", "withdrawn"])
CERT_APPEAL_TRANSITIONS = transitions(
    "lodged>under_review,withdrawn under_review>upheld,overturned,withdrawn"
    " upheld> overturned> withdrawn>"
)
CERT_APPEAL_OPEN_STATUSES = tuple(["lodged", "under_review"])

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
    [
        "variety_mixture",
        "species_mixture",
        "lot_consolidation",
        "formulated_coating",
        "restoration_mix",
    ]
)
# Why the blended lot exists. Purpose gates nothing by itself; it
# is stated so reports can separate commercial production from
# conservation distribution and research trials, whose tolerance
# for a failed homogeneity gate should differ in conversation
# even where the arithmetic is the same.
BLEND_PURPOSES = tuple(
    [
        "commercial_sowing",
        "conservation_distribution",
        "research_trial",
        "restoration",
        "certified_production",
        "internal_stock",
    ]
)
# The part a component plays. Primary and secondary components
# carry the formulation's identity; a companion is sown alongside
# for agronomy; filler bulks a tiny-seeded lot to a sowable
# weight; carrier is the inert matrix of a formulated coating.
# Roles are stated, never inferred from proportion, because a
# 5 percent primary and a 5 percent filler are different claims.
BLEND_COMPONENT_ROLES = tuple(["primary", "secondary", "companion", "filler", "carrier"])
# A component lot is usable only while the lots module calls it
# live: available or reserved, with seed still counted in it.
# Depleted and discarded lots refuse at recipe activation, at
# run creation, and again at run start, because a lot can be
# drawn down between the recipe and the run.
BLEND_USABLE_LOT_STATUSES = tuple(["available", "reserved"])

# A recipe is drafted (components and proportions editable),
# activated once its proportions sum to 100 over at least two
# usable component lots (then frozen), suspended when a component
# lot is questioned, reinstated, or retired once no open run
# depends on it. A changed formulation is a new recipe.
BLEND_RECIPE_STATUSES = tuple(["draft", "active", "suspended", "retired"])
BLEND_RECIPE_TRANSITIONS = transitions(
    "draft>active,retired active>suspended,retired suspended>active,retired retired>"
)
# A component is included in the formulation or removed from it
# while the recipe is draft, reason kept. Removal is a status,
# never a delete, so a recipe's drafting history stays readable;
# a removed lot may be re-included in draft with a fresh
# proportion.
BLEND_COMPONENT_STATUSES = tuple(["included", "removed"])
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
    ["planned", "in_progress", "blended", "quarantined", "released", "rejected", "cancelled"]
)
BLEND_RUN_TRANSITIONS = transitions(
    "planned>in_progress,cancelled"
    " in_progress>blended,quarantined,cancelled"
    " blended>released,quarantined,rejected,in_progress"
    " quarantined>in_progress,rejected"
    " released>blended rejected>blended cancelled>"
)
BLEND_RUN_OPEN_STATUSES = tuple(["planned", "in_progress", "blended", "quarantined"])
# A draw is seeded planned when its run is created, recorded
# with the weight actually drawn from the component lot, or
# superseded by a corrected draw with the reason kept. Only a
# recorded draw in the run's current round counts toward
# completion; a planned draw is a promise, not seed moved.
BLEND_DRAW_STATUSES = tuple(["planned", "recorded", "superseded"])
BLEND_DRAW_TRANSITIONS = transitions("planned>recorded,superseded recorded>superseded superseded>")
# Where in the run a homogeneity sample was taken. Samples must
# span the run -- start, middle, and end at least in spirit --
# because a blend that is uniform only where it was sampled is
# the failure homogeneity testing exists to catch.
BLEND_SAMPLE_POINTS = tuple(
    ["start", "quarter", "middle", "three_quarter", "end", "discharge", "retained"]
)
# Samples are recorded, verified by a second person, or
# superseded by a resample with the reason kept. Only verified
# samples in the current round carry the homogeneity gate.
BLEND_SAMPLE_STATUSES = tuple(["recorded", "verified", "superseded"])
BLEND_SAMPLE_TRANSITIONS = transitions(
    "recorded>verified,superseded verified>superseded superseded>"
)
BLEND_VERDICTS = tuple(["pass", "fail"])
# A release decision releases the blended lot for its stated
# purpose, quarantines it for a further round or investigation,
# or rejects it. It stands issued until superseded with a
# reason, which returns the run to blended for a fresh decision;
# there is no quiet edit of a release that lost.
BLEND_RELEASE_DECISIONS = tuple(["release", "quarantine", "reject"])
BLEND_RELEASE_STATUSES = tuple(["issued", "superseded"])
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
]
