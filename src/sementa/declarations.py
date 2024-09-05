"""Domain vocabularies: the closed sets every status field draws from.

These tuples are the single home for each vocabulary. The schema
mirrors them in CHECK constraints, the CLI builds its choices from
them, and validation refuses anything outside them, so a status can
never exist in one layer and be unknown in another.
"""


def transitions(spec: str) -> dict[str, tuple[str, ...]]:
    """A lifecycle table from ``state>next,next state>`` spec rows.

    Every domain states its allowed moves as data; writing each
    table as a dict literal restated the same punctuation thirty
    times. The spec keeps the table readable in one glance --
    states in lifecycle order, targets comma-joined, terminal
    states with nothing after the arrow.
    """
    table: dict[str, tuple[str, ...]] = {}
    for row in spec.split():
        state, _, targets = row.partition(">")
        table[state] = tuple(targets.split(",")) if targets else ()
    return table


STORAGE_BEHAVIOURS = ("orthodox", "recalcitrant", "intermediate", "unknown")
MATING_SYSTEMS = ("selfing", "outcrossing", "mixed", "apomictic", "unknown")
LIFE_FORMS = ("annual", "biennial", "perennial", "unknown")

DONOR_TYPES = ("institution", "person", "expedition", "company")
AGREEMENT_STATUSES = ("none", "pending", "signed", "expired")

MISSION_STATUSES = ("planned", "active", "completed", "cancelled")
MISSION_TRANSITIONS = transitions(
    "planned>active,cancelled active>completed,cancelled completed> cancelled>"
)

MISSION_SITE_STATUSES = ("planned", "visited", "skipped")
MISSION_PARTICIPANT_ROLES = ("lead", "collector", "driver", "local_guide", "specialist")

BIOLOGICAL_STATUSES = tuple(
    ["wild", "weedy", "landrace", "cultivar", "breeding_line", "research_material", "unknown"]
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
REQUEST_STATUSES = tuple(
    ["draft", "submitted", "approved", "shipped", "received", "rejected", "cancelled"]
)
REQUEST_TRANSITIONS = transitions(
    "draft>submitted,cancelled submitted>approved,rejected,cancelled "
    "approved>shipped,cancelled shipped>received received> rejected> cancelled>"
)
MTA_STATUSES = ("none", "pending", "signed")
# A shipment is the physical parcel behind an approved request:
# dispatched with the carrier, then tracked to delivery, return,
# or loss. Delivered is terminal and moves the request to received.
SHIPMENT_STATUSES = ("dispatched", "in_transit", "delivered", "returned", "lost")
SHIPMENT_TRANSITIONS = transitions(
    "dispatched>in_transit,delivered,returned,lost in_transit>delivered,returned,lost "
    "delivered> returned> lost>"
)
PAYMENT_STATUSES = ("unpaid", "paid", "waived")


REGENERATION_REASONS = tuple(
    [
        "low_viability",
        "low_stock",
        "initial_multiplication",
        "safety_duplication",
        "characterization",
    ]
)
REGENERATION_STATUSES = ("planned", "sown", "growing", "harvested", "failed", "cancelled")
REGENERATION_TRANSITIONS: dict[str, tuple[str, ...]] = transitions(
    "planned>sown,cancelled sown>growing,failed growing>harvested,failed harvested> "
    "failed> cancelled>"
)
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
DEPOSIT_TRANSITIONS = transitions(
    "planned>shipped,cancelled shipped>stored,lost,returned "
    "stored>verified,lost,returned verified>lost,returned returned> lost> cancelled>"
)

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
DORMANCY_METHODS = tuple(
    ["scarification", "stratification", "smoke", "heat", "chemical", "leaching", "light", "none"]
)

OPERATOR_ROLES = ("curator", "technician", "viewer", "admin")
OPERATOR_STATUSES = ("active", "suspended")
# Roles allowed privileged decisions: distribution approval,
# quarantine clearance/condemnation, lot discard, invoice void,
# accession deaccession, and payment waiver.
OPERATOR_PRIVILEGED_ROLES = ("curator", "admin")

INVENTORY_AUDIT_STATUSES = ("planned", "counting", "completed", "cancelled")
INVENTORY_AUDIT_TRANSITIONS = transitions(
    "planned>counting,cancelled counting>completed,cancelled completed> cancelled>"
)
# 'unresolved' is the state every counted variance starts in; the
# other three are decisions recorded by resolve_variance.
AUDIT_COUNT_RESOLUTIONS = ("unresolved", "accepted", "adjusted", "recount")

# Partner agreements: the signed instruments behind donor, recipient,
# and partner-site relationships. The party kinds name which registry
# the counterparty lives in; kinds name what the instrument governs.
AGREEMENT_PARTY_KINDS = ("donor", "recipient", "partner_site")
AGREEMENT_KINDS = tuple(
    [
        "material_transfer",
        "collecting",
        "exchange",
        "safety_duplication",
        "data_sharing",
        "research",
    ]
)
PARTNER_AGREEMENT_STATUSES = ("draft", "signed", "expired", "terminated")
PARTNER_AGREEMENT_TRANSITIONS = transitions(
    "draft>signed,terminated signed>expired,terminated expired> terminated>"
)

VIABILITY_GROUPINGS = ("method", "purpose", "analyst", "storage_behaviour", "family")
OPERATOR_CHECK_ACTIONS = ("read", "mutate", "privileged", "admin")

# Work-queue tasks: generated from the collection's own due lists
# (retests, regeneration, verifications, renewals, counts) or added
# by hand. Priority derives from how overdue the work already is.
TASK_KINDS = tuple(
    [
        "viability_retest",
        "regeneration",
        "health_retest",
        "safety_verification",
        "agreement_renewal",
        "permit_renewal",
        "inventory_count",
        "manual",
    ]
)
TASK_PRIORITIES = ("low", "normal", "high", "critical")
TASK_STATUSES = ("open", "in_progress", "done", "cancelled")
TASK_TRANSITIONS = transitions(
    "open>in_progress,done,cancelled in_progress>open,done,cancelled done> cancelled>"
)
TASK_ENTITY_KINDS = tuple(
    [
        "seed_lot",
        "accession",
        "safety_deposit",
        "partner_agreement",
        "permit",
        "inventory_audit",
        "none",
    ]
)

# Operations-era vocabularies live in declarations_operations.py and
# are re-exported here: one home for callers, two files by era so
# neither grows past the size a reader can hold. The import sits at
# the end because that module reads REGENERATION_TRANSITIONS above.
from sementa.declarations_operations import *  # noqa: E402,F403
from sementa.declarations_operations_b import *  # noqa: E402,F403
from sementa.declarations_operations_c import *  # noqa: E402,F403
from sementa.declarations_operations_d import *  # noqa: E402,F403
from sementa.declarations_operations_e import *  # noqa: E402,F403
from sementa.declarations_operations_f import *  # noqa: E402,F403
