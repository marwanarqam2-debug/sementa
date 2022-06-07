# Architecture

## Layers

1. **Declarations** (`declarations.py`) — closed vocabularies for
   every status/type field. The schema mirrors them in CHECK
   constraints and the CLI builds choices from them, so a value
   cannot exist in one layer and be unknown in another.
2. **Store** (`store.py`, `schema.py`, `records.py`) — SQLite
   persistence. Append-only, contiguity-checked migrations applied
   atomically. `transaction()` issues `BEGIN IMMEDIATE`; nested
   calls join the outer transaction. Values are always bound
   parameters; identifiers pass a closed allowlist.
3. **Domain** (`taxa.py`, `donors.py`, `missions.py`,
   `accessions.py`, `chambers.py`, `lots.py`, `viability.py`,
   `reports.py`, `transfer.py`) — entities as frozen dataclasses,
   cross-entity rules, state machines, derivations. Check-then-write
   rules re-read inside the write lock.
4. **CLI** (`cli.py`, `cli_*.py`, `cli_support.py`, `render.py`) —
   parse, call, format. Each group declares its parser as a spec
   string and its handler as a dispatch table in `cli_support`
   terms; renderers never derive and handlers never contain rules.

## Invariants

- Every mutation is audited with a non-blank actor, inside the same
  transaction as the mutation.
- Accession numbers and entity codes are unique and never reused;
  deaccessioning and discarding are recorded states, not deletes.
- Quantities change only through recorded adjustments, splits, and
  (later) distributions, each with a reason or a counterpart record.
- Viability percentages are derived from stored raw counts, never
  stored themselves, so results can always be re-derived.
- Reports aggregate in SQL; Python only shapes rows and applies
  domain rules (such as retest intervals) that are not aggregation.

## Data and egress

The database is a single SQLite file (owner-only permissions).
Data leaves the system only through explicit commands: CSV export,
backup, and restore. There is no network access, telemetry, or
background process. Logs are the audit trail inside the database;
the CLI writes only its answer to stdout and errors to stderr.
