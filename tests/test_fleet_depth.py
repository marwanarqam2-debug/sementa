"""Fleet reports, depth, guidance, and the CLI group end to end."""

import pytest

from conftest import run, run_json, run_ok
from sementa import fleet, fleet_analysis, fleet_depth, fleet_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_fleet import (
    make_approved,
    make_driver,
    make_fuel,
    make_inspection,
    make_job,
    make_out,
    make_ready,
    make_trip,
    make_vehicle,
)


def seed_trouble(store: Store) -> dict[str, int]:
    """One driven pickup, plus a queue of fleet trouble around it."""
    vehicle_id, driver_id = make_ready(store)
    done = make_out(store, vehicle_id, driver_id)
    fleet.complete_trip(store, done, end_odometer_km=50500, actual_driving_hours=14.0)
    make_fuel(store, vehicle_id, odometer_km=50500, litres=40.0, fuel_date="2026-05-20")
    make_fuel(
        store,
        vehicle_id,
        code="FUEL-2",
        odometer_km=51000,
        litres=70.0,
        fuel_date="2026-05-31",
    )
    critical = make_job(
        store,
        vehicle_id,
        priority="critical",
        description="steering play",
        due_date="2026-05-30",
    )
    overdue_vehicle = make_vehicle(store, code="VEH-2", name="Old van", kind="van")
    overdue_driver = make_driver(store, code="DRV-2", licence_expiry_date="2026-06-20")
    overdue = make_trip(
        store,
        overdue_vehicle,
        overdue_driver,
        code="TRIP-OLD",
        start_date="2026-05-29",
        end_date="2026-05-30",
    )
    expiring_vehicle = make_vehicle(store, code="VEH-3", name="Spare pickup")
    make_inspection(
        store,
        expiring_vehicle,
        code="INSP-3",
        inspection_date="2025-06-20",
        expiry_date="2026-06-20",
    )
    overdue_service = make_vehicle(
        store, code="VEH-4", name="Tired truck", kind="truck", odometer_km=55000
    )
    make_inspection(store, overdue_service, code="INSP-4")
    return {
        "vehicle": vehicle_id,
        "driver": driver_id,
        "critical": critical,
        "overdue": overdue,
        "expiring_vehicle": expiring_vehicle,
        "overdue_service": overdue_service,
    }


def test_census_grid_shape_stable(store: Store) -> None:
    make_ready(store)
    make_vehicle(store, code="VEH-2", kind="minibus", passenger_seats=12)
    fleet.vehicle_maintenance(store, 2, reason="gearbox")
    census = fleet_reports.fleet_census(store)
    kinds = {row["kind"]: row for row in census["vehicle_kinds"]}  # type: ignore[union-attr]
    assert kinds["pickup"]["active"] == 1
    assert kinds["minibus"]["maintenance"] == 1
    assert kinds["minibus"]["required_licence"] == "d1"
    assert kinds["bus"]["total"] == 0  # grid shape never changes
    assert census["vehicles_by_status"] == {"active": 1, "maintenance": 1, "retired": 0}


def test_licence_expiry_expired_and_expiring_apart(store: Store) -> None:
    make_driver(store, licence_expiry_date="2026-06-20")
    make_driver(store, code="DRV-2", licence_expiry_date="2026-05-01")
    make_driver(store, code="DRV-3", licence_expiry_date="2028-01-01")
    make_driver(store, code="DRV-4", medical_expiry_date="2026-06-10")
    queue = fleet_reports.licence_expiry(store)
    assert [row["driver_code"] for row in queue] == ["DRV-2", "DRV-4", "DRV-1"]
    assert queue[0]["expired"] is True and queue[0]["days_left"] == -31
    assert queue[1]["medical_days_left"] == 9 and queue[1]["expired"] is False
    assert queue[2]["licence_days_left"] == 19
    assert fleet_reports.licence_expiry(store, within_days=0)[0]["driver_code"] == "DRV-2"
    with pytest.raises(ValidationError, match="within_days"):
        fleet_reports.licence_expiry(store, within_days=-1)


def test_inspection_and_maintenance_queues(store: Store) -> None:
    ids = seed_trouble(store)
    inspections = fleet_reports.inspection_due(store)
    standings = {row["vehicle_code"]: row["standing"] for row in inspections}
    assert standings == {"VEH-2": "never_inspected", "VEH-3": "expiring"}
    assert inspections[0]["vehicle_code"] == "VEH-2"  # unknown before expiring
    maintenance = fleet_reports.maintenance_due(store)
    by_code = {row["vehicle_code"]: row for row in maintenance}
    assert by_code["VEH-4"]["overdue"] is True
    assert by_code["VEH-4"]["km_to_service"] == 0
    assert maintenance[0]["vehicle_code"] == "VEH-4"  # overdue first
    assert by_code["VEH-1"]["open_critical_jobs"] == 1
    assert ids["overdue_service"] == by_code["VEH-4"]["vehicle_id"]


def test_job_queue_and_overdue_trips(store: Store) -> None:
    seed_trouble(store)
    jobs = fleet_reports.job_queue(store)
    assert [row["job_code"] for row in jobs] == ["JOB-1"]
    assert jobs[0]["priority"] == "critical" and jobs[0]["days_overdue"] == 2
    overdue = fleet_reports.overdue_trips(store)
    assert [row["trip_code"] for row in overdue] == ["TRIP-OLD"]
    assert overdue[0]["days_overdue"] == 3  # start 05-29, today 06-01
    assert overdue[0]["status"] == "booked"


def test_fuel_anomalies_and_utilisation(store: Store) -> None:
    ids = seed_trouble(store)
    anomalies = fleet_reports.fuel_anomalies(store)
    assert len(anomalies) == 1
    assert anomalies[0]["vehicle_code"] == "VEH-1"
    assert anomalies[0]["litres_per_100km"] == 14.0
    assert anomalies[0]["excess_percent"] == 40.0
    utilisation = fleet_reports.vehicle_utilisation(store)
    top = utilisation[0]
    assert top["vehicle_code"] == "VEH-1"
    assert top["completed_trips"] == 1 and top["distance_km"] == 500
    assert top["fuel_litres_bought"] == 110.0
    assert top["latest_litres_per_100km"] == 14.0
    hours = fleet_reports.driver_hours(store)
    driver = next(row for row in hours if row["driver_id"] == ids["driver"])
    assert driver["driving_hours"] == 14.0 and driver["distance_km"] == 500
    summary = fleet_reports.vehicle_summary(store, ids["vehicle"])
    assert summary["open_critical_jobs"] == 1
    assert summary["trips_by_status"]["completed"] == 1  # type: ignore[index]


def test_dashboard_and_briefing(store: Store) -> None:
    seed_trouble(store)
    dashboard = fleet_reports.fleet_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "never inspected" in attention
    assert "service overdue" in attention
    assert "critical maintenance" in attention
    assert "past their promise" in attention
    assert "burning far above" in attention
    briefing = fleet_depth.briefing(store)
    assert "never inspected" in str(briefing["reading"])
    assert len(briefing["overdue_trips"]) == 1  # type: ignore[arg-type]


def test_dashboard_healthy_when_current(store: Store) -> None:
    vehicle_id = make_vehicle(store, last_service_date="2026-05-01", last_service_odometer_km=50000)
    make_inspection(store, vehicle_id)
    make_driver(store)
    dashboard = fleet_reports.fleet_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_vehicle_briefings(store: Store) -> None:
    vehicle_id, _driver_id = make_ready(store)
    reading = fleet_depth.vehicle_briefing(store, vehicle_id)["reading"]
    assert "ready to book" in str(reading)
    uninspected = make_vehicle(store, code="VEH-2")
    reading = fleet_depth.vehicle_briefing(store, uninspected)["reading"]
    assert "never_inspected" in str(reading)
    fleet.vehicle_maintenance(store, uninspected, reason="gearbox")
    reading = fleet_depth.vehicle_briefing(store, uninspected)["reading"]
    assert "held in maintenance (gearbox)" in str(reading)


def test_quality_and_portfolio(store: Store) -> None:
    clean = make_vehicle(store, last_service_date="2026-05-01", last_service_odometer_km=50000)
    make_inspection(store, clean)
    make_fuel(store, clean)
    quality = fleet_depth.vehicle_quality(store, clean)
    assert quality["score"] == 100.0 and quality["standing"] == "roadworthy"
    trouble = make_vehicle(store, code="VEH-2", odometer_km=55000)
    make_job(store, trouble, priority="critical", description="steering play")
    graded = fleet_depth.vehicle_quality(store, trouble)
    # never inspected 25 + service overdue 20 + critical 15 + no fuel 5
    assert graded["score"] == 35.0
    portfolio = fleet_depth.portfolio_quality(store)
    assert portfolio[0]["vehicle_code"] == "VEH-2"  # worst first
    fleet.cancel_job(store, 1, reason="duplicate")
    fleet.retire_vehicle(store, trouble, reason="sold for parts")
    codes = [row["vehicle_code"] for row in fleet_depth.portfolio_quality(store)]
    assert "VEH-2" not in codes  # retired vehicles leave the roster


def test_previews_share_blockers(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_approved(store, vehicle_id, driver_id)
    clash = fleet_depth.trip_preview(
        store,
        vehicle_id,
        driver_id=driver_id,
        start_date="2026-06-03",
        end_date="2026-06-05",
    )
    assert clash["ready"] is False
    assert clash["overlapping_trips"] == ["TRIP-1"]  # endpoint touches
    free = fleet_depth.trip_preview(
        store,
        vehicle_id,
        driver_id=driver_id,
        start_date="2026-06-04",
        end_date="2026-06-05",
        stage="approve",
    )
    assert free["ready"] is True and free["blockers"] == []
    backwards = fleet_depth.trip_preview(
        store,
        vehicle_id,
        driver_id=driver_id,
        start_date="2026-06-05",
        end_date="2026-06-04",
    )
    assert backwards["ready"] is False
    with pytest.raises(ValidationError, match="stage"):
        fleet_depth.trip_preview(
            store,
            vehicle_id,
            driver_id=driver_id,
            start_date="2026-06-04",
            end_date="2026-06-05",
            stage="drive",
        )
    approving = fleet_depth.approve_preview(store, trip_id)
    assert approving["ready"] is False  # already approved, not booked
    fleet.start_trip(store, trip_id, start_odometer_km=50000)
    complete = fleet_depth.complete_preview(
        store, trip_id, end_odometer_km=50500, actual_driving_hours=14.0
    )
    assert complete["ready"] is True and complete["distance_km"] == 500
    backwards_odo = fleet_depth.complete_preview(
        store, trip_id, end_odometer_km=49900, actual_driving_hours=14.0
    )
    assert backwards_odo["ready"] is False
    fuel = fleet_depth.fuel_preview(
        store, vehicle_id, odometer_km=50500, litres=50.0, fuel_date="2026-06-01"
    )
    assert fuel["ready"] is True


def test_guidance_and_methods(store: Store) -> None:
    phases = ("registering", "booking", "approving", "driving", "fuelling", "maintaining")
    for phase in phases:
        assert fleet_depth.checklist(store, phase)["step_count"] == 6
    with pytest.raises(ValidationError, match="phase"):
        fleet_depth.checklist(store, "lunch")
    terms = fleet_depth.glossary(store)["terms"]
    assert len(terms) == 14  # type: ignore[arg-type]
    questions = fleet_depth.frequently_asked(store)["questions"]
    assert len(questions) == 8  # type: ignore[arg-type]
    methods = fleet_depth.method_notes(store)
    assert methods["max_driving_hours_per_day"] == 9.0
    assert methods["required_licence"]["minibus"] == "d1"  # type: ignore[index]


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
    run_ok(
        db,
        "fleet",
        "driver-add",
        "--code",
        "DRV-1",
        "--name",
        "Amina Collector",
        "--licence-number",
        "LIC-7781",
        "--licence-category",
        "b",
        "--licence-expiry-date",
        "2027-06-01",
    )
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
        "--start-date",
        "2026-06-01",
        "--end-date",
        "2026-06-03",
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
            "--start-date",
            "2026-06-01",
            "--end-date",
            "2026-06-03",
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
    run_ok(
        db,
        "fleet",
        "driver-add",
        "--code",
        "DRV-1",
        "--name",
        "Expiring Driver",
        "--licence-number",
        "LIC-1",
        "--licence-category",
        "b",
        "--licence-expiry-date",
        "2026-06-20",
    )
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
