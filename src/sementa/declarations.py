"""Domain vocabularies: the closed sets every status field draws from.

These tuples are the single home for each vocabulary. The schema
mirrors them in CHECK constraints, the CLI builds its choices from
them, and validation refuses anything outside them, so a status can
never exist in one layer and be unknown in another.
"""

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

MISSION_SITE_STATUSES = ("planned", "visited", "skipped")
MISSION_PARTICIPANT_ROLES = ("lead", "collector", "driver", "local_guide", "specialist")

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
# Lots that still hold distributable seed; depleted/discarded do not.
LIVE_LOT_STATUSES = ("available", "reserved")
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

RECIPIENT_TYPES = ("institution", "researcher", "breeder", "farmer_organisation", "company")
RECIPIENT_STATUSES = ("active", "suspended")
DISTRIBUTION_PURPOSES = ("research", "breeding", "conservation", "education", "commercial")
REQUEST_STATUSES = (
    "draft",
    "submitted",
    "approved",
    "shipped",
    "received",
    "rejected",
    "cancelled",
)
REQUEST_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "draft": ("submitted", "cancelled"),
    "submitted": ("approved", "rejected", "cancelled"),
    "approved": ("shipped", "cancelled"),
    "shipped": ("received",),
    "received": (),
    "rejected": (),
    "cancelled": (),
}
MTA_STATUSES = ("none", "pending", "signed")
# A shipment is the physical parcel behind an approved request:
# dispatched with the carrier, then tracked to delivery, return,
# or loss. Delivered is terminal and moves the request to received.
SHIPMENT_STATUSES = ("dispatched", "in_transit", "delivered", "returned", "lost")
SHIPMENT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "dispatched": ("in_transit", "delivered", "returned", "lost"),
    "in_transit": ("delivered", "returned", "lost"),
    "delivered": (),
    "returned": (),
    "lost": (),
}
PAYMENT_STATUSES = ("unpaid", "paid", "waived")


REGENERATION_REASONS = (
    "low_viability",
    "low_stock",
    "initial_multiplication",
    "safety_duplication",
    "characterization",
)
REGENERATION_STATUSES = ("planned", "sown", "growing", "harvested", "failed", "cancelled")
REGENERATION_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("sown", "cancelled"),
    "sown": ("growing", "failed"),
    "growing": ("harvested", "failed"),
    "harvested": (),
    "failed": (),
    "cancelled": (),
}
ISOLATION_METHODS = ("none", "distance", "cage", "bagging", "temporal")
# Minimum established plants at harvest per mating system. Outcrossing
# material bottlenecks fastest, so it carries the largest floor.
MINIMUM_REGENERATION_POPULATION: dict[str, int] = {
    "selfing": 10,
    "apomictic": 10,
    "mixed": 30,
    "unknown": 30,
    "outcrossing": 50,
}

TRAIT_TYPES = ("quantitative", "qualitative")

QUARANTINE_REASONS = ("pest", "disease", "weed_seed", "documentation", "unknown")
QUARANTINE_STATUSES = ("open", "inspection", "treatment", "cleared", "condemned")
INSPECTION_METHODS = ("visual", "laboratory", "xray", "grow_out")
INSPECTION_RESULTS = ("negative", "positive", "inconclusive")
TREATMENT_TYPES = ("fumigation", "heat", "cold", "chemical", "cleaning")
CERTIFICATE_STATUSES = ("issued", "revoked")

DEPOSIT_STATUSES = ("planned", "shipped", "stored", "verified", "returned", "lost", "cancelled")
DEPOSIT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("shipped", "cancelled"),
    "shipped": ("stored", "lost", "returned"),
    "stored": ("verified", "lost", "returned"),
    "verified": ("lost", "returned"),
    "returned": (),
    "lost": (),
    "cancelled": (),
}

PERMIT_TYPES = ("collecting", "import", "export", "research")
PERMIT_STATUSES = ("active", "suspended", "revoked")
INVOICE_STATUSES = ("draft", "issued", "partially_paid", "paid", "void")
PAYMENT_METHODS = ("bank_transfer", "card", "cash", "cheque")

ALERT_SEVERITIES = ("warning", "critical")
READING_SEVERITIES = ("ok", "warning", "critical")

HEALTH_TEST_METHODS = ("blotter", "agar", "pcr", "visual", "grow_out")
HEALTH_RESULTS = ("positive", "negative", "inconclusive")
# 'none' records the untreated control arm a treatment is compared
# against; it is data, not the absence of a record.
DORMANCY_METHODS = (
    "scarification",
    "stratification",
    "smoke",
    "heat",
    "chemical",
    "leaching",
    "light",
    "none",
)

OPERATOR_ROLES = ("curator", "technician", "viewer", "admin")
OPERATOR_STATUSES = ("active", "suspended")
# Roles allowed privileged decisions: distribution approval,
# quarantine clearance/condemnation, lot discard, invoice void,
# accession deaccession, and payment waiver.
OPERATOR_PRIVILEGED_ROLES = ("curator", "admin")

INVENTORY_AUDIT_STATUSES = ("planned", "counting", "completed", "cancelled")
INVENTORY_AUDIT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("counting", "cancelled"),
    "counting": ("completed", "cancelled"),
    "completed": (),
    "cancelled": (),
}
# 'unresolved' is the state every counted variance starts in; the
# other three are decisions recorded by resolve_variance.
AUDIT_COUNT_RESOLUTIONS = ("unresolved", "accepted", "adjusted", "recount")

# Partner agreements: the signed instruments behind donor, recipient,
# and partner-site relationships. The party kinds name which registry
# the counterparty lives in; kinds name what the instrument governs.
AGREEMENT_PARTY_KINDS = ("donor", "recipient", "partner_site")
AGREEMENT_KINDS = (
    "material_transfer",
    "collecting",
    "exchange",
    "safety_duplication",
    "data_sharing",
    "research",
)
PARTNER_AGREEMENT_STATUSES = ("draft", "signed", "expired", "terminated")
PARTNER_AGREEMENT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "draft": ("signed", "terminated"),
    "signed": ("expired", "terminated"),
    "expired": (),
    "terminated": (),
}

VIABILITY_GROUPINGS = ("method", "purpose", "analyst", "storage_behaviour", "family")
OPERATOR_CHECK_ACTIONS = ("read", "mutate", "privileged", "admin")

# Work-queue tasks: generated from the collection's own due lists
# (retests, regeneration, verifications, renewals, counts) or added
# by hand. Priority derives from how overdue the work already is.
TASK_KINDS = (
    "viability_retest",
    "regeneration",
    "health_retest",
    "safety_verification",
    "agreement_renewal",
    "permit_renewal",
    "inventory_count",
    "manual",
)
TASK_PRIORITIES = ("low", "normal", "high", "critical")
TASK_STATUSES = ("open", "in_progress", "done", "cancelled")
TASK_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "open": ("in_progress", "done", "cancelled"),
    "in_progress": ("open", "done", "cancelled"),
    "done": (),
    "cancelled": (),
}
TASK_ENTITY_KINDS = (
    "seed_lot",
    "accession",
    "safety_deposit",
    "partner_agreement",
    "permit",
    "inventory_audit",
    "none",
)

# Seed processing: cleaning, drying, sorting, treatment, and
# packaging batches between harvest/intake and storage. Drying has a
# moisture target because base storage assumes dry seed; cleaning
# and sorting are judged by purity gain against yield loss.
PROCESSING_STEPS = ("cleaning", "drying", "sorting", "treatment", "packaging")
PROCESSING_STATUSES = ("planned", "in_progress", "completed", "failed")
PROCESSING_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("in_progress", "failed"),
    "in_progress": ("completed", "failed"),
    "completed": (),
    "failed": (),
}
DRYING_TARGET_MOISTURE = 8.0

# Equipment registry and calibration. Processing batches record
# equipment by name; the registry gives that name a status and a
# calibration clock, so a dryer running past its calibration due
# date is visible before its moisture readings are trusted.
EQUIPMENT_KINDS = (
    "dryer",
    "cleaner",
    "sorter",
    "balance",
    "germinator",
    "chamber_sensor",
    "freezer",
    "other",
)
EQUIPMENT_STATUSES = ("active", "maintenance", "retired")
CALIBRATION_RESULTS = ("pass", "adjusted", "fail")

# A synonym name pointing at the accepted taxon: homotypic (same type
# specimen), heterotypic (different type, judged same taxon), or a
# misapplied name used in error for this material.
SYNONYM_KINDS = ("homotypic", "heterotypic", "misapplied")

# Risk register vocabularies: hazards a seed bank actually plans
# against, the scope a risk attaches to, and its lifecycle.
RISK_CATEGORIES = (
    "equipment_failure",
    "power_loss",
    "fire",
    "flood",
    "pest",
    "disease",
    "funding",
    "staffing",
    "permit_lapse",
    "genetic_erosion",
    "data_loss",
    "supply_chain",
)
RISK_SCOPES = ("collection", "chamber", "accession", "partner_site", "equipment")
RISK_STATUSES = ("open", "mitigating", "monitored", "closed")
RISK_ACTION_STATUSES = ("open", "done", "dropped")

# Origin-environment vocabularies for site profiles. Soil and land
# use are closed so envelope and coverage reports group cleanly;
# free-text detail belongs in profile notes.
SOIL_TYPES = (
    "clay",
    "silt",
    "sand",
    "loam",
    "clay_loam",
    "sandy_loam",
    "peat",
    "chalk",
    "volcanic",
    "saline",
    "unknown",
)
LAND_USES = (
    "cropland",
    "grassland",
    "forest",
    "shrubland",
    "wetland",
    "desert",
    "urban",
    "protected",
    "fallow",
    "unknown",
)
PROFILE_SOURCES = (
    "field_observation",
    "climate_database",
    "soil_survey",
    "literature",
    "estimated",
)

# Operator competencies: assessed skills tied to operations. Level
# order matters -- an assessor may sign off others, a trainee may
# only work supervised, and expired assessments stop counting.
COMPETENCIES = (
    "viability_testing",
    "seed_health_testing",
    "seed_processing",
    "quarantine_inspection",
    "distribution_approval",
    "shipment_dispatch",
    "chamber_monitoring",
    "inventory_audit",
    "regeneration",
    "equipment_calibration",
    "data_import",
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
COMPLIANCE_STANDARDS = (
    "base_storage",
    "cryo_backup",
    "seed_moisture",
    "viability",
    "safety_duplication",
    "minimum_quantity",
    "documentation",
    "regeneration_population",
)
BASE_MOISTURE_CEILING = 8.0
MINIMUM_ACCESSION_SEEDS = 1500

# Distribution feedback: recipient reports in stages after
# shipment -- arrival condition, growing performance, final use.
FEEDBACK_STAGES = ("arrival", "growing", "final")
FEEDBACK_CONDITIONS = ("good", "damaged", "poor", "not_received")
FEEDBACK_OUTCOMES = (
    "not_yet_used",
    "research",
    "breeding",
    "conservation",
    "education",
    "commercial",
    "failed",
)

# Herbarium vouchers: the pressed specimens that anchor an
# accession's identity. Type status follows the nomenclatural code;
# a voucher on loan is physically absent, so loan state and voucher
# status move together and neither is edited independently.
VOUCHER_STATUSES = ("unmounted", "mounted", "on_loan", "damaged", "lost", "deaccessioned")
VOUCHER_TYPE_STATUSES = (
    "none",
    "holotype",
    "isotype",
    "paratype",
    "lectotype",
    "neotype",
    "topotype",
)
DETERMINATION_CONFIDENCES = ("certain", "probable", "possible")
VOUCHER_LOAN_STATUSES = ("out", "returned", "lost")
VOUCHER_LOAN_PURPOSES = ("identification", "research", "exhibition", "imaging", "exchange")
VOUCHER_CONDITIONS = ("good", "damaged", "poor", "lost")
# A determination older than this is stale evidence: taxonomy moves,
# and a sheet named decades ago may no longer carry the accepted name.
DETERMINATION_STALE_YEARS = 25
