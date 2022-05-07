# Security

## Actor attribution, roles, and authentication

Every mutation records an actor (`--actor`, default `local`) in the
audit trail. Operators can be enrolled with roles: viewer (read
only), technician (day-to-day mutation), curator (mutation plus
privileged decisions), and admin (curator plus operator
administration). Privileged decisions include approving or
rejecting distribution, cancelling an approved request, waiving
payment, clearing or condemning quarantine, discarding a lot,
voiding an invoice, and deaccessioning an accession. A known
viewer's or suspended operator's role binds as soon as they are
enrolled. An admin can also enable strict-actor mode, stored in
the database: then `--actor` must be an enrolled active operator
code for reads and mutations alike, and segregation of duties
applies — a distribution approver cannot be the request creator,
and a quarantine clearer cannot be the case opener, with the
creator read from the audit trail and missing evidence failing
closed. `--strict-actor` adds that strictness for one invocation;
it can never switch stored policy off.

None of this is authentication. Sementa does not verify that the
person invoking the CLI is the named operator, and anyone with
write access to the database file can write as any actor, enrol
operators, or switch strict mode off. Roles stop honest mistakes
and casual misuse inside the CLI and make the audit trail mean
something when identity is supplied from outside. Deployments
that need authentication must put the database behind OS
accounts or a service layer that supplies `--actor` from a
verified identity and denies direct file access. There is no
in-CLI recovery back door if every admin is locked out: recovery
is restoring a backup or direct SQL by the file owner, both of
which already imply full control of the collection file.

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
