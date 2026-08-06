"""Fleet economics: what a kilometre, an hour, and a year cost.

``fleet_analysis`` describes the fleet's shape; this module prices
it.  Fuel logs and completed workshop jobs are the only money the
register records, so every figure here is built from those two
streams set against completed-trip distance -- never from a tariff
invented at report time.  Three conventions hold throughout:

- A rate whose denominator is zero is ``None``, not zero.  A kind
  with no completed distance has no cost per kilometre, and
  printing ``0.0`` would rank it cheapest in every table.
- Money stays in cents, as recorded.  Rates are cents per
  kilometre (or per hour, per passenger-kilometre) rounded to two
  places; totals are exact integer cents.
- Forecasts name their ingredients.  A maintenance forecast that
  cannot say how much is recurring wear, how much is the next
  service, and how much is work already reported is a number
  nobody can argue with, which is not the same as a number
  anybody should budget from.
"""

import collections
import dataclasses
import datetime
import statistics
import typing

from sementa import declarations, fleet, validation
from sementa.errors import ValidationError
from sementa.store import Store

Row = dict[str, object]
Shock = float


def _rate(numerator: float, denominator: float, digits: int = 2) -> float | None:
    """Numerator per denominator unit, or None over no denominator."""
    if not denominator:
        return None
    return round(numerator / denominator, digits)


def _share(part: float, whole: float) -> float | None:
    """Percentage share at one decimal, None over an empty whole."""
    return validation.percent(part, whole)


def _median(values: typing.Iterable[float]) -> float | None:
    """Median of a possibly empty sample, rounded for display."""
    sample = sorted(values)
    return round(statistics.median(sample), 2) if sample else None


def _check_window(since: datetime.date | None, until: datetime.date | None) -> None:
    """Refuse a backwards reporting window before any arithmetic."""
    if since is not None and until is not None and until < since:
        raise ValidationError(f"until {until} predates since {since}")


def _inside(
    day: datetime.date | None, since: datetime.date | None, until: datetime.date | None
) -> bool:
    """Whether a dated record falls in the optional window.

    An undated record joins an unbounded report but not a bounded
    one: guessing its date would move money between periods.
    """
    if since is None and until is None:
        return True
    if day is None:
        return False
    return (since is None or day >= since) and (until is None or day <= until)


@dataclasses.dataclass
class _Ledger:
    """One vehicle's period totals, accumulated in a single pass."""

    vehicle: fleet.FleetVehicle
    distance_km: int = 0
    completed_trips: int = 0
    fuel_cents: int = 0
    fuel_litres: float = 0.0
    job_cents: int = 0
    costed_jobs: int = 0
    open_jobs: int = 0
    critical_open: int = 0

    @property
    def total_cents(self) -> int:
        """Fuel plus workshop money recorded in the period."""
        return self.fuel_cents + self.job_cents

    @property
    def cents_per_km(self) -> float | None:
        """All-in recorded cost per completed kilometre."""
        return _rate(self.total_cents, self.distance_km)


def _ledgers(
    store: Store, since: datetime.date | None = None, until: datetime.date | None = None
) -> dict[int, _Ledger]:
    """Per-vehicle ledgers from one pass over trips, fuel, jobs.

    Trips count on their completion date (falling back to the
    booked end where completion was never dated), fuel on its
    purchase date, jobs on their completion date.  Open jobs are
    counted regardless of window: work still owed is owed today.
    """
    _check_window(since, until)
    books = {vehicle.id: _Ledger(vehicle) for vehicle in fleet.list_vehicles(store, limit=10000)}
    for trip in fleet.list_trips(store, limit=10000):
        book = books.get(trip.vehicle_id)
        if book is None or trip.status != "completed":
            continue
        if not _inside(trip.completed_date or trip.end_date, since, until):
            continue
        distance = trip.distance_km or 0
        book.distance_km += distance
        book.completed_trips += 1
    for log in fleet.list_fuel_logs(store, limit=10000):
        book = books.get(log.vehicle_id)
        if book is None or not _inside(log.fuel_date, since, until):
            continue
        book.fuel_cents += log.total_cost_cents
        book.fuel_litres = round(book.fuel_litres + log.litres, 2)
    for job in fleet.list_jobs(store, limit=10000):
        book = books.get(job.vehicle_id)
        if book is None:
            continue
        if job.open:
            book.open_jobs += 1
            book.critical_open += job.priority == "critical"
        elif job.status == "completed" and _inside(job.completed_date, since, until):
            if job.cost_cents is not None:
                book.costed_jobs += 1
                book.job_cents += job.cost_cents
    return books


def kind_cost_per_km(
    store: Store, *, since: datetime.date | None = None, until: datetime.date | None = None
) -> list[Row]:
    """Recorded cost per completed kilometre, grouped by vehicle kind.

    The kind rate is distance-weighted -- total cents over total
    kilometres -- so a motorcycle that did one long trip cannot
    outvote the pickups that did the season.  Beside it sit the
    median vehicle's own rate and the spread between cheapest
    and dearest vehicle, because a kind whose vehicles disagree
    wildly is a maintenance story, not a purchasing one.  Kinds
    with vehicles but no completed distance still appear, with
    ``None`` rates, so absence of evidence is visible.
    """
    books = _ledgers(store, since, until)
    by_kind: dict[str, list[_Ledger]] = collections.defaultdict(list)
    for book in books.values():
        by_kind[book.vehicle.kind].append(book)
    fleet_distance = sum(book.distance_km for book in books.values())
    fleet_cents = sum(book.total_cents for book in books.values())
    rows: list[Row] = []
    for kind in declarations.FLEET_VEHICLE_KINDS:
        members = by_kind.get(kind, [])
        if not members:
            continue
        distance = sum(book.distance_km for book in members)
        fuel = sum(book.fuel_cents for book in members)
        workshop = sum(book.job_cents for book in members)
        litres = round(sum(book.fuel_litres for book in members), 2)
        vehicle_rates = [rate for book in members if (rate := book.cents_per_km) is not None]
        cheapest = min(
            (book for book in members if book.cents_per_km is not None),
            key=lambda book: book.cents_per_km or 0.0,
            default=None,
        )
        dearest = max(
            (book for book in members if book.cents_per_km is not None),
            key=lambda book: book.cents_per_km or 0.0,
            default=None,
        )
        rows.append(
            {
                "kind": kind,
                "vehicles": len(members),
                "live_vehicles": sum(book.vehicle.live for book in members),
                "completed_trips": sum(book.completed_trips for book in members),
                "distance_km": distance,
                "distance_share_percent": _share(distance, fleet_distance),
                "fuel_cents": fuel,
                "workshop_cents": workshop,
                "total_cents": fuel + workshop,
                "cost_share_percent": _share(fuel + workshop, fleet_cents),
                "fuel_cents_per_km": _rate(fuel, distance),
                "workshop_cents_per_km": _rate(workshop, distance),
                "total_cents_per_km": _rate(fuel + workshop, distance),
                "litres_per_100km": _rate(100.0 * litres, distance),
                "median_vehicle_cents_per_km": _median(vehicle_rates),
                "rate_spread_cents_per_km": (
                    round(max(vehicle_rates) - min(vehicle_rates), 2)
                    if len(vehicle_rates) > 1
                    else None
                ),
                "cheapest_vehicle": cheapest.vehicle.code if cheapest else None,
                "dearest_vehicle": dearest.vehicle.code if dearest else None,
                "open_jobs": sum(book.open_jobs for book in members),
                "critical_open_jobs": sum(book.critical_open for book in members),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["total_cents_per_km"] is None,
            -(row["total_cents_per_km"] or 0.0),  # type: ignore[operator]
            str(row["kind"]),
        ),
    )


def _checked_shocks(shocks_percent: typing.Iterable[Shock]) -> list[float]:
    """Validate a shock ladder: non-empty, each above -100 percent."""
    ladder = [float(shock) for shock in shocks_percent]
    if not ladder:
        raise ValidationError("shocks_percent must name at least one shock")
    for shock in ladder:
        if shock <= -100.0:
            raise ValidationError(f"shock {shock} percent would price fuel at or below zero")
    return sorted(set(ladder))


def fuel_price_sensitivity(
    store: Store, *, shocks_percent: typing.Iterable[Shock] = (-20.0, -10.0, 10.0, 25.0, 50.0)
) -> list[Row]:
    """What a fuel-price move does to spend and cost per kilometre.

    One row per fuel type actually bought.  The base price is the
    volume-weighted price paid (total cents over total litres),
    and each shock reprices the same litres -- consumption is
    held fixed, so the table answers "what if the pump price
    moves", not "what if drivers adapt".  The per-kilometre leg
    divides by completed distance of vehicles burning that fuel,
    which is what turns a price shock into a trip-budget shock.
    Annualised spend spreads the recorded purchases over the span
    they cover, floored at thirty days so a single tankful in a
    quiet month does not annualise into a fortune.
    """
    ladder = _checked_shocks(shocks_percent)
    books = _ledgers(store)
    distance_by_fuel: collections.Counter[str] = collections.Counter()
    vehicles_by_fuel: dict[str, set[int]] = collections.defaultdict(set)
    for book in books.values():
        distance_by_fuel[book.vehicle.fuel_type] += book.distance_km
        vehicles_by_fuel[book.vehicle.fuel_type].add(book.vehicle.id)
    litres_by_fuel: dict[str, float] = collections.defaultdict(float)
    cents_by_fuel: collections.Counter[str] = collections.Counter()
    logs_by_fuel: collections.Counter[str] = collections.Counter()
    first_buy: dict[str, datetime.date] = {}
    last_buy: dict[str, datetime.date] = {}
    fuel_of = {book.vehicle.id: book.vehicle.fuel_type for book in books.values()}
    for log in fleet.list_fuel_logs(store, limit=10000):
        fuel = fuel_of.get(log.vehicle_id, "unknown")
        litres_by_fuel[fuel] += log.litres
        cents_by_fuel[fuel] += log.total_cost_cents
        logs_by_fuel[fuel] += 1
        first_buy[fuel] = min(first_buy.get(fuel, log.fuel_date), log.fuel_date)
        last_buy[fuel] = max(last_buy.get(fuel, log.fuel_date), log.fuel_date)
    rows: list[Row] = []
    for fuel in sorted(litres_by_fuel):
        litres = round(litres_by_fuel[fuel], 2)
        cents = cents_by_fuel[fuel]
        distance = distance_by_fuel.get(fuel, 0)
        span_days = max((last_buy[fuel] - first_buy[fuel]).days, 30)
        scenarios: dict[str, Row] = {}
        for shock in ladder:
            repriced = round(cents * (1.0 + shock / 100.0))
            scenarios[f"{shock:+.0f}%"] = {
                "shock_percent": shock,
                "price_cents_per_litre": _rate(cents * (1.0 + shock / 100.0), litres),
                "spend_cents": repriced,
                "delta_cents": repriced - cents,
                "fuel_cents_per_km": _rate(repriced, distance),
            }
        rows.append(
            {
                "fuel_type": fuel,
                "vehicles": len(vehicles_by_fuel.get(fuel, set())),
                "fuel_logs": logs_by_fuel[fuel],
                "litres": litres,
                "spend_cents": cents,
                "weighted_price_cents_per_litre": _rate(cents, litres),
                "completed_distance_km": distance,
                "fuel_cents_per_km": _rate(cents, distance),
                "litres_per_100km": _rate(100.0 * litres, distance),
                "annualised_spend_cents": round(cents * 365.0 / span_days),
                "span_days": span_days,
                "scenarios": scenarios,
            }
        )
    return sorted(rows, key=lambda row: -int(str(row["spend_cents"])))


def _job_cost_samples(store: Store) -> dict[tuple[int | None, str], list[int]]:
    """Completed job costs keyed by (vehicle or None, job kind).

    The ``None`` leg is the fleet-wide sample for that kind, used
    when a vehicle has never paid for that sort of work itself.
    """
    samples: dict[tuple[int | None, str], list[int]] = collections.defaultdict(list)
    for job in fleet.list_jobs(store, limit=10000):
        if job.status == "completed" and job.cost_cents is not None:
            samples[(job.vehicle_id, job.kind)].append(job.cost_cents)
            samples[(None, job.kind)].append(job.cost_cents)
            samples[(None, "any")].append(job.cost_cents)
    return samples


def _typical_job_cost(
    samples: dict[tuple[int | None, str], list[int]], vehicle_id: int, kind: str
) -> tuple[float | None, str]:
    """Median cost for a job kind, naming which sample priced it."""
    for key, basis in (
        ((vehicle_id, kind), "vehicle_history"),
        ((None, kind), "fleet_kind_history"),
        ((None, "any"), "fleet_history"),
    ):
        priced = _median(samples.get(key, []))
        if priced is not None:
            return priced, basis
    return None, "unpriced"


def _km_pace(store: Store, vehicle_id: int, today: datetime.date) -> float:
    """Completed kilometres per day since the vehicle's first trip.

    The span runs to today, not to the last trip, so a vehicle
    parked for a season forecasts like a parked vehicle.  A
    thirty-day floor keeps one long first mission from setting
    an absurd pace.
    """
    trips = [
        trip
        for trip in fleet.vehicle_trips(store, vehicle_id)
        if trip.status == "completed" and trip.distance_km
    ]
    if not trips:
        return 0.0
    first = min(trip.start_date for trip in trips)
    span = max((today - first).days, 30)
    return sum(trip.distance_km or 0 for trip in trips) / span


def _services_expected(
    vehicle: fleet.FleetVehicle, projected_km: float, today: datetime.date, horizon_days: int
) -> int:
    """Services falling due inside the horizon, by km or by date.

    Both clocks are consulted and the larger count wins: a
    vehicle driven hard hits the kilometre clock, a vehicle
    parked hits the calendar one, and either way the workshop
    bill arrives.
    """
    by_km = 0
    if projected_km > vehicle.km_to_service:
        overshoot = projected_km - vehicle.km_to_service
        by_km = 1 + int((overshoot - 1) // vehicle.service_interval_km)
    by_date = 0
    due = vehicle.next_service_due_date
    if due is not None and due <= today + datetime.timedelta(days=horizon_days):
        remaining = horizon_days - max((due - today).days, 0)
        by_date = 1 + remaining // vehicle.service_interval_days
    return max(by_km, by_date)


def maintenance_cost_forecast(
    store: Store, *, today: datetime.date | None = None, horizon_days: int = 180
) -> list[Row]:
    """Next-horizon workshop money per live vehicle, in three parts.

    - Recurring wear: the vehicle's own non-service completed-job
      cents per completed kilometre, applied to the kilometres
      its recent pace projects over the horizon.  Service money
      is excluded here so it is not counted twice.
    - Services: how many fall due by kilometre or calendar
      clock, priced at the median service the vehicle (or, failing
      that, the fleet) has actually paid for.
    - Open work: each reported-but-unfinished job priced at the
      median completed cost of its kind, with the pricing basis
      named; jobs nobody can price are counted, not hidden.

    ``confidence`` grades the evidence behind the recurring leg:
    five or more costed jobs is ``high``, two ``medium``, one
    ``low``, none ``none`` -- a forecast from no history is the
    open-work provision and nothing else, and says so.
    """
    if horizon_days <= 0:
        raise ValidationError(f"horizon_days {horizon_days} must be positive")
    as_of = validation.resolve_today(today)
    books = _ledgers(store)
    samples = _job_cost_samples(store)
    wear_cents: collections.Counter[int] = collections.Counter()
    for job in fleet.list_jobs(store, limit=10000):
        if job.status == "completed" and job.kind != "service" and job.cost_cents is not None:
            wear_cents[job.vehicle_id] += job.cost_cents
    rows: list[Row] = []
    for book in books.values():
        vehicle = book.vehicle
        if not vehicle.live:
            continue
        pace = _km_pace(store, vehicle.id, as_of)
        projected_km = round(pace * horizon_days, 1)
        wear_rate = _rate(wear_cents[vehicle.id], book.distance_km, digits=4)
        recurring = round((wear_rate or 0.0) * projected_km)
        services = _services_expected(vehicle, projected_km, as_of, horizon_days)
        service_price, service_basis = _typical_job_cost(samples, vehicle.id, "service")
        service_cents = round(services * (service_price or 0.0))
        open_cents = 0
        unpriced_open = 0
        bases: collections.Counter[str] = collections.Counter()
        for job in fleet.vehicle_jobs(store, vehicle.id):
            if not job.open:
                continue
            price, basis = _typical_job_cost(samples, vehicle.id, job.kind)
            bases[basis] += 1
            if price is None:
                unpriced_open += 1
            else:
                open_cents += round(price)
        total = recurring + service_cents + open_cents
        confidence = (
            "high"
            if book.costed_jobs >= 5
            else "medium"
            if book.costed_jobs >= 2
            else "low"
            if book.costed_jobs == 1
            else "none"
        )
        rows.append(
            {
                "vehicle_code": vehicle.code,
                "kind": vehicle.kind,
                "status": vehicle.status,
                "horizon_days": horizon_days,
                "projected_km": projected_km,
                "km_per_day": round(pace, 2),
                "wear_cents_per_km": wear_rate,
                "recurring_cents": recurring,
                "services_expected": services,
                "service_price_cents": service_price,
                "service_price_basis": service_basis if services else None,
                "service_cents": service_cents,
                "open_jobs": book.open_jobs,
                "critical_open_jobs": book.critical_open,
                "open_work_cents": open_cents,
                "unpriced_open_jobs": unpriced_open,
                "open_price_bases": dict(sorted(bases.items())),
                "forecast_cents": total,
                "forecast_cents_per_projected_km": _rate(total, projected_km),
                "costed_jobs_behind_forecast": book.costed_jobs,
                "confidence": confidence,
            }
        )
    return sorted(rows, key=lambda row: -int(str(row["forecast_cents"])))


def maintenance_forecast_by_kind(
    store: Store, *, today: datetime.date | None = None, horizon_days: int = 180
) -> list[Row]:
    """The per-vehicle forecast folded up to vehicle kind.

    Budget lines are argued by kind, not by number plate, so the
    three forecast legs and the confidence mix are summed here
    with each kind's share of the fleet forecast stated.
    """
    forecast = maintenance_cost_forecast(store, today=today, horizon_days=horizon_days)
    fleet_total = sum(int(str(row["forecast_cents"])) for row in forecast)
    grouped: dict[str, list[Row]] = collections.defaultdict(list)
    for row in forecast:
        grouped[str(row["kind"])].append(row)
    rows: list[Row] = []
    for kind, members in grouped.items():
        total = sum(int(str(row["forecast_cents"])) for row in members)
        rows.append(
            {
                "kind": kind,
                "vehicles": len(members),
                "projected_km": round(sum(float(str(row["projected_km"])) for row in members), 1),
                "recurring_cents": sum(int(str(row["recurring_cents"])) for row in members),
                "service_cents": sum(int(str(row["service_cents"])) for row in members),
                "open_work_cents": sum(int(str(row["open_work_cents"])) for row in members),
                "forecast_cents": total,
                "forecast_share_percent": _share(total, fleet_total),
                "services_expected": sum(int(str(row["services_expected"])) for row in members),
                "unpriced_open_jobs": sum(int(str(row["unpriced_open_jobs"])) for row in members),
                "confidence_mix": dict(
                    sorted(collections.Counter(str(row["confidence"]) for row in members).items())
                ),
            }
        )
    return sorted(rows, key=lambda row: -int(str(row["forecast_cents"])))


def driver_hours_utilisation(
    store: Store,
    *,
    today: datetime.date | None = None,
    window_days: int = 90,
    contracted_hours_per_week: float = 40.0,
    include_retired: bool = False,
) -> list[Row]:
    """Driving hours against contracted hours, per driver.

    Actual hours come from completed trips closing inside the
    window; planned hours from every non-cancelled trip starting
    inside it, at its booked hours-per-day over its booked
    window.  Utilisation divides actual hours by the contracted
    hours the window contains -- it measures how much of a
    driver's paid time the fleet actually used at the wheel,
    which is a rostering figure, not a judgement on the driver.
    Peak-week hours bucket each completed trip's hours into the
    ISO week it started, an approximation stated rather than
    hidden, and ``headroom_hours_per_day`` sets the busiest
    booked day against the fleet's daily cap.
    """
    if window_days <= 0:
        raise ValidationError(f"window_days {window_days} must be positive")
    if contracted_hours_per_week <= 0:
        raise ValidationError(
            f"contracted_hours_per_week {contracted_hours_per_week} must be positive"
        )
    as_of = validation.resolve_today(today)
    opens = as_of - datetime.timedelta(days=window_days - 1)
    contracted = contracted_hours_per_week * window_days / 7.0
    drivers = {
        driver.id: driver
        for driver in fleet.list_drivers(store, limit=10000)
        if include_retired or driver.live
    }
    actual: dict[int, float] = collections.defaultdict(float)
    planned: dict[int, float] = collections.defaultdict(float)
    distance: collections.Counter[int] = collections.Counter()
    completed: collections.Counter[int] = collections.Counter()
    busiest_day: dict[int, float] = collections.defaultdict(float)
    week_hours: dict[int, dict[tuple[int, int], float]] = collections.defaultdict(
        lambda: collections.defaultdict(float)
    )
    driving_days: dict[int, set[datetime.date]] = collections.defaultdict(set)
    for trip in fleet.list_trips(store, limit=10000):
        if trip.driver_id not in drivers:
            continue
        if trip.status != "cancelled" and opens <= trip.start_date <= as_of:
            planned[trip.driver_id] += trip.driving_hours_per_day * trip.window_days
            busiest_day[trip.driver_id] = max(
                busiest_day[trip.driver_id], trip.driving_hours_per_day
            )
        closed = trip.completed_date or trip.end_date
        if trip.status != "completed" or not opens <= closed <= as_of:
            continue
        hours = trip.actual_driving_hours or 0.0
        actual[trip.driver_id] += hours
        distance[trip.driver_id] += trip.distance_km or 0
        completed[trip.driver_id] += 1
        iso = trip.start_date.isocalendar()
        week_hours[trip.driver_id][(iso[0], iso[1])] += hours
        day = max(trip.start_date, opens)
        while day <= min(trip.end_date, as_of):
            driving_days[trip.driver_id].add(day)
            day += datetime.timedelta(days=1)
    fleet_hours = sum(actual.values())
    rows: list[Row] = []
    for driver_id, driver in drivers.items():
        hours = round(actual[driver_id], 2)
        rows.append(
            {
                "driver_code": driver.code,
                "licence_category": driver.licence_category,
                "status": driver.status,
                "window_days": window_days,
                "completed_trips": completed[driver_id],
                "actual_hours": hours,
                "planned_hours": round(planned[driver_id], 2),
                "plan_adherence_percent": _share(hours, planned[driver_id]),
                "contracted_hours": round(contracted, 2),
                "utilisation_percent": _share(hours, contracted),
                "fleet_hours_share_percent": _share(hours, fleet_hours),
                "distance_km": distance[driver_id],
                "km_per_hour": _rate(distance[driver_id], hours, digits=1),
                "hours_per_trip": _rate(hours, completed[driver_id]),
                "driving_days": len(driving_days[driver_id]),
                "hours_per_driving_day": _rate(hours, len(driving_days[driver_id])),
                "peak_week_hours": (
                    round(max(week_hours[driver_id].values()), 2) if week_hours[driver_id] else None
                ),
                "busiest_booked_day_hours": round(busiest_day[driver_id], 2),
                "headroom_hours_per_day": round(
                    declarations.FLEET_MAX_DRIVING_HOURS_PER_DAY - busiest_day[driver_id], 2
                ),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            -(row["utilisation_percent"] or 0.0),  # type: ignore[operator]
            str(row["driver_code"]),
        ),
    )


_COMPONENTS = (
    "age",
    "odometer",
    "cost_per_km",
    "workshop_burden",
    "inspection_failures",
    "service_overdue",
    "fuel_thirst",
)
_DEFAULT_WEIGHTS: dict[str, float] = {
    "age": 0.15,
    "odometer": 0.15,
    "cost_per_km": 0.25,
    "workshop_burden": 0.15,
    "inspection_failures": 0.10,
    "service_overdue": 0.10,
    "fuel_thirst": 0.10,
}


def _checked_weights(weights: typing.Mapping[str, float] | None) -> dict[str, float]:
    """Normalise caller weights over the known score components."""
    chosen = dict(_DEFAULT_WEIGHTS if weights is None else weights)
    unknown = sorted(set(chosen) - set(_COMPONENTS))
    if unknown:
        raise ValidationError(f"unknown replacement weight(s): {', '.join(unknown)}")
    if any(value < 0 for value in chosen.values()):
        raise ValidationError("replacement weights must not be negative")
    total = sum(chosen.values())
    if not total:
        raise ValidationError("replacement weights must sum above zero")
    return {name: chosen.get(name, 0.0) / total for name in _COMPONENTS}


def _saturate(value: float, ceiling: float) -> float:
    """Score a quantity 0..100, saturating at the stated ceiling."""
    if ceiling <= 0:
        return 0.0
    return round(100.0 * min(max(value, 0.0), ceiling) / ceiling, 1)


def _thirst_score(store: Store, book: _Ledger) -> tuple[float, float | None]:
    """Fuel-thirst component from full-tank segments where they exist.

    The median segment rate is set against the vehicle's expected
    consumption: at expectation scores zero, at double expectation
    scores a hundred.  Without segments the ledger's litres over
    distance stands in, and with neither the component is zero
    and the measured rate ``None`` -- unmeasured is not thirsty.
    """
    segments = fleet.consumption_segments(store, book.vehicle.id)
    measured = _median(float(str(segment["litres_per_100km"])) for segment in segments)
    if measured is None:
        measured = _rate(100.0 * book.fuel_litres, book.distance_km)
    if measured is None:
        return 0.0, None
    excess = measured / book.vehicle.expected_litres_per_100km - 1.0
    return _saturate(excess, 1.0), measured


def replacement_scoring(
    store: Store,
    *,
    today: datetime.date | None = None,
    weights: typing.Mapping[str, float] | None = None,
) -> list[Row]:
    """Rank live vehicles for replacement, worst first, with reasons.

    Seven components each score 0..100 against a stated ceiling --
    fifteen years, 300,000 km, twice the fleet-median cost per
    kilometre, and so on -- then combine under the caller's
    weights (normalised, so any scale works).  Bands: 65 and
    above ``replace_soon``, 40 and above ``watch``, below that
    ``keep``.  ``annual_saving_cents`` prices the argument: the
    vehicle's annualised distance at its own rate minus the same
    distance at its kind's median rate, floored at zero, so a
    cheap old vehicle shows no invented saving.  Reasons name
    every component scoring sixty or more, in plain figures.
    """
    as_of = validation.resolve_today(today)
    applied = _checked_weights(weights)
    books = _ledgers(store)
    live = [book for book in books.values() if book.vehicle.live]
    fleet_median_rate = _median(rate for book in live if (rate := book.cents_per_km) is not None)
    kind_median: dict[str, float | None] = {}
    for kind in declarations.FLEET_VEHICLE_KINDS:
        kind_median[kind] = _median(
            rate
            for book in live
            if book.vehicle.kind == kind and (rate := book.cents_per_km) is not None
        )
    inspections: dict[int, list[fleet.FleetInspection]] = collections.defaultdict(list)
    for inspection in fleet.list_inspections(store, limit=10000):
        inspections[inspection.vehicle_id].append(inspection)
    rows: list[Row] = []
    for book in live:
        vehicle = book.vehicle
        age_years = max(as_of.year - vehicle.manufacture_year, 0)
        rate = book.cents_per_km
        cost_ratio = rate / fleet_median_rate if rate is not None and fleet_median_rate else None
        own_inspections = inspections.get(vehicle.id, [])
        fails = sum(not item.passed for item in own_inspections)
        fail_share = 100.0 * fails / len(own_inspections) if own_inspections else 0.0
        overdue_km = max(-vehicle.km_to_service, 0)
        overdue_days = 0
        if vehicle.next_service_due_date is not None:
            overdue_days = max((as_of - vehicle.next_service_due_date).days, 0)
        thirst, measured_rate = _thirst_score(store, book)
        components = {
            "age": _saturate(age_years, 15),
            "odometer": _saturate(vehicle.odometer_km, 300000),
            "cost_per_km": (_saturate(cost_ratio - 1.0, 1.0) if cost_ratio else 0.0),
            "workshop_burden": _saturate(
                book.open_jobs
                + 2 * book.critical_open
                + (5 if vehicle.status == "maintenance" else 0),
                10,
            ),
            "inspection_failures": round(fail_share, 1),
            "service_overdue": max(_saturate(overdue_km, 5000), _saturate(overdue_days, 180)),
            "fuel_thirst": thirst,
        }
        score = round(sum(components[name] * applied[name] for name in _COMPONENTS), 1)
        annual_km = round(_km_pace(store, vehicle.id, as_of) * 365.0)
        benchmark = kind_median.get(vehicle.kind) or fleet_median_rate
        saving = 0
        if rate is not None and benchmark is not None and rate > benchmark:
            saving = round(annual_km * (rate - benchmark))
        reasons: list[str] = []
        if components["age"] >= 60:
            reasons.append(f"{age_years} years old")
        if components["odometer"] >= 60:
            reasons.append(f"{vehicle.odometer_km} km on the odometer")
        if components["cost_per_km"] >= 60 and cost_ratio is not None:
            reasons.append(f"cost per km {cost_ratio:.2f}x the fleet median")
        if components["workshop_burden"] >= 60:
            reasons.append(f"{book.open_jobs} open job(s), {book.critical_open} critical")
        if components["inspection_failures"] >= 60:
            reasons.append(f"{fails} of {len(own_inspections)} inspections failed")
        if components["service_overdue"] >= 60:
            reasons.append(f"service overdue by {overdue_km} km / {overdue_days} days")
        if components["fuel_thirst"] >= 60 and measured_rate is not None:
            reasons.append(
                f"burns {measured_rate} L/100km against "
                f"{vehicle.expected_litres_per_100km} expected"
            )
        rows.append(
            {
                "status": vehicle.status,
                "vehicle_code": vehicle.code,
                "age_years": age_years,
                "kind": vehicle.kind,
                "odometer_km": vehicle.odometer_km,
                "cents_per_km": rate,
                "kind_median_cents_per_km": benchmark,
                "annualised_km": annual_km,
                "annual_saving_cents": saving,
                "components": components,
                "weights": {name: round(applied[name], 4) for name in _COMPONENTS},
                "score": score,
                "band": ("replace_soon" if score >= 65 else "watch" if score >= 40 else "keep"),
                "reasons": reasons,
            }
        )
    ranked = sorted(rows, key=lambda row: (-float(str(row["score"])), str(row["vehicle_code"])))
    for position, row in enumerate(ranked, start=1):
        row["rank"] = position
    return ranked


def trip_unit_economics(store: Store) -> list[Row]:
    """Cost per passenger-kilometre and tonne-kilometre, by purpose.

    Each completed trip is charged at its own vehicle's recorded
    cents-per-kilometre, so a collecting trip in the dearest
    pickup costs what that pickup costs.  Trips whose vehicle has
    no rate (no other distance to price it from) are counted as
    unpriced rather than silently charged at a fleet average.
    Occupancy and payload use are distance-weighted, matching
    the money they explain.
    """
    books = _ledgers(store)
    grouped: dict[str, list[fleet.FleetTrip]] = collections.defaultdict(list)
    for trip in fleet.list_trips(store, limit=10000):
        if trip.status == "completed" and trip.distance_km:
            grouped[trip.purpose_kind].append(trip)
    rows: list[Row] = []
    for purpose, trips in grouped.items():
        distance = sum(trip.distance_km or 0 for trip in trips)
        passenger_km = sum(trip.passengers * (trip.distance_km or 0) for trip in trips)
        tonne_km = sum(trip.load_kg * (trip.distance_km or 0) / 1000.0 for trip in trips)
        charged = 0.0
        unpriced = 0
        seat_km = 0.0
        capacity_tonne_km = 0.0
        for trip in trips:
            book = books.get(trip.vehicle_id)
            rate = book.cents_per_km if book is not None else None
            if rate is None:
                unpriced += 1
            else:
                charged += rate * (trip.distance_km or 0)
            if book is not None:
                seat_km += book.vehicle.passenger_seats * (trip.distance_km or 0)
                capacity_tonne_km += book.vehicle.payload_kg * (trip.distance_km or 0) / 1000.0
        rows.append(
            {
                "purpose_kind": purpose,
                "completed_trips": len(trips),
                "distance_km": distance,
                "passenger_km": passenger_km,
                "tonne_km": round(tonne_km, 2),
                "charged_cents": round(charged),
                "unpriced_trips": unpriced,
                "cents_per_km": _rate(charged, distance),
                "cents_per_passenger_km": _rate(charged, passenger_km),
                "cents_per_tonne_km": _rate(charged, tonne_km),
                "seat_occupancy_percent": _share(passenger_km, seat_km),
                "payload_use_percent": _share(tonne_km, capacity_tonne_km),
                "mean_passengers": _rate(passenger_km, distance),
                "mean_load_kg": _rate(1000.0 * tonne_km, distance, digits=1),
            }
        )
    return sorted(rows, key=lambda row: -int(str(row["distance_km"])))


def economics_overview(
    store: Store, *, today: datetime.date | None = None, horizon_days: int = 180
) -> Row:
    """The fleet's money on one page: totals, extremes, concentration.

    Driver concentration is the Herfindahl index of completed
    driving-hour shares over the last ninety days -- near zero
    when hours are spread, approaching 10000 when one driver is
    the fleet -- because that risk is invisible in a mean.
    """
    as_of = validation.resolve_today(today)
    books = _ledgers(store)
    kinds = kind_cost_per_km(store)
    priced_kinds = [row for row in kinds if row["total_cents_per_km"] is not None]
    forecast = maintenance_cost_forecast(store, today=as_of, horizon_days=horizon_days)
    ranking = replacement_scoring(store, today=as_of)
    utilisation = driver_hours_utilisation(store, today=as_of)
    shares = [
        float(str(row["fleet_hours_share_percent"]))
        for row in utilisation
        if row["fleet_hours_share_percent"] is not None
    ]
    distance = sum(book.distance_km for book in books.values())
    cents = sum(book.total_cents for book in books.values())
    return {
        "as_of": as_of.isoformat(),
        "live_vehicles": sum(book.vehicle.live for book in books.values()),
        "completed_distance_km": distance,
        "recorded_cents": cents,
        "fleet_cents_per_km": _rate(cents, distance),
        "dearest_kind": priced_kinds[0]["kind"] if priced_kinds else None,
        "cheapest_kind": priced_kinds[-1]["kind"] if priced_kinds else None,
        "forecast_horizon_days": horizon_days,
        "forecast_cents": sum(int(str(row["forecast_cents"])) for row in forecast),
        "unpriced_open_jobs": sum(int(str(row["unpriced_open_jobs"])) for row in forecast),
        "replace_soon": [row["vehicle_code"] for row in ranking if row["band"] == "replace_soon"],
        "top_replacement_candidate": (ranking[0]["vehicle_code"] if ranking else None),
        "driver_hours_hhi": round(sum(share * share for share in shares)),
        "busiest_driver": (utilisation[0]["driver_code"] if utilisation else None),
        "open_jobs": sum(book.open_jobs for book in books.values()),
        "critical_open_jobs": sum(book.critical_open for book in books.values()),
    }


__all__ = [
    "driver_hours_utilisation",
    "economics_overview",
    "fuel_price_sensitivity",
    "kind_cost_per_km",
    "maintenance_cost_forecast",
    "maintenance_forecast_by_kind",
    "replacement_scoring",
    "trip_unit_economics",
]
