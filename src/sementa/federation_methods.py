"""Federation methods: what the exchange numbers mean, stated once.

Trust, scope, staleness, and conflict states are only useful if
every partner interprets them the same way. This module is the
single statement of those definitions, served through the CLI so
the explanation travels with the tool instead of living in a
memorandum nobody opens during an incident.

How to use these definitions in practice:

- Quote the trust rule in partner agreements wherever waivers
  are mentioned, so provisional limits surprise nobody.
- Use scope definitions when negotiating what a new node shares.
- Apply the stale threshold in weekly federation reviews, naming
  owners for silent active nodes.
- Cite the checksum rule when a package is refused, so partners
  recompute rather than resend blindly.
- Teach conflict states to new curators before their first docket.
- Keep schema versions in every package conversation; drift is
  cheaper to discuss than refused packages.
- Review scope entities whenever a partner requests widening.
- Keep trust decisions in node notes with dates and reasons.
- Quote conflict states exactly in partner correspondence.
- Treat heartbeat cadence as part of the exchange agreement.
- Record endpoint changes as events, not silent edits.
"""

from sementa import declarations
from sementa.store import Store


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind every federation report."""
    return {
        "trust": {
            "levels": list(declarations.FEDERATION_TRUST_LEVELS),
            "provisional": "conflicts resolved, never waived",
            "standard": "waivers allowed with recorded reasons",
            "full": "waivers allowed; habit reviewed at trust review",
        },
        "scope": {
            "levels": list(declarations.FEDERATION_SCOPES),
            "entities_by_scope": {
                scope: list(entities)
                for scope, entities in declarations.FEDERATION_SCOPE_ENTITIES.items()
            },
            "rule": "counted entities outside scope are refused at preparation",
        },
        "packages": {
            "directions": list(declarations.SYNC_DIRECTIONS),
            "statuses": list(declarations.SYNC_PACKAGE_STATUSES),
            "checksum": "sha256 hex digest, prefix optional, stored normalised",
            "schema": "packages ahead of local schema are refused until upgrade",
            "counts": "applied never exceeds declared, per entity",
        },
        "conflicts": {
            "states": list(declarations.SYNC_CONFLICT_STATES),
            "resolutions": list(declarations.SYNC_RESOLUTIONS),
            "blocking": "unresolved conflicts block application",
        },
        "staleness": {
            "stale_days": declarations.FEDERATION_STALE_DAYS,
            "apply_stale_days": declarations.FEDERATION_APPLY_STALE_DAYS,
            "reading": "active silence past threshold, or never heard from",
        },
        "entities": list(declarations.SYNC_ENTITY_KINDS),
        "node_statuses": list(declarations.FEDERATION_NODE_STATUSES),
    }
