"""Viability analysis: trends, comparisons, and grouped summaries.

Scheduling (when the next test is due) lives in
:mod:`sementa.viability_stats`; this module interprets the series
of results already recorded -- whether viability is really falling,
whether two tests differ beyond sampling noise, and how groups of
tests compare when weighted by the seed actually tested.
"""

from __future__ import annotations

import dataclasses
import datetime
import math

from sementa import declarations, validation
from sementa.errors import ValidationError
from sementa.lots import get_lot
from sementa.records import record_from_row
from sementa.store import Store
from sementa.viability import ViabilityTest, list_tests


@dataclasses.dataclass(frozen=True)
class Trend:
    """Least-squares germination trend for one lot."""

    lot_id: int
    tests: int
    first_date: datetime.date | None
    last_date: datetime.date | None
    latest_percent: float | None
    slope_percent_per_year: float | None
    projected_floor_date: datetime.date | None
    classification: str

    def as_dict(self) -> dict[str, object]:
        return {
            "lot_id": self.lot_id,
            "tests": self.tests,
            "first_date": self.first_date.isoformat() if self.first_date else None,
            "last_date": self.last_date.isoformat() if self.last_date else None,
            "latest_percent": (
                round(self.latest_percent, 2) if self.latest_percent is not None else None
            ),
            "slope_percent_per_year": (
                round(self.slope_percent_per_year, 3)
                if self.slope_percent_per_year is not None
                else None
            ),
            "projected_floor_date": (
                self.projected_floor_date.isoformat() if self.projected_floor_date else None
            ),
            "classification": self.classification,
        }


def fit_trend(lot_id: int, tests: list[ViabilityTest]) -> Trend:
    """Fit germination against time; refuse to invent a slope.

    Fewer than two tests, or tests all on one date, carry no trend
    information and classify as ``insufficient_data`` rather than
    reporting a fabricated zero slope. The floor projection is the
    date the fitted line crosses the regeneration floor, only when
    the slope is genuinely negative.
    """
    ordered = sorted(tests, key=lambda test: (test.test_date, test.id))
    if len(ordered) < 2 or ordered[0].test_date == ordered[-1].test_date:
        latest = ordered[-1] if ordered else None
        return Trend(
            lot_id=lot_id,
            tests=len(ordered),
            first_date=ordered[0].test_date if ordered else None,
            last_date=latest.test_date if latest else None,
            latest_percent=latest.germination_percent if latest else None,
            slope_percent_per_year=None,
            projected_floor_date=None,
            classification="insufficient_data",
        )
    origin = ordered[0].test_date
    xs = [(test.test_date - origin).days / 365.25 for test in ordered]
    ys = [test.germination_percent for test in ordered]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    denominator = sum((x - mean_x) ** 2 for x in xs)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / denominator
    intercept = mean_y - slope * mean_x
    floor = declarations.REGENERATION_VIABILITY_FLOOR
    projected: datetime.date | None = None
    if slope < 0:
        crossing_years = (floor - intercept) / slope
        if crossing_years >= 0:
            projected = origin + datetime.timedelta(days=round(crossing_years * 365.25))
    latest_percent = ordered[-1].germination_percent
    if latest_percent < floor:
        classification = "below_floor"
    elif slope <= -2.0:
        classification = "declining_fast"
    elif slope < -0.5:
        classification = "declining"
    else:
        classification = "stable"
    return Trend(
        lot_id=lot_id,
        tests=len(ordered),
        first_date=origin,
        last_date=ordered[-1].test_date,
        latest_percent=latest_percent,
        slope_percent_per_year=slope,
        projected_floor_date=projected,
        classification=classification,
    )


def lot_trend(store: Store, lot_id: int) -> Trend:
    get_lot(store, lot_id)
    return fit_trend(lot_id, list_tests(store, lot_id=lot_id, limit=10000))


def declining_lots(
    store: Store, *, max_slope: float = -0.5, minimum_tests: int = 2
) -> list[dict[str, object]]:
    """Lots whose fitted trend falls faster than ``max_slope`` %/year.

    Tests are fetched in one query and grouped in Python; the fit
    itself is domain arithmetic, and per-lot queries would be N+1.
    """
    threshold = validation.require_number("max_slope", max_slope, minimum=-100.0, maximum=0.0)
    needed = validation.require_int("minimum_tests", minimum_tests, minimum=2, maximum=100)
    rows = store.fetch_all(
        "SELECT test.*, lot.code AS lot_code FROM viability_tests AS test"
        " JOIN seed_lots AS lot ON lot.id = test.lot_id"
        " WHERE lot.status IN ('available', 'reserved')"
        " ORDER BY test.lot_id, test.test_date, test.id"
    )
    grouped: dict[int, tuple[str, list[ViabilityTest]]] = {}
    for row in rows:
        code, tests = grouped.setdefault(int(row["lot_id"]), (str(row["lot_code"]), []))
        tests.append(record_from_row(ViabilityTest, row))
    findings: list[dict[str, object]] = []
    for lot_id, (code, tests) in grouped.items():
        if len(tests) < needed:
            continue
        trend = fit_trend(lot_id, tests)
        slope = trend.slope_percent_per_year
        if slope is not None and slope <= threshold:
            findings.append({"lot_code": code, **trend.as_dict()})
    findings.sort(key=lambda item: float(str(item["slope_percent_per_year"])))
    return findings


def seeds_needed(margin_percent: float, expected_percent: float = 90.0) -> int:
    """Sample size for a ±margin estimate at 95% confidence.

    Normal approximation to the binomial, rounded up: planning a
    test that must distinguish 85% from 90% needs far more seed
    than the customary 200, and this makes that cost explicit
    before seed is consumed.
    """
    margin = validation.require_number("margin_percent", margin_percent, minimum=0.1, maximum=50.0)
    expected = validation.require_number(
        "expected_percent", expected_percent, minimum=1.0, maximum=99.0
    )
    proportion = expected / 100.0
    exact = 1.96**2 * proportion * (1.0 - proportion) / (margin / 100.0) ** 2
    return math.ceil(exact)


def compare_tests(first: ViabilityTest, second: ViabilityTest) -> dict[str, object]:
    """Two-proportion z-test between two recorded tests.

    Answers "did viability really change, or is this sampling
    noise?" with the pooled standard error; ``significant`` is the
    two-sided 5% verdict, reported alongside the raw difference so
    a significant but trivial change stays visible as trivial.
    """
    pooled = (first.normal_seedlings + second.normal_seedlings) / (
        first.seeds_tested + second.seeds_tested
    )
    if pooled in (0.0, 1.0):
        z_score = 0.0
    else:
        standard_error = math.sqrt(
            pooled * (1.0 - pooled) * (1.0 / first.seeds_tested + 1.0 / second.seeds_tested)
        )
        difference = first.germination_percent - second.germination_percent
        z_score = (difference / 100.0) / standard_error
    p_value = math.erfc(abs(z_score) / math.sqrt(2.0))
    return {
        "first_test_id": first.id,
        "second_test_id": second.id,
        "first_percent": round(first.germination_percent, 2),
        "second_percent": round(second.germination_percent, 2),
        "difference_percent": round(second.germination_percent - first.germination_percent, 2),
        "z_score": round(z_score, 3),
        "p_value": round(p_value, 4),
        "significant_at_5_percent": p_value < 0.05,
    }


GROUPINGS = ("method", "purpose", "analyst", "storage_behaviour", "family")


def grouped_summary(store: Store, group_by: str) -> list[dict[str, object]]:
    """Test counts and seed-weighted germination per group.

    Weighting by seeds tested (not averaging percentages) keeps a
    50-seed test from counting as much as a 400-seed one. One
    literal query switches the grouping column on the bound
    parameter, so no identifier is ever interpolated.
    """
    if group_by not in GROUPINGS:
        raise ValidationError(f"group_by must be one of {list(GROUPINGS)}, got {group_by!r}")
    rows = store.query_dicts(
        """
        SELECT CASE ?
                 WHEN 'method' THEN test.method
                 WHEN 'purpose' THEN test.purpose
                 WHEN 'analyst' THEN test.analyst
                 WHEN 'storage_behaviour' THEN taxon.storage_behaviour
                 ELSE taxon.family
               END AS group_name,
               COUNT(*) AS tests,
               COUNT(DISTINCT test.lot_id) AS lots,
               SUM(test.seeds_tested) AS seeds_tested,
               SUM(test.normal_seedlings) AS normal_seedlings,
               SUM(test.dormant_seeds) AS dormant_seeds
        FROM viability_tests AS test
        JOIN seed_lots AS lot ON lot.id = test.lot_id
        JOIN accessions AS acc ON acc.id = lot.accession_id
        JOIN taxa AS taxon ON taxon.id = acc.taxon_id
        GROUP BY group_name ORDER BY group_name
        """,
        (group_by,),
    )
    summary: list[dict[str, object]] = []
    for row in rows:
        tested = int(str(row["seeds_tested"]))
        summary.append(
            {
                "group": row["group_name"],
                "tests": row["tests"],
                "lots": row["lots"],
                "seeds_tested": tested,
                "germination_percent": round(100.0 * int(str(row["normal_seedlings"])) / tested, 2),
                "dormant_percent": round(100.0 * int(str(row["dormant_seeds"])) / tested, 2),
            }
        )
    return summary
