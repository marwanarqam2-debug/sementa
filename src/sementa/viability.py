"""Viability testing: germination results, statistics, retest dates.

A test records counts, never percentages: percentages, confidence
intervals, and pass/fail derivations are computed here from the raw
counts so a stored result can always be re-derived and audited.
Retest scheduling follows genebank practice: the interval shortens
as viability falls toward the regeneration floor, and recalcitrant
material is monitored far more often than orthodox seed in a base
chamber.
"""

from __future__ import annotations

import dataclasses
import datetime
import math
import sqlite3

from sementa import declarations
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.store import Store, utc_now
from sementa.validation import optional_text, parse_date, require_choice, require_int, require_text


@dataclasses.dataclass(frozen=True)
class ViabilityTest:
    id: int
    lot_id: int
    test_date: datetime.date
    method: str
    purpose: str
    replicates: int
    seeds_tested: int
    normal_seedlings: int
    abnormal_seedlings: int
    dormant_seeds: int
    dead_seeds: int
    analyst: str
    notes: str
    created_at: str

    @property
    def germination_percent(self) -> float:
        return 100.0 * self.normal_seedlings / self.seeds_tested

    @property
    def viable_percent(self) -> float:
        """Normal seedlings plus dormant seed: alive, if not yet awake."""
        return 100.0 * (self.normal_seedlings + self.dormant_seeds) / self.seeds_tested

    @property
    def unaccounted_seeds(self) -> int:
        counted = (
            self.normal_seedlings + self.abnormal_seedlings + self.dormant_seeds + self.dead_seeds
        )
        return self.seeds_tested - counted

    def germination_interval(self, z: float = 1.96) -> tuple[float, float]:
        """Wilson score interval for the germination proportion, in percent."""
        return wilson_interval(self.normal_seedlings, self.seeds_tested, z)

    @property
    def meets_distribution_floor(self) -> bool:
        return self.germination_percent >= declarations.DISTRIBUTION_VIABILITY_FLOOR

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["test_date"] = self.test_date.isoformat()
        low, high = self.germination_interval()
        data["germination_percent"] = round(self.germination_percent, 2)
        data["viable_percent"] = round(self.viable_percent, 2)
        data["germination_ci95_low"] = round(low, 2)
        data["germination_ci95_high"] = round(high, 2)
        data["meets_distribution_floor"] = self.meets_distribution_floor
        return data


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson interval in percent; behaves at 0% and 100% unlike Wald."""
    if trials <= 0:
        raise ValidationError("trials must be positive")
    if successes < 0 or successes > trials:
        raise ValidationError("successes must be between 0 and trials")
    proportion = successes / trials
    denominator = 1.0 + z * z / trials
    centre = (proportion + z * z / (2 * trials)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / trials + z * z / (4 * trials * trials))
        / denominator
    )
    return max(0.0, (centre - margin) * 100.0), min(100.0, (centre + margin) * 100.0)


def _from_row(row: sqlite3.Row) -> ViabilityTest:
    return ViabilityTest(
        id=int(row["id"]),
        lot_id=int(row["lot_id"]),
        test_date=datetime.date.fromisoformat(str(row["test_date"])),
        method=str(row["method"]),
        purpose=str(row["purpose"]),
        replicates=int(row["replicates"]),
        seeds_tested=int(row["seeds_tested"]),
        normal_seedlings=int(row["normal_seedlings"]),
        abnormal_seedlings=int(row["abnormal_seedlings"]),
        dormant_seeds=int(row["dormant_seeds"]),
        dead_seeds=int(row["dead_seeds"]),
        analyst=str(row["analyst"]),
        notes=str(row["notes"]),
        created_at=str(row["created_at"]),
    )


def record_test(
    store: Store,
    *,
    lot_id: int,
    test_date: str,
    seeds_tested: int,
    normal_seedlings: int,
    replicates: int = 4,
    abnormal_seedlings: int = 0,
    dormant_seeds: int = 0,
    dead_seeds: int = 0,
    method: str = "germination",
    purpose: str = "monitoring",
    analyst: str,
    notes: str = "",
    today: datetime.date | None = None,
) -> ViabilityTest:
    tested_on = parse_date("test_date", test_date)
    effective_today = today if today is not None else datetime.date.today()
    if tested_on > effective_today:
        raise ValidationError(f"test_date {tested_on} is in the future")
    tested = require_int("seeds_tested", seeds_tested, minimum=1)
    counts = {
        "normal_seedlings": require_int("normal_seedlings", normal_seedlings, minimum=0),
        "abnormal_seedlings": require_int("abnormal_seedlings", abnormal_seedlings, minimum=0),
        "dormant_seeds": require_int("dormant_seeds", dormant_seeds, minimum=0),
        "dead_seeds": require_int("dead_seeds", dead_seeds, minimum=0),
    }
    if sum(counts.values()) > tested:
        raise ValidationError(
            f"outcome counts sum to {sum(counts.values())}, more than" f" seeds_tested {tested}"
        )
    values = {
        "lot_id": require_int("lot_id", lot_id, minimum=1),
        "test_date": tested_on.isoformat(),
        "method": require_choice("method", method, declarations.TEST_METHODS),
        "purpose": require_choice("purpose", purpose, declarations.TEST_PURPOSES),
        "replicates": require_int("replicates", replicates, minimum=1, maximum=16),
        "seeds_tested": tested,
        **counts,
        "analyst": require_text("analyst", analyst, max_length=120),
        "notes": optional_text("notes", notes, max_length=500),
        "created_at": utc_now(),
    }
    with store.transaction():
        lot = get_lot(store, lot_id)
        if lot.status == "discarded":
            raise RuleRefusedError(f"lot {lot.code} is discarded and cannot be tested")
        if tested > lot.quantity_seeds and lot.quantity_seeds > 0:
            raise ValidationError(
                f"seeds_tested {tested} exceeds lot {lot.code} quantity" f" {lot.quantity_seeds}"
            )
        test_id = store.insert("viability_tests", values)
        store.audit(
            "viability.record",
            "viability_test",
            test_id,
            f"lot={lot.code} germination={100.0 * counts['normal_seedlings'] / tested:.1f}%",
        )
    return get_test(store, test_id)


def get_test(store: Store, test_id: int) -> ViabilityTest:
    return _from_row(store.require_row("viability test", "viability_tests", test_id))


def list_tests(
    store: Store, *, lot_id: int | None = None, limit: int = 500, offset: int = 0
) -> list[ViabilityTest]:
    rows = store.fetch_all(
        "SELECT * FROM viability_tests WHERE (? IS NULL OR lot_id = ?)"
        " ORDER BY test_date DESC, id DESC LIMIT ? OFFSET ?",
        (lot_id, lot_id, limit, offset),
    )
    return [_from_row(row) for row in rows]


def latest_test(store: Store, lot_id: int) -> ViabilityTest | None:
    get_lot(store, lot_id)
    row = store.fetch_one(
        "SELECT * FROM viability_tests WHERE lot_id = ?"
        " ORDER BY test_date DESC, id DESC LIMIT 1",
        (lot_id,),
    )
    return _from_row(row) if row is not None else None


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


def lots_due_for_retest(
    store: Store, *, today: datetime.date | None = None, include_untested: bool = True
) -> list[RetestDue]:
    """Live lots whose monitoring test is due or overdue, worst first.

    One set-based query joins each lot to its latest test; the due
    arithmetic then runs per lot in Python because the interval rule
    is domain logic, not aggregation.
    """
    effective_today = today if today is not None else datetime.date.today()
    rows = store.fetch_all(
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
        LEFT JOIN viability_tests AS test ON test.id = (
            SELECT t.id FROM viability_tests AS t
            WHERE t.lot_id = lot.id
            ORDER BY t.test_date DESC, t.id DESC LIMIT 1
        )
        WHERE lot.status IN ('available', 'reserved')
          AND acc.status != 'deaccessioned'
        ORDER BY lot.code, lot.id
        """
    )
    due: list[RetestDue] = []
    for row in rows:
        if row["test_date"] is None:
            if include_untested:
                due.append(
                    RetestDue(
                        lot_id=int(row["lot_id"]),
                        lot_code=str(row["lot_code"]),
                        accession_number=str(row["accession_number"]),
                        last_test_date=None,
                        germination_percent=None,
                        due_date=None,
                        overdue_days=None,
                    )
                )
            continue
        last = datetime.date.fromisoformat(str(row["test_date"]))
        percent = 100.0 * int(row["normal_seedlings"]) / int(row["seeds_tested"])
        interval = retest_interval_years(percent, str(row["storage_behaviour"]))
        due_date = last + datetime.timedelta(days=round(interval * 365.25))
        if due_date <= effective_today:
            due.append(
                RetestDue(
                    lot_id=int(row["lot_id"]),
                    lot_code=str(row["lot_code"]),
                    accession_number=str(row["accession_number"]),
                    last_test_date=last,
                    germination_percent=percent,
                    due_date=due_date,
                    overdue_days=(effective_today - due_date).days,
                )
            )
    # Untested lots first (unknown viability is the worst state), then
    # most overdue first.
    due.sort(key=lambda item: (item.overdue_days is not None, -(item.overdue_days or 0)))
    return due
