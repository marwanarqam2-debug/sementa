"""Seed longevity: viability equation, probit fits, forecasts."""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_lot, make_taxon, run, run_json
from sementa import longevity, longevity_reports
from sementa.errors import NotFoundError, RuleRefusedError
from sementa.store import Store
from sementa.viability import record_test


def assess(store: Store, lot_id: int, **overrides: object) -> longevity.LongevityAssessment:
    values: dict[str, object] = dict(
        lot_id=lot_id,
        assessed_date="2026-01-01",
        initial_viability_percent=95.0,
        sigma_years=20.0,
        storage_temperature_c=-18.0,
        seed_moisture_percent=5.0,
        assessor="curator",
    )
    values.update(overrides)
    return longevity.assess_lot(store, **values)  # type: ignore[arg-type]


def test_viability_equation_arithmetic() -> None:
    assert longevity.probit(50.0) == pytest.approx(0.0, abs=1e-9)
    assert longevity.probit(97.5) == pytest.approx(1.96, abs=0.01)
    # One sigma after assessment at 95% initial: probit 1.645 - 1.
    assert longevity.viability_at(95.0, 20.0, 20.0) == pytest.approx(74.05, abs=0.1)
    assert longevity.viability_at(95.0, 20.0, 0.0) == pytest.approx(95.0, abs=0.01)
    horizon = longevity.years_to_threshold(95.0, 20.0, 80.75)
    assert horizon == pytest.approx(15.52, abs=0.05)
    assert longevity.monitoring_interval(horizon) == pytest.approx(horizon / 3.0)
    assert longevity.monitoring_interval(300.0) == 40.0
    with pytest.raises(RuleRefusedError, match="below initial"):
        longevity.years_to_threshold(80.0, 10.0, 85.0)


def test_assessment_derives_threshold_and_interval(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    record = assess(store, seeded_ids["lot"])
    assert record.threshold_percent == 80.75
    assert record.predicted_threshold_date.year == 2041
    assert record.monitoring_interval_years == pytest.approx(5.174, abs=0.01)
    assert record.viability_after(20.0) == pytest.approx(74.05, abs=0.1)
    assert longevity.latest_assessment(store, seeded_ids["lot"]).id == record.id
    projection = longevity_reports.project_lot(store, seeded_ids["lot"], years=30.0)
    assert projection["below_threshold_by_then"] is True
    assert float(str(projection["projected_viability_percent"])) < 80.75
    with pytest.raises(NotFoundError):
        longevity.latest_assessment(store, 9999)


def test_recalcitrant_lots_are_refused(store: Store) -> None:
    taxon_id = make_taxon(
        store,
        genus="Quercus",
        species="robur",
        family="Fagaceae",
        storage_behaviour="recalcitrant",
    )
    accession_id = make_accession(
        store, taxon_id, None, number="ACC-OAK", acquisition_source="exchange"
    )
    chamber_id = make_chamber(
        store, code="ACT-1", chamber_type="active", temperature_c=5.0, relative_humidity=30.0
    )
    lot_id = make_lot(store, accession_id, chamber_id, code="LOT-OAK")
    with pytest.raises(RuleRefusedError, match="recalcitrant"):
        assess(store, lot_id)
    # And it never appears in the unassessed queue either.
    assert longevity_reports.unassessed_lots(store) == []


def test_probit_fit_from_test_history(store: Store, seeded_ids: dict[str, int]) -> None:
    lot_id = seeded_ids["lot"]
    for test_date, normal in (
        ("2020-06-01", 192),
        ("2022-06-01", 184),
        ("2024-06-01", 176),
        ("2026-05-01", 168),
    ):
        record_test(
            store,
            lot_id=lot_id,
            test_date=test_date,
            seeds_tested=200,
            normal_seedlings=normal,
            analyst="lab",
        )
    fitted = longevity.fit_lot(store, lot_id, assessor="curator")
    assert fitted.method == "probit_fit"
    assert 6.0 < fitted.sigma_years < 10.0
    assert fitted.initial_viability_percent == pytest.approx(96.0, abs=1.5)
    assert "R2" in fitted.notes
    assert fitted.predicted_threshold_date > datetime.date(2026, 6, 1)


def test_fit_refuses_thin_or_flat_history(store: Store, seeded_ids: dict[str, int]) -> None:
    lot_id = seeded_ids["lot"]
    with pytest.raises(RuleRefusedError, match="at least 3"):
        longevity.fit_lot(store, lot_id)
    for test_date in ("2024-06-01", "2025-06-01", "2026-05-01"):
        record_test(
            store,
            lot_id=lot_id,
            test_date=test_date,
            seeds_tested=200,
            normal_seedlings=190,
            analyst="lab",
        )
    with pytest.raises(RuleRefusedError, match="not declining"):
        longevity.fit_lot(store, lot_id)


def test_forecast_monitoring_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    lot_id = seeded_ids["lot"]
    assert [row["lot_id"] for row in longevity_reports.unassessed_lots(store)] == [lot_id]
    assess(store, lot_id, sigma_years=2.0, assessed_date="2020-01-01")
    forecast = longevity_reports.threshold_forecast(store, within_years=5.0)
    assert forecast[0]["lot_code"] == "LOT-1"
    assert forecast[0]["already_below_threshold"] is True
    due = longevity_reports.monitoring_due(store)
    assert due[0]["days_overdue"] > 0
    dashboard = longevity_reports.longevity_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["assessments"] == 1
    assert dashboard["unassessed_lots"] == []
    far = longevity_reports.threshold_forecast(
        store, within_years=0.0, today=datetime.date(2019, 1, 1)
    )
    assert far == []


def test_longevity_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "longevity", "dashboard") == 0
    assert run(db, "longevity", "unassessed") == 0
    code, payload = run_json(db, capsys, "longevity", "forecast", "--within-years", "5")
    assert code == 0 and payload == []


def test_model_guards_and_unassessed_latest(store: Store, seeded_ids: dict[str, int]) -> None:
    record = assess(store, seeded_ids["lot"])
    assert record.years_to_threshold == pytest.approx(15.52, abs=0.05)
    with pytest.raises(Exception, match="sigma_years must be positive"):
        longevity.viability_at(95.0, 0.0, 1.0)
    with pytest.raises(Exception, match="years must not be negative"):
        longevity.viability_at(95.0, 10.0, -1.0)
    other_lot = seeded_ids["lot"] + 100
    with pytest.raises(NotFoundError):
        longevity.latest_assessment(store, other_lot)
