# Operations guide

Global options come before the command: `--db PATH` (default
`sementa.db`), `--actor NAME` (recorded in the audit trail; an
operator code in strict mode), `--strict-actor` (require an
enrolled operator for this run), and `--json` for
machine-readable output. Exit codes: `0` answered,
`1` negative or partial answer, `2` unusable input.

## Registering material

1. Register the taxon once, with its storage behaviour — placement
   and retest rules depend on it:
   `sementa taxon add --genus Triticum --species aestivum --family Poaceae --storage-behaviour orthodox`
2. Register the donor or plan the collecting mission. A mission
   cannot start (`mission transition ID active`) without a permit
   reference.
3. Register the accession with its provenance. Donations must name
   a donor; collected material must name its mission.
4. Register chambers with realistic conditions; the type envelope
   refuses implausible temperature/humidity combinations.
5. Create seed lots in chambers. Recalcitrant seed is refused in
   base chambers, and full chambers refuse new lots.

## Collecting missions

Plan the itinerary before departure: `mission site-add` records each
stop (code unique within the mission, optional target taxon, planned
date inside the mission window, coordinates as a pair) and `mission
participant-add` builds the roster, with exactly one lead.
`mission readiness ID` checks permit, sites, roster, and
double-booking and exits 1 while any blocker remains; activation
itself still requires only a permit, so missions already in the
field are not retroactively refused. `mission conflicts ID` lists
overlapping missions claiming the same people. In the field,
`mission site-visit` records the date and collections made and
`mission site-skip --reason ...` records why a stop was missed;
`mission site-yield ID` reconciles field collections against
accessions registered from the mission.

## Viability monitoring

Record tests from raw counts (`viability record`); percentages and
confidence intervals are derived. `viability due` lists untested
and overdue lots (exit 1 when any are due) so it can drive a
scheduled job, and `viability forecast --months 12` buckets the
coming retest workload by month for lab planning. `viability trend
LOT_ID` fits germination against time and projects when the fitted
line crosses the 85% regeneration floor; `viability declining`
lists lots falling faster than half a point a year (exit 1 when
any). `viability compare A B` asks whether two tests differ beyond
sampling noise, `viability summary --group-by method` weights
germination by seed tested per group, and `viability sample-size
--margin-percent 2` states how much seed a planned test must
consume to support that precision. `report below-floor` lists lots
whose latest germination fell under the floor.

## Routine checks

- `health` — integrity check, foreign-key violations, and schema
  currency against this build's newest migration. Exit 0 means
  `status: ok`; any failed check reports `degraded` and exits 1,
  so cron and the container HEALTHCHECK gate on the exit code.
  Health never repairs: a degraded database is restored from
  backup, not rewritten by a probe.
- `status` — health plus metrics: headline collection counts, a
  census of every table, audit entries with the last action and
  actor, operators by status, accessions and lots by status, and
  database size (pages, file bytes, journal mode, freelist).
- `report summary` — headline counts, untested lots, due retests.
- `report chambers` — utilisation per chamber.
- `report without-lots` — active accessions with no live seed.
- `audit --entity seed_lot` — who changed what, in order.

Operational logging is separate from the audit trail: one stderr
record per command (`command_started`, `command_finished`, or
`command_failed` with the stable error code), carrying the command
group, actor code, exit status, and duration in milliseconds --
never argument values, payloads, or record contents. The default
level is `warning`, so interactive use stays quiet; scheduled jobs
typically run with `--log-level info --log-format json` (or
`SEMENTA_LOG_LEVEL`/`SEMENTA_LOG_FORMAT`, see `.env.example`) and
ship the JSON lines to their log collector. `--log-level off`
silences even failures. An unknown level or format in the
environment is a validation error (exit 2), not a silent default.

## Import, export, backup

`export` writes accessions as CSV by default; `--format` also
offers MCPD-like passport CSV (`mcpd`), Darwin Core occurrences
(`dwc`), seed lots (`lots`), viability tests (`viability`), and a
round-trippable JSON of taxa plus accessions (`json`). Exports are
deterministic and whole-collection; `--manifest-output FILE`
writes a sidecar checksum manifest and `verify-export FILE
MANIFEST` recomputes it. `import FILE --donor-id ID` imports CSV
(or JSON with `--format json`) with per-row errors and a partial
result exiting 1; `--dry-run` rehearses the real import and rolls
it back. CSV import requires taxa to exist; JSON import creates or
reuses identical taxa and resolves donors/missions by code, never
creating them. `backup DEST` snapshots the database; `restore SRC
DEST` verifies integrity and refuses to overwrite.

## Seed health and dormancy

Record pathogen and pest assays with `seed-health record-test`;
the result is derived from the infected count, with `inconclusive`
reserved for assays that failed. A lot whose latest test for any
organism is positive is blocked for distribution and cannot be
waived past approval -- treat and retest, or quarantine it.
`seed-health positive`, `inconclusive`, `retest-queue`,
`quarantine-suggestions`, and `stale` are the working queues
(exit 1 when non-empty); `organisms` and `coverage` show the
collection-wide picture and how much of it has evidence at all.
Dormancy treatments (`seed-health record-treatment`, including the
untreated `none` control) can link their follow-up viability test;
`seed-health effectiveness ID` compares germination either side of
the treatment, `methods` shows protocol usage and dose, and
`effectiveness-summary` tallies verdicts by method.

## Germplasm ordering

`order catalogue` lists what requesters can actually order: active
accessions whose live lots meet the distribution viability floor
and carry no seed-health blocker -- the same rules approval will
enforce, so the catalogue never promises seed that approval would
refuse. Filter by `--family`, `--genus`, `--origin-country`, or
`--min-seeds`. `order availability ID` splits one accession's
stock into proven, untested, and below-floor seed.

`order plan ID --quantity-seeds N` shows how a line would be
picked without reserving anything: oldest harvest first, active
storage before base-chamber reserve, splitting across lots when
needed. `order create --lines 3:200,5:100` opens a draft
distribution request with every line allocated; a shortfall
refuses the whole order unless `--allow-partial`, which reports
the backorder and exits 1. Untested seed allocates only with
`--allow-untested`, and approval still demands its waiver.

After submission, `order pick-list REQUEST` groups pulls by
chamber with container and estimated weight. `order dispatch`
records the parcel (carrier, tracking reference, packages,
weight, expected date) and moves the request to shipped in the
same transaction, so MTA, payment, phytosanitary, and permit
refusals leave no shipment behind. `order track ID delivered`
confirms receipt; `returned` and `lost` flag on
`order dashboard`, and `order overdue` lists parcels past their
expected delivery date (exit 1 when any).

## Distribution

Register recipients (`recipient add`), open a request in draft
(`distribution add`), add lots (`distribution add-item`), then
`transition submitted` and `transition approved`. Approval deducts
the seed and refuses quarantined accessions, expired donor
agreements, suspended recipients, and lots below the 85% viability
floor or never tested — unless a `--waiver-reason` is recorded.
Record the MTA (`distribution mta --reference REF --status signed`)
and payment (`distribution payment paid` or `waived`); only then
can the request ship. Fees are exact USD amounts
(`--fee-per-item 12.50 --shipping 30.00`); `distribution show`
prints the derived total. Cancelling an approved request returns
the seed to its lots, unless a lot was discarded after approval —
then cancellation is refused rather than resurrecting destroyed
stock. Payment and MTA state freeze on rejected/cancelled
requests. `distribution show` accepts a request id or its code;
`mission show ID` reports the mission's accession count and
`accession show NUMBER` its seeds in live lots.

## Regeneration

`regeneration due` lists active accessions with low live stock or
latest germination below the 85% floor, excluding accessions already
in a live grow-out (exit 1 when any are due). Plan a cycle with
`regeneration plan` (outcrossing or mixed-mating taxa must name an
isolation method; distance isolation needs its distance), sow with
`regeneration sow` (seed is deducted from the source lot at sowing,
not at planning), record plots and established plants, then
`regeneration harvest` creates the fresh lot. Harvest refuses to
complete below the minimum population for the mating system (50
plants for outcrossing material) unless a waiver reason is recorded,
because a tiny grow-out bottlenecks genetic diversity. A failed
cycle keeps its sown seed consumed; a cancelled plan took nothing.

## Characterization

Define each trait once (`characterization define-trait`): quantitative
traits carry a unit and plausible range, qualitative traits a closed
scale of states. Observations (`characterization observe`) are
validated against the definition, so unit slips and invented scale
states fail at entry; an observation can link to the regeneration
cycle it was scored in. Mark descriptor traits `--core` and
`characterization gaps` lists active accessions still missing one
(exit 1 when any). `characterization summary ACCESSION_ID` shows the
latest value per trait; `characterization stats TRAIT_ID` gives the
collection-wide distribution (mean, spread, and range, or state
counts for qualitative traits). Scoring guidance answers without
writing: `characterization checklist PHASE`, `glossary`, `faq`, and
`methods` state the descriptor rules the gates enforce.

## Quarantine and phytosanitary certificates

`quarantine open` quarantines the accession in the same transaction;
the accession cannot be released by status alone while a case is
open. Record inspections and treatments on the case; `quarantine
clear` requires a negative inspection after the last treatment and
after any withholding period, with no positive result since.
`quarantine condemn` discards the lot and deaccessions the accession
when no other case remains. `quarantine stale` lists ageing open
cases and `quarantine stats` the case load and clearance rate.
International distribution (a recipient with a country on record)
cannot ship without a phytosanitary certificate valid on the
shipment date: record one with `phyto issue`, watch `phyto expiring`,
and `phyto revoke` when an authority withdraws it.

## Safety duplication

Register partner sites with `safety add-site`; deposits require a
signed agreement (`safety site-agreement`). `safety plan` reserves a
deposit without deducting seed; `safety ship` deducts from the source
lot, `safety store` confirms arrival, and `safety verify` records
each partner verification. `safety coverage` lists active accessions
with no live deposit elsewhere (exit 1 when any), and `safety
overdue` lists deposits past their verification interval (exit 1
when any). Returned seed re-enters as a fresh lot via `safety
return`, parented to the lot it left; `safety lost` and `safety
cancel` close a deposit with a recorded reason.

## Permits and invoicing

Record collecting, import, export, and research permits with
`permit create`, linked to the mission, accession, or request they
authorise. A collecting mission can start on a valid collecting
permit even without a free-text reference, and an international
shipment needs a valid export permit as well as its phytosanitary
certificate. `permit expiring` lists permits nearing expiry (exit 1
when any), `permit forecast` groups expiries by month for renewal
planning, and `permit status` suspends or revokes with a recorded
reason; a revoked permit cannot be reinstated.

`invoice issue` snapshots a distribution request total as the amount
owed; `invoice pay` records payments (partial payment is a sum of
payment rows, and overpayment is refused), settling the request's
payment status exactly when the balance reaches zero. While a live
invoice exists, payment cannot be marked by hand. `invoice overdue`
lists unsettled invoices past due (exit 1 when any), `invoice aging`
bands open balances by age, `invoice receivables` totals current
versus overdue money, and `invoice void` cancels an unpaid invoice
with a reason. `report compliance` gathers permit, certificate,
billing, quarantine, and safety-duplication attention items into one
dashboard (exit 1 when anything needs attention).

## Storage monitoring

Record chamber condition readings with `monitoring record`; each
reading is classified against the chamber setpoints (warning beyond
2 C or 5 percent relative humidity, critical beyond 5 C or 10
percent). `monitoring alerts` lists unacknowledged excursions, worst
first (exit 1 when any); `monitoring acknowledge` records who acted
and what was done. `monitoring health` summarises a chamber over a
window (in-spec percentage, warning and critical counts, mean and
range), `monitoring streaks` reports the longest run of consecutive
out-of-band days, and `monitoring stale` lists operational chambers
with no reading inside the interval (exit 1 when any) -- sensor
silence is not evidence of good conditions.


## Operators, roles, and strict mode

Enrol operators before relying on roles: the first operator must
be an admin, created by the local owner (`operator add --code
ADMIN-1 --name ... --role admin`); after that only an active
admin can enrol or suspend operators or toggle strict mode, and
an admin cannot suspend themselves. Viewers read but cannot
mutate, technicians do day-to-day work, and curators and admins
additionally make privileged decisions: approving or rejecting
distribution, cancelling an approved request, waiving payment,
clearing or condemning quarantine, discarding lots, voiding
invoices, and deaccessioning accessions. A known viewer's or
suspended operator's limits bind immediately; unknown actors keep
local-owner rights until an admin runs `operator enable-strict`.
Strict mode is stored in the database and then applies to every
invocation: `--actor` must be an enrolled active operator code
for reads and mutations, and segregation of duties applies — the
distribution approver cannot be the request creator and the
quarantine clearer cannot be the case opener. `operator whoami`
and `operator check --action mutate|privileged|admin|read` stay
available to diagnose a lockout (check exits 1 when the answer is
no); `operator summary` reports role coverage, suspensions,
whether unknown actors can still mutate, and enrolled operators
who have never acted. Roles are not authentication: see
`SECURITY.md` before relying on them against anyone with direct
database-file access.


## Inventory audits and cycle counts

Plan a count with `inventory plan --code AUD-1 --planned-date
2026-06-01 --auditor NAME` (add `--chamber-id ID` to scope it to
one chamber; without it the audit covers every live lot, including
unchambered ones). `inventory start ID` snapshots each in-scope
lot's quantity as the expected figure, so later movements show as
variance rather than rewriting the baseline. Record shelf counts
with `inventory count ID --lot-id ID --counted-seeds N
--counted-by NAME`; `inventory variance ID` reports shrinkage and
open variances and exits 1 while any remain open. Resolve each
discrepancy with `inventory resolve ID --lot-id ID --resolution
accepted|adjusted|recount --note ...`: accepted explains the
variance, adjusted moves the lot to the counted quantity, recount
asks the counting team to count again. Accepting or adjusting is
a privileged curator/admin decision; recount is not. `inventory
complete ID` requires every snapshotted lot counted, or a
`--waiver-reason` for the remainder. `inventory overdue` lists
planned or counting audits past their planned date (exit 1 when
any), `inventory coverage` shows when each chamber was last
covered by a completed count, and both overdue audits and
unresolved variances appear on `report compliance`. `inventory
lot-history --lot-id ID` shows every count of one lot across
audits and exits 1 on repeat disagreement; `inventory shrinkage`
groups net and gross variance by chamber (unchambered lots group
separately), with `--only-open` exiting 1 while any variance in
the grouping is still open.


## Data quality checks

Run `quality dashboard` before an export or a distribution round;
it exits 1 while any check bites and lists attention items worst
first. `quality duplicates` flags accession pairs that may be one
gathering recorded twice (identical collecting number within a
taxon is high severity; same origin and acquisition date medium;
a fuzzy collecting-number match low, with sequential numbers
never fuzzy-flagged) and taxon pairs that may be one taxon under
two spellings or authorities. Candidates are advisory: nothing is
merged automatically, and deaccessioned accessions are excluded.
`quality completeness` scores passport fields (origin country,
collecting number, coordinates, biological status, provenance)
per accession, or grouped with `--by taxon|family`, least
complete first. `quality orphans` lists taxa and donors nothing
points at, empty operational chambers, and recipients who never
ordered. `quality stale --older-than-days 1095` lists accessions
with no lot or test activity inside the window, with the reason
(no lots, no tests, or no recent activity). Every check exits 1
when it finds something, so the dashboard can gate a scheduled
job.

## Partner agreements

Registry rows carry a coarse agreement status; `agreement add`
records the instrument itself -- party (`--party-kind
donor|recipient|partner_site`, `--party-id`), `--kind`
(material_transfer, collecting, exchange, safety_duplication,
data_sharing, research), reference, and terms. Drafts are signed
with `agreement sign ID --signed-date DATE --expiry-date DATE`;
`agreement renew ID --code NEW --signed-date DATE` creates the
successor instrument linked to the one it supersedes, and
`agreement terminate ID --reason ...` closes one early.
`agreement expiring` lists signed instruments nearing expiry,
`agreement expire-overdue` closes those already past it, and
`agreement coverage` / `agreement dashboard` show which donors,
recipients, and partner sites have no live agreement at all (exit 1
while any). Once safety-duplication instruments are tracked for a
partner site, planning a deposit there requires one of them to be
live; sites with none on record keep the registry-status rule.

## Work queue and scheduling

Every due list in the collection feeds one queue. `schedule
generate` materialises viability retests, regeneration candidates,
health retests, overdue safety verifications, agreement and permit
renewals inside `--horizon-days` (default 90), and overdue
inventory counts as tasks, deduped by kind, entity, and due date --
regenerating never duplicates a task and never resurrects a
completed one for the same due date. Priority derives from lateness
unless set explicitly. Manual work joins the same queue with
`schedule add --title ... --due-date DATE` (optional `--kind`,
`--code`, `--priority`, `--assignee`, `--notes`); tasks move through
`schedule assign ID --assignee NAME`, `schedule start ID`,
`schedule complete ID` (optional `--completed-date`), `schedule
cancel ID --reason ...`, `schedule reopen ID`, and `schedule snooze
ID --due-date DATE --reason ...`, which keeps the reason in the task
notes. Assigning to a suspended enrolled operator is refused.
`schedule list` filters by `--status`, `--kind`, `--priority`, and
`--assignee`; `schedule show ID` and `schedule history ID` show one
task and its audit trail. `schedule overdue` and `schedule
dashboard` exit 1 while work is past due or unassigned, `schedule
workload` breaks open work down by assignee, kind, priority, and due
month, and `schedule capacity --weeks N --weekly-capacity N`
buckets open tasks by due week (overdue work lands in the first
week) and flags weeks over capacity.

## Seed processing

Intake seed becomes storable seed through recorded batches.
`processing plan --code CODE --accession-id ID --step STEP
--planned-date DATE --input-seeds N` plans a cleaning, drying,
sorting, treatment, or packaging batch (optional `--lot-id`,
`--moisture-before`, `--purity-before`, `--equipment`, `--operator`,
`--notes`). `processing start ID` begins it and `processing
complete ID` finishes it with measurements: `--output-seeds`,
`--moisture-after`, `--purity-after`, `--completed-date`. Completion
is step-aware -- drying must report final moisture and actually
reduce it, cleaning and sorting must report output and purity
without purity loss, and output never exceeds input. `processing
fail ID --reason ...` records a failure, and `processing replan ID
--code NEW --planned-date DATE` plans a traced replacement.
`processing queue` lists planned and in-progress batches with
lateness (exit 1 while any overdue), `processing
moisture-risks` lists base-stored lots whose accession has no
completed drying at or under the 8% moisture target (exit 1 while
any), and `processing dashboard` combines both. Analytics:
`processing yields` (yield and quality change by step), `processing
timeline ACCESSION_ID` and `processing next-step ACCESSION_ID`,
`processing throughput` (per operator), `processing durations`,
`processing families`, `processing moisture-trend --months N`,
`processing failures`, `processing equipment`, `processing
matrix`, and `processing history ID` for one batch's audit trail.
`processing list` filters by `--status`, `--step`, `--accession-id`,
and `--operator`; `processing show ID` shows yield, moisture
change, purity gain, and drying-target outcome.

## Equipment and calibration

Measurements are only as trustworthy as the instruments behind them.
`equipment register --code CODE --name NAME --kind KIND` registers a
dryer, cleaner, sorter, balance, germinator, chamber sensor, freezer,
or other item (optional `--location`, `--chamber-id`,
`--acquired-date`, `--calibration-interval-days`, `--notes`).
`equipment calibrate ID --calibrated-date DATE` records a calibration
(optional `--result pass|adjusted|fail`, `--performed-by`,
`--certificate-reference`, `--notes`) and derives the next due date
from the item's interval; a failed calibration moves active
equipment to maintenance immediately. `equipment status ID --status
STATUS --reason ...` changes status -- retiring requires a reason,
and retired equipment named on a new processing batch is refused.
`equipment due --within-days N` lists items due or overdue (exit 1
while any is overdue or never calibrated), `equipment dashboard`
summarises registry health (exit 1 while attention is needed), and
calibration-due items materialise in `schedule generate`.
`equipment list` filters by `--status`, `--kind`, and
`--chamber-id`; `equipment show ID`, `equipment calibrations ID`,
`equipment calibration-status ID`, and `equipment history ID` show
one item. `equipment processing-match` reconciles equipment names
recorded on processing batches against the registry,
`equipment sensors` reports chamber sensor coverage, and
`equipment forecast --months N` buckets calibration workload by due
month.

## Taxonomy synonymy

Names accumulate faster than taxonomy settles. `taxonomy add-synonym
--taxon-id ID --genus GENUS --species SPECIES` attaches a synonym
(optional `--authority`, `--kind homotypic|heterotypic|misapplied`,
`--source`, `--notes`) to its accepted taxon; a name that is itself
an accepted taxon cannot be synonymised. `taxonomy resolve GENUS
SPECIES` resolves any name to the accepted taxon (exit 1 if
unknown), and imports under a synonym name land on the accepted
taxon. `taxonomy rename ID --genus GENUS --species SPECIES`
reclassifies in place -- accessions follow the material and the old
name stays resolvable as a homotypic synonym. `taxonomy synonyms`
filters by `--taxon-id` and `--kind`; `taxonomy remove-synonym ID
--reason ...` removes one recorded in error. Reports: `taxonomy
coverage`, `taxonomy families`, `taxonomy genera`, `taxonomy tree`,
`taxonomy accepted`, `taxonomy history ID`, `taxonomy search TEXT`,
`taxonomy misapplied`, `taxonomy sources`, and `taxonomy duplicates`
for possible duplicate signals. `taxonomy dashboard` exits 1 while
duplicate signals await review.

## Risk and contingency

`risk register --code CODE --title TITLE --category CATEGORY
--likelihood N --impact N` records a hazard scored likelihood x
impact (bands low/medium/high/extreme), optionally scoped with
`--scope-kind chamber|accession|partner_site|equipment --scope-id
ID` and carrying `--owner`, `--review-date`, `--mitigation`,
`--contingency`, and `--notes`. `risk add-action ID --title TITLE`
adds a mitigation action (optional `--owner`, `--due-date`,
`--notes`); open actions block `risk status ID --status closed
--reason ...`. `risk rescore ID --likelihood N --impact N --reason
...` re-scores after review, keeping the old score in audit.
`risk register-report` ranks open risks by score, `risk reviews`
lists overdue or unscheduled reviews (exit 1 if any, and they
materialise in `schedule generate`), `risk overdue-actions` lists
late mitigation work (exit 1 if any), `risk chambers` shows chamber
risks with seed at risk, and `risk contingency-gaps` flags
high/extreme risks with no contingency plan. `risk dashboard` exits
1 while extreme risks, overdue reviews/actions, or unowned risks
exist. `risk list` filters by `--status`, `--category`, and
`--scope-kind`; `risk show ID`, `risk actions ID`, and `risk
history ID` show one risk.

## Origin environment

`environment record --accession-id ID` (or `--mission-site-id ID`)
attaches one climate/soil profile to an accession's origin or a
collecting site: elevation, rainfall, mean/min/max temperature,
frost days, soil pH and type, aridity index, land use, and the
source of the data (field observation, climate database, soil
survey, literature, estimate). Metrics are optional but
range-validated; completeness is reported per profile.

`environment envelope TAXON` spans the recorded values across a
taxon's profiled accessions with coverage against all its
accessions. `environment similar ACCESSION` ranks other accessions
by range-normalised distance over shared metrics (at least two).
`environment match ACCESSION --annual-rainfall-mm N --mean-temp-c
N` scores a candidate regeneration site against the origin
climate. `environment coverage`, `unprofiled`, and `dashboard`
keep the missing-data denominator visible: unprofiled accessions
and climate-free profiles flag until recorded.

## Operator competency

Roles govern decisions; competency records assessed skill.
`competency grant --operator-id ID --competency viability_testing
--level competent --assessed-date DATE --expires-date DATE
--assessor CODE --evidence TEXT` records an assessment (trainee,
competent, or assessor); re-assessment updates the one record,
and self-assessment is refused. `competency operator CODE` shows
current assessments and which operations they allow;
`competency check CODE OPERATION` answers one gate question
(exit 1 when not allowed). Expired, suspended, and revoked
assessments stop counting everywhere.

`competency coverage` counts current competent-or-above holders
per competency and flags single points of failure;
`competency expiring` lists assessments lapsing within 90 days.
Enforcement is off by default: record competencies first, then an
admin runs `competency enforce on`, after which recording
viability and seed-health tests, completing processing batches,
approving distributions, and dispatching shipments refuse actors
without a current competent assessment.

## Collection analytics

`analytics diversity --by family` (or genus, origin_country,
biological_status, acquisition_source) reports richness with
Shannon and Simpson indices and the effective number of groups,
so concentration in one family is visible beside raw counts.
`analytics growth` shows acquisitions per month with the running
total; `analytics viability` bands live lots by latest
germination; `analytics demand` ranks taxa, purposes, and
recipients by what requesters actually took; `analytics pipeline`
counts work in flight across regeneration, quarantine,
processing, distribution, shipments, and missions.

`analytics kpi` compares coverage against stated targets --
safety duplication 80%, viability tested 90%, environment
profiled 50%, orderable 60%, characterised 40% -- and exits 1
while any measured KPI misses, with the gap in points.

## Seed longevity

`longevity assess --lot-id ID --assessed-date DATE
--initial-viability-percent N --sigma-years N` records a
viability-equation assessment: probit viability falls by one per
sigma years, the regeneration threshold defaults to 85% of initial
viability, and the monitoring interval is one third of the
predicted time to that threshold (capped at forty years). Record
the storage temperature and seed moisture sigma was estimated
under, the method (`ellis_roberts`, `comparative`, `expert`), and
a confidence level so the forecast can be challenged later.
Recalcitrant lots are refused: the equation assumes drying they
cannot survive.

`longevity fit LOT` estimates sigma from the lot's own viability
history by probit regression, refusing fewer than three tests, a
span under a year, or a non-declining series. `longevity forecast`
lists lots crossing threshold within ten years (exit 1 if any),
`longevity monitoring-due` lists lots past their monitoring
interval, `longevity unassessed` lists live orthodox lots never
assessed, and `longevity project LOT --years N` shows modelled
viability at a future horizon. `longevity dashboard` exits 1
while any lot is modelled below threshold, overdue for
monitoring, or unassessed.

## Cryopreservation

`cryo store --code CODE --accession-id ID --material-type embryo
--protocol TEXT --vessel TANK --position POS --stored-date DATE
--vials N` places recalcitrant or intermediate material at
liquid-nitrogen temperature; a vessel position holds one stored
unit at a time. `cryo event UNIT --kind viability_check
--event-date DATE --vials-used 1 --viability-percent N` records
what happens to the unit: thaws and checks consume vials (the
last vial thaws the unit out), inventories state the physical
count and report variance without adjusting the record, and a
viability check pushes the next check date out by the interval.
`cryo close UNIT discarded|lost --reason ...` closes a unit
honestly. `cryo candidates` lists recalcitrant/intermediate
accessions with no stored cryo backup, `cryo due` lists checks
falling due, `cryo vessels` summarises tank contents, and
`cryo dashboard` exits 1 while candidates, overdue checks,
inventory variances, or near-empty units exist.

## Community seed banks

`community register --code CODE --name NAME --country CC` records
a partner community seed bank. `community lend --code CODE
--bank-id ID --accession-id ID --lot-id ID --quantity-seeds N
--loan-date DATE --due-date DATE` lends seed before planting,
deducting it from the named lot; suspended or closed banks
cannot borrow, and a bank with outstanding loans cannot close.
`community return LOAN --quantity-seeds N --return-date DATE`
records harvest returns -- partial returns included, and surplus
over the loan is welcome because a good harvest multiplies seed;
returned seed rejoins its lot. `community write-off LOAN
--reason ...` closes an unreturned loan honestly.
`community overdue` lists loans past their due date,
`community performance` ranks banks by return ratio,
`community ageing` buckets outstanding loans by days overdue,
and `community dashboard` exits 1 while loans are overdue or
write-offs exist.

## Field trials

`trial plan --code CODE --accession-id ID --site-name SITE
--country CC --season-year YYYY` plants one accession at one
site for characterization, evaluation, or regeneration support,
with replicates, plot size, and isolation recorded. Trials move
planned -> sown -> growing -> harvested (or failed/cancelled
with a reason) via `trial transition`. `trial observe TRIAL
--observation-date DATE` records a field visit: emergence,
flowering, pollinator visits per hour, seed set, yield, and
plant count, at least one metric per visit. `trial show` means
the observations and flags outcrossing trials with under one
pollinator visit per hour and poor seed set. `trial compare
--season-year YYYY` ranks a season by seed set, `trial
pollinators` correlates visitation with seed set across trials,
`trial sites` compares sites over seasons, `trial history
ACCESSION` follows one accession, and `trial sowing-plan`
computes seed needed for a target stand from germination,
emergence, and a safety margin. `trial dashboard` exits 1
while planted trials lack observations or pollinator concern
exists.

## Standards compliance

`compliance scorecard ACCESSION` judges one active accession
against the FAO genebank standards as Sementa operationalises
them: base storage for orthodox material (cryo backup for
recalcitrant), base-lot moisture at most 8%, latest viability at
or above 85% on every live lot, a live safety deposit, at least
1500 live seeds, complete passport documentation, and harvested
regeneration populations at or above the mating-system floor.
Each check answers pass, fail, or not_assessed with evidence --
missing evidence is never compliance. `compliance report` gives
pass rates per standard across the collection, `compliance
gaps --standard NAME` lists failing or unassessed accessions,
and `compliance dashboard` exits 1 while any check fails or
remains unassessed.

## Distribution feedback

`feedback record REQUEST --reported-date DATE` records what a
recipient reports after shipment, in stages: `arrival` (condition
on receipt, observed germination, satisfaction), `growing`, and
`final` (which must state the use outcome -- research, breeding,
conservation, education, commercial, or failed). Feedback only
follows shipment and cannot predate it; an arrival report that
the seed arrived is the evidence that moves a shipped request to
received, while `not_received` leaves it shipped and visible.
`feedback request REQUEST` summarises one request's reports,
`feedback follow-up` lists shipped requests with no arrival
report after 60 days and received requests with no final report
after a year, `feedback recipients` ranks recipients by reporting
reliability and satisfaction, and `feedback gaps` flags reported
germination more than twenty points below the lot's latest vault
test -- a transit or handling signal, not a vault one.
`feedback dashboard` exits 1 while follow-up is due, germination
gaps exist, or shipments are reported not received.

## Herbarium vouchers

`voucher register --code CODE --accession-id ID` records the pressed
specimen that anchors an accession's identity: collector and
collection number, where and when it was gathered, the holding
herbarium, sheet count, and type status (holotype, isotype, and the
other nomenclatural kinds). A sheet starts unmounted;
`voucher mount ID` files it, `voucher digitise ID
--image-reference REF` attaches the scan that makes it digitised
(the reference is the digitisation, not a separate flag), and
`voucher condition ID --condition damaged|lost|deaccessioned`
records damage or loss -- type material is never deaccessioned.
`voucher determine ID --determined-by NAME --determination-date
DATE --genus G --species S` appends a determination: names are
dated opinions, so re-determination adds a row and the latest one
is the sheet's current name, never an edit of the old one.
`voucher show ID` compares that name with the accession's taxon,
and `voucher accession ID` lists every sheet anchoring one
accession.

Mounted sheets travel: `voucher lend --code CODE --voucher-id ID
--borrower-institution NAME --loan-date DATE --due-date DATE`
sends one out (type specimens do not travel; borrowers work from
the image), and `voucher return LOAN --returned-date DATE
--condition good|damaged|poor|lost` settles it, driving the
sheet's own status from the reported condition. `voucher overdue`
and `voucher ageing` chase sheets past due, `voucher borrowers`
ranks institutions by loan history and losses, `voucher coverage`
and `voucher unvouchered` measure how much of the collection is
anchored at all, `voucher types` and `voucher backlog` list type
material and undigitised sheets (types first), and `voucher
mismatches`, `voucher undetermined`, and `voucher stale` surface
sheets whose name disagrees with their accession, was never
determined, or was determined decades ago. `voucher dashboard`
exits 1 while loans are overdue, names disagree, sheets are
undetermined, or active accessions lack a voucher.
`voucher export-dwc` emits every sheet as a Darwin Core
PreservedSpecimen occurrence (current determination as the
scientific name, confidence as the identification qualifier, type
status, collector, and disposition), `voucher label ID` prints the
paper specimen label, and `voucher slips ID` reconstructs the
determination slips accumulated on the sheet.
`voucher holdings`, `voucher collectors`, and `voucher
determiners` summarise sheets per herbarium, collecting effort per
collector, and determination work per botanist (including how much
is revision of earlier names); `voucher redetermination` measures
how often sheets change name and how long names last, and
`voucher recalls` drafts the recall letter for each overdue loan,
escalating past ninety days. `voucher export-meta` and `voucher
export-eml` produce the Darwin Core Archive descriptor and dataset
metadata that accompany the occurrence CSV.

## Population monitoring

`population establish --code CODE --accession-id ID --site-name
NAME --established-date DATE` begins watching the wild population
behind an accession, with a census interval and a breeding-size
target (50 flowering plants by default, the short-term bound of
the 50/500 rule). `population census ID --census-date DATE
--counted-plants N --flowering-plants N` records a revisit count
-- flowering plants are the breeding population drift acts on --
and `population snapshot ID --sample-date DATE --locus L --allele
A --frequency F --sample-size N` records allele frequencies,
which at one locus on one date may be incomplete but never sum
past one. `population trend ID` compounds census change into an
annual rate, `population breeding ID` judges flowering count
against target with the inbreeding increment it implies,
`population heterozygosity ID`, `population drift ID`, and
`population richness ID` measure diversity and allele loss from
the snapshots, `population he-trend ID` regresses heterozygosity
on time, and `population ne ID` estimates effective population
size by the temporal method. `population capture-plan` computes
the mothers and seed needed to capture a rare allele,
`population feasibility ID` checks that plan against the latest
census and a harvest cap, `population recollect` ranks
recollection urgency with reasons, `population sampling-design
ID` designs the next genetic sampling from the evidence so far,
and `population briefing ID` prints the one-page field-visit
briefing. `population declining`, `population due`, and
`population below-target` are the attention queues;
`population dashboard` exits 1 while any of them is non-empty.

## Climate adaptation screening

`climate protocol-add --code CODE --name NAME --stress-type
drought|heat|salinity|flooding|frost|nutrient --intensity-value N
--intensity-min N --intensity-max N` defines a stress treatment:
the intensity a run applies must stay inside the protocol's bounds,
and scores are read on its scale (`--scale-min`, `--scale-max`,
`--scale-direction higher_is_better|lower_is_better`, for damage
scores where lower is better). `climate plan --code CODE
--protocol-id ID --accession-id ID --planned-date DATE` plans a run
for one accession, optionally from a named lot (`--lot-id`) against
a named control accession (`--control-accession-id`); `climate
start ID` sows it. While it runs, `climate score ID --replicate-no
N --trait TRAIT --score-value N --control-value N --scored-date
DATE` records each replicate against its paired control plot --
scores are refused before sowing and after the run closes, and a
misread score is removed with `climate discard-score ID --reason
TEXT` so the correction stays in the audit trail. `climate
complete ID` scores the run off only when every replicate is
scored and every score has its control value, fixing a tolerance
index where 100 is parity with the control and higher is always
more tolerant; `climate fail ID --reason TEXT` and `climate cancel
ID --reason TEXT` close a run without an index. `climate ranking
STRESS` orders accessions by mean index, `climate repeatability`
shows where repeat screenings disagree, `climate gaps` names
accessions never screened for a stress their origin profile argues
for, and `climate dashboard` exits 1 while runs are overdue,
incomplete, unrepeatable, or a coverage gap stands.

Beyond the register, `climate dose-response ID STRESS` fits
tolerance against applied intensity and estimates where the
accession crosses into sensitive, `climate target-match STRESS
INTENSITY` predicts who bears a stated target environment,
`climate profile ID` and `climate summary ID` summarise one
accession across stresses, `climate breadth` ranks donor
candidates by stresses tolerated, `climate discrimination` shows
which protocols actually separate accessions, `climate
priorities` merges coverage gaps and unrepeatable results into
one bench queue, and `climate protocol-card ID` / `climate
briefing ID` print the bench card and run page.

## Grants and budgets


`budget add-grant --code CODE --title TITLE --funder FUNDER
--award USD --start-date DATE --end-date DATE` records a
proposed grant; amounts are USD, stored as integer cents.
`budget add-line ID --category CATEGORY --allocated USD`
divides the award into staff, fieldwork, equipment,
consumables, travel, overhead, and other lines (allocations
never exceed the award), and `budget transition ID active`
opens spending. `budget spend` records expenditure, which
claims against its line while pending until `budget approve`
or `budget reject`; `budget commit` reserves funds for a
purchase not yet invoiced, and spend raised against the
commitment converts the reservation instead of double
counting. Overspend, spend outside the grant period, and
spend after closure are refused; `budget reallocate` moves
only unclaimed allocation between lines, on the record.
`budget burn` compares spend pace with elapsed period,
`budget categories` shows remaining balances, `budget queue`
and `budget ageing` age unapproved spend, `budget expiring`
and `budget reporting` flag grants and funder reports coming
due (exit 1 if any), and `budget dashboard` summarises budget
health (exit 1 if attention). Closure requires settled books;
termination rejects pending spend and cancels open
commitments with the recorded reason.

## Federation

`federation invite --code CODE --name NAME` registers a partner
genebank as an invited node; `--endpoint-reference REF` records the
channel packages travel by (an SFTP drop, a couriered drive, a
mailbox), `--trust provisional|standard|full` and
`--scope passport|inventory|identity|full_collection` bound what
may be exchanged, and `--partner-site-id ID` links a node that is
also a safety-duplication site. `federation node-status ID
--status active` activates it (an endpoint reference is required);
suspending stops new packages in both directions at once, and
retirement is refused while packages are in flight.
`federation prepare --code CODE --node-id ID --direction inbound
--checksum DIGEST --accessions N --taxa N` registers a package with
its counts by entity; the checksum must be a sha256 digest, counted
entities must fall inside the node's scope, and a package stamped
with a schema version ahead of this database is refused. Outbound
packages move `federation send ID` then `federation acknowledge ID
--applied-count N` on the partner's word; inbound packages are
closed with `federation apply ID`, optionally with per-entity
`--applied-accessions N` counts that can never exceed what the
package declared. `federation conflict PACKAGE --entity accessions
--record-key KEY --local-summary TEXT --remote-summary TEXT` logs
an inbound record clashing with a local one; unresolved conflicts
block application until `federation resolve ID --resolution
keep_local|accept_remote|merge_manual --resolved-by NAME` settles
each, or they are waived with `federation waive ID --waived-by
NAME --reason TEXT` — never for provisional-trust nodes.
`federation heartbeat ID` records that a node was heard from;
`federation stale` exits 1 while an active node is silent past the
threshold, `federation performance` ranks throughput and failure
rate per node, `federation ageing` buckets unresolved conflicts,
`federation coverage` shows which entity kinds the active
federation actually shares, and `federation dashboard` exits 1
while any of that needs attention.

## Public catalogue editions

`catalogue create --code CODE --title TITLE --version-label LABEL`
opens a draft edition for an audience (`--audience
public|researchers|internal`) under a licence; internal editions must
use `--licence internal_only`, and public or researchers editions a
reuse licence. `catalogue curate EDITION --accession-id ID` decides
one active accession's place — included by default, with
`--featured`, `--display-name`, `--public-note`, and
`--display-order` shaping its listing, or `--decision excluded
--exclusion-reason TEXT` recording why it is left out; every accession
gets at most one decision per edition. `catalogue submit EDITION`
sends the edition for review and `catalogue publish EDITION` freezes
it: included accessions must still be active, featured entries must
still have orderable seed, and the availability snapshot is refreshed
at publication. Published editions are immutable — corrections are a
new edition created with `--supersedes-id ID`, which supersedes the
old one on publication — and `catalogue withdraw EDITION --reason
TEXT` stops an edition circulating. An `--embargo-until DATE` on a
public edition blocks rendering and release until that date, not
publication. `catalogue export-csv EDITION`, `export-html`, and
`export-text` render a published edition; public renderings show
availability as a band (none to plentiful), never an exact seed
count, and excluded entries never render, while researchers and
internal editions carry the exact snapshot. `catalogue release
EDITION --format csv|html|text` records an issued rendering with its
checksum. `catalogue completeness EDITION`, `catalogue featured
EDITION`, `catalogue stale`, `catalogue embargo`, and `catalogue
dashboard` audit coverage, featuring balance, staleness, and embargo
queues.

## Molecular characterization

`molecular panel-create --code CODE --name NAME --locus-count N`
defines a draft marker panel (`--marker-type ssr|snp|dart|isozyme|
rflp|sequencing`, `--family` naming the crop family it serves);
`molecular panel-activate ID` opens it for sampling and
`molecular panel-retire ID --reason TEXT` closes it without
invalidating fingerprints already taken. `molecular sample-collect
--code CODE --accession-id ID --panel-id ID --collected-date DATE`
takes tissue (`--tissue leaf|seed|seedling|root|embryo|pollen`)
from an active accession; `molecular sample-extract ID
--dna-concentration X` records the extraction yield, and
`molecular call ID --locus LOCUS --allele-a A --allele-b B` records
or corrects one locus call. `molecular coverage ID` shows called
loci against the 80% fingerprint minimum, and `molecular complete
ID` refuses below it, so a mostly-empty plate never counts as a
fingerprint. `molecular fail ID --reason TEXT` and `molecular
discard ID --reason TEXT` keep the reason on the record.
`molecular fingerprint ID` prints one sample's allele profile and
heterozygosity; `molecular duplicates` exits 1 while two accessions
share an identical fingerprint (duplicate suspects to resolve
before distribution, never auto-merged), `molecular
near-duplicates` shows near-identical pairs, `molecular diversity
PANEL` reports allele counts and heterozygosity per locus,
`molecular coverage-gap` counts active accessions still without a
fingerprint by family, and `molecular dashboard` exits 1 while
suspects or stalled samples need attention.
`molecular similarity PANEL`, `molecular neighbours ACCESSION
--panel-id ID`, `molecular distances PANEL`, and `molecular
clusters PANEL` compare fingerprints within a panel; `molecular
private-alleles PANEL` and `molecular core-subset PANEL` show
irreplaceable variants and a greedy core suggestion with its
coverage arithmetic. `molecular certificate SAMPLE` renders one
fingerprint as citable text, `molecular timeline ACCESSION` and
`molecular confirmation ACCESSION` read the sample ledger as
history, and `molecular annual YEAR` reports a year of lab work.

## In-vitro culture

`invitro initiate --code CODE --accession-id ID --initiated-date
DATE` starts a sterile culture line for recalcitrant material
(`--explant`, `--medium`, `--vessel-count`, and
`--subculture-interval-days` shape the line); `invitro multiply
ID` and `invitro root ID` move it through growth stages, and
`invitro subculture ID --event-date DATE --vessels-after N`
records a transfer with `--contaminated-vessels` counted where
seen -- a line whose vessels all contaminate is marked
contaminated with the reason kept. `invitro acclimatise ID --code
CODE --started-date DATE --plantlets-moved N` moves rooted
plantlets to soil, and `invitro complete-batch ID
--plantlets-survived N` establishes the line only on counted
survival. `invitro overdue`, `invitro uncovered`, and `invitro
dashboard` exit 1 while transfers slip or recalcitrant accessions
lack a living line; `invitro coverage`, `invitro contamination`,
`invitro forecast`, and `invitro survival` audit living insurance,
protocol losses, vessel demand, and hardening outcomes.

## Seed orchards

`orchard create --code CODE --name NAME --site SITE
--planting-year YEAR --row-count N --trees-per-row N --spacing-m M`
lays out a planned block (`--purpose`, `--focus-accession-id`,
`--row-spacing-m`, `--isolation-distance-m`, and `--manager` shape
the record); `orchard plant-tree ID --accession-id ID
--row-number N --position N --planted-date DATE` plants one tree
into one grid position (`--clone-code`, `--rootstock`, and
`--health-status` travel with the tree), and `orchard transition
ID planted` then `orchard transition ID bearing
--first-bearing-year YEAR` move the stand through its life.
`orchard tree-health ID --health-status STATUS` records an
inspection and `orchard remove-tree ID --reason TEXT` frees a
position with its history closed. `orchard record-harvest ID
--season-year YEAR --harvest-date DATE --quantity-kg KG` records
one picking from a bearing block, and `orchard harvest-transition
ID tested --germination-percent PCT` then `orchard
harvest-transition ID banked --destination-lot-code CODE` bank
only tested crops at or above the germination floor, while
`orchard harvest-transition ID rejected --reason TEXT` keeps
failures on record. `orchard capacity`, `orchard health`, and
`orchard yield` audit occupancy, standing-tree health, and crop
by season; `orchard isolation`, `orchard ageing`, `orchard
attention`, and `orchard dashboard` exit 1 while blocks sit inside
the isolation floor, pass their retirement-review age, or need
work. `orchard briefing ID`, `orchard quality ID`, `orchard
preview-retire ID`, and `orchard forecast ID` read one block as
its manager does before expensive decisions.

## Passport-data interchange

`interchange create --code CODE --partner-name NAME` registers a
draft exchange package (`--direction`, `--standard`,
`--record-count`, `--checksum`, and `--contact` declare the
manifest); `interchange add-record ID --accession-number NUMBER`
loads one passport record as prepared or received
(`--institute-code`, `--taxon-name`, `--country-of-origin`,
`--biological-status`, `--acquisition-date`, and
`--collecting-number` carry the MCPD core, malformed values
included). `interchange validate ID` scores completeness over
the seven scored fields and materialises findings as issues;
open errors hold the package in draft, warnings may travel.
`interchange issues ID`, `interchange resolve-issue ID`, and
`interchange waive-issue ID --reason TEXT` work the findings,
and `interchange add-issue ID --field-name FIELD --message TEXT`
raises a curator finding validation cannot see. `interchange
dispatch ID --checksum DIGEST` sends an outbound or receives an
inbound validated package only with the checksum of the exact
bytes exchanged; `interchange accept ID` and `interchange reject
ID --reason TEXT` record the verdict, and `interchange archive
ID` files the decided package. `interchange match ID`
reconciles inbound records against local accessions by number
without importing anything; `interchange distribution`,
`interchange partners`, `interchange ageing`, and `interchange
standards` audit completeness bands, partner history, open-issue
age, and claimed standards, while `interchange attention` and
`interchange dashboard` exit 1 while packages await action.

## Controlled crossing

`crossing create --code CODE --accession-id ID --season SEASON
--planned-parents N` plans a crossing block (`--isolation-method`,
`--regeneration-cycle-id`, and `--pollinator` shape the unit);
`crossing add-parent ID --label LABEL` names one parent line
(`--role`, `--plant-count`, `--accession-id`, `--flowering-start`,
and `--flowering-end` travel with the line), and `crossing
set-flowering ID --flowering-start DATE --flowering-end DATE`
corrects a window as plants declare themselves. `crossing isolate
ID` stands the isolation up and `crossing begin-pollination ID`
opens pollination only at or above the mating-system parent
floor, or with `--waiver-reason` on record. `crossing
record-event ID --kind KIND --event-date DATE` records bench work
(`--mother-label`, `--father-label`, `--flowers-treated`,
`--seed-set-count`, and `--operator` name the combination);
pollination requires both parents in flower that day, and seed
set is counted later on the mother, capped by flowers pollinated.
`crossing harvest ID` and `crossing close ID` finish a block,
while `crossing cancel ID --reason TEXT` ends one before harvest
with its history kept. `crossing adequacy ID`, `crossing
synchrony ID`, `crossing overlap ID`, and `crossing seed-set`
audit parent numbers, flowering overlap, and combinations;
`crossing attention` and `crossing dashboard` exit 1 while blocks
need decisions. `crossing briefing ID`, `crossing quality ID`,
`crossing preview-cancel ID`, and `crossing preview-shortfall ID`
read one block before expensive commitments.

## Safety verification

`verify plan --code CODE --partner-site-id ID --scheduled-date
DATE --sample-size N` draws a black-box sample oldest-unverified
first (`--method` and `--verifier` shape the round); `verify
dispatch ID` sends the request without expected counts and
`verify start ID` marks shelf work begun. `verify observe ID
--condition CONDITION` records what the verifier found
(`--observed-seeds` and `--observed-date` carry the count);
intact packets inside tolerance confirm and refresh the deposit,
anything worse opens a graded discrepancy case automatically.
`verify investigate ID`, `verify resolve ID --reason TEXT`, and
`verify write-off ID --reason TEXT` work cases to evidenced
answers or accepted losses, while `verify complete ID` refuses
pending items and unresolved critical cases. `verify coverage
ID` and `verify coverage-by-site` report confirmed share inside
the interval, separating never-confirmed from stale; `verify
overdue`, `verify discrepancies`, and `verify dashboard` exit 1
while rounds slip or cases stand open. `verify briefing ID`,
`verify site-briefing ID`, `verify quality ID`, `verify
preview-plan ID --sample-size N`, and `verify preview-complete
ID` read rounds and sites before commitments are recorded.

## Fulfilment

`fulfilment shortfall --request-id ID --accession-id ID
--quantity-wanted N` states the unpromised gap on one request
line, and `fulfilment allocation-shortfall --accession-id ID
--quantity-seeds N` states what today's orderable stock cannot
cover (`--allow-untested` widens the pool). `fulfilment
backorder-open --code CODE --request-id ID --accession-id ID
--line-quantity N` opens a wait for exactly that shortfall
(`--priority`, `--needed-by`, and `--notes` shape the promise);
`fulfilment backorder-create --code CODE --request-id ID
--accession-id ID --quantity-wanted N` opens one directly
(`--requested-date` backdates honestly). One open wait per
request line is enforced. `fulfilment fill ID --lot-id ID
--quantity-seeds N` fills from a live lot of the accession,
passing seed-health blockers and the viability floor
(`--waiver-reason` excuses viability only, on record); fills
merge into distribution items, allocating before approval and
deducting after it. `fulfilment cancel ID --reason TEXT` closes
a remainder with its reason kept. `fulfilment queue` lists open
waits needed-by then age (`--limit` caps the page); `fulfilment
overdue`, `fulfilment ageing`, `fulfilment rates`, `fulfilment
demand`, `fulfilment recipients`, and `fulfilment cohorts`
audit broken dates, stale remainders, promise-keeping by
recipient and cohort, and demand beside orderable seed, while
`fulfilment request ID` reads one request's items, waits, and
holds together. `fulfilment reserve --code CODE --lot-id ID
--request-id ID --quantity-seeds N --reason TEXT` fences lot
seed for one request against free seed (`--held-date` and
`--expires-date` set the window, `--notes` carry detail); the
holder is never blocked by its own hold. `fulfilment release
ID` returns held seed to the pool (`--reason` teaches sizing),
`fulfilment consume ID` closes a hold as its seed ships, and
`fulfilment consume-request ID` consumes every live hold on a
request at dispatch. `fulfilment pressure`, `fulfilment
expiring`, and `fulfilment lot ID` read held beside free seed;
`fulfilment sweep` expires lapsed holds and overdue waits, and
`fulfilment preview-sweep` names what it would close first.
`fulfilment overdue`, `fulfilment expiring`, and `fulfilment
dashboard` exit 1 while promises need a curator. `fulfilment
briefing`, `fulfilment request-briefing ID`, `fulfilment quality
ID`, `fulfilment portfolio-quality`, `fulfilment preview-fill ID
--lot-id ID --quantity-seeds N`, and `fulfilment preview-reserve
--lot-id ID --quantity-seeds N` read waits and rehearse moves
before recording them.

## Packaging

`packaging create --code CODE --lot-id ID --quantity-seeds N`
seals one packet from a live lot (`--container-type`,
`--seal-method`, `--chamber-id`, `--sealed-date`,
`--moisture-percent`, `--position-label` refine it). Packet
quantities subdivide the lot total and never deduct from it;
live packets may not sum past the lot quantity. Sealing above
8% moisture is refused unless `--waiver-reason TEXT` records
why, and unmeasured moisture stays absent rather than zero.
`packaging list`, `packaging show ID`, `packaging open ID`
(`--purpose` recorded), `packaging reseal ID` (moisture
re-measured or cleared, never carried forward),
`packaging quarantine ID`, and `packaging discard ID --reason
TEXT` work the lifecycle; a resealed packet keeps that status
and its opened date as history. `packaging inspect ID
--inspector NAME` records seal condition, label legibility,
and weight; a compromised or failed seal quarantines a sealed
packet in the same transaction, while reseal/relabel actions
record intent for bench work. `packaging coverage` and
`packaging lot ID` compare packaged against loose seed per lot
(over-packaged lots named first), `packaging census` counts
live packets per chamber including unassigned, `packaging mix`
shows containers and seal methods with trouble rates, and
`packaging seal-age` bands closure ages. `packaging due`,
`packaging compromised`, `packaging moisture`, `packaging
drift`, and `packaging dashboard` exit 1 while inspection,
seal-verdict, moisture-risk, or weight-drift findings stand.
`packaging outcomes` aggregates what inspections have been
finding (condition and action tallies, label failures, bad-seal
share). `packaging briefing`, `packaging lot-briefing ID`,
`packaging quality ID`, `packaging portfolio`, `packaging preview-pack`, `packaging preview-open`,
`packaging checklist PHASE`, `packaging glossary`, `packaging
faq`, and `packaging methods` grade packets and rehearse
sealing and opening before hands touch film.

## Storage pests

`pest trap-install --code CODE --chamber-id ID --trap-type TYPE
--target-pest NAME --position-label TEXT` places a pheromone,
sticky, light, or pitfall trap in a live chamber
(`--installed-date` backdates honestly, `--lure-expires-date`
starts the replacement clock, `--notes` carry siting reasoning);
decommissioned chambers take no traps, maintenance chambers do.
`pest check ID --checker NAME --catch-count N` reads an active
trap (`--checked-date`, `--species-identified`, and `--notes`
shape the record); a catch of ten or more is recorded and
flagged at escalation, never refused. `--action replace_lure`
needs `--lure-expires-date` and moves the expiry onto the trap;
`--action retire_trap` closes it with `--reason` (or the notes);
`--action escalate` hands the reading to pest response.
`pest trap-retire ID --reason TEXT` and `pest trap-lose ID
--reason TEXT` close devices deliberately or as not found, and
`pest checks ID` reads one trap's history newest first.
`pest treatment-plan --code CODE --chamber-id ID
--treatment-type TYPE --target-pest NAME --planned-date DATE
--reason TEXT` plans freezing, fumigation, heat, anoxia, or
cleaning (fumigation and anoxia also need `--operator`);
`pest treatment-start ID` begins it, refusing a second running
treatment in the same chamber; `pest treatment-complete ID
--clearance-date DATE` stamps completion and the day seed may
return; `pest treatment-cancel ID --reason TEXT` calls a plan
or a running treatment off with the reason kept. `pest overdue`,
`pest lures`, and `pest escalated` exit 1 while traps go unread
past thirty days, lures die inside fourteen, or a latest catch
stands at escalation; `pest coverage` ranks chamber types by monitored share,
`pest hotspots`, `pest trend`,
`pest species`, `pest history ID`, and `pest risk` read catch
concentration, monthly movement, identified species, one
chamber's interventions, and risk ranking that counts
unmonitored chambers as risk. `pest dashboard` names chambers
under treatment and exits 1 while anything needs a storekeeper;
`pest briefing`, `pest chamber-briefing ID`, `pest quality ID`,
`pest chamber-quality ID`, `pest portfolio-quality`,
`pest preview-treatment --chamber-id ID --treatment-type TYPE`,
and `pest preview-check ID --catch-count N` read standing and
rehearse moves before recording them.

## Seed treatment and priming

Treatment prepares a measured aliquot of a stored lot for sowing
or distribution: priming to wake seed up, coating or pelleting
to protect it and make it handleable, disinfection against
seed-borne disease, scarification of a hard coat, stratification
to break dormancy. It is distinct from processing, which turns
intake seed into storable seed and is judged on yield and
moisture; treatment starts from a finished lot and is judged on
germination and contamination afterwards.

The aliquot quantity is capped by the lot but never deducted
from it. Treated seed is still the collection's seed on the
bench; the lot ledger moves at distribution or sowing, so
deducting at planning would strand seed behind cancellations
and double-count dispatch.

### Lifecycle

`planned -> in_progress -> completed -> released | rejected`,
with `cancelled` available from planned or in-progress only. A
completed batch must be judged, never cancelled into silence;
rejection and cancellation both require a reason on record.

- Priming, coating, and pelleting must report
  `post_germination_percent` at completion — germination
  response is what those types are for. Disinfection,
  scarification, and stratification may complete on other
  evidence, but record germination whenever it was measured.
- Release requires germination at or over the 80% release
  floor (`SEED_TREATMENT_RELEASE_FLOOR_PERCENT`), or a waiver reason
  stored in `decision_reason`. The floor sits below the 85%
  distribution viability floor because treatment is often
  applied precisely to struggling lots.
- A contamination observation strictly over 5%
  (`SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT`) flags the batch and
  blocks release without a waiver, however good germination
  looks. Exactly 5% does not flag.
- Observations (moisture, temperature, germination,
  contamination, visual) belong to the bench window: while the
  batch runs or just after completion, dated inside the
  started-to-completed window, never in the future.
- A batch in progress beyond 45 days (`SEED_TREATMENT_STALE_DAYS`)
  is stale — long enough for the longest stratification the
  bench runs, so anything beyond it needs finding, not patience.

Germination uplift compares post-treatment germination with the
parent lot's latest viability test, baseline date stated:
uplift against last season's test and last week's are different
claims. Unmeasured uplift reports as null, never zero.

### Commands

| Command | Purpose |
| --- | --- |
| `treatment plan` | Plan an aliquot against a live lot |
| `treatment list` / `show` | Browse batches, filter by status/type/lot/operator |
| `treatment start` | Begin the protocol at the bench |
| `treatment observe` / `observations` | Record and read bench readings |
| `treatment complete` | Finish, recording germination where required |
| `treatment release` | Release, with `--waiver-reason` when a gate is missed |
| `treatment reject` / `cancel` | Judge unfit, or abandon, reason required |
| `treatment uplift` | One batch against its lot baseline |
| `treatment rates` | Release rate and outcomes by type |
| `treatment workload` | Planned, running, overdue work per operator |
| `treatment overdue` | Running past the stale ceiling (exit 1 if any) |
| `treatment uplift-report` | Measured uplift by type, weakest named |
| `treatment contamination` | Flagged batches needing action (exit 1 if any) |
| `treatment protocols` | Each named protocol on its own record |
| `treatment lot-history` | Everything treatment has done to one lot |
| `treatment decision-ageing` | Completed batches awaiting judgement, aged |
| `treatment dashboard` | Bench health (exit 1 while attention is owed) |
| `treatment briefing` | The bench as the collection manager reads it |
| `treatment quality` / `portfolio-quality` | Audit-readiness grades, worst first |
| `treatment preview-release` / `preview-plan` | Rehearse decisions, writing nothing |
| `treatment checklist` / `glossary` / `faq` | Bench guidance by phase and term |
| `treatment methods` | Definitions and thresholds behind the reports |

Release rate divides released by judged (released + rejected);
cancelled batches are counted beside the rate but never inside
it, so slow protocols are not punished for being slow and
frequently-cancelled ones still show. Protocol performance
groups by protocol name and type together, since one label can
hide two recipes.

## Glasshouse compartments and bench bookings

Growing space is promised by the day. A compartment is one
climate-controlled room (`tropical`, `temperate`, `arid`, `cold`)
with a fixed bench count and total bench area; a bench booking
reserves some of those benches over an inclusive date window for
one purpose (`regeneration`, `characterization`, `quarantine`,
`trial`, `nursery`), optionally naming the accession being grown.
Nursery and trial work may name no accession, but a named
accession must exist and must not be deaccessioned.

`glasshouse compartment-create --code CODE --name NAME
--climate-zone ZONE --bench-count N --bench-area-m2 M2` registers
a room; `glasshouse compartment-list` and
`glasshouse compartment-show ID` read the estate, and
`glasshouse compartment-status ID open|maintenance|closed` moves
a room between states. Maintenance and closed rooms refuse new
confirmations, but active bookings keep growing and confirmed
promises still activate; both are named in the dashboard until
they finish, so works and growing are reconciled by a person
rather than by cancelling plants.

`glasshouse booking-request --code CODE --compartment-id ID
--purpose PURPOSE --benches-reserved N --start-date DATE
--end-date DATE --requester NAME` lodges an ask. A requested
booking fences nothing: it shows as contention and demand, but
only confirmation promises benches. `glasshouse confirm ID`
promises them when the room is open and the peak daily overlap of
confirmed and active bookings, plus this booking, fits the bench
count on every day of the window. The peak is computed day by
day, so neighbours that never share a day never stack; a refusal
names the peak date so the window can shift. Asking for more
benches than the room has refuses at request time.
`glasshouse preview-confirm ID` and `glasshouse preview-request
--compartment-id ID --benches-reserved N --start-date DATE
--end-date DATE` rehearse both decisions without writing,
including rival requested demand.

`glasshouse activate ID` marks plants on the benches, only
inside the booked window. `glasshouse complete ID` clears them:
from active at any time, or from confirmed once the window has
fully passed unactivated (recorded as elapsed). A confirmed
booking inside its window must activate or cancel, so a forgotten
activation stays visible. `glasshouse cancel ID --reason TEXT`
withdraws a requested, confirmed, or active booking with the
reason kept on the record. `glasshouse booking-list` and
`glasshouse booking-show ID` read bookings back.

Reports: `glasshouse occupancy --on-date DATE` states reserved,
free, and requested benches per room; `glasshouse utilization
--start-date DATE --end-date DATE` counts committed bench-days
clipped to the window against capacity; `glasshouse upcoming`
names confirmed starts inside the warning window (14 days) and
confirmed bookings late to activate; `glasshouse overdue` lists
active bookings past their end date, marking those beyond the
7-day grace; `glasshouse purpose-mix` and
`glasshouse requester-load` share committed bench-days by purpose
and requester; `glasshouse contention` lists requested bookings
that cannot confirm as things stand, with shortfall and peak
date. `glasshouse dashboard`, `glasshouse contention`, and
`glasshouse overdue` exit 1 while they need a curator.
`glasshouse briefing [--compartment-id ID]`,
`glasshouse quality ID`, `glasshouse portfolio-quality`,
`glasshouse checklist PHASE`, `glasshouse glossary`,
`glasshouse faq`, and `glasshouse methods` serve the judgement
layer: readings, room grades with published deductions, and the
definitions behind every threshold.

## Imaging

`imaging plan --code CODE --lot-id ID --device-name NAME
--operator NAME --session-date DATE --seeds-imaged N` plans a
photographic sitting over a sample from one lot (`--purpose` is
`sizing`, `colour`, `damage`, `purity`, or `identification`, and
`--notes` carries what the pictures should be read against). The
sample cannot exceed the lot, the date cannot sit in the future,
and a device name resolving to retired equipment refuses, though
an unregistered bench camera passes. `imaging capture ID
--image-checksum HEX` records the sha256 of the image set, which
stays outside the database; the digest is what later analysis
proves it read. `imaging measure ID --trait TRAIT
--sample-count N --mean-value X --min-value X --max-value X
--stddev X` records one trait summary (`length_mm`, `width_mm`,
`area_mm2`, `roundness`, `colour_score`, or `damage_percent`),
replacing the earlier summary for that trait while the session is
captured or analysed; sample counts are per trait, because
segmentation attrition is real and should stay visible.
`imaging analyse ID` requires at least one measurement, and
`imaging accept ID` requires length, width, and damage together
with mean damage at or under ten percent, unless
`--waiver-reason TEXT` records why higher damage is understood;
the waiver is kept in the session notes beside the figure it
excuses. `imaging reject ID --reason TEXT` closes a captured or
analysed session whose pictures cannot be trusted -- rejection is
for blurred frames and wrong packets, never for unwelcome
findings. Accepted numbers freeze; better analysis is a new
session. `imaging session-list`, `imaging session-show ID`,
`imaging measurements ID`, and `imaging summary ID` read sessions
back with their traits, missing required traits, uniformity
flags (coefficient of variation past 25% of the mean), and gate
standing.

`imaging coverage` states live lots by standing -- accepted
evidence, awaiting a verdict, never imaged -- since pictures
without a judgement are work in progress, not coverage.
`imaging trait-means` reads accepted trait evidence per accession,
weighted by seeds measured. `imaging damage-queue` lists open
sessions over the damage ceiling worst first, `imaging uniformity`
lists flagged traits, and `imaging stale` lists planned or
captured sessions older than thirty days; all three exit 1 while
they stand, as does `imaging dashboard`. `imaging
device-throughput` and `imaging operator-throughput` read
sittings, seed photographed, and verdicts per device and
operator, `imaging purpose-mix` shows what the camera is actually
for, and `imaging lot ID` reads one lot's whole imaging history.
`imaging briefing`, `imaging quality ID`, and `imaging
portfolio-quality` grade open sessions worst first, every
deduction naming its remedy. `imaging preview-plan --lot-id ID
--seeds-imaged N` and `imaging preview-accept ID` rehearse the
two consequential moves without writing, sharing their blockers
with the operations themselves. `imaging checklist PHASE`,
`imaging glossary`, `imaging faq`, and `imaging methods` serve
the bench discipline and thresholds behind the numbers.

## Quality audits and
     corrective actions" section, after Fulfilment. The CLI group
     is "capa": top-level "audit" is the audit log and "quality"
     is data quality. -->

## Quality audits and corrective actions

Compliance measures the collection against the FAO bar and the
risk register imagines losses in advance; the `capa` group
records the bank examining its own work and owing itself fixes.
`capa plan --code CODE --audit-type TYPE --scope-area AREA
--auditor NAME --scheduled-date DATE` puts an audit on the
calendar (internal, external, accreditation, or partner; storage,
viability, documentation, distribution, safety, or facilities),
and `capa start ID --conducted-date DATE` begins fieldwork,
stamping when the audit was actually conducted. Early starts need
no waiver and the scheduled date stays on record, so
plan-versus-actual variance remains readable; a conducted date in
the future is refused. `capa raise --code CODE --audit-id ID
--severity SEVERITY --area AREA --description TEXT --owner NAME
--due-date DATE` records one proved defect against an audit under
way or completed, severity graded by consequence (observation,
minor, major, critical) and the due date anchored no earlier
than the conducted date. `capa finding-start ID` picks a finding
up, `capa resolve ID --corrective-action TEXT` records the
owner's claim that the fix landed, and `capa verify ID
--verified-by NAME` closes it -- never by the owner, however the
name is spelt, because verification is the independent check the
programme rests on. Verified findings never reopen; recurrence
is a new finding, and `capa repeats` shows where the same area
keeps failing across distinct audits.

`capa complete ID --outcome OUTCOME` records the judgement only
when the findings permit it: no pass beside an unverified major
or critical finding, no conditional beside an unverified
critical, and fail always recordable, because refusing to write
down failure would be the worst finding of all.
`capa preview-complete ID --outcome OUTCOME` and
`capa preview-verify ID --verified-by NAME` rehearse both gated
moves and name their blockers while writing nothing.
`capa cancel ID --reason TEXT` calls a planned or in-progress
audit off with the reason kept in its notes; its findings survive
with owners and due dates intact, because cancelling the
examination does not cancel corrective actions already proved
necessary.

`capa overdue` and `capa due-soon` list unverified findings past
due or inside the fourteen-day warning window, worst severity
first, exiting 1 while any stand -- resolved claims included,
since the promise was a verified fix and verification, not the
claim, stops the clock. `capa heatmap` maps unverified exposure
by area and severity, `capa owners` splits corrective load per
owner, `capa outcomes` states pass, conditional, fail, and
cancelled counts by audit type without hiding cancellations, and
`capa ageing` bands unverified findings by days since the audit
proved them, naming stale ones past sixty days. `capa dashboard`
exits 1 while critical findings sit overdue, audits slip
unstarted, or stale findings accumulate; `capa briefing` and
`capa audit-briefing ID` translate the backlog and one audit into
readings managers can repeat, `capa quality ID` and
`capa portfolio-quality` grade housekeeping worst first, and
`capa checklist PHASE`, `capa glossary`, `capa faq`, and
`capa methods` serve the bench discipline beside the records.

## Moisture equilibration

Processing records that a drying step happened; the `drying`
group records the session that makes sealing safe. `drying start
--code CODE --lot-id ID --method METHOD --operator NAME
--target-moisture-percent N --initial-moisture-percent N` opens
a batch for a live lot that starts over target -- seed already
at target needs sealing, not a session, and is refused. Methods
run from drying room and silica gel to oven, freeze-dry, and
ambient shade.

`drying reading --code CODE --batch-id ID --moisture-percent N
--temperature-c N --relative-humidity-percent N --reader NAME`
logs one measurement, never before the session start and never
in the future. `drying equilibrate ID` calls the batch stable
only when at least two readings agree within 0.3 points and the
latest sits at or under target; blockers name the missing
evidence. A later reading that climbs over target reopens the
batch to drying in the same transaction, because rooms get
humid and silica exhausts. `drying release ID` then releases
proved seed to storage, stamping final moisture from the latest
reading. `drying fail ID --reason TEXT` and `drying cancel ID
--reason TEXT` close sessions without release, readings kept.

`drying stalled` lists active batches older than twenty-one
days or unmeasured for a week, `drying above-target` ranks
batches still reading wet, and `drying release-ready` names
equilibrated seed awaiting release; all exit 1 while any stand.
`drying methods` states speed with failures beside releases,
`drying trend ID` fits the drying slope and forecasts the
target date with its confidence, `drying forecast` orders
active batches rising and stalled first, and `drying exposure
ID` reads the humidity a batch actually dried in. `drying
dashboard`, `briefing`, `quality`, `portfolio-quality`,
`preview-equilibrate`, `preview-release`, `checklist`,
`glossary`, `faq`, and `method-notes` follow the house pattern.

## Contract grow-outs

Regeneration grows accessions on the bank's own ground; the
`growout` group records multiplication handed to outside growers
-- farms, institutes, companies, cooperatives, individuals --
under season contracts. `growout contract-add --code CODE
--grower-name NAME --grower-type TYPE --country CC
--season-year YEAR --payment-terms TERMS` drafts a contract
(per-kilo, per-lot, fixed-fee, or in-kind payment), and
`growout plan --code CODE --contract-id ID --accession-id ID
--crop-name NAME --area-hectares N --seed-sent-grams N
--expected-harvest-date DATE` drafts plantings against it, even
before signing, so acreage can be sized during negotiation. The
expected harvest must sit inside the contract's season window,
which catches harvest dates a year adrift from their contract.

`growout activate ID --signed-date DATE` signs the contract into
activity; the date may be backdated to when paper changed hands
but never postdated. Sowing is the gated step: `growout sow ID`
refuses while the contract is still draft, and the sowing date
cannot be in the future or after the expected harvest it must
produce. `growout growing ID` records emergence,
`growout harvest ID --harvested-grams N` weighs the bulk crop in
the grower's store (a zero harvest is recorded with
`growout fail ID --reason TEXT` instead, as is any loss from
drought to mould in drying), and `growout cancel ID --reason
TEXT` calls a planting off deliberately before any harvest
exists.

Harvest is not return. `growout return ID --returned-grams N
--germination-percent N` banks the cleaned seed: returned weight
may trail the harvest but never exceed it, germination must be
measured, and a result below the 70% floor is refused unless
`--waiver-reason TEXT` records why this lot is banked anyway,
appended to the notes beside the figure it excused.
`growout preview-activate ID` and `growout preview-return ID`
rehearse both gated moves and name their blockers while writing
nothing. `growout complete ID` closes a season only when every
planting has ended; `growout terminate ID --reason TEXT` ends a
contract early without silently closing its plantings, which
reports keep naming until each one is accounted for.

`growout overdue` lists seed owed back on both clocks --
harvested crops past the thirty-day return grace period, and
standing crops past their expected harvest -- exiting 1 while
any stand; `growout due-soon` does the same for harvests inside
the fourteen-day warning window. `growout workload` splits open
acreage and seed exposure per grower, `growout seasons` compares
contracting years whole with failures stated beside returns, and
`growout yields` judges multiplication (returned over sent) and
germination per lot and per crop, flagging lots under twice the
seed sent or below the germination floor. `growout dashboard`
exits 1 while returns are overdue, plantings sit on unsigned or
terminated contracts, or below-floor lots were banked;
`growout briefing` and `growout contract-briefing ID` translate
the programme and one contract into readings managers can repeat,
`growout quality ID` and `growout portfolio-quality` grade
contract housekeeping worst first, and `growout checklist
PHASE`, `growout glossary`, `growout faq`, and `growout methods`
serve the contracting discipline beside the records.

`growout trend` reads multiplication season over season,
`growout reliability` blends each grower's returns, germination,
and late returns into one recontracting score, `growout crops`
summarises multiplication per crop, and `growout forecast`
orders open plantings by return deadline, riskiest first.

## Seed destruction and disposal

Some seed must leave the collection for good: lots that no longer
germinate, packets under quarantine condemnation, duplicates beyond
any safety margin, deaccessioned material, lots whose chemical
treatment has expired. The `disposal` group records that ending as
a witnessed, certified act rather than a trip to the waste bin,
where viable or infected seed could germinate, spread, or simply
become unaccountable. `disposal request --code CODE --reason REASON
--method METHOD --requested-by NAME [--scheduled-date DATE]` opens
an order (non_viable, contaminated, quarantine_condemned,
deaccessioned, duplicate_excess, or expired_treatment; incineration,
autoclave, deep_burial, chemical_devitalisation, or
composting_heat), and `disposal add-item --code CODE --order-id ID
--lot-id ID --quantity-seeds N` builds its manifest, one line per
lot, never claiming more seed than the lot holds. Items attach only
while the order is requested or approved; after execution the
manifest is frozen history.

`disposal approve ID --approved-by NAME [--scheduled-date DATE]`
authorises the destruction, and the approver is never the
requester, however the name is spelt; a scheduled date must be set
by approval at the latest. `disposal reject ID --reason TEXT`
refuses a request with the grounds kept in its notes, and
`disposal cancel ID --reason TEXT` calls an approved destruction
off the same way, manifest lines retained to show what was spared.
`disposal execute ID --witness NAME [--executed-date DATE]` records
the act done before a witness who is not the requester; an empty
manifest, a future date, or a line claiming seed the lot no longer
holds all refuse, while early and late executions record their true
variance against the schedule. `disposal certify ID
--certificate-reference REF` closes the file with the proof itself.
Executing an order does not move lot quantities: stock corrections
stay with recorded lot adjustments and discards, which own holdings
truth including any remainder of a partly destroyed lot.

`disposal pending`, `disposal overdue`, `disposal due-soon`, and
`disposal uncertified` list the four waits -- approval, missed
execution dates, executions inside the seven-day warning window,
and certificates still owed -- exiting 1 while any stand, so cron
notices condemned seed ageing beside live stock. `disposal
by-method` and `disposal by-reason` split orders and seed destroyed
across every method and reason, zeroes included, with shares of
seed actually destroyed; `disposal destroyed` totals seed destroyed
by year and method, counting executed-but-uncertified seed because
the seed is gone whether or not the paperwork has caught up.
`disposal summary ID` shows one order whole with its next step, and
`disposal dashboard` exits 1 while executions are overdue, approvals
or certificates age past their thresholds, or an approved order has
an empty manifest. `disposal briefing` and `disposal
order-briefing ID` translate the position into readings, `disposal
quality ID` and `disposal portfolio-quality` grade open orders
worst first, and `disposal preview-approve ID --approved-by NAME`
and `disposal preview-execute ID --witness NAME` rehearse the gated
moves, naming blockers while writing nothing. `disposal checklist
PHASE`, `disposal glossary`, `disposal faq`, and `disposal methods`
serve the bench discipline beside the records.

`disposal trend` reads executed destruction by year with
certification beside it, `disposal requesters` summarises who
asks and how requests end, `disposal adherence` measures
executions against scheduled dates, and `disposal backlog`
orders open orders by the wait each is stuck in.

## Controlled documents and acknowledgements

Audits prove where practice fell short; the `documents` group
holds the instruction itself -- the procedure, work instruction,
form, policy, or manual staff are meant to follow today, under
version control with a named owner, a review date, and staff
signatures. `documents create --code CODE --title TITLE
--doc-type TYPE --owner NAME --area AREA --version-label LABEL`
opens a draft (storage, viability, documentation, distribution,
safety, or facilities), optionally declaring `--supersedes-id ID`
for the live document it will replace and a planned
`--review-due-date DATE`. Draft metadata revises with
`documents revise ID`; `documents submit ID` sends the text for
review and `documents return ID --reason TEXT` sends it back,
the reviewer's objection kept in the notes.

Only an in-review document can take effect:
`documents make-effective ID --effective-date DATE
--review-due-date DATE` stamps when staff came under the text
(today by default, never in the future), demands a review date
after it, and retires a declared predecessor to superseded in
the same transaction, so no morning has two live answers. A
second effective document with the same title in the same area
is refused unless it supersedes the first, however the title is
capitalised. `documents withdraw ID --reason TEXT` retires a
draft or live document without a successor, the reason appended
to its notes permanently; superseded and withdrawn texts stay
readable as history and never revive.

`documents acknowledge --code CODE --document-id ID
--staff-name NAME` records a reader's signature against an
effective version only, dated no earlier than the version took
effect and never in the future, one signature per person per
document however the name is spelt. `--training-required` flags
teaching owed at signing; `documents complete-training ID`
dates it when the reader can do the step unaided, never before
the signature. Signing a successor is a new acknowledgement:
the change is what each signature certifies.

`documents review-queue` lists live documents past their review
date or due inside sixty days, soonest first, exiting 1 while
any stand; `documents overdue-reviews` is the past-due subset,
still governing until revised, superseded, or withdrawn --
improvising around stale wording is worse than following it
while the owner re-reads. `documents coverage` names who has
signed each live text and whose training is owed, with no
invented percentage: the register knows who signed, not the
full roster who should. `documents owners` and
`documents breakdown` show load by owner, area, and type with
gaps stated at zero. `documents dashboard` exits 1 while
reviews are overdue, live texts unsigned, or training stale;
`documents briefing` and `documents document-briefing ID`
translate the position into readings, `documents quality ID`
and `documents portfolio-quality` grade housekeeping worst
first, and `documents preview-effective ID` and
`documents preview-acknowledge --document-id ID` rehearse the
gated moves naming every blocker while writing nothing.
`documents checklist PHASE`, `documents glossary`,
`documents faq`, and `documents methods` serve the discipline
beside the records.

`documents horizon` groups live reviews by due quarter,
`documents signing-trend` reads acknowledgements and training
by year, `documents owner-risk` ranks owners by stale load, and
`documents lineage` lists supersession chains deepest first.

## Laboratory chemical store

Viability and health testing run on reagents, and a reagent is
only as trustworthy as its shelf life and storage. The
`chemicals` group keeps the substance apart from the bottle: a
chemical product carries the CAS number, hazard class, storage
zone, unit, and reorder level, while each chemical batch is one
delivered lot with its own quantity, received date, and expiry
clock. `chemicals product-add --code CODE --name NAME
--hazard-class CLASS --storage-zone ZONE --unit UNIT` registers
a substance (flammable, corrosive, toxic, oxidising, irritant,
environmental, or none; flammables_cabinet, acids_cabinet,
general_store, cold_room, or desiccator; ml, g, litre, or kg),
with optional `--cas-number`, `--reorder-level`, and
`--sds-reference`. The hazard gate is enforced at registration:
flammables live only in the flammables cabinet and corrosives
only in the acids cabinet, and any other pairing is refused
before a bottle reaches a shelf. A CAS number may be absent --
mixtures and media often have none -- but a recorded one must
match the registry pattern of digits and hyphens.

`chemicals batch-receive --code CODE --product-id ID
--lot-reference LOT --quantity-received N --received-date DATE
--expiry-date DATE` books a delivered lot onto the shelf;
receipt cannot sit in the future, expiry must fall after
receipt, and remaining quantity starts equal to received.
`chemicals batch-open ID` breaks the seal and stamps the opened
date, because consumption is allowed only from an opened batch
-- the unbroken seal is evidence nobody has drawn from the
bottle. `chemicals batch-consume ID --amount N` draws reagent
for bench work, refusing unopened, expired, quarantined, and
withdrawn stock as well as amounts beyond what remains; drawing
the last of a bottle depletes it in the same move.
`chemicals batch-quarantine ID --reason TEXT` holds a damaged,
recalled, or doubtful lot out of use, and
`chemicals batch-release ID --reason TEXT` returns it to stock
with the clearance recorded and its original opened date kept.
`chemicals batch-dispose ID --reason TEXT` writes a lot off
through the hazardous-waste route, but only once it is expired
or quarantined: live, in-date stock has no disposal shortcut,
and the disposed remainder stays on record as ordering
evidence. `chemicals product-withdraw ID --reason TEXT` retires
a substance terminally; it takes no new batches, its remaining
bottles cannot be opened or drawn from, and reports keep
flagging it until the shelf is actually cleared.

`chemicals expired` lists batches past expiry still occupying a
cabinet and `chemicals expiring-soon` the usable batches inside
the thirty-day warning window, soonest expiry first with hazard
breaking ties; both exit 1 while any stand. A batch expiring
today is still usable today. `chemicals low-stock` names active
products whose fresh usable stock -- in-stock and opened lots
still in date, quarantined and expired quantity excluded -- sits
at or below the reorder level, exiting 1 likewise, so a recalled
or lapsed bottle cannot silence the reorder warning.
`chemicals quarantine-queue` reviews lots on hold with their
reasons, `chemicals inventory` grids products and usable batches
by hazard and zone for the monthly cabinet walk, and
`chemicals consumption` reports received, remaining, and
consumed per product with disposed waste stated beside bench
usage rather than flattering it. `chemicals dashboard` exits 1
while expired stock sits in a cabinet, batches expire inside
the window, shelves run low, holds await decisions, withdrawn
products still hold usable stock, or hazardous products lack an
SDS reference; `chemicals briefing` and
`chemicals product-briefing ID` translate the shelf into
readings managers can repeat, `chemicals quality ID` and
`chemicals portfolio-quality` grade product housekeeping worst
first, and `chemicals preview-consume ID --amount N` and
`chemicals preview-dispose ID` rehearse the gated moves and name
their blockers while writing nothing. `chemicals checklist
PHASE`, `chemicals glossary`, `chemicals faq`, and
`chemicals methods` serve the bench discipline beside the
records.

`chemicals horizon` groups usable batches by expiry quarter,
`chemicals trend` reads received and consumed quantity by
receipt year, `chemicals hazard-risk` ranks expired and
quarantined weight by hazard class, and `chemicals cover`
expresses usable stock as a multiple of each reorder level.

## Insect pollination in regeneration cages

Crossing plans parentage parent by parent; the `pollination`
group records the plainer cage question: which insects were
shut in with an accession while it flowered, and did seed
follow? `pollination order --code CODE --species SPECIES
--supplier NAME` puts a colony on order (honey_bee, bumble_bee,
mason_bee, hoverfly, or blowfly; `--strength` records the
supplier's promise, `--location` the intended cage or plot).
`pollination install ID --installed-date DATE` settles it into
its cage, backdated honestly but never into the future, and
`pollination colony-activate ID` declares it working --
installed is a place, active is a claim. `pollination inspect
ID --strength STRENGTH` overwrites promised strength with
inspected strength (weak, moderate, strong) for installed or
active colonies only. `pollination remove ID --reason TEXT`
takes a living colony out and `pollination mark-dead ID
--dead-date DATE` records one found dead; both dates anchor
to installation, and removed or dead colonies are terminal.

`pollination assign --code CODE --colony-id ID --accession-id
ID --crop-name NAME --cage-code CODE --flowering-start DATE
--flowering-end DATE` reserves one colony for one accession's
flowering window. Planning against an ordered colony is
allowed, because flowering dates are known before suppliers
deliver; assigning a removed or dead colony, or a window that
touches a planned or active window the same colony already
holds (boundary days included), is refused with the blockers
named. `pollination assignment-activate ID` puts the colony
on the flowers: the colony must be installed or active, and
activation may precede flowering but never follow its end.
`pollination complete ID --visits-observed N
--seed-set-percent P` closes an active assignment with both
numbers counted, zero visits included -- an honest failure is
evidence about species, timing, or strength. `pollination
cancel ID --reason TEXT` calls a planned or active assignment
off with the reason kept, freeing the colony's window.

Reports read the season back. `pollination colonies` is the
census by species and status, every cell named even at zero.
`pollination ending-soon` (exit 1 if any) names open flowering
ending inside seven days while visits can still be counted;
`pollination overdue` (exit 1 if any) names active assignments
past flowering end still owing completion, and `pollination
missed` (exit 1 if any) names planned windows that ended
before activation -- a different failure, kept apart.
`pollination seed-set-species` and `pollination seed-set-crop`
average completed seed set with counts stated beside them, so
one lucky cage cannot wear an average's clothes. `pollination
workload` lists assignments per colony, heaviest open load
first, idle colonies included because they are usually the
remedy. `pollination dashboard` (exit 1 if attention) gathers
overdue completions, missed windows, ending-soon flowering,
weak colonies, stranded assignments held by removed or dead
colonies, and completed seed set below thirty percent.

`pollination briefing` and `pollination colony-briefing ID`
translate the season and one colony into readings with the
next action named. `pollination quality ID` grades a colony's
housekeeping -- inspected strength, known location, completions
owed, low seed set -- and `pollination portfolio-quality`
grades every live colony worst first. `pollination
preview-assign ID --flowering-start DATE --flowering-end DATE`
and `pollination preview-complete ID --visits-observed N
--seed-set-percent P` rehearse the gated moves and name their
blockers while writing nothing. `pollination checklist PHASE`
(ordering, installation, assignment, flowering, completion,
review), `pollination glossary`, `pollination faq`, and
`pollination methods` serve the bench discipline and
thresholds behind the numbers.

`pollination horizon` groups open assignments by flowering-end
month, `pollination trend` reads seed set by flowering year,
`pollination species` ranks completed work by pollinator
species, and `pollination load` ranks live colonies by open
assignment load against strength.

## Vault power resilience

Drying and chambers assume the power holds; the `energy` group
records whether it would. A source is the plant -- grid feed,
generator, UPS, or solar array -- carrying its rated capacity,
the zone it serves, and the clocks its kind owns: a fuel tank and
monthly test clock for a generator, a battery replacement clock
for a UPS. An event is what happened to that plant: fuel
delivered or burned, a test run under load, an outage opened and
closed, a load reading, a battery replaced. `energy source-add
--code CODE --name NAME --kind KIND --served-zone ZONE
--rated-capacity-kw N` registers plant (grid, generator, ups, or
solar; base_vault, active_vault, drying_room, laboratory, or
whole_site), with `--fuel-type`, `--fuel-capacity-litres`,
`--fuel-level-litres`, and `--fuel-low-litres` for generators,
`--battery-installed-date` and `--battery-due-date` for a UPS,
and `--last-test-date` with `--last-test-result` where a
generator has history. Kind gates are enforced at registration:
a generator without a fuel type or tank, a grid feed with one, or
a UPS without battery dates is refused before any event exists.
A generator with no test on record is due a test today, not in
thirty days; unproven plant is the finding.

`energy fuel-deliver --code CODE --source-id ID
--quantity-litres N` books fuel into a generator tank, refusing
a delivery beyond the headroom left, and `energy fuel-use`
records fuel burned, refusing a draw beyond the level -- stock
cannot go negative on paper any more than in steel, and either
refusal names the headroom or shortfall so the gauge and the
register reconcile. `energy test-record --code CODE --source-id
ID --load-kw N --duration-minutes N --result pass|fail` records
a generator test run; load, duration, and result are required
together, because a start that was never loaded proves starting,
not carrying the vault. A failed test takes the generator into
maintenance in the same move, a pass from maintenance returns it
to service, and the next due date follows the test by thirty
days either way. `energy outage-open --code CODE --source-id ID
--event-time HH:MM` opens an outage when power is lost, one open
outage per source, and `energy outage-close ID --cause CAUSE
--restored-time HH:MM` closes it only with a cause (grid_failure,
equipment_fault, fuel_exhaustion, maintenance, weather, unknown,
or other) and a restored date and time that does not predate the
loss -- unknown is a stated answer, blank refuses. `energy
load-record` snapshots demand against rated capacity, overloads
recorded rather than refused, and `energy battery-replace`
resets a UPS battery clock in the same move that records the
swap. `energy source-maintenance`, `source-return`, and
`source-retire` move plant through its lifecycle with reasons;
retirement refuses while an outage stands open, and retired
plant records nothing new.

`energy outage-queue` lists open outages oldest first, stale
ones flagged; `energy fuel-low` names live generators at or
below their stated low level; `energy test-overdue` names
generator tests overdue or due inside seven days; `energy
battery-due` names UPS batteries due inside ninety days,
overdue included. All four exit 1 while any stand, so cron fails
loudly while booking the delivery or the load bank is still
cheap. `energy inventory` grids live sources and capacity by
kind and served zone, `energy fuel-summary` states delivered,
burned, and level per generator so register drift shows as a
difference to chase, and `energy load-summary` reads each live
source's latest load against its rating, never-read sources
named rather than omitted. `energy dashboard` exits 1 while an
outage stands open, fuel runs low, a test is overdue or due,
a battery falls due, a source is overloaded, or plant sits in
maintenance; `energy briefing` and `energy source-briefing ID`
translate the queues into readings managers can repeat, `energy
quality ID` and `energy portfolio-quality` grade source
housekeeping worst first, and `energy preview-fuel-delivery`,
`preview-fuel-use`, and `preview-outage-close` rehearse the
gated moves and name their blockers while writing nothing.
`energy checklist PHASE`, `energy glossary`, `energy faq`, and
`energy methods` serve the resilience discipline beside the
records: registering plant, fuel discipline, generator testing,
outage response, UPS and batteries, and load and capacity.

`energy horizon` groups test and battery clocks by due month,
`energy trend` reads outages by event year, `energy causes`
ranks closed outages by cause, `energy zones` ranks live
capacity by served zone, and `energy fuel-balance` nets
delivered against burned fuel by year.

## Concepts

- **Zone** — one watered place (glasshouse, orchard,
  regeneration plot, nursery, field) with the soil-moisture
  band its crop wants. Paused zones keep their history but take
  no new schedules or runs; retired zones are terminal.
- **Tank** — one water source (tank, rainwater store, borehole,
  mains, reservoir) with a capacity and a current level.
  Completed runs deduct their actual draw from the level;
  refills and dipped level corrections move it the other way.
- **Schedule** — one zone's watering promise over one inclusive
  window, with method, interval, and planned volume. Open
  schedules for one zone may not touch, endpoints included.
- **Run** — one watering. Planned volume is checked against
  tank capacity and level when planned and again when started;
  completion records the actual volume and deducts it.
- **Moisture reading** — one soil-moisture percent at a stated
  depth and method, flagged `dry`, `wet`, or `in_range` against
  the zone band snapshotted at reading time.
- **Leak incident** — one leak against a zone, a tank, or both.
  It closes only with a repair note saying what was done.

## Gates worth knowing

- A run may never draw more than its source holds: planned and
  actual volumes are refused past capacity, and past today's
  level, before the valve opens rather than after.
- Planning may name a tank in maintenance; activating a
  schedule or starting a run may not.
- Out-of-band moisture readings are recorded and flagged, never
  refused. A dry flag is evidence, not an accusation.
- A failed run deducts nothing. Water that escaped is a leak
  incident or a dipped level correction, stated as what it is.
- Dry (latest reading below band) and unmeasured (no reading
  inside the stale window) are reported apart, because one
  wants water and the other wants a probe.

## Example

```sh
sementa irrigation zone-add --code ZONE-1 --name "Brassica plot" \
  --site-kind regeneration --area-m2 120 \
  --target-moisture-min-percent 20 --target-moisture-max-percent 35 \
  --location "Plot R3"
sementa irrigation tank-add --code TANK-1 --name "Header tank" \
  --capacity-litres 1000 --level-litres 800
sementa irrigation schedule-add --code SCH-1 --zone-id 1 --tank-id 1 \
  --start-date 2022-05-25 --end-date 2022-06-20 \
  --planned-volume-litres 100
sementa irrigation schedule-activate 1
sementa irrigation preview-run 1 --tank-id 1 --volume-litres 100
sementa irrigation run-plan --code RUN-1 --zone-id 1 --tank-id 1 \
  --run-date 2022-06-01 --planned-volume-litres 100 --schedule-id 1
sementa irrigation run-start 1
sementa irrigation run-complete 1 --actual-volume-litres 90
sementa irrigation moisture-record --code MST-1 --zone-id 1 \
  --moisture-percent 12 --reader sam --reading-date 2022-06-01
sementa irrigation dry-zones   # exits 1: ZONE-1 reads dry
sementa irrigation dashboard   # exits 1 while attention stands
```

## Reports and exit codes

`dry-zones`, `low-tanks`, `leak-queue`, and `overdue-runs`
exit 1 when they flag anything, and `dashboard` exits 1 while
its attention list is non-empty, so cron can shout while water
can still move. `briefing` gives the one-sentence position,
`quality` and `portfolio-quality` grade live zones worst
first, and `preview-schedule` / `preview-run` rehearse the
gated moves with the operations' own blocker logic.
`checklist`, `glossary`, `faq`, and `methods` answer without
any zone on record.

`irrigation horizon` groups open schedule windows by ending
month, `irrigation trend` reads runs by year,
`irrigation methods-use` compares schedules by method,
`irrigation leak-burden` ranks leaks by severity, and
`irrigation moisture-flags` reads flags by site kind.

# Fleet vehicles, drivers, and trips

Missions record where the collectors went and permits record
that they may; neither records the vehicle that carried them,
whether the driver was licensed for it that week, or whether it
was roadworthy at all. The `fleet` group records the journey
itself: which vehicle, which driver, under which booking, over
which odometer readings, burning which fuel, kept honest by
which maintenance jobs and inspections.

## Concepts

- **Vehicle** — one machine (motorcycle, pickup, van, truck,
  minibus, bus) with passenger seats excluding the driver,
  payload, odometer, expected fuel consumption, and two service
  clocks (kilometres and calendar). Held in maintenance with a
  reason, or retired for good once open trips are settled.
- **Driver** — one person with a licence number, category, and
  expiry, plus an optional medical expiry. Suspended and retired
  carry reasons; a merely expired licence stays active and is
  flagged by the expiry queue.
- **Trip** — one booking of one vehicle and driver over an
  inclusive window, optionally linked to a mission. Booked,
  approved, in progress, completed against the odometer, or
  cancelled with the reason.
- **Fuel log** — one purchase pinned to an odometer reading,
  saying whether the tank was filled to full. Consumption is
  measured between full tanks against the vehicle's expected
  figure.
- **Maintenance job** — one unit of workshop work with kind and
  priority. Only a `service` job resets the service clocks; an
  open `critical` job blocks trip approval.
- **Inspection** — one roadworthiness (or safety, or emissions)
  judgement. The latest result governs: a fail supersedes an
  earlier pass and holds an active vehicle in maintenance.

## Gates worth knowing

- Licence category must satisfy the vehicle kind — branches do
  not cross, a truck licence does not drive a minibus — and
  licence and medical expiry must cover the trip's **end** date,
  not its start.
- Booking judges what waiting cannot fix (licence, seats,
  payload, overlap, driving hours, weekly rest). Approval and
  starting additionally require an active vehicle, roadworthiness
  valid through the return, service not overdue, and no open
  critical job. A vehicle in maintenance may be booked for next
  month; it may not be approved today.
- Vehicle and driver are both held against overlapping trips,
  endpoints included. A vehicle returning Monday is not free
  Monday morning.
- No planned day over 9 driving hours, and no seventh
  consecutive driving day on the roster.
- Odometers move forward only: trip start, trip completion, the
  fuel-log sequence, and manual corrections all refuse a reading
  below the one before it.
- A failed roadworthiness inspection holds the vehicle at once.
  A later pass does not return it; a person does, after looking
  at the whole workshop queue.

## Example

```sh
sementa fleet vehicle-add --code VEH-1 --name "Highland pickup" \
  --kind pickup --registration-plate SB-1001 \
  --manufacture-year 2021 --passenger-seats 4 --payload-kg 800 \
  --expected-litres-per-100km 10 --odometer-km 50000 \
  --last-service-odometer-km 50000 --last-service-date 2022-05-01
sementa fleet driver-add --code DRV-1 --name "Amina Collector" \
  --licence-number LIC-7781 --licence-category b \
  --licence-expiry-date 2027-06-01
sementa fleet inspection-record --code INSP-1 --vehicle-id 1 \
  --result pass --inspector "city testing station" \
  --inspection-date 2022-05-01 --expiry-date 2027-05-01
sementa fleet preview-trip 1 --driver-id 1 \
  --start-date 2022-06-01 --end-date 2022-06-03 --stage approve
sementa fleet trip-book --code TRIP-1 --vehicle-id 1 \
  --driver-id 1 --purpose "collect highland cereals" \
  --start-date 2022-06-01 --end-date 2022-06-03 \
  --passengers 2 --load-kg 100 --driving-hours-per-day 5
sementa fleet trip-approve 1 --approved-by coordinator
sementa fleet trip-start 1 --start-odometer-km 50000
sementa fleet trip-complete 1 --end-odometer-km 50500 \
  --actual-driving-hours 14
sementa fleet fuel-record --code FUEL-1 --vehicle-id 1 \
  --odometer-km 50500 --litres 50 --total-cost 75.00
sementa fleet dashboard   # exits 0 while the fleet is current
```

## Reports and exit codes

`licence-expiry`, `inspection-due`, `maintenance-due`,
`job-queue`, `overdue-trips`, and `fuel-anomalies` exit 1 when
they flag anything, and `dashboard` exits 1 while its attention
list is non-empty, so cron can shout while missions can still
move. `briefing` gives the one-sentence position, `quality` and
`portfolio-quality` grade live vehicles worst first, and
`preview-trip` / `preview-approve` / `preview-complete` /
`preview-fuel` rehearse the gated moves with the operations' own
blocker logic. `checklist`, `glossary`, `faq`, and `methods`
answer without any vehicle on record.

`fleet licence-horizon`, `trip-trend`, `purpose-mix`,
`workshop-burden`, `driver-load`, `fuel-economy`,
`age-profile`, `inspection-outcomes`, `job-ageing`,
`seasonal-demand`, `cost-per-km`, and `licence-coverage`
read the fleet's shape over time, each stating its
denominator. `fleet seasonal-readiness` gives next month's
crewed-vehicle ceiling as the minimum of roadworthy
vehicles, licensed drivers, and service-ready vehicles,
naming held and lapsing codes. `fleet driver-briefing`
and `fleet scenarios` give one driver's standing in words
and worked gate judgements for coordinator training.

# Substrate and growing media

Glasshouse bookings reserve benches and regeneration cycles
reserve plots; neither records what the seedlings grew in. The
`substrate` group records the medium itself: the recipe it was
mixed from, the ingredient lots it drew down, the heat treatment
and pH/EC test it passed, and the benches it was promised to.

## Concepts

- **Recipe** — one mix as ingredient proportions by volume, with
  a crop group and shelf life. Drafts take component edits;
  activation requires proportions summing to 100 percent; active
  recipes never change, so a revised mix is a new recipe.
- **Ingredient lot** — one delivered lot of coir, perlite, bark,
  and the like, with remainder, expiry date, and storage place.
  Quarantined lots are held out of mixing with the reason.
- **Batch** — one mixing of one recipe. Mixing deducts usable
  lots first-expiry-first-out and records every draw. A batch is
  `mixed`, then `treated`, then `ready`; failures quarantine it.
- **Treatment run** — one heat run judged on measured
  temperature and duration against the method's window.
  Pasteurisation has a ceiling as well as a floor: too hot
  releases manganese and ammonia, so it fails.
- **Quality test** — one pH/EC judgement against the crop
  group's band, snapshotted onto the test. Pass readies the
  batch; fail quarantines it for rework, retreatment, retest.
- **Allocation** — one promise of ready batch volume to a bench,
  trial, or plot. Allocated and used volume both count against
  the batch; returned and cancelled release it.

## Gates worth knowing

- Mixing refuses on any ingredient shortfall, naming every short
  ingredient at once, and deducts nothing on refusal.
  Quarantined, depleted, and expired-by-date lots never feed a
  batch, whatever their status row says.
- Only a ready, unexpired batch takes allocations, and promises
  together never exceed its volume. Use rechecks the batch: a
  batch quarantined since allocation must not reach a bench on
  an old promise.
- A failed treatment or quality test is recorded with its
  figures, never refused as bad news, and quarantines the batch.
  Equipment breakdown fails the run without quarantining; the
  batch simply still owes a treatment.
- Expiry is a date, not a status somebody remembers to set.
  Reports name batches and lots past expiry even while their
  status still says ready or available.
- A ready batch whose last quality pass is stale is named for
  retest: pH drifts in store, and last month's pass does not
  describe this month's bench.

## Example

```sh
sementa substrate recipe-add --code RCP-1 \
  --name "Seedling coir perlite" --crop-group seedlings
sementa substrate component-add 1 --ingredient-kind coir \
  --proportion-percent 60
sementa substrate component-add 1 --ingredient-kind perlite \
  --proportion-percent 40
sementa substrate recipe-activate 1
sementa substrate lot-receive --code LOT-COIR-1 \
  --ingredient-kind coir --volume-litres 1000 \
  --expiry-date 2022-12-01 --received-date 2022-05-01
sementa substrate lot-receive --code LOT-PER-1 \
  --ingredient-kind perlite --volume-litres 500 \
  --expiry-date 2022-12-01 --received-date 2022-05-01
sementa substrate preview-mixing 1 --volume-litres 500
sementa substrate batch-mix --code BAT-1 --recipe-id 1 \
  --volume-litres 500 --mixed-date 2022-05-20
sementa substrate treatment-plan --code TRT-1 --batch-id 1 \
  --planned-date 2022-05-21
sementa substrate treatment-complete 1 --temperature-c 75 \
  --duration-minutes 45
sementa substrate quality-record --code QC-1 --batch-id 1 \
  --ph 6.0 --ec-ms-cm 1.0 --tester sam --test-date 2022-05-22
sementa substrate allocation-add --code ALC-1 --batch-id 1 \
  --destination-code BENCH-3 --volume-litres 200
sementa substrate quarantined   # exits 1 if any batch is held
sementa substrate dashboard     # exits 1 while attention stands
```

## Reports and exit codes

`low-stock`, `expired-stock`, `quarantined`, `expired-batches`,
and `allocations-at-risk` exit 1 when they flag anything, and
`dashboard` exits 1 while its attention list is non-empty, so
cron can shout while media can still be remade. `briefing` gives
the one-sentence position, `quality` and `portfolio-quality`
grade live batches worst first, and the four `preview-*`
commands rehearse the gated moves with the operations' own
blocker logic. `checklist`, `glossary`, `faq`, and `methods`
answer without any recipe on record.

Analysis commands (`lot-expiry-horizon`, `ingredient-stock-cover`,
`batch-trend`, `recipe-mix`, `treatment-outcomes`,
`quality-flags`, `allocation-demand`, `batch-ageing`,
`supplier-profile`, `crop-group-demand`, `waste-profile`,
`storage-profile`) read the media position over time, each
stating its denominator. Planning commands (`reorder-plan`,
`mixing-plan`, `treatment-queue-plan`, `allocation-plan`,
`expiry-risk-plan`, `ingredient-draw-history`,
`recipe-capacity-plan`) propose the next order, mix, treatment
order, and bench split with shortfalls stated, never silently
assumed. `scenarios` teaches the gates with worked judgements,
`seasonal-readiness` gives next month's media ceiling in
litres, and `recipe-briefing` / `lot-briefing` state one
record's standing in words. Exports (`export-recipes`,
`export-lots`, `export-batches`, `export-allocations`,
`export-treatments`, `export-quality`, `export-summary`) write
the registers as CSV, and traces (`batch-trace`, `lot-trace`,
`recipe-trace`, `allocation-trace`, `supplier-trace`,
`destination-trace`) walk bale to bench and back when a bench
scorches or a supplier recalls a lot.

# Soil health laboratory

Seed crops are only as honest as the ground they grew in. The
`soil` group records that ground: fields with crop group,
texture, and irrigation; composite samples taken on a stated
depth interval with a stated number of cores; laboratory batches
with a suite, a capacity, and an analyst; nutrient panels judged
against crop-group bands snapshotted at analysis time; amendment
plans whose lines state material, target analyte, rate, and cost;
and resampling schedules so last season's chemistry is never
quietly reused for this season's seed crop.

## Concepts

- **Field** — one seed production field. Its crop group selects
  the interpretation bands; texture and irrigation explain the
  chemistry before anyone argues with it. A field rests under
  fallow or retires, but retirement refuses while amendment
  plans or resampling schedules stand open.
- **Sample** — one composite: depth interval, core count,
  moisture condition, sampler, and date. A sample built from
  fewer than fifteen cores is flagged thin, because one core
  beside the gate describes the gate, not the field.
- **Lab batch** — one bench run. Samples are assigned to a
  planned batch up to its capacity, the batch starts, panels
  record inside it, and it completes only when every assigned
  sample has a panel. A failed batch releases its samples back
  to received; equipment failure says nothing about the soil.
- **Nutrient panel** — one sample's analysis. The core six (pH,
  EC, organic matter, nitrogen, phosphorus, potassium) are
  required; calcium, magnesium, sulphur, and the micronutrients
  are optional, and blank means unmeasured, never zero. Flags
  read the band snapshotted onto the panel, so a later band
  revision never rewrites a historical verdict. Verification is
  a second person: the verifier is never the analyst.
- **Amendment plan** — one prescription against one verified
  panel. Lines name material, target analyte, rate per hectare,
  method, and cost in integer cents. Approval freezes the
  estimated cost and rechecks that the panel is still verified
  and the field still live; lines change only in draft.
  Application records actual cost, and verification needs a
  later verified panel from the same field, so proof is new
  chemistry, not a signature.
- **Resampling schedule** — the next walk, owed on a date at a
  stated depth. Completion needs a non-rejected sample from the
  same field at the scheduled depth; a shallow sample cannot
  answer a deep obligation.

## Gates worth knowing

- A panel records only inside its running batch, for a sample
  assigned to that batch, and one panel per sample per batch.
- Only verified panels carry or verify amendment plans. A
  recorded panel is evidence still being checked; a superseded
  panel is replaced evidence and argues for nothing.
- Verdicts are balanced, deficient, excess, or mixed. Excess is
  a finding, not a bonus: salty ground prescribes leaching and
  drainage, high phosphorus prescribes restraint, and mixed
  ground is stated honestly instead of averaged into fair.
- Amendment suggestions map every flag to a material, a method,
  and the trap beside it — lime against dolomitic lime against
  gypsum, and borax weighed like the poison it nearly is.
- Overdue resampling is a date, not a status somebody remembers
  to set: queues judge due dates against today, and a verified
  panel older than a year is stale evidence for a seed crop.

## Example

```sh
sementa soil field-add --code FLD-1 --name "North wheat" \
  --area-hectares 12.5 --crop-group cereals
sementa soil sample-collect --code SMP-1 --field-id 1 \
  --sampler ana --depth-top-cm 0 --depth-bottom-cm 20 \
  --core-count 20 --sampled-date 2022-05-01
sementa soil sample-receive 1 --received-date 2022-05-03
sementa soil batch-plan --code BAT-1 --planned-date 2022-05-05 \
  --analyst lee --fee-cents 45000
sementa soil batch-add-sample 1 --sample-id 1
sementa soil batch-start 1 --started-date 2022-05-06
sementa soil preview-interpretation --ph 5.4 --ec-ds-m 0.9 \
  --organic-matter-percent 1.6 --nitrogen-mg-kg 14 \
  --phosphorus-mg-kg 22 --potassium-mg-kg 95
sementa soil panel-record --code PNL-1 --sample-id 1 \
  --batch-id 1 --analyst lee --ph 5.4 --ec-ds-m 0.9 \
  --organic-matter-percent 1.6 --nitrogen-mg-kg 14 \
  --phosphorus-mg-kg 22 --potassium-mg-kg 95 \
  --analysis-date 2022-05-10
sementa soil batch-complete 1 --completed-date 2022-05-11
sementa soil panel-verify 1 --verified-by pat \
  --verified-date 2022-05-12
sementa soil plan-add --code PLN-1 --panel-id 1 \
  --planned-date 2022-05-15 --target-date 2022-06-20
sementa soil deficient-fields  # exits 1 while fields are short
sementa soil dashboard         # exits 1 while attention stands
```

## Reports and exit codes

Flagged queues — awaiting receipt or analysis, rejected samples,
overdue batches, unverified panels, deficient and excess fields,
fields without a recent panel, open and overdue plans, and
resampling due or overdue — exit 1 when they flag anything, and
`dashboard` exits 1 while its attention list is non-empty, so
cron can shout while amendment is still cheap. `briefing` gives
the one-sentence position, `quality` and `portfolio-quality`
grade live fields worst first, and the `preview-*` commands
rehearse the gated moves with the operations' own blocker logic.
`checklist`, `glossary`, `faq`, and `methods` answer without any
field on record.

Analysis commands (`panel-age-horizon`, `analyte-distribution`,
`verdict-trend`, `texture-profile`, `irrigation-profile`,
`sampling-discipline`, `sampler-profile`, `lab-profile`,
`analyst-profile`, `amendment-mix`, `plan-outcomes`,
`resampling-reliability`) read the soil position over time, each
stating its denominator. Planning commands (`resampling-plan`,
`batch-capacity-plan`, `verification-queue-plan`,
`amendment-budget-plan`, `field-amendment-plan`,
`sampling-campaign-plan`, `analyte-watch-plan`) propose the next
walk, bench load, checking order, and budget with shortfalls
stated, never silently assumed. `scenarios` teaches the gates
with worked judgements, `seasonal-readiness` gives next month's
judged-field ceiling, and `sample-briefing` states one sample's
standing in words. Exports (`export-fields`, `export-samples`,
`export-batches`, `export-panels`, `export-plans`,
`export-lines`, `export-schedules`, `export-summary`) write the
registers as CSV, and traces (`field-trace`, `sample-trace`,
`batch-trace`, `panel-trace`, `plan-trace`, `lab-trace`) walk
field to panel to plan and back when a verdict is argued with.

# Seed certification

Certification attests that seed is what its label claims. A
scheme seeds three class standards (pre-basic, basic,
certified) covering isolation, off-types, weeds, disease,
purity, germination, moisture, other seed, and weed seeds;
standards edit only while the scheme is draft. An application
puts a lot or declared crop forward for one class, gated by
parent class, with fees snapshotted in cents and a 30-day
decision clock from submission.

Field inspections and lab tests snapshot the requested class
standard, name every failed criterion, and verify by a second
person. Decisions certify, downgrade only when the seed
 honestly fails the requested class and passes the awarded
one re-judged from raw figures, or reject on verified
evidence with rationale; a checker other than the decider
confirms, certificate numbers stay unique among standing
decisions, and certificates expire after 365 days. Labels
issue in serial ranges against a standing favourable
decision, capped by declared quantity. Appeals lodge within
30 days, freeze label issue, and review by a fresh person.

```bash
sementa certification scheme-add --code SCH-1 --name Wheat \
  --authority National
sementa certification dashboard  # exits 1 while attention stands
```

Flagged queues (awaiting inspection or lab test, overdue
decisions and appeals, unverified or failed evidence,
expiring certificates) and `dashboard` exit 1 while they
flag anything. Analysis, planning, scenarios, seasonal
readiness, CSV register exports, and scheme-to-appeal traces
read the certification position with denominators stated.

# Seed lot blending and formulation

Blending formulates a stated mixture from named seed lots. A
recipe (draft, then active, suspended, or retired) states the
blend kind, purpose, target batch, proportion tolerance,
marker target and deviation, coefficient-of-variation ceiling,
minimum homogeneity samples, germination and purity floors,
and moisture ceiling, with run and sample fees in cents.
Components name one seed lot each at a proportion and role and
edit only while the recipe is draft; activation requires at
least two included components, proportions summing to 100
within 0.01, and every lot usable, rechecked when a run is
created and started.

A run seeds planned draws from the components; completion
requires every current-round draw recorded, actual
proportions inside tolerance, and output no more than drawn
plus additive, with loss stated. Homogeneity samples snapshot
the marker target, compute their verdict, and verify by a
second person. Release is a checked decision (release,
quarantine, or reject) whose checker is neither decider nor
run operator; release requires draws in tolerance, at least
the recipe minimum verified samples with none failed, the
mean marker on target, variation under the ceiling, and
quality means inside floors, and expires after 180 days.
Quarantine resumes into a new blending round with fresh draws
seeded, so prior-round evidence stops counting. Draws record
kilograms and never edit seed-lot inventory.

```bash
sementa blending dashboard  # exits 1 while attention stands
```

Flagged queues (overdue runs, unverified or failed samples,
homogeneity failures, expiring releases) and `dashboard`
exit 1 while they flag anything. Analysis, planning,
scenarios, seasonal readiness, CSV register exports, and
recipe-to-release traces read the blending position with
denominators stated.

# Nursery transplant production

The nursery raises seedlings from sowing to dispatch. A
protocol states tray geometry (rows by columns of cells),
substrate, sowing depth, germination bench conditions,
pricking-out size, hardening minimum days, and dispatch
quality bars. A batch sows one seed lot into a stated number
of trays under one protocol; germination counts record emerged
seedlings per tray against cells sown, so emergence percent is
measured, never assumed.

Transplanting pricks seedlings into larger cells and records
survival at a stated check date; a batch whose survival falls
under the protocol floor is flagged before more bench space is
spent on it. Hardening-off moves batches through stated
stages for at least the protocol minimum days. Dispatch is a
checked second-person decision against the quality bars
(height, leaf count, root plug cohesion), with expiry;
rejected batches return to hardening or are destroyed with the
reason kept.

```bash
sementa nursery dashboard  # exits 1 while attention stands
```

Flagged queues (overdue counts, low survival, hardening
overdue, expiring dispatches) and `dashboard` exit 1 while
they flag anything. Analysis, planning, scenarios, seasonal
readiness, CSV register exports, and protocol-to-dispatch
traces read the nursery position with denominators stated.
Economics modules for fleet, substrate, certification, soil,
blending, energy, nursery, irrigation, pollination,
glasshouse, chemicals, drying, herbarium, cryo, and disposal price the registers those
domains keep. Nursery economics follows the seedling funnel:
money accumulates stage by stage while seedlings shrink, so
`nursery economics` reports all-in cents per emerged,
surviving, hardened, and dispatched seedling, with
`batch-unit-costs`, `germination-loss-cost`,
`tray-utilisation`, `hardening-attrition`,
`dispatch-writeoffs` (exit 1 while stranded stock stands),
and `protocol-comparison` breaking the funnel down. Legs no
register prices — seedling price, seed value, bench rent,
hardening day cost — are caller tariffs; an absent tariff
leaves the money fields empty with the unpriced quantity
counted, never silently zero. Irrigation registers carry no
cost column at all, so `irrigation economics` prices every leg
from caller tariffs (water and pumping energy per cubic metre,
labour per visit): `zone-delivery-costs`,
`source-cost-comparison`, `schedule-adherence-cost`,
`leakage-loss-cost`, `maintenance-cost-by-zone`, and
`seasonal-economics` state cents per cubic metre and per
hectare-millimetre, with unmeasured leaks and unpriced legs
kept visible rather than zeroed. Pollination economics prices
flowering windows per visit and seed-set point, cage idle
days, wasted windows, and hand against insect work in their
own units; glasshouse economics prices bench-days, idle
rooms, booking cost per plant and tray, purpose and accession
mix, and unmet demand at quoted value. Chemicals economics
partitions every received unit by fate (drawn, fresh,
expired, quarantined, disposed) and prices shelf value,
expiry waste, cabinet batch-days, quarantine holds,
reorder exposure, and bench draws at caller tariffs,
quantities never summed across units. Drying economics prices
evidenced session-days by method, water shed per kilogram (a
lot-mass proxy, absent where no thousand-seed weight exists)
and per moisture point, climb-backs over target as rework,
equilibrated seed held awaiting release, and failed or
cancelled sessions as sunk cost, at caller tariffs; sessions
closed without a recorded end date contribute an evidenced
floor of days, labelled as a floor. Herbarium economics prices
custody of the voucher sheets — cabinet sheet-years per holding
herbarium, mounting and imaging sunk against backlog,
determination labour per botanist, loan handling and overdue
sheet-days per borrower, and damaged, lost, and deaccessioned
sheets priced to replace — at caller tariffs, quantities never
summed across units.
Cryo economics keeps a thermal-budget ledger: each unit's vial
level steps down on dated thaws and checks, carrying prices
the vial-day integral per vessel, and preparation, viability
checking, thaw withdrawals, inventory audits, and stranded
replacement price at caller tariffs, with the unmeasured tail
of discarded and lost units named as a closure gap rather
than priced.
Disposal economics follows the witness chain: the method
route prices destroyed orders and evidenced kilograms, the
reason prices seed written off, witness rows price the
watching with segregation overlaps counted, queue rows price
condemned seed waiting at each gate in held and unproven
seed-days kept apart, certificate rows price proof filed
against proof owing, and spared rows price paperwork sunk
into refusals and cancellations, at caller tariffs.
