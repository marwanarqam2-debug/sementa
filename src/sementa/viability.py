"""Viability testing: germination results, statistics, retest dates.

A test records counts, never percentages: percentages, confidence
intervals, and pass/fail derivations are computed here from the raw
counts so a stored result can always be re-derived and audited.
Scheduling and trend interpretation live in viability_stats and
viability_analysis; this module owns the recorded result itself.
"""

from __future__ import annotations

import dataclasses
import datetime
import math

from sementa import declarations, validation
from sementa.errors import ValidationError
from sementa.lots import get_lot, require_sample_lot
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister


@dataclasses.dataclass(frozen=True)
class ViabilityTest(TimestampedRecord):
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

    def derived_fields(self) -> dict[str, object]:
        low, high = self.germination_interval()
        return {
            "germination_percent": round(self.germination_percent, 2),
            "viable_percent": round(self.viable_percent, 2),
            "germination_ci95_low": round(low, 2),
            "germination_ci95_high": round(high, 2),
            "meets_distribution_floor": self.meets_distribution_floor,
        }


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


def sample_record_values(
    lot_id: int, test_date: datetime.date, analyst: str, notes: str
) -> dict[str, object]:
    """Fields every sampled test record shares, validated once.

    Viability and seed-health tests are both dated analyst records
    drawn from a lot; their method-specific counts are merged over
    this base by the recording module.
    """
    return {
        "lot_id": validation.require_int("lot_id", lot_id, minimum=1),
        "test_date": test_date.isoformat(),
        "analyst": validation.require_text("analyst", analyst, max_length=120),
        "notes": validation.optional_text("notes", notes, max_length=500),
    }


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
    tested_on = validation.parse_past_date("test_date", test_date, today)
    tested = validation.require_int("seeds_tested", seeds_tested, minimum=1)
    counts = {
        "normal_seedlings": validation.require_int("normal_seedlings", normal_seedlings, minimum=0),
        "abnormal_seedlings": validation.require_int(
            "abnormal_seedlings", abnormal_seedlings, minimum=0
        ),
        "dormant_seeds": validation.require_int("dormant_seeds", dormant_seeds, minimum=0),
        "dead_seeds": validation.require_int("dead_seeds", dead_seeds, minimum=0),
    }
    if sum(counts.values()) > tested:
        raise ValidationError(
            f"outcome counts sum to {sum(counts.values())}, more than" f" seeds_tested {tested}"
        )
    values = {
        **sample_record_values(lot_id, tested_on, analyst, notes),
        "method": validation.require_choice("method", method, declarations.TEST_METHODS),
        "purpose": validation.require_choice("purpose", purpose, declarations.TEST_PURPOSES),
        "replicates": validation.require_int("replicates", replicates, minimum=1, maximum=16),
        "seeds_tested": tested,
        **counts,
    }
    with store.transaction():
        lot = require_sample_lot(store, lot_id, tested)
        test_id = store.insert("viability_tests", values)
        store.audit(
            "viability.record",
            "viability_test",
            test_id,
            f"lot={lot.code} germination={100.0 * counts['normal_seedlings'] / tested:.1f}%",
        )
    return get_test(store, test_id)


get_test = make_getter("viability_tests", "viability test", ViabilityTest)


list_tests = make_lister(
    "viability_tests", ViabilityTest, "test_date DESC, id DESC", {"lot_id": None}
)


def latest_test(store: Store, lot_id: int) -> ViabilityTest | None:
    get_lot(store, lot_id)
    row = store.fetch_one(
        "SELECT * FROM viability_tests WHERE lot_id = ?"
        " ORDER BY test_date DESC, id DESC LIMIT 1",
        (lot_id,),
    )
    return record_from_row(ViabilityTest, row) if row is not None else None
