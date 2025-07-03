"""Fleet quality, guidance, and analysis cases."""

import pytest

from conftest import run, run_json, run_ok
from sementa import fleet_analysis, fleet_depth
from sementa.store import Store
from test_fleet_depth import seed_trouble


def _add_driver(db: str, name: str, licence: str, expiry: str) -> None:
    """Register DRV-1 through the CLI with the given licence facts."""
    run_ok(
        db,
        "fleet",
        "driver-add",
        "--code",
        "DRV-1",
        "--name",
        name,
        "--licence-number",
        licence,
        "--licence-category",
        "b",
        "--licence-expiry-date",
        expiry,
    )


def test_fleet_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "fleet",
        "vehicle-add",
        "--code",
        "VEH-1",
        "--name",
        "Highland pickup",
        "--kind",
        "pickup",
        "--registration-plate",
        "SB-1001",
        "--manufacture-year",
        "2021",
        "--passenger-seats",
        "4",
        "--payload-kg",
        "800",
        "--expected-litres-per-100km",
        "10",
        "--odometer-km",
        "50000",
        "--last-service-odometer-km",
        "50000",
        "--last-service-date",
        "2026-05-01",
    )
    assert run(db, "fleet", "inspection-due") == 1  # never inspected
    _add_driver(db, "Amina Collector", "LIC-7781", "2027-06-01")
    run_ok(
        db,
        "fleet",
        "inspection-record",
        "--code",
        "INSP-1",
        "--vehicle-id",
        "1",
        "--result",
        "pass",
        "--inspector",
        "city testing station",
        "--inspection-date",
        "2026-05-01",
        "--expiry-date",
        "2027-05-01",
    )
    assert run(db, "fleet", "inspection-due") == 0
    code, payload = run_json(
        db,
        capsys,
        "fleet",
        "preview-trip",
        "1",
        "--driver-id",
        "1",
        *("--start-date", "2026-06-01", "--end-date", "2026-06-03"),
        "--passengers",
        "9",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert (
        run(
            db,
            "fleet",
            "trip-book",
            "--code",
            "TRIP-X",
            "--vehicle-id",
            "1",
            "--driver-id",
            "1",
            "--purpose",
            "too many people",
            *("--start-date", "2026-06-01", "--end-date", "2026-06-03"),
            "--passengers",
            "9",
        )
        == 1
    )
    run_ok(
        db,
        "fleet",
        "trip-book",
        "--code",
        "TRIP-1",
        "--vehicle-id",
        "1",
        "--driver-id",
        "1",
        "--purpose",
        "collect highland cereals",
        "--start-date",
        "2026-06-01",
        "--end-date",
        "2026-06-03",
        "--passengers",
        "2",
        "--load-kg",
        "100",
        "--driving-hours-per-day",
        "5",
    )
    run_ok(db, "fleet", "trip-approve", "1", "--approved-by", "coordinator")
    run_ok(db, "fleet", "trip-start", "1", "--start-odometer-km", "50000")
    assert (
        run(
            db,
            "fleet",
            "trip-complete",
            "1",
            "--end-odometer-km",
            "49900",
            "--actual-driving-hours",
            "14",
        )
        == 1
    )  # odometer backwards
    run_ok(
        db,
        "fleet",
        "trip-complete",
        "1",
        "--end-odometer-km",
        "50500",
        "--actual-driving-hours",
        "14",
    )
    run_ok(
        db,
        "fleet",
        "fuel-record",
        "--code",
        "FUEL-1",
        "--vehicle-id",
        "1",
        "--odometer-km",
        "50500",
        "--litres",
        "50",
        "--total-cost",
        "75.00",
    )
    assert run(db, "fleet", "dashboard") == 0
    assert run(db, "fleet", "overdue-trips") == 0
    code, payload = run_json(db, capsys, "fleet", "vehicle-list", "--status", "active")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "fleet", "checklist", "booking")
    assert code == 0 and payload["phase"] == "booking"  # type: ignore[index]


def test_fleet_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("fleet", "glossary"),
        ("fleet", "faq"),
        ("fleet", "methods"),
        ("fleet", "census"),
        ("fleet", "briefing"),
        ("fleet", "portfolio-quality"),
        ("fleet", "utilisation"),
        ("fleet", "driver-hours"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "fleet", "dashboard") == 0  # empty register is healthy
    for command in (
        "licence-expiry",
        "inspection-due",
        "maintenance-due",
        "job-queue",
        "overdue-trips",
        "fuel-anomalies",
    ):
        assert run(db, "fleet", command) == 0, command
    code, payload = run_json(db, capsys, "fleet", "trip-list")
    assert code == 0 and payload == []
    _add_driver(db, "Expiring Driver", "LIC-1", "2026-06-20")
    assert run(db, "fleet", "licence-expiry") == 1
    assert run(db, "fleet", "dashboard") == 1


def test_fleet_analysis_reads_the_shape(store: Store) -> None:
    seed_trouble(store)
    horizon = fleet_analysis.licence_horizon(store)
    assert [row["period"] for row in horizon] == ["2026-06", "2027-06"]
    assert horizon[0]["drivers"] == 1 and horizon[0]["categories"] == {"b": 1}
    trend = fleet_analysis.trip_trend(store)
    assert len(trend) == 1 and trend[0]["year"] == 2022
    assert trend[0]["completed"] == 1 and trend[0]["open"] == 1
    assert trend[0]["distance_km"] == 500
    assert trend[0]["completion_percent"] == 50.0
    mix = fleet_analysis.purpose_mix(store)
    assert mix[0]["purpose_kind"] == "collecting" and mix[0]["trips"] == 2
    burden = fleet_analysis.workshop_burden(store)
    assert burden[0]["kind"] == "brake" and burden[0]["critical_open"] == 1
    load = fleet_analysis.driver_load(store)
    assert load[0]["driver_code"] == "DRV-1"
    assert load[0]["distance_km"] == 500
    assert load[0]["distance_share_percent"] == 100.0
    economy = fleet_analysis.fuel_economy(store)
    assert economy[0]["fuel_type"] == "diesel"
    assert economy[0]["litres"] == 110.0 and economy[0]["vehicles"] == 1
    assert economy[0]["cost_per_litre_cents"] == 109.09

    ages = fleet_analysis.vehicle_age_profile(store)
    assert ages and sum(int(str(row["vehicles"])) for row in ages) == 4
    outcomes = fleet_analysis.inspection_outcomes(store)
    assert outcomes[0]["kind"] == "roadworthiness"
    assert outcomes[0]["fail_percent"] == 0.0
    ageing = fleet_analysis.job_ageing(store)
    assert ageing[0]["age_band"] == "0-7" and ageing[0]["critical"] == 1

    seasonal = fleet_analysis.seasonal_demand(store)
    assert seasonal[0]["month"] == 6 and seasonal[0]["vehicle_days"] == 3
    costs = fleet_analysis.cost_per_km(store)
    assert costs[0]["vehicle_code"] == "VEH-1" and costs[0]["distance_km"] == 500
    assert costs[0]["fuel_cost_cents"] == 12000
    assert costs[0]["cost_per_km_cents"] == 24.0
    coverage = fleet_analysis.licence_coverage(store)
    by_category = {row["licence_category"]: row for row in coverage}
    assert by_category["b"]["active_drivers"] == 2
    assert by_category["c"]["vehicles_requiring"] == 1
    assert by_category["c"]["drivers_per_vehicle"] == 0.0

    readiness = fleet_depth.seasonal_readiness(store)
    assert readiness["window_start"] == "2026-07-01"
    assert readiness["ceilings"]["licensed_drivers"] == 1  # type: ignore[index]
    # Every seeded vehicle crosses its 180-day service clock on
    # 2022-06-30, so none survives July without a service first:
    # the service ceiling, not licences, binds at zero.
    assert readiness["ceilings"]["service_ready_vehicles"] == 0  # type: ignore[index]
    assert readiness["limiting_ceiling"] == "service_ready_vehicles"
    assert readiness["ready_vehicles"] == 0

    scenarios = fleet_depth.worked_scenarios(store)
    assert scenarios["count"] == 10

    driver_brief = fleet_depth.driver_briefing(store, 1)
    assert driver_brief["kinds_covered"] == ["pickup", "van"]
    assert "ready to book" in str(driver_brief["reading"])
