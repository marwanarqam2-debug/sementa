# Changelog

All notable changes to Sementa are recorded here. The format follows
Keep a Changelog, and versions follow semantic versioning.

## [Unreleased]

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
