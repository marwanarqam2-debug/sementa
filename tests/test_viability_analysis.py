import datetime
import pathlib

import pytest

from conftest import TODAY, make_viability_test
from sementa.cli import main
from sementa.errors import ValidationError
from sementa.store import Store
from sementa.viability import get_test
from sementa.viability_analysis import (
    compare_tests,
    declining_lots,
    grouped_summary,
    lot_trend,
    seeds_needed,
)
from sementa.viability_stats import retest_forecast


@pytest.fixture()
def lot_id(seeded_ids: dict[str, int]) -> int:
    return seeded_ids["lot"]


def seed_series(store: Store, lot_id: int) -> None:
    # 98% in 2022 falling to 88% in 2022: about -2.5 points a year.
    for year, normal in ((2022, 196), (2024, 186), (2026, 176)):
        make_viability_test(store, lot_id, test_date=f"{year}-05-01", normal_seedlings=normal)


def test_trend_fits_decline_and_projects_floor(store: Store, lot_id: int) -> None:
    seed_series(store, lot_id)
    trend = lot_trend(store, lot_id)
    assert trend.tests == 3
    assert trend.latest_percent == 88.0
    assert trend.slope_percent_per_year == pytest.approx(-2.5, abs=0.05)
    assert trend.classification == "declining_fast"
    assert trend.projected_floor_date is not None
    assert trend.projected_floor_date.year in (2027, 2028)
    assert trend.as_dict()["classification"] == "declining_fast"


def test_trend_refuses_to_invent_slope(store: Store, lot_id: int) -> None:
    empty = lot_trend(store, lot_id)
    assert empty.classification == "insufficient_data"
    assert empty.slope_percent_per_year is None
    assert empty.as_dict()["latest_percent"] is None
    make_viability_test(store, lot_id, normal_seedlings=160)
    single = lot_trend(store, lot_id)
    assert single.tests == 1 and single.latest_percent == 80.0
    assert single.classification == "insufficient_data"


def test_declining_lots_filters_by_slope(store: Store, lot_id: int) -> None:
    seed_series(store, lot_id)
    findings = declining_lots(store)
    assert [row["lot_code"] for row in findings] == ["LOT-1"]
    assert declining_lots(store, max_slope=-3.0) == []
    assert declining_lots(store, minimum_tests=4) == []
    with pytest.raises(ValidationError):
        declining_lots(store, max_slope=1.0)


def test_seeds_needed_grows_as_margin_shrinks() -> None:
    coarse = seeds_needed(5.0, 90.0)
    fine = seeds_needed(2.0, 90.0)
    assert coarse == 139
    assert fine > 6 * coarse
    # Near 50% the binomial variance is largest, so plan for more seed.
    assert seeds_needed(5.0, 50.0) > coarse
    with pytest.raises(ValidationError):
        seeds_needed(0.0)


def test_compare_tests_significance(store: Store, lot_id: int) -> None:
    first_id = make_viability_test(store, lot_id, test_date="2025-05-01", normal_seedlings=196)
    second_id = make_viability_test(store, lot_id, normal_seedlings=160)
    result = compare_tests(get_test(store, first_id), get_test(store, second_id))
    assert result["difference_percent"] == -18.0
    assert result["significant_at_5_percent"] is True
    assert float(str(result["p_value"])) < 0.001
    same = compare_tests(get_test(store, first_id), get_test(store, first_id))
    assert same["difference_percent"] == 0.0
    assert same["significant_at_5_percent"] is False


def test_grouped_summary_weights_by_seed(store: Store, lot_id: int) -> None:
    make_viability_test(store, lot_id, normal_seedlings=180, dormant_seeds=10)
    make_viability_test(
        store,
        lot_id,
        test_date="2026-05-20",
        seeds_tested=100,
        normal_seedlings=50,
        method="tetrazolium",
        analyst="other-lab",
    )
    by_method = grouped_summary(store, "method")
    germination = next(row for row in by_method if row["group"] == "germination")
    assert germination["germination_percent"] == 90.0
    assert germination["dormant_percent"] == 5.0
    assert germination["seeds_tested"] == 200
    analysts = {row["group"] for row in grouped_summary(store, "analyst")}
    assert analysts == {"lab", "other-lab"}
    assert grouped_summary(store, "family")[0]["group"] == "Poaceae"
    with pytest.raises(ValidationError, match="group_by"):
        grouped_summary(store, "lot_id; DROP TABLE seed_lots")


def test_retest_forecast_buckets(store: Store, lot_id: int) -> None:
    forecast = retest_forecast(store, months=12, today=TODAY)
    assert forecast[0] == {"period": "untested", "lots_due": 1}
    assert forecast[1] == {"period": "overdue", "lots_due": 0}
    # 92% orthodox: five-year interval, due May 2031, outside a year.
    make_viability_test(store, lot_id, normal_seedlings=184)
    near = retest_forecast(store, months=12, today=TODAY)
    assert near[0]["lots_due"] == 0 and len(near) == 2
    wide = retest_forecast(store, months=60, today=TODAY)
    assert {"period": "2031-05", "lots_due": 1} in wide
    overdue = retest_forecast(store, months=12, today=datetime.date(2032, 1, 1))
    assert overdue[1] == {"period": "overdue", "lots_due": 1}
    with pytest.raises(ValidationError):
        retest_forecast(store, months=0, today=TODAY)


def test_viability_statistics_cli(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(tmp_path / "collection.db")
    assert main(["--db", db, "--actor", "curator", "init"]) == 0
    capsys.readouterr()
    sizing = main(["--db", db, "--json", "viability", "sample-size", "--margin-percent", "5"])
    assert sizing == 0
    assert '"seeds_needed": 139' in capsys.readouterr().out
    assert main(["--db", db, "viability", "declining"]) == 0
    assert main(["--db", db, "viability", "forecast", "--months", "6"]) == 0
    assert main(["--db", db, "viability", "summary", "--group-by", "purpose"]) == 0
