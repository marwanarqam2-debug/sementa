"""Irrigation reports: dry zones, low tanks, leaks still losing.

The core module records zones, sources, schedules, runs,
readings, and leaks; these reports read them back as water
management. Four questions dominate the morning. Which zones
are dry -- latest reading below the zone's own band, separated
from zones merely unmeasured, because one wants water and the
other wants a probe. Which sources are low -- level at or below
the low line while there is still time to refill or ration.
Which leaks are still losing water, worst severity and oldest
first. And what was promised but not delivered -- runs past
their date still open, schedules whose window ended unstarted.

Reading the numbers honestly:

- Dry and wet judge the latest reading per zone only. A zone
  read dry on Monday and watered Tuesday is not dry on
  Wednesday's report until somebody reads it again; the stale
  queue is what names that gap instead of guessing.
- Water use sums actual volume over completed runs only, with
  counts beside totals. Planned volume is a promise, and adding
  promises to deliveries is how a tank empties on paper twice.
- The census names every site kind and status even at zero, so
  the grid's shape never changes between meetings.
- Tank levels are stated as litres and percent together: a
  small header tank at twenty percent and a reservoir at twenty
  percent are different mornings.
"""

import datetime

from sementa import declarations, irrigation, validation
from sementa.records import records_from_rows
from sementa.store import Store


def _latest_readings(store: Store) -> dict[int, irrigation.MoistureReading]:
    """Every zone's most recent reading in one query, not one per zone."""
    rows = store.fetch_all(
        "SELECT * FROM ("
        "SELECT *, ROW_NUMBER() OVER ("
        "PARTITION BY zone_id ORDER BY reading_date DESC, id DESC"
        ") AS rn FROM irrigation_moisture_readings"
        ") WHERE rn = 1"
    )
    readings = records_from_rows(irrigation.MoistureReading, rows)
    return {reading.zone_id: reading for reading in readings}


def _zone_row(
    zone: irrigation.IrrigationZone,
    latest: irrigation.MoistureReading | None,
    as_of: datetime.date,
) -> dict[str, object]:
    """One zone with its latest reading judged, computed once."""
    return {
        "zone_id": zone.id,
        "zone_code": zone.code,
        "name": zone.name,
        "site_kind": zone.site_kind,
        "location": zone.location,
        "status": zone.status,
        "target_moisture_min_percent": zone.target_moisture_min_percent,
        "target_moisture_max_percent": zone.target_moisture_max_percent,
        "latest_reading_code": latest.code if latest else None,
        "latest_reading_date": latest.reading_date.isoformat() if latest else None,
        "latest_moisture_percent": latest.moisture_percent if latest else None,
        "flag": latest.flag if latest else "unmeasured",
        "deviation_percent": latest.deviation_percent if latest else None,
        "days_since_reading": (as_of - latest.reading_date).days if latest else None,
    }


def zone_census(store: Store) -> dict[str, object]:
    """Zones by site kind and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        kind: dict.fromkeys(declarations.IRRIGATION_ZONE_STATUSES, 0)
        for kind in declarations.IRRIGATION_SITE_KINDS
    }
    for zone in irrigation.list_zones(store, limit=10000):
        grid[zone.site_kind][zone.status] += 1
    kind_rows = [
        {
            "site_kind": kind,
            **grid[kind],
            "live_total": sum(
                grid[kind][status] for status in declarations.IRRIGATION_LIVE_ZONE_STATUSES
            ),
            "total": sum(grid[kind].values()),
        }
        for kind in declarations.IRRIGATION_SITE_KINDS
    ]
    return {
        "site_kinds": kind_rows,
        "by_status": {
            status: sum(grid[kind][status] for kind in grid)
            for status in declarations.IRRIGATION_ZONE_STATUSES
        },
        "tanks_by_status": store.grouped_counts("irrigation_tanks", "status"),
    }


def _flagged_zones(store: Store, flag: str, today: datetime.date | None) -> list[dict[str, object]]:
    """Active zones at one moisture flag, furthest out first."""
    as_of = validation.resolve_today(today)
    latest = _latest_readings(store)
    rows = [
        _zone_row(zone, latest.get(zone.id), as_of)
        for zone in irrigation.list_zones(store, status="active", limit=10000)
    ]
    rows = [row for row in rows if row["flag"] == flag]
    rows.sort(key=lambda row: (-float(str(row["deviation_percent"])), str(row["zone_code"])))
    return rows


def dry_zones(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active zones whose latest reading sits below their band.

    Driest first, by deviation: the zone furthest under its own
    floor is the one wilting soonest, whatever its crop.
    """
    return _flagged_zones(store, "dry", today)


def wet_zones(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active zones whose latest reading sits above their band.

    Overwatering rots roots and wastes the tank; wettest first.
    """
    return _flagged_zones(store, "wet", today)


def stale_readings(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.IRRIGATION_MOISTURE_STALE_DAYS,
) -> list[dict[str, object]]:
    """Active zones unmeasured inside the window, or never read.

    Unmeasured is not moist. A zone nobody has probed this week
    joins this queue whether its last reading was comfortable
    or alarming, because neither describes today.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    latest = _latest_readings(store)
    rows = [
        _zone_row(zone, latest.get(zone.id), as_of)
        for zone in irrigation.list_zones(store, status="active", limit=10000)
    ]
    rows = [
        row
        for row in rows
        if row["days_since_reading"] is None or int(str(row["days_since_reading"])) > window
    ]
    rows.sort(
        key=lambda row: (
            row["days_since_reading"] is not None,
            -int(str(row["days_since_reading"] or 0)),
            str(row["zone_code"]),
        )
    )
    return rows


def tank_levels(store: Store) -> list[dict[str, object]]:
    """Every source's level, emptiest share first, retired included."""
    rows: list[dict[str, object]] = []
    for tank in irrigation.list_tanks(store, limit=10000):
        rows.append(
            {
                "tank_id": tank.id,
                "tank_code": tank.code,
                "name": tank.name,
                "source_kind": tank.source_kind,
                "status": tank.status,
                "capacity_litres": tank.capacity_litres,
                "level_litres": tank.level_litres,
                "level_percent": tank.level_percent,
                "low": tank.low,
                "empty": tank.empty,
                "open_runs": sum(1 for run in irrigation.tank_runs(store, tank.id) if run.open),
                "open_leaks": sum(1 for leak in irrigation.tank_leaks(store, tank.id) if leak.open),
            }
        )
    rows.sort(key=lambda row: (float(str(row["level_percent"])), str(row["tank_code"])))
    return rows


def low_tanks(store: Store) -> list[dict[str, object]]:
    """Active sources at or below the low line, emptiest first.

    Maintenance and retired sources are excluded: a tank being
    cleaned is supposed to be empty, and naming it here would
    teach staff to ignore the queue that matters.
    """
    return [row for row in tank_levels(store) if row["status"] == "active" and bool(row["low"])]


def leak_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open leaks, worst severity then oldest report first.

    Repaired-but-unclosed leaks stay in the queue: the joint is
    fixed, but until somebody confirms it held and closes the
    record, the leak is still owed an ending.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for leak in irrigation.list_leaks(store, limit=10000):
        if not leak.open:
            continue
        zone = irrigation.get_zone(store, leak.zone_id) if leak.zone_id else None
        tank = irrigation.get_tank(store, leak.tank_id) if leak.tank_id else None
        age = (as_of - leak.reported_date).days
        rows.append(
            {
                "leak_id": leak.id,
                "leak_code": leak.code,
                "zone_code": zone.code if zone else None,
                "tank_code": tank.code if tank else None,
                "location": leak.location,
                "severity": leak.severity,
                "status": leak.status,
                "reported_date": leak.reported_date.isoformat(),
                "age_days": age,
                "stale": age > declarations.IRRIGATION_LEAK_STALE_DAYS,
                "estimated_loss_litres": leak.estimated_loss_litres,
                "has_repair_note": bool(leak.repair_note),
            }
        )
    rows.sort(
        key=lambda row: (
            declarations.IRRIGATION_LEAK_SEVERITY_RANK[str(row["severity"])],
            -int(str(row["age_days"])),
            str(row["leak_code"]),
        )
    )
    return rows


def _run_row(store: Store, run: irrigation.WateringRun, as_of: datetime.date) -> dict[str, object]:
    """One run with zone and tank identity joined."""
    zone = irrigation.get_zone(store, run.zone_id)
    tank = irrigation.get_tank(store, run.tank_id)
    return {
        "run_id": run.id,
        "run_code": run.code,
        "schedule_id": run.schedule_id,
        "zone_code": zone.code,
        "tank_code": tank.code,
        "run_date": run.run_date.isoformat(),
        "planned_volume_litres": run.planned_volume_litres,
        "actual_volume_litres": run.actual_volume_litres,
        "status": run.status,
        "operator": run.operator,
        "days_overdue": max(0, (as_of - run.run_date).days),
    }


def overdue_runs(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open runs past their date, longest overdue first.

    A planned run yesterday and a running run since yesterday
    are different failures -- never started, or started and
    never closed -- and the status column keeps them apart.
    """
    as_of = validation.resolve_today(today)
    rows = [
        _run_row(store, run, as_of)
        for run in irrigation.list_runs(store, limit=10000)
        if run.open and run.run_date < as_of
    ]
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["run_code"])))
    return rows


def _schedule_row(
    store: Store, schedule: irrigation.WateringSchedule, extra: dict[str, object]
) -> dict[str, object]:
    """Schedule identity fields shared by missed/ending queues."""
    zone = irrigation.get_zone(store, schedule.zone_id)
    row: dict[str, object] = {
        "schedule_id": schedule.id,
        "schedule_code": schedule.code,
        "zone_code": zone.code,
        "method": schedule.method,
        "end_date": schedule.end_date.isoformat(),
    }
    row.update(extra)
    return row


def missed_schedules(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Planned schedules whose window already ended unstarted."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for schedule in irrigation.list_schedules(store, status="planned", limit=10000):
        if schedule.end_date >= as_of:
            continue
        rows.append(
            _schedule_row(
                store,
                schedule,
                {
                    "start_date": schedule.start_date.isoformat(),
                    "days_overdue": (as_of - schedule.end_date).days,
                },
            )
        )
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["schedule_code"])))
    return rows


def ending_soon(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.IRRIGATION_SCHEDULE_ENDING_SOON_DAYS,
) -> list[dict[str, object]]:
    """Open schedules whose window ends inside the warning window."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for schedule in irrigation.list_schedules(store, limit=10000):
        days_left = (schedule.end_date - as_of).days
        if not schedule.open or not 0 <= days_left <= window:
            continue
        rows.append(
            _schedule_row(
                store,
                schedule,
                {"status": schedule.status, "days_to_end": days_left},
            )
        )
    rows.sort(key=lambda row: (str(row["end_date"]), str(row["schedule_code"])))
    return rows


def _use_bucket() -> dict[str, object]:
    """One water-use accumulator, counts and litres side by side."""
    return {
        "completed_runs": 0,
        "actual_litres": 0.0,
        "planned_litres": 0.0,
        "failed_runs": 0,
        "cancelled_runs": 0,
    }


def _accumulate(bucket: dict[str, object], run: irrigation.WateringRun) -> None:
    """Fold one run into a use bucket; only completions drew water."""
    if run.status == "completed" and run.actual_volume_litres is not None:
        validation.bump(bucket, "completed_runs")
        validation.add_float(bucket, "actual_litres", run.actual_volume_litres)
        validation.add_float(bucket, "planned_litres", run.planned_volume_litres)
    elif run.status == "failed":
        validation.bump(bucket, "failed_runs")
    elif run.status == "cancelled":
        validation.bump(bucket, "cancelled_runs")


def water_use_by_zone(store: Store) -> list[dict[str, object]]:
    """Delivered water per zone, thirstiest first, idle included."""
    rows: list[dict[str, object]] = []
    for zone in irrigation.list_zones(store, limit=10000):
        bucket = _use_bucket()
        for run in irrigation.zone_runs(store, zone.id):
            _accumulate(bucket, run)
        rows.append(
            {
                "zone_id": zone.id,
                "zone_code": zone.code,
                "site_kind": zone.site_kind,
                "status": zone.status,
                "area_m2": zone.area_m2,
                **bucket,
                "litres_per_m2": round(float(str(bucket["actual_litres"])) / zone.area_m2, 2),
            }
        )
    rows.sort(key=lambda row: (-float(str(row["actual_litres"])), str(row["zone_code"])))
    return rows


def water_use_by_method(store: Store) -> list[dict[str, object]]:
    """Delivered water per method, every method named at zero.

    A run's method comes from its schedule; standalone emergency
    runs count under ``unscheduled`` rather than inventing one.
    """
    buckets: dict[str, dict[str, object]] = {
        method: _use_bucket() for method in declarations.IRRIGATION_METHODS
    }
    buckets["unscheduled"] = _use_bucket()
    for run in irrigation.list_runs(store, limit=10000):
        method = "unscheduled"
        if run.schedule_id is not None:
            method = irrigation.get_schedule(store, run.schedule_id).method
        _accumulate(buckets[method], run)
    return [{"method": method, **buckets[method]} for method in buckets]


def zone_summary(
    store: Store, zone_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One zone whole: band, latest reading, schedules, runs, leaks."""
    as_of = validation.resolve_today(today)
    zone = irrigation.get_zone(store, zone_id)
    readings = irrigation.zone_readings(store, zone_id)
    return {
        "zone": zone.as_dict(),
        "standing": _zone_row(zone, _latest_readings(store).get(zone.id), as_of),
        "schedules_by_status": irrigation.schedules_by_status(store, zone_id),
        "runs_by_status": irrigation.runs_by_status(store, zone_id),
        "readings": len(readings),
        "out_of_range_readings": sum(1 for row in readings if not row.in_range),
        "open_leaks": sum(1 for leak in irrigation.zone_leaks(store, zone_id) if leak.open),
        "water_use": next(row for row in water_use_by_zone(store) if row["zone_id"] == zone_id),
    }


def tank_summary(store: Store, tank_id: int) -> dict[str, object]:
    """One source whole: level, draws, leaks, promised volume."""
    tank = irrigation.get_tank(store, tank_id)
    runs = irrigation.tank_runs(store, tank_id)
    bucket = _use_bucket()
    for run in runs:
        _accumulate(bucket, run)
    return {
        "tank": tank.as_dict(),
        "promised_litres": round(sum(run.planned_volume_litres for run in runs if run.open), 2),
        "open_runs": sum(1 for run in runs if run.open),
        "open_leaks": sum(1 for leak in irrigation.tank_leaks(store, tank_id) if leak.open),
        **bucket,
    }


def irrigation_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: dry plots, low tanks, water escaping.

    Health is unforgiving about dry zones, low sources, serious
    open leaks, and water promised but not delivered, because
    each is a crop decision being made by neglect. Ordinary open
    work is workload, stated without crying wolf.
    """
    as_of = validation.resolve_today(today)
    dry = dry_zones(store, today=as_of)
    wet = wet_zones(store, today=as_of)
    stale = stale_readings(store, today=as_of)
    low = low_tanks(store)
    leaks = leak_queue(store, today=as_of)
    serious = [row for row in leaks if row["severity"] in ("high", "critical")]
    overdue = overdue_runs(store, today=as_of)
    missed = missed_schedules(store, today=as_of)
    soon = ending_soon(store, today=as_of)
    return validation.checked_dashboard(
        (len(dry), "{n} active zone(s) read dry below their moisture band"),
        (len(low), "{n} active tank(s) at or below the low-water line"),
        (len(serious), "{n} high or critical leak(s) still open"),
        (len(overdue), "{n} watering run(s) past their date still open"),
        (len(missed), "{n} planned schedule(s) missed their window"),
        (len(stale), "{n} active zone(s) unmeasured inside the reading window"),
        (len(wet), "{n} active zone(s) read wet above their moisture band"),
        (
            len(soon),
            "{n} schedule(s) ending within"
            f" {declarations.IRRIGATION_SCHEDULE_ENDING_SOON_DAYS} days",
        ),
        as_of=as_of.isoformat(),
        zones_by_status=store.grouped_counts("irrigation_zones", "status"),
        tanks_by_status=store.grouped_counts("irrigation_tanks", "status"),
        schedules_by_status=store.grouped_counts("watering_schedules", "status"),
        runs_by_status=store.grouped_counts("watering_runs", "status"),
        leaks_by_status=store.grouped_counts("leak_incidents", "status"),
        census=zone_census(store),
        dry_zones=dry,
        wet_zones=wet,
        stale_readings=stale,
        low_tanks=low,
        leak_queue=leaks,
        overdue_runs=overdue,
        missed_schedules=missed,
        ending_soon=soon,
        water_use_by_zone=water_use_by_zone(store),
        water_use_by_method=water_use_by_method(store),
    )


__all__ = [
    "dry_zones",
    "ending_soon",
    "irrigation_dashboard",
    "leak_queue",
    "low_tanks",
    "missed_schedules",
    "overdue_runs",
    "stale_readings",
    "tank_levels",
    "tank_summary",
    "water_use_by_method",
    "water_use_by_zone",
    "wet_zones",
    "zone_census",
    "zone_summary",
]
