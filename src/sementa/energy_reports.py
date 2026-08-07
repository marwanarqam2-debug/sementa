"""Energy reports: outage queue, fuel low, test overdue, dashboard.

The core module records sources and events; these reports read
the plant back as resilience management. Three questions dominate
the morning. Is power out anywhere right now -- the outage queue,
oldest first, because an outage open since Tuesday outranks one
opened an hour ago however critical its zone. Will the backup
actually run -- fuel at or below the low level, generator tests
overdue, UPS batteries due -- each queue ordered so the cheapest
phone call comes first. And is demand outgrowing the plant --
load readings against rated capacity, overloads named plainly.

Reading the numbers honestly:

- Fuel low counts live generators only. A retired generator with
  an empty tank is history; an active one at its low level is a
  delivery to book before the next outage books it for you.
- Test overdue means the due date has passed; due today joins the
  due-soon window, not the overdue count. A generator never
  tested is due from registration and says so.
- Battery due includes overdue batteries, flagged as such: the
  queue is a procurement list, and an overdue battery is its head.
- Load percent is reading over rated capacity. Above one hundred
  is an overload that was recorded, not refused, and it stays
  visible until a later reading or bigger plant answers it.
- Quantities never sum across fuel types. Diesel litres and LPG
  litres are different deliveries from different suppliers; grids
  count sources, fuel totals stay per type.
"""

import datetime

from sementa import declarations, energy, validation
from sementa.store import Store


def _source_row(source: energy.EnergySource, as_of: datetime.date) -> dict[str, object]:
    """Identity and clock arithmetic every source row carries."""
    return {
        "source_id": source.id,
        "source_code": source.code,
        "name": source.name,
        "kind": source.kind,
        "served_zone": source.served_zone,
        "location": source.location,
        "status": source.status,
        "rated_capacity_kw": source.rated_capacity_kw,
        "as_of": as_of.isoformat(),
    }


def outage_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open outages, oldest first: power out, restoration owed.

    Zone rank breaks same-day ties, so a base-vault outage opened
    this morning reads before a laboratory outage opened this
    morning. Stale outages -- open beyond the stale window -- are
    flagged in place rather than listed twice.
    """
    as_of = validation.resolve_today(today)
    sources = {source.id: source for source in energy.list_sources(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for event in energy.list_events(store, kind="outage", status="open", limit=10000):
        source = sources[event.source_id]
        age = (as_of - event.event_date).days
        rows.append(
            {
                **_source_row(source, as_of),
                "event_id": event.id,
                "code": event.code,
                "started_date": event.event_date.isoformat(),
                "started_time": event.event_time,
                "age_days": age,
                "stale": age > declarations.ENERGY_OUTAGE_STALE_DAYS,
                "notes": event.notes,
            }
        )
    rows.sort(
        key=lambda row: (
            str(row["started_date"]),
            str(row["started_time"]),
            declarations.ENERGY_ZONE_RANK[str(row["served_zone"])],
            str(row["code"]),
        )
    )
    return rows


def fuel_low_sources(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live generators at or below their stated fuel low level.

    Generators with no low level stated are not flagged: zero
    means nobody set a threshold, and flagging every tank would
    train the vault team to ignore the list. Thinnest cover first,
    judged as level over low level.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for source in energy.list_sources(store, kind="generator", limit=10000):
        if not source.live or not source.fuel_low:
            continue
        rows.append(
            {
                **_source_row(source, as_of),
                "fuel_type": source.fuel_type,
                "fuel_level_litres": source.fuel_level_litres,
                "fuel_low_litres": source.fuel_low_litres,
                "fuel_capacity_litres": source.fuel_capacity_litres,
                "fuel_percent": source.fuel_percent,
                "cover_percent": validation.percent(
                    source.fuel_level_litres, source.fuel_low_litres
                ),
                "shortfall_litres": round(source.fuel_low_litres - source.fuel_level_litres, 3),
                "headroom_litres": source.fuel_headroom_litres,
            }
        )
    rows.sort(key=lambda row: (float(str(row["cover_percent"] or 0.0)), str(row["source_code"])))
    return rows


def test_overdue_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.ENERGY_TEST_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Generators whose test is overdue or falls due in the window.

    Overdue rows lead, most overdue first; due-soon rows follow by
    due date. A generator in maintenance stays listed -- its
    retest is the route back to service -- while retired plant
    leaves the queue entirely.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for source in energy.list_sources(store, kind="generator", limit=10000):
        if not source.live or source.next_test_due_date is None:
            continue
        overdue = energy.test_overdue_days(source, as_of)
        if overdue is None:
            continue
        if overdue < -window:
            continue
        rows.append(
            {
                **_source_row(source, as_of),
                "last_test_date": (
                    source.last_test_date.isoformat() if source.last_test_date else None
                ),
                "last_test_result": source.last_test_result or None,
                "next_test_due_date": source.next_test_due_date.isoformat(),
                "days_overdue": overdue,
                "overdue": overdue > 0,
                "never_tested": source.last_test_date is None,
            }
        )
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["source_code"])))
    return rows


def battery_due_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.ENERGY_BATTERY_WARNING_DAYS,
) -> list[dict[str, object]]:
    """UPS batteries due inside the window, overdue included, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=730)
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for source in energy.list_sources(store, kind="ups", limit=10000):
        if not source.live or source.battery_due_date is None:
            continue
        days = energy.battery_due_days(source, as_of)
        if days is None:
            continue
        if days > window:
            continue
        rows.append(
            {
                **_source_row(source, as_of),
                "battery_installed_date": (
                    source.battery_installed_date.isoformat()
                    if source.battery_installed_date
                    else None
                ),
                "battery_due_date": source.battery_due_date.isoformat(),
                "days_to_due": days,
                "overdue": days < 0,
            }
        )
    rows.sort(key=lambda row: (int(str(row["days_to_due"])), str(row["source_code"])))
    return rows


def resilience_inventory(store: Store) -> dict[str, object]:
    """Live sources as a kind-by-zone grid, every cell named at zero.

    The grid's shape never changes between walks, so a base vault
    with no generator cannot hide inside a reshaped table. Retired
    plant is counted beside the grid, never inside it.
    """
    grid: dict[str, dict[str, int]] = {
        zone: dict.fromkeys(declarations.ENERGY_SOURCE_KINDS, 0)
        for zone in declarations.ENERGY_SERVED_ZONES
    }
    maintenance = dict.fromkeys(declarations.ENERGY_SERVED_ZONES, 0)
    retired = dict.fromkeys(declarations.ENERGY_SERVED_ZONES, 0)
    capacity: dict[str, dict[str, float]] = {
        zone: dict.fromkeys(declarations.ENERGY_SOURCE_KINDS, 0.0)
        for zone in declarations.ENERGY_SERVED_ZONES
    }
    for source in energy.list_sources(store, limit=10000):
        if source.retired:
            retired[source.served_zone] += 1
            continue
        grid[source.served_zone][source.kind] += 1
        cell: dict[str, object] = {"kw": capacity[source.served_zone][source.kind]}
        validation.add_float(cell, "kw", source.rated_capacity_kw)
        capacity[source.served_zone][source.kind] = float(str(cell["kw"]))
        if source.status == "maintenance":
            maintenance[source.served_zone] += 1
    zones = [
        {
            "served_zone": zone,
            **grid[zone],
            "live_sources": sum(grid[zone].values()),
            "in_maintenance": maintenance[zone],
            "retired_sources": retired[zone],
            "capacity_kw_by_kind": capacity[zone],
            "live_capacity_kw": round(sum(capacity[zone].values()), 2),
        }
        for zone in declarations.ENERGY_SERVED_ZONES
    ]
    return {
        "zones": zones,
        "live_by_kind": {
            kind: sum(grid[zone][kind] for zone in grid)
            for kind in declarations.ENERGY_SOURCE_KINDS
        },
    }


def fuel_summary(store: Store) -> list[dict[str, object]]:
    """Delivered, burned, and level per generator, emptiest first.

    Delivered minus burned is stated beside the recorded level so
    a register that drifted from its own events -- an unrecorded
    delivery, a decant nobody booked -- shows as a difference to
    chase, not a number quietly adjusted.
    """
    rows: list[dict[str, object]] = []
    for source in energy.list_sources(store, kind="generator", limit=10000):
        events = energy.source_events(store, source.id)
        delivered = round(sum(e.quantity_litres for e in events if e.kind == "fuel_delivery"), 3)
        burned = round(sum(e.quantity_litres for e in events if e.kind == "fuel_use"), 3)
        rows.append(
            {
                "source_id": source.id,
                "source_code": source.code,
                "name": source.name,
                "status": source.status,
                "fuel_type": source.fuel_type,
                "fuel_capacity_litres": source.fuel_capacity_litres,
                "fuel_level_litres": source.fuel_level_litres,
                "fuel_low_litres": source.fuel_low_litres,
                "fuel_percent": source.fuel_percent,
                "delivered_litres": delivered,
                "burned_litres": burned,
                "events_net_litres": round(delivered - burned, 3),
                "fuel_low": source.fuel_low and source.live,
            }
        )
    rows.sort(
        key=lambda row: (
            float(str(row["fuel_percent"] if row["fuel_percent"] is not None else 100.0)),
            str(row["source_code"]),
        )
    )
    return rows


def latest_load_readings(store: Store) -> list[dict[str, object]]:
    """Each live source's newest load reading against its rating.

    Sources never read are named with a null reading rather than
    omitted: a vault feed nobody has measured is a finding, and a
    missing row would read as a measured zero.
    """
    rows: list[dict[str, object]] = []
    for source in energy.list_sources(store, limit=10000):
        if not source.live:
            continue
        readings = [
            event
            for event in energy.source_events(store, source.id)
            if event.kind == "load_reading"
        ]
        latest = readings[0] if readings else None
        load_percent = (
            validation.percent(latest.load_kw, source.rated_capacity_kw) if latest else None
        )
        rows.append(
            {
                "source_id": source.id,
                "source_code": source.code,
                "name": source.name,
                "kind": source.kind,
                "served_zone": source.served_zone,
                "rated_capacity_kw": source.rated_capacity_kw,
                "latest_load_kw": latest.load_kw if latest else None,
                "latest_reading_date": latest.event_date.isoformat() if latest else None,
                "load_percent": load_percent,
                "overloaded": bool(load_percent is not None and load_percent > 100.0),
                "headroom_warning": bool(
                    load_percent is not None
                    and declarations.ENERGY_LOAD_WARNING_PERCENT < load_percent <= 100.0
                ),
                "readings": len(readings),
            }
        )
    rows.sort(
        key=lambda row: (
            -float(str(row["load_percent"] if row["load_percent"] is not None else -1.0)),
            str(row["source_code"]),
        )
    )
    return rows


def source_summary(
    store: Store, source_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One source whole: plant, clocks, events, and open incident."""
    as_of = validation.resolve_today(today)
    source = energy.get_source(store, source_id)
    events = energy.source_events(store, source_id)
    tests = [event for event in events if event.kind == "generator_test"]
    outages = [event for event in events if event.kind == "outage"]
    closed = [event for event in outages if event.status == "closed"]
    readings = [event for event in events if event.kind == "load_reading"]
    latest = readings[0] if readings else None
    return {
        "source": source.as_dict(),
        "events": [event.as_dict() for event in events],
        "events_by_kind": energy.events_by_kind(store, source_id),
        "open_outages": [event.code for event in outages if event.open_outage],
        "closed_outages": len(closed),
        "outage_causes": _cause_counts(closed),
        "tests": len(tests),
        "tests_passed": sum(1 for event in tests if event.result == "pass"),
        "tests_failed": sum(1 for event in tests if event.result == "fail"),
        "test_overdue_days": energy.test_overdue_days(source, as_of),
        "battery_days_to_due": energy.battery_due_days(source, as_of),
        "fuel_low": source.fuel_low and source.live,
        "latest_load_kw": latest.load_kw if latest else None,
        "latest_load_percent": (
            validation.percent(latest.load_kw, source.rated_capacity_kw) if latest else None
        ),
        "delivered_litres": round(
            sum(e.quantity_litres for e in events if e.kind == "fuel_delivery"), 3
        ),
        "burned_litres": round(sum(e.quantity_litres for e in events if e.kind == "fuel_use"), 3),
    }


def _cause_counts(closed: list[energy.EnergyEvent]) -> dict[str, int]:
    """Closed-outage causes, every cause named even at zero."""
    counts = dict.fromkeys(declarations.ENERGY_OUTAGE_CAUSES, 0)
    row: dict[str, object] = dict(counts)
    for event in closed:
        validation.bump(row, event.cause)
    return {cause: int(str(row[cause])) for cause in declarations.ENERGY_OUTAGE_CAUSES}


def energy_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: outages, fuel, tests, batteries, load.

    Health is unforgiving about an open outage and an overdue
    generator test, because both mean the next grid failure finds
    the vault unproven. Fuel low, battery due, and thin load
    headroom are the procurement conversation, stated while it is
    still cheap. The dashboard payload carries healthy as the
    negation of attention, which the CLI turns into exit 1.
    """
    as_of = validation.resolve_today(today)
    outages = outage_queue(store, today=as_of)
    stale = [row for row in outages if row["stale"]]
    fuel_low = fuel_low_sources(store, today=as_of)
    tests = test_overdue_queue(store, today=as_of)
    overdue_tests = [row for row in tests if row["overdue"]]
    batteries = battery_due_queue(store, today=as_of)
    loads = latest_load_readings(store)
    overloaded = [row for row in loads if row["overloaded"]]
    maintenance = [
        source.code for source in energy.list_sources(store, status="maintenance", limit=10000)
    ]
    return validation.checked_dashboard(
        (len(outages), "{n} outage(s) still open"),
        (len(stale), "{n} outage(s) open beyond the stale window"),
        (len(fuel_low), "{n} generator(s) at or below fuel low level"),
        (len(overdue_tests), "{n} generator test(s) overdue"),
        (
            len(tests) - len(overdue_tests),
            "{n} generator test(s) due within" f" {declarations.ENERGY_TEST_WARNING_DAYS} days",
        ),
        (
            len(batteries),
            "{n} UPS battery replacement(s) due within"
            f" {declarations.ENERGY_BATTERY_WARNING_DAYS} days",
        ),
        (len(overloaded), "{n} source(s) overloaded at latest reading"),
        (len(maintenance), "{n} source(s) held in maintenance"),
        as_of=as_of.isoformat(),
        sources_by_status=store.grouped_counts("energy_sources", "status"),
        sources_by_kind=store.grouped_counts("energy_sources", "kind"),
        events_by_kind=store.grouped_counts("energy_events", "kind"),
        outage_queue=outages,
        fuel_low=fuel_low,
        test_queue=tests,
        battery_queue=batteries,
        latest_loads=loads,
        in_maintenance=maintenance,
        inventory=resilience_inventory(store),
    )


__all__ = [
    "battery_due_queue",
    "energy_dashboard",
    "fuel_low_sources",
    "fuel_summary",
    "latest_load_readings",
    "outage_queue",
    "resilience_inventory",
    "source_summary",
    "test_overdue_queue",
]
