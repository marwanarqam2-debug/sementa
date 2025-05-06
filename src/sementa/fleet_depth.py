"""Fleet depth: briefings, vehicle quality, and previews.

The reports count; this module judges. A briefing translates the
fleet position into sentences a manager can repeat in a meeting,
with the next action named. Vehicle quality grades how well a
vehicle's own record is kept -- inspected, serviced, jobs
answered, fuel accounted -- because a vehicle nobody inspects or
services on time will not be trusted with the collecting mission
that matters. Previews rehearse the gated moves, booking a trip,
approving it, completing it against the odometer, and logging
fuel, naming every blocker before the coordinator commits.

Quality grading in practice:

- Grade vehicles that may still go: active or in maintenance.
  A retired vehicle's record is history, and grading history
  teaches nothing -- though vehicle_quality still answers for
  one, noting its terminal standing.
- Failed or expired roadworthiness costs most, because it
  predicts the cancelled mission -- or worse, the one that went.
- Service overdue costs separately from jobs open: one wants a
  workshop booking, the other wants a decision about a defect.
- Critical jobs and overdue trips cost per incident, as a
  prompt to fix vehicle and diary alike -- not as blame.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never an opinion.
"""

import datetime

from sementa import declarations, fleet, fleet_guidance, fleet_reports, guidance, validation
from sementa.store import Store

# Guidance words live in fleet_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = fleet_guidance.checklist
glossary = fleet_guidance.glossary
frequently_asked = fleet_guidance.frequently_asked


def _fleet_reading(
    expired: int, unroadworthy: int, overdue_service: int, critical: int, overdue_trips: int
) -> str:
    """The one-sentence version of the fleet position."""
    if not (expired or unroadworthy or overdue_service or critical or overdue_trips):
        return "every driver licensed, every vehicle roadworthy; the fleet is current"
    if unroadworthy:
        return (
            f"{unroadworthy} vehicle(s) failed, expired, or were never inspected;"
            " nothing collects until the yard is legal again"
        )
    if expired:
        return (
            f"{expired} driver licence(s) or medical(s) already expired;"
            " renew before the next roster is written around them"
        )
    if critical:
        return (
            f"{critical} critical maintenance job(s) still open;"
            " those vehicles should not carry collectors"
        )
    if overdue_service:
        return (
            f"{overdue_service} vehicle(s) with service overdue;"
            " book the workshop before approval gates start refusing trips"
        )
    return (
        f"{overdue_trips} trip(s) past their promise still open;"
        " drive them, return them, or close them with reasons"
    )


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The fleet position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    licences = fleet_reports.licence_expiry(store, today=as_of)
    expired = [row for row in licences if row["expired"]]
    inspections = fleet_reports.inspection_due(store, today=as_of)
    unroadworthy = [row for row in inspections if row["standing"] != "expiring"]
    maintenance = fleet_reports.maintenance_due(store, today=as_of)
    overdue_service = [row for row in maintenance if row["overdue"]]
    critical = [
        row for row in fleet_reports.job_queue(store, today=as_of) if row["priority"] == "critical"
    ]
    overdue = fleet_reports.overdue_trips(store, today=as_of)
    dashboard = fleet_reports.fleet_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _fleet_reading(
            len(expired), len(unroadworthy), len(overdue_service), len(critical), len(overdue)
        ),
        "licence_expiry": licences,
        "inspection_due": inspections,
        "maintenance_due": maintenance,
        "critical_jobs": critical,
        "overdue_trips": overdue,
        "upcoming_trips": fleet_reports.upcoming_trips(store, today=as_of),
        "census": dashboard["census"],
        "busiest_vehicles": fleet_reports.vehicle_utilisation(store)[:5],
    }


def vehicle_briefing(
    store: Store, vehicle_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One vehicle's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = fleet_reports.vehicle_summary(store, vehicle_id, today=as_of)
    vehicle = fleet.get_vehicle(store, vehicle_id)
    inspection = summary["inspection"]
    standing = str(inspection["standing"]) if isinstance(inspection, dict) else "unknown"
    service = summary["service"]
    overdue = bool(service["overdue"]) if isinstance(service, dict) else False
    critical = int(str(summary["open_critical_jobs"]))
    if vehicle.status == "retired":
        reading = f"retired ({vehicle.status_reason}); its trips and fuel are history"
    elif vehicle.status == "maintenance":
        reading = (
            f"held in maintenance ({vehicle.status_reason});"
            f" inspection {standing}, {critical} critical job(s) open"
        )
    elif standing != "roadworthy":
        reading = (
            f"active {vehicle.kind} but inspection standing is {standing};"
            " approval will refuse trips until that is put right"
        )
    elif critical:
        reading = (
            f"active {vehicle.kind}, roadworthy, but {critical} critical"
            " maintenance job(s) open; approval will refuse trips"
        )
    elif overdue:
        reading = (
            f"active {vehicle.kind}, roadworthy, but service overdue"
            f" at {vehicle.odometer_km} km; book the workshop"
        )
    else:
        reading = (
            f"active {vehicle.kind}, roadworthy, service current"
            f" ({vehicle.km_to_service} km in hand); ready to book"
        )
    return {**summary, "reading": reading}


def vehicle_quality(
    store: Store, vehicle_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one vehicle that may still go."""
    as_of = validation.resolve_today(today)
    vehicle = fleet.get_vehicle(store, vehicle_id)
    summary = fleet_reports.vehicle_summary(store, vehicle_id, today=as_of)
    inspection = summary["inspection"]
    standing = str(inspection["standing"]) if isinstance(inspection, dict) else "unknown"
    service = summary["service"]
    overdue = bool(service["overdue"]) if isinstance(service, dict) else False
    due_soon = bool(service["due_soon"]) if isinstance(service, dict) else False
    jobs = fleet.vehicle_jobs(store, vehicle_id)
    trips = fleet.vehicle_trips(store, vehicle_id)
    anomalies = [row for row in fleet.consumption_segments(store, vehicle_id) if row["anomalous"]]
    grade = guidance.Deductions()
    grade.note(
        f"vehicle is {vehicle.status}; grading is for the record, not the roster",
        when=vehicle.status == "retired",
    )
    grade.deduct(
        25.0,
        f"roadworthiness standing is {standing}; inspect or repair before it carries anyone",
        when=vehicle.live and standing in ("failed", "expired", "never_inspected"),
    )
    grade.deduct(
        8.0,
        "roadworthiness expires inside the warning window; book the test",
        when=vehicle.live and standing == "expiring",
    )
    grade.deduct(
        20.0,
        f"service overdue ({vehicle.km_since_service} km since service); book the workshop",
        when=vehicle.live and overdue,
    )
    grade.deduct(
        8.0,
        f"service due soon ({vehicle.km_to_service} km in hand); plan the booking",
        when=vehicle.live and due_soon,
    )
    critical = [job for job in jobs if job.open and job.priority == "critical"]
    grade.deduct(
        15.0 * len(critical),
        f"{len(critical)} critical maintenance job(s) still open",
        when=bool(critical),
    )
    high = [job for job in jobs if job.open and job.priority == "high"]
    grade.deduct(5.0 * len(high), f"{len(high)} high-priority job(s) still open", when=bool(high))
    overdue_trips = [
        trip
        for trip in trips
        if (trip.status in ("booked", "approved") and trip.start_date < as_of)
        or (trip.status == "in_progress" and trip.end_date < as_of)
    ]
    grade.deduct(
        8.0 * len(overdue_trips),
        f"{len(overdue_trips)} trip(s) past their promise still open",
        when=bool(overdue_trips),
    )
    grade.deduct(
        10.0 * len(anomalies),
        f"{len(anomalies)} fuel segment(s) burning far above expected;"
        " check for leaks, siphoning, or a mislogged fill",
        when=bool(anomalies),
    )
    grade.deduct(
        5.0,
        "no fuel log on record; consumption is unmeasured, not economical",
        when=vehicle.live and not fleet.vehicle_fuel_logs(store, vehicle_id),
    )
    grade.deduct(
        5.0,
        "no notes; quirks, keys, and workshop history unrecorded",
        when=not vehicle.notes,
    )
    return grade.payload(
        "vehicle_code",
        vehicle.code,
        status=vehicle.status,
        kind=vehicle.kind,
        standing=standing,
        odometer_km=vehicle.odometer_km,
        open_critical_jobs=len(critical),
        overdue_trips=len(overdue_trips),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live vehicle graded, worst first: the call list."""
    live = [
        vehicle
        for vehicle in fleet.list_vehicles(store, limit=10000)
        if vehicle.status in declarations.FLEET_LIVE_VEHICLE_STATUSES
    ]
    return guidance.portfolio(store, live, vehicle_quality, today=today)


def trip_preview(
    store: Store,
    vehicle_id: int,
    *,
    driver_id: int,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
    passengers: int = 0,
    load_kg: float = 0.0,
    driving_hours_per_day: float = 0.0,
    stage: str = "book",
) -> dict[str, object]:
    """Whether a window would book or approve, blockers named.

    ``stage`` rehearses booking by default; ``stage=approve``
    adds the roadworthiness, service, and critical-job gates so
    a coordinator can see next month's approval problem today.
    """
    vehicle = fleet.get_vehicle(store, vehicle_id)
    driver = fleet.get_driver(store, driver_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    if stage not in ("book", "approve"):
        raise validation.ValidationError(f"stage must be book or approve: {stage!r}")
    blockers: list[str] = []
    if end < start:
        blockers.append(f"end_date {end} predates start_date {start}")
    else:
        blockers = fleet.trip_blockers(
            store,
            vehicle_id,
            driver_id,
            start,
            end,
            passengers=passengers,
            load_kg=load_kg,
            driving_hours_per_day=driving_hours_per_day,
            stage=stage,
        )
    overlaps = (
        fleet.overlapping_trips(store, vehicle_id=vehicle_id, start_date=start, end_date=end)
        if end >= start
        else []
    )
    return {
        "vehicle_code": vehicle.code,
        "vehicle_status": vehicle.status,
        "driver_code": driver.code,
        "driver_status": driver.status,
        "licence_category": driver.licence_category,
        "required_licence": vehicle.required_licence,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "stage": stage,
        "ready": not blockers,
        "blockers": blockers,
        "overlapping_trips": [row.code for row in overlaps],
    }


def approve_preview(store: Store, trip_id: int) -> dict[str, object]:
    """Whether a booked trip would approve today, gates rehearsed."""
    trip = fleet.get_trip(store, trip_id)
    blockers = fleet.trip_blockers(
        store,
        trip.vehicle_id,
        trip.driver_id,
        trip.start_date,
        trip.end_date,
        passengers=trip.passengers,
        load_kg=trip.load_kg,
        driving_hours_per_day=trip.driving_hours_per_day,
        stage="approve",
        exclude_trip_id=trip_id,
    )
    if trip.status != "booked":
        blockers = [f"trip is {trip.status}; only a booked trip can be approved", *blockers]
    return {
        "trip_code": trip.code,
        "status": trip.status,
        "ready": not blockers,
        "blockers": blockers,
    }


def complete_preview(
    store: Store,
    trip_id: int,
    *,
    end_odometer_km: int | None = None,
    actual_driving_hours: float | None = None,
) -> dict[str, object]:
    """Whether completion would land, odometer gate rehearsed."""
    trip = fleet.get_trip(store, trip_id)
    vehicle = fleet.get_vehicle(store, trip.vehicle_id)
    blockers = fleet.completion_blockers(store, trip_id, end_odometer_km, actual_driving_hours)
    distance = (
        end_odometer_km - trip.start_odometer_km
        if end_odometer_km is not None and trip.start_odometer_km is not None and not blockers
        else None
    )
    return {
        "trip_code": trip.code,
        "status": trip.status,
        "vehicle_code": vehicle.code,
        "vehicle_odometer_km": vehicle.odometer_km,
        "start_odometer_km": trip.start_odometer_km,
        "end_odometer_km": end_odometer_km,
        "distance_km": distance,
        "ready": not blockers,
        "blockers": blockers,
    }


def fuel_preview(
    store: Store,
    vehicle_id: int,
    *,
    odometer_km: int,
    litres: float | None = None,
    fuel_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a fuel log would join the sequence, gate rehearsed."""
    vehicle = fleet.get_vehicle(store, vehicle_id)
    as_of = validation.resolve_today(today)
    bought = validation.optional_past_date("fuel_date", fuel_date, as_of)
    blockers = fleet.fuel_blockers(store, vehicle_id, bought, odometer_km, litres)
    segments = fleet.consumption_segments(store, vehicle_id)
    return {
        "vehicle_code": vehicle.code,
        "vehicle_status": vehicle.status,
        "vehicle_odometer_km": vehicle.odometer_km,
        "fuel_date": bought.isoformat(),
        "odometer_km": odometer_km,
        "litres": litres,
        "latest_litres_per_100km": segments[-1]["litres_per_100km"] if segments else None,
        "expected_litres_per_100km": vehicle.expected_litres_per_100km,
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the fleet reports."""
    return {
        "licence_warning_days": declarations.FLEET_LICENCE_WARNING_DAYS,
        "inspection_warning_days": declarations.FLEET_INSPECTION_WARNING_DAYS,
        "service_warning_km": declarations.FLEET_SERVICE_WARNING_KM,
        "service_warning_days": declarations.FLEET_SERVICE_WARNING_DAYS,
        "max_driving_hours_per_day": declarations.FLEET_MAX_DRIVING_HOURS_PER_DAY,
        "max_consecutive_driving_days": declarations.FLEET_MAX_CONSECUTIVE_DRIVING_DAYS,
        "fuel_anomaly_percent": declarations.FLEET_FUEL_ANOMALY_PERCENT,
        "vehicle_kinds": list(declarations.FLEET_VEHICLE_KINDS),
        "required_licence": dict(declarations.FLEET_REQUIRED_LICENCE),
        "thresholds": {
            "licence": "category must satisfy the vehicle kind and"
            " expiry must cover the trip end date",
            "overlap": "open trips for one vehicle or driver touching," " endpoints included",
            "roadworthiness": "latest inspection passed and valid"
            " through the trip end date, checked at approval",
            "service_overdue": "kilometres since service at the interval,"
            " or due date passed, whichever first",
            "fuel_anomaly": "full-tank segment rate above expected by"
            " more than the anomaly percent",
            "rest": "no seventh consecutive driving day on the roster",
        },
        "notes": [
            "Passenger seats exclude the driver, everywhere.",
            "Licence branches do not cross: truck is not minibus.",
            "Licence expiry is judged at the trip's end, not start.",
            "Booking judges what waiting cannot fix; approval the rest.",
            "A vehicle in maintenance may be booked, never approved.",
            "The latest inspection governs; a fail outvotes an old pass.",
            "A failed roadworthiness test holds the vehicle at once.",
            "A later pass does not return it; a person does.",
            "Only a service job resets the service clocks.",
            "Odometers move forward only, in every gate.",
            "Consumption is measured between full tanks only.",
            "Part fills join the next segment; they invent no rate.",
            "Utilisation sums completed trips, never bookings.",
            "Critical open jobs block approval, by design.",
            "Previews name blockers with the operations' own logic.",
            "Quality grades live vehicles; retired is history.",
            "The dashboard fails loudly while missions can still move.",
        ],
    }


__all__ = [
    "approve_preview",
    "briefing",
    "checklist",
    "complete_preview",
    "frequently_asked",
    "fuel_preview",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "trip_preview",
    "vehicle_briefing",
    "vehicle_quality",
]
