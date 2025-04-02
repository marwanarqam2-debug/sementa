"""Irrigation depth: briefings, zone quality, and previews.

The reports count; this module judges. A briefing translates
the water position into sentences a manager can repeat in a
meeting, with the next action named. Zone quality grades how
well a zone's own record is kept -- read recently, inside its
band, schedules honoured, leaks answered -- because a plot
nobody reads or waters on time will not be trusted with the
accession that matters. Previews rehearse the gated moves,
scheduling a window, promising a draw, completing a run, and
closing a leak, naming every blocker before the curator
commits to the attempt.

Quality grading in practice:

- Grade zones that may still drink: active or paused. A retired
  zone's record is history, and grading history teaches
  nothing -- though zone_quality still answers for one, noting
  its terminal standing.
- A dry latest reading costs most, because it predicts the
  crop loss the whole domain exists to prevent.
- Unmeasured costs separately from dry: one wants a probe, the
  other wants water, and merging them hides which.
- Serious open leaks and overdue runs cost per incident, as a
  prompt to fix pipe and diary alike -- not as blame.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never an opinion.
"""

import datetime

from sementa import (
    declarations,
    guidance,
    irrigation,
    irrigation_guidance,
    irrigation_reports,
    validation,
)
from sementa.store import Store

# Guidance words live in irrigation_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = irrigation_guidance.checklist
glossary = irrigation_guidance.glossary
frequently_asked = irrigation_guidance.frequently_asked


def _water_reading(dry: int, low: int, serious: int, overdue: int, stale: int) -> str:
    """The one-sentence version of the irrigation position."""
    if dry == 0 and low == 0 and serious == 0 and overdue == 0 and stale == 0:
        return "no zone dry, no tank low, no serious leak open; the water is current"
    if serious:
        return (
            f"{serious} high or critical leak(s) are still open;"
            " water is leaving faster than crops receive it, so pipe work comes first"
        )
    if dry:
        return (
            f"{dry} active zone(s) read dry below their band;"
            " water them or record why they wait, before wilting decides"
        )
    if low:
        return (
            f"{low} active tank(s) sit at or below the low line;"
            " refill or ration now, while runs can still be promised honestly"
        )
    if overdue:
        return (
            f"{overdue} watering run(s) are past their date still open;"
            " deliver them or close them with reasons"
        )
    return f"{stale} active zone(s) are unmeasured; probe them before assuming moist"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The irrigation position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    dry = irrigation_reports.dry_zones(store, today=as_of)
    low = irrigation_reports.low_tanks(store)
    leaks = irrigation_reports.leak_queue(store, today=as_of)
    serious = [row for row in leaks if row["severity"] in ("high", "critical")]
    overdue = irrigation_reports.overdue_runs(store, today=as_of)
    stale = irrigation_reports.stale_readings(store, today=as_of)
    dashboard = irrigation_reports.irrigation_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _water_reading(len(dry), len(low), len(serious), len(overdue), len(stale)),
        "dry_zones": dry,
        "low_tanks": low,
        "serious_leaks": serious,
        "overdue_runs": len(overdue),
        "stale_readings": len(stale),
        "census": dashboard["census"],
        "water_use_by_method": dashboard["water_use_by_method"],
        "thirstiest_zones": irrigation_reports.water_use_by_zone(store)[:5],
    }


def zone_briefing(
    store: Store, zone_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One zone's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = irrigation_reports.zone_summary(store, zone_id, today=as_of)
    zone = irrigation.get_zone(store, zone_id)
    standing = summary["standing"]
    flag = str(standing["flag"]) if isinstance(standing, dict) else "unmeasured"
    open_leaks = int(str(summary["open_leaks"]))
    if zone.status == "retired":
        reading = f"retired ({zone.status_reason});" f" {open_leaks} open leak(s) still name it"
    elif zone.status == "paused":
        reading = (
            f"paused ({zone.status_reason}) at"
            f" {zone.location or 'an unrecorded location'};"
            " history readable, no new schedules or runs"
        )
    elif flag == "dry":
        reading = (
            f"active {zone.site_kind} zone reading dry below its"
            f" {zone.target_moisture_min_percent} percent floor;"
            " water it or record why it waits"
        )
    elif flag == "unmeasured":
        reading = (
            f"active {zone.site_kind} zone with no moisture reading"
            " on record; probe it before assuming moist"
        )
    elif open_leaks:
        reading = (
            f"active {zone.site_kind} zone, latest reading {flag},"
            f" but {open_leaks} leak(s) still open against it"
        )
    else:
        reading = (
            f"active {zone.site_kind} zone, latest reading {flag},"
            " no open leaks; the water is current"
        )
    return {**summary, "reading": reading}


def zone_quality(
    store: Store, zone_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one zone that may still drink."""
    as_of = validation.resolve_today(today)
    zone = irrigation.get_zone(store, zone_id)
    summary = irrigation_reports.zone_summary(store, zone_id, today=as_of)
    standing = summary["standing"]
    flag = str(standing["flag"]) if isinstance(standing, dict) else "unmeasured"
    days_since = standing.get("days_since_reading") if isinstance(standing, dict) else None
    schedules = irrigation.zone_schedules(store, zone_id)
    runs = irrigation.zone_runs(store, zone_id)
    leaks = irrigation.zone_leaks(store, zone_id)
    grade = guidance.Deductions()
    grade.note(
        f"zone is {zone.status}; grading is for the record, not the roster",
        when=zone.status == "retired",
    )
    grade.deduct(
        25.0,
        "latest reading dry below the band; water it or record why it waits",
        when=zone.status == "active" and flag == "dry",
    )
    grade.deduct(
        10.0,
        "latest reading wet above the band; roots and tank both object",
        when=zone.status == "active" and flag == "wet",
    )
    grade.deduct(
        15.0,
        "no moisture reading on record; unmeasured is not moist",
        when=zone.status == "active" and flag == "unmeasured",
    )
    grade.deduct(
        10.0,
        f"latest reading {days_since} day(s) old, past the stale window",
        when=zone.status == "active"
        and days_since is not None
        and int(str(days_since)) > declarations.IRRIGATION_MOISTURE_STALE_DAYS,
    )
    missed = [row for row in schedules if row.status == "planned" and row.end_date < as_of]
    grade.deduct(
        10.0 * len(missed),
        f"{len(missed)} planned schedule(s) missed their window unstarted",
        when=bool(missed),
    )
    overdue = [row for row in runs if row.open and row.run_date < as_of]
    grade.deduct(
        8.0 * len(overdue),
        f"{len(overdue)} watering run(s) past their date still open",
        when=bool(overdue),
    )
    failed = [row for row in runs if row.status == "failed"]
    grade.deduct(
        6.0,
        f"{len(failed)} failed run(s) on record; check pipe, pump, and diary",
        when=bool(failed),
    )
    serious = [row for row in leaks if row.open and row.severity in ("high", "critical")]
    grade.deduct(
        15.0 * len(serious),
        f"{len(serious)} high or critical leak(s) still open",
        when=bool(serious),
    )
    minor = [row for row in leaks if row.open and row.severity in ("low", "medium")]
    grade.deduct(
        5.0 * len(minor),
        f"{len(minor)} low or medium leak(s) still open",
        when=bool(minor),
    )
    grade.deduct(
        8.0,
        "active zone with no open schedule; nobody has promised it water",
        when=zone.status == "active" and not any(row.open for row in schedules),
    )
    grade.deduct(
        5.0,
        "no location recorded; a zone nobody can find cannot be watered",
        when=zone.live and not zone.location,
    )
    grade.deduct(
        5.0,
        "no notes; crop, band, and source context unrecorded",
        when=not zone.notes,
    )
    return grade.payload(
        "zone_code",
        zone.code,
        status=zone.status,
        site_kind=zone.site_kind,
        flag=flag,
        open_leaks=sum(1 for row in leaks if row.open),
        overdue_runs=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live zone graded, worst first: the call list."""
    live = [
        zone
        for zone in irrigation.list_zones(store, limit=10000)
        if zone.status in declarations.IRRIGATION_LIVE_ZONE_STATUSES
    ]
    return guidance.portfolio(store, live, zone_quality, today=today)


def schedule_preview(
    store: Store,
    zone_id: int,
    *,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
) -> dict[str, object]:
    """Whether a window would schedule, and what stands in its way."""
    zone = irrigation.get_zone(store, zone_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    blockers: list[str] = []
    if end < start:
        blockers.append(f"end_date {end} predates start_date {start}")
    else:
        blockers = irrigation.schedule_blockers(store, zone_id, start, end)
    overlaps = irrigation.overlapping_schedules(store, zone_id, start, end) if end >= start else []
    return {
        "zone_code": zone.code,
        "zone_status": zone.status,
        "site_kind": zone.site_kind,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "ready": not blockers,
        "blockers": blockers,
        "overlapping_schedules": [row.code for row in overlaps],
    }


def run_preview(
    store: Store,
    zone_id: int,
    *,
    tank_id: int,
    volume_litres: float | None = None,
) -> dict[str, object]:
    """Whether a draw would be promised, capacity gate rehearsed."""
    zone = irrigation.get_zone(store, zone_id)
    tank = irrigation.get_tank(store, tank_id)
    blockers = irrigation.run_blockers(store, zone_id, tank_id, volume_litres)
    return {
        "zone_code": zone.code,
        "zone_status": zone.status,
        "tank_code": tank.code,
        "tank_status": tank.status,
        "capacity_litres": tank.capacity_litres,
        "level_litres": tank.level_litres,
        "level_percent": tank.level_percent,
        "volume_litres": volume_litres,
        "ready": not blockers,
        "blockers": blockers,
    }


def complete_preview(
    store: Store,
    run_id: int,
    *,
    actual_volume_litres: float | None = None,
) -> dict[str, object]:
    """Whether completion would land, draw checked in advance."""
    run = irrigation.get_run(store, run_id)
    tank = irrigation.get_tank(store, run.tank_id)
    blockers = irrigation.completion_blockers(store, run_id, actual_volume_litres)
    return {
        "run_code": run.code,
        "status": run.status,
        "tank_code": tank.code,
        "level_litres": tank.level_litres,
        "planned_volume_litres": run.planned_volume_litres,
        "actual_volume_litres": actual_volume_litres,
        "level_after_litres": round(tank.level_litres - actual_volume_litres, 2)
        if actual_volume_litres is not None and not blockers
        else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def close_leak_preview(
    store: Store,
    leak_id: int,
    *,
    repair_note: str = "",
) -> dict[str, object]:
    """Whether a leak would close, repair-note gate rehearsed."""
    leak = irrigation.get_leak(store, leak_id)
    blockers = irrigation.leak_close_blockers(store, leak_id, repair_note)
    return {
        "leak_code": leak.code,
        "status": leak.status,
        "severity": leak.severity,
        "location": leak.location,
        "has_repair_note": bool(leak.repair_note or repair_note.strip()),
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the irrigation reports."""
    return {
        "tank_low_percent": declarations.IRRIGATION_TANK_LOW_PERCENT,
        "moisture_stale_days": declarations.IRRIGATION_MOISTURE_STALE_DAYS,
        "leak_stale_days": declarations.IRRIGATION_LEAK_STALE_DAYS,
        "schedule_ending_soon_days": declarations.IRRIGATION_SCHEDULE_ENDING_SOON_DAYS,
        "site_kinds": list(declarations.IRRIGATION_SITE_KINDS),
        "methods": list(declarations.IRRIGATION_METHODS),
        "thresholds": {
            "capacity_gate": "planned and actual draws no more than"
            " capacity, and no more than today's level",
            "overlap": "open schedules for one zone touching," " endpoints included",
            "dry": "latest reading below the zone band snapshot",
            "unmeasured": "no reading inside the stale window," " named apart from dry",
            "low_tank": "active source at or below the low percent",
            "leak_close": "repair note on record or in the call",
        },
        "notes": [
            "Capacity is what a source could hold; level is today.",
            "Planned volume is a promise; actual volume is the draw.",
            "Completion deducts the actual draw from the level.",
            "A run larger than the tank holds refuses up front.",
            "One zone follows one watering regime at a time.",
            "Touching schedule endpoints already count as overlap.",
            "Dry readings are recorded and flagged, never refused.",
            "Readings snapshot the band they were judged against.",
            "Unmeasured is not moist; the stale queue says so.",
            "Paused zones keep history but take no new promises.",
            "Retired zones and sources never rejoin the roster.",
            "Planning may name a tank in maintenance; starting may not.",
            "A failed run deducts nothing and keeps its reason.",
            "Escaped water is a leak or a dipped correction.",
            "The dip wins over tank arithmetic, audit keeping both.",
            "Leaks close only with a repair note in words.",
            "Repaired is fixed; closed is confirmed it held.",
            "Serious leaks outrank dry zones in the briefing.",
            "Water use sums completed actuals, counts beside totals.",
            "Method groups litres, because mist is not flood.",
            "Emergency watering still gets an unscheduled run.",
            "Previews name blockers with the operations' own logic.",
            "Quality grades live zones; retired is history.",
            "The dashboard fails loudly while water can still move.",
        ],
    }


__all__ = [
    "briefing",
    "checklist",
    "close_leak_preview",
    "complete_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "run_preview",
    "schedule_preview",
    "zone_briefing",
    "zone_quality",
]
