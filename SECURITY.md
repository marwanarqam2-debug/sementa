# Security

## Actor attribution, not authentication

Every mutation records an actor (`--actor`, default `local`) in the
audit trail. This is attribution for operational accountability: it
records who the operator said they were. Sementa does not
authenticate actors, and anyone with write access to the database
file can write as any actor. Deployments that need authentication
must put the database behind OS accounts or a service layer that
enforces identity before invoking the CLI.

## Database and backups

- The database file and backups are created owner-only (`0600`).
- Restore verifies SQLite integrity and the presence of a Sementa
  schema version before writing, and never overwrites an existing
  destination.
- All SQL values are bound parameters. Identifiers (table/column
  names) come only from closed allowlists in `store.py`; the single
  audited `S608` ruff ignore covers that module.
- LIKE search wildcards are escaped, so search text cannot widen a
  query.

## Dependency date cap

Every dependency, direct and transitive, is capped at a release from
December 2024 or earlier. `pyproject.toml` sets
`exclude-newer = "2024-12-31"` for uv, version ranges are capped at
their last pre-2025 lines, and `uv.lock` is committed. CI installs
from the locked set and runs `pip-audit`. Sementa itself has no
runtime dependencies beyond the Python standard library, so the
shipped surface is the interpreter.

This freeze is deliberate policy; it means security fixes published
after 2024 in dev-only tooling are not taken until the cap is
revisited. A named dev-only advisory whose only fix is post-2024
may be documented here as an exception; shipped dependencies audit
strict with no suppressions. There are currently no exceptions.

## Reporting

Report suspected vulnerabilities to the maintainer named in
`pyproject.toml`. Please include the Sementa version
(`sementa --version`) and a reproduction against a scratch database,
never a production collection file.
