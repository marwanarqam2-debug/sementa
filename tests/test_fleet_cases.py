"""Fleet gate and refusal cases."""

import datetime

import pytest

import test_fleet as _base
from sementa import fleet
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def test_approve_gates_inspection_service_critical_maintenance(store: Store) -> None:
    vehicle_id = _base.make_vehicle(store)
    driver_id = _base.make_driver(store)
    trip_id = _base.make_trip(store, vehicle_id, driver_id)  # booking needs no inspection
    with pytest.raises(RuleRefusedError, match="no roadworthiness inspection"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    _base.make_inspection(store, vehicle_id, expiry_date="2026-06-02")
    with pytest.raises(RuleRefusedError, match="before the trip ends"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    _base.make_inspection(
        store,
        vehicle_id,
        code="INSP-2",
        inspection_date="2026-05-15",
        expiry_date="2027-05-15",
    )
    critical = _base.make_job(store, vehicle_id, priority="critical", description="steering play")
    with pytest.raises(RuleRefusedError, match="critical maintenance job JOB-1"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    fleet.complete_job(store, critical, completed_odometer_km=50000)
    fleet.vehicle_maintenance(store, vehicle_id, reason="awaiting parts")
    with pytest.raises(RuleRefusedError, match="only an active vehicle"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    fleet.return_vehicle(store, vehicle_id)
    approved = fleet.approve_trip(store, trip_id, approved_by="coordinator")
    assert approved.status == "approved" and approved.approved_by == "coordinator"


def test_approve_gate_service_overdue_by_km_and_date(store: Store) -> None:
    vehicle_id = _base.make_vehicle(store, odometer_km=55000)
    _base.make_inspection(store, vehicle_id)
    driver_id = _base.make_driver(store)
    trip_id = _base.make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="service is overdue"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    dated = _base.make_vehicle(
        store,
        code="VEH-2",
        last_service_date="2025-01-01",
        next_service_due_date="2026-05-01",
    )
    _base.make_inspection(store, dated, code="INSP-2")
    trip2 = _base.make_trip(
        store, dated, driver_id, code="TRIP-2", start_date="2026-06-10", end_date="2026-06-11"
    )
    with pytest.raises(RuleRefusedError, match="service is overdue"):
        fleet.approve_trip(store, trip2, approved_by="coordinator")


def test_trip_start_and_complete_odometer_discipline(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    trip_id = _base.make_approved(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="do not run backwards"):
        fleet.start_trip(store, trip_id, start_odometer_km=49999)
    started = fleet.start_trip(store, trip_id, start_odometer_km=50100)
    assert started.status == "in_progress" and started.started_date == _base.TODAY
    assert fleet.get_vehicle(store, vehicle_id).odometer_km == 50100
    with pytest.raises(RuleRefusedError, match="below start odometer"):
        fleet.complete_trip(store, trip_id, end_odometer_km=50099, actual_driving_hours=12.0)
    with pytest.raises(RuleRefusedError, match="exceeds the 3 day window"):
        fleet.complete_trip(store, trip_id, end_odometer_km=50600, actual_driving_hours=73.0)
    done = fleet.complete_trip(
        store,
        trip_id,
        end_odometer_km=50600,
        actual_driving_hours=14.5,
        notes="ridge road washed out",
    )
    assert done.status == "completed" and done.distance_km == 500
    assert done.completed_date == _base.TODAY and "washed out" in done.notes
    assert fleet.get_vehicle(store, vehicle_id).odometer_km == 50600
    assert fleet.trips_by_status(store, vehicle_id)["completed"] == 1


def test_start_rechecks_suspension_and_window(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    trip_id = _base.make_approved(store, vehicle_id, driver_id)
    fleet.suspend_driver(store, driver_id, reason="licence held by police")
    with pytest.raises(RuleRefusedError, match="only an active driver"):
        fleet.start_trip(store, trip_id, start_odometer_km=50000)
    fleet.reinstate_driver(store, driver_id)
    with pytest.raises(RuleRefusedError, match="new booking"):
        fleet.start_trip(
            store,
            trip_id,
            start_odometer_km=50000,
            started_date="2026-06-04",
            today=datetime.date(2026, 6, 4),
        )


def test_cancel_and_retire_guards(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    trip_id = _base.make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="open trip"):
        fleet.retire_vehicle(store, vehicle_id, reason="sold")
    with pytest.raises(RuleRefusedError, match="open trip"):
        fleet.retire_driver(store, driver_id, reason="left")
    cancelled = fleet.cancel_trip(store, trip_id, reason="permit delayed")
    assert cancelled.status == "cancelled"
    assert "cancelled: permit delayed" in cancelled.notes
    assert fleet.retire_vehicle(store, vehicle_id, reason="sold").status == "retired"
    with pytest.raises(NotFoundError):
        _base.make_trip(store, 9999, driver_id, code="TRIP-9")
    with pytest.raises(ValidationError, match="predates"):
        _base.make_trip(store, vehicle_id, driver_id, code="TRIP-8", end_date="2026-05-31")


def test_fuel_sequence_and_consumption_segments(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    first = _base.make_fuel(store, vehicle_id, driver_id=driver_id)
    log = fleet.get_fuel_log_by_code(store, "FUEL-1")
    assert log.id == first and log.filled and log.cost_per_litre_cents == 150.0
    with pytest.raises(RuleRefusedError, match="below fuel log FUEL-1"):
        _base.make_fuel(store, vehicle_id, code="FUEL-2", odometer_km=49900, fuel_date="2026-05-25")
    _base.make_fuel(
        store,
        vehicle_id,
        code="FUEL-2",
        odometer_km=50250,
        litres=20.0,
        fuel_date="2026-05-25",
        full_tank=0,
    )
    _base.make_fuel(
        store, vehicle_id, code="FUEL-3", odometer_km=50500, litres=40.0, fuel_date="2026-05-30"
    )
    segments = fleet.consumption_segments(store, vehicle_id)
    assert len(segments) == 1
    assert segments[0]["distance_km"] == 500 and segments[0]["litres"] == 60.0
    assert segments[0]["litres_per_100km"] == 12.0
    assert segments[0]["anomalous"] is False  # ceiling is 12.5
    _base.make_fuel(
        store, vehicle_id, code="FUEL-4", odometer_km=51000, litres=70.0, fuel_date="2026-05-31"
    )
    segments = fleet.consumption_segments(store, vehicle_id)
    assert segments[1]["litres_per_100km"] == 14.0
    assert segments[1]["anomalous"] is True
    assert fleet.get_vehicle(store, vehicle_id).odometer_km == 51000


def test_fuel_trip_must_match_vehicle(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    trip_id = _base.make_trip(store, vehicle_id, driver_id)
    other = _base.make_vehicle(store, code="VEH-2")
    with pytest.raises(RuleRefusedError, match="cannot be logged against"):
        _base.make_fuel(store, other, trip_id=trip_id)
    logged = _base.make_fuel(store, vehicle_id, trip_id=trip_id, driver_id=driver_id)
    assert fleet.get_fuel_log(store, logged).trip_id == trip_id


def test_job_lifecycle_and_service_clock_reset(store: Store) -> None:
    vehicle_id, _driver_id = _base.make_ready(store)
    brake = _base.make_job(store, vehicle_id)
    started = fleet.start_job(store, brake, workshop="city motors")
    assert started.status == "in_progress" and started.workshop == "city motors"
    done = fleet.complete_job(store, brake, completed_odometer_km=50300, cost="120.00")
    assert done.status == "completed" and done.cost_cents == 12000
    vehicle = fleet.get_vehicle(store, vehicle_id)
    assert vehicle.odometer_km == 50300
    assert vehicle.last_service_odometer_km == 45000  # brake job is not a service
    service = _base.make_job(
        store,
        vehicle_id,
        code="JOB-2",
        kind="service",
        priority="normal",
        description="10000 km service",
    )
    fleet.complete_job(store, service, completed_odometer_km=50300)
    vehicle = fleet.get_vehicle(store, vehicle_id)
    assert vehicle.last_service_odometer_km == 50300
    assert vehicle.last_service_date == _base.TODAY
    assert vehicle.next_service_due_date == datetime.date(2026, 11, 28)
    assert vehicle.km_to_service == 10000
    spare = _base.make_job(store, vehicle_id, code="JOB-3", description="duplicate report")
    cancelled = fleet.cancel_job(store, spare, reason="duplicate of JOB-1")
    assert cancelled.status == "cancelled" and cancelled.closed_reason
    assert fleet.jobs_by_status(store, vehicle_id) == {
        "open": 0,
        "in_progress": 0,
        "completed": 2,
        "cancelled": 1,
    }


def test_inspection_fail_holds_vehicle_pass_does_not_return(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    with pytest.raises(ValidationError, match="defects must say"):
        _base.make_inspection(
            store,
            vehicle_id,
            code="INSP-F",
            result="fail",
            inspection_date="2026-05-20",
            expiry_date="2026-06-20",
        )
    failed = _base.make_inspection(
        store,
        vehicle_id,
        code="INSP-F",
        result="fail",
        inspection_date="2026-05-20",
        expiry_date="2026-06-20",
        defects="brake imbalance, cracked windscreen",
    )
    assert not fleet.get_inspection(store, failed).passed
    vehicle = fleet.get_vehicle(store, vehicle_id)
    assert vehicle.status == "maintenance"
    assert "failed roadworthiness" in vehicle.status_reason
    trip_id = _base.make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="only an active vehicle"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    _base.make_inspection(
        store,
        vehicle_id,
        code="INSP-2",
        inspection_date="2026-05-28",
        expiry_date="2027-05-28",
        defects="advisory: tyre wear",
    )
    assert fleet.get_vehicle(store, vehicle_id).status == "maintenance"
    fleet.return_vehicle(store, vehicle_id, notes="defects fixed, pass on file")
    assert fleet.approve_trip(store, trip_id, approved_by="coordinator").status == "approved"
    latest = fleet.latest_inspection(store, vehicle_id)
    assert latest is not None and latest.code == "INSP-2" and latest.passed


def test_records_render_derived(store: Store) -> None:
    vehicle_id, driver_id = _base.make_ready(store)
    trip_id = _base.make_out(store, vehicle_id, driver_id)
    fleet.complete_trip(store, trip_id, end_odometer_km=50400, actual_driving_hours=11.0)
    vehicle_row = fleet.get_vehicle(store, vehicle_id).as_dict()
    assert vehicle_row["required_licence"] == "b" and vehicle_row["live"] is True
    trip_row = fleet.get_trip(store, trip_id).as_dict()
    assert trip_row["distance_km"] == 400 and trip_row["open"] is False
    assert trip_row["window_days"] == 3 and trip_row["start_date"] == "2026-06-01"
