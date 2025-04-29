"""Irrigation analysis: schedule horizon, run pace, leak burden.

Reports queue zones demanding water today; analysis reads the
watering shape over time -- when schedule windows end, how runs
accumulate by year and method, which severities leak most, and
how moisture flags distribute across site kinds.
"""

import datetime

from sementa import declarations, irrigation, validation
from sementa.store import Store


def schedule_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open schedule windows grouped by ending month."""
    as_of = validation.resolve_today(today)
    months: dict[str, dict[str, object]] = {}
    for schedule in irrigation.list_schedules(store, limit=10000):
        if not schedule.open:
            continue
        key = "overdue" if schedule.end_date < as_of else schedule.end_date.strftime("%Y-%m")
        entry = months.setdefault(key, {"period": key, "schedules": 0, "planned_litres": 0.0})
        validation.bump(entry, "schedules")
        validation.add_float(entry, "planned_litres", schedule.planned_volume_litres)
    order = {"overdue": ""}
    return [months[key] for key in sorted(months, key=lambda k: order.get(k, k))]


def run_trend(store: Store) -> list[dict[str, object]]:
    """Runs completed, failed, and open by run year."""
    years: dict[int, dict[str, object]] = {}
    for run in irrigation.list_runs(store, limit=10000):
        entry = years.setdefault(
            run.run_date.year,
            {
                "year": run.run_date.year,
                "runs": 0,
                "completed": 0,
                "failed": 0,
                "open": 0,
                "actual_litres": 0.0,
            },
        )
        validation.bump(entry, "runs")
        if run.open:
            validation.bump(entry, "open")
        elif run.status == "completed":
            validation.bump(entry, "completed")
            if run.actual_volume_litres is not None:
                validation.add_float(entry, "actual_litres", run.actual_volume_litres)
        elif run.status == "failed":
            validation.bump(entry, "failed")
    return [years[year] for year in sorted(years)]


def method_performance(store: Store) -> list[dict[str, object]]:
    """Completed runs and drawn volume by watering method."""
    methods: dict[str, dict[str, object]] = {}
    for method in declarations.IRRIGATION_METHODS:
        methods[method] = {"method": method, "schedules": 0, "planned_litres": 0.0}
    for schedule in irrigation.list_schedules(store, limit=10000):
        entry = methods.setdefault(
            schedule.method, {"method": schedule.method, "schedules": 0, "planned_litres": 0.0}
        )
        validation.bump(entry, "schedules")
        validation.add_float(entry, "planned_litres", schedule.planned_volume_litres)
    rows = [row for row in methods.values() if int(str(row["schedules"])) > 0]
    return sorted(rows, key=lambda r: (-int(str(r["schedules"])), str(r["method"])))


def leak_burden(store: Store) -> list[dict[str, object]]:
    """Leaks by severity, open beside closed, worst first."""
    rows: dict[str, dict[str, object]] = {}
    for severity in declarations.IRRIGATION_LEAK_SEVERITIES:
        rows[severity] = {
            "severity": severity,
            "leaks": 0,
            "open": 0,
            "estimated_loss_litres": 0.0,
        }
    for leak in irrigation.list_leaks(store, limit=10000):
        entry = rows.setdefault(
            leak.severity,
            {"severity": leak.severity, "leaks": 0, "open": 0, "estimated_loss_litres": 0.0},
        )
        validation.bump(entry, "leaks")
        if leak.open:
            validation.bump(entry, "open")
        if leak.estimated_loss_litres is not None:
            validation.add_float(entry, "estimated_loss_litres", leak.estimated_loss_litres)
    ranked = [row for row in rows.values() if int(str(row["leaks"])) > 0]
    return sorted(
        ranked,
        key=lambda r: declarations.IRRIGATION_LEAK_SEVERITY_RANK[str(r["severity"])],
    )


def moisture_flags(store: Store) -> list[dict[str, object]]:
    """Reading flags by site kind, dry share stated plainly."""
    kinds: dict[str, dict[str, object]] = {}
    zones = {zone.id: zone for zone in irrigation.list_zones(store, limit=10000)}
    for reading in irrigation.list_readings(store, limit=10000):
        zone = zones.get(reading.zone_id)
        kind = zone.site_kind if zone is not None else "unknown"
        entry = kinds.setdefault(
            kind, {"site_kind": kind, "readings": 0, "dry": 0, "wet": 0, "in_range": 0}
        )
        validation.bump(entry, "readings")
        validation.bump(entry, reading.flag)
    rows: list[dict[str, object]] = []
    for kind in sorted(kinds):
        entry = kinds[kind]
        entry["dry_percent"] = validation.percent(
            int(str(entry["dry"])), int(str(entry["readings"]))
        )
        rows.append(entry)
    return rows


__all__ = [
    "leak_burden",
    "method_performance",
    "moisture_flags",
    "run_trend",
    "schedule_horizon",
]
