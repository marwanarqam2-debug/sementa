"""Fleet vehicles, drivers, trips, fuel, jobs, inspections."""

import datetime

import pytest

from conftest import maker
from sementa import fleet
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_vehicle = maker(
    fleet.create_vehicle,
    code="VEH-1",
    name="Highland pickup",
    kind="pickup",
    registration_plate="SB-1001",
    manufacture_year=2021,
    passenger_seats=4,
    payload_kg=800.0,
    expected_litres_per_100km=10.0,
    odometer_km=50000,
    service_interval_km=10000,
    service_interval_days=180,
    last_service_odometer_km=45000,
    last_service_date="2026-01-01",
    notes="second-gear crunch, spare key with workshop",
)

make_driver = maker(
    fleet.create_driver,
    code="DRV-1",
    name="Amina Collector",
    licence_number="LIC-7781",
    licence_category="b",
    licence_expiry_date="2027-06-01",
    notes="highland routes",
)

make_trip = maker(
    fleet.book_trip,
    "vehicle_id",
    "driver_id",
    code="TRIP-1",
    purpose="collect highland cereals",
    purpose_kind="collecting",
    destination="North ridge",
    start_date="2026-06-01",
    end_date="2026-06-03",
    passengers=2,
    load_kg=100.0,
    driving_hours_per_day=5.0,
)

make_inspection = maker(
    fleet.record_inspection,
    "vehicle_id",
    code="INSP-1",
    result="pass",
    inspector="city testing station",
    inspection_date="2026-05-01",
    expiry_date="2027-05-01",
)

make_fuel = maker(
    fleet.record_fuel,
    "vehicle_id",
    code="FUEL-1",
    odometer_km=50000,
    litres=40.0,
    fuel_date="2026-05-20",
    total_cost="60.00",
)

make_job = maker(
    fleet.report_job,
    "vehicle_id",
    code="JOB-1",
    description="front brake pads thin",
    kind="brake",
    priority="high",
    reported_date="2026-05-28",
)


def make_ready(store: Store) -> tuple[int, int]:
    """One roadworthy pickup and one licensed driver, ready to book."""
    vehicle_id = make_vehicle(store)
    make_inspection(store, vehicle_id)
    return vehicle_id, make_driver(store)


def make_approved(store: Store, vehicle_id: int, driver_id: int, **kw: object) -> int:
    trip_id = make_trip(store, vehicle_id, driver_id, **kw)
    fleet.approve_trip(store, trip_id, approved_by="coordinator")
    return trip_id


def make_out(store: Store, vehicle_id: int, driver_id: int, **kw: object) -> int:
    trip_id = make_approved(store, vehicle_id, driver_id, **kw)
    fleet.start_trip(store, trip_id, start_odometer_km=50000)
    return trip_id


def test_vehicle_create_maintenance_return_retire(store: Store) -> None:
    vehicle_id = make_vehicle(store)
    vehicle = fleet.get_vehicle_by_code(store, "VEH-1")
    assert vehicle.status == "active" and vehicle.live
    assert vehicle.required_licence == "b"
    assert vehicle.km_since_service == 5000 and vehicle.km_to_service == 5000
    assert vehicle.next_service_due_date == datetime.date(2026, 6, 30)
    held = fleet.vehicle_maintenance(store, vehicle_id, reason="awaiting clutch")
    assert held.status == "maintenance" and held.status_reason == "awaiting clutch"
    assert "maintenance: awaiting clutch" in held.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        fleet.vehicle_maintenance(store, vehicle_id, reason="again")
    returned = fleet.return_vehicle(store, vehicle_id, notes="clutch fitted")
    assert returned.status == "active" and returned.status_reason == ""
    retired = fleet.retire_vehicle(store, vehicle_id, reason="frame cracked")
    assert retired.status == "retired" and not retired.live
    with pytest.raises(RuleRefusedError, match="cannot move"):
        fleet.return_vehicle(store, vehicle_id)


def test_vehicle_validation_and_odometer(store: Store) -> None:
    with pytest.raises(ValidationError, match="kind"):
        make_vehicle(store, kind="hovercraft")
    with pytest.raises(ValidationError, match="last_service_odometer_km"):
        make_vehicle(store, last_service_odometer_km=51000)
    vehicle_id = make_vehicle(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_vehicle(store)
    advanced = fleet.record_odometer(store, vehicle_id, odometer_km=50250)
    assert advanced.odometer_km == 50250
    with pytest.raises(RuleRefusedError, match="do not run backwards"):
        fleet.record_odometer(store, vehicle_id, odometer_km=50249)


def test_driver_lifecycle_and_renewal(store: Store) -> None:
    driver_id = make_driver(store, licence_expiry_date="2026-06-20")
    suspended = fleet.suspend_driver(store, driver_id, reason="medical review")
    assert suspended.status == "suspended" and suspended.status_reason == "medical review"
    reinstated = fleet.reinstate_driver(store, driver_id)
    assert reinstated.status == "active" and reinstated.status_reason == ""
    with pytest.raises(ValidationError, match="already past"):
        fleet.renew_licence(store, driver_id, licence_expiry_date="2026-05-01")
    renewed = fleet.renew_licence(
        store,
        driver_id,
        licence_expiry_date="2029-06-01",
        licence_category="c",
        medical_expiry_date="2027-06-01",
    )
    assert renewed.licence_category == "c"
    assert renewed.licence_expiry_date == datetime.date(2029, 6, 1)
    assert renewed.medical_expiry_date == datetime.date(2027, 6, 1)
    retired = fleet.retire_driver(store, driver_id, reason="moved to herbarium")
    assert retired.status == "retired" and not retired.live
    with pytest.raises(RuleRefusedError, match="do not renew"):
        fleet.renew_licence(store, driver_id, licence_expiry_date="2030-01-01")


def test_licence_category_branches_do_not_cross(store: Store) -> None:
    minibus = make_vehicle(store, code="VEH-MB", kind="minibus", passenger_seats=12)
    car_driver = make_driver(store)
    with pytest.raises(RuleRefusedError, match="requires d1"):
        make_trip(store, minibus, car_driver)
    truck_driver = make_driver(store, code="DRV-C", licence_category="c")
    with pytest.raises(RuleRefusedError, match="requires d1"):
        make_trip(store, minibus, truck_driver, code="TRIP-2")
    bus_driver = make_driver(store, code="DRV-D1", licence_category="d1")
    assert fleet.get_trip(store, make_trip(store, minibus, bus_driver, code="TRIP-3"))
    # A higher category in the branch covers the pickup.
    pickup = make_vehicle(store, code="VEH-2")
    trip_id = make_trip(
        store,
        pickup,
        truck_driver,
        code="TRIP-4",
        start_date="2026-06-10",
        end_date="2026-06-11",
    )
    assert fleet.get_trip(store, trip_id).status == "booked"


def test_licence_and_medical_must_cover_trip_end(store: Store) -> None:
    vehicle_id, _driver_id = make_ready(store)
    expiring = make_driver(store, code="DRV-2", licence_expiry_date="2026-06-02")
    with pytest.raises(RuleRefusedError, match="before the trip ends"):
        make_trip(store, vehicle_id, expiring)
    exact = make_driver(store, code="DRV-3", licence_expiry_date="2026-06-03")
    assert make_trip(store, vehicle_id, exact, code="TRIP-2")  # end date itself is legal
    medical = make_driver(store, code="DRV-4", medical_expiry_date="2026-06-02")
    other = make_vehicle(store, code="VEH-2")
    with pytest.raises(RuleRefusedError, match="medical expires"):
        make_trip(store, other, medical, code="TRIP-3")


def test_capacity_and_hours_gates(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    with pytest.raises(RuleRefusedError, match="passenger seats 4"):
        make_trip(store, vehicle_id, driver_id, passengers=5)
    with pytest.raises(RuleRefusedError, match="payload 800"):
        make_trip(store, vehicle_id, driver_id, load_kg=801.0)
    with pytest.raises(RuleRefusedError, match="hour cap"):
        make_trip(store, vehicle_id, driver_id, driving_hours_per_day=9.5)
    at_limits = make_trip(
        store,
        vehicle_id,
        driver_id,
        passengers=4,
        load_kg=800.0,
        driving_hours_per_day=9.0,
    )
    assert fleet.get_trip(store, at_limits).passengers == 4


def test_overlap_holds_vehicle_and_driver_endpoints_included(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    first = make_trip(store, vehicle_id, driver_id)
    other_driver = make_driver(store, code="DRV-2")
    with pytest.raises(RuleRefusedError, match="already holds vehicle VEH-1"):
        make_trip(
            store,
            vehicle_id,
            other_driver,
            code="TRIP-2",
            start_date="2026-06-03",
            end_date="2026-06-05",
        )
    other_vehicle = make_vehicle(store, code="VEH-2")
    with pytest.raises(RuleRefusedError, match="already holds driver DRV-1"):
        make_trip(
            store,
            other_vehicle,
            driver_id,
            code="TRIP-3",
            start_date="2026-06-02",
            end_date="2026-06-02",
        )
    following = make_trip(
        store,
        vehicle_id,
        driver_id,
        code="TRIP-4",
        start_date="2026-06-04",
        end_date="2026-06-05",
    )
    assert fleet.get_trip(store, following).status == "booked"
    fleet.cancel_trip(store, first, reason="permit delayed")
    rebooked = make_trip(store, vehicle_id, other_driver, code="TRIP-5")
    assert fleet.get_trip(store, rebooked).status == "booked"


def test_seventh_consecutive_day_refused(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    make_trip(
        store,
        vehicle_id,
        driver_id,
        code="TRIP-LONG",
        start_date="2026-05-26",
        end_date="2026-05-31",
    )
    other = make_vehicle(store, code="VEH-2")
    with pytest.raises(RuleRefusedError, match="seventh consecutive"):
        make_trip(
            store,
            other,
            driver_id,
            code="TRIP-2",
            start_date="2026-06-01",
            end_date="2026-06-01",
        )
    rested = make_trip(
        store,
        other,
        driver_id,
        code="TRIP-3",
        start_date="2026-06-02",
        end_date="2026-06-02",
    )
    assert fleet.get_trip(store, rested).status == "booked"
    assert fleet.consecutive_driving_days(store, driver_id, TODAY) == 6


def test_approve_gates_inspection_service_critical_maintenance(store: Store) -> None:
    vehicle_id = make_vehicle(store)
    driver_id = make_driver(store)
    trip_id = make_trip(store, vehicle_id, driver_id)  # booking needs no inspection
    with pytest.raises(RuleRefusedError, match="no roadworthiness inspection"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    make_inspection(store, vehicle_id, expiry_date="2026-06-02")
    with pytest.raises(RuleRefusedError, match="before the trip ends"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    make_inspection(
        store,
        vehicle_id,
        code="INSP-2",
        inspection_date="2026-05-15",
        expiry_date="2027-05-15",
    )
    critical = make_job(store, vehicle_id, priority="critical", description="steering play")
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
    vehicle_id = make_vehicle(store, odometer_km=55000)
    make_inspection(store, vehicle_id)
    driver_id = make_driver(store)
    trip_id = make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="service is overdue"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    dated = make_vehicle(
        store,
        code="VEH-2",
        last_service_date="2025-01-01",
        next_service_due_date="2026-05-01",
    )
    make_inspection(store, dated, code="INSP-2")
    trip2 = make_trip(
        store, dated, driver_id, code="TRIP-2", start_date="2026-06-10", end_date="2026-06-11"
    )
    with pytest.raises(RuleRefusedError, match="service is overdue"):
        fleet.approve_trip(store, trip2, approved_by="coordinator")


def test_trip_start_and_complete_odometer_discipline(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_approved(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="do not run backwards"):
        fleet.start_trip(store, trip_id, start_odometer_km=49999)
    started = fleet.start_trip(store, trip_id, start_odometer_km=50100)
    assert started.status == "in_progress" and started.started_date == TODAY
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
    assert done.completed_date == TODAY and "washed out" in done.notes
    assert fleet.get_vehicle(store, vehicle_id).odometer_km == 50600
    assert fleet.trips_by_status(store, vehicle_id)["completed"] == 1


def test_start_rechecks_suspension_and_window(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_approved(store, vehicle_id, driver_id)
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
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="open trip"):
        fleet.retire_vehicle(store, vehicle_id, reason="sold")
    with pytest.raises(RuleRefusedError, match="open trip"):
        fleet.retire_driver(store, driver_id, reason="left")
    cancelled = fleet.cancel_trip(store, trip_id, reason="permit delayed")
    assert cancelled.status == "cancelled"
    assert "cancelled: permit delayed" in cancelled.notes
    assert fleet.retire_vehicle(store, vehicle_id, reason="sold").status == "retired"
    with pytest.raises(NotFoundError):
        make_trip(store, 9999, driver_id, code="TRIP-9")
    with pytest.raises(ValidationError, match="predates"):
        make_trip(store, vehicle_id, driver_id, code="TRIP-8", end_date="2026-05-31")


def test_fuel_sequence_and_consumption_segments(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    first = make_fuel(store, vehicle_id, driver_id=driver_id)
    log = fleet.get_fuel_log_by_code(store, "FUEL-1")
    assert log.id == first and log.filled and log.cost_per_litre_cents == 150.0
    with pytest.raises(RuleRefusedError, match="below fuel log FUEL-1"):
        make_fuel(store, vehicle_id, code="FUEL-2", odometer_km=49900, fuel_date="2026-05-25")
    make_fuel(
        store,
        vehicle_id,
        code="FUEL-2",
        odometer_km=50250,
        litres=20.0,
        fuel_date="2026-05-25",
        full_tank=0,
    )
    make_fuel(
        store, vehicle_id, code="FUEL-3", odometer_km=50500, litres=40.0, fuel_date="2026-05-30"
    )
    segments = fleet.consumption_segments(store, vehicle_id)
    assert len(segments) == 1
    assert segments[0]["distance_km"] == 500 and segments[0]["litres"] == 60.0
    assert segments[0]["litres_per_100km"] == 12.0
    assert segments[0]["anomalous"] is False  # ceiling is 12.5
    make_fuel(
        store, vehicle_id, code="FUEL-4", odometer_km=51000, litres=70.0, fuel_date="2026-05-31"
    )
    segments = fleet.consumption_segments(store, vehicle_id)
    assert segments[1]["litres_per_100km"] == 14.0
    assert segments[1]["anomalous"] is True
    assert fleet.get_vehicle(store, vehicle_id).odometer_km == 51000


def test_fuel_trip_must_match_vehicle(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_trip(store, vehicle_id, driver_id)
    other = make_vehicle(store, code="VEH-2")
    with pytest.raises(RuleRefusedError, match="cannot be logged against"):
        make_fuel(store, other, trip_id=trip_id)
    logged = make_fuel(store, vehicle_id, trip_id=trip_id, driver_id=driver_id)
    assert fleet.get_fuel_log(store, logged).trip_id == trip_id


def test_job_lifecycle_and_service_clock_reset(store: Store) -> None:
    vehicle_id, _driver_id = make_ready(store)
    brake = make_job(store, vehicle_id)
    started = fleet.start_job(store, brake, workshop="city motors")
    assert started.status == "in_progress" and started.workshop == "city motors"
    done = fleet.complete_job(store, brake, completed_odometer_km=50300, cost="120.00")
    assert done.status == "completed" and done.cost_cents == 12000
    vehicle = fleet.get_vehicle(store, vehicle_id)
    assert vehicle.odometer_km == 50300
    assert vehicle.last_service_odometer_km == 45000  # brake job is not a service
    service = make_job(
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
    assert vehicle.last_service_date == TODAY
    assert vehicle.next_service_due_date == datetime.date(2026, 11, 28)
    assert vehicle.km_to_service == 10000
    spare = make_job(store, vehicle_id, code="JOB-3", description="duplicate report")
    cancelled = fleet.cancel_job(store, spare, reason="duplicate of JOB-1")
    assert cancelled.status == "cancelled" and cancelled.closed_reason
    assert fleet.jobs_by_status(store, vehicle_id) == {
        "open": 0,
        "in_progress": 0,
        "completed": 2,
        "cancelled": 1,
    }


def test_inspection_fail_holds_vehicle_pass_does_not_return(store: Store) -> None:
    vehicle_id, driver_id = make_ready(store)
    with pytest.raises(ValidationError, match="defects must say"):
        make_inspection(
            store,
            vehicle_id,
            code="INSP-F",
            result="fail",
            inspection_date="2026-05-20",
            expiry_date="2026-06-20",
        )
    failed = make_inspection(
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
    trip_id = make_trip(store, vehicle_id, driver_id)
    with pytest.raises(RuleRefusedError, match="only an active vehicle"):
        fleet.approve_trip(store, trip_id, approved_by="coordinator")
    make_inspection(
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
    vehicle_id, driver_id = make_ready(store)
    trip_id = make_out(store, vehicle_id, driver_id)
    fleet.complete_trip(store, trip_id, end_odometer_km=50400, actual_driving_hours=11.0)
    vehicle_row = fleet.get_vehicle(store, vehicle_id).as_dict()
    assert vehicle_row["required_licence"] == "b" and vehicle_row["live"] is True
    trip_row = fleet.get_trip(store, trip_id).as_dict()
    assert trip_row["distance_km"] == 400 and trip_row["open"] is False
    assert trip_row["window_days"] == 3 and trip_row["start_date"] == "2026-06-01"
