"""Shared economics helpers: tariffs, unit rates, leg totals."""

import pytest

from sementa import validation
from sementa.errors import ValidationError


def test_tariff_absent_stays_absent() -> None:
    assert validation.tariff("bench_cents_per_bench_day", None) is None
    assert validation.tariff("colony_cents_per_day", None) is None
    assert validation.tariff("water_cents_per_m3", None) is None


def test_tariff_stated_zero_is_priced_zero() -> None:
    assert validation.tariff("bench_cents_per_bench_day", 0) == 0
    assert validation.tariff("hand_cents_per_flower", 0) == 0


def test_tariff_stated_values_pass_through() -> None:
    assert validation.tariff("seedling_price_cents", 45) == 45
    assert validation.tariff("labour_cents_per_run", 12500) == 12500
    assert validation.tariff("colony_purchase_cents", 99999999) == 99999999


def test_tariff_negative_refuses_with_field_name() -> None:
    with pytest.raises(ValidationError, match="seedling_price_cents must be at least 0"):
        validation.tariff("seedling_price_cents", -1)
    with pytest.raises(ValidationError, match="cage_cents_per_day must be at least 0"):
        validation.tariff("cage_cents_per_day", -250)


def test_tariff_above_sanity_ceiling_refuses() -> None:
    with pytest.raises(ValidationError, match="must be at most 100000000"):
        validation.tariff("colony_purchase_cents", 100000001)


def test_tariff_boolean_is_not_a_price() -> None:
    with pytest.raises(ValidationError, match="must be an integer"):
        validation.tariff("bench_cents_per_bench_day", True)


def test_unit_rate_divides_and_rounds() -> None:
    assert validation.unit_rate(1000, 8) == 125.0
    assert validation.unit_rate(100, 3) == 33.33
    assert validation.unit_rate(2, 3) == 0.67
    assert validation.unit_rate(1, 8) == 0.12
    assert validation.unit_rate(0, 12) == 0.0


def test_unit_rate_digits_are_stated() -> None:
    assert validation.unit_rate(100, 3, digits=4) == 33.3333
    assert validation.unit_rate(100, 3, digits=1) == 33.3
    assert validation.unit_rate(100, 3, digits=0) == 33.0


def test_unit_rate_over_no_quantity_is_none() -> None:
    assert validation.unit_rate(500, 0) is None
    assert validation.unit_rate(500, -2) is None
    assert validation.unit_rate(0, 0) is None


def test_unit_rate_unpriced_numerator_is_none() -> None:
    assert validation.unit_rate(None, 40) is None
    assert validation.unit_rate(None, 0) is None


def test_sum_legs_totals_priced_legs() -> None:
    assert validation.sum_legs((100, 250, 75)) == 425
    assert validation.sum_legs([0, 0]) == 0
    assert validation.sum_legs((42,)) == 42
    assert validation.sum_legs(()) == 0


def test_sum_legs_unpriced_leg_hides_total() -> None:
    assert validation.sum_legs((100, None, 75)) is None
    assert validation.sum_legs([None]) is None
    assert validation.sum_legs((None, None)) is None


def test_percent_still_rounds_as_before() -> None:
    assert validation.percent(1, 4) == 25.0
    assert validation.percent(1, 3, digits=2) == 33.33
    assert validation.percent(5, 0) is None


def test_priced_cents_rounds_halves_up() -> None:
    assert validation.priced_cents(2.5, 100) == 250
    assert validation.priced_cents(0.005, 100) == 1
    assert validation.priced_cents(0.004, 100) == 0
    assert validation.priced_cents(3, 33) == 99
    assert validation.priced_cents(0, 500) == 0


def test_median_or_none_empty_and_odd_and_even() -> None:
    assert validation.median_or_none([]) is None
    assert validation.median_or_none([7.0]) == 7.0
    assert validation.median_or_none([1.0, 9.0, 4.0]) == 4.0
    assert validation.median_or_none([1.0, 2.0, 4.0, 8.0]) == 3.0
    assert validation.median_or_none((5.0, 1.0), digits=1) == 3.0


def test_mean_or_none_empty_and_values() -> None:
    assert validation.mean_or_none([]) is None
    assert validation.mean_or_none([10.0]) == 10.0
    assert validation.mean_or_none([1.0, 2.0, 4.0]) == 2.33
    assert validation.mean_or_none([1.0, 2.0], digits=1) == 1.5
