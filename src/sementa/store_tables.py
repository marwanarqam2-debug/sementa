"""The closed table registry the store interpolates identifiers from.

Split from store.py so the allowlist has one obvious home. The
set is derived from the migrations themselves: the schema is the
single home for which tables exist, and a hand-kept copy of a
hundred names only ever drifted from it.
"""

import re

from sementa.schema import MIGRATIONS

# Identifiers cannot be bound parameters, so table names interpolated
# by the helpers below must come from this closed set; anything else
# is refused, never interpolated. A table joins the set by existing
# in a migration, in the same commit that creates it.
KNOWN_TABLES: frozenset[str] = frozenset(
    table
    for _number, _name, statements in MIGRATIONS
    for statement in statements
    for table in re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)", statement)
)

# Tables whose rows carry a creation timestamp (see
# records.TimestampedRecord); insert() stamps it when the caller
# did not supply one, so the value is generated in exactly one place.
TIMESTAMPED_TABLES: frozenset[str] = KNOWN_TABLES - {
    "access_policy",
    "distribution_items",
    "grow_out_plots",
    "trait_scale_values",
    "quarantine_inspections",
    "quarantine_treatments",
}
