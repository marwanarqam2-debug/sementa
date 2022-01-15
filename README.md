# Sementa

Sementa is a command-line operations system for seed banks and plant
genetic resources collections. It tracks taxa, donors, collecting
missions, accessions, storage chambers, seed lots, and viability
(germination) testing, with an audit trail for every mutation.

The database is a single SQLite file created with owner-only
permissions. Sementa has no runtime dependencies beyond the Python
3.10+ standard library.

## Quick start

```bash
sementa --db collection.db --actor curator init
sementa --db collection.db --actor curator taxon add \
  --genus Triticum --species aestivum --family Poaceae
sementa --db collection.db --actor curator accession add \
  --number ACC-0001 --taxon-id 1 --acquisition-date 2022-01-15
sementa --db collection.db report summary
```

Every command accepts `--json` for machine-readable output. Exit
codes are stable: `0` answered, `1` negative or partial answer,
`2` unusable input or environment.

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
