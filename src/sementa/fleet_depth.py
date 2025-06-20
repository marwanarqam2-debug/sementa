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
from sementa.errors import ValidationError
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


def seasonal_readiness(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Whether the fleet could take next month's peak, judged plainly.

    Readiness is the minimum of three independent ceilings, not
    an average: roadworthy vehicles, drivers whose licence and
    medical cover the whole of next month, and vehicles whose
    service clocks survive it.  A fleet with ten vehicles and
    two licensed drivers is a two-vehicle fleet, and saying so
    before the collecting season is the entire point.  Each
    ceiling names its limiting codes so the remedy -- renew,
    inspect, service -- attaches to a person or a vehicle, not
    to a percentage.
    """
    as_of = validation.resolve_today(today)
    if as_of.month == 12:
        window_start = datetime.date(as_of.year + 1, 1, 1)
        window_end = datetime.date(as_of.year + 1, 1, 31)
    else:
        window_start = datetime.date(as_of.year, as_of.month + 1, 1)
        following = window_start + datetime.timedelta(days=32)
        window_end = following.replace(day=1) - datetime.timedelta(days=1)
    roadworthy: list[str] = []
    service_ready: list[str] = []
    held: list[str] = []
    for vehicle in fleet.list_vehicles(store, limit=10000):
        if not vehicle.live:
            continue
        inspection = fleet.latest_inspection(store, vehicle.id)
        if (
            vehicle.status == "active"
            and inspection is not None
            and inspection.passed
            and inspection.expiry_date >= window_end
        ):
            roadworthy.append(vehicle.code)
        else:
            held.append(vehicle.code)
        state = fleet.service_state(vehicle, window_start)
        if vehicle.status == "active" and not state["overdue"]:
            service_ready.append(vehicle.code)
    licensed: list[str] = []
    lapsing: list[str] = []
    for driver in fleet.list_drivers(store, limit=10000):
        if driver.status != "active":
            continue
        covers = driver.licence_expiry_date >= window_end and (
            driver.medical_expiry_date is None or driver.medical_expiry_date >= window_end
        )
        (licensed if covers else lapsing).append(driver.code)
    ceilings = {
        "roadworthy_vehicles": len(roadworthy),
        "licensed_drivers": len(licensed),
        "service_ready_vehicles": len(service_ready),
    }
    limiting = min(ceilings, key=lambda name: ceilings[name])
    return {
        "as_of": as_of.isoformat(),
        "window_start": window_start.isoformat(),
        "window_end": window_end.isoformat(),
        "ceilings": ceilings,
        "limiting_ceiling": limiting,
        "ready_vehicles": min(ceilings.values()),
        "roadworthy_codes": roadworthy,
        "held_codes": held,
        "licensed_codes": licensed,
        "lapsing_codes": lapsing,
        "reading": (
            f"{min(ceilings.values())} vehicle(s) could be crewed through "
            f"{window_start.strftime('%B %Y')}; {limiting.replace('_', ' ')} "
            "is the ceiling that binds first"
        ),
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


def driver_briefing(
    store: Store, driver_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One driver's standing, with a plain-language reading of it.

    The reading follows the order a roster decision meets the
    facts: retired and suspended first, because no licence
    argument overrides them; then expired papers; then papers
    expiring inside the warning window, where renewal is still
    cheap; then rest, because a licensed driver on a seventh
    consecutive day is still not available tomorrow.  Kinds the
    driver may legally take are named from the licence branch,
    not inferred from what they drove last season.
    """
    as_of = validation.resolve_today(today)
    summary = fleet_reports.driver_summary(store, driver_id, today=as_of)
    driver = fleet.get_driver(store, driver_id)
    licence_days = int(str(summary["licence_days_left"]))
    medical_days = summary["medical_days_left"]
    medical_left = int(str(medical_days)) if medical_days is not None else None
    soonest = licence_days if medical_left is None else min(licence_days, medical_left)
    kinds = [kind for kind in declarations.FLEET_VEHICLE_KINDS if driver.licence_covers(kind)]
    hours = summary["hours"]
    consecutive = (
        int(str(hours["consecutive_days_into_tomorrow"])) if isinstance(hours, dict) else 0
    )
    if driver.status == "retired":
        reading = f"retired ({driver.status_reason}); past trips stay attributed"
    elif driver.status == "suspended":
        reading = (
            f"suspended ({driver.status_reason}); booking refuses outright, "
            "and the licence clock keeps running meanwhile"
        )
    elif soonest < 0:
        reading = (
            f"papers expired {-soonest} day(s) ago; renew before any "
            "roster is written around this driver"
        )
    elif soonest <= declarations.FLEET_LICENCE_WARNING_DAYS:
        reading = (
            f"papers expire in {soonest} day(s), inside the warning "
            "window; renew now while trips can still be promised"
        )
    elif consecutive >= declarations.FLEET_MAX_CONSECUTIVE_DRIVING_DAYS:
        reading = (
            f"licensed for {', '.join(kinds)}, but tomorrow would be "
            "a seventh consecutive driving day; roster the rest day"
        )
    else:
        reading = (
            f"active, licensed for {', '.join(kinds)}, papers current "
            f"for {soonest} day(s); ready to book"
        )
    return {
        **summary,
        "reading": reading,
        "kinds_covered": kinds,
        "soonest_paper_days": soonest,
        "consecutive_days_into_tomorrow": consecutive,
    }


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
        raise ValidationError(f"stage must be book or approve: {stage!r}")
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
    blockers = fleet.trip_gate_blockers(store, trip, "approve")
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


def worked_scenarios(store: Store) -> dict[str, object]:
    """Worked fleet judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and
    the answer the system gives, so a new coordinator can test
    their intuition against the register before a real mission
    depends on it.  The scenarios are deliberately the ones
    that surprise people: branches that do not cross, endpoints
    that overlap, and clocks judged at the far end of a trip.
    """
    scenarios = [
        {
            "title": "Truck licence, minibus booking",
            "facts": "Driver holds category c; minibus requires d1.",
            "gate": "licence branch at booking",
            "answer": "Refused. Seniority and truck experience do not "
            "satisfy a passenger-carrying category.",
        },
        {
            "title": "Licence expires on the return date",
            "facts": "Trip ends 2022-06-03; licence expiry is 2022-06-03.",
            "gate": "expiry judged against trip end, inclusive",
            "answer": "Allowed. Expiry on the final day still covers "
            "that day; the day after would refuse.",
        },
        {
            "title": "Morning return, afternoon departure",
            "facts": "One vehicle, trip A ends and trip B starts 2022-06-03.",
            "gate": "inclusive window overlap",
            "answer": "Refused as overlapping. Calendar-day windows "
            "cannot express a same-day turnaround; book B from 06-04 "
            "or shorten A with the reason recorded.",
        },
        {
            "title": "Service due mid-trip by kilometres",
            "facts": "Vehicle 400 km from service; route is 900 km.",
            "gate": "service judged at trip start",
            "answer": "Approval passes the gate, so the approver must "
            "project kilometres personally and service before "
            "departure or split the route at a workshop town.",
        },
        {
            "title": "Brake job completed, service clock unmoved",
            "facts": "Thorough brake repair, kind brake, cost recorded.",
            "gate": "only kind service resets service clocks",
            "answer": "Service remains due on its own clocks. "
            "Repairs fix defects; they do not buy service interval.",
        },
        {
            "title": "Consumption 12.5 against expected 10.0",
            "facts": "Full-tank segment rate exactly 25 percent over.",
            "gate": "anomaly strictly above expected plus 25 percent",
            "answer": "Not flagged. 12.51 would flag; the boundary "
            "is stated so arguments end at the number.",
        },
        {
            "title": "Seventh day after six short days",
            "facts": "Driver rostered six consecutive days, each two hours.",
            "gate": "consecutive driving days, hours irrelevant",
            "answer": "Refused. The rest rule counts days on the "
            "roster, because fatigue accumulates by calendar too.",
        },
        {
            "title": "Inspection fails while vehicle is out",
            "facts": "Roadworthiness fail recorded during a trip.",
            "gate": "latest inspection governs; completion unrechecked",
            "answer": "Vehicle is held in maintenance at once, yet "
            "the trip may still complete into the register; a "
            "later pass plus a person returns it.",
        },
        {
            "title": "Fuel log backdated past its neighbour",
            "facts": "New log dated before an existing log, odometer higher.",
            "gate": "fuel odometer monotonic in date order, both ways",
            "answer": "Refused naming the offending log. One of the "
            "readings is wrong and must be found, not averaged.",
        },
        {
            "title": "Dashboard silent, licence expiring in 50 days",
            "facts": "No expired anything; one licence inside 60 days.",
            "gate": "dashboard attention includes warning queues",
            "answer": "Dashboard exits 1. Healthy means nothing "
            "flagged at all, so renewal happens while cheap.",
        },
    ]
    return {"scenarios": scenarios, "count": len(scenarios)}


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
            "The 60-day licence window is a reporting queue, not a gate: booking refuses "
            "only expiry before the trip end, so a licence expiring in 59 days still "
            "books a trip ending sooner.",
            "Licence days_left is the sooner of licence and medical, and its sign is the "
            "message: negative is already illegal, small positive is a diary entry.",
            "Suspended drivers stay in the licence queue and retired drivers leave it; "
            "suspension pauses driving, not the licence clock.",
            "The licence horizon buckets a driver by the earlier of licence and medical "
            "expiry, and gathers every already-expired driver under one 'expired' "
            "heading.",
            "Inspection standing is read off the latest roadworthiness result only: "
            "failed, never inspected, expired, expiring inside 30 days, or roadworthy.",
            "The inspection queue ranks failed before never-inspected before expired "
            "before expiring: a known defect outranks an unknown, and an unknown outranks "
            "a date that merely passed.",
            "An expiring inspection is not counted unroadworthy in the briefing, but it "
            "still raises a dashboard attention line; the two readings differ on purpose.",
            "Service due soon fires on either clock, 1,000 km or 30 days, whichever "
            "arrives first; a vehicle young in kilometres can still be old in calendar.",
            "Service overdue is asymmetric by design: kilometres to service at zero "
            "already counts overdue, while the due date itself is the last legal day and "
            "only the day after is overdue.",
            "Approval judges service at the trip start date, never projected to the "
            "return, so long trips need the approver's own kilometre projection.",
            "Where no service due date was ever set, days_to_service is stated as absent "
            "rather than guessed, and the kilometre clock alone carries the judgement.",
            "Fuel anomaly is strictly above expected plus 25 percent, judged on the "
            "rounded ceiling: at an expected 10.0 litres per 100 km, 12.5 passes and "
            "12.51 flags.",
            "A segment counts every litre bought after the opening full tank up to and "
            "including the closing fill; the opening fill itself belongs to the previous "
            "segment.",
            "Segment distance rides beside the rate because a rate over 40 km is noise: "
            "one splash of fuel or a sloping forecourt can flag a healthy vehicle.",
            "Expected consumption is each vehicle's own figure, never a fleet average, so "
            "a loaded truck is not judged against a motorcycle's thirst.",
            "The 9-hour cap gates planned hours per day only; actual hours are recorded "
            "at completion and bounded by the window length, making breaches visible "
            "instead of impossible.",
            "The rest gate counts the run immediately before the start date and refuses a "
            "seventh consecutive day; it does not split a long single window, which "
            "remains the coordinator's job.",
            "Rest counting includes booked, approved, in-progress, and completed days and "
            "excludes cancelled ones, because the roster the driver faces is what tires "
            "them.",
            "Overlap is inclusive and dateless about hours: touching endpoints collide, "
            "so same-day turnaround after a morning return still needs the next day's "
            "booking.",
            "Capacity boundaries are inclusive: passengers exactly equal to seats and "
            "load exactly equal to payload pass, because the gates refuse only what "
            "exceeds.",
            "Utilisation sums completed trips only, with open trips counted beside them "
            "and idle vehicles included, sorted by delivered distance rather than "
            "promise.",
            "Fuel litres bought and fuel cost in utilisation are purchases, not burn; the "
            "latest full-tank segment beside them is the consumption evidence.",
            "Driver hours lists every driver including idle and retired history, while "
            "driver load lists only drivers with completed trips; the two denominators "
            "answer different questions.",
            "Driver-load share divides by all completed distance, so one driver above "
            "half the fleet's kilometres is a single point of failure for rest and "
            "renewal alike.",
            "Cost per litre is total cents over total litres, a weighted price; zero-cost "
            "bulk fills still add litres and pull the figure down unless priced "
            "internally.",
            "Completion percent divides by every trip starting in the year, open and "
            "cancelled included, so a year of ambitious bookings honestly dilutes the "
            "share; an empty year is not assessed.",
            "Purpose mix counts all trips but only completed distance, separating how "
            "often the fleet sets out collecting from how far collecting actually got.",
            "Workshop burden states costed jobs beside cost, because a kind whose costs "
            "nobody records looks cheap for the wrong reason; critical-open sorts the "
            "table.",
            "Vehicle quality deductions stack per incident -- each critical job, overdue "
            "trip, and anomalous segment costs again -- and a retired vehicle is graded "
            "for the record with its standing noted.",
            "Dashboard healthy is the negation of its attention lines and the CLI turns "
            "that into exit 1, warnings included; zero counts stay silent, so silence is "
            "the only all-clear.",
            "The census vehicle grid names every kind and status at zero, but its driver, "
            "trip, and job breakdowns are grouped counts that omit absent values and "
            "include retired history; licence coverage, by contrast, counts live drivers "
            "and live vehicles only, so the two driver totals legitimately disagree.",
            "Licence coverage understates pickup cover: c1 drivers satisfy a b "
            "requirement at the booking gate, yet no vehicle kind requires c1, so they "
            "sit in their own row with zero vehicles requiring them and never lift the b "
            "drivers-per-vehicle ratio.",
            "The briefing's one-sentence reading is a priority ladder, not a summary of "
            "everything wrong: unroadworthy vehicles outrank expired licences, which "
            "outrank critical jobs, then overdue service, then overdue trips, and lower "
            "rungs stay invisible until the rung above clears.",
            "Busiest vehicles in the briefing are the top five by all-time completed "
            "distance, retired vehicles included, so a sold pickup can headline the list; "
            "read it as delivered history, not current capacity.",
            "Vehicle quality deductions are priced, not just counted: failed, expired, or "
            "never-inspected roadworthiness costs 25, expiring 8, service overdue 20, due "
            "soon 8, each critical job 15, each high job 5, each overdue trip 8, each "
            "anomalous segment 10, and missing fuel logs or notes 5 each, so two vehicles "
            "with the same score can need entirely different mornings.",
            "The maintenance-due queue sorts overdue vehicles first and then by "
            "kilometres to service, never by days; a vehicle overdue purely by calendar "
            "with thousands of kilometres in hand can sit below one a few kilometres past "
            "its interval, so read both clocks before working the list top-down.",
            "The job queue ranks inside each priority by days overdue against the due "
            "date, with no due date counting as zero: a job due tomorrow therefore ranks "
            "below an identical job with no due date at all, which rewards leaving due "
            "dates blank unless the coordinator watches for it.",
            "Overdue-trip days are measured from different promises by status: booked and "
            "approved trips age from their start date, in-progress trips from their end "
            "date, so equal days_overdue figures can mean never went and never came back.",
            "Upcoming trips look 14 days ahead by default, both endpoints included, and "
            "list only booked and approved starts; a vehicle already out on a long "
            "expedition never appears there, however soon its return matters.",
            "Fuel anomalies and the dashboard line they feed are all-time, not "
            "period-bound, and include retired vehicles; one bad segment from two seasons "
            "ago keeps the dashboard unhealthy until the underlying log is understood, "
            "because segments are evidence, not alerts that expire.",
            "Utilisation includes retired vehicles and sorts by completed distance, and "
            "its latest consumption figure is simply the last full-tank segment whenever "
            "it closed; a vehicle parked since last season can show a fresh-looking rate "
            "that predates its storage.",
            "Driver hours counts consecutive days into tomorrow by looking backwards from "
            "tomorrow, so it states the run ending today; it does not count a trip booked "
            "for tomorrow itself, and the seventh-day refusal still happens at booking "
            "against that start date.",
            "Trip trend credits a journey entirely to its start year: a collecting "
            "expedition spanning New Year puts all its distance and driving hours in the "
            "earlier year, and cancelled trips swell that year's denominator without "
            "adding a kilometre.",
            "Purpose mix lists only purposes with at least one trip and sorts by trip "
            "count, not distance; a purpose of many short glasshouse runs outranks a few "
            "long collecting expeditions, so read trips and distance as separate answers.",
            "Workshop burden counts cancelled jobs in the kind's total but in neither "
            "open nor completed nor cost, so a kind with heavy cancellations looks busy "
            "while delivering little; the gap between jobs and open-plus-completed is the "
            "cancellation story.",
            "Fuel economy attributes every log to the vehicle's current fuel type, so "
            "reclassifying a vehicle moves its whole fuel history between rows; the "
            "vehicles column counts distinct vehicles behind the litres, which is the "
            "denominator that says whether a price is a fleet figure or one pickup.",
            "Vehicle age is calendar-year subtraction, not age at a date: a vehicle "
            "manufactured late in its year jumps a band every January, and mean odometer "
            "per band mixes hard-worked and parked vehicles, so quote the overdue and "
            "in-maintenance counts beside any replacement argument.",
            "Inspection outcomes count every inspection recorded in the year, retired "
            "vehicles included, and an advisory pass counts as passed; a rising pass "
            "share can therefore hide a growing pile of advisory defects heading for the "
            "job queue.",
            "Seasonal demand folds all years by start month and credits a trip's whole "
            "inclusive window to that month, so a three-week expedition starting 28 "
            "October makes October look fought over and November quiet; plan renewals "
            "against vehicle-days with that spill in mind.",
            "Cost per completed kilometre is an all-time ratio of purchases and "
            "completed-job costs to completed distance, with uncosted jobs entering as "
            "zero and vehicles without completed distance excluded entirely; it compares "
            "vehicles fairly over seasons, and punishes the one whose workshop actually "
            "records costs.",
            "Seasonal readiness is a minimum of ceilings, never an average: roadworthy "
            "vehicles, licensed drivers, and service-ready vehicles each cap the crewed "
            "fleet independently.",
            "Readiness judges next calendar month whole: a licence expiring mid-month "
            "does not cover that month, however healthy it looks today.",
            "Held codes in readiness name vehicles failing status or inspection; lapsing "
            "codes name drivers whose papers end inside the window.",
            "Worked scenarios are training judgements with the deciding gate named; when "
            "practice disagrees with a scenario, the gate code is the authority to check.",
            "Licence coverage counts active drivers only; suspended drivers cover nothing "
            "until reinstated, whatever their category.",
            "Drivers per vehicle below one means a single absence grounds that category; "
            "exactly one means no cover for sickness or leave.",
            "Age profile bands live vehicles only; retired vehicles are replacement "
            "history, not next season's capacity.",
            "Mean odometer in an age band hides spread: read it beside service-overdue "
            "count before arguing for replacement.",
            "Job ageing bands open jobs by reported date; a critical job in the oldest "
            "band is a management failure, not a workshop queue.",
            "Overdue in job ageing means due date passed, separate from age: a young job "
            "can already be overdue if promised quickly.",
            "Licence horizon buckets by the earlier of licence and medical expiry, "
            "because the earlier date grounds the driver.",
            "Expired licences gather under one horizon heading rather than their lapse "
            "month; the action is identical whenever they lapsed.",
            "Purpose mix distance counts completed trips only; booked distance would "
            "credit intentions as kilometres.",
            "Workshop burden sorts critical-open first because many cheap completed jobs "
            "matter less than one steering defect waiting.",
            "Driver load share is distance share among completed trips; many short trips "
            "can lead hours while trailing distance.",
            "Zero-cost fuel logs drag weighted cost per litre down; treat a suspiciously "
            "cheap fuel type as missing receipts first.",
            "Utilisation fuel bought is not fuel burned on completed trips; the columns "
            "stay apart so nobody divides one by the other unknowingly.",
            "Driver hours consecutive-days-into-tomorrow looks forward one day so "
            "tomorrow's roster can respect rest before breaking it.",
            "Vehicle summary utilisation is the same row as the utilisation report, not a "
            "second calculation that could drift from it.",
            "Briefing busiest vehicles are the top five by completed distance; idle "
            "vehicles appear in utilisation, not the briefing headline.",
            "Quality portfolio grades live vehicles worst first; a retired vehicle graded "
            "alone keeps its standing note for the record.",
            "Inspection outcomes keep kinds apart because safety and emissions fails are "
            "evidence, while roadworthiness fails hold vehicles.",
            "Fail share with few inspections is volatile; the inspections count beside it "
            "says how much weight the share can bear.",
            "Trip trend completion share includes open and cancelled trips in the "
            "denominator, so a year still in progress reads honestly low.",
            "Seasonal demand vehicle-days count booked window length, so a month of long "
            "expeditions outranks a month of many day trips.",
            "Compare cost per kilometre over a season, not a week: fuel bought in one "
            "month may burn in the next.",
            "No vehicle kind requires category c1 in the current declarations, so c1 "
            "drivers appear with no vehicles requiring them.",
            "Readiness limiting ceiling names the binding constraint; fixing a "
            "non-limiting ceiling first buys no crewed vehicles.",
            "Scenario answers state the gate, not just the verdict, so coordinators learn "
            "which rule to check next time.",
            "Method notes interpret thresholds; declarations hold the numbers, and "
            "changing a threshold changes both gate and note together.",
            "Towing capacity is separate from payload: trailer mass, hitch type, and "
            "driver category each gate a trailer booking independently.",
            "Roof and canopy limits are not payload; seedling trays fail by crushing and "
            "wind long before total mass matters.",
            "Sample temperature ceilings choose the vehicle: a cooled box in a hot canopy "
            "is not cooled transport.",
            "Latest acceptable return time belongs in booking notes where processing, "
            "ferries, or daylight depend on it.",
            "A second driver carried as passenger still needs licence checking before "
            "they may take the wheel.",
            "Approval conditions such as daylight-only driving belong in trip notes, "
            "where the driver will actually see them.",
            "Defects recorded at appearance carry odometer and place; defects reported at "
            "return have lost both.",
            "Near-miss reporting without blame is how the next crew learns which "
            "crossing, bend, or load nearly failed.",
            "Suspect fuel needs station and receipt recorded at once, before consumption "
            "segments turn it into an accusation.",
            "Generator fuel drawn from a vehicle tank must be noted, or the vehicle's "
            "consumption segment absorbs it.",
            "Parts shelf lists per model turn service from courier-waiting into workshop work.",
            "Repeat defects by kind ask a system question: driving pattern, load, "
            "terrain, or workshop quality.",
            "Waste oil, tyres, and batteries leave through recorded disposal routes, like "
            "seed destruction paperwork.",
            "Seasonal storage preparation -- battery, tyres, fuel -- is recorded so "
            "recommissioning starts from facts.",
            "Annual spare-key and document audit treats missing paper as a defect with an "
            "owner and a date.",
            "Driver briefing order mirrors roster decisions: standing first, expired "
            "papers, warning window, rest, then ready.",
            "Kinds covered in a driver briefing come from the licence branch table, never "
            "from recent trip history.",
            "Soonest paper days is the minimum of licence and medical clocks; the other "
            "clock still matters at renewal.",
            "Consecutive days into tomorrow in a briefing warns before the seventh day is "
            "rostered, not after.",
            "Vehicle briefing and driver briefing share summary rows with reports, so "
            "words and numbers cannot drift apart.",
            "Readiness window is next calendar month whole, including its final day, "
            "matching licence expiry inclusivity.",
            "A vehicle inspected expiring mid-next-month is held in readiness even though "
            "it may legally drive today.",
            "Service-ready in readiness judges overdue at window start; kilometre "
            "projection through the month remains the approver's job.",
            "Licensed codes in readiness are active drivers only; suspended drivers are "
            "neither licensed nor lapsing there.",
            "Held codes include maintenance vehicles, because next month's ceiling should "
            "not promise workshop promises.",
            "Scenario count is stated beside scenarios so training material completeness "
            "can be checked at a glance.",
            "Glossary terms for readiness and analysis keep report vocabulary stable "
            "between coordinators and seasons.",
            "FAQ answers name the deciding gate so a refused coordinator knows which fact "
            "to change.",
            "Checklist steps are ordered by journey, not importance; skipping registering "
            "steps surfaces at approval.",
            "Method notes are interpretation, not thresholds: declarations remain the "
            "single source for numbers.",
            "Analysis denominators are stated in every row that carries a share, rate, or "
            "percentage.",
            "Reports queue action today; analysis reads shape over time; depth judges and "
            "rehearses. The three do not duplicate.",
            "Dashboard exit codes make warning queues cron-visible; silence is the only "
            "all-clear a script should trust.",
            "Previews write nothing and share blocker logic, so rehearsal cannot promise "
            "what operation refuses.",
            "Quality deductions stack per incident to prompt fixing records, not to blame "
            "drivers or workshops.",
        ],
    }


# Public depth surface: briefings, quality, previews, guidance.
__all__ = [
    "approve_preview",
    "briefing",
    "checklist",
    "complete_preview",
    "driver_briefing",
    "frequently_asked",
    "fuel_preview",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "seasonal_readiness",
    "trip_preview",
    "vehicle_briefing",
    "vehicle_quality",
    "worked_scenarios",
]
