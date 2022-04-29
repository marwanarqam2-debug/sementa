"""Retest scheduling and the coming lab workload.

Recording a test lives in :mod:`sementa.viability`; interpreting a
series of results lives in :mod:`sementa.viability_analysis`. This
module answers when each lot must be tested again: intervals follow
genebank practice, shortening as viability falls toward the
regeneration floor, with recalcitrant material monitored far more
often than orthodox seed in a base chamber.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.store import Store
from sementa.viability import ViabilityTest


def retest_interval_years(germination_percent: float, storage_behaviour: str) -> float:
    """Years until the next monitoring test is due.

    Orthodox seed in good storage is monitored on a decadal rhythm
    while viability is high; the interval compresses sharply as
    germination approaches the regeneration floor, and recalcitrant
    material never waits more than a year.
    """
    if storage_behaviour == "recalcitrant":
        return 0.5 if germination_percent < 90.0 else 1.0
    if germination_percent >= 95.0:
        return 10.0
    if germination_percent >= 90.0:
        return 5.0
    if germination_percent >= declarations.REGENERATION_VIABILITY_FLOOR:
        return 2.0
    return 1.0


def retest_due_date(test: ViabilityTest, storage_behaviour: str) -> datetime.date:
    years = retest_interval_years(test.germination_percent, storage_behaviour)
    return test.test_date + datetime.timedelta(days=round(years * 365.25))


@dataclasses.dataclass(frozen=True)
class RetestDue:
    lot_id: int
    lot_code: str
    accession_number: str
    last_test_date: datetime.date | None
    germination_percent: float | None
    due_date: datetime.date | None
    overdue_days: int | None

    def as_dict(self) -> dict[str, object]:
        return {
            "lot_id": self.lot_id,
            "lot_code": self.lot_code,
            "accession_number": self.accession_number,
            "last_test_date": self.last_test_date.isoformat() if self.last_test_date else None,
            "germination_percent": (
                round(self.germination_percent, 2) if self.germination_percent is not None else None
            ),
            "due_date": self.due_date.isoformat() if self.due_date else None,
            "overdue_days": self.overdue_days,
        }


# The latest viability test for the lot aliased ``lot``: one home
# for the supersession rule every latest-test report relies on.
_LATEST_TEST_ID = """(
            SELECT t.id FROM viability_tests AS t
            WHERE t.lot_id = lot.id
            ORDER BY t.test_date DESC, t.id DESC LIMIT 1
        )"""


_LATEST_ROWS_QUERY = (
    """
SELECT lot.id AS lot_id, lot.code AS lot_code,
       acc.number AS accession_number,
       taxon.storage_behaviour AS storage_behaviour,
       test.test_date AS test_date,
       test.normal_seedlings AS normal_seedlings,
       test.seeds_tested AS seeds_tested
FROM seed_lots AS lot
JOIN accessions AS acc ON acc.id = lot.accession_id
JOIN taxa AS taxon ON taxon.id = acc.taxon_id
LEFT JOIN viability_tests AS test ON test.id = """
    + _LATEST_TEST_ID
    + """
WHERE lot.status IN ('available', 'reserved')
  AND acc.status != 'deaccessioned'
ORDER BY lot.code, lot.id
"""
)


def _latest_test_rows(store: Store) -> list[dict[str, object]]:
    """Live lots joined to their latest test, one set-based query."""
    return store.query_dicts(_LATEST_ROWS_QUERY)


def _due_entry(row: dict[str, object], today: datetime.date) -> RetestDue:
    last = datetime.date.fromisoformat(str(row["test_date"]))
    percent = 100.0 * int(str(row["normal_seedlings"])) / int(str(row["seeds_tested"]))
    interval = retest_interval_years(percent, str(row["storage_behaviour"]))
    due_date = last + datetime.timedelta(days=round(interval * 365.25))
    return RetestDue(
        lot_id=int(str(row["lot_id"])),
        lot_code=str(row["lot_code"]),
        accession_number=str(row["accession_number"]),
        last_test_date=last,
        germination_percent=percent,
        due_date=due_date,
        overdue_days=(today - due_date).days,
    )


def lots_due_for_retest(
    store: Store, *, today: datetime.date | None = None, include_untested: bool = True
) -> list[RetestDue]:
    """Live lots whose monitoring test is due or overdue, worst first."""
    effective_today = validation.resolve_today(today)
    due: list[RetestDue] = []
    for row in _latest_test_rows(store):
        if row["test_date"] is None:
            if include_untested:
                due.append(
                    RetestDue(
                        lot_id=int(str(row["lot_id"])),
                        lot_code=str(row["lot_code"]),
                        accession_number=str(row["accession_number"]),
                        last_test_date=None,
                        germination_percent=None,
                        due_date=None,
                        overdue_days=None,
                    )
                )
            continue
        entry = _due_entry(row, effective_today)
        if entry.due_date is not None and entry.due_date <= effective_today:
            due.append(entry)
    # Untested lots first (unknown viability is the worst state), then
    # most overdue first.
    due.sort(key=lambda item: (item.overdue_days is not None, -(item.overdue_days or 0)))
    return due


def retest_forecast(
    store: Store, *, months: int = 12, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Retests falling due per calendar month, overdue bucket first.

    Planning lab capacity needs the shape of the coming year, not
    just today's overdue list: each live tested lot contributes its
    next due date to exactly one bucket, untested lots are counted
    separately because they are due immediately, not in a month.
    """
    horizon = validation.require_int("months", months, minimum=1, maximum=60)
    effective_today = validation.resolve_today(today)
    buckets: dict[str, int] = {}
    untested = 0
    for row in _latest_test_rows(store):
        if row["test_date"] is None:
            untested += 1
            continue
        entry = _due_entry(row, effective_today)
        if entry.due_date is None:  # pragma: no cover - tested rows derive one
            continue
        if entry.due_date <= effective_today:
            buckets["overdue"] = buckets.get("overdue", 0) + 1
            continue
        month_offset = (entry.due_date.year - effective_today.year) * 12 + (
            entry.due_date.month - effective_today.month
        )
        if month_offset < horizon:
            key = entry.due_date.strftime("%Y-%m")
            buckets[key] = buckets.get(key, 0) + 1
    forecast: list[dict[str, object]] = [
        {"period": "untested", "lots_due": untested},
        {"period": "overdue", "lots_due": buckets.get("overdue", 0)},
    ]
    forecast.extend(
        {"period": period, "lots_due": count}
        for period, count in sorted(buckets.items())
        if period != "overdue"
    )
    return forecast


_BELOW_FLOOR_QUERY = (
    """
SELECT lot.id AS lot_id, lot.code AS lot_code,
       acc.number AS accession_number,
       test.test_date AS test_date,
       test.normal_seedlings AS normal_seedlings,
       test.seeds_tested AS seeds_tested
FROM seed_lots AS lot
JOIN accessions AS acc ON acc.id = lot.accession_id
JOIN viability_tests AS test ON test.id = """
    + _LATEST_TEST_ID
    + """
WHERE lot.status IN ('available', 'reserved')
  AND acc.status != 'deaccessioned'
  AND 100.0 * test.normal_seedlings / test.seeds_tested < ?
ORDER BY 100.0 * test.normal_seedlings / test.seeds_tested, lot.code
"""
)


def lots_below_viability_floor(
    store: Store, floor: float = declarations.REGENERATION_VIABILITY_FLOOR
) -> list[dict[str, object]]:
    """Live lots whose latest test fell below the regeneration floor."""
    rows = store.fetch_all(_BELOW_FLOOR_QUERY, (floor,))
    return [
        {
            "lot_id": int(row["lot_id"]),
            "lot_code": str(row["lot_code"]),
            "accession_number": str(row["accession_number"]),
            "last_test_date": str(row["test_date"]),
            "germination_percent": round(
                100.0 * int(row["normal_seedlings"]) / int(row["seeds_tested"]), 2
            ),
        }
        for row in rows
    ]
