# Changelog

All notable changes to Sementa are recorded here. The format follows
Keep a Changelog, and versions follow semantic versioning.

## [0.72.0] - 2023-12-27

### Added

- Disposal economics (method route in orders and evidenced
  kilograms, reason write-off, witness chain with segregation
  overlaps, queue holding per gate, certificate proof filed
  against owing, spared-seed sunk paperwork), caller tariffs
  only (absent tariff means unpriced, never zero).

### Changed

- Split the safety-verification questions module out of its
  oversized guidance parent; no wording changed.
- Split declarations operations vocabularies part f out of
  part b; no vocabulary changed.

## [0.71.0] - 2023-12-27

### Added

- Cryo economics (vessel thermal-budget ledger in vial-years,
  material preparation, viability checking sunk and overdue,
  thaw withdrawals per accession, audit/transfer handling per
  performer, closure write-offs), caller tariffs only (absent
  tariff means unpriced, never zero).

### Changed

- Split the CAPA glossary/questions reference module out of
  its oversized guidance parent; no wording changed.

## [0.70.0] - 2023-12-27

### Added

- Drying economics: room occupancy by method, moisture
  removal per kilogram and per point, climb-back rework, proof
  holding, closed-session sunk cost, and method comparison,
  caller tariffs only (absent tariff means unpriced, never
  zero).
- Herbarium economics (shelf occupancy sheet-years, mounting
  and imaging sunk/backlog, determination labour, loan custody
  and overdue sheet-days, write-off replacement), caller
  tariffs only.

### Changed

- Split declarations operations vocabularies part e and the
  pollination glossary/questions reference module out of their
  oversized parents; no vocabulary or wording changed.

## [0.69.0] - 2023-12-27

### Changed

- Pollination economics (visit and seed-set cost, cage
  utilisation, wasted windows, hand versus insect) and
  glasshouse economics (bench-day, idle room, per-plant and
  per-tray booking cost, unmet demand), caller tariffs only.
- Chemicals economics (shelf valuation, batch fate ledger,
  expiry waste, cabinet occupancy, quarantine hold, reorder
  exposure, draw economics), caller tariffs only.
- Count filter clauses are checked at the store seam.
- Removed stale integration working notes from CLI and
  declarations modules; hygiene tests now refuse them.

## [0.68.0] - 2023-12-27

### Added

- Nursery economics: seedling-funnel unit costs, germination
  loss, tray utilisation, hardening attrition, dispatch
  write-offs, and protocol comparison, with caller tariffs for
  unrecorded legs (absent tariff means unpriced, never zero).
- Irrigation economics: delivered-water cost by zone and
  source, schedule adherence, leakage loss, maintenance by
  zone, and seasonal money, all from caller tariffs.
- Typed payload accessors replace most `type: ignore`
  comments; two remain in CLI plumbing.
- Store savepoint names are quoted so SQL keywords work, and
  the error tracker keeps its seen window ordered.

## [0.67.0] - 2023-12-26

### Added

- Nursery transplant production and domain economics modules.
- In-process error tracking and declarative schema validation
  for tabular imports.

### Changed

- Split the seven largest guidance modules: glossary and FAQ data
  move to per-domain reference modules, checklists stay.
- Split declarations_operations vocabularies into four era files,
  re-exported through declarations as before.

## [0.66.0] - 2023-12-26

### Added

- Characterization guidance: checklist, glossary, FAQ, and
  method-notes commands answering from a new depth module.
- Structured logging configuration is inspectable data
  (`observability.logging_config`) applied through
  `logging.config.dictConfig`, with the error code carried
  on failure records.

### Changed

- Accession import (CSV and JSON) is idempotent: a row
  whose number already exists for the same taxon and
  acquisition date is counted as skipped/reused, so a
  retried load converges; the same number under a
  different taxon or date still refuses to merge.
- Certification row shapes and soil interpretation split
  into their own modules; the core modules re-export the
  same names.

## [0.65.0] - 2023-12-26

### Added

- Seed lot blending and formulation (migration 58):
  recipes gated on at least two components, proportions
  summing to 100, and usable lots; runs seeding planned
  draws and completing only with every draw recorded
  inside tolerance; homogeneity samples verified by a
  second person; checked release, quarantine, and reject
  decisions judged on mean marker, variation, and quality
  floors. Analysis, planning, scenarios, seasonal
  readiness, CSV register exports, and traces.

### Changed

- Guidance for compact domains expanded with distinct
  operational entries.

## [0.64.0] - 2023-12-25

### Added

- Seed certification (migration 57): schemes with seeded
  pre-basic/basic/certified class standards, applications
  parent-class gated with a 30-day decision clock, field
  inspections and lab tests snapshotting the requested
  standard with second-person verification, certify /
  honest downgrade / reject decisions checked by another
  person, serial label batches capped by declared quantity,
  and appeals that freeze label issue. Analysis, planning,
  scenarios, seasonal readiness, CSV register exports, and
  scheme-to-appeal traces.

### Changed

- Guidance for compact domains expanded with distinct
  operational entries; shared evidence and identity helpers
  consolidated across domains.

## [0.63.0] - 2023-12-25

### Added

- Soil health laboratory (migration 56): fields, composite
  samples, capacity-limited lab batches, nutrient panels
  flagged against snapshotted crop-group bands with
  second-person verification, amendment plans with weighed
  lines and proof by later verified panel, and resampling
  schedules completed only at the scheduled depth.
  Analysis, planning, scenarios, seasonal readiness, CSV
  register exports, and field-to-plan traces.

### Changed

- Energy guidance filler replaced with distinct operational
  entries; soil and energy guidance expanded with real
  entries only. Shared band_flag, next-month window,
  worked-scenario, and identity-row helpers consolidated
  across domains.


## [0.62.0] - 2023-12-25

### Added

- Substrate and growing media (migration 55): recipes with
  proportions summing to 100 percent, ingredient lots drawn
  first-expiry-first-out at mixing with every draw recorded,
  heat treatment judged on measured temperature and duration
  against method windows, pH/EC quality tests against crop
  bands, and allocations that never promise past a batch's
  unpromised volume. Analysis, planning, scenarios, seasonal
  readiness, CSV register exports, and bale-to-bench traces.

### Changed

- Irrigation and pollination guidance filler replaced with
  distinct operational entries; fleet and substrate guidance
  expanded with real entries only.

## [0.61.0] - 2023-12-25

### Added

- Fleet vehicles and drivers (migration 54): trips with
  licence-category, expiry, overlap, seats/payload, hours,
  and rest gates; fuel logs with full-tank consumption
  segments; maintenance jobs and inspections governing
  roadworthiness; licence horizon, trip trend, purpose mix,
  workshop burden, driver load, and fuel economy analysis.

### Changed

- Irrigation latest readings read in one window query via
  the shared `Store.latest_records`, replacing the per-zone
  lookup the $360 grade flagged; irrigation test suites
  split by concern.

## [0.60.0] - 2023-12-24

### Added

- Irrigation water management (migration 53): zones, tanks,
  schedules, runs, moisture readings, and leak incidents with
  capacity-draw, inclusive-overlap, and repair-note gates;
  schedule horizon, run trend, method use, leak burden, and
  moisture-flag analysis.

### Changed

- Energy, pollination, and herbarium test suites split.

## [0.59.0] - 2023-12-24

### Added

- Vault power resilience (migration 52): energy sources by
  kind with fuel, test, and battery clocks; fuel delivery and
  use gates, generator test records, outage open/close with
  cause and restored time, load readings, battery replacement,
  clock horizon, outage trend, cause risk, zone resilience,
  and fuel balance.

### Changed

- Pollination, chemicals, documents, and disposal test suites
  split; energy test factories share no-fuel defaults.

## [0.58.0] - 2023-12-24

### Added

- Insect pollination (migration 51): pollinator colonies from
  order through installation, activation, inspection, removal,
  and death; cage assignments with inclusive overlap gates,
  visit and seed-set completion, overdue/missed/stranded
  queues, flowering horizon, seed-set trend, species
  performance, and colony load.

### Changed

- Growout, chemicals depth, documents depth, and disposal
  depth test suites split; pollination test helpers unified
  through the shared maker.

## [0.57.0] - 2023-12-24

### Added

- Laboratory chemical store (migration 50): products under
  flammable/corrosive cabinet gates, batch receipt and opening,
  recorded consumption, quarantine and release, disposal of
  expired or held lots, expiry and low-stock queues, hazard-zone
  inventory, expiry horizon, consumption trend, hazard risk, and
  cover forecast.

### Changed

- Growout, imaging, glasshouse, and budget depth test suites
  split; chemical test helpers unified through the shared maker.

## [0.56.0] - 2023-12-24

### Added

- Controlled documents (migration 49): SOP lifecycle with review
  gate, supersession handover, withdrawal reasons, staff
  acknowledgements, training completion, review queues, coverage,
  owner workload, review horizon, signing trend, owner risk, and
  version lineage.

### Changed

- Transfer format, crossing depth, federation, and safety
  verification test suites split; test helpers across budget,
  CAPA, catalogue, climate, federation, glasshouse, herbarium,
  interchange, invitro, orchard, pest, and population suites
  unified through the shared maker.

## [0.55.0] - 2023-12-24

### Added

- Seed destruction and disposal (migration 48): destruction
  orders with manifest items, second-person approval, witnessed
  execution, certification, pending/overdue/due-soon/uncertified
  queues, method and reason breakdowns, destruction trend,
  requester summary, schedule adherence, and backlog forecast.

### Changed

- Crossing, orchard, fulfilment, and CAPA depth test suites
  split into their own files; optional past-date default adopted
  across crossing, ordering, and interchange.

## [0.54.0] - 2023-12-24

### Added

- Contract grow-outs (migration 47): season contracts with outside
  growers, plantings gated on signed contracts, harvest and return
  weighed separately, germination floor with recorded waivers,
  overdue/due-soon queues, workload, season and yield reports,
  multiplication trend, grower reliability, and return forecast.

### Changed

- Budget report, imaging, population planning, and distribution
  test suites split into their own files; shared `bump`,
  `add_float`, `append_note`, and deduction-ladder helpers adopted
  across reports and depth modules.

## [0.53.0] - 2023-12-23

### Added

- Moisture equilibration (migration 46): drying batches per lot
  with dated moisture readings, equilibration proved by two
  agreeing readings at or under target, wet readings reopening
  batches, release stamping final moisture, stalled/above-target/
  release-ready queues, method performance, trend forecasts, and
  humidity exposure.

### Changed

- Interchange matching, glasshouse bookings, climate guidance,
  and budget spend-rule test suites split into their own files.

## [0.52.0] - 2023-12-23

### Added

- Quality audits and corrective actions: outcome gates by unverified severity, owned findings, independent verification (migration 45).

### Changed

- report and CLI test suites split across inventory, population, fulfilment, safety verification, climate, treatment, interchange, and federation.

## [0.51.0] - 2023-12-23

### Added

- Seed imaging sessions and trait measurements with checksum-pinned captures, damage ceiling, and accepted-only accession evidence (migration 44).

### Changed

- lister filter specs stated as strings; report test suites split for glasshouse, treatment, pest, packaging, and budget closure.

## [0.50.0] - 2023-12-23

### Added

- Glasshouse compartments and bench bookings (migration 43): climate-zoned rooms with fixed bench counts, requested/confirmed/active/completed/cancelled bookings over inclusive windows, peak-occupancy confirmation naming the peak date on refusal, maintenance and closed rooms refusing new confirmations while naming crops still growing, occupancy/utilization/upcoming/overdue/purpose-mix/requester-load/contention reports, estate briefing, compartment quality, confirm and request previews, and guidance (8 checklists, glossary, FAQ).

### Changed

- Field validation derives identity fields from locals() instead of restated kwargs across all domain create functions; fulfilment reservation, safety-verification case, and crossing event test suites split into their own files.

## [0.49.0] - 2023-12-23

### Added

- Seed treatment and priming (migration 42): aliquot batches of six types capped by lot quantity but never deducted from it, germination mandatory for priming/coating/pelleting, release floor and contamination limit with waivers stored as decision reasons, bench observations inside the started-to-completed window, outcome/operator/overdue/uplift/contamination/protocol/lot-history/decision-ageing reports, briefing, batch quality, release and plan previews, and guidance (8 checklists, glossary, FAQ). Pest trap-age profile and packaging reseal history reports added.

### Changed

- Lifecycles stated as transition spec strings; optional past dates share one validation helper; lot identity block shared by reports; processing, mission-readiness, and data-quality test suites split; guidance expanded across packaging, pest, and treatment.

## [0.48.0] - 2023-12-23

### Added

- Storage pest management (migration 41): pheromone, sticky,
  light, and pitfall traps placed by chamber position with lure
  expiry and retire/lost closings, monthly checks that record
  escalated catches instead of refusing them and carry lure
  replacement or retirement on the reading itself, chamber
  treatments (freezing, fumigation, heat, anoxia, cleaning)
  running one per chamber from plan to a clearance date with
  named operators for gas work, overdue/lure/escalation queues,
  hotspot, trend, species, history, and risk reports counting
  unmonitored chambers as risk, briefings, trap and chamber
  quality, treatment and check previews, and guidance
  (8 checklists, glossary, FAQ).

### Changed

- The table allowlist is derived from the migrations; long vocabularies are stated as spec strings; CLI handler fields can be derived from command specs; packaging and pest quality ladders adopt guidance.Deductions.

## [0.47.0] - 2023-12-23

### Added

- Packaging (migration 40): seed packets subdividing lot quantities across five container types and five seal methods, moisture-ceiling gate with audited waivers, open/reseal/quarantine/discard lifecycle keeping opened-date history, packet inspections that quarantine bad seals in the same transaction, coverage/census/container-mix/seal-age reports, inspection-due, compromised-seal, moisture-risk, and weight-drift queues, shelf briefing, packet quality grading, sealing and opening previews, and bench guidance (8 checklists, glossary, FAQ).

### Changed

- Quality deduction ladders in ten depth/quality modules unified behind guidance.Deductions; budget/catalogue/federation timelines and yearly portfolio counts share guidance timeline builders; packet transitions share one helper. Safety-verification, crossing, fulfilment, and interchange test suites split into reporting files importing shared helpers.

## [0.46.0] - 2023-12-23

### Added

- Fulfilment: backorders for unallocated request lines queued needed-by then age with one open wait per line, fills merging into distribution items through seed-health and viability gates (allocating pre-approval, deducting post-approval), stock reservations fencing free seed while paperwork settles with holder-excluded caps, expiry sweep closing lapsed holds and overdue waits, queue/overdue/ageing/rates/demand/recipient/cohort/pressure reports, briefings, wait quality, previews, and guidance (18 checklists, glossary, FAQ).

### Changed

- catalogue, herbarium, and orchard test suites split into reporting files importing shared helpers.

### Fixed

- nothing outstanding; fulfilment core split so reservations and sweep live in fulfilment_reservations.

## [0.45.0] - 2023-12-23

### Added

- Safety-duplication verification (migration 38): black-box rounds sampling partner deposits oldest-unverified first with expected counts frozen at planning, observations recorded once with condition outranking arithmetic and verdicts derived against tolerance, discrepancy cases opened automatically and graded minor, major, or critical with critical cases blocking round completion, investigation, resolution, and write-off with reasons, confirmation refreshing deposits through the safety lifecycle, coverage by site separating never-confirmed from stale, overdue and discrepancy audits, briefings, shelf guidance, quality grading, and sampling and completion previews

### Changed

- observations and discrepancy cases split from the verification round lifecycle; climate reporting, seed-health reporting, and CLI workflow tests split from their core suites

## [0.44.0] - 2023-12-23

### Added

- Controlled crossing (migration 37): isolated crossing blocks linked optionally to regeneration cycles, named parent lines with roles, plant counts, and flowering windows judged against the mating-system population floor with recorded waivers, isolation entered before pollination can begin, bench events gated by block state and method prerequisites, seed set counted later per mother x father combination capped by flowers pollinated, parent adequacy, flowering synchrony, seed-set, season workload, and attention audits, briefings, bench guidance, quality grading, and cancellation and shortfall previews

### Changed

- bench events and block summary split from the crossing lifecycle module; climate history and inventory CLI tests split from their analysis and audit suites

## [0.43.0] - 2023-12-23

### Added

- Passport-data interchange (migration 36): MCPD-shaped exchange packages with partner, direction, standard, declared record count, and checksum, passport records loaded as prepared or received with malformed values preserved for judgement, completeness scoring over the seven MCPD core fields, validation findings materialised as issues that block dispatch and acceptance until fixed or waived with reasons, direction-aware dispatch and verdicts, inbound matching by accession number without importing, completeness bands, partner history, issue ageing, standard coverage, briefings, curator guidance, quality grading, and accept/reject previews

### Changed

- package checksum digest and checking are one shared validation helper for federation and interchange; population planning and federation reporting tests split from their lifecycle suites

## [0.42.0] - 2023-12-23

### Added

- Seed orchards (migration 35): laid-out blocks from planned through planted and bearing to retired or removed, one standing tree per grid position with clone, rootstock, and health inspection history, harvest pickings tested and banked only at or above the germination floor as named lots or rejected with reasons, capacity, health census, yield, isolation, ageing, and attention audits, briefings, field guidance, quality grading, retirement previews, and harvest forecasts

### Changed

- budget reporting, CLI, and depth tests split from the grant lifecycle suite

## [0.41.0] - 2023-12-23

### Added

- In-vitro culture (migration 34): sterile culture lines for recalcitrant material from explant through multiplication, rooting, and acclimatisation to established plants, subculture transfers with contamination counted where seen and total loss marking the line, overdue transfer and living-coverage audits naming uncovered recalcitrant accessions, contamination by medium and explant, multiplication forecasts, survival by location, briefings, bench guidance, quality grading, and previews

### Changed

- quality portfolio grading is one shared guidance helper across budget, catalogue, federation, molecular, and in-vitro modules; herbarium export tests split from the voucher suite

## [0.40.0] - 2023-12-23

### Added

- Molecular characterization (migration 33): marker panels with draft/active/retired lifecycle, genotype samples from tissue through extraction to a fingerprint only at or above the 80% locus-call minimum, per-locus allele calls corrected in place with audit, duplicate and near-duplicate suspect detection across accessions, panel diversity (allele counts, observed and expected heterozygosity), coverage gap by family, failure rates by tissue, stalled samples, similarity and Rogers-distance analysis, private alleles, core-subset suggestions, identity certificates, history and cadence reports, briefings, guidance, quality grading, and previews

### Changed

- budget grant transitions use literal SQL fragments instead of an assembled subquery; quality modules share one audit payload shape and guidance accessors are built by one factory; climate analysis tests split from the screening suite

### Fixed

- scheduling task codes are now derived inside the write transaction and generate_tasks commits as one batch; LIKE wildcards are escaped in processing and taxonomy search via one shared validation helper (taxa listing adopts it too), matching SECURITY.md

## [0.39.0] - 2023-12-23

### Added

- Public catalogue publishing (migration 32): curated editions for public, researchers, or internal audiences under paired licences, one curation decision per accession with reasoned exclusions, featured entries requiring orderable seed, availability snapshots banded for public rendering (exact counts never render publicly), embargo blocking release rather than publication, immutable published editions corrected by supersession, release records with sha256 checksums, completeness and featured-coverage audits, briefings, analysis, guidance, quality grading, and publishing previews

### Changed

- Latest schema era split into schema_latest.py from migration 32

## [0.38.0] - 2023-12-23

### Added

- Multi-site federation (migration 31): partner genebank nodes with trust levels, shared scopes, and lifecycle, a sync-package registry with direction, per-entity counts, sha256 checksum, schema version, and direction-aware lifecycle, conflict logging with curator resolution or reasoned waiver (never for provisional trust), heartbeat recording with staleness detection, throughput and failure reporting, conflict ageing, and scope coverage; no network code, packages travel by trusted channels

### Changed

- Store access-control gates split into a store_access mixin

## [0.37.0] - 2023-12-23

### Added

- Grants and budgets (migration 30): funder awards in integer USD cents divided into category budget lines, report deadlines, expenditures claiming against lines from entry through approval, commitments reserving funds and converting to spend without double counting, reallocation of unclaimed allocation on the record, award amendment and no-cost extension, burn-rate pace, expiring-grant and reporting queues, unapproved-spend ageing, and a budget dashboard

### Changed

- Taxonomy reports split into taxonomy_reports.py; expansion-era schema migrations (22-26) split into schema_expansion.py

## [0.36.0] - 2023-12-23

### Added

- Climate adaptation screening (migration 29): stress protocols (drought, heat, salinity, flooding, frost, nutrient) with bounded intensities and directed scoring scales, runs planned/started/scored/failed/cancelled with optional lot and control accession, control-paired replicate scores, and a tolerance index where 100 is parity with the control on either scale direction; ranking, repeatability, origin-relevant coverage gaps, overdue/incomplete queues, dose-response regression with sensitive-crossing intensity, target-environment matching, accession climate profiles and breadth leaderboard, protocol discrimination, screening priorities, trait contributions, and bench briefings

### Changed

- Scheduling task generation split into scheduling_candidates.py at the due-list collection seam

## [0.35.0] - 2023-12-23

### Added

- Population monitoring (migration 28): monitored wild populations per accession with census interval and breeding-size target, revisit censuses, and allele-frequency snapshots whose locus frequencies never sum past one; compound census trend, breeding assessment with inbreeding increment, heterozygosity, allele drift and loss, allelic richness, heterozygosity regression, temporal-method effective population size, allele-capture sampling plans, collection feasibility against census and harvest cap, recollection urgency, sampling design, and field-visit briefings

### Changed

- Current-era schema migrations (22-28) split into schema_current.py; seed-health and transfer CLI command tables named per group

## [0.34.0] - 2023-12-23

### Added

- Herbarium vouchers (migration 27): specimen sheets per accession with mounting, digitisation by image reference, and condition states; append-only determinations with current-name and accession-mismatch reporting; voucher loans to other institutions settled by return condition, with overdue, ageing, and borrower reporting; coverage, unvouchered, type-specimen, digitisation-backlog, undetermined, and stale-determination reports; Darwin Core voucher export with archive meta.xml/EML, specimen labels, and determination slips; holdings, collector, and determiner analytics, redetermination rate, and overdue-loan recall notices
- Processing CLI commands search, overdue-by-operator, and scores, whose handlers existed but were unreachable

### Changed

- Operations-era vocabularies split into declarations_operations.py, re-exported from declarations
- CLI command groups validate at import that spec rows and handlers name exactly the same commands
- Shared overdue ageing bands, percent calculation, and store table guard; CLI command tables named per group; duplication ceilings ratcheted down (raw 30.85, filtered 17.95, blocks 7)

## [0.33.0] - 2023-12-23

### Added

- Distribution feedback (migration 26): staged recipient reports (arrival/growing/final use outcome), arrival reports move shipped requests to received, follow-up queues, recipient reporting performance, and germination-gap flags against the lot's latest vault test

### Changed

- report row rounding and the latest-viability-test supersession rule are shared helpers

## [0.32.0] - 2023-12-23

### Added

- Genebank standards compliance: FAO-operationalised scorecards per accession (base storage/cryo backup, moisture, viability, safety duplication, minimum quantity, documentation, regeneration population), collection pass rates, gaps, and dashboard

## [0.31.0] - 2023-12-23

### Added

- Field trials and pollinator management (migration 25): trial lifecycle sharing the grow-out transitions, observation metrics, pollinator concern and correlation, season/site comparisons, accession history, and sowing-plan calculator

## [0.30.0] - 2023-12-23

### Added

- Community seed bank links (migration 24): partner banks, seed loans deducted from lots, partial/surplus returns, write-offs, overdue and ageing queues, per-bank return performance

### Changed

- dashboards build attention through validation.checked_dashboard

## [0.29.0] - 2023-12-23

### Added

- Cryopreservation and in-vitro collections (migration 23): vial-counted units in named vessels, thaw/viability-check/inventory/transfer events, candidates without cryo backup, checks due, vessel contents, and dashboard

## [0.28.0] - 2023-12-23

### Added

- Seed longevity modelling (migration 22): viability-equation assessments with sigma, 85%-of-initial threshold and one-third monitoring interval, probit fits from test history, threshold forecasts, monitoring-due and unassessed reporting; recalcitrant lots refused

## [0.27.0] - 2023-12-22

### Changed

- Schema migrations split by era (foundation/operations/recent) with statements byte-identical; store factories, table registry, and file helpers split into their own modules; lister pagination is keyword-only

### Fixed

- Taxonomy checklist import catches domain errors only, not bare Exception

## [0.26.0] - 2023-12-22

### Added

- Collection analytics: diversity indices (Shannon/Simpson/effective groups), acquisition growth, viability bands, distribution demand, pipeline counts, and a KPI dashboard against stated coverage targets

## [0.25.0] - 2023-12-22

### Added

- Operator competency (migration 21): assessed skills with levels, expiry, coverage and single-point-of-failure reporting, and opt-in enforcement tied to viability, seed-health, processing, distribution approval, and shipment dispatch

## [0.24.0] - 2023-12-22

### Added

- Origin-environment profiles for accessions and mission sites (migration 20): taxon climate/soil envelopes, environment similarity, regeneration climate match, and coverage reporting

## [0.23.0] - 2023-12-22

### Added

- Germplasm ordering: requester catalogue, availability, allocation plans, order creation with backorders, chamber pick lists, and tracked shipments (migration 19)

### Changed

- Owner identity is now Marwan Othman <marwanarqam2@gmail.com> (github.com/marwanothman99) in package metadata, LICENSE, and README
- All dashboards build their payload through one validation.dashboard shape

## [0.22.0] - 2023-12-22

### Added

- Structured operational logging (--log-level/--log-format, SEMENTA_LOG_* env) with allowlisted fields on stderr
- health probe now verifies integrity, foreign keys, and schema currency (exit 1 when degraded); new status command with collection and storage metrics

### Changed

- Processing analytics split into processing_reports.py at the lifecycle/reporting seam

## [0.21.0] - 2023-12-22

### Added

- Risk and contingency planning (migration 18): register scored likelihood x impact with bands, scoped to collection/chamber/accession/partner site/equipment, mitigation actions that block closure, rescoring with audit lineage, overdue reviews materialising in the work queue, overdue actions, chamber seeds-at-risk, contingency gaps, and dashboard

### Changed

- Remaining CLI tests share the conftest db fixture

## [0.20.0] - 2023-12-22

### Added

- Taxonomy synonymy (migration 17): synonyms point old or alternative names at the accepted taxon, accepted-name resolution, rename with old name kept as homotypic synonym, imports under synonym names land on the accepted taxon, plus coverage, family/genus classification, tree, accepted-name accession counts, name history, name search, misapplied names, synonym sources, checklist gaps, genus consistency, and duplicate signals with dashboard

### Changed

- Binomial rendering shared by taxa and synonyms via records.BinomialName; regeneration isolation values move to field-spec validation; monitoring readings validate through the field spec

## [0.19.0] - 2023-12-22

### Added

- Equipment registry and calibration tracking (migration 16): items with kind, chamber link, status lifecycle, and calibration interval; calibration records derive next due date, failed calibration forces maintenance, retired equipment is refused on new processing batches, calibration-due work materialises in the schedule, plus due list, dashboard, history, processing-name matching, chamber sensor coverage, calibration forecast, outcomes, maintenance/certificate/location reports, and replacement candidates

### Changed

- @transactional decorator wraps 72 domain operations whole-function, deleting hand-opened transaction blocks; magic trailing commas dropped so signatures and calls pack instead of exploding; agreements and viability values move to field-spec validation

## [0.18.0] - 2023-12-22

### Added

- Seed processing batches (migration 15): cleaning, drying, sorting, treatment, and packaging with step-aware completion rules, queue with lateness, step yields, base-storage moisture-risk list, accession timeline and next-step recommendation, operator throughput, durations, family/moisture-trend/failure/equipment/matrix analytics, failed-batch replan, and a dashboard

### Changed

- Store count/grouped-count helpers and shared dashboard attention/severity helpers replace hand-rolled dashboard plumbing; transfer export column mappings are data; entities are frozen dataclasses by construction via Record.__init_subclass__; create_record opens its own transaction; test factories share a maker() helper

## [0.17.0] - 2023-12-22

### Added

- Work queue and scheduling: `schedule generate` materialises viability retests, regeneration candidates, health retests, safety verifications, agreement/permit renewals, and overdue inventory counts as deduped tasks with lateness-derived priority; manual tasks, assignment (refused for suspended operators), snooze with reason, overdue/workload/capacity reports, and a dashboard that exits 1 while work slips (migration 14)

### Changed

- Create/record functions declare validated fields in the `validation.field_values` spec grammar instead of hand-rolled per-field calls
- The test suite freezes the injectable clock at one date, deleting ~170 threaded `today=TODAY` arguments; agreement/task lifecycle transitions share `Store.transition_record`

## [0.16.1] - 2023-12-22

### Changed

- Every CLI group now declares its parser as spec rows and its handler as a dispatch table of row factories, registered through one GROUPS table; the duplication gate passes again after the conversion (raw 30.89%, filtered 17.88%, 8 repeated blocks) with filtered/block ceilings ratcheted down

## [0.16.0] - 2023-12-22

### Added

- Partner agreements: signed instruments for donors, recipients, and partner sites with kind, reference, signed/expiry dates, supersession lineage, termination, expiry sweep, expiring/coverage reports, and a dashboard; safety deposit planning requires a live tracked safety-duplication instrument once any are on record

### Changed

- CLI command groups declare parser specs as data and handlers as dispatch tables (`cli_support` spec grammar, vocabularies resolved from declarations); registry, monitoring, quality, missions, quarantine, and safety groups converted, deleting their hand-written parser and dispatch plumbing

## [0.15.0] - 2023-12-22

### Added

- Data-quality checks: duplicate accession and taxon candidates with reasons and severity, passport completeness per accession/taxon/family, orphan registry rows, stale accessions, and a quality dashboard

### Changed

- Quality test setup shares duplicate-pair, collecting-pair, and complete-accession helpers instead of repeating accession blocks

## [0.14.0] - 2023-12-22

### Added

- Inventory audits and cycle counts: planned chamber or whole-collection counts, snapshot at start, variance report, accept/adjust/recount resolution, overdue and chamber coverage, per-lot count history, shrinkage by chamber, and counting progress

### Changed

- Accepting or adjusting an inventory variance is a privileged curator/admin decision; recount stays with the counting team
- Compliance dashboard reports overdue inventory audits and unresolved variances
- CLI command groups register through one COMMAND_GROUPS table; simple derived record fields declare DERIVED names on the record base instead of repeating derived_fields methods

## [0.13.0] - 2023-12-22

### Added

- Operators with viewer/technician/curator/admin roles, strict-actor mode, and segregation of duties for distribution approval and quarantine clearance

### Changed

- Privileged decisions (distribution approval/rejection, approved-request cancellation, payment waiver, quarantine clearance/condemnation, lot discard, invoice void, deaccession) require a curator or admin once operators are enrolled
- Viability CLI handlers use the shared cli_support module namespace instead of a repeated import block

### Fixed

- Quarantine case creation audits under the same quarantine_case entity as later case actions

## [0.12.0] - 2023-12-22

### Added

- transfer formats: MCPD-like passport and Darwin Core exports, lots and viability CSV, round-trippable JSON accessions with taxa, checksum manifests with verification, and dry-run import.

### Changed

- transfer CLI extracted from operations; import outcome reporting unified.

## [0.11.0] - 2023-12-22

### Added

- seed-health testing with derived results and distribution blocking, dormancy treatments with effectiveness verdicts, organism/coverage/retest/stale reporting, and quarantine suggestions.

### Changed

- distribution CLI extracted from operations; sampled-test and live-lot rules unified; state-transition and status-change refusals shared; test helpers consolidated in conftest.

## [0.10.0] - 2023-12-22

### Added

- collecting-mission depth: itinerary sites with visited/skipped outcomes, participant roster with a single lead, readiness checks, double-booking conflicts, and site-yield reconciliation.

### Changed

- mission CLI extracted from the registry module; shared CLI plumbing moved to cli_support; collecting-permit lookup unified in missions.

## [0.9.0] - 2023-12-22

### Added

- viability statistics: germination trends with projected floor crossing, declining-lot detection, retest workload forecast, seed-weighted grouped summaries, two-test significance comparison, and sample-size planning.

### Changed

- retest scheduling split from viability recording into viability_stats, analysis into viability_analysis, and viability CLI extracted from operations.

## [0.8.0] - 2023-12-22

### Added

- storage monitoring: chamber condition readings classified against setpoints, unacknowledged excursion alerts with recorded action, chamber health summaries, excursion streaks, and stale-chamber reporting.

## [0.7.0] - 2023-12-22

### Added

- permits for collecting, import, export, and research, linked to missions, accessions, and requests; mission activation and international shipment consult valid permits.
- distribution invoicing with partial payments, overdue and aging reports, receivables totals, and voiding; payment cannot be marked by hand while a live invoice exists.
- compliance dashboard across permits, certificates, billing, quarantine, and safety duplication.

### Changed

- donor and recipient registries merged into parties; list/get/child-list wrappers generated from table specs; created_at and code stamped centrally.

## [0.6.0] - 2023-12-22

### Added

- safety duplication at partner sites: partner site registry with agreement gating, deposit lifecycle (plan, ship, store, verify, return, lost, cancel), coverage gaps and overdue verification reporting.

### Changed

- created_at is declared once on TimestampedRecord and stamped by the store on insert; domain modules no longer repeat the field or the value.

## [0.5.0] - 2023-12-22

### Added

- Quarantine cases with inspections, treatments, withholding periods, clearance and condemnation rules driving accession status; phytosanitary certificates gating international distribution shipment, with expiry and revocation.

### Changed

- Record primary key declared once in the base class; get-by-id/by-code unified in the store; repeated test scaffolding replaced by shared helpers.

## [0.4.0] - 2023-12-22

### Added

- Characterization and evaluation: trait definitions (quantitative unit/range or qualitative closed scale, core-trait flag), observations validated against the definition and linkable to a regeneration cycle, per-accession latest values, collection-wide trait statistics, and core-trait gap reporting.

### Changed

- Coded-record creation and validation imports unified across registry modules, deleting repeated patterns; duplication ceilings ratcheted down.

## [0.3.0] - 2023-12-22

### Added

- Regeneration grow-outs: plan/sow/establish/harvest lifecycle with plots, isolation rules by mating system, harvest population floors with recorded waivers, and a due list for low-stock or below-floor accessions.

### Changed

- Registry listings, donor/recipient mechanics, and record date rendering unified behind shared helpers, deleting the repeated per-module copies.

### Fixed

- Partial-write loop for owner-only exports; depleted lots accept no viability test; payment freezes after shipment.

## [0.2.3] - 2023-12-22

### Fixed

- README test commands no longer name a flag the CLI parser does not provide (docs-examples gate).

## [0.2.2] - 2023-12-22

### Fixed

- Payment and MTA state freeze on rejected/cancelled distribution requests; cancelling an approved request whose lot was discarded is refused atomically instead of resurrecting destroyed stock.
- Database, backup, restore, and export files are created owner-only (0600) from the first byte, with no chmod-after-write window.
- Dead helpers wired in or removed (request-by-code, count helpers, mission/accession totals in CLI show output; unused ordering helper deleted); direct renderer tests added.

## [0.2.1] - 2023-12-22

### Fixed

- Coverage and duplication gates restored after the distribution
  round: shared test fixtures, unified code-lookup/duplicate-check/
  insert-and-audit/listing patterns, and branch tests for
  recipients and distribution edges.

## [0.2.0] - 2023-12-22

### Added

- Recipients and distribution requests with a draft -> submitted ->
  approved -> shipped -> received lifecycle.
- Approval rules: viability floor with recorded waivers, quarantine
  and donor-agreement blocks, recipient suspension, seed deduction
  on approval and return on cancellation.
- Material transfer agreement and payment states gating shipment;
  fees in exact USD cents with derived totals.

### Fixed

- Pagination bounds validated in every listing (a negative limit no
  longer reaches SQLite as "unlimited").
- Integrity conflicts surface as typed errors, not tracebacks.
- Pre-existing database files are tightened to owner-only on open;
  failed backup/restore leaves no partial file; CSV exports are
  written owner-only.

## [0.1.0] - 2023-12-22

### Added

- Taxa registry with storage behaviour, mating system, and escaped search.
- Donors with agreement-status tracking; collecting missions with a
  permit-gated state machine.
- Accessions with provenance rules, quarantine, and reasoned
  deaccessioning (numbers are never reused).
- Storage chambers with per-type condition envelopes and capacity.
- Seed lots with placement rules (including recalcitrant-seed
  refusal in base chambers), splitting, recorded quantity
  adjustments, moves, and discarding.
- Viability testing from raw counts: germination and viable
  percentages, Wilson confidence intervals, retest scheduling, and
  due/overdue reporting.
- Collection reports, chamber utilisation, below-floor and
  without-lots listings, and the audit trail.
- CSV accession import (row savepoints, partial results reported as
  partial) and export; verified backup and restore.
- CLI with stable exit codes (0 answered, 1 negative/partial,
  2 unusable input) and `--json` on every command.
- Duplication measurement tool gated in CI with ratcheted ceilings.
