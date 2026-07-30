"""Fleet economics: priced kilometres, shocks, forecasts, replacement."""

import datetime

import pytest

from conftest import maker
from sementa import fleet, fleet_economics
from sementa.errors import ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_vehicle = maker(
    fleet.create_vehicle,
    code="VEH-P1",
    name="Highland pickup",
    kind="pickup",
    registration_plate="SB-2001",
    manufacture_year=2021,
    passenger_seats=4,
    payload_kg=800.0,
    expected_litres_per_100km=10.0,
    odometer_km=50000,
    service_interval_km=10000,
    service_interval_days=180,
    last_service_odometer_km=45000,
    last_service_date="2026-01-01",
)
make_driver = maker(
    fleet.create_driver,
    code="DRV-E1",
    name="Amina Collector",
    licence_number="LIC-9001",
    licence_category="b",
    licence_expiry_date="2027-06-01",
)
make_inspection = maker(
    fleet.record_inspection,
    "vehicle_id",
    code="INSP-E1",
    result="pass",
    inspector="city testing station",
    inspection_date="2026-04-01",
    expiry_date="2027-04-01",
)
make_fuel = maker(
    fleet.record_fuel,
    "vehicle_id",
    code="FUEL-E1",
    odometer_km=50000,
    litres=50.0,
    fuel_date="2026-04-30",
    total_cost="75.00",
)
make_job = maker(
    fleet.report_job,
    "vehicle_id",
    code="JOB-E1",
    kind="brake",
    priority="high",
    description="front brake pads thin",
    reported_date="2026-05-10",
)


def seed_working_pickup(store: Store) -> tuple[int, int]:
    """Pickup with 1,000 completed km, fuel, a brake job, open work."""
    vehicle_id = make_vehicle(store)
    driver_id = make_driver(store)
    make_inspection(store, vehicle_id)
    make_fuel(store, vehicle_id)
    trip_id = fleet.book_trip(
        store,
        code="TRIP-E1",
        vehicle_id=vehicle_id,
        driver_id=driver_id,
        purpose="collect highland cereals",
        purpose_kind="collecting",
        destination="North ridge",
        start_date="2026-05-01",
        end_date="2026-05-03",
        passengers=2,
        load_kg=400.0,
        driving_hours_per_day=5.0,
    ).id
    fleet.approve_trip(store, trip_id, approved_by="coordinator")
    fleet.start_trip(store, trip_id, start_odometer_km=50000, started_date="2026-05-01")
    fleet.complete_trip(
        store,
        trip_id,
        end_odometer_km=51000,
        actual_driving_hours=15.0,
        completed_date="2026-05-03",
    )
    make_fuel(
        store,
        vehicle_id,
        code="FUEL-E2",
        odometer_km=51000,
        litres=100.0,
        fuel_date="2026-05-04",
        total_cost="150.00",
    )
    brake_id = make_job(store, vehicle_id)
    fleet.complete_job(
        store, brake_id, completed_odometer_km=51000, completed_date="2026-05-12", cost="200.00"
    )
    make_job(
        store,
        vehicle_id,
        code="JOB-E2",
        description="engine knock under load",
        kind="engine",
        priority="critical",
        reported_date="2026-05-28",
    )
    return vehicle_id, driver_id


def seed_tired_van(store: Store) -> int:
    """Old petrol van: no trips, a paid service, three critical jobs."""
    van_id = make_vehicle(
        store,
        code="VEH-V1",
        name="Old nursery van",
        kind="van",
        registration_plate="SB-2002",
        manufacture_year=2012,
        passenger_seats=6,
        payload_kg=900.0,
        expected_litres_per_100km=14.0,
        fuel_type="petrol",
        odometer_km=280000,
        last_service_odometer_km=275000,
        last_service_date="2025-01-01",
        next_service_due_date="2026-12-01",
    )
    make_fuel(
        store,
        van_id,
        code="FUEL-E3",
        odometer_km=280000,
        litres=20.0,
        fuel_date="2026-05-20",
        total_cost="40.00",
    )
    service_id = make_job(
        store,
        van_id,
        code="JOB-E3",
        description="annual service",
        kind="service",
        priority="normal",
        reported_date="2026-05-15",
    )
    fleet.complete_job(
        store, service_id, completed_odometer_km=280000, completed_date="2026-05-16", cost="300.00"
    )
    for number in range(3):
        make_job(
            store,
            van_id,
            code=f"JOB-E4{number}",
            description="critical defect",
            kind="engine",
            priority="critical",
            reported_date="2026-05-25",
        )
    fleet.vehicle_maintenance(store, van_id, reason="awaiting parts")
    return van_id


def test_kind_cost_per_km_weights_by_distance(store: Store) -> None:
    seed_working_pickup(store)
    seed_tired_van(store)
    rows = {row["kind"]: row for row in fleet_economics.kind_cost_per_km(store)}
    pickup = rows["pickup"]
    assert pickup["distance_km"] == 1000
    assert pickup["fuel_cents"] == 22500
    assert pickup["workshop_cents"] == 20000
    assert pickup["total_cents_per_km"] == 42.5
    assert pickup["fuel_cents_per_km"] == 22.5
    assert pickup["litres_per_100km"] == 15.0
    assert pickup["median_vehicle_cents_per_km"] == 42.5
    assert pickup["distance_share_percent"] == 100.0
    van = rows["van"]
    assert van["distance_km"] == 0
    assert van["total_cents_per_km"] is None
    assert van["cheapest_vehicle"] is None
    windowed = fleet_economics.kind_cost_per_km(store, since=datetime.date(2026, 5, 4), until=TODAY)
    pickup_window = next(row for row in windowed if row["kind"] == "pickup")
    assert pickup_window["distance_km"] == 0
    assert pickup_window["fuel_cents"] == 15000
    with pytest.raises(ValidationError, match="predates"):
        fleet_economics.kind_cost_per_km(store, since=TODAY, until=datetime.date(2026, 1, 1))


def test_fuel_price_sensitivity_reprices_same_litres(store: Store) -> None:
    seed_working_pickup(store)
    seed_tired_van(store)
    rows = {row["fuel_type"]: row for row in fleet_economics.fuel_price_sensitivity(store)}
    diesel = rows["diesel"]
    assert diesel["litres"] == 150.0
    assert diesel["weighted_price_cents_per_litre"] == 150.0
    assert diesel["fuel_cents_per_km"] == 22.5
    scenarios = diesel["scenarios"]
    assert isinstance(scenarios, dict)
    assert scenarios["+10%"]["delta_cents"] == 2250
    assert scenarios["+10%"]["fuel_cents_per_km"] == 24.75
    assert scenarios["-20%"]["spend_cents"] == 18000
    petrol = rows["petrol"]
    assert petrol["completed_distance_km"] == 0
    assert petrol["fuel_cents_per_km"] is None
    with pytest.raises(ValidationError, match="at or below zero"):
        fleet_economics.fuel_price_sensitivity(store, shocks_percent=[-100.0])
    with pytest.raises(ValidationError, match="at least one"):
        fleet_economics.fuel_price_sensitivity(store, shocks_percent=[])


def test_maintenance_forecast_names_its_three_legs(store: Store) -> None:
    seed_working_pickup(store)
    seed_tired_van(store)
    rows = {
        row["vehicle_code"]: row
        for row in fleet_economics.maintenance_cost_forecast(store, today=TODAY)
    }
    pickup = rows["VEH-P1"]
    assert pickup["projected_km"] == 5806.5
    assert pickup["wear_cents_per_km"] == 20.0
    assert pickup["recurring_cents"] == 116130
    assert pickup["services_expected"] == 1
    assert pickup["service_price_cents"] == 30000.0
    assert pickup["service_price_basis"] == "fleet_kind_history"
    assert pickup["open_work_cents"] == 25000
    assert pickup["open_price_bases"] == {"fleet_history": 1}
    assert pickup["forecast_cents"] == 171130
    assert pickup["confidence"] == "low"
    by_kind = fleet_economics.maintenance_forecast_by_kind(store, today=TODAY)
    assert sum(int(str(row["forecast_cents"])) for row in by_kind) == sum(
        int(str(row["forecast_cents"])) for row in rows.values()
    )
    with pytest.raises(ValidationError, match="positive"):
        fleet_economics.maintenance_cost_forecast(store, horizon_days=0)


def test_driver_hours_utilisation_against_contract(store: Store) -> None:
    seed_working_pickup(store)
    rows = fleet_economics.driver_hours_utilisation(store, today=TODAY)
    assert len(rows) == 1
    driver = rows[0]
    assert driver["actual_hours"] == 15.0
    assert driver["planned_hours"] == 15.0
    assert driver["plan_adherence_percent"] == 100.0
    assert driver["contracted_hours"] == 514.29
    assert driver["utilisation_percent"] == 2.9
    assert driver["km_per_hour"] == 66.7
    assert driver["driving_days"] == 3
    assert driver["peak_week_hours"] == 15.0
    assert driver["headroom_hours_per_day"] == 4.0
    with pytest.raises(ValidationError, match="positive"):
        fleet_economics.driver_hours_utilisation(store, window_days=0)


def test_replacement_scoring_ranks_tired_van_first(store: Store) -> None:
    seed_working_pickup(store)
    seed_tired_van(store)
    ranking = fleet_economics.replacement_scoring(store, today=TODAY)
    van, pickup = ranking[0], ranking[1]
    assert van["vehicle_code"] == "VEH-V1"
    assert van["rank"] == 1
    assert van["band"] == "watch"
    assert van["score"] == 43.0
    reasons = van["reasons"]
    assert isinstance(reasons, list)
    assert any("14 years old" in reason for reason in reasons)
    assert any("280000 km" in reason for reason in reasons)
    assert pickup["band"] == "keep"
    assert pickup["annual_saving_cents"] == 0
    age_only = fleet_economics.replacement_scoring(store, today=TODAY, weights={"age": 2.0})
    assert age_only[0]["score"] == 93.3
    with pytest.raises(ValidationError, match="unknown"):
        fleet_economics.replacement_scoring(store, weights={"colour": 1.0})
    with pytest.raises(ValidationError, match="above zero"):
        fleet_economics.replacement_scoring(store, weights={"age": 0.0})


def test_trip_unit_economics_and_overview(store: Store) -> None:
    seed_working_pickup(store)
    seed_tired_van(store)
    rows = fleet_economics.trip_unit_economics(store)
    assert len(rows) == 1
    collecting = rows[0]
    assert collecting["passenger_km"] == 2000
    assert collecting["tonne_km"] == 400.0
    assert collecting["charged_cents"] == 42500
    assert collecting["cents_per_passenger_km"] == 21.25
    assert collecting["cents_per_tonne_km"] == 106.25
    assert collecting["seat_occupancy_percent"] == 50.0
    assert collecting["payload_use_percent"] == 50.0
    overview = fleet_economics.economics_overview(store, today=TODAY)
    assert overview["completed_distance_km"] == 1000
    assert overview["fleet_cents_per_km"] == 76.5
    assert overview["dearest_kind"] == "pickup"
    assert overview["top_replacement_candidate"] == "VEH-V1"
    assert overview["driver_hours_hhi"] == 10000
    assert overview["critical_open_jobs"] == 4


def test_empty_fleet_reports_nones_not_zeros(store: Store) -> None:
    assert fleet_economics.kind_cost_per_km(store) == []
    assert fleet_economics.fuel_price_sensitivity(store) == []
    assert fleet_economics.maintenance_cost_forecast(store, today=TODAY) == []
    assert fleet_economics.replacement_scoring(store, today=TODAY) == []
    overview = fleet_economics.economics_overview(store, today=TODAY)
    assert overview["fleet_cents_per_km"] is None
    assert overview["dearest_kind"] is None
    assert overview["driver_hours_hhi"] == 0
