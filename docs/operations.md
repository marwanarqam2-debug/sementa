# Operations guide

Global options come before the command: `--db PATH` (default
`sementa.db`), `--actor NAME` (recorded in the audit trail), and
`--json` for machine-readable output. Exit codes: `0` answered,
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

## Viability monitoring

Record tests from raw counts (`viability record`); percentages and
confidence intervals are derived. `viability due` lists untested
and overdue lots (exit 1 when any are due) so it can drive a
scheduled job. `report below-floor` lists lots whose latest
germination fell under the 85% regeneration floor.

## Routine checks

- `report summary` — headline counts, untested lots, due retests.
- `report chambers` — utilisation per chamber.
- `report without-lots` — active accessions with no live seed.
- `audit --entity seed_lot` — who changed what, in order.

## Import, export, backup

`export` writes accessions as CSV; `import FILE --donor-id ID`
imports with per-row errors reported by line and a partial result
exiting 1. Taxa must already exist; import never invents them.
`backup DEST` snapshots the database; `restore SRC DEST` verifies
integrity and refuses to overwrite.
