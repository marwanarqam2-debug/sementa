"""Append-only schema migrations, assembled by era.

Migrations are never edited after release: a correction is a new
migration. The store checks contiguity (versions 1..N with no gaps)
before applying anything, and applies each migration atomically.
The tuples live in era modules (foundation, operations, recent,
expansion, current)
so no single file carries the whole history; this module is the
one assembly point the store reads.
"""

from sementa.schema_current import CURRENT_MIGRATIONS
from sementa.schema_latest import LATEST_MIGRATIONS
from sementa.schema_expansion import EXPANSION_MIGRATIONS
from sementa.schema_foundation import FOUNDATION_MIGRATIONS
from sementa.schema_operations import OPERATIONS_MIGRATIONS
from sementa.schema_recent import RECENT_MIGRATIONS
from sementa.schema_types import Migration

__all__ = ["MIGRATIONS", "Migration", "check_contiguous"]

MIGRATIONS: tuple[Migration, ...] = (
    FOUNDATION_MIGRATIONS
    + OPERATIONS_MIGRATIONS
    + RECENT_MIGRATIONS
    + EXPANSION_MIGRATIONS
    + CURRENT_MIGRATIONS
    + LATEST_MIGRATIONS
)


def check_contiguous(migrations: tuple[Migration, ...] = MIGRATIONS) -> None:
    """Refuse a migration list with gaps, duplicates, or reordering."""
    versions = [version for version, _name, _statements in migrations]
    if versions != list(range(1, len(versions) + 1)):
        raise ValueError(f"migration versions must be contiguous from 1: {versions}")
