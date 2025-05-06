"""Fleet reports: who may drive, what may go, what is owed.

The core module records vehicles, drivers, trips, fuel, jobs,
and inspections; these reports read them back as fleet
management. Four questions dominate the morning. Which drivers
may still legally drive, and whose licence or medical runs out
soon. Which vehicles are roadworthy, whose inspection has
failed or expires, and whose service is overdue by kilometres
or calendar. What was promised but not driven -- bookings past
their start, trips still out past their return. And what the
kilometres cost, with fuel consumption judged between full
tanks against each vehicle's own expected figure.

Reading the numbers honestly:

- Expiry queues name expired and expiring apart by sign:
  ``days_left`` negative is already illegal, small positive is
  a diary entry. Merging them hides which morning it is.
- Roadworthiness judges the latest inspection only. A fail
  yesterday outvotes a pass with months left, and a vehicle
  never inspected is named as such, not assumed sound.
- Consumption is measured between full tanks only, with the
  segment's distance and litres beside the rate. A rate over
  40 km is noise wearing a uniform; the segment says so.
- Utilisation sums completed trips only. Booked kilometres are
  a promise, and adding promises to deliveries is how a fleet
  looks busy while collectors walk.
- The census names every kind and status even at zero, so the
  grid's shape never changes between meetings.
"""

import datetime

from sementa import declarations, fleet, validation
from sementa.store import Store


def fleet_census(store: Store) -> dict[str, object]:
    """Vehicles by kind and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        kind: dict.fromkeys(declarations.FLEET_VEHICLE_STATUSES, 0)
        for kind in declarations.FLEET_VEHICLE_KINDS
    }
    for vehicle in fleet.list_vehicles(store, limit=10000):
        grid[vehicle.kind][vehicle.status] += 1
    kind_rows = [
        {
            "kind": kind,
            "required_licence": declarations.FLEET_REQUIRED_LICENCE[kind],
            **grid[kind],
            "live_total": sum(
                grid[kind][status] for status in declarations.FLEET_LIVE_VEHICLE_STATUSES
            ),
            "total": sum(grid[kind].values()),
        }
        for kind in declarations.FLEET_VEHICLE_KINDS
    ]
    return {
        "vehicle_kinds": kind_rows,
        "vehicles_by_status": {
            status: sum(grid[kind][status] for kind in grid)
            for status in declarations.FLEET_VEHICLE_STATUSES
        },
        "drivers_by_status": store.grouped_counts("fleet_drivers", "status"),
        "drivers_by_category": store.grouped_counts("fleet_drivers", "licence_category"),
        "trips_by_status": store.grouped_counts("fleet_trips", "status"),
        "jobs_by_status": store.grouped_counts("fleet_maintenance_jobs", "status"),
    }


def licence_expiry(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.FLEET_LICENCE_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Live drivers whose licence or medical expires soon or has.

    Soonest expiry first, expired before expiring by the sign of
    ``days_left``. Suspended drivers stay in the queue: their
    licence clock runs whether or not they are driving.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=730)
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for driver in fleet.list_drivers(store, limit=10000):
        if not driver.live:
            continue
        licence_days = (driver.licence_expiry_date - as_of).days
        medical_days = (
            (driver.medical_expiry_date - as_of).days
            if driver.medical_expiry_date is not None
            else None
        )
        soonest = min(value for value in (licence_days, medical_days) if value is not None)
        if soonest > window:
            continue
        rows.append(
            {
                "driver_id": driver.id,
                "driver_code": driver.code,
                "name": driver.name,
                "status": driver.status,
                "licence_category": driver.licence_category,
                "licence_expiry_date": driver.licence_expiry_date.isoformat(),
                "licence_days_left": licence_days,
                "medical_expiry_date": (
                    driver.medical_expiry_date.isoformat() if driver.medical_expiry_date else None
                ),
                "medical_days_left": medical_days,
                "expired": soonest < 0,
                "days_left": soonest,
            }
        )
    rows.sort(key=lambda row: (int(str(row["days_left"])), str(row["driver_code"])))
    return rows


def _inspection_row(
    store: Store, vehicle: fleet.FleetVehicle, as_of: datetime.date
) -> dict[str, object]:
    """One vehicle with its governing inspection judged, once."""
    latest = fleet.latest_inspection(store, vehicle.id)
    if latest is None:
        standing = "never_inspected"
    elif not latest.passed:
        standing = "failed"
    elif latest.expiry_date < as_of:
        standing = "expired"
    elif (latest.expiry_date - as_of).days <= declarations.FLEET_INSPECTION_WARNING_DAYS:
        standing = "expiring"
    else:
        standing = "roadworthy"
    return {
        "vehicle_id": vehicle.id,
        "vehicle_code": vehicle.code,
        "kind": vehicle.kind,
        "status": vehicle.status,
        "standing": standing,
        "latest_code": latest.code if latest else None,
        "latest_date": latest.inspection_date.isoformat() if latest else None,
        "latest_result": latest.result if latest else None,
        "expiry_date": latest.expiry_date.isoformat() if latest else None,
        "days_left": (latest.expiry_date - as_of).days if latest else None,
        "defects": latest.defects if latest else "",
    }


def inspection_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live vehicles not cleanly roadworthy, worst standing first.

    Failed before never-inspected before expired before
    expiring: a known defect outranks an unknown, and an unknown
    outranks a date that merely passed.
    """
    as_of = validation.resolve_today(today)
    rank = {"failed": 0, "never_inspected": 1, "expired": 2, "expiring": 3}
    rows = [
        _inspection_row(store, vehicle, as_of)
        for vehicle in fleet.list_vehicles(store, limit=10000)
        if vehicle.live
    ]
    rows = [row for row in rows if row["standing"] != "roadworthy"]
    rows.sort(
        key=lambda row: (
            rank[str(row["standing"])],
            int(str(row["days_left"] or 0)),
            str(row["vehicle_code"]),
        )
    )
    return rows


def maintenance_due(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live vehicles with service overdue or due soon, worst first.

    Both clocks are stated -- kilometres to service and days to
    the due date -- because a vehicle can be young in kilometres
    and old in calendar, and the remedy differs. Open critical
    and high jobs ride along as counts.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for vehicle in fleet.list_vehicles(store, limit=10000):
        if not vehicle.live:
            continue
        state = fleet.service_state(vehicle, as_of)
        if not state["overdue"] and not state["due_soon"]:
            continue
        jobs = [job for job in fleet.vehicle_jobs(store, vehicle.id) if job.open]
        rows.append(
            {
                "vehicle_id": vehicle.id,
                "vehicle_code": vehicle.code,
                "kind": vehicle.kind,
                "status": vehicle.status,
                "odometer_km": vehicle.odometer_km,
                "km_since_service": state["km_since_service"],
                "km_to_service": state["km_to_service"],
                "next_service_due_date": (
                    vehicle.next_service_due_date.isoformat()
                    if vehicle.next_service_due_date
                    else None
                ),
                "days_to_service": state["days_to_service"],
                "overdue": state["overdue"],
                "open_critical_jobs": sum(1 for job in jobs if job.priority == "critical"),
                "open_high_jobs": sum(1 for job in jobs if job.priority == "high"),
            }
        )
    rows.sort(
        key=lambda row: (
            not bool(row["overdue"]),
            int(str(row["km_to_service"])),
            str(row["vehicle_code"]),
        )
    )
    return rows


def job_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open maintenance jobs, critical and most overdue first."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for job in fleet.list_jobs(store, limit=10000):
        if not job.open:
            continue
        vehicle = fleet.get_vehicle(store, job.vehicle_id)
        rows.append(
            {
                "job_id": job.id,
                "job_code": job.code,
                "vehicle_code": vehicle.code,
                "kind": job.kind,
                "priority": job.priority,
                "status": job.status,
                "description": job.description,
                "reported_date": job.reported_date.isoformat(),
                "age_days": (as_of - job.reported_date).days,
                "due_date": job.due_date.isoformat() if job.due_date else None,
                "days_overdue": (as_of - job.due_date).days if job.due_date else None,
                "workshop": job.workshop,
            }
        )
    rows.sort(
        key=lambda row: (
            declarations.FLEET_JOB_PRIORITY_RANK[str(row["priority"])],
            -int(str(row["days_overdue"] or 0)),
            -int(str(row["age_days"])),
            str(row["job_code"]),
        )
    )
    return rows


def _trip_row(store: Store, trip: fleet.FleetTrip, as_of: datetime.date) -> dict[str, object]:
    """One trip with vehicle and driver identity joined."""
    vehicle = fleet.get_vehicle(store, trip.vehicle_id)
    driver = fleet.get_driver(store, trip.driver_id)
    return {
        "trip_id": trip.id,
        "trip_code": trip.code,
        "vehicle_code": vehicle.code,
        "driver_code": driver.code,
        "mission_id": trip.mission_id,
        "purpose_kind": trip.purpose_kind,
        "destination": trip.destination,
        "start_date": trip.start_date.isoformat(),
        "end_date": trip.end_date.isoformat(),
        "status": trip.status,
        "days_overdue": max(
            0,
            (as_of - trip.end_date).days
            if trip.status == "in_progress"
            else (as_of - trip.start_date).days,
        ),
    }


def overdue_trips(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Trips past their promise: not started, or still out.

    A booked trip whose start passed and a vehicle still out
    past its return are different failures -- never went, or
    never came back -- and the status column keeps them apart.
    """
    as_of = validation.resolve_today(today)
    rows = []
    for trip in fleet.list_trips(store, limit=10000):
        late_start = trip.status in ("booked", "approved") and trip.start_date < as_of
        late_return = trip.status == "in_progress" and trip.end_date < as_of
        if late_start or late_return:
            rows.append(_trip_row(store, trip, as_of))
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["trip_code"])))
    return rows


def upcoming_trips(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = 14,
) -> list[dict[str, object]]:
    """Booked and approved trips starting inside the window."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = [
        _trip_row(store, trip, as_of)
        for trip in fleet.list_trips(store, limit=10000)
        if trip.status in ("booked", "approved")
        and as_of <= trip.start_date <= as_of + datetime.timedelta(days=window)
    ]
    rows.sort(key=lambda row: (str(row["start_date"]), str(row["trip_code"])))
    return rows


def fuel_anomalies(store: Store) -> list[dict[str, object]]:
    """Full-tank segments burning far above the expected figure.

    Worst excess first. The segment's distance rides beside the
    rate so a short, noisy segment can be weighed as one.
    """
    rows: list[dict[str, object]] = []
    for vehicle in fleet.list_vehicles(store, limit=10000):
        for segment in fleet.consumption_segments(store, vehicle.id):
            if segment["anomalous"]:
                excess = round(
                    100.0
                    * (
                        float(str(segment["litres_per_100km"]))
                        / float(str(segment["expected_litres_per_100km"]))
                        - 1.0
                    ),
                    1,
                )
                rows.append({**segment, "excess_percent": excess})
    rows.sort(key=lambda row: (-float(str(row["excess_percent"])), str(row["vehicle_code"])))
    return rows


def vehicle_utilisation(store: Store) -> list[dict[str, object]]:
    """Delivered work per vehicle, busiest first, idle included.

    Completed trips, their odometer kilometres, fuel bought, and
    the latest measured consumption segment. Fuel bought is not
    fuel burned on those trips, and the columns keep them apart.
    """
    rows: list[dict[str, object]] = []
    for vehicle in fleet.list_vehicles(store, limit=10000):
        trips = fleet.vehicle_trips(store, vehicle.id)
        completed = [trip for trip in trips if trip.status == "completed"]
        logs = fleet.vehicle_fuel_logs(store, vehicle.id)
        segments = fleet.consumption_segments(store, vehicle.id)
        rows.append(
            {
                "vehicle_id": vehicle.id,
                "vehicle_code": vehicle.code,
                "kind": vehicle.kind,
                "status": vehicle.status,
                "completed_trips": len(completed),
                "open_trips": sum(1 for trip in trips if trip.open),
                "distance_km": sum(trip.distance_km or 0 for trip in completed),
                "driving_hours": round(
                    sum(trip.actual_driving_hours or 0.0 for trip in completed), 2
                ),
                "fuel_litres_bought": round(sum(log.litres for log in logs), 2),
                "fuel_cost_cents": sum(log.total_cost_cents for log in logs),
                "latest_litres_per_100km": (segments[-1]["litres_per_100km"] if segments else None),
                "anomalous_segments": sum(1 for row in segments if row["anomalous"]),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["distance_km"])), str(row["vehicle_code"])))
    return rows


def driver_hours(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Driving load per driver: hours, kilometres, last trip.

    Completed actuals only, with the consecutive-day run into
    tomorrow stated so tomorrow's roster can respect the rest
    rule before it is broken, not after.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for driver in fleet.list_drivers(store, limit=10000):
        trips = fleet.driver_trips(store, driver.id)
        completed = [trip for trip in trips if trip.status == "completed"]
        last = max((trip.end_date for trip in completed), default=None)
        rows.append(
            {
                "driver_id": driver.id,
                "driver_code": driver.code,
                "name": driver.name,
                "status": driver.status,
                "licence_category": driver.licence_category,
                "completed_trips": len(completed),
                "open_trips": sum(1 for trip in trips if trip.open),
                "distance_km": sum(trip.distance_km or 0 for trip in completed),
                "driving_hours": round(
                    sum(trip.actual_driving_hours or 0.0 for trip in completed), 2
                ),
                "last_trip_end": last.isoformat() if last else None,
                "consecutive_days_into_tomorrow": fleet.consecutive_driving_days(
                    store, driver.id, as_of + datetime.timedelta(days=1)
                ),
            }
        )
    rows.sort(key=lambda row: (-float(str(row["driving_hours"])), str(row["driver_code"])))
    return rows


def vehicle_summary(
    store: Store, vehicle_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One vehicle whole: standing, clocks, trips, jobs, fuel."""
    as_of = validation.resolve_today(today)
    vehicle = fleet.get_vehicle(store, vehicle_id)
    segments = fleet.consumption_segments(store, vehicle_id)
    return {
        "vehicle": vehicle.as_dict(),
        "inspection": _inspection_row(store, vehicle, as_of),
        "service": fleet.service_state(vehicle, as_of),
        "trips_by_status": fleet.trips_by_status(store, vehicle_id),
        "jobs_by_status": fleet.jobs_by_status(store, vehicle_id),
        "open_critical_jobs": sum(
            1
            for job in fleet.vehicle_jobs(store, vehicle_id)
            if job.open and job.priority == "critical"
        ),
        "fuel_logs": len(fleet.vehicle_fuel_logs(store, vehicle_id)),
        "consumption_segments": segments,
        "utilisation": next(
            row for row in vehicle_utilisation(store) if row["vehicle_id"] == vehicle_id
        ),
    }


def driver_summary(
    store: Store, driver_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One driver whole: licence clock, trips, hours, rest run."""
    as_of = validation.resolve_today(today)
    driver = fleet.get_driver(store, driver_id)
    return {
        "driver": driver.as_dict(),
        "licence_days_left": (driver.licence_expiry_date - as_of).days,
        "medical_days_left": (
            (driver.medical_expiry_date - as_of).days if driver.medical_expiry_date else None
        ),
        "trips": len(fleet.driver_trips(store, driver_id)),
        "hours": next(
            row for row in driver_hours(store, today=as_of) if row["driver_id"] == driver_id
        ),
    }


def fleet_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: who may drive, what may go, what is late.

    Health is unforgiving about expired licences, failed or
    expired inspections, overdue service, critical jobs, overdue
    trips, and anomalous fuel, because each is a mission decision
    being made by neglect. Expiring-soon lines are included while
    renewal is still cheap, as with other domains' warning queues.
    """
    as_of = validation.resolve_today(today)
    licences = licence_expiry(store, today=as_of)
    expired_licences = [row for row in licences if row["expired"]]
    inspections = inspection_due(store, today=as_of)
    unroadworthy = [row for row in inspections if row["standing"] != "expiring"]
    maintenance = maintenance_due(store, today=as_of)
    overdue_service = [row for row in maintenance if row["overdue"]]
    jobs = job_queue(store, today=as_of)
    critical = [row for row in jobs if row["priority"] == "critical"]
    overdue = overdue_trips(store, today=as_of)
    anomalies = fuel_anomalies(store)
    return validation.checked_dashboard(
        (len(expired_licences), "{n} driver licence(s) or medical(s) already expired"),
        (len(unroadworthy), "{n} vehicle(s) failed, expired, or never inspected"),
        (len(overdue_service), "{n} vehicle(s) with service overdue"),
        (len(critical), "{n} critical maintenance job(s) still open"),
        (len(overdue), "{n} trip(s) past their promise still open"),
        (len(anomalies), "{n} fuel segment(s) burning far above expected"),
        (
            len(licences) - len(expired_licences),
            "{n} driver licence(s) expiring within"
            f" {declarations.FLEET_LICENCE_WARNING_DAYS} days",
        ),
        (
            len(inspections) - len(unroadworthy),
            "{n} roadworthiness inspection(s) expiring within"
            f" {declarations.FLEET_INSPECTION_WARNING_DAYS} days",
        ),
        (
            len(maintenance) - len(overdue_service),
            "{n} vehicle(s) with service due soon",
        ),
        as_of=as_of.isoformat(),
        census=fleet_census(store),
        licence_expiry=licences,
        inspection_due=inspections,
        maintenance_due=maintenance,
        job_queue=jobs,
        overdue_trips=overdue,
        upcoming_trips=upcoming_trips(store, today=as_of),
        fuel_anomalies=anomalies,
        vehicle_utilisation=vehicle_utilisation(store),
        driver_hours=driver_hours(store, today=as_of),
    )


__all__ = [
    "driver_hours",
    "driver_summary",
    "fleet_census",
    "fleet_dashboard",
    "fuel_anomalies",
    "inspection_due",
    "job_queue",
    "licence_expiry",
    "maintenance_due",
    "overdue_trips",
    "upcoming_trips",
    "vehicle_summary",
    "vehicle_utilisation",
]
