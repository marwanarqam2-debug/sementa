"""Fleet analysis: licence horizon, trip pace, workshop burden.

Reports queue the vehicle or driver demanding action today;
analysis reads the fleet's shape over time -- when licences
fall due by month, how trips accumulate by year and purpose,
which vehicle kinds carry the workshop load, how driving is
spread across drivers, and what fuel actually costs per
kilometre by fuel type.  Every figure states its denominator:
a completion share without the trips behind it, or a cost per
kilometre without the distance behind it, is decoration.
"""

import datetime
import typing

from sementa import declarations, fleet, validation
from sementa.store import Store


def licence_horizon(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live drivers' licence expiries grouped by expiry month.

    Already-expired licences gather under ``expired`` rather
    than their calendar month, because the action they demand
    is the same whatever month they lapsed in.  Medical expiry
    is counted beside licence expiry in the same month bucket
    only when it falls earlier -- the earlier date is the one
    that grounds the driver.
    """
    as_of = validation.resolve_today(today)
    months: dict[str, dict[str, object]] = {}
    for driver in fleet.list_drivers(store, limit=10000):
        if not driver.live:
            continue
        due = driver.licence_expiry_date
        if driver.medical_expiry_date is not None and driver.medical_expiry_date < due:
            due = driver.medical_expiry_date
        key = "expired" if due < as_of else due.strftime("%Y-%m")
        entry = months.setdefault(key, {"period": key, "drivers": 0, "categories": {}})
        validation.bump(entry, "drivers")
        categories = typing.cast(dict[str, int], entry["categories"])
        categories[driver.licence_category] = categories.get(driver.licence_category, 0) + 1
    order = {"expired": ""}
    return [months[key] for key in sorted(months, key=lambda k: order.get(k, k))]


def trip_trend(store: Store) -> list[dict[str, object]]:
    """Trips by start year: completed, cancelled, open, distance.

    Distance sums completed trips only, from odometer pairs;
    a booked trip's window is a promise, not kilometres.
    """
    years: dict[int, dict[str, object]] = {}
    for trip in fleet.list_trips(store, limit=10000):
        entry = years.setdefault(
            trip.start_date.year,
            {
                "year": trip.start_date.year,
                "trips": 0,
                "completed": 0,
                "cancelled": 0,
                "open": 0,
                "distance_km": 0,
                "driving_hours": 0.0,
            },
        )
        validation.bump(entry, "trips")
        if trip.open:
            validation.bump(entry, "open")
        elif trip.status == "completed":
            validation.bump(entry, "completed")
            if trip.distance_km is not None:
                entry["distance_km"] = int(str(entry["distance_km"])) + trip.distance_km
            if trip.actual_driving_hours is not None:
                validation.add_float(entry, "driving_hours", trip.actual_driving_hours)
        elif trip.status == "cancelled":
            validation.bump(entry, "cancelled")
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        entry["completion_percent"] = validation.percent(
            int(str(entry["completed"])), int(str(entry["trips"]))
        )
        rows.append(entry)
    return rows


def purpose_mix(store: Store) -> list[dict[str, object]]:
    """Trips and completed distance by purpose kind, busiest first."""
    purposes: dict[str, dict[str, object]] = {
        kind: {"purpose_kind": kind, "trips": 0, "completed": 0, "distance_km": 0}
        for kind in declarations.FLEET_TRIP_PURPOSES
    }
    for trip in fleet.list_trips(store, limit=10000):
        entry = purposes.setdefault(
            trip.purpose_kind,
            {"purpose_kind": trip.purpose_kind, "trips": 0, "completed": 0, "distance_km": 0},
        )
        validation.bump(entry, "trips")
        if trip.status == "completed":
            validation.bump(entry, "completed")
            if trip.distance_km is not None:
                entry["distance_km"] = int(str(entry["distance_km"])) + trip.distance_km
    rows = [row for row in purposes.values() if int(str(row["trips"])) > 0]
    return sorted(rows, key=lambda r: (-int(str(r["trips"])), str(r["purpose_kind"])))


def workshop_burden(store: Store) -> list[dict[str, object]]:
    """Maintenance jobs by kind: open beside completed, cost stated.

    Cost sums completed jobs that recorded one; ``costed_jobs``
    beside it says how much of the burden that total covers.
    """

    def bucket(kind: str) -> dict[str, object]:
        return {
            "kind": kind,
            "jobs": 0,
            "open": 0,
            "critical_open": 0,
            "completed": 0,
            "costed_jobs": 0,
            "cost_cents": 0,
        }

    kinds = {kind: bucket(kind) for kind in declarations.FLEET_JOB_KINDS}
    for job in fleet.list_jobs(store, limit=10000):
        entry = kinds.setdefault(job.kind, bucket(job.kind))
        validation.bump(entry, "jobs")
        if job.open:
            validation.bump(entry, "open")
            if job.priority == "critical":
                validation.bump(entry, "critical_open")
        elif job.status == "completed":
            validation.bump(entry, "completed")
            if job.cost_cents is not None:
                validation.bump(entry, "costed_jobs")
                entry["cost_cents"] = int(str(entry["cost_cents"])) + job.cost_cents
    rows = [row for row in kinds.values() if int(str(row["jobs"])) > 0]
    return sorted(
        rows,
        key=lambda r: (-int(str(r["critical_open"])), -int(str(r["open"])), str(r["kind"])),
    )


def driver_load(store: Store) -> list[dict[str, object]]:
    """Completed trips, distance, and hours per driver, busiest first.

    Concentration is the point: when one driver carries most
    distance, rest rules and licence renewal stop being
    paperwork and become the fleet's single point of failure.
    """
    drivers = {driver.id: driver for driver in fleet.list_drivers(store, limit=10000)}
    loads: dict[int, dict[str, object]] = {}
    for trip in fleet.list_trips(store, limit=10000):
        if trip.status != "completed":
            continue
        driver = drivers.get(trip.driver_id)
        entry = loads.setdefault(
            trip.driver_id,
            {
                "driver_id": trip.driver_id,
                "driver_code": driver.code if driver else "unknown",
                "licence_category": driver.licence_category if driver else "unknown",
                "completed_trips": 0,
                "distance_km": 0,
                "driving_hours": 0.0,
            },
        )
        validation.bump(entry, "completed_trips")
        if trip.distance_km is not None:
            entry["distance_km"] = int(str(entry["distance_km"])) + trip.distance_km
        if trip.actual_driving_hours is not None:
            validation.add_float(entry, "driving_hours", trip.actual_driving_hours)
    total_distance = sum(int(str(row["distance_km"])) for row in loads.values())
    rows: list[dict[str, object]] = []
    for entry in loads.values():
        entry["distance_share_percent"] = validation.percent(
            int(str(entry["distance_km"])), total_distance
        )
        rows.append(entry)
    return sorted(rows, key=lambda r: (-int(str(r["distance_km"])), str(r["driver_code"])))


def fuel_economy(store: Store) -> list[dict[str, object]]:
    """Fuel bought and paid for by fuel type, cost per litre stated.

    Litres and cost come from the same logs, so the per-litre
    figure is a weighted price, not an average of prices --
    a small expensive fill cannot outvote a tankful.
    """
    vehicles = {vehicle.id: vehicle for vehicle in fleet.list_vehicles(store, limit=10000)}
    fuels: dict[str, dict[str, object]] = {
        kind: {"fuel_type": kind, "logs": 0, "litres": 0.0, "cost_cents": 0, "vehicles": set()}
        for kind in declarations.FLEET_FUEL_TYPES
    }
    for log in fleet.list_fuel_logs(store, limit=10000):
        vehicle = vehicles.get(log.vehicle_id)
        kind = vehicle.fuel_type if vehicle is not None else "unknown"
        entry = fuels.setdefault(
            kind, {"fuel_type": kind, "logs": 0, "litres": 0.0, "cost_cents": 0, "vehicles": set()}
        )
        validation.bump(entry, "logs")
        validation.add_float(entry, "litres", log.litres)
        entry["cost_cents"] = int(str(entry["cost_cents"])) + log.total_cost_cents
        typing.cast(set[int], entry["vehicles"]).add(log.vehicle_id)
    rows: list[dict[str, object]] = []
    for entry in fuels.values():
        if int(str(entry["logs"])) == 0:
            continue
        litres = float(str(entry["litres"]))
        entry["vehicles"] = len(typing.cast(set[int], entry["vehicles"]))
        entry["cost_per_litre_cents"] = (
            round(int(str(entry["cost_cents"])) / litres, 2) if litres else None
        )
        rows.append(entry)
    return sorted(rows, key=lambda r: (-float(str(r["litres"])), str(r["fuel_type"])))


def vehicle_age_profile(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live vehicles by age band, odometer and service state stated.

    Age alone condemns nobody -- a fifteen-year pickup with a
    fresh inspection outranks a five-year van overdue service --
    so each band carries its overdue count beside its size, and
    replacement arguments must quote both.
    """
    as_of = validation.resolve_today(today)
    bands: dict[str, dict[str, object]] = {}
    for vehicle in fleet.list_vehicles(store, limit=10000):
        if not vehicle.live:
            continue
        age = as_of.year - vehicle.manufacture_year
        band = "0-4" if age < 5 else "5-9" if age < 10 else "10-14" if age < 15 else "15+"
        entry = bands.setdefault(
            band,
            {
                "age_band": band,
                "vehicles": 0,
                "service_overdue": 0,
                "in_maintenance": 0,
                "total_odometer_km": 0,
            },
        )
        validation.bump(entry, "vehicles")
        if fleet.service_state(vehicle, as_of)["overdue"]:
            validation.bump(entry, "service_overdue")
        if vehicle.status == "maintenance":
            validation.bump(entry, "in_maintenance")
        entry["total_odometer_km"] = int(str(entry["total_odometer_km"])) + vehicle.odometer_km
    order = {"0-4": 0, "5-9": 1, "10-14": 2, "15+": 3}
    rows: list[dict[str, object]] = []
    for band in sorted(bands, key=lambda name: order[name]):
        entry = bands[band]
        entry["mean_odometer_km"] = round(
            int(str(entry["total_odometer_km"])) / int(str(entry["vehicles"]))
        )
        rows.append(entry)
    return rows


def inspection_outcomes(store: Store) -> list[dict[str, object]]:
    """Inspection results by kind and year, fail share stated.

    Roadworthiness fails hold vehicles; safety and emissions
    fails are evidence.  Keeping kinds apart stops a run of
    emissions advisories from masquerading as a roadworthiness
    crisis, and vice versa.
    """
    groups: dict[tuple[str, int], dict[str, object]] = {}
    for inspection in fleet.list_inspections(store, limit=10000):
        key = (inspection.kind, inspection.inspection_date.year)
        entry = groups.setdefault(
            key,
            {
                "kind": inspection.kind,
                "year": inspection.inspection_date.year,
                "inspections": 0,
                "passed": 0,
                "failed": 0,
            },
        )
        validation.bump(entry, "inspections")
        validation.bump(entry, "passed" if inspection.passed else "failed")
    rows: list[dict[str, object]] = []
    for key in sorted(groups):
        entry = groups[key]
        entry["fail_percent"] = validation.percent(
            int(str(entry["failed"])), int(str(entry["inspections"]))
        )
        rows.append(entry)
    return rows


def job_ageing(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open maintenance jobs by age band and priority.

    A critical job opened yesterday and one opened last season
    are different management failures; the bands separate the
    workshop queue that is moving from the one being ignored.
    """
    as_of = validation.resolve_today(today)
    bands: dict[str, dict[str, object]] = {}
    for job in fleet.list_jobs(store, limit=10000):
        if not job.open:
            continue
        age = (as_of - job.reported_date).days
        band = "0-7" if age <= 7 else "8-30" if age <= 30 else "31-90" if age <= 90 else "91+"
        entry = bands.setdefault(
            band,
            {
                "age_band": band,
                "open_jobs": 0,
                "critical": 0,
                "high": 0,
                "overdue": 0,
                "oldest_days": 0,
            },
        )
        validation.bump(entry, "open_jobs")
        if job.priority in ("critical", "high"):
            validation.bump(entry, job.priority)
        if job.due_date is not None and job.due_date < as_of:
            validation.bump(entry, "overdue")
        entry["oldest_days"] = max(int(str(entry["oldest_days"])), age)
    order = {"0-7": 0, "8-30": 1, "31-90": 2, "91+": 3}
    return [bands[band] for band in sorted(bands, key=lambda name: order[name])]


def seasonal_demand(store: Store) -> list[dict[str, object]]:
    """Trips starting by calendar month, all years folded together.

    Collecting and harvest peaks repeat with the seasons, not
    the year: folding years shows which months the fleet is
    fought over, so renewals and services can be diary-planned
    into the quiet months instead of the peak.
    """
    months: dict[int, dict[str, object]] = {
        month: {"month": month, "trips": 0, "completed": 0, "distance_km": 0, "vehicle_days": 0}
        for month in range(1, 13)
    }
    for trip in fleet.list_trips(store, limit=10000):
        entry = months[trip.start_date.month]
        validation.bump(entry, "trips")
        entry["vehicle_days"] = int(str(entry["vehicle_days"])) + trip.window_days
        if trip.status == "completed":
            validation.bump(entry, "completed")
            if trip.distance_km is not None:
                entry["distance_km"] = int(str(entry["distance_km"])) + trip.distance_km
    rows = [months[month] for month in range(1, 13) if int(str(months[month]["trips"]))]
    return sorted(rows, key=lambda r: (-int(str(r["vehicle_days"])), int(str(r["month"]))))


def cost_per_km(store: Store) -> list[dict[str, object]]:
    """Fuel and workshop cost per completed kilometre, by vehicle.

    Only vehicles with completed distance appear: a rate over
    no distance is noise.  Fuel bought and jobs completed are
    period costs set against period distance, so the figure
    compares vehicles fairly only over a season, not a week.
    """
    rows: list[dict[str, object]] = []
    for vehicle in fleet.list_vehicles(store, limit=10000):
        trips = fleet.vehicle_trips(store, vehicle.id)
        distance = sum(trip.distance_km or 0 for trip in trips if trip.status == "completed")
        if not distance:
            continue
        fuel_cents = sum(log.total_cost_cents for log in fleet.vehicle_fuel_logs(store, vehicle.id))
        job_cents = sum(
            job.cost_cents or 0
            for job in fleet.vehicle_jobs(store, vehicle.id)
            if job.status == "completed"
        )
        rows.append(
            {
                "vehicle_code": vehicle.code,
                "kind": vehicle.kind,
                "distance_km": distance,
                "fuel_cost_cents": fuel_cents,
                "job_cost_cents": job_cents,
                "total_cost_cents": fuel_cents + job_cents,
                "cost_per_km_cents": round((fuel_cents + job_cents) / distance, 2),
            }
        )
    return sorted(rows, key=lambda r: (-float(str(r["cost_per_km_cents"])), str(r["vehicle_code"])))


def licence_coverage(store: Store) -> list[dict[str, object]]:
    """Live drivers and vehicles by required licence category.

    The mismatch is the story: three minibuses and one d1
    driver is a roster that fails the first sick day, however
    healthy each vehicle looks on its own.  Suspended drivers
    are counted apart, because they cannot cover anything
    until reinstated.
    """
    categories: dict[str, dict[str, object]] = {
        category: {
            "licence_category": category,
            "active_drivers": 0,
            "suspended_drivers": 0,
            "vehicles_requiring": 0,
        }
        for category in declarations.FLEET_LICENCE_CATEGORIES
    }
    for driver in fleet.list_drivers(store, limit=10000):
        if not driver.live:
            continue
        entry = categories.setdefault(
            driver.licence_category,
            {
                "licence_category": driver.licence_category,
                "active_drivers": 0,
                "suspended_drivers": 0,
                "vehicles_requiring": 0,
            },
        )
        validation.bump(
            entry, "active_drivers" if driver.status == "active" else "suspended_drivers"
        )
    for vehicle in fleet.list_vehicles(store, limit=10000):
        if vehicle.live:
            validation.bump(categories[vehicle.required_licence], "vehicles_requiring")
    rows: list[dict[str, object]] = []
    for category in declarations.FLEET_LICENCE_CATEGORIES:
        entry = categories[category]
        if not any(int(str(entry[key])) for key in entry if key != "licence_category"):
            continue
        entry["drivers_per_vehicle"] = (
            round(int(str(entry["active_drivers"])) / int(str(entry["vehicles_requiring"])), 2)
            if int(str(entry["vehicles_requiring"]))
            else None
        )
        rows.append(entry)
    return rows


__all__ = [
    "cost_per_km",
    "driver_load",
    "fuel_economy",
    "inspection_outcomes",
    "job_ageing",
    "licence_coverage",
    "licence_horizon",
    "purpose_mix",
    "seasonal_demand",
    "trip_trend",
    "vehicle_age_profile",
    "workshop_burden",
]
