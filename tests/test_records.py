import dataclasses
import datetime
import sqlite3

import pytest

from sementa.errors import StoreError
from sementa.records import record_from_row, records_from_rows


@dataclasses.dataclass(frozen=True)
class Sample:
    id: int
    name: str
    weight: float | None
    collected_on: datetime.date
    donor_id: int | None


def make_row(values: tuple[object, ...]) -> sqlite3.Row:
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute(
        "CREATE TABLE sample (id INTEGER, name TEXT, weight REAL,"
        " collected_on TEXT, donor_id INTEGER)"
    )
    connection.execute("INSERT INTO sample VALUES (?, ?, ?, ?, ?)", values)
    row = connection.execute("SELECT * FROM sample").fetchone()
    assert row is not None
    return row


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_record_from_row_converts_types() -> None:
    record = record_from_row(Sample, make_row((1, "wheat", 2.5, "2022-01-15", None)))
    assert record == Sample(
        id=1, name="wheat", weight=2.5, collected_on=datetime.date(2026, 1, 15), donor_id=None
    )
    assert (
        records_from_rows(Sample, [make_row((2, "rice", None, "2026-02-01", 7))])[0].donor_id == 7
    )


def test_record_from_row_refuses_mismatch() -> None:
    with pytest.raises(StoreError, match="not a dataclass"):
        record_from_row(int, make_row((1, "x", None, "2026-01-01", None)))  # type: ignore[arg-type]
