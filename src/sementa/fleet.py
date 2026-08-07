"""Fleet: vehicles, licensed drivers, and trips that come back.

Missions record where the collectors went and permits record that
they may; neither records the vehicle that carried them, whether
the driver was licensed for it that week, or whether it was
roadworthy at all. This module is that writing-down. A vehicle
carries its kind, seats, payload, odometer, and service clocks.
A driver carries a licence category and its expiry. A trip books
one vehicle and one driver over one inclusive window, is
approved only when every gate holds, starts against an odometer
reading, and completes against another. Fuel logs, maintenance
jobs, and roadworthiness inspections explain what the kilometres
cost and whether the vehicle may go again.

- Licence category and expiry are checked against the vehicle
  kind and the trip's end date, not its start: a licence that
  expires mid-mission strands collectors legally, not just
  mechanically. Branches do not cross -- a truck licence does
  not drive a minibus, however senior the driver.
- Vehicle and driver are both held against overlapping trips,
  endpoints included. A vehicle returning Monday is not free
  Monday morning, and neither is its driver.
- The odometer only moves forward. Trip start, trip completion,
  and the fuel-log sequence all refuse a reading below the one
  before it, because a falling odometer is a typo, a swapped
  dashboard, or a story nobody wants told in an audit.
- Approval and starting recheck what booking could not promise:
  vehicle active, latest roadworthiness inspection passed and
  valid through the trip's end, service not overdue by
  kilometres or date, no open critical maintenance job.
- Driving discipline is planned, not hoped for: no day over the
  hours cap, no seventh consecutive driving day.
- A failed roadworthiness inspection puts an active vehicle
  into maintenance at once. A later pass does not return it;
  somebody looks at the whole vehicle and returns it in words.
"""

import datetime
import typing

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition
from sementa.store import transactional as _transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter
from sementa.store_factories import make_lister as _make_lister

VehicleKind = typing.Literal["motorcycle", "pickup", "van", "truck", "minibus", "bus"]


class FleetVehicle(TimestampedRecord):
    """One vehicle: kind, capacity, odometer, and service clocks."""

    code: str
    name: str
    kind: str
    registration_plate: str
    fuel_type: str
    manufacture_year: int
    passenger_seats: int
    payload_kg: float
    odometer_km: int
    expected_litres_per_100km: float
    service_interval_km: int
    service_interval_days: int
    last_service_odometer_km: int
    last_service_date: datetime.date | None
    next_service_due_date: datetime.date | None
    status: str
    status_reason: str
    notes: str

    @property
    def live(self) -> bool:
        """Active or in maintenance: still inspected and reported."""
        return self.status in declarations.FLEET_LIVE_VEHICLE_STATUSES

    @property
    def required_licence(self) -> str:
        """Licence category this kind demands, from declarations."""
        return declarations.FLEET_REQUIRED_LICENCE[self.kind]

    @property
    def km_since_service(self) -> int:
        """Kilometres since the last completed service."""
        return self.odometer_km - self.last_service_odometer_km

    @property
    def km_to_service(self) -> int:
        """Kilometres left before service falls due; may go negative."""
        return self.service_interval_km - self.km_since_service

    DERIVED = ("live", "required_licence", "km_since_service", "km_to_service")


class FleetDriver(TimestampedRecord):
    """One driver: licence category, expiry, and roster standing."""

    code: str
    name: str
    licence_number: str
    licence_category: str
    licence_expiry_date: datetime.date
    medical_expiry_date: datetime.date | None
    phone: str
    status: str
    status_reason: str
    notes: str

    @property
    def live(self) -> bool:
        """Active or suspended: still on the expiry roster."""
        return self.status in declarations.FLEET_LIVE_DRIVER_STATUSES

    def licence_covers(self, vehicle_kind: str) -> bool:
        """Whether this category may drive that kind, branches apart."""
        required = declarations.FLEET_REQUIRED_LICENCE[vehicle_kind]
        return self.licence_category in declarations.FLEET_LICENCE_SATISFIES[required]

    DERIVED = ("live",)


class FleetTrip(TimestampedRecord):
    """One booking of one vehicle and driver over one window."""

    code: str
    vehicle_id: int
    driver_id: int
    mission_id: int | None
    purpose_kind: str
    purpose: str
    destination: str
    start_date: datetime.date
    end_date: datetime.date
    passengers: int
    load_kg: float
    driving_hours_per_day: float
    status: str
    approved_by: str
    start_odometer_km: int | None
    end_odometer_km: int | None
    actual_driving_hours: float | None
    started_date: datetime.date | None
    completed_date: datetime.date | None
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Booked, approved, or out: still holds vehicle and driver."""
        return self.status in declarations.FLEET_OPEN_TRIP_STATUSES

    @property
    def window_days(self) -> int:
        """Inclusive length of the booked window, in days."""
        return (self.end_date - self.start_date).days + 1

    @property
    def distance_km(self) -> int | None:
        """Odometer distance once completed; a promise before that."""
        if self.start_odometer_km is None or self.end_odometer_km is None:
            return None
        return self.end_odometer_km - self.start_odometer_km

    def covers(self, day: datetime.date) -> bool:
        """Whether the window covers ``day``, endpoints included."""
        return self.start_date <= day <= self.end_date

    DERIVED = ("open", "window_days", "distance_km")


class FleetFuelLog(TimestampedRecord):
    """One fuel purchase, pinned to an odometer reading."""

    code: str
    vehicle_id: int
    trip_id: int | None
    driver_id: int | None
    fuel_date: datetime.date
    odometer_km: int
    litres: float
    total_cost_cents: int
    full_tank: int
    station: str
    notes: str

    @property
    def filled(self) -> bool:
        """Filled to full: the anchor consumption is measured between."""
        return self.full_tank == 1

    @property
    def cost_per_litre_cents(self) -> float | None:
        """Price paid per litre, where a cost was recorded at all."""
        if not self.total_cost_cents:
            return None
        return round(self.total_cost_cents / self.litres, 2)

    DERIVED = ("filled", "cost_per_litre_cents")


class FleetMaintenanceJob(TimestampedRecord):
    """One unit of workshop work, from report to completion."""

    code: str
    vehicle_id: int
    kind: str
    priority: str
    description: str
    status: str
    reported_date: datetime.date
    due_date: datetime.date | None
    odometer_km: int
    workshop: str
    completed_date: datetime.date | None
    completed_odometer_km: int | None
    cost_cents: int | None
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Open or in progress: still owed workshop time."""
        return self.status in declarations.FLEET_OPEN_JOB_STATUSES

    @property
    def priority_rank(self) -> int:
        """Worst-first rank from declarations, for queue order."""
        return declarations.FLEET_JOB_PRIORITY_RANK[self.priority]

    DERIVED = ("open", "priority_rank")


class FleetInspection(TimestampedRecord):
    """One inspection judgement, defects in words when it fails."""

    code: str
    vehicle_id: int
    kind: str
    inspection_date: datetime.date
    expiry_date: datetime.date
    result: str
    inspector: str
    odometer_km: int
    defects: str
    notes: str

    @property
    def passed(self) -> bool:
        """Passed, advisories and all; a fail is a fail."""
        return self.result == "pass"

    DERIVED = ("passed",)


get_vehicle = make_getter("fleet_vehicles", "fleet vehicle", FleetVehicle)
get_vehicle_by_code = make_code_getter("fleet_vehicles", "fleet vehicle", FleetVehicle)
list_vehicles = _make_lister(
    "fleet_vehicles",
    FleetVehicle,
    "code, id",
    "status@FLEET_VEHICLE_STATUSES kind@FLEET_VEHICLE_KINDS fuel_type@FLEET_FUEL_TYPES",
)
get_driver = make_getter("fleet_drivers", "fleet driver", FleetDriver)
get_driver_by_code = make_code_getter("fleet_drivers", "fleet driver", FleetDriver)
list_drivers = _make_lister(
    "fleet_drivers",
    FleetDriver,
    "code, id",
    "status@FLEET_DRIVER_STATUSES licence_category@FLEET_LICENCE_CATEGORIES",
)
get_trip = make_getter("fleet_trips", "fleet trip", FleetTrip)
get_trip_by_code = make_code_getter("fleet_trips", "fleet trip", FleetTrip)
list_trips = _make_lister(
    "fleet_trips",
    FleetTrip,
    "start_date, code, id",
    "status@FLEET_TRIP_STATUSES vehicle_id driver_id mission_id"
    " purpose_kind@FLEET_TRIP_PURPOSES",
)
get_fuel_log = make_getter("fleet_fuel_logs", "fleet fuel log", FleetFuelLog)
get_fuel_log_by_code = make_code_getter("fleet_fuel_logs", "fleet fuel log", FleetFuelLog)
list_fuel_logs = _make_lister(
    "fleet_fuel_logs", FleetFuelLog, "fuel_date, odometer_km, id", "vehicle_id trip_id driver_id"
)
get_job = make_getter("fleet_maintenance_jobs", "fleet maintenance job", FleetMaintenanceJob)
get_job_by_code = make_code_getter(
    "fleet_maintenance_jobs", "fleet maintenance job", FleetMaintenanceJob
)
list_jobs = _make_lister(
    "fleet_maintenance_jobs",
    FleetMaintenanceJob,
    "reported_date, code, id",
    "status@FLEET_JOB_STATUSES vehicle_id kind@FLEET_JOB_KINDS" " priority@FLEET_JOB_PRIORITIES",
)
get_inspection = make_getter("fleet_inspections", "fleet inspection", FleetInspection)
get_inspection_by_code = make_code_getter("fleet_inspections", "fleet inspection", FleetInspection)
list_inspections = _make_lister(
    "fleet_inspections",
    FleetInspection,
    "inspection_date, code, id",
    "vehicle_id kind@FLEET_INSPECTION_KINDS result@FLEET_INSPECTION_RESULTS",
)
vehicle_trips = make_child_lister(
    "fleet_trips", FleetTrip, "fleet_vehicles", "fleet vehicle", "vehicle_id", "start_date, id"
)
driver_trips = make_child_lister(
    "fleet_trips", FleetTrip, "fleet_drivers", "fleet driver", "driver_id", "start_date, id"
)
vehicle_fuel_logs = make_child_lister(
    "fleet_fuel_logs",
    FleetFuelLog,
    "fleet_vehicles",
    "fleet vehicle",
    "vehicle_id",
    "fuel_date, odometer_km, id",
)
vehicle_jobs = make_child_lister(
    "fleet_maintenance_jobs",
    FleetMaintenanceJob,
    "fleet_vehicles",
    "fleet vehicle",
    "vehicle_id",
    "reported_date, id",
)
vehicle_inspections = make_child_lister(
    "fleet_inspections",
    FleetInspection,
    "fleet_vehicles",
    "fleet vehicle",
    "vehicle_id",
    "inspection_date, id",
)

_move_vehicle = make_transition(
    "fleet_vehicles",
    declarations.FLEET_VEHICLE_TRANSITIONS,
    "fleet vehicle",
    "fleet_vehicle",
    get_vehicle,
)
_move_driver = make_transition(
    "fleet_drivers",
    declarations.FLEET_DRIVER_TRANSITIONS,
    "fleet driver",
    "fleet_driver",
    get_driver,
)
_move_trip = make_transition(
    "fleet_trips", declarations.FLEET_TRIP_TRANSITIONS, "fleet trip", "fleet_trip", get_trip
)
_move_job = make_transition(
    "fleet_maintenance_jobs",
    declarations.FLEET_JOB_TRANSITIONS,
    "fleet maintenance job",
    "fleet_maintenance_job",
    get_job,
)


def trips_by_status(store: Store, vehicle_id: int) -> dict[str, int]:
    """One vehicle's trip counts, every status named at zero."""
    return validation.status_counts(
        declarations.FLEET_TRIP_STATUSES, vehicle_trips(store, vehicle_id)
    )


def jobs_by_status(store: Store, vehicle_id: int) -> dict[str, int]:
    """One vehicle's job counts, every status named at zero."""
    return validation.status_counts(
        declarations.FLEET_JOB_STATUSES, vehicle_jobs(store, vehicle_id)
    )


def latest_inspection(
    store: Store, vehicle_id: int, kind: str = "roadworthiness"
) -> FleetInspection | None:
    """The governing inspection of a kind: latest date, then row.

    A fail recorded yesterday supersedes a pass with months of
    validity left; ordering by expiry instead would let the old
    pass outvote the newer evidence.
    """
    rows = [row for row in vehicle_inspections(store, vehicle_id) if row.kind == kind]
    if not rows:
        return None
    return max(rows, key=lambda row: (row.inspection_date, row.id))


def roadworthiness_blocker(
    store: Store, vehicle: FleetVehicle, through: datetime.date
) -> str | None:
    """Why this vehicle may not be driven through ``through``, if so.

    No inspection, a latest result of fail, and a pass expiring
    before the trip ends are three different mornings -- book a
    test, fix the defects, renew early -- so each is named apart.
    """
    latest = latest_inspection(store, vehicle.id)
    if latest is None:
        return f"vehicle {vehicle.code} has no roadworthiness inspection on record"
    if not latest.passed:
        return (
            f"vehicle {vehicle.code} failed roadworthiness {latest.inspection_date}"
            f" ({latest.defects}); a later pass must supersede it"
        )
    if latest.expiry_date < through:
        return (
            f"vehicle {vehicle.code} roadworthiness expires {latest.expiry_date},"
            f" before the trip ends {through}"
        )
    return None


def service_state(vehicle: FleetVehicle, today: datetime.date) -> dict[str, object]:
    """Service clocks judged together: overdue, due soon, or clear.

    Kilometres and calendar race each other; whichever loses
    first decides. ``days_to_service`` is None where no due date
    was ever set, which is stated rather than guessed.
    """
    days = (
        (vehicle.next_service_due_date - today).days
        if vehicle.next_service_due_date is not None
        else None
    )
    overdue = vehicle.km_to_service <= 0 or (days is not None and days < 0)
    due_soon = not overdue and (
        vehicle.km_to_service <= declarations.FLEET_SERVICE_WARNING_KM
        or (days is not None and days <= declarations.FLEET_SERVICE_WARNING_DAYS)
    )
    return {
        "km_since_service": vehicle.km_since_service,
        "km_to_service": vehicle.km_to_service,
        "days_to_service": days,
        "overdue": overdue,
        "due_soon": due_soon,
    }


def overlapping_trips(
    store: Store,
    *,
    vehicle_id: int | None = None,
    driver_id: int | None = None,
    start_date: datetime.date,
    end_date: datetime.date,
    exclude_trip_id: int | None = None,
) -> list[FleetTrip]:
    """Open trips touching the window, for vehicle or for driver.

    Endpoints count as overlap: a trip ending Monday and another
    starting Monday still ask one vehicle to be in two yards on
    Monday, however tidy the paperwork looks.
    """
    if vehicle_id is not None:
        rows = vehicle_trips(store, vehicle_id)
    elif driver_id is not None:
        rows = driver_trips(store, driver_id)
    else:
        raise ValueError("overlapping_trips needs a vehicle_id or a driver_id")
    return [
        trip
        for trip in rows
        if trip.open
        and trip.id != exclude_trip_id
        and trip.start_date <= end_date
        and start_date <= trip.end_date
    ]


def consecutive_driving_days(
    store: Store, driver_id: int, start_date: datetime.date, exclude_trip_id: int | None = None
) -> int:
    """Driving days immediately before ``start_date``, unbroken.

    Booked, approved, in-progress, and completed trips all count:
    the rest rule judges the roster the driver actually faces,
    not only the days already driven. A single clear day resets
    the count, which is the point of planning one.
    """
    covered: set[datetime.date] = set()
    for trip in driver_trips(store, driver_id):
        if trip.id == exclude_trip_id or trip.status == "cancelled":
            continue
        day = trip.start_date
        while day <= trip.end_date:
            covered.add(day)
            day += datetime.timedelta(days=1)
    count = 0
    day = start_date - datetime.timedelta(days=1)
    while day in covered:
        count += 1
        day -= datetime.timedelta(days=1)
    return count


def trip_blockers(
    store: Store,
    vehicle_id: int,
    driver_id: int,
    start_date: datetime.date,
    end_date: datetime.date,
    *,
    passengers: int = 0,
    load_kg: float = 0.0,
    driving_hours_per_day: float = 0.0,
    stage: str = "book",
    exclude_trip_id: int | None = None,
) -> list[str]:
    """Why this vehicle and driver cannot take this window, if so.

    Shared by booking, approval, starting, and their previews so
    rehearsal and refusal can never disagree. Booking judges what
    cannot change by waiting -- licence category and expiry,
    seats, payload, overlap, hours, rest. Approval and starting
    additionally judge what waiting might fix: vehicle active,
    roadworthiness valid through the end date, service not
    overdue, no open critical job. A vehicle in maintenance may
    be booked for next month; it may not be approved today.
    """
    if stage not in ("book", "approve", "start"):
        raise ValueError(f"unknown trip stage: {stage!r}")
    vehicle = get_vehicle(store, vehicle_id)
    driver = get_driver(store, driver_id)
    blockers: list[str] = []
    if vehicle.status == "retired":
        blockers.append(f"vehicle {vehicle.code} is retired; retired vehicles take no trips")
    elif stage != "book" and vehicle.status != "active":
        blockers.append(
            f"vehicle {vehicle.code} is {vehicle.status};"
            " only an active vehicle is approved or driven"
        )
    if driver.status != "active":
        blockers.append(
            f"driver {driver.code} is {driver.status}; only an active driver takes a trip"
        )
    if not driver.licence_covers(vehicle.kind):
        blockers.append(
            f"driver {driver.code} holds category {driver.licence_category};"
            f" a {vehicle.kind} requires {vehicle.required_licence}"
        )
    if driver.licence_expiry_date < end_date:
        blockers.append(
            f"driver {driver.code} licence expires {driver.licence_expiry_date},"
            f" before the trip ends {end_date}"
        )
    if driver.medical_expiry_date is not None and driver.medical_expiry_date < end_date:
        blockers.append(
            f"driver {driver.code} medical expires {driver.medical_expiry_date},"
            f" before the trip ends {end_date}"
        )
    if passengers > vehicle.passenger_seats:
        blockers.append(
            f"{passengers} passenger(s) exceed vehicle {vehicle.code}"
            f" passenger seats {vehicle.passenger_seats} (driver excluded)"
        )
    if load_kg > vehicle.payload_kg:
        blockers.append(
            f"load {load_kg} kg exceeds vehicle {vehicle.code} payload {vehicle.payload_kg} kg"
        )
    if driving_hours_per_day > declarations.FLEET_MAX_DRIVING_HOURS_PER_DAY:
        blockers.append(
            f"driving {driving_hours_per_day} hours a day exceeds the"
            f" {declarations.FLEET_MAX_DRIVING_HOURS_PER_DAY} hour cap"
        )
    blockers.extend(
        f"trip {other.code} ({other.status}) already holds vehicle {vehicle.code}"
        f" {other.start_date} to {other.end_date}"
        for other in overlapping_trips(
            store,
            vehicle_id=vehicle_id,
            start_date=start_date,
            end_date=end_date,
            exclude_trip_id=exclude_trip_id,
        )
    )
    blockers.extend(
        f"trip {other.code} ({other.status}) already holds driver {driver.code}"
        f" {other.start_date} to {other.end_date}"
        for other in overlapping_trips(
            store,
            driver_id=driver_id,
            start_date=start_date,
            end_date=end_date,
            exclude_trip_id=exclude_trip_id,
        )
        if other.vehicle_id != vehicle_id
    )
    run = consecutive_driving_days(store, driver_id, start_date, exclude_trip_id)
    if run >= declarations.FLEET_MAX_CONSECUTIVE_DRIVING_DAYS:
        blockers.append(
            f"driver {driver.code} would drive a seventh consecutive day;"
            f" {run} driving day(s) run straight into {start_date}, rest first"
        )
    if stage != "book":
        road = roadworthiness_blocker(store, vehicle, end_date)
        if road:
            blockers.append(road)
        state = service_state(vehicle, start_date)
        if state["overdue"]:
            blockers.append(
                f"vehicle {vehicle.code} service is overdue"
                f" ({vehicle.km_since_service} km since service,"
                f" due date {vehicle.next_service_due_date}); service it first"
            )
        blockers.extend(
            f"critical maintenance job {job.code} is {job.status}: {job.description}"
            for job in vehicle_jobs(store, vehicle_id)
            if job.open and job.priority == "critical"
        )
    return blockers


def trip_gate_blockers(store: Store, trip: FleetTrip, stage: str) -> list[str]:
    """Trip blockers for an existing booking at approve/start stage.

    Approval, starting, and the approve preview all re-judge the
    same booked window; naming that call once keeps the three
    from drifting apart in which fields they pass.
    """
    return trip_blockers(
        store,
        trip.vehicle_id,
        trip.driver_id,
        trip.start_date,
        trip.end_date,
        passengers=trip.passengers,
        load_kg=trip.load_kg,
        driving_hours_per_day=trip.driving_hours_per_day,
        stage=stage,
        exclude_trip_id=trip.id,
    )


def completion_blockers(
    store: Store,
    trip_id: int,
    end_odometer_km: int | None,
    actual_driving_hours: float | None,
) -> list[str]:
    """Why completion cannot record this return yet, if so.

    Shared by completion and its preview. The odometer gate is
    the heart of it: an end reading below the start reading is
    refused, never rounded up or quietly swapped, because every
    fuel and service figure downstream trusts this number.
    """
    trip = get_trip(store, trip_id)
    blockers: list[str] = []
    if trip.status != "in_progress":
        blockers.append(f"trip is {trip.status}; only an in-progress trip can complete")
    try:
        end_km = validation.require_int("end_odometer_km", end_odometer_km, minimum=0)
        hours = validation.require_number(
            "actual_driving_hours", actual_driving_hours, minimum=0.0, maximum=24.0 * 366
        )
    except ValidationError as error:
        blockers.append(str(error))
        return blockers
    if trip.start_odometer_km is not None and end_km < trip.start_odometer_km:
        blockers.append(
            f"end odometer {end_km} km is below start odometer"
            f" {trip.start_odometer_km} km; odometers do not run backwards"
        )
    if hours > 24.0 * trip.window_days:
        blockers.append(
            f"actual driving {hours} hours exceeds the {trip.window_days} day"
            " window itself; check the logbook"
        )
    return blockers


def fuel_blockers(
    store: Store,
    vehicle_id: int,
    fuel_date: datetime.date,
    odometer_km: int,
    litres: float | None,
) -> list[str]:
    """Why this fuel purchase cannot join the sequence, if so.

    Fuel logs form an odometer sequence by date: a log dated
    after an existing one may not read lower, and a backdated log
    may not read higher than the log that follows it. Either
    direction breaking monotonicity poisons consumption figures,
    so both refuse with the offending log named.
    """
    vehicle = get_vehicle(store, vehicle_id)
    blockers: list[str] = []
    if not vehicle.live:
        blockers.append(f"vehicle {vehicle.code} is retired; retired vehicles take no fuel")
    try:
        validation.require_number("litres", litres, minimum=0.01, maximum=10000.0)
        validation.require_int("odometer_km", odometer_km, minimum=0)
    except ValidationError as error:
        blockers.append(str(error))
        return blockers
    for log in vehicle_fuel_logs(store, vehicle_id):
        if log.fuel_date < fuel_date and log.odometer_km > odometer_km:
            blockers.append(
                f"odometer {odometer_km} km on {fuel_date} is below fuel log"
                f" {log.code} at {log.odometer_km} km on {log.fuel_date}"
            )
        if log.fuel_date > fuel_date and log.odometer_km < odometer_km:
            blockers.append(
                f"odometer {odometer_km} km on {fuel_date} is above later fuel log"
                f" {log.code} at {log.odometer_km} km on {log.fuel_date}"
            )
    return blockers


def consumption_segments(store: Store, vehicle_id: int) -> list[dict[str, object]]:
    """Consumption between consecutive full tanks, oldest first.

    A segment opens at a full-tank log and closes at the next
    one; the litres counted are every purchase after the opening
    fill up to and including the closing fill, which together
    replace exactly what the distance burned. Part fills inside
    a segment count, part fills outside one do not invent a
    figure. A zero-distance segment is skipped, not divided by.
    """
    vehicle = get_vehicle(store, vehicle_id)
    logs = sorted(
        vehicle_fuel_logs(store, vehicle_id),
        key=lambda row: (row.fuel_date, row.odometer_km, row.id),
    )
    segments: list[dict[str, object]] = []
    opening: FleetFuelLog | None = None
    litres_since = 0.0
    for log in logs:
        if opening is None:
            if log.filled:
                opening = log
                litres_since = 0.0
            continue
        litres_since = round(litres_since + log.litres, 2)
        if not log.filled:
            continue
        distance = log.odometer_km - opening.odometer_km
        if distance > 0:
            rate = round(100.0 * litres_since / distance, 2)
            ceiling = vehicle.expected_litres_per_100km * (
                1.0 + declarations.FLEET_FUEL_ANOMALY_PERCENT / 100.0
            )
            segments.append(
                {
                    "vehicle_id": vehicle.id,
                    "vehicle_code": vehicle.code,
                    "from_code": opening.code,
                    "to_code": log.code,
                    "from_date": opening.fuel_date.isoformat(),
                    "to_date": log.fuel_date.isoformat(),
                    "distance_km": distance,
                    "litres": litres_since,
                    "litres_per_100km": rate,
                    "expected_litres_per_100km": vehicle.expected_litres_per_100km,
                    "anomalous": rate > round(ceiling, 2),
                }
            )
        opening = log
        litres_since = 0.0
    return segments


def _advance_odometer(store: Store, vehicle: FleetVehicle, reading_km: int, detail: str) -> None:
    """Move a vehicle's odometer forward to a trusted reading.

    Readings at or below the current figure leave it alone; the
    vehicle record always holds the highest reading anybody has
    honestly reported, never the most recent guess.
    """
    if reading_km > vehicle.odometer_km:
        store.audited_update(
            "fleet_vehicles",
            "odometer_km",
            reading_km,
            vehicle.id,
            "fleet.vehicle_odometer_advanced",
            "fleet_vehicle",
            f"{detail}; odometer {vehicle.odometer_km} -> {reading_km}",
        )


@_transactional
def create_vehicle(
    store: Store,
    *,
    code: str,
    name: str,
    kind: str,
    registration_plate: str,
    manufacture_year: int,
    passenger_seats: int,
    payload_kg: float,
    expected_litres_per_100km: float,
    fuel_type: str = "diesel",
    odometer_km: int = 0,
    service_interval_km: int = 10000,
    service_interval_days: int = 180,
    last_service_odometer_km: int | None = None,
    last_service_date: str | datetime.date | None = None,
    next_service_due_date: str | datetime.date | None = None,
    notes: str = "",
) -> FleetVehicle:
    """Register one vehicle, service clocks as last known.

    Passenger seats exclude the driver, stated once here so the
    capacity gate never argues about who the seventh seat is for.
    An unstated last-service odometer defaults to today's reading
    (serviced on arrival, the usual purchase discipline); an
    unstated due date is derived from the last service date and
    the day interval, or left honestly blank.
    """
    serviced_on = validation.optional_date("last_service_date", last_service_date)
    due_on = validation.optional_date("next_service_due_date", next_service_due_date)
    if due_on is None and serviced_on is not None:
        due_on = serviced_on + datetime.timedelta(days=service_interval_days)
    if serviced_on is not None and due_on is not None and due_on < serviced_on:
        raise ValidationError(
            f"next_service_due_date {due_on} predates last_service_date {serviced_on}"
        )
    last_km = odometer_km if last_service_odometer_km is None else last_service_odometer_km
    if last_km > odometer_km:
        raise ValidationError(
            f"last_service_odometer_km {last_km} exceeds odometer_km {odometer_km}"
        )
    values = validation.field_values(
        "name:text120 kind@FLEET_VEHICLE_KINDS registration_plate:text32"
        " fuel_type@FLEET_FUEL_TYPES manufacture_year:int1980..2100"
        " passenger_seats:int0..100 payload_kg:num0..100000"
        " odometer_km:int0..10000000"
        " expected_litres_per_100km:num0.1..100"
        " service_interval_km:int1000..100000"
        " service_interval_days:int30..1095 notes:opt",
        locals(),
    )
    vehicle_id = store.create_coded_record(
        "fleet_vehicles",
        code,
        {
            **values,
            "last_service_odometer_km": validation.require_int(
                "last_service_odometer_km", last_km, minimum=0
            ),
            "last_service_date": serviced_on.isoformat() if serviced_on else None,
            "next_service_due_date": due_on.isoformat() if due_on else None,
            "status": "active",
            "status_reason": "",
        },
        "fleet vehicle",
        "fleet.vehicle_created",
        "fleet_vehicle",
    )
    return get_vehicle(store, vehicle_id)


@_transactional
def vehicle_maintenance(store: Store, vehicle_id: int, *, reason: str) -> FleetVehicle:
    """Hold a vehicle in the yard, reason kept, bookings untouched.

    Future bookings stand -- the workshop may finish first -- but
    approval and starting refuse until the vehicle returns. A
    vehicle out on a trip cannot be held until it comes back.
    """
    vehicle = get_vehicle(store, vehicle_id)
    recorded = validation.require_reason(reason)
    out = [trip for trip in vehicle_trips(store, vehicle_id) if trip.status == "in_progress"]
    if out:
        raise RuleRefusedError(
            f"vehicle {vehicle.code} is out on trip {out[0].code}; hold it when it returns"
        )
    return _move_vehicle(
        store,
        vehicle,
        "maintenance",
        action="fleet.vehicle_maintenance",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(vehicle.notes, f"maintenance: {recorded}"),
        },
    )


@_transactional
def return_vehicle(store: Store, vehicle_id: int, *, notes: str = "") -> FleetVehicle:
    """Return a held vehicle to the roster, reason cleared."""
    vehicle = get_vehicle(store, vehicle_id)
    extra: dict[str, object] = {"status_reason": ""}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(vehicle.notes, f"returned: {addition}")
    return _move_vehicle(
        store,
        vehicle,
        "active",
        action="fleet.vehicle_returned",
        detail=f"odometer={vehicle.odometer_km}",
        extra=extra,
    )


@_transactional
def retire_vehicle(store: Store, vehicle_id: int, *, reason: str) -> FleetVehicle:
    """Retire a vehicle for good; open trips must be settled first."""
    vehicle = get_vehicle(store, vehicle_id)
    recorded = validation.require_reason(reason)
    open_trips = [trip for trip in vehicle_trips(store, vehicle_id) if trip.open]
    if open_trips:
        codes = ", ".join(trip.code for trip in open_trips)
        raise RuleRefusedError(
            f"vehicle {vehicle.code} still holds open trip(s) {codes};"
            " cancel or complete them before retiring it"
        )
    return _move_vehicle(
        store,
        vehicle,
        "retired",
        action="fleet.vehicle_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(vehicle.notes, f"retired: {recorded}"),
        },
    )


@_transactional
def record_odometer(
    store: Store, vehicle_id: int, *, odometer_km: int, notes: str = ""
) -> FleetVehicle:
    """Correct the odometer to a reading somebody actually saw.

    Forward only. A dashboard replaced or a misread digit that
    would move the figure backwards is recorded in notes and
    argued with a human, not silently rewound past every fuel
    and service figure that trusted the old number.
    """
    vehicle = get_vehicle(store, vehicle_id)
    reading = validation.require_int("odometer_km", odometer_km, minimum=0)
    if reading < vehicle.odometer_km:
        raise RuleRefusedError(
            f"odometer {reading} km is below vehicle {vehicle.code}"
            f" current {vehicle.odometer_km} km; odometers do not run backwards"
        )
    addition = validation.optional_text("notes", notes)
    if addition:
        store.update_field(
            "fleet_vehicles",
            "notes",
            validation.append_note(vehicle.notes, f"odometer: {addition}"),
            vehicle_id,
        )
    _advance_odometer(store, vehicle, reading, "odometer reading recorded")
    return get_vehicle(store, vehicle_id)


@_transactional
def create_driver(
    store: Store,
    *,
    code: str,
    name: str,
    licence_number: str,
    licence_category: str,
    licence_expiry_date: str | datetime.date,
    medical_expiry_date: str | datetime.date | None = None,
    phone: str = "",
    notes: str = "",
) -> FleetDriver:
    """Register one driver, licence as printed on the card.

    An already-expired licence may be registered -- the expiry
    queue then names it, and trip gates refuse it -- because a
    register that cannot record bad news will not hear it.
    """
    expiry = validation.parse_date("licence_expiry_date", licence_expiry_date)
    medical = validation.optional_date("medical_expiry_date", medical_expiry_date)
    values = validation.field_values(
        "name:text120 licence_number:text64"
        " licence_category@FLEET_LICENCE_CATEGORIES phone:opt32 notes:opt",
        locals(),
    )
    driver_id = store.create_coded_record(
        "fleet_drivers",
        code,
        {
            **values,
            "licence_expiry_date": expiry.isoformat(),
            "medical_expiry_date": medical.isoformat() if medical else None,
            "status": "active",
            "status_reason": "",
        },
        "fleet driver",
        "fleet.driver_created",
        "fleet_driver",
    )
    return get_driver(store, driver_id)


@_transactional
def suspend_driver(store: Store, driver_id: int, *, reason: str) -> FleetDriver:
    """Suspend a driver from trips, reason kept, licence untouched."""
    driver = get_driver(store, driver_id)
    recorded = validation.require_reason(reason)
    return _move_driver(
        store,
        driver,
        "suspended",
        action="fleet.driver_suspended",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(driver.notes, f"suspended: {recorded}"),
        },
    )


@_transactional
def reinstate_driver(store: Store, driver_id: int) -> FleetDriver:
    """Return a suspended driver to the roster, reason cleared."""
    driver = get_driver(store, driver_id)
    return _move_driver(
        store,
        driver,
        "active",
        action="fleet.driver_reinstated",
        detail=f"licence={driver.licence_category} expires={driver.licence_expiry_date}",
        extra={"status_reason": ""},
    )


@_transactional
def retire_driver(store: Store, driver_id: int, *, reason: str) -> FleetDriver:
    """Retire a driver from driving; open trips settled first."""
    driver = get_driver(store, driver_id)
    recorded = validation.require_reason(reason)
    open_trips = [trip for trip in driver_trips(store, driver_id) if trip.open]
    if open_trips:
        codes = ", ".join(trip.code for trip in open_trips)
        raise RuleRefusedError(
            f"driver {driver.code} still holds open trip(s) {codes};"
            " cancel or complete them before retiring the driver"
        )
    return _move_driver(
        store,
        driver,
        "retired",
        action="fleet.driver_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(driver.notes, f"retired: {recorded}"),
        },
    )


@_transactional
def renew_licence(
    store: Store,
    driver_id: int,
    *,
    licence_expiry_date: str | datetime.date,
    licence_category: str | None = None,
    medical_expiry_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> FleetDriver:
    """Record a renewed licence, and a category upgrade with it.

    The new expiry must still be in the future; recording a
    renewal that has already lapsed is a diary error, not a
    renewal. Category only changes when stated, so a plain
    renewal cannot quietly downgrade a truck driver to cars.
    """
    driver = get_driver(store, driver_id)
    if not driver.live:
        raise RuleRefusedError(f"driver {driver.code} is retired; retired drivers do not renew")
    expiry = validation.parse_date("licence_expiry_date", licence_expiry_date)
    as_of = validation.resolve_today(today)
    if expiry < as_of:
        raise ValidationError(f"licence_expiry_date {expiry} is already past on {as_of}")
    if licence_category is not None:
        category = validation.require_choice(
            "licence_category", licence_category, declarations.FLEET_LICENCE_CATEGORIES
        )
        store.audited_update(
            "fleet_drivers",
            "licence_category",
            category,
            driver_id,
            "fleet.driver_licence_category",
            "fleet_driver",
            f"category {driver.licence_category} -> {category}",
        )
    medical = validation.optional_date("medical_expiry_date", medical_expiry_date)
    if medical is not None:
        store.audited_update(
            "fleet_drivers",
            "medical_expiry_date",
            medical.isoformat(),
            driver_id,
            "fleet.driver_medical_renewed",
            "fleet_driver",
            f"medical expiry {driver.medical_expiry_date} -> {medical}",
        )
    store.audited_update(
        "fleet_drivers",
        "licence_expiry_date",
        expiry.isoformat(),
        driver_id,
        "fleet.driver_licence_renewed",
        "fleet_driver",
        f"licence expiry {driver.licence_expiry_date} -> {expiry}",
    )
    return get_driver(store, driver_id)


@_transactional
def book_trip(
    store: Store,
    *,
    code: str,
    vehicle_id: int,
    driver_id: int,
    purpose: str,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
    mission_id: int | None = None,
    purpose_kind: str = "collecting",
    destination: str = "",
    passengers: int = 0,
    load_kg: float = 0.0,
    driving_hours_per_day: float = 0.0,
    notes: str = "",
) -> FleetTrip:
    """Book one vehicle and driver over one inclusive window.

    Booking refuses what waiting cannot fix -- wrong licence
    category, licence or medical expiring before the return,
    too many passengers or too much load, an overlapping hold on
    vehicle or driver, an hours or rest breach. A vehicle in
    maintenance, an inspection expiring, or a service falling
    due may still be booked against, because all three can be
    put right before approval; approval is where they bite.
    """
    vehicle = get_vehicle(store, vehicle_id)
    get_driver(store, driver_id)
    if mission_id is not None:
        store.require_row("mission", "missions", mission_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    values = validation.field_values(
        "purpose_kind@FLEET_TRIP_PURPOSES purpose:text200 destination:opt160"
        " passengers:int0..100 load_kg:num0..100000"
        " driving_hours_per_day:num0..24 notes:opt",
        locals(),
    )
    blockers = trip_blockers(
        store,
        vehicle_id,
        driver_id,
        start,
        end,
        passengers=int(str(values["passengers"])),
        load_kg=float(str(values["load_kg"])),
        driving_hours_per_day=float(str(values["driving_hours_per_day"])),
        stage="book",
    )
    if blockers:
        raise RuleRefusedError(
            f"vehicle {vehicle.code} cannot be booked {start} to {end}: " + "; ".join(blockers)
        )
    trip_id = store.create_coded_record(
        "fleet_trips",
        code,
        {
            **values,
            "vehicle_id": vehicle_id,
            "driver_id": driver_id,
            "mission_id": mission_id,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "status": "booked",
            "approved_by": "",
            "start_odometer_km": None,
            "end_odometer_km": None,
            "actual_driving_hours": None,
            "started_date": None,
            "completed_date": None,
            "closed_reason": "",
        },
        "fleet trip",
        "fleet.trip_booked",
        "fleet_trip",
    )
    return get_trip(store, trip_id)


@_transactional
def approve_trip(store: Store, trip_id: int, *, approved_by: str) -> FleetTrip:
    """Approve a booking once every gate holds, approver named.

    Approval is the promise to the collecting team, so it
    rechecks the whole board: vehicle active, roadworthiness
    through the return date, service not overdue, no critical
    job open, licence and holds still clean.
    """
    trip = get_trip(store, trip_id)
    approver = validation.require_text("approved_by", approved_by, max_length=80)
    blockers = trip_gate_blockers(store, trip, "approve")
    if blockers:
        raise RuleRefusedError(f"trip {trip.code} cannot be approved: " + "; ".join(blockers))
    return _move_trip(
        store,
        trip,
        "approved",
        action="fleet.trip_approved",
        detail=f"approved_by={approver}",
        extra={"approved_by": approver},
    )


@_transactional
def start_trip(
    store: Store,
    trip_id: int,
    *,
    start_odometer_km: int,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> FleetTrip:
    """Send the vehicle out, gates and odometer rechecked at the gate.

    A licence may have been suspended, an inspection may have
    failed, another trip may have taken the odometer further
    since approval; the start reading must sit at or above the
    vehicle's current figure, and the start date inside the
    booked window's end, or the honest move is to rebook.
    """
    trip = get_trip(store, trip_id)
    vehicle = get_vehicle(store, trip.vehicle_id)
    reading = validation.require_int("start_odometer_km", start_odometer_km, minimum=0)
    if reading < vehicle.odometer_km:
        raise RuleRefusedError(
            f"start odometer {reading} km is below vehicle {vehicle.code}"
            f" current {vehicle.odometer_km} km; odometers do not run backwards"
        )
    started = validation.optional_past_date("started_date", started_date, today)
    if started > trip.end_date:
        raise RuleRefusedError(
            f"trip {trip.code} window ended {trip.end_date};"
            f" starting on {started} is a new booking, not this one"
        )
    blockers = trip_gate_blockers(store, trip, "start")
    if blockers:
        raise RuleRefusedError(f"trip {trip.code} cannot start: " + "; ".join(blockers))
    moved = _move_trip(
        store,
        trip,
        "in_progress",
        action="fleet.trip_started",
        detail=f"started={started} odometer={reading}",
        extra={"start_odometer_km": reading, "started_date": started.isoformat()},
    )
    _advance_odometer(store, vehicle, reading, f"trip {trip.code} started")
    return moved


@_transactional
def complete_trip(
    store: Store,
    trip_id: int,
    *,
    end_odometer_km: int | None,
    actual_driving_hours: float | None,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> FleetTrip:
    """Bring the vehicle back, distance and hours on record.

    Completion advances the vehicle odometer in the same
    transaction, so service clocks and fuel figures see the
    kilometres the moment the trip closes. Vehicle and driver
    standing are not rechecked: a vehicle that went out comes
    back into the register whatever happened meanwhile.
    """
    trip = get_trip(store, trip_id)
    blockers = completion_blockers(store, trip_id, end_odometer_km, actual_driving_hours)
    if blockers:
        raise RuleRefusedError(f"trip {trip.code} cannot complete: " + "; ".join(blockers))
    completed = validation.optional_past_date("completed_date", completed_date, today)
    if trip.started_date is not None and completed < trip.started_date:
        raise ValidationError(
            f"completed_date {completed} predates trip {trip.code} started {trip.started_date}"
        )
    end_km = validation.require_int("end_odometer_km", end_odometer_km, minimum=0)
    hours = validation.require_number(
        "actual_driving_hours", actual_driving_hours, minimum=0.0, maximum=24.0 * 366
    )
    extra: dict[str, object] = {
        "end_odometer_km": end_km,
        "actual_driving_hours": hours,
        "completed_date": completed.isoformat(),
    }
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(trip.notes, addition)
    moved = _move_trip(
        store,
        trip,
        "completed",
        action="fleet.trip_completed",
        detail=f"completed={completed} odometer={end_km} hours={hours}",
        extra=extra,
    )
    _advance_odometer(
        store, get_vehicle(store, trip.vehicle_id), end_km, f"trip {trip.code} completed"
    )
    return moved


@_transactional
def cancel_trip(store: Store, trip_id: int, *, reason: str) -> FleetTrip:
    """Call a booked or approved trip off, reason kept, holds freed."""
    trip = get_trip(store, trip_id)
    recorded = validation.require_reason(reason)
    return _move_trip(
        store,
        trip,
        "cancelled",
        action="fleet.trip_cancelled",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(trip.notes, f"cancelled: {recorded}"),
        },
    )


@_transactional
def record_fuel(
    store: Store,
    *,
    code: str,
    vehicle_id: int,
    odometer_km: int,
    litres: float,
    fuel_date: str | datetime.date | None = None,
    trip_id: int | None = None,
    driver_id: int | None = None,
    total_cost: str = "0",
    full_tank: int = 1,
    station: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> FleetFuelLog:
    """Record one fuel purchase against the odometer sequence.

    ``full_tank`` says the tank was filled to full, which is
    what makes consumption between two such logs measurable;
    a part fill is recorded honestly and joins the next segment.
    A log naming a trip must name that trip's own vehicle, so
    fuel never credits a journey another vehicle drove.
    """
    vehicle = get_vehicle(store, vehicle_id)
    if trip_id is not None:
        trip = get_trip(store, trip_id)
        if trip.vehicle_id != vehicle_id:
            raise RuleRefusedError(
                f"trip {trip.code} drove vehicle {trip.vehicle_id};"
                f" its fuel cannot be logged against vehicle {vehicle_id}"
            )
    if driver_id is not None:
        get_driver(store, driver_id)
    as_of = validation.resolve_today(today)
    bought = validation.optional_past_date("fuel_date", fuel_date, as_of)
    values = validation.field_values(
        "odometer_km:int0..10000000 litres:num0.01..10000"
        " total_cost:money full_tank:int0..1 station:opt120 notes:opt",
        locals(),
    )
    blockers = fuel_blockers(store, vehicle_id, bought, odometer_km, litres)
    if blockers:
        raise RuleRefusedError(
            f"fuel for vehicle {vehicle.code} cannot be logged: " + "; ".join(blockers)
        )
    log_id = store.create_coded_record(
        "fleet_fuel_logs",
        code,
        {
            "vehicle_id": vehicle_id,
            "trip_id": trip_id,
            "driver_id": driver_id,
            "fuel_date": bought.isoformat(),
            "odometer_km": values["odometer_km"],
            "litres": values["litres"],
            "total_cost_cents": values["total_cost"],
            "full_tank": values["full_tank"],
            "station": values["station"],
            "notes": values["notes"],
        },
        "fleet fuel log",
        "fleet.fuel_recorded",
        "fleet_fuel_log",
    )
    _advance_odometer(store, vehicle, odometer_km, f"fuel log {code}")
    return get_fuel_log(store, log_id)


@_transactional
def report_job(
    store: Store,
    *,
    code: str,
    vehicle_id: int,
    description: str,
    kind: str = "repair",
    priority: str = "normal",
    reported_date: str | datetime.date | None = None,
    due_date: str | datetime.date | None = None,
    odometer_km: int | None = None,
    workshop: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> FleetMaintenanceJob:
    """Report one unit of workshop work against a live vehicle."""
    vehicle = get_vehicle(store, vehicle_id)
    if not vehicle.live:
        raise RuleRefusedError(f"vehicle {vehicle.code} is retired; retired vehicles take no work")
    as_of = validation.resolve_today(today)
    reported = validation.optional_past_date("reported_date", reported_date, as_of)
    due = validation.optional_date("due_date", due_date)
    if due is not None and due < reported:
        raise ValidationError(f"due_date {due} predates reported_date {reported}")
    reading = vehicle.odometer_km if odometer_km is None else odometer_km
    values = validation.field_values(
        "kind@FLEET_JOB_KINDS priority@FLEET_JOB_PRIORITIES"
        " description:text300 workshop:opt120 notes:opt",
        locals(),
    )
    job_id = store.create_coded_record(
        "fleet_maintenance_jobs",
        code,
        {
            **values,
            "vehicle_id": vehicle_id,
            "status": "open",
            "reported_date": reported.isoformat(),
            "due_date": due.isoformat() if due else None,
            "odometer_km": validation.require_int("odometer_km", reading, minimum=0),
            "completed_date": None,
            "completed_odometer_km": None,
            "cost_cents": None,
            "closed_reason": "",
        },
        "fleet maintenance job",
        "fleet.job_reported",
        "fleet_maintenance_job",
    )
    return get_job(store, job_id)


@_transactional
def start_job(store: Store, job_id: int, *, workshop: str = "") -> FleetMaintenanceJob:
    """Send a job to the workshop, naming it where known."""
    job = get_job(store, job_id)
    extra: dict[str, object] = {}
    named = validation.optional_text("workshop", workshop, max_length=120)
    if named:
        extra["workshop"] = named
    return _move_job(
        store,
        job,
        "in_progress",
        action="fleet.job_started",
        detail=f"workshop={named or job.workshop or 'unrecorded'}",
        extra=extra or None,
    )


@_transactional
def complete_job(
    store: Store,
    job_id: int,
    *,
    completed_odometer_km: int,
    completed_date: str | datetime.date | None = None,
    cost: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> FleetMaintenanceJob:
    """Close a job with date and odometer; a service resets clocks.

    Only ``kind=service`` moves last-service odometer, date, and
    next due date -- a thorough brake repair is not a service,
    and letting it reset the clock is how services get skipped.
    The vehicle odometer advances to the completion reading.
    """
    job = get_job(store, job_id)
    vehicle = get_vehicle(store, job.vehicle_id)
    reading = validation.require_int("completed_odometer_km", completed_odometer_km, minimum=0)
    if reading < job.odometer_km:
        raise RuleRefusedError(
            f"completed odometer {reading} km is below job {job.code}"
            f" reported at {job.odometer_km} km"
        )
    completed = validation.optional_past_date("completed_date", completed_date, today)
    if completed < job.reported_date:
        raise ValidationError(
            f"completed_date {completed} predates job {job.code} reported {job.reported_date}"
        )
    extra: dict[str, object] = {
        "completed_date": completed.isoformat(),
        "completed_odometer_km": reading,
    }
    if cost is not None:
        extra["cost_cents"] = validation.parse_money_cents("cost", cost)
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(job.notes, addition)
    moved = _move_job(
        store,
        job,
        "completed",
        action="fleet.job_completed",
        detail=f"completed={completed} odometer={reading} kind={job.kind}",
        extra=extra,
    )
    _advance_odometer(store, vehicle, reading, f"job {job.code} completed")
    if job.kind == "service":
        due = completed + datetime.timedelta(days=vehicle.service_interval_days)
        for field, value in (
            ("last_service_odometer_km", reading),
            # Due date first: the CHECK next >= last must hold at
            # every step when a late service jumps past the old due.
            ("next_service_due_date", due.isoformat()),
            ("last_service_date", completed.isoformat()),
        ):
            store.audited_update(
                "fleet_vehicles",
                field,
                value,
                vehicle.id,
                "fleet.vehicle_serviced",
                "fleet_vehicle",
                f"service job {job.code} completed {completed} at {reading} km",
            )
    return moved


@_transactional
def cancel_job(store: Store, job_id: int, *, reason: str) -> FleetMaintenanceJob:
    """Cancel a job with the reason: duplicate, not found, superseded."""
    job = get_job(store, job_id)
    recorded = validation.require_reason(reason)
    return _move_job(
        store,
        job,
        "cancelled",
        action="fleet.job_cancelled",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(job.notes, f"cancelled: {recorded}"),
        },
    )


@_transactional
def record_inspection(
    store: Store,
    *,
    code: str,
    vehicle_id: int,
    result: str,
    inspector: str,
    expiry_date: str | datetime.date,
    kind: str = "roadworthiness",
    inspection_date: str | datetime.date | None = None,
    odometer_km: int | None = None,
    defects: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> FleetInspection:
    """Record one inspection judgement, defects in words on a fail.

    A failed roadworthiness inspection holds an active vehicle
    in maintenance immediately, reason naming the defects; the
    vehicle returns only when somebody returns it, pass or no
    pass, because the pass judges the defects, not the whole
    workshop queue that gathered meanwhile.
    """
    vehicle = get_vehicle(store, vehicle_id)
    if not vehicle.live:
        raise RuleRefusedError(
            f"vehicle {vehicle.code} is retired; retired vehicles are not inspected"
        )
    as_of = validation.resolve_today(today)
    inspected = validation.optional_past_date("inspection_date", inspection_date, as_of)
    expiry = validation.parse_date("expiry_date", expiry_date)
    if expiry <= inspected:
        raise ValidationError(f"expiry_date {expiry} must fall after inspection_date {inspected}")
    values = validation.field_values(
        "kind@FLEET_INSPECTION_KINDS result@FLEET_INSPECTION_RESULTS"
        " inspector:text80 defects:opt500 notes:opt",
        locals(),
    )
    if values["result"] == "fail" and not str(values["defects"]):
        raise ValidationError("defects must say what failed, in words, on a failed inspection")
    reading = vehicle.odometer_km if odometer_km is None else odometer_km
    inspection_id = store.create_coded_record(
        "fleet_inspections",
        code,
        {
            **values,
            "vehicle_id": vehicle_id,
            "inspection_date": inspected.isoformat(),
            "expiry_date": expiry.isoformat(),
            "odometer_km": validation.require_int("odometer_km", reading, minimum=0),
        },
        "fleet inspection",
        "fleet.inspection_recorded",
        "fleet_inspection",
    )
    _advance_odometer(store, vehicle, reading, f"inspection {code}")
    if values["kind"] == "roadworthiness" and values["result"] == "fail":
        current = get_vehicle(store, vehicle_id)
        if current.status == "active":
            reason = f"failed roadworthiness {inspected}: {values['defects']}"
            _move_vehicle(
                store,
                current,
                "maintenance",
                action="fleet.vehicle_maintenance",
                detail=reason,
                extra={
                    "status_reason": reason,
                    "notes": validation.append_note(current.notes, f"maintenance: {reason}"),
                },
            )
    return get_inspection(store, inspection_id)


__all__ = [
    "FleetDriver",
    "FleetFuelLog",
    "FleetInspection",
    "FleetMaintenanceJob",
    "FleetTrip",
    "FleetVehicle",
    "approve_trip",
    "book_trip",
    "cancel_job",
    "cancel_trip",
    "complete_job",
    "complete_trip",
    "completion_blockers",
    "consecutive_driving_days",
    "consumption_segments",
    "create_driver",
    "create_vehicle",
    "driver_trips",
    "fuel_blockers",
    "get_driver",
    "get_driver_by_code",
    "get_fuel_log",
    "get_fuel_log_by_code",
    "get_inspection",
    "get_inspection_by_code",
    "get_job",
    "get_job_by_code",
    "get_trip",
    "get_trip_by_code",
    "get_vehicle",
    "get_vehicle_by_code",
    "jobs_by_status",
    "latest_inspection",
    "list_drivers",
    "list_fuel_logs",
    "list_inspections",
    "list_jobs",
    "list_trips",
    "list_vehicles",
    "overlapping_trips",
    "record_fuel",
    "record_inspection",
    "record_odometer",
    "reinstate_driver",
    "renew_licence",
    "report_job",
    "retire_driver",
    "retire_vehicle",
    "return_vehicle",
    "roadworthiness_blocker",
    "service_state",
    "start_job",
    "start_trip",
    "suspend_driver",
    "trip_blockers",
    "trip_gate_blockers",
    "trips_by_status",
    "vehicle_fuel_logs",
    "vehicle_inspections",
    "vehicle_jobs",
    "vehicle_maintenance",
    "vehicle_trips",
]
