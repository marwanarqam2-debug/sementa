"""Energy depth: briefings, source quality, and previews.

The reports queue the plant; this module judges it. A briefing
translates open outages and overdue tests into sentences a vault
manager can repeat in a meeting, with the next action named.
Source quality grades how well one source's house is kept -- no
outage left open, fuel above the low level, tests current,
batteries in date -- because a vault that cannot keep its own
power clocks will not persuade an auditor it kept -18 degrees.
Previews rehearse the gated moves, fuel delivery, fuel use, and
outage closure, naming every blocker before the team commits.

Quality grading in practice:

- Grade sources that still demand action: live sources, plus
  retired ones still carrying an open outage on paper -- which
  retirement refuses, so in practice the live plant.
- An open outage costs most, because the failure mode is a vault
  warming while the register already knows.
- Overdue tests and low fuel cost separately: one is a load-bank
  booking, the other a fuel order, and the phone calls differ.
- A light or short last test costs a little: the run happened,
  but it proved less than the vault needs proven.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never a difference of opinion.
"""

import datetime

from sementa import declarations, energy, energy_guidance, energy_reports, guidance, validation
from sementa.store import Store

# Guidance words live in energy_guidance; accessors re-exported
# here because the CLI asks the depth module, as other domains do.
checklist = energy_guidance.checklist
glossary = energy_guidance.glossary
frequently_asked = energy_guidance.frequently_asked


def _plant_reading(outages: int, overdue: int, fuel_low: int, batteries: int) -> str:
    """The one-sentence version of the vault's power position."""
    if outages == 0 and overdue == 0 and fuel_low == 0 and batteries == 0:
        return "no open outages, overdue tests, low fuel, or due batteries; plant is current"
    if outages:
        return (
            f"{outages} outage(s) still open; confirm backup is carrying"
            " the vault before anything else on this list"
        )
    if overdue:
        return (
            f"{overdue} generator test(s) overdue; unproven backup is"
            " the risk the next grid failure will price"
        )
    if fuel_low:
        return f"{fuel_low} generator(s) at fuel low level; book those deliveries first"
    return f"{batteries} UPS battery replacement(s) due; order before the clock runs out"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Vault power as the manager reads it."""
    as_of = validation.resolve_today(today)
    outages = energy_reports.outage_queue(store, today=as_of)
    tests = energy_reports.test_overdue_queue(store, today=as_of)
    overdue = [row for row in tests if row["overdue"]]
    fuel_low = energy_reports.fuel_low_sources(store, today=as_of)
    batteries = energy_reports.battery_due_queue(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _plant_reading(len(outages), len(overdue), len(fuel_low), len(batteries)),
        "open_outages": len(outages),
        "overdue_tests": [row["source_code"] for row in overdue],
        "fuel_low_sources": [row["source_code"] for row in fuel_low],
        "battery_due_sources": [row["source_code"] for row in batteries],
        "next_outages": outages[:5],
        "latest_loads": energy_reports.latest_load_readings(store)[:5],
        "inventory": energy_reports.resilience_inventory(store),
    }


def source_briefing(
    store: Store, source_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One source's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = energy_reports.source_summary(store, source_id, today=as_of)
    source = energy.get_source(store, source_id)
    if source.retired:
        reading = f"retired ({source.status_reason}); history kept, no new events"
    elif summary["open_outages"]:
        reading = (
            f"outage {summary['open_outages']} open against this source;"
            " restoration and cause are owed"
        )
    elif source.status == "maintenance":
        reading = f"in maintenance ({source.status_reason}); return to service is owed"
    elif summary["fuel_low"]:
        reading = (
            f"fuel {source.fuel_level_litres} litres at or below low level"
            f" {source.fuel_low_litres}; book a delivery"
        )
    elif summary["test_overdue_days"] is not None and int(str(summary["test_overdue_days"])) > 0:
        reading = (
            f"generator test {summary['test_overdue_days']} day(s) overdue;"
            f" last result {source.last_test_result or 'never tested'}"
        )
    elif (
        summary["battery_days_to_due"] is not None
        and int(str(summary["battery_days_to_due"])) <= declarations.ENERGY_BATTERY_WARNING_DAYS
    ):
        reading = (
            f"UPS battery due in {summary['battery_days_to_due']} day(s)"
            f" ({source.battery_due_date}); order the replacement"
        )
    else:
        reading = (
            f"{source.kind} feeding {source.served_zone} at"
            f" {source.rated_capacity_kw} kW rated; clocks current"
        )
    return {**summary, "reading": reading}


def source_quality(
    store: Store, source_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one source that still demands action."""
    as_of = validation.resolve_today(today)
    source = energy.get_source(store, source_id)
    summary = energy_reports.source_summary(store, source_id, today=as_of)
    events = energy.source_events(store, source_id)
    grade = guidance.Deductions()
    open_outages = len(summary["open_outages"])  # type: ignore[arg-type]
    grade.deduct(
        25.0 * open_outages,
        f"{open_outages} outage(s) still open against this source",
        when=bool(open_outages),
    )
    grade.deduct(
        15.0,
        f"held in maintenance ({source.status_reason})",
        when=source.status == "maintenance",
    )
    overdue = summary["test_overdue_days"]
    grade.deduct(
        15.0,
        f"generator test {overdue} day(s) overdue",
        when=overdue is not None and int(str(overdue)) > 0,
    )
    grade.deduct(
        10.0,
        "generator never tested on the record",
        when=source.kind == "generator" and source.last_test_date is None,
    )
    grade.deduct(
        10.0,
        f"last generator test failed ({source.last_test_date})",
        when=source.last_test_result == "fail",
    )
    tests = [event for event in events if event.kind == "generator_test"]
    if tests:
        last = tests[0]
        load_percent = validation.percent(last.load_kw, source.rated_capacity_kw)
        grade.deduct(
            5.0,
            f"last test at {load_percent}% of rating, below"
            f" {declarations.ENERGY_TEST_MIN_LOAD_PERCENT}% proven load",
            when=load_percent is not None
            and load_percent < declarations.ENERGY_TEST_MIN_LOAD_PERCENT,
        )
        grade.deduct(
            5.0,
            f"last test ran {last.duration_minutes} minutes, below"
            f" {declarations.ENERGY_TEST_MIN_MINUTES} proven minutes",
            when=last.duration_minutes < declarations.ENERGY_TEST_MIN_MINUTES,
        )
    grade.deduct(
        15.0,
        f"fuel {source.fuel_level_litres} litres at or below low"
        f" level {source.fuel_low_litres}",
        when=bool(summary["fuel_low"]),
    )
    grade.deduct(
        5.0,
        "generator with no fuel low level stated; queue cannot warn",
        when=source.kind == "generator" and source.fuel_low_litres <= 0,
    )
    battery_days = summary["battery_days_to_due"]
    battery_overdue = -int(str(battery_days)) if battery_days is not None else 0
    grade.deduct(
        15.0,
        f"UPS battery {battery_overdue} day(s) past replacement due",
        when=battery_days is not None and int(str(battery_days)) < 0,
    )
    grade.deduct(
        5.0,
        f"UPS battery due within {declarations.ENERGY_BATTERY_WARNING_DAYS} days",
        when=battery_days is not None
        and 0 <= int(str(battery_days)) <= declarations.ENERGY_BATTERY_WARNING_DAYS,
    )
    load_percent: object = summary["latest_load_percent"]
    grade.deduct(
        15.0,
        f"latest load {load_percent}% of rated capacity; overloaded",
        when=load_percent is not None and float(str(load_percent)) > 100.0,
    )
    grade.deduct(
        5.0,
        f"latest load {load_percent}% of rating; headroom thin",
        when=load_percent is not None
        and declarations.ENERGY_LOAD_WARNING_PERCENT < float(str(load_percent)) <= 100.0,
    )
    grade.deduct(
        5.0,
        "no load reading ever recorded; demand unmeasured",
        when=source.live and summary["latest_load_kw"] is None,
    )
    unknown = [
        event
        for event in events
        if event.kind == "outage" and event.status == "closed" and event.cause == "unknown"
    ]
    grade.deduct(
        3.0 * len(unknown),
        f"{len(unknown)} closed outage(s) with unknown cause",
        when=bool(unknown),
    )
    grade.deduct(
        3.0,
        "no location recorded; plant room walk cannot find it",
        when=not source.location,
    )
    grade.deduct(
        3.0,
        "no notes; access, supplier, and quirks unrecorded",
        when=not source.notes,
    )
    return grade.payload(
        "source_code",
        source.code,
        status=source.status,
        kind=source.kind,
        served_zone=source.served_zone,
        rated_capacity_kw=source.rated_capacity_kw,
        open_outages=open_outages,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live source graded, worst first: the call list."""
    demanding = [source for source in energy.list_sources(store, limit=10000) if source.live]
    return guidance.portfolio(store, demanding, source_quality, today=today)


def fuel_delivery_preview(
    store: Store, source_id: int, *, quantity_litres: float
) -> dict[str, object]:
    """Whether a delivery would land, and what stands in its way."""
    source = energy.get_source(store, source_id)
    quantity = validation.require_number(
        "quantity_litres", quantity_litres, minimum=0.0, maximum=1000000.0
    )
    blockers = energy.fuel_delivery_blockers(store, source_id, quantity_litres=quantity)
    level_after = round(source.fuel_level_litres + quantity, 3)
    return {
        "source_code": source.code,
        "kind": source.kind,
        "status": source.status,
        "quantity_litres": quantity,
        "fuel_level_litres": source.fuel_level_litres,
        "fuel_capacity_litres": source.fuel_capacity_litres,
        "headroom_litres": source.fuel_headroom_litres,
        "level_after_litres": level_after if not blockers else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def fuel_use_preview(store: Store, source_id: int, *, quantity_litres: float) -> dict[str, object]:
    """Whether a fuel draw would land without going negative."""
    source = energy.get_source(store, source_id)
    quantity = validation.require_number(
        "quantity_litres", quantity_litres, minimum=0.0, maximum=1000000.0
    )
    blockers = energy.fuel_use_blockers(store, source_id, quantity_litres=quantity)
    level_after = round(source.fuel_level_litres - quantity, 3)
    return {
        "source_code": source.code,
        "kind": source.kind,
        "status": source.status,
        "quantity_litres": quantity,
        "fuel_level_litres": source.fuel_level_litres,
        "level_after_litres": level_after if not blockers else None,
        "would_empty": not blockers and level_after <= 0,
        "ready": not blockers,
        "blockers": blockers,
    }


def outage_close_preview(
    store: Store,
    event_id: int,
    *,
    cause: str = "",
    restored_date: str | datetime.date | None = None,
    restored_time: str = "",
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether an outage closure would land, gate checked in advance."""
    as_of = validation.resolve_today(today)
    event = energy.get_event(store, event_id)
    source = energy.get_source(store, event.source_id)
    stated_date = restored_date
    if stated_date is None and restored_time:
        stated_date = as_of
    blockers = energy.outage_close_blockers(
        store,
        event_id,
        cause=cause,
        restored_date=stated_date,
        restored_time=restored_time,
        today=as_of,
    )
    return {
        "code": event.code,
        "source_code": source.code,
        "status": event.status,
        "started_date": event.event_date.isoformat(),
        "started_time": event.event_time,
        "age_days": (as_of - event.event_date).days,
        "cause": cause or None,
        "restored_date": str(stated_date) if stated_date else None,
        "restored_time": restored_time or None,
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the energy reports."""
    return {
        "test_interval_days": declarations.ENERGY_TEST_INTERVAL_DAYS,
        "test_warning_days": declarations.ENERGY_TEST_WARNING_DAYS,
        "test_min_minutes": declarations.ENERGY_TEST_MIN_MINUTES,
        "test_min_load_percent": declarations.ENERGY_TEST_MIN_LOAD_PERCENT,
        "battery_life_days": declarations.ENERGY_BATTERY_LIFE_DAYS,
        "battery_warning_days": declarations.ENERGY_BATTERY_WARNING_DAYS,
        "outage_stale_days": declarations.ENERGY_OUTAGE_STALE_DAYS,
        "load_warning_percent": declarations.ENERGY_LOAD_WARNING_PERCENT,
        "thresholds": {
            "fuel_low": "live generator level at or below a stated low level",
            "test_overdue": "due date before today; due today is due-soon",
            "battery_due": "due inside the warning window, overdue included",
            "overloaded": "latest load reading above rated capacity",
            "queue_order": "oldest outage first, zone rank breaking ties",
        },
        "notes": [
            "Kind decides the clocks a source carries.",
            "A test is load, duration, and result together.",
            "A failed test takes the generator into maintenance.",
            "A pass from maintenance returns it to service.",
            "An outage closes only with cause and restored time.",
            "Unknown cause is stated plainly, never left blank.",
            "One open outage per source, always.",
            "Fuel stock cannot go negative or exceed the tank.",
            "Deliveries check headroom before they land.",
            "UPS batteries replace on a clock, not on failure.",
            "Retired plant records nothing new.",
            "Overload readings are recorded, then flagged.",
            "A source never read is a finding, not a zero.",
            "Fuel totals never sum across fuel types.",
            "Never-tested generators are due from registration.",
            "Previews name blockers with the operations' own logic.",
        ],
    }


__all__ = [
    "briefing",
    "checklist",
    "frequently_asked",
    "fuel_delivery_preview",
    "fuel_use_preview",
    "glossary",
    "method_notes",
    "outage_close_preview",
    "portfolio_quality",
    "source_briefing",
    "source_quality",
]
