"""Row-to-record mapping shared by every domain module.

Each entity is a frozen dataclass whose field names match its table
columns. This mapper converts a sqlite row to the dataclass using
the field type hints (int, float, str, date, and Optional forms),
so domain modules declare their record shape once instead of
hand-writing the same conversion per entity. A column that does not
match a field, or a value that cannot convert, fails loudly.
"""

import dataclasses
import datetime
import functools
import sqlite3
import types
import typing

from sementa.errors import StoreError

RecordT = typing.TypeVar("RecordT")


@dataclasses.dataclass(frozen=True)
class Record:
    """Base for entity dataclasses: the primary key and as_dict.

    Every entity table's first column is its integer id, declared
    here once. Entities with derived values name the properties in
    DERIVED (rendered, dates as ISO strings), or override
    derived_fields() when the mapping needs computation; as_dict
    merges the result over the plain field mapping.
    """

    id: int

    DERIVED: typing.ClassVar[tuple[str, ...]] = ()

    def __init_subclass__(cls, **kwargs: typing.Any) -> None:
        # Every entity is a frozen dataclass; declaring that once
        # here keeps the decorator off ~40 entity classes.
        super().__init_subclass__(**kwargs)
        dataclasses.dataclass(frozen=True)(cls)

    def derived_fields(self) -> dict[str, object]:
        rendered: dict[str, object] = {}
        for name in self.DERIVED:
            value = getattr(self, name)
            rendered[name] = value.isoformat() if isinstance(value, datetime.date) else value
        return rendered

    def as_dict(self) -> dict[str, object]:
        if not dataclasses.is_dataclass(self):
            raise StoreError(f"{type(self).__name__} is not a dataclass record")
        data = typing.cast(dict[str, object], dataclasses.asdict(self))
        # Dates render as ISO strings everywhere.
        rendered = {
            key: value.isoformat() if isinstance(value, datetime.date) else value
            for key, value in data.items()
        }
        rendered.update(self.derived_fields())
        return rendered


class TimestampedRecord(Record):
    """A record whose table carries a creation timestamp.

    Declared once here instead of in every entity; the store stamps
    ``created_at`` on insert for these tables, so domain modules
    neither declare the field nor supply the value.
    """

    created_at: str


def _convert(field: str, hint: object, value: object) -> object:
    if value is None:
        return None
    origin = typing.get_origin(hint)
    if origin is types.UnionType or origin is typing.Union:
        options = [option for option in typing.get_args(hint) if option is not type(None)]
        if len(options) == 1:
            return _convert(field, options[0], value)
        raise StoreError(f"unsupported type for field {field}: {hint!r}")
    if hint is int:
        return int(str(value))
    if hint is float:
        return float(str(value))
    if hint is str:
        return str(value)
    if hint is datetime.date:
        return datetime.date.fromisoformat(str(value))
    raise StoreError(f"unsupported type for field {field}: {hint!r}")


@functools.cache
def _hints(record_type: type[object]) -> dict[str, object]:
    return typing.cast(dict[str, object], typing.get_type_hints(record_type))


def record_from_row(record_type: type[RecordT], row: sqlite3.Row) -> RecordT:
    if not dataclasses.is_dataclass(record_type):
        raise StoreError(f"{record_type!r} is not a dataclass")
    hints = _hints(record_type)
    values: dict[str, object] = {}
    for field in dataclasses.fields(record_type):
        if field.name not in set(row.keys()):
            raise StoreError(f"row has no column for field {field.name}")
        values[field.name] = _convert(field.name, hints[field.name], row[field.name])
    return typing.cast(RecordT, record_type(**values))


def records_from_rows(record_type: type[RecordT], rows: list[sqlite3.Row]) -> list[RecordT]:
    return [record_from_row(record_type, row) for row in rows]


class BinomialName:
    """Genus/species/authority rendering shared by taxa and synonyms."""

    genus: str
    species: str
    authority: str

    @property
    def binomial(self) -> str:
        name = f"{self.genus} {self.species}"
        return f"{name} {self.authority}" if self.authority else name
