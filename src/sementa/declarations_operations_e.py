"""Operations vocabularies part e, split from declarations_operations_d."""

from sementa.declarations import transitions

# Crop groups a seed production field is grown for. The group is
# chosen on the field, may be overridden on a panel (a field being
# judged for next season's crop), and selects the interpretation
# bands the panel is flagged against.
SOIL_CROP_GROUPS = tuple(
    ["cereals", "pulses", "oilseeds", "vegetables", "root_tubers", "forage", "fibre", "general"]
)

# Core analytes every panel must report, in report order. pH and EC
# are soil reaction and salinity; organic matter is the carbon
# engine; nitrogen, phosphorus, and potassium are the macronutrient
# triad seed crops are fed on.
SOIL_CORE_ANALYTES = tuple(
    [
        "ph",
        "ec_ds_m",
        "organic_matter_percent",
        "nitrogen_mg_kg",
        "phosphorus_mg_kg",
        "potassium_mg_kg",
    ]
)

# Secondary and micronutrients a comprehensive suite adds. They are
# optional on a panel (None means not measured, never zero) and are
# flagged against the shared micro bands below rather than a
# crop-group snapshot, because deficiency thresholds for these move
# far less between crop groups than pH or nitrogen demand does.
SOIL_MICRO_ANALYTES = tuple(
    [
        "calcium_mg_kg",
        "magnesium_mg_kg",
        "sulphur_mg_kg",
        "zinc_mg_kg",
        "boron_mg_kg",
        "iron_mg_kg",
        "manganese_mg_kg",
        "copper_mg_kg",
    ]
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
SOIL_TEXTURES = tuple(
    ["sand", "loamy_sand", "sandy_loam", "loam", "silt_loam", "clay_loam", "clay", "peat"]
)

# How the field is watered; salinity interpretation is meaningless
# without knowing whether salts arrive by irrigation and leave by
# drainage or simply accumulate under rainfed cropping.
SOIL_IRRIGATION_KINDS = tuple(["rainfed", "flood", "drip", "sprinkler", "furrow", "none"])

# A production field: active (in the seed rotation), resting
# (fallow or cover-cropped, still sampled), retired (out of seed
# production for good, reason kept). Retired fields refuse new
# samples, plans, and schedules; their history stays readable.
SOIL_FIELD_STATUSES = tuple(["active", "resting", "retired"])

SOIL_FIELD_TRANSITIONS = transitions("active>resting,retired resting>active,retired retired>")

SOIL_LIVE_FIELD_STATUSES = tuple(["active", "resting"])

# Why a sample was taken. Baseline opens a field's record, routine
# keeps it current, diagnostic chases a visible problem, resample
# answers a schedule, and verification proves an amendment worked.
SOIL_SAMPLE_KINDS = tuple(["baseline", "routine", "diagnostic", "resample", "verification"])

# Moisture at sampling, because a sample pulled from saturated soil
# after irrigation reads nitrogen and EC differently from one
# pulled at field capacity, and the panel deserves that context.
SOIL_MOISTURE_CONDITIONS = tuple(["dry", "moist", "field_capacity", "saturated", "frozen"])

# One composite sample: collected in the field, received at the
# lab, in_analysis while its batch runs, reported once the batch
# completes with its panel recorded, rejected when the lab refuses
# it (unlabelled, contaminated, too little soil -- reason kept),
# archived when the retained portion is finally discarded.
# status_reason is present exactly for rejected.
SOIL_SAMPLE_STATUSES = tuple(
    ["collected", "received", "in_analysis", "reported", "rejected", "archived"]
)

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
SOIL_LAB_SUITES = tuple(["basic", "standard", "comprehensive", "salinity"])

# One laboratory run: planned with its samples assigned, running
# once the bench starts, completed only when every assigned sample
# has a panel, failed when the run breaks down (samples return to
# received for a fresh batch), cancelled before it starts.
# closed_reason is present exactly for failed and cancelled.
SOIL_BATCH_STATUSES = tuple(["planned", "running", "completed", "failed", "cancelled"])

SOIL_BATCH_TRANSITIONS = transitions(
    "planned>running,failed,cancelled running>completed,failed completed> failed> cancelled>"
)

# One nutrient panel: recorded by the analyst, verified by a
# second person who is not the analyst, superseded when a rerun
# replaces it (reason kept). Only a verified panel may carry an
# amendment plan or verify one; an unverified panel is evidence
# still being checked, not a basis for spending money.
SOIL_PANEL_STATUSES = tuple(["recorded", "verified", "superseded"])

SOIL_PANEL_TRANSITIONS = transitions("recorded>verified,superseded verified>superseded superseded>")

# Amendment materials a plan line may prescribe. Leaching and
# drainage are lines too: excess salt is cured by water and
# drainage, not by a bag, and the plan should say so in the same
# list as the lime.
SOIL_AMENDMENT_KINDS = tuple(
    [
        "lime",
        "dolomitic_lime",
        "gypsum",
        "elemental_sulphur",
        "compost",
        "manure",
        "cover_crop",
        "nitrogen_fertiliser",
        "phosphate_fertiliser",
        "potash_fertiliser",
        "zinc_sulphate",
        "borax",
        "epsom_salt",
        "leaching_irrigation",
        "drainage_work",
    ]
)

# How a line is applied; banded phosphate and broadcast phosphate
# at the same rate are different recommendations.
SOIL_AMENDMENT_METHODS = tuple(
    ["broadcast", "incorporated", "banded", "foliar", "fertigation", "surface"]
)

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
SOIL_PLAN_STATUSES = tuple(["draft", "approved", "applied", "verified", "cancelled"])

SOIL_PLAN_TRANSITIONS = transitions(
    "draft>approved,cancelled approved>applied,cancelled applied>verified verified> cancelled>"
)

SOIL_OPEN_PLAN_STATUSES = tuple(["draft", "approved", "applied"])

# One resampling obligation: scheduled with a due date, completed
# by naming the sample that answered it, missed when the season
# passed without sampling (reason kept), cancelled when the field
# left the rotation. Overdue is judged by date against today,
# never stored as a status somebody must remember to set.
SOIL_SCHEDULE_STATUSES = tuple(["scheduled", "completed", "missed", "cancelled"])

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
# Nursery transplant production: a protocol fixes the tray
# geometry before seed is committed -- how many cells a tray
# carries, how many seeds go in a cell, how much bench the
# batch may occupy -- and the evidence bars the seedlings must
# clear on the way out: emergence counted on the germination
# bench, survival after pricking-out, days spent hardening
# off, and a dispatch decision checked by a second person
# before the plants leave. Tray kind is stated, never inferred
# from the cell count, because the cell band and the
# seeds-per-cell ceiling are judged against the kind: a
# 288-cell plug tray and a seed flat are different promises
# about root volume, however their arithmetic overlaps.
NURSERY_TRAY_KINDS = tuple(["plug_tray", "seed_flat", "cell_pack", "root_trainer", "soil_block"])

# Why the seedlings exist. Purpose gates little by itself; it
# separates dispatch work, whose plants are promised to a
# recipient by a date, from regeneration and grow-out work,
# whose plants are owed to the collection. Commercial dispatch
# additionally states a target height at activation, because a
# buyer is promised a plant of a size, not a tray of hope.
NURSERY_PURPOSES = tuple(
    [
        "regeneration",
        "grow_out",
        "restoration",
        "research_trial",
        "conservation_distribution",
        "commercial_dispatch",
    ]
)

# Where germination happens. The bench kind is declared on the
# protocol so a count taken on a mist bench is never read as
# evidence about a heated bench, and so bench capacity means
# the same surface in every queue that totals it.
NURSERY_BENCH_KINDS = tuple(["germination_bench", "heated_bench", "mist_bench", "shade_bench"])

# Where pricked-out seedlings go. Destination kind travels with
# each transplant event because survival in a larger cell and
# survival in a field bed are different claims, and the
# survival profile splits on exactly this word.
NURSERY_DESTINATION_KINDS = tuple(["larger_cell", "pot", "soil_block", "grow_bag", "field_bed"])

# How seedlings are hardened off. The regime is stated on the
# hardening record, not inferred from the location name: a
# cold frame used with the lid shut is not wind exposure, and
# a dispatch failure traced to a regime nobody named cannot be
# repeated or avoided next season.
NURSERY_HARDENING_REGIMES = tuple(
    ["shade_cloth", "wind_exposure", "reduced_watering", "cold_frame", "outdoor_yard", "combined"]
)

# Cell bands per tray kind. A plug tray stated at 12 cells is
# a cell pack wearing a plug tray's label; a soil block tray
# at 500 blocks is a bench nobody can lift. Activation refuses
# a geometry outside its kind's band so kind, cells, and bench
# capacity agree before a batch is planned against them.
NURSERY_CELL_RANGES: dict[str, tuple[int, int]] = {
    "plug_tray": (24, 288),
    "seed_flat": (1, 200),
    "cell_pack": (6, 72),
    "root_trainer": (24, 160),
    "soil_block": (20, 200),
}

# Seeds-per-cell ceilings per tray kind. More seed in a cell
# buys emergence insurance and pays for it in thinning and
# tangled roots at pricking-out; a root trainer grown for one
# straight root tolerates two, a seed flat sown broadcast
# tolerates ten, and no kind tolerates a handful.
NURSERY_MAX_SEEDS_PER_CELL: dict[str, int] = {
    "plug_tray": 3,
    "seed_flat": 10,
    "cell_pack": 3,
    "root_trainer": 2,
    "soil_block": 3,
}

# A seed lot is sowable only while the lots module calls it
# live, with seed still counted in it. The batch also checks
# the counted seed against the tray geometry: trays times
# cells times seeds per cell may not promise seed the lot
# does not hold.
NURSERY_USABLE_LOT_STATUSES = tuple(["available", "reserved"])

# A protocol is drafted (geometry and bars editable),
# activated once its geometry sits inside its tray kind's
# bands and its windows are coherent (then frozen, so a batch
# is always read against the bars it was sown under),
# suspended when a substrate or bench is questioned,
# reinstated, or retired once no open batch depends on it. A
# changed geometry is a new protocol.
NURSERY_PROTOCOL_STATUSES = tuple(["draft", "active", "suspended", "retired"])
NURSERY_PROTOCOL_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "draft": ("active", "retired"),
    "active": ("suspended", "retired"),
    "suspended": ("active", "retired"),
    "retired": (),
}

# A batch is one sowing of one lot under one protocol:
# planned against bench space, sown into trays, pricked out
# once verified germination counts clear the emergence bar,
# hardened once transplant survival is checked, ready once
# hardening has run its minimum days, then dispatched, held,
# or rejected by a checked decision. Quarantine is the stop
# button at any growing stage; resuming names the stage the
# evidence still justifies. Dispatched and rejected return to
# ready only when their decision is superseded.
NURSERY_BATCH_STATUSES = tuple(
    [
        "planned",
        "sown",
        "pricking",
        "hardening",
        "ready",
        "dispatched",
        "quarantined",
        "rejected",
        "cancelled",
    ]
)
NURSERY_BATCH_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "planned": ("sown", "cancelled"),
    "sown": ("pricking", "quarantined", "cancelled"),
    "pricking": ("hardening", "quarantined"),
    "hardening": ("ready", "pricking", "quarantined"),
    "ready": ("dispatched", "quarantined", "rejected", "hardening"),
    "dispatched": ("ready",),
    "quarantined": ("sown", "pricking", "hardening", "ready", "rejected"),
    "rejected": ("ready",),
    "cancelled": (),
}
NURSERY_BATCH_OPEN_STATUSES = tuple(
    ["planned", "sown", "pricking", "hardening", "ready", "quarantined"]
)

# Stages a quarantined batch may resume into, each earned by
# evidence already on record: sown by its sowing date,
# pricking by verified counts, hardening by checked survival,
# ready by a completed hardening. Resuming is never a free
# choice of label.
NURSERY_RESUME_STAGES = tuple(["sown", "pricking", "hardening", "ready"])

# A germination count partitions the cells it checked into
# healthy, empty, and abnormal, and states the seedlings that
# emerged. It is recorded, verified by a second person, or
# superseded by a recount with the reason kept. Only verified
# counts carry the pricking and dispatch gates.
NURSERY_COUNT_STATUSES = tuple(["recorded", "verified", "superseded"])
NURSERY_COUNT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "recorded": ("verified", "superseded"),
    "verified": ("superseded",),
    "superseded": (),
}
NURSERY_VERDICTS = tuple(["pass", "fail"])

# A transplant event moves seedlings from the sowing tray to
# their destination. It stands moved until survival is checked
# by a second person after the protocol's settling days, or is
# superseded when the move itself was misrecorded. Hardening
# waits for every live transplant to be survival-checked.
NURSERY_TRANSPLANT_STATUSES = tuple(["moved", "survival_checked", "superseded"])
NURSERY_TRANSPLANT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "moved": ("survival_checked", "superseded"),
    "survival_checked": ("superseded",),
    "superseded": (),
}

# A hardening record is under way from the day seedlings move
# to the hardening regime, completed once the minimum days
# have run and a second person checks the count out, or
# superseded when the record itself is wrong -- which returns
# the batch to the stage its remaining evidence justifies.
NURSERY_HARDENING_STATUSES = tuple(["under_way", "completed", "superseded"])
NURSERY_HARDENING_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "under_way": ("completed", "superseded"),
    "completed": ("superseded",),
    "superseded": (),
}

# A dispatch decision sends seedlings to a recipient, holds
# the batch in quarantine, or rejects it. It stands issued
# until superseded with a reason, which returns the batch to
# ready for a fresh decision; there is no quiet edit of a
# dispatch that already left.
NURSERY_DISPATCH_DECISIONS = tuple(["dispatch", "hold", "reject"])
NURSERY_DISPATCH_STATUSES = tuple(["issued", "superseded"])
NURSERY_DISPATCH_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "issued": ("superseded",),
    "superseded": (),
}

# House defaults a new protocol starts from, stated per
# protocol so a grower can argue with them: emergence of at
# least seventy percent of sown seed in checked cells, counts
# covering at least half the sown cells before pricking,
# abnormal seedlings at most ten percent of checked cells,
# transplant survival of at least eighty-five percent, and a
# week of hardening before dispatch.
NURSERY_DEFAULT_MIN_EMERGENCE_PERCENT = 70.0
NURSERY_DEFAULT_MIN_COUNT_COVERAGE_PERCENT = 50.0
NURSERY_DEFAULT_MAX_ABNORMAL_PERCENT = 10.0
NURSERY_DEFAULT_MIN_SURVIVAL_PERCENT = 85.0
NURSERY_DEFAULT_MIN_HARDENING_DAYS = 7

# Germination is counted inside a stated window after sowing:
# a count on day two measures imbibition, a count on day forty
# measures the bench's weeds. The protocol states its window;
# these are the defaults it starts from.
NURSERY_DEFAULT_GERMINATION_MIN_DAYS = 5
NURSERY_DEFAULT_GERMINATION_MAX_DAYS = 21

# Survival is checked after seedlings have had days to die of
# the move or recover from it. Checking on the transplant day
# counts handling, not survival.
NURSERY_DEFAULT_SURVIVAL_CHECK_DAYS = 3

# A planned batch is owed dispatch inside this window; past it
# the batch joins the overdue queue, because bench space was
# reserved against a sowing date, not indefinitely, and
# seedlings left in cells go leggy and root-bound.
NURSERY_BATCH_DUE_DAYS = 60

# A dispatch decision runs this long by default, and no
# protocol may state a longer validity than the cap: seedlings
# are perishable, and a dispatch approved last month describes
# plants that have since grown, starved, or died.
NURSERY_DEFAULT_DISPATCH_VALIDITY_DAYS = 14
NURSERY_MAX_DISPATCH_VALIDITY_DAYS = 30

# Verified counts older than this are stale for quality
# grading: last month's emergence does not dispatch this
# month's seedlings.
NURSERY_COUNT_STALE_DAYS = 30

# Substrate expiring inside this window joins the expiry queue
# while a replacement bale is still a purchase order, not a
# stopped sowing.
NURSERY_SUBSTRATE_EXPIRY_WARNING_DAYS = 30

# Standing dispatches expiring inside this window join the
# expiry queue while the recipient can still be told to plant
# this week rather than next.
NURSERY_DISPATCH_EXPIRY_WARNING_DAYS = 7
