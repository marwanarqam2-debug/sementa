"""Operations vocabularies part d, split from declarations_operations."""

from sementa.declarations import transitions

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
NURSERY_TRAY_KINDS = tuple("plug_tray seed_flat cell_pack root_trainer soil_block".split())

# Why the seedlings exist. Purpose gates little by itself; it
# separates dispatch work, whose plants are promised to a
# recipient by a date, from regeneration and grow-out work,
# whose plants are owed to the collection. Commercial dispatch
# additionally states a target height at activation, because a
# buyer is promised a plant of a size, not a tray of hope.
NURSERY_PURPOSES = tuple(
    "regeneration grow_out restoration research_trial"
    " conservation_distribution commercial_dispatch".split()
)

# Where germination happens. The bench kind is declared on the
# protocol so a count taken on a mist bench is never read as
# evidence about a heated bench, and so bench capacity means
# the same surface in every queue that totals it.
NURSERY_BENCH_KINDS = tuple("germination_bench heated_bench mist_bench shade_bench".split())

# Where pricked-out seedlings go. Destination kind travels with
# each transplant event because survival in a larger cell and
# survival in a field bed are different claims, and the
# survival profile splits on exactly this word.
NURSERY_DESTINATION_KINDS = tuple("larger_cell pot soil_block grow_bag field_bed".split())

# How seedlings are hardened off. The regime is stated on the
# hardening record, not inferred from the location name: a
# cold frame used with the lid shut is not wind exposure, and
# a dispatch failure traced to a regime nobody named cannot be
# repeated or avoided next season.
NURSERY_HARDENING_REGIMES = tuple(
    "shade_cloth wind_exposure reduced_watering cold_frame" " outdoor_yard combined".split()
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
NURSERY_USABLE_LOT_STATUSES = tuple("available reserved".split())

# A protocol is drafted (geometry and bars editable),
# activated once its geometry sits inside its tray kind's
# bands and its windows are coherent (then frozen, so a batch
# is always read against the bars it was sown under),
# suspended when a substrate or bench is questioned,
# reinstated, or retired once no open batch depends on it. A
# changed geometry is a new protocol.
NURSERY_PROTOCOL_STATUSES = tuple("draft active suspended retired".split())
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
    "planned sown pricking hardening ready dispatched" " quarantined rejected cancelled".split()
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
NURSERY_BATCH_OPEN_STATUSES = tuple("planned sown pricking hardening ready quarantined".split())

# Stages a quarantined batch may resume into, each earned by
# evidence already on record: sown by its sowing date,
# pricking by verified counts, hardening by checked survival,
# ready by a completed hardening. Resuming is never a free
# choice of label.
NURSERY_RESUME_STAGES = tuple("sown pricking hardening ready".split())

# A germination count partitions the cells it checked into
# healthy, empty, and abnormal, and states the seedlings that
# emerged. It is recorded, verified by a second person, or
# superseded by a recount with the reason kept. Only verified
# counts carry the pricking and dispatch gates.
NURSERY_COUNT_STATUSES = tuple("recorded verified superseded".split())
NURSERY_COUNT_TRANSITIONS: dict[str, tuple[str, ...]] = {
    "recorded": ("verified", "superseded"),
    "verified": ("superseded",),
    "superseded": (),
}
NURSERY_VERDICTS = tuple("pass fail".split())

# A transplant event moves seedlings from the sowing tray to
# their destination. It stands moved until survival is checked
# by a second person after the protocol's settling days, or is
# superseded when the move itself was misrecorded. Hardening
# waits for every live transplant to be survival-checked.
NURSERY_TRANSPLANT_STATUSES = tuple("moved survival_checked superseded".split())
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
NURSERY_HARDENING_STATUSES = tuple("under_way completed superseded".split())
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
NURSERY_DISPATCH_DECISIONS = tuple("dispatch hold reject".split())
NURSERY_DISPATCH_STATUSES = tuple("issued superseded".split())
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
