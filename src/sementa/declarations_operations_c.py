"""Operations vocabularies part c, split from declarations_operations."""

from sementa.declarations import transitions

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
    "DESTRUCTION_ATTACHABLE_STATUSES",
    "DESTRUCTION_DESTROYED_STATUSES",
    "DESTRUCTION_METHODS",
    "DESTRUCTION_ORDER_STATUSES",
    "DESTRUCTION_ORDER_TRANSITIONS",
    "DESTRUCTION_REASONS",
    "DESTRUCTION_TERMINAL_STATUSES",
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
    "DRYING_TRANSITIONS",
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
    "POLLINATION_ASSIGNMENT_STATUSES",
    "POLLINATION_ASSIGNMENT_TRANSITIONS",
    "POLLINATOR_COLONY_STATUSES",
    "POLLINATOR_COLONY_TRANSITIONS",
    "POLLINATOR_LIVE_COLONY_STATUSES",
    "POLLINATOR_SPECIES",
    "POLLINATOR_STRENGTHS",
    "POLLINATOR_STRENGTH_RANK",
    "POLLINATOR_TERMINAL_COLONY_STATUSES",
    "SEED_TREATMENT_ACTIVE_STATUSES",
    "SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT",
    "SEED_TREATMENT_GERMINATION_REQUIRED_TYPES",
    "SEED_TREATMENT_OBSERVATION_KINDS",
    "SEED_TREATMENT_RELEASE_FLOOR_PERCENT",
    "SEED_TREATMENT_STALE_DAYS",
    "SEED_TREATMENT_STATUSES",
    "SEED_TREATMENT_TERMINAL_STATUSES",
    "SEED_TREATMENT_TRANSITIONS",
]
