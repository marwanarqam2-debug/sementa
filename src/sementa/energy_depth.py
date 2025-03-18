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
    latest_load: object = summary["latest_load_percent"]
    grade.deduct(
        15.0,
        f"latest load {latest_load}% of rated capacity; overloaded",
        when=latest_load is not None and float(str(latest_load)) > 100.0,
    )
    grade.deduct(
        5.0,
        f"latest load {latest_load}% of rating; headroom thin",
        when=latest_load is not None
        and declarations.ENERGY_LOAD_WARNING_PERCENT < float(str(latest_load)) <= 100.0,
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


def _fuel_preview(
    store: Store, source_id: int, quantity_litres: float, *, delivery: bool
) -> dict[str, object]:
    """Shared fuel delivery/use preview reading."""
    source = energy.get_source(store, source_id)
    quantity = validation.require_number(
        "quantity_litres", quantity_litres, minimum=0.0, maximum=1000000.0
    )
    blockers = (
        energy.fuel_delivery_blockers(store, source_id, quantity_litres=quantity)
        if delivery
        else energy.fuel_use_blockers(store, source_id, quantity_litres=quantity)
    )
    delta = quantity if delivery else -quantity
    level_after = round(source.fuel_level_litres + delta, 3)
    row: dict[str, object] = {
        "source_code": source.code,
        "kind": source.kind,
        "status": source.status,
        "quantity_litres": quantity,
        "fuel_level_litres": source.fuel_level_litres,
        "level_after_litres": level_after if not blockers else None,
        "ready": not blockers,
        "blockers": blockers,
    }
    if delivery:
        row["fuel_capacity_litres"] = source.fuel_capacity_litres
        row["headroom_litres"] = source.fuel_headroom_litres
    else:
        row["would_empty"] = not blockers and level_after <= 0
    return row


def fuel_delivery_preview(
    store: Store, source_id: int, *, quantity_litres: float
) -> dict[str, object]:
    """Whether a delivery would land, and what stands in its way."""
    return _fuel_preview(store, source_id, quantity_litres, delivery=True)


def fuel_use_preview(store: Store, source_id: int, *, quantity_litres: float) -> dict[str, object]:
    """Whether a fuel draw would land without going negative."""
    return _fuel_preview(store, source_id, quantity_litres, delivery=False)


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
            "Rated capacity comes from the plate, not brochures.",
            "Served zone names the vault actually fed.",
            "Fuel type, tank capacity, and low level state together.",
            "Battery installed and due dates travel as a pair.",
            "Location notes carry access quirks for night staff.",
            "Fuel-low queues read before deliveries are booked.",
            "Tank headroom checks precede every order.",
            "Supplier references accompany every delivery.",
            "Fuel use books the day it burns.",
            "Delivered minus burned reconciles monthly.",
            "Stored fuel rotates before it ages.",
            "Monthly tests run under real load.",
            "Fifteen minutes proves a compressor cycle.",
            "Load banks book when due queues name them.",
            "Unloaded diesel exercise proves nothing.",
            "Outages open when power is lost, timed.",
            "Generator start and vault load confirm first.",
            "Fuel level watches against outage length.",
            "Stale open outages review every morning.",
            "Battery queues read quarterly, orders early.",
            "Transfer tests follow battery swaps under load.",
            "Spent batteries leave by licensed routes.",
            "Load readings keep a stated cadence and hour.",
            "Eighty-five percent of rating warns early.",
            "Capacity plans from readings, not nameplates.",
            "Clock horizons group tests and batteries by month.",
            "Outage trends count open beside closed.",
            "Cause rankings need closed outages only.",
            "Zone resilience reads thinnest cover first.",
            "Fuel balance nets delivered against burned.",
            "Grid capacity never substitutes generator proof.",
            "Solar contribution varies with season and weather.",
            "UPS bridging time protects vault controls.",
            "Maintenance holds name reasons on record.",
            "Retirement refuses while outages stay open.",
            "Clock events record in chronological order.",
            "Nameplate photographs anchor registration evidence.",
            "Access keys and alarm codes have stated homes.",
            "Exhaust and ventilation constrain plant placement.",
            "Spare parts held for plant are registered.",
            "Warranty and service dates travel with sources.",
            "Auto-start wiring tests prove the claim.",
            "Source codes label the plant itself.",
            "Noise limits shape test scheduling windows.",
            "Flood risk records at every plant location.",
            "Fire suppression covers the plant room.",
            "Manual start procedures have stated locations.",
            "Tank dips verify gauges monthly.",
            "Fuel quality tests stored diesel annually.",
            "Delivery hoses and spill kits stay ready.",
            "Fuel prices record for annual budgeting.",
            "Tank vents and breathers check quarterly.",
            "Bunds inspect for rainwater and leaks.",
            "Fuel types label tank and filler alike.",
            "Absorbent pads sit beside filler points.",
            "Burn rates review after long outages.",
            "Holiday shutdowns order fuel in advance.",
            "Supplier invoices reconcile with deliveries.",
            "Fuel polishing records when performed.",
            "Engines warm before load banks apply.",
            "Coolant and oil check with every test.",
            "Exhaust colour watches under load.",
            "Battery chargers check after tests.",
            "Transfer switches exercise during tests.",
            "Ambient temperature records at test time.",
            "Belts and hoses inspect after running.",
            "Vault teams notify before test windows.",
            "Alarms raised during tests record plainly.",
            "Cool-down runs precede shutdown.",
            "Test sheets file with event records.",
            "Next tests schedule before leaving plant.",
            "Freezer temperatures watch during outages.",
            "Generator start times log separately.",
            "Fuel rations when outages extend overnight.",
            "UPS load shedding priorities are stated.",
            "Utility reference numbers record on outages.",
            "Battery discharge watches during bridging.",
            "Torches and keys wait at plant doors.",
            "Restored supply stability confirms before closure.",
            "Controllers and clocks check after restoration.",
            "Vault alarms review after every outage.",
            "Outage causes debrief within a week.",
            "Battery brands and capacities record at swaps.",
            "Terminal torque follows manufacturer specification.",
            "Battery install dates label the casing.",
            "UPS fans and filters check quarterly.",
            "Battery temperature monitors in hot rooms.",
            "Spare battery sets guard critical UPS units.",
            "Alarm tests reach duty staff phones.",
            "Runtime records at current vault load.",
            "Cables inspect for heat discolouration.",
            "Bypass switches prove operation annually.",
            "Spent battery disposal keeps paperwork.",
            "Replacement orders land inside warning windows.",
            "Due dates verify reset after replacement.",
            "Load readings take at peak vault demand.",
            "Power factor records where meters show it.",
            "Zones compare before freezers are added.",
            "Phase balance checks on three-phase feeds.",
            "Solar output logs beside grid import.",
            "Load growth reviews each season.",
            "Generator sizing covers motor starts.",
            "UPS load watches after equipment additions.",
            "Demand charges read from utility bills.",
            "Capacity plans for harvest intake peaks.",
            "Single points of failure flag by zone.",
            "Load shedding tests under controlled conditions.",
            "Capacity headroom summarises annually.",
            "Earthing arrangements confirm at registration.",
            "Protection settings record where known.",
            "Cable routes feeding zones are mapped.",
            "Isolation points label clearly in plant rooms.",
            "Commissioning dates record for new plant.",
            "Fuel caps seal against rain ingress.",
            "Tank calibration charts have stated locations.",
            "Filler neck threads inspect monthly.",
            "Overfill alarms prove operation yearly.",
            "Fuel logs live beside their tanks.",
            "Starting battery voltage checks before tests.",
            "Oil pressure records under load.",
            "Coolant temperature stabilises before readings.",
            "Exhaust joints inspect for leaks.",
            "Auto-start returns to standby after tests.",
            "Zones losing supply record on outages.",
            "Drying room humidity watches during outages.",
            "Seed lots protect from temperature swings.",
            "Utility restoration estimates log with outages.",
            "Alarms clear and confirm after restoration.",
            "UPS display alarms check weekly.",
            "Battery impedance measures where equipment allows.",
            "Ventilation confirms around battery racks.",
            "Replacement batteries store charged and ready.",
            "Spent batteries label awaiting disposal.",
            "Load by zone records monthly.",
            "Neutral currents check on balanced feeds.",
            "Solar yield reviews against season.",
            "Capacity confirms before new equipment lands.",
            "Headroom summarises for management quarterly.",
            "Generator proof outranks solar contribution.",
            "Bridging time protects vault controls.",
            "Maintenance reasons state on record.",
            "Retirement refuses with open outages.",
            "Fuel drift reconciles delivered minus burned.",
            "Test clocks group by due month.",
            "Battery clocks group beside test clocks.",
            "Outage causes rank only when closed.",
            "Zone cover thinnest first demands action.",
            "Fuel balance nets by event year.",
            "Load warnings precede overload findings.",
            "Never-read sources are findings, not zeros.",
            "Retired plant history stays readable.",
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
