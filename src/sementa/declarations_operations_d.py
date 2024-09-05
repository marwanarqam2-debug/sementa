"""Operations vocabularies part d, split from declarations_operations."""

from sementa.declarations import transitions

# Assignments that still hold the colony against overlapping
# windows. Completed and cancelled windows are history and
# block nothing, however their dates read.
POLLINATION_OPEN_ASSIGNMENT_STATUSES = tuple(["planned", "active"])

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
ENERGY_SOURCE_KINDS = tuple(["grid", "generator", "ups", "solar"])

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
ENERGY_SERVED_ZONES = tuple(
    ["base_vault", "active_vault", "drying_room", "laboratory", "whole_site"]
)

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
ENERGY_FUEL_TYPES = tuple(["diesel", "petrol", "lpg", "none"])

# A source is active until it is taken into maintenance or retired.
# Maintenance is a hold with a reason -- failed test, repair,
# inspection -- and return to service is recorded, never assumed.
# Retirement is terminal and reasoned; a replacement generator is a
# new source record, so outage history stays attributable to the
# machine that actually failed.
ENERGY_SOURCE_STATUSES = tuple(["active", "maintenance", "retired"])

ENERGY_SOURCE_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)

# Sources that may still take events. Retired plant records
# nothing new: its history is evidence, not a live log.
ENERGY_LIVE_SOURCE_STATUSES = tuple(["active", "maintenance"])

# What happened to a source. Fuel deliveries and fuel use move the
# tank level in opposite directions and are kept apart so burn rate
# is never netted against deliveries. A generator test carries
# load, duration and result together or it proves nothing. An
# outage is the only event with a life of its own: opened when
# power is lost, closed only with a cause and a restored time. A
# load reading is a snapshot of demand against rated capacity. A
# battery replacement resets the UPS replacement clock.
ENERGY_EVENT_KINDS = tuple(
    ["fuel_delivery", "fuel_use", "generator_test", "outage", "load_reading", "battery_replacement"]
)

# Recorded events are complete on entry; outages are open until
# closed with cause and restored time. No other moves exist: a
# closed outage is never reopened -- a second failure is a second
# outage, so durations stay honest.
ENERGY_EVENT_STATUSES = tuple(["recorded", "open", "closed"])

ENERGY_EVENT_TRANSITIONS = transitions("recorded> open>closed closed>")

# A test result is pass or fail, nothing between: a generator that
# started but could not hold load failed the only question that
# matters. Marginal running belongs in the notes of a fail.
ENERGY_TEST_RESULTS = tuple(["pass", "fail"])

# Why power was lost, stated at closure when it is known rather
# than guessed at opening. "unknown" is a real answer -- it keeps
# the outage closable while flagging itself in quality grading --
# but an empty cause is not: closure refuses it.
ENERGY_OUTAGE_CAUSES = tuple(
    [
        "grid_failure",
        "equipment_fault",
        "fuel_exhaustion",
        "maintenance",
        "weather",
        "unknown",
        "other",
    ]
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
IRRIGATION_SITE_KINDS = tuple(["glasshouse", "orchard", "regeneration", "nursery", "field"])

# A zone is active until paused (fallow, crop lifted, line being
# reworked) and retired when the plot stops being irrigated at
# all. Paused zones keep their schedules and readings readable
# but take no new schedules or runs; retired is terminal, so a
# replanted plot is a new zone and its moisture history never
# mixes with the old crop's.
IRRIGATION_ZONE_STATUSES = tuple(["active", "paused", "retired"])

IRRIGATION_ZONE_TRANSITIONS = transitions("active>paused,retired paused>active,retired retired>")

# Zones that may still be watered or read. Quality grading and
# the dry-zone queue read this set; retired zones are history.
IRRIGATION_LIVE_ZONE_STATUSES = tuple(["active", "paused"])

# Where the water sits before it is drawn. A tank and a reservoir
# have a level that falls; borehole and mains are drawn against a
# notional capacity (the daily abstraction limit), recorded the
# same way so the run gate needs one rule, not four.
IRRIGATION_SOURCE_KINDS = tuple(["tank", "rainwater", "borehole", "mains", "reservoir"])

# A source is active, taken out for maintenance (cleaning, pump
# repair, liner work), or retired. Maintenance sources refuse
# runs but keep their level; retiring is terminal and reasoned.
IRRIGATION_TANK_STATUSES = tuple(["active", "maintenance", "retired"])

IRRIGATION_TANK_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)

# How water reaches the crop. Method decides what a litre means:
# mist wets leaves, drip wets roots, flood wets everything
# including the path, so water-use reports group by method
# rather than pretending litres compare across them.
IRRIGATION_METHODS = tuple(["drip", "sprinkler", "mist", "flood", "hand"])

# One schedule is one zone's promise over one inclusive window:
# planned, then active while the window runs, then completed or
# cancelled with the reason. Two open schedules for one zone may
# not touch, endpoints included -- a zone cannot follow two
# watering regimes on the boundary day either.
IRRIGATION_SCHEDULE_STATUSES = tuple(["planned", "active", "completed", "cancelled"])

IRRIGATION_SCHEDULE_TRANSITIONS = transitions(
    "planned>active,cancelled active>completed,cancelled completed> cancelled>"
)

# Schedules that still hold the zone against overlapping windows.
IRRIGATION_OPEN_SCHEDULE_STATUSES = tuple(["planned", "active"])

# One run is one watering: planned against a zone and a source,
# started when the valve opens, completed with the volume that
# actually flowed (which is deducted from the source level), or
# failed/cancelled with the reason. Planned volume is a promise
# checked against capacity; actual volume is the draw itself.
IRRIGATION_RUN_STATUSES = tuple(["planned", "running", "completed", "failed", "cancelled"])

IRRIGATION_RUN_TRANSITIONS = transitions(
    "planned>running,cancelled running>completed,failed cancelled> completed> failed>"
)

# Runs still owed water, news, or an explanation.
IRRIGATION_OPEN_RUN_STATUSES = tuple(["planned", "running"])

# How soil moisture was judged. Probe and sensor readings are
# volumetric percents at a stated depth; gravimetric is weighed
# and dried, the slow truth the probes are calibrated against.
IRRIGATION_MOISTURE_METHODS = tuple(["probe", "sensor", "gravimetric"])

# Leak severity, worst word last in the tuple and first in the
# queue via the rank: a critical leak is water leaving faster
# than the crop receives it, low is a weeping joint to watch.
IRRIGATION_LEAK_SEVERITIES = tuple(["low", "medium", "high", "critical"])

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
IRRIGATION_LEAK_STATUSES = tuple(["open", "investigating", "repaired", "closed"])

IRRIGATION_LEAK_TRANSITIONS = transitions(
    "open>investigating,repaired,closed investigating>repaired,closed repaired>closed closed>"
)

# Leaks still losing water or still owing a repair note.
IRRIGATION_OPEN_LEAK_STATUSES = tuple(["open", "investigating", "repaired"])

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
FLEET_VEHICLE_KINDS = tuple(["motorcycle", "pickup", "van", "truck", "minibus", "bus"])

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
FLEET_LICENCE_CATEGORIES = tuple(["a", "b", "c1", "c", "d1", "d"])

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
FLEET_FUEL_TYPES = tuple(["diesel", "petrol", "hybrid", "lpg"])

# A vehicle is active, held in maintenance (workshop, awaiting
# parts, failed inspection), or retired. Maintenance and retired
# both carry a status_reason; returning to active clears it.
# Retired is terminal: a replacement vehicle is a new record, so
# trip and fuel history stays with the machine that earned it.
FLEET_VEHICLE_STATUSES = tuple(["active", "maintenance", "retired"])

FLEET_VEHICLE_TRANSITIONS = transitions(
    "active>maintenance,retired maintenance>active,retired retired>"
)

# Vehicles that may still be inspected, fuelled, or worked on.
FLEET_LIVE_VEHICLE_STATUSES = tuple(["active", "maintenance"])

# A driver is active, suspended (licence held, medical lapsed,
# under review), or retired from driving. Suspended and retired
# both carry a status_reason; reinstatement clears it. A driver
# whose licence merely expires stays active and is flagged by
# the expiry queue -- expiry is a date, suspension is a decision.
FLEET_DRIVER_STATUSES = tuple(["active", "suspended", "retired"])

FLEET_DRIVER_TRANSITIONS = transitions("active>suspended,retired suspended>active,retired retired>")

# Drivers still on the roster for expiry reporting.
FLEET_LIVE_DRIVER_STATUSES = tuple(["active", "suspended"])

# Why the vehicle is going. Collecting and field work are the
# seed bank's own journeys; delivery and maintenance runs explain
# the kilometres that collected nothing.
FLEET_TRIP_PURPOSES = tuple(
    ["collecting", "field_work", "delivery", "maintenance_run", "training", "other"]
)

# One trip is one booking of one vehicle and one driver over an
# inclusive date window: booked, approved once every gate holds,
# in progress from the start odometer reading, completed against
# the end reading, or cancelled with the reason. Booked and
# approved trips both hold vehicle and driver against overlapping
# windows, endpoints included -- a vehicle returning Monday is
# not free Monday morning.
FLEET_TRIP_STATUSES = tuple(["booked", "approved", "in_progress", "completed", "cancelled"])

FLEET_TRIP_TRANSITIONS = transitions(
    "booked>approved,cancelled approved>in_progress,cancelled "
    "in_progress>completed completed> cancelled>"
)

# Trips that still hold vehicle and driver against overlap.
FLEET_OPEN_TRIP_STATUSES = tuple(["booked", "approved", "in_progress"])

# What kind of work a maintenance job is. Only "service" resets
# the vehicle's service clocks on completion; a brake repair,
# however thorough, is not a service.
FLEET_JOB_KINDS = tuple(
    ["service", "repair", "tyre", "brake", "engine", "electrical", "body", "other"]
)

# Job urgency, worst word last in the tuple and first in the
# queue via the rank. An open critical job blocks trip approval:
# critical means the vehicle should not carry collectors, and
# the register says so before the road does.
FLEET_JOB_PRIORITIES = tuple(["low", "normal", "high", "critical"])

FLEET_JOB_PRIORITY_RANK: dict[str, int] = {
    "critical": 0,
    "high": 1,
    "normal": 2,
    "low": 3,
}

# A job is open, in progress at the workshop, completed with
# date and odometer, or cancelled with the reason (duplicate
# report, fault not found, vehicle retired first).
FLEET_JOB_STATUSES = tuple(["open", "in_progress", "completed", "cancelled"])

FLEET_JOB_TRANSITIONS = transitions(
    "open>in_progress,completed,cancelled in_progress>completed,cancelled completed> cancelled>"
)

FLEET_OPEN_JOB_STATUSES = tuple(["open", "in_progress"])

# Inspections that judge whether the vehicle may go: the annual
# roadworthiness test, a pre-mission safety check, and emissions.
# Only roadworthiness gates trips; the others are evidence.
FLEET_INSPECTION_KINDS = tuple(["roadworthiness", "safety", "emissions"])

# Pass or fail, nothing between: an advisory pass is a pass with
# defects recorded, a fail is a vehicle that stays in the yard.
# The latest roadworthiness result governs -- a fail supersedes
# an earlier pass however much validity that pass had left.
FLEET_INSPECTION_RESULTS = tuple(["pass", "fail"])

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
    ["peat", "coir", "bark", "perlite", "vermiculite", "sand", "loam", "compost", "grit"]
)

# Crop groups carry different pH/EC expectations: seedlings scorch at
# a feed strength a salt-tolerant crop shrugs off, and acid-loving
# material sulks at a pH general compost calls perfect. The group is
# chosen on the recipe and snapshotted, via its band, onto each
# quality test.
SUBSTRATE_CROP_GROUPS = tuple(["general", "seedlings", "acid_loving", "salt_tolerant", "orchids"])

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
SUBSTRATE_RECIPE_STATUSES = tuple(["draft", "active", "retired"])

SUBSTRATE_RECIPE_TRANSITIONS = transitions("draft>active,retired active>retired retired>")

# Where media and ingredients sit. Storage is recorded because a
# batch under a leaking gutter and a batch in the dry store age
# differently, and expiry queues are worked by walking to a place.
SUBSTRATE_STORAGE_KINDS = tuple(["dry_store", "glasshouse", "cold_store", "outdoor", "covered_bay"])

# One delivered lot of one ingredient. Available lots feed mixing,
# first-expiry-first-out; quarantined lots (wet, contaminated, pest
# signs) are held out with the reason; depleted is arithmetic, set
# when mixing or a stock correction takes the remainder to zero and
# carrying no reason; expired and retired are reasoned endings.
# status_reason is therefore present exactly for quarantined,
# expired, and retired, and the schema CHECK says so.
SUBSTRATE_INGREDIENT_LOT_STATUSES = tuple(
    ["available", "quarantined", "depleted", "expired", "retired"]
)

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
SUBSTRATE_BATCH_STATUSES = tuple(
    ["mixed", "treated", "ready", "quarantined", "expired", "disposed"]
)

SUBSTRATE_BATCH_TRANSITIONS = transitions(
    "mixed>treated,quarantined,expired,disposed "
    "treated>ready,quarantined,expired,disposed "
    "ready>treated,quarantined,expired,disposed "
    "quarantined>mixed,treated,expired,disposed "
    "expired>disposed disposed>"
)

# Batches that still owe work or may still be allocated; quality
# grading and the expiry queues read this set.
SUBSTRATE_LIVE_BATCH_STATUSES = tuple(["mixed", "treated", "ready", "quarantined"])

# Heat treatments. Steam sterilisation aims to kill nearly
# everything; pasteurisation deliberately stops short, because
# cooking media past the mid-80s releases manganese and ammonia that
# damage seedlings worse than the fungi would have. Solarisation is
# the slow outdoor option, judged at core temperature.
SUBSTRATE_TREATMENT_METHODS = tuple(
    ["steam_sterilisation", "pasteurisation", "solarisation", "hot_water"]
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
SUBSTRATE_TREATMENT_STATUSES = tuple(["planned", "completed", "failed", "cancelled"])

SUBSTRATE_TREATMENT_TRANSITIONS = transitions(
    "planned>completed,failed,cancelled completed> failed> cancelled>"
)

# Where a ready batch is promised: a bench, a trial, a regeneration
# plot, or the glasshouse/nursery floor generally. Destination is a
# kind plus a free-text code matching the bench sign, not a foreign
# key into glasshouse or trial registers.
SUBSTRATE_DESTINATION_KINDS = tuple(["bench", "trial", "regeneration", "glasshouse", "nursery"])

# One allocation reserves volume from one ready batch. Allocated and
# used volume both count against the batch; returned and cancelled
# release it, with the reason kept. closed_reason is present exactly
# for returned and cancelled.
SUBSTRATE_ALLOCATION_STATUSES = tuple(["allocated", "used", "returned", "cancelled"])

SUBSTRATE_ALLOCATION_TRANSITIONS = transitions(
    "allocated>used,returned,cancelled used> returned> cancelled>"
)

# Allocations still holding batch volume against other promises.
SUBSTRATE_HOLDING_ALLOCATION_STATUSES = tuple(["allocated", "used"])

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
