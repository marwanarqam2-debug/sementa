"""Latest schema era: migrations 32 onward, assembled by range.

Split from schema_current.py when the current era filled, then
split again by migration range so no single file carries the
whole era; migrations stay append-only and assembled in order
here for schema.py.
"""

from sementa.schema_migrations_32_39 import MIGRATIONS_32_39
from sementa.schema_migrations_40_46 import MIGRATIONS_40_46
from sementa.schema_migrations_47_52 import MIGRATIONS_47_52
from sementa.schema_migrations_53_55 import MIGRATIONS_53_55
from sementa.schema_migrations_56_58 import MIGRATIONS_56_58
from sementa.schema_migrations_59 import MIGRATIONS_59
from sementa.schema_types import Migration

LATEST_MIGRATIONS: tuple[Migration, ...] = (
    MIGRATIONS_32_39
    + MIGRATIONS_40_46
    + MIGRATIONS_47_52
    + MIGRATIONS_53_55
    + MIGRATIONS_56_58
    + MIGRATIONS_59
)
