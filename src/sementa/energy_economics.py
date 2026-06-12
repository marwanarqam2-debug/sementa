"""Energy economics: pricing the plant that keeps the vault cold.

``energy`` records capacities, fuel litres, test loads, outages,
load readings, and battery clocks, and no money; ``energy_analysis``
reads resilience shape.  Every price here arrives in a
:class:`PowerTariff` the caller states, so each figure traces to a
recorded litre, kilowatt, minute, or day on one side and a tariff
line on the other.  Sources and zones are mappings keyed by code
and zone; outage exposure is also cut by cause; the replacement
reserve is a funding ladder of ``(years_ahead, cumulative_cents)``.

Test energy is load x duration, and fuel cost per test kWh divides
all recorded fuel use by it, named for tests so the attribution is
never mistaken for nameplate efficiency.  Open outages measure to
midnight starting ``today``.  Unserved energy uses mean load
readings where they exist, else rated capacity x the tariff load
factor, with the basis named.  Retired plant keeps history in
per-source ledgers and leaves forward-looking ones.
"""

import collections
import datetime
import math
import typing

from sementa import declarations, energy, validation
from sementa.errors import ValidationError
from sementa.store import Store

_LIMIT = 10000

Ledger = dict[str, object]
LadderRung = tuple[int, int]


class PowerTariff(typing.NamedTuple):
    """Caller-stated prices for unpriced plant; see field names."""

    diesel_cents_per_litre: int = 165
    petrol_cents_per_litre: int = 180
    lpg_cents_per_litre: int = 95
    grid_cents_per_kwh: int = 28
    solar_cents_per_kwh: int = 6
    ups_cents_per_kwh: int = 34
    generator_litres_per_kwh: float = 0.32
    outage_cents_per_kwh_unserved: int = 450
    test_visit_cents: int = 8500
    failed_test_followup_cents: int = 22000
    battery_replacement_cents: int = 145000
    generator_replacement_cents_per_kw: int = 95000
    grid_replacement_cents_per_kw: int = 42000
    ups_replacement_cents_per_kw: int = 68000
    solar_replacement_cents_per_kw: int = 78000
    generator_life_years: int = 15
    grid_life_years: int = 25
    ups_life_years: int = 10
    solar_life_years: int = 20
    overdue_test_cents_per_day: int = 1200
    assumed_load_factor: float = 0.6


def _tariff(tariff: PowerTariff | None) -> PowerTariff:
    """The stated tariff, refused where a price runs backwards."""
    chosen = tariff if tariff is not None else PowerTariff()
    for field in PowerTariff._fields:
        value = getattr(chosen, field)
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise ValidationError(f"{field} must be a number: {value!r}")
        if field.endswith("_life_years"):
            if value <= 0:
                raise ValidationError(f"{field} must be positive: {value!r}")
        elif field == "assumed_load_factor":
            if not 0.0 < float(value) <= 1.0:
                raise ValidationError(f"assumed_load_factor must lie in (0, 1]: {value!r}")
        elif value < 0:
            raise ValidationError(f"{field} must not be negative: {value!r}")
    return chosen


def _fuel_price(tariff: PowerTariff, fuel_type: str) -> int:
    """Cents per litre for one fuel type; none burns for free."""
    return {
        "diesel": tariff.diesel_cents_per_litre,
        "petrol": tariff.petrol_cents_per_litre,
        "lpg": tariff.lpg_cents_per_litre,
    }.get(fuel_type, 0)


def _kind_kwh_price(tariff: PowerTariff, kind: str) -> float:
    """Delivered-energy price for a non-generator kind, cents."""
    return float(
        {
            "grid": tariff.grid_cents_per_kwh,
            "solar": tariff.solar_cents_per_kwh,
            "ups": tariff.ups_cents_per_kwh,
        }.get(kind, 0)
    )


def _replacement_rate(tariff: PowerTariff, kind: str) -> int:
    """Replacement cents per rated kilowatt for one kind."""
    return {
        "generator": tariff.generator_replacement_cents_per_kw,
        "grid": tariff.grid_replacement_cents_per_kw,
        "ups": tariff.ups_replacement_cents_per_kw,
        "solar": tariff.solar_replacement_cents_per_kw,
    }.get(kind, 0)


def _life_years(tariff: PowerTariff, kind: str) -> int:
    """Service life in years for one kind, from the tariff."""
    return {
        "generator": tariff.generator_life_years,
        "grid": tariff.grid_life_years,
        "ups": tariff.ups_life_years,
        "solar": tariff.solar_life_years,
    }.get(kind, 1)


def _cents(quantity: float, unit_cents: float) -> int:
    """A quantity priced into whole cents, halves away from zero."""
    return math.floor(quantity * unit_cents + 0.5)


def _rate(numerator: float, denominator: float) -> float | None:
    """A ratio at two places, None where the base is absent."""
    if denominator <= 0:
        return None
    return round(numerator / denominator, 2)


class _Fold(typing.NamedTuple):
    """One source's events folded into the quantities priced."""

    delivered_litres: float
    burned_litres: float
    deliveries: int
    burns: int
    tests: int
    failed_tests: int
    test_kwh: float
    test_minutes: int
    readings: list[float]
    battery_replacements: int
    first_event_date: datetime.date | None
    last_event_date: datetime.date | None

    @property
    def mean_load_kw(self) -> float | None:
        """Mean recorded demand, None where nothing was read."""
        if not self.readings:
            return None
        return round(sum(self.readings) / len(self.readings), 2)

    @property
    def peak_load_kw(self) -> float | None:
        """Highest recorded demand, the capacity question."""
        return max(self.readings) if self.readings else None


def _fold(events: list[energy.EnergyEvent]) -> _Fold:
    """Fold one source's event list into priced quantities."""
    delivered = burned = test_kwh = 0.0
    deliveries = burns = tests = failed = minutes = batteries = 0
    readings: list[float] = []
    for event in events:
        if event.kind == "fuel_delivery":
            delivered += event.quantity_litres
            deliveries += 1
        elif event.kind == "fuel_use":
            burned += event.quantity_litres
            burns += 1
        elif event.kind == "generator_test":
            tests += 1
            minutes += event.duration_minutes
            test_kwh += event.load_kw * event.duration_minutes / 60.0
            failed += 1 if event.result == "fail" else 0
        elif event.kind == "load_reading":
            readings.append(event.load_kw)
        elif event.kind == "battery_replacement":
            batteries += 1
    dates = [event.event_date for event in events]
    return _Fold(
        delivered_litres=round(delivered, 3),
        burned_litres=round(burned, 3),
        deliveries=deliveries,
        burns=burns,
        tests=tests,
        failed_tests=failed,
        test_kwh=round(test_kwh, 2),
        test_minutes=minutes,
        readings=readings,
        battery_replacements=batteries,
        first_event_date=min(dates) if dates else None,
        last_event_date=max(dates) if dates else None,
    )


class _Plant(typing.NamedTuple):
    """Sources with their folds and outages, loaded once."""

    sources: list[energy.EnergySource]
    folds: dict[int, _Fold]
    outages: dict[int, list[energy.EnergyEvent]]


def _load_plant(store: Store) -> _Plant:
    """One pass over sources and events, grouped by source."""
    grouped: dict[int, list[energy.EnergyEvent]] = collections.defaultdict(list)
    for event in energy.list_events(store, limit=_LIMIT):
        grouped[event.source_id].append(event)
    sources = energy.list_sources(store, limit=_LIMIT)
    return _Plant(
        sources=sources,
        folds={source.id: _fold(grouped.get(source.id, [])) for source in sources},
        outages={
            source.id: [event for event in grouped.get(source.id, []) if event.kind == "outage"]
            for source in sources
        },
    )


def _generator_kwh_cents(
    source: energy.EnergySource, fold: _Fold, tariff: PowerTariff
) -> tuple[float | None, str]:
    """Generator energy price and basis: recorded fuel over test
    energy, else the assumed burn, else None for a never-run machine.
    """
    price = _fuel_price(tariff, source.fuel_type)
    if fold.test_kwh > 0 and fold.burned_litres > 0:
        return round(fold.burned_litres * price / fold.test_kwh, 2), "recorded_fuel_over_tests"
    if fold.tests > 0 or fold.burned_litres > 0:
        return round(tariff.generator_litres_per_kwh * price, 2), "assumed_burn_rate"
    return None, "never_run"


def source_energy_costs(store: Store, tariff: PowerTariff | None = None) -> dict[str, Ledger]:
    """Fuel and energy cost by source, mean/peak demand against rated
    capacity.  Daily figures sustain the mean reading for 24 hours,
    named implied, not metered.
    """
    source_tariff = _tariff(tariff)
    source_plant = _load_plant(store)
    source_ledger: dict[str, Ledger] = {}
    for source in source_plant.sources:
        fold = source_plant.folds[source.id]
        litre_price = _fuel_price(source_tariff, source.fuel_type)
        if source.kind == "generator":
            kwh_cents, basis = _generator_kwh_cents(source, fold, source_tariff)
        else:
            kwh_cents, basis = _kind_kwh_price(source_tariff, source.kind), "tariff_kwh_line"
        mean_load = fold.mean_load_kw
        implied_daily_kwh = round(mean_load * 24.0, 2) if mean_load is not None else None
        source_ledger[source.code] = {
            "source_id": source.id,
            "kind": source.kind,
            "served_zone": source.served_zone,
            "status": source.status,
            "rated_capacity_kw": source.rated_capacity_kw,
            "fuel_type": source.fuel_type,
            "fuel_cents_per_litre": litre_price if source.kind == "generator" else None,
            "delivered_litres": fold.delivered_litres,
            "delivered_fuel_cents": _cents(fold.delivered_litres, litre_price),
            "burned_litres": fold.burned_litres,
            "burned_fuel_cents": _cents(fold.burned_litres, litre_price),
            "generator_tests": fold.tests,
            "failed_tests": fold.failed_tests,
            "test_kwh": fold.test_kwh,
            "litres_per_test_kwh": _rate(fold.burned_litres, fold.test_kwh),
            "fuel_cents_per_test_kwh": (
                _rate(fold.burned_litres * litre_price, fold.test_kwh)
                if source.kind == "generator"
                else None
            ),
            "energy_cents_per_kwh": kwh_cents,
            "energy_price_basis": basis,
            "load_readings": len(fold.readings),
            "mean_load_kw": mean_load,
            "peak_load_kw": fold.peak_load_kw,
            "mean_utilisation_percent": validation.percent(
                mean_load or 0.0, source.rated_capacity_kw
            )
            if mean_load is not None
            else None,
            "peak_utilisation_percent": validation.percent(
                fold.peak_load_kw or 0.0, source.rated_capacity_kw
            )
            if fold.peak_load_kw is not None
            else None,
            "overloaded_readings": sum(
                1 for load in fold.readings if load > source.rated_capacity_kw
            ),
            "implied_daily_kwh": implied_daily_kwh,
            "implied_daily_cents": (
                _cents(implied_daily_kwh, kwh_cents)
                if implied_daily_kwh is not None and kwh_cents is not None
                else None
            ),
        }
    return source_ledger


def fuel_cost_by_type(store: Store, tariff: PowerTariff | None = None) -> dict[str, Ledger]:
    """Fuel pooled by type: delivered/burned cents, cost per test kWh,
    tank value, and cost to fill.  Every fuel type named, even zero.
    """
    fuel_tariff = _tariff(tariff)
    fuel_plant = _load_plant(store)
    fuel_ledger: dict[str, Ledger] = {}
    for fuel_type in declarations.ENERGY_FUEL_TYPES:
        generators = [
            source
            for source in fuel_plant.sources
            if source.kind == "generator" and source.fuel_type == fuel_type
        ]
        folds = [fuel_plant.folds[source.id] for source in generators]
        burned = round(sum(fold.burned_litres for fold in folds), 3)
        delivered = round(sum(fold.delivered_litres for fold in folds), 3)
        test_kwh = round(sum(fold.test_kwh for fold in folds), 2)
        litre_price = _fuel_price(fuel_tariff, fuel_type)
        in_tanks = round(sum(source.fuel_level_litres for source in generators), 3)
        headroom = round(sum(source.fuel_headroom_litres for source in generators), 3)
        fuel_ledger[fuel_type] = {
            "generators": len(generators),
            "generator_codes": [source.code for source in generators],
            "rated_capacity_kw": round(sum(source.rated_capacity_kw for source in generators), 2),
            "cents_per_litre": litre_price,
            "delivered_litres": delivered,
            "delivered_cents": _cents(delivered, litre_price),
            "burned_litres": burned,
            "burned_cents": _cents(burned, litre_price),
            "test_kwh": test_kwh,
            "litres_per_test_kwh": _rate(burned, test_kwh),
            "cents_per_test_kwh": _rate(burned * litre_price, test_kwh),
            "litres_in_tanks": in_tanks,
            "tank_value_cents": _cents(in_tanks, litre_price),
            "headroom_litres": headroom,
            "cost_to_fill_cents": _cents(headroom, litre_price),
            "low_fuel_generators": sum(1 for source in generators if source.fuel_low),
        }
    return fuel_ledger


def _moment(day: datetime.date, clock: str) -> datetime.datetime:
    """A recorded date and HH:MM clock as one moment."""
    hour, _, minute = clock.partition(":")
    return datetime.datetime.combine(day, datetime.time(int(hour or 0), int(minute or 0)))


def _outage_hours(event: energy.EnergyEvent, as_of: datetime.date) -> tuple[float, bool]:
    """Closed: loss to restoration on date and clock together.  Open:
    to midnight starting ``as_of``, never below zero.
    """
    started = _moment(event.event_date, event.event_time)
    if event.status == "closed" and event.restored_date is not None:
        ended = _moment(event.restored_date, event.restored_time)
        return round(max(0.0, (ended - started).total_seconds() / 3600.0), 2), False
    horizon = datetime.datetime.combine(as_of, datetime.time.min)
    return round(max(0.0, (horizon - started).total_seconds() / 3600.0), 2), True


def _unserved_basis(
    source: energy.EnergySource, fold: _Fold, tariff: PowerTariff
) -> tuple[float, str]:
    """Kilowatts assumed lost in an outage, and on what basis."""
    if fold.mean_load_kw is not None:
        return fold.mean_load_kw, "mean_load_reading"
    return (
        round(source.rated_capacity_kw * tariff.assumed_load_factor, 2),
        "assumed_load_factor",
    )


def outage_cost_exposure(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, Ledger]:
    """Unserved kWh priced at the tariff's lost-load value, by zone
    with causes itemised and open exposure counted apart.  Every
    declared zone stands, even at zero.
    """
    outage_tariff = _tariff(tariff)
    outage_day = validation.resolve_today(today)
    outage_plant = _load_plant(store)
    outage_ledger: dict[str, Ledger] = {}
    for zone in declarations.ENERGY_SERVED_ZONES:
        zone_sources = [row for row in outage_plant.sources if row.served_zone == zone]
        causes: dict[str, Ledger] = {}
        outage_count = open_count = 0
        total_hours = open_hours = unserved_kwh = 0.0
        exposure_cents = open_exposure_cents = 0
        longest_hours = 0.0
        longest_code: str | None = None
        bases: set[str] = set()
        for source in zone_sources:
            kilowatts, basis = _unserved_basis(source, outage_plant.folds[source.id], outage_tariff)
            for event in outage_plant.outages[source.id]:
                hours, still_open = _outage_hours(event, outage_day)
                lost_kwh = round(hours * kilowatts, 2)
                cost = _cents(lost_kwh, outage_tariff.outage_cents_per_kwh_unserved)
                outage_count += 1
                total_hours += hours
                unserved_kwh += lost_kwh
                exposure_cents += cost
                bases.add(basis)
                if still_open:
                    open_count += 1
                    open_hours += hours
                    open_exposure_cents += cost
                if hours > longest_hours:
                    longest_hours = hours
                    longest_code = event.code
                cause_name = event.cause or "unstated_open"
                cause = causes.setdefault(
                    cause_name,
                    {
                        "outages": 0,
                        "hours": 0.0,
                        "unserved_kwh": 0.0,
                        "exposure_cents": 0,
                    },
                )
                cause["outages"] = int(str(cause["outages"])) + 1
                cause["hours"] = round(float(str(cause["hours"])) + hours, 2)
                cause["unserved_kwh"] = round(float(str(cause["unserved_kwh"])) + lost_kwh, 2)
                cause["exposure_cents"] = int(str(cause["exposure_cents"])) + cost
        outage_ledger[zone] = {
            "sources": len(zone_sources),
            "rated_capacity_kw": round(sum(row.rated_capacity_kw for row in zone_sources), 2),
            "outages": outage_count,
            "open_outages": open_count,
            "outage_hours": round(total_hours, 2),
            "open_outage_hours": round(open_hours, 2),
            "mean_restoration_hours": _rate(total_hours - open_hours, outage_count - open_count),
            "unserved_kwh": round(unserved_kwh, 2),
            "exposure_cents": exposure_cents,
            "open_exposure_cents": open_exposure_cents,
            "exposure_cents_per_rated_kw": _rate(
                exposure_cents, sum(row.rated_capacity_kw for row in zone_sources)
            ),
            "longest_outage_code": longest_code,
            "longest_outage_hours": longest_hours,
            "unserved_bases": sorted(bases),
            "by_cause": causes,
        }
    return outage_ledger


def maintenance_spend_vs_capacity(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, Ledger]:
    """Imputed spend (test visits, failed-test follow-ups, battery
    replacements) per rated kW and as shares beside capacity share;
    overdue-test liability and offline maintenance kW named.
    """
    maintenance_tariff = _tariff(tariff)
    maintenance_day = validation.resolve_today(today)
    maintenance_plant = _load_plant(store)
    live = [row for row in maintenance_plant.sources if row.live]
    live_capacity = sum(row.rated_capacity_kw for row in live)
    spends: dict[int, int] = {}
    for source in maintenance_plant.sources:
        fold = maintenance_plant.folds[source.id]
        spends[source.id] = (
            fold.tests * maintenance_tariff.test_visit_cents
            + fold.failed_tests * maintenance_tariff.failed_test_followup_cents
            + fold.battery_replacements * maintenance_tariff.battery_replacement_cents
        )
    total_spend = sum(spends[row.id] for row in live)
    maintenance_ledger: dict[str, Ledger] = {}
    for source in maintenance_plant.sources:
        fold = maintenance_plant.folds[source.id]
        overdue = energy.test_overdue_days(source, maintenance_day)
        overdue_days = max(0, overdue) if overdue is not None else 0
        battery_days = energy.battery_due_days(source, maintenance_day)
        maintenance_ledger[source.code] = {
            "kind": source.kind,
            "served_zone": source.served_zone,
            "status": source.status,
            "rated_capacity_kw": source.rated_capacity_kw,
            "capacity_share_percent": (
                validation.percent(source.rated_capacity_kw, live_capacity) if source.live else None
            ),
            "generator_tests": fold.tests,
            "failed_tests": fold.failed_tests,
            "test_visit_cents": fold.tests * maintenance_tariff.test_visit_cents,
            "failed_followup_cents": fold.failed_tests
            * maintenance_tariff.failed_test_followup_cents,
            "battery_replacements": fold.battery_replacements,
            "battery_spend_cents": fold.battery_replacements
            * maintenance_tariff.battery_replacement_cents,
            "maintenance_spend_cents": spends[source.id],
            "spend_share_percent": (
                validation.percent(spends[source.id], total_spend) if source.live else None
            ),
            "spend_cents_per_rated_kw": _rate(spends[source.id], source.rated_capacity_kw),
            "test_overdue_days": overdue_days if source.kind == "generator" else None,
            "deferred_test_liability_cents": overdue_days
            * maintenance_tariff.overdue_test_cents_per_day
            if source.kind == "generator"
            else 0,
            "battery_due_in_days": battery_days,
            "offline_kw": source.rated_capacity_kw if source.status == "maintenance" else 0.0,
        }
    return maintenance_ledger


def fuel_inventory_economics(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, Ledger]:
    """Tank value and refill cost by generator; burn pace from first
    fuel event to today gives days of cover, ``None`` if unburned.
    """
    tank_tariff = _tariff(tariff)
    tank_day = validation.resolve_today(today)
    tank_plant = _load_plant(store)
    tank_ledger: dict[str, Ledger] = {}
    for source in tank_plant.sources:
        if source.kind != "generator":
            continue
        fold = tank_plant.folds[source.id]
        litre_price = _fuel_price(tank_tariff, source.fuel_type)
        span_days = (
            max(1, (tank_day - fold.first_event_date).days + 1)
            if fold.first_event_date is not None
            else None
        )
        litres_per_day = (
            round(fold.burned_litres / span_days, 3)
            if span_days is not None and fold.burned_litres > 0
            else None
        )
        tank_ledger[source.code] = {
            "served_zone": source.served_zone,
            "status": source.status,
            "fuel_type": source.fuel_type,
            "cents_per_litre": litre_price,
            "tank_capacity_litres": source.fuel_capacity_litres,
            "level_litres": source.fuel_level_litres,
            "level_percent": source.fuel_percent,
            "fuel_low": source.fuel_low,
            "inventory_value_cents": _cents(source.fuel_level_litres, litre_price),
            "headroom_litres": source.fuel_headroom_litres,
            "refill_to_full_cents": _cents(source.fuel_headroom_litres, litre_price),
            "burned_litres": fold.burned_litres,
            "burn_span_days": span_days,
            "burn_litres_per_day": litres_per_day,
            "days_of_cover": (
                round(source.fuel_level_litres / litres_per_day, 1) if litres_per_day else None
            ),
            "cover_value_cents_per_day": (
                _cents(litres_per_day, litre_price) if litres_per_day else None
            ),
        }
    return tank_ledger


def replacement_reserve(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
    horizon_years: int = 5,
) -> dict[str, Ledger]:
    """Live sources: replacement at per-kW rate spread straight-line
    over service life, as annual provision and funding ladder.  UPS
    batteries provision on their own installed-to-due clock.
    """
    if isinstance(horizon_years, bool) or horizon_years <= 0:
        raise ValidationError(f"horizon_years must be a positive integer: {horizon_years!r}")
    reserve_tariff = _tariff(tariff)
    reserve_day = validation.resolve_today(today)
    reserve_plant = _load_plant(store)
    reserve_ledger: dict[str, Ledger] = {}
    for source in reserve_plant.sources:
        if source.retired:
            continue
        replacement = _cents(
            source.rated_capacity_kw, _replacement_rate(reserve_tariff, source.kind)
        )
        life = _life_years(reserve_tariff, source.kind)
        annual = _cents(1.0, replacement / life)
        ladder: tuple[LadderRung, ...] = tuple(
            (year, annual * year) for year in range(1, horizon_years + 1)
        )
        battery: Ledger | None = None
        if source.kind == "ups" and source.battery_installed_date and source.battery_due_date:
            life_days = (source.battery_due_date - source.battery_installed_date).days
            elapsed = (reserve_day - source.battery_installed_date).days
            fraction = min(1.0, max(0.0, elapsed / life_days)) if life_days > 0 else 1.0
            accrued = _cents(1.0, reserve_tariff.battery_replacement_cents * fraction)
            remaining = reserve_tariff.battery_replacement_cents - accrued
            days_left = (source.battery_due_date - reserve_day).days
            battery = {
                "installed_date": source.battery_installed_date.isoformat(),
                "due_date": source.battery_due_date.isoformat(),
                "life_days": life_days,
                "elapsed_days": elapsed,
                "days_to_due": days_left,
                "life_elapsed_percent": validation.percent(elapsed, life_days),
                "battery_price_cents": reserve_tariff.battery_replacement_cents,
                "accrued_cents": accrued,
                "remaining_cents": remaining,
                "daily_accrual_to_fund_cents": (
                    round(remaining / days_left, 2) if days_left > 0 else float(remaining)
                ),
                "overdue": days_left < 0,
            }
        reserve_ledger[source.code] = {
            "kind": source.kind,
            "served_zone": source.served_zone,
            "status": source.status,
            "rated_capacity_kw": source.rated_capacity_kw,
            "replacement_cents_per_kw": _replacement_rate(reserve_tariff, source.kind),
            "replacement_cents": replacement,
            "service_life_years": life,
            "annual_provision_cents": annual,
            "monthly_provision_cents": _cents(1.0, annual / 12.0),
            "provision_cents_per_kw_year": _rate(annual, source.rated_capacity_kw),
            "funding_ladder": ladder,
            "battery": battery,
        }
    return dict(
        sorted(
            reserve_ledger.items(),
            key=lambda item: -int(str(item[1]["annual_provision_cents"])),
        )
    )


def zone_capacity_economics(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, Ledger]:
    """Firm capacity (live capacity minus largest source), running
    cost at mean recorded load, provision, and outage exposure, by
    zone.  Every declared zone stands.
    """
    zone_tariff = _tariff(tariff)
    zone_day = validation.resolve_today(today)
    zone_plant = _load_plant(store)
    costs = source_energy_costs(store, zone_tariff)
    outages = outage_cost_exposure(store, zone_tariff, today=zone_day)
    zone_ledger: dict[str, Ledger] = {}
    for zone in declarations.ENERGY_SERVED_ZONES:
        live = [row for row in zone_plant.sources if row.served_zone == zone and row.live]
        by_kind: dict[str, float] = dict.fromkeys(declarations.ENERGY_SOURCE_KINDS, 0.0)
        for source in live:
            by_kind[source.kind] = round(by_kind[source.kind] + source.rated_capacity_kw, 2)
        capacity = round(sum(row.rated_capacity_kw for row in live), 2)
        largest = max(live, key=lambda row: row.rated_capacity_kw, default=None)
        daily = [
            int(str(costs[row.code]["implied_daily_cents"]))
            for row in live
            if costs[row.code]["implied_daily_cents"] is not None
        ]
        zone_ledger[zone] = {
            "live_sources": len(live),
            "live_capacity_kw": capacity,
            "capacity_by_kind_kw": by_kind,
            "largest_source_code": largest.code if largest else None,
            "largest_source_kw": largest.rated_capacity_kw if largest else 0.0,
            "firm_capacity_kw": round(
                capacity - (largest.rated_capacity_kw if largest else 0.0), 2
            ),
            "single_point_of_failure": len(live) == 1,
            "maintenance_offline_kw": round(
                sum(row.rated_capacity_kw for row in live if row.status == "maintenance"),
                2,
            ),
            "sources_with_load_readings": len(daily),
            "implied_daily_cents": sum(daily) if daily else None,
            "annual_provision_cents": sum(
                _cents(
                    row.rated_capacity_kw,
                    _replacement_rate(zone_tariff, row.kind) / _life_years(zone_tariff, row.kind),
                )
                for row in live
            ),
            "outage_exposure_cents": outages[zone]["exposure_cents"],
            "open_outage_exposure_cents": outages[zone]["open_exposure_cents"],
        }
    return zone_ledger


def power_economics_summary(
    store: Store,
    tariff: PowerTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> Ledger:
    """Nested statement joining the ledgers above: fuel, test energy,
    outage exposure, maintenance, tank value, and annual provision.
    Vocabulary counts named at zero.
    """
    power_tariff = _tariff(tariff)
    power_day = validation.resolve_today(today)
    power_plant = _load_plant(store)
    sources = source_energy_costs(store, power_tariff)
    fuels = fuel_cost_by_type(store, power_tariff)
    outages = outage_cost_exposure(store, power_tariff, today=power_day)
    maintenance = maintenance_spend_vs_capacity(store, power_tariff, today=power_day)
    tanks = fuel_inventory_economics(store, power_tariff, today=power_day)
    reserve = replacement_reserve(store, power_tariff, today=power_day)
    kinds: dict[str, int] = dict.fromkeys(declarations.ENERGY_SOURCE_KINDS, 0)
    for source in power_plant.sources:
        kinds[source.kind] += 1
    battery_accrued = 0
    batteries_due_within_year = 0
    for line in reserve.values():
        battery = line["battery"]
        if isinstance(battery, dict):
            battery_accrued += int(str(battery["accrued_cents"]))
            if int(str(battery["days_to_due"])) <= 365:
                batteries_due_within_year += 1
    burned_cents = sum(int(str(line["burned_fuel_cents"])) for line in sources.values())
    test_kwh = round(sum(float(str(line["test_kwh"])) for line in sources.values()), 2)
    return {
        "power_day": power_day.isoformat(),
        "sources": len(power_plant.sources),
        "live_sources": sum(1 for row in power_plant.sources if row.live),
        "retired_sources": sum(1 for row in power_plant.sources if row.retired),
        "sources_by_kind": kinds,
        "live_capacity_kw": round(
            sum(row.rated_capacity_kw for row in power_plant.sources if row.live), 2
        ),
        "maintenance_offline_kw": round(
            sum(
                row.rated_capacity_kw for row in power_plant.sources if row.status == "maintenance"
            ),
            2,
        ),
        "delivered_fuel_cents": sum(
            int(str(line["delivered_fuel_cents"])) for line in sources.values()
        ),
        "burned_fuel_cents": burned_cents,
        "test_kwh": test_kwh,
        "site_fuel_cents_per_test_kwh": _rate(burned_cents, test_kwh),
        "fuel_types": {
            name: {
                "burned_cents": line["burned_cents"],
                "cents_per_test_kwh": line["cents_per_test_kwh"],
            }
            for name, line in fuels.items()
        },
        "outage_exposure_cents": sum(int(str(line["exposure_cents"])) for line in outages.values()),
        "open_outage_exposure_cents": sum(
            int(str(line["open_exposure_cents"])) for line in outages.values()
        ),
        "unserved_kwh": round(
            sum(float(str(line["unserved_kwh"])) for line in outages.values()), 2
        ),
        "maintenance_spend_cents": sum(
            int(str(line["maintenance_spend_cents"])) for line in maintenance.values()
        ),
        "deferred_test_liability_cents": sum(
            int(str(line["deferred_test_liability_cents"])) for line in maintenance.values()
        ),
        "tank_inventory_value_cents": sum(
            int(str(line["inventory_value_cents"])) for line in tanks.values()
        ),
        "low_fuel_generators": sum(1 for line in tanks.values() if line["fuel_low"]),
        "annual_replacement_provision_cents": sum(
            int(str(line["annual_provision_cents"])) for line in reserve.values()
        ),
        "battery_accrued_cents": battery_accrued,
        "batteries_due_within_year": batteries_due_within_year,
    }


__all__ = [
    "LadderRung",
    "Ledger",
    "PowerTariff",
    "fuel_cost_by_type",
    "fuel_inventory_economics",
    "maintenance_spend_vs_capacity",
    "outage_cost_exposure",
    "power_economics_summary",
    "replacement_reserve",
    "source_energy_costs",
    "zone_capacity_economics",
]
