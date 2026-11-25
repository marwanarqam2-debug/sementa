# Sementa

Sementa is a command-line operations system for seed banks and plant
genetic resources collections: taxa, donors, collecting missions,
accessions, storage chambers, seed lots, viability (germination)
testing, regeneration grow-outs, trait characterization, quarantine,
safety duplication at partner sites, permits, invoicing, storage
monitoring, inventory audits and cycle counts, data-quality and
duplicate detection, viability trend
and retest forecasting, seed-health
testing and dormancy treatments, germplasm ordering with a requester catalogue, lot allocation, pick lists and shipment tracking, and distribution under material transfer agreements, with cross-entity rules, reporting, CSV import/export,
verified backup/restore, MCPD/Darwin Core/JSON transfer formats
with checksum manifests and dry-run import, and an audit trail for every mutation.

It is built for a small genebank team running a real collection from
one SQLite file: no server, no runtime dependencies beyond the
Python 3.10+ standard library, database created owner-only.

## Operations domains

Beyond the collection core, Sementa carries the working
operations a seed programme runs around it, each as its own
command group with reports, flagged queues (exit 1 while
attention stands), analysis, planning, CSV register exports,
and traces:

- **Production**: regeneration grow-outs, crossing blocks,
  orchards, glasshouse and substrate growing media, irrigation
  water, insect pollination, seed lot blending and
  formulation, and nursery transplant production from sowing
  trays to dispatch.
- **Laboratory**: viability and seed-health testing, soil
  health panels and amendment plans, molecular markers,
  in-vitro culture, imaging, and chemical store control.
- **Quality and certification**: seed certification schemes,
  field inspections, laboratory tests, decisions, labels and
  appeals; controlled documents, CAPA, safety verification,
  and equipment calibration.
- **Logistics**: fleet vehicles, drivers, trips, fuel and
  maintenance; fulfilment, packaging, distribution under
  material transfer agreements, and interchange with partner
  genebanks.
- **Site and energy**: vault power resilience, energy sources,
  outages and fuel, climate monitoring, and pest management.
- **Economics**: every priced register can be read as money —
  `fleet economics`, `substrate economics`,
  `certification economics`, `soil economics`,
  `blending economics`, `energy economics`, and
  `nursery economics`, `irrigation economics`,
  `pollination economics`, `glasshouse economics`, and
  `chemicals economics`, `drying economics`, and
  `voucher economics`, `cryo economics`, and
  `disposal economics`
  summarise cost,
  exposure, and forecast from the same records the operations
  commands maintain, with denominators stated.
- **Observability**: structured JSON or text logging to stderr
  (`--log-level`, `--log-format`), in-process error tracking
  (`analytics errors`), and declarative schema validation on
  tabular imports so a bad spreadsheet reports every problem
  by line in one pass.

```bash
sementa --db collection.db nursery dashboard
sementa --db collection.db --json fleet economics
sementa --db collection.db analytics errors
```


## Install

```bash
git clone <repository-url> sementa && cd sementa
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
.venv/bin/sementa --version
```

Or build the container: `docker build -t sementa .` and run it with
a volume on `/data` for the collection database.

## Quick start

Global options (`--db`, `--actor`, `--strict-actor`, `--json`,
`--log-level`, `--log-format`) come before the command.

```bash
sementa --db collection.db --actor curator init
sementa --db collection.db --actor curator taxon add \
  --genus Triticum --species aestivum --family Poaceae \
  --storage-behaviour orthodox
sementa --db collection.db --actor curator donor add \
  --code DNR-1 --name Institute --type institution \
  --agreement-status signed
sementa --db collection.db --actor curator accession add \
  --number ACC-0001 --taxon-id 1 --donor-id 1 \
  --acquisition-date 2022-01-15
sementa --db collection.db report summary
```

Every command accepts `--json` for machine-readable output. Exit
codes are stable: `0` answered, `1` negative or partial answer
(not found, conflict, partial import, retests due), `2` unusable
input or environment.

To roll out operator roles, enrol an admin first, enrol everyone
else as that admin, then enable strict mode; afterwards every
command needs `--actor <operator-code>`:

```bash
sementa --db collection.db --actor local operator add \
  --code ADMIN-1 --name "Ada Admin" --role admin
sementa --db collection.db --actor ADMIN-1 operator add \
  --code CUR-1 --name "Cora Curator" --role curator
sementa --db collection.db --actor ADMIN-1 operator enable-strict
sementa --db collection.db --actor CUR-1 operator whoami
sementa --db collection.db --actor CUR-1 operator summary
```

## What it enforces

- Provenance: donations name a donor, collected material names its
  mission, missions cannot start without a permit reference.
  Mission itineraries carry sites, a roster with one lead,
  readiness and double-booking checks, and site yield.
- Storage: chamber condition envelopes per type, capacity limits,
  and recalcitrant seed refused in base chambers.
- Quantities: splits conserve seed; adjustments require reasons;
  deaccessioning and discarding are recorded states, never deletes.
- Viability: raw counts in, derived percentages and Wilson
  confidence intervals out; retest intervals compress as
  germination approaches the 85% regeneration floor.
- Regeneration: isolation by mating system, seed deducted at
  sowing, harvest population floors against genetic bottlenecks,
  and a due list for low-stock or below-floor accessions.
- Characterization: traits defined with units/ranges or closed
  scales, observations validated against them, core-trait gaps.
- Quarantine: cases drive accession status, clearance needs a
  negative inspection after treatment, and international shipment
  needs a valid phytosanitary certificate.
- Seed health: positive assays block distribution without waiver;
  inconclusive assays queue for retest, coverage and stale
  evidence are reported, and dormancy treatment effectiveness is
  judged by interval separation, not point differences.
- Access control: operators carry viewer/technician/curator/admin
  roles; privileged decisions (distribution approval, quarantine
  clearance, lot discard, invoice void, deaccession, payment
  waiver) need a curator or admin. Strict-actor mode requires an
  enrolled operator code for every command and enforces
  segregation of duties. Roles are authorisation inside the CLI,
  not authentication — see `SECURITY.md`.
- Inventory: cycle counts snapshot expected quantities at start,
  variances resolve by acceptance, adjustment, or recount, and
  overdue audits and unresolved variances surface on the
  compliance dashboard.
- Data quality: duplicate accession/taxon candidates with reasons
  and severity, passport completeness per accession/taxon/family,
  orphan registry rows, and stale accessions, behind one
  dashboard that can gate a pre-export checklist.
- Agreements: partner instruments (donor, recipient, partner site)
  carry kind, signed/expiry dates, and supersession lineage;
  expiring and uncovered parties are reported, and tracked
  safety-duplication instruments must be live to plan a deposit.
- Scheduling: one work queue over every due list -- viability
  retests, regeneration, health retests, safety verifications,
  agreement/permit renewals, overdue counts -- generated idempotently
  with lateness-derived priority, plus manual tasks, workload, and
  weekly capacity planning.
- Processing: cleaning/drying/sorting/treatment/packaging batches
  with step-aware completion (drying must reduce moisture, cleaning
  must not lose purity, output never exceeds input), yield and
  moisture-risk reporting for base storage.
- Equipment: registry with calibration intervals; failed
  calibration forces maintenance, retired equipment is refused on
  processing batches, and calibration-due work joins the schedule.
- Taxonomy: synonyms resolve to accepted names, renames keep the
  old name resolvable, and imports under synonym names land on the
  accepted taxon.
- Risk: register scored by likelihood x impact, scoped to chambers,
  accessions, sites, or equipment, with mitigation actions blocking
  closure, overdue reviews in the work queue, and contingency gaps.
- Longevity: viability-equation assessments (sigma, threshold at
  85% of initial viability, monitoring interval at one third of
  the time to threshold), probit fits from a lot's own test
  history, threshold forecasts, and monitoring-due reporting;
  recalcitrant lots are refused rather than extrapolated.
- Cryopreservation: liquid-nitrogen units counted in vials for
  recalcitrant/intermediate material, vial-consuming thaws and
  viability checks, inventory variance reporting, and a candidates
  list of accessions with no cryo backup.
- Community links: seed loans to community seed banks deducted
  from named lots, partial and surplus harvest returns back into
  the lot, overdue/ageing queues, and per-bank return ratios.
- Field trials: season trials with emergence, flowering,
  pollinator-visitation, seed-set, and yield observations;
  pollinator concern flags for outcrossers, site/season
  comparisons, and a sowing-plan calculator.
- Standards compliance: per-accession scorecards against FAO
  genebank standards (base storage or cryo backup, moisture,
  viability, safety duplication, minimum quantity, passport
  documentation, regeneration population) with pass/fail/
  not-assessed evidence and collection pass rates.
- Distribution feedback: staged recipient reports (arrival,
  growing, final use outcome) after shipment; an arrival report
  moves a request to received, follow-up queues chase missing
  reports, and reported germination far below the vault test is
  flagged as a transit signal.
- Herbarium vouchers: specimen sheets anchoring accession
  identity, with append-only determination history, type-specimen
  protection (never lent, never deaccessioned), digitisation
  backlog, voucher loans settled by return condition, and
  name-mismatch, stale-determination, and coverage reporting.
- Population monitoring: wild populations behind accessions,
  revisited on a census interval with flowering-plant breeding
  targets, allele-frequency snapshots, heterozygosity and drift
  measurement, temporal-method effective size, allele-capture
  sampling plans, recollection urgency, and field briefings.
- Climate adaptation screening: stress protocols with bounded
  intensities, control-paired replicate scores, tolerance indices
  (100 = parity), dose-response slopes, target-environment
  matching, origin-relevant coverage gaps, and bench briefings.
- Grants and budgets: funder awards divided into category lines,
  expenditures claiming from entry, commitments reserving funds,
  reallocation of unclaimed money, burn-rate and expiry reporting.
- Multi-site federation: partner genebank nodes with trust levels
  and shared collection scopes, a sync-package registry (direction,
  counts by entity, checksum, schema version, lifecycle), conflict
  logging with curator resolution or reasoned waiver, and heartbeat
  staleness detection. No network code: packages travel by the
  channel the sites already trust, federation is the ledger.
- Public catalogue: curated editions per audience under paired
  licences, reasoned exclusions, featured entries with orderable
  seed, banded public availability (exact counts never render),
  embargoed releases, and supersession instead of silent edits.
- Molecular characterization: marker panels, genotype samples,
  and allele calls fingerprint accessions; identical profiles
  surface as duplicate suspects, and a sample only counts as
  genotyped at or above the 80% locus-call minimum.
- In-vitro culture: sterile lines for recalcitrant material,
  subculture transfers with contamination counted where seen,
  acclimatisation established only on counted survival, and
  living-coverage audits naming uncovered accessions.
- Seed orchards: laid-out blocks with one standing tree per
  grid position, health censuses and isolation audits, harvest
  pickings banked only above the germination floor as named
  lots, and retirement previews before ground is released.
- Passport-data interchange: MCPD-shaped packages judged
  before they move, completeness scored over the seven core
  fields, findings kept as issues until fixed or waived,
  checksums binding register to artefact, and inbound matching
  that reconciles without importing.
- Controlled crossing: isolated blocks with named parent
  lines counted against the mating-system floor, flowering
  synchrony gating pollination events, seed set counted per
  combination on the mother, and cancellation previews before
  a season is abandoned.
- Safety verification: black-box rounds sampling partner
  deposits oldest-unverified first, condition recorded before
  arithmetic, discrepancy cases graded and blocking completion
  while critical, and coverage separating never-confirmed
  deposits from stale confirmations.
- Fulfilment: backorders for unallocated request lines queued
  needed-by then age, fills merging into distribution items
  through seed-health and viability gates, stock reservations
  fencing free seed while paperwork settles, and an expiry sweep
  closing lapsed holds and overdue waits with reasons kept.
- Packaging: packets subdivide lot quantities without deducting
  from them; sealing over the moisture ceiling needs a recorded
  waiver, compromised seals quarantine on inspection, and
  coverage, inspection-due, moisture-risk, and weight-drift
  reports keep the shelf honest.
- Storage pests: traps watch chambers by position and target
  pest with lure expiry tracked, monthly checks record catches
  that flag at escalation instead of being refused, lure
  replacement and retirement ride on the check itself, and
  chamber treatments run one at a time from plan through a
  clearance date seed must wait for, with fumigation and anoxia
  naming their operator before they start.
- Seed treatment: aliquots of stored lots primed, coated,
  pelleted, disinfected, scarified, or stratified without
  deducting from the lot, germination-led types judged on a
  measured figure, release gated by an 80% floor and a 5%
  contamination limit with waivers on record, and completed
  batches aged until someone decides.
- Glasshouse: climate-controlled compartments whose benches
  are promised by the day, confirmation refused when peak
  daily overlap would exceed the room, requested bookings
  fencing nothing until confirmed, maintenance rooms naming
  the crops still growing inside them, and contention,
  utilization, and overdue reports for the estate.
- Imaging: photographic sessions over lot samples with
  checksum-pinned image sets, per-trait summaries with honest
  sample counts, a damage ceiling with recorded waivers, and
  accepted-only trait evidence per accession.
- Quality audits (CAPA): planned examinations with outcomes
  gated by unverified findings, corrective actions owned and
  dated per finding, and verification by someone other than
  the owner before anything closes.
- Moisture equilibration: drying sessions per lot with dated
  readings, equilibration proved by agreeing measurements at or
  under target, wet readings reopening batches, and release
  stamping the final moisture the vault inherits.
- Contract grow-outs: outside growers multiply accessions under
  season contracts; sowing needs a signed contract, returns are
  weighed and germination-gated (waivers recorded), and overdue
  harvests, grower workload, and per-season multiplication are
  reported behind one dashboard.
- Seed destruction: condemned lots end under witnessed,
  certified destruction orders -- approver and witness never the
  requester, manifests frozen at execution, uncertified proof
  gaps queued until the certificate lands.
- Controlled documents: SOPs under version control with review
  gates, supersession handovers, staff acknowledgements, and
  training debts queued until dated complete.
- Chemical store: reagents under hazard-zone gates with batch
  expiry queues, opened-lot consumption, quarantine holds, and
  reorder cover that excludes held stock.
- Pollination: insect colonies assigned to flowering cages
  with overlap gates, visit and seed-set completion, stranded
  assignment queues, and species performance evidence.
- Energy resilience: grid, generator, UPS, and solar sources
  with fuel discipline, loaded generator tests, outage closure
  gates, battery clocks, and zone capacity readings.
- Irrigation: zones, tanks, schedules, runs, moisture
  readings, and leaks with capacity-draw, overlap, and
  repair-note gates.
- Fleet: vehicles, drivers, trips, fuel logs, maintenance
  jobs, and inspections with licence, roadworthiness,
  odometer, and rest gates.
- Substrate: growing-medium recipes summing to 100 percent,
  ingredient lots drawn expiry-first at mixing, heat
  treatment and pH/EC quality gates before a batch is
  ready, and allocations that never over-promise volume.
- Soil: production fields, composite samples on a stated
  depth, capacity-limited lab batches, nutrient panels
  judged against snapshotted crop bands and verified by a
  second person, amendment plans proved by later chemistry,
  and resampling obligations judged by date.

- Certification: schemes seeding pre-basic, basic, and
  certified class standards, applications on a decision
  clock, field and lab evidence verified by a second
  person, honest downgrades re-judged from raw figures,
  serial labels capped by declared quantity, and appeals
  freezing label issue.
- Blending: recipes gated on proportions summing to 100
  and usable lots, runs recording every draw, homogeneity
  samples judged on mean and variation, and releases
  checked by a person other than decider and operator.
- Audit: every mutation attributed to an actor in the same
  transaction.

## Operations

`health` is the probe for cron and container healthchecks: it runs
SQLite's integrity check, counts foreign-key violations, and
compares the applied schema version with the newest migration in
this build, exiting 1 when any check fails (`status: degraded`).
`status` adds collection counts, audit volume and recency, operator
enrolment, and storage footprint. Both are read-only.

Operational logs go to stderr, never stdout, and name only the
command, actor code, outcome, and duration -- never argument
values or record contents. They are quiet by default
(`warning`); opt in per run or by environment:

```bash
sementa --db collection.db --log-level info --log-format json health
SEMENTA_LOG_LEVEL=info SEMENTA_LOG_FORMAT=json sementa --db collection.db status
```

See `.env.example` for the two environment variables Sementa
honours; it reads no configuration file and needs no secrets.

## Tests

```bash
.venv/bin/python -m pytest
.venv/bin/ruff check src tests tools
.venv/bin/mypy src
python3 tools/duplication.py src tests
```

Coverage is gated at the measured level in `pyproject.toml`
(run pytest with its coverage plugin to see the report);
see `CONTRIBUTING.md` for the full gate.

## Dependency policy

Every dependency, direct and transitive, is capped at a release from
December 2024 or earlier (`exclude-newer = "2024-12-31"` in
`pyproject.toml`, lockfile committed). See `SECURITY.md`.

## Documentation

- `docs/operations.md` — day-to-day collection workflows
- `docs/architecture.md` — layering, storage, and invariants
- `SECURITY.md` — actor attribution, permissions, dependency cap
- `CONTRIBUTING.md` — development gate and commit conventions
- `CHANGELOG.md` — release history

## Author

Marwan Othman — [github.com/marwanothman99](https://github.com/marwanothman99)
