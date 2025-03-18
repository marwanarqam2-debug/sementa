"""Energy analysis: clock horizon, outage pace, zone resilience.

Reports queue the plant demanding action today; analysis reads
the resilience shape over time -- when test and battery clocks
fall due, how outages accumulate by year and cause, which zones
carry thin cover, and how fuel burn compares with deliveries.
"""

import datetime

from sementa import declarations, energy, validation
from sementa.store import Store


def clock_horizon(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Generator tests and UPS batteries grouped by due month."""
    as_of = validation.resolve_today(today)
    months: dict[str, dict[str, object]] = {}
    for source in energy.list_sources(store, limit=10000):
        if not source.live:
            continue
        due = source.next_test_due_date if source.kind == "generator" else source.battery_due_date
        if due is None:
            continue
        key = "overdue" if due < as_of else f"{due.year}-{due.month:02d}"
        entry = months.setdefault(key, {"period": key, "clocks": 0, "codes": []})
        validation.bump(entry, "clocks")
        codes = entry["codes"]
        if isinstance(codes, list):
            codes.append(source.code)
    order = {"overdue": ""}
    return [months[key] for key in sorted(months, key=lambda k: order.get(k, k))]


def outage_trend(store: Store) -> list[dict[str, object]]:
    """Outages opened, closed, and still open by event year."""
    years: dict[int, dict[str, object]] = {}
    for event in energy.list_events(store, kind="outage", limit=10000):
        entry = years.setdefault(
            event.event_date.year,
            {
                "year": event.event_date.year,
                "outages": 0,
                "closed": 0,
                "open": 0,
                "outage_days_total": 0,
            },
        )
        validation.bump(entry, "outages")
        if event.open_outage:
            validation.bump(entry, "open")
        else:
            validation.bump(entry, "closed")
            if event.outage_days is not None:
                validation.bump(entry, "outage_days_total", event.outage_days)
    return [years[year] for year in sorted(years)]


def cause_risk(store: Store) -> list[dict[str, object]]:
    """Closed outages ranked by recorded cause."""
    causes: dict[str, dict[str, object]] = {}
    for cause in declarations.ENERGY_OUTAGE_CAUSES:
        causes[cause] = {"cause": cause, "outages": 0, "outage_days_total": 0}
    for event in energy.list_events(store, kind="outage", limit=10000):
        if event.open_outage or not event.cause:
            continue
        entry = causes.setdefault(
            event.cause, {"cause": event.cause, "outages": 0, "outage_days_total": 0}
        )
        validation.bump(entry, "outages")
        if event.outage_days is not None:
            validation.bump(entry, "outage_days_total", event.outage_days)
    rows = [row for row in causes.values() if int(str(row["outages"])) > 0]
    return sorted(rows, key=lambda r: (-int(str(r["outages"])), str(r["cause"])))


def zone_resilience(store: Store) -> list[dict[str, object]]:
    """Live capacity and backup depth by served zone, thinnest first."""
    zones: dict[str, dict[str, object]] = {}
    for zone in declarations.ENERGY_SERVED_ZONES:
        zones[zone] = {
            "served_zone": zone,
            "live_sources": 0,
            "generators": 0,
            "ups_units": 0,
            "rated_capacity_kw": 0.0,
            "fuel_level_litres": 0.0,
        }
    for source in energy.list_sources(store, limit=10000):
        if not source.live:
            continue
        entry = zones[source.served_zone]
        validation.bump(entry, "live_sources")
        if source.kind == "generator":
            validation.bump(entry, "generators")
            validation.add_float(entry, "fuel_level_litres", source.fuel_level_litres, digits=3)
        if source.kind == "ups":
            validation.bump(entry, "ups_units")
        validation.add_float(entry, "rated_capacity_kw", source.rated_capacity_kw)
    rows = [row for row in zones.values() if int(str(row["live_sources"])) > 0]
    return sorted(
        rows,
        key=lambda r: (
            int(str(r["generators"])) + int(str(r["ups_units"])),
            float(str(r["rated_capacity_kw"])),
            str(r["served_zone"]),
        ),
    )


def fuel_balance(store: Store) -> list[dict[str, object]]:
    """Delivered against burned fuel by event year."""
    years: dict[int, dict[str, object]] = {}
    for event in energy.list_events(store, limit=10000):
        if event.kind not in ("fuel_delivery", "fuel_use"):
            continue
        entry = years.setdefault(
            event.event_date.year,
            {"year": event.event_date.year, "delivered_litres": 0.0, "burned_litres": 0.0},
        )
        key = "delivered_litres" if event.kind == "fuel_delivery" else "burned_litres"
        validation.add_float(entry, key, event.quantity_litres, digits=3)
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        entry["net_litres"] = round(
            float(str(entry["delivered_litres"])) - float(str(entry["burned_litres"])), 3
        )
        rows.append(entry)
    return rows


__all__ = ["cause_risk", "clock_horizon", "fuel_balance", "outage_trend", "zone_resilience"]
