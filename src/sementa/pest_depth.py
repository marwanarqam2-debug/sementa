"""Pest depth: briefings, quality grades, and rehearsals.

Reports list queues; this module reads them the way a store
manager speaks in a meeting and grades how well each trap and
chamber is actually being watched. A trap can exist on paper
while its lure is dead, its checks overdue, and its position
label useless to a new checker -- quality grading prices those
failures in points so the fix list orders itself. Previews
rehearse the two consequential moves, starting a treatment and
recording a check that escalates or retires, naming blockers
before anything is written.

Grading follows evidence, not effort. An active trap never read
scores worse than one read late, because the chamber has had no
watch at all. An expired lure costs more than one expiring
soon, and both cost more than a missing note. A chamber with no
active trap cannot grade well however clean its history looks:
absence of readings is the finding. Closed traps are history
and grade clean, since grading them would keep punishing a
register for decisions already taken and recorded.
"""

import datetime

from sementa import declarations, guidance, pest, pest_guidance, pest_reports, validation
from sementa.chambers import get_chamber
from sementa.store import Store

checklist = pest_guidance.checklist
glossary = pest_guidance.glossary
frequently_asked = pest_guidance.frequently_asked


def store_briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The whole store's pest standing as a manager reads it."""
    as_of = validation.resolve_today(today)
    dashboard = pest_reports.pest_dashboard(store, today=as_of)
    risk = pest_reports.chamber_risk_ranking(store, today=as_of)
    occupied = dashboard["chambers_under_treatment"]
    return {
        "as_of": as_of.isoformat(),
        "healthy": dashboard["healthy"],
        "attention": dashboard["attention"],
        "traps_by_status": dashboard["traps_by_status"],
        "treatments_by_status": dashboard["treatments_by_status"],
        "chambers_under_treatment": occupied,
        "riskiest_chambers": risk[:5],
        "reading": _store_reading(dashboard, risk),
    }


def _store_reading(dashboard: dict[str, object], risk: list[dict[str, object]]) -> str:
    escalated = dashboard["escalated_traps"]
    overdue = dashboard["overdue_checks"]
    if isinstance(escalated, list) and escalated:
        first = escalated[0]
        return (
            f"trap {first['trap_code']} in chamber {first['chamber_code']} last caught"
            f" {first['latest_catch']}; answer that reading before routine rounds"
        )
    if isinstance(overdue, list) and overdue:
        return f"{len(overdue)} trap(s) unread past the interval; silence is not clearance"
    if risk and int(str(risk[0]["risk_score"])) > 0:
        return (
            f"no escalation standing; chamber {risk[0]['chamber_code']} carries the"
            " highest residual risk -- see its findings"
        )
    return "every chamber monitored and reading clear; keep the monthly round"


def chamber_briefing(
    store: Store, chamber_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One chamber: level, traps, treatment history, next actions."""
    as_of = validation.resolve_today(today)
    level = pest.chamber_infestation_level(store, chamber_id, today=as_of)
    history = pest_reports.treatment_history(store, chamber_id, today=as_of)
    traps = pest.list_traps(store, chamber_id=chamber_id, limit=10000)
    actions: list[str] = []
    if level["level"] == "unmonitored":
        actions.append("install or read traps; this chamber currently proves nothing")
    if level["level"] == "escalated":
        actions.append("inspect neighbouring lots and plan a treatment")
    if history["running_treatment"]:
        actions.append(
            f"treatment {history['running_treatment']} running; keep seed out"
            " until its clearance date"
        )
    if history["clearance_pending_until"]:
        actions.append(f"seed returns on or after {history['clearance_pending_until']}")
    return {
        **level,
        "traps": [trap.as_dict() for trap in traps],
        "treatment_history": history,
        "next_actions": actions or ["keep the monthly check round"],
        "reading": (
            f"chamber {level['chamber_code']} is {level['level']}:"
            f" {level['traps_read']} of {level['active_traps']} active trap(s) read,"
            f" worst latest catch {level['worst_latest_catch']}"
        ),
    }


def trap_quality(
    store: Store, trap_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit grade for one trap's watching discipline, with reasons."""
    as_of = validation.resolve_today(today)
    trap = pest.get_trap(store, trap_id)
    chamber = get_chamber(store, trap.chamber_id)
    grade = guidance.Deductions()
    if not trap.is_active:
        return grade.payload("trap_code", trap.code, status=trap.status)
    check = pest.latest_check(store, trap_id)
    anchor = check.checked_date if check is not None else trap.installed_date
    silence = (as_of - anchor).days
    lure = trap.lure_expires_date
    grade.deduct_all(
        [
            (35.0, f"installed {trap.installed_date} and never read", check is None),
            (
                25.0,
                f"last read {silence} days ago, past the monthly interval",
                check is not None and silence > declarations.PEST_CHECK_INTERVAL_DAYS,
            ),
            (30.0, f"lure expired {lure}; blanks are silence", lure is not None and lure < as_of),
            (
                10.0,
                f"lure expires {lure}; queue the swap",
                lure is not None
                and as_of <= lure
                and (lure - as_of).days <= declarations.PEST_LURE_WARNING_DAYS,
            ),
            (
                20.0,
                "pheromone trap with no lure expiry recorded",
                lure is None and trap.trap_type == "pheromone",
            ),
            (
                15.0,
                f"latest catch {check.catch_count if check else 0} stands at escalation",
                check is not None and check.escalates,
            ),
            (
                5.0,
                "latest catch unidentified; keep a specimen next round",
                check is not None and check.catch_count > 0 and not check.species_identified,
            ),
            (5.0, "no notes; siting reasoning unrecorded", not trap.notes),
        ]
    )
    return grade.payload(
        "trap_code",
        trap.code,
        status=trap.status,
        chamber_code=chamber.code,
        days_since_reading=silence,
        latest_catch=check.catch_count if check is not None else None,
    )


def chamber_quality(
    store: Store, chamber_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit grade for one chamber's monitoring, traps included."""
    as_of = validation.resolve_today(today)
    chamber = get_chamber(store, chamber_id)
    level = pest.chamber_infestation_level(store, chamber_id, today=as_of)
    traps = pest.list_traps(store, chamber_id=chamber_id, status="active", limit=10000)
    grade = guidance.Deductions()
    if chamber.status == "decommissioned":
        return grade.payload("chamber_code", chamber.code, status=chamber.status)
    weak = [
        row
        for row in (trap_quality(store, trap.id, today=as_of) for trap in traps)
        if float(str(row["score"])) < 75.0
    ]
    grade.deduct_all(
        [
            (45.0, "no active trap; the chamber is unexamined", not traps),
            (
                35.0,
                "traps installed but none ever read",
                bool(traps) and level["level"] == "unmonitored",
            ),
            (
                30.0,
                f"worst latest catch {level['worst_latest_catch']} at escalation",
                level["level"] == "escalated",
            ),
            (
                15.0,
                f"worst latest catch {level['worst_latest_catch']} in watch band",
                level["level"] == "watch",
            ),
            (
                min(20.0, 5.0 * len(weak)),
                "weak traps: " + ", ".join(str(row["trap_code"]) for row in weak),
                bool(weak),
            ),
        ]
    )
    return grade.payload(
        "chamber_code",
        chamber.code,
        status=chamber.status,
        level=level["level"],
        active_traps=len(traps),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every active trap graded, worst first: the fix list."""
    return guidance.portfolio(
        store,
        pest.list_traps(store, status="active", limit=10000),
        trap_quality,
        today=today,
    )


def treatment_preview(
    store: Store,
    *,
    chamber_id: int,
    treatment_type: str,
    planned_date: str | datetime.date | None = None,
    operator: str = "",
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a treatment could start in this chamber, writing nothing.

    Answers the overlap question and the chamber-state question
    together, because a plan that is legal in an empty chamber
    and impossible in an occupied one is the usual surprise.
    """
    as_of = validation.resolve_today(today)
    chamber = get_chamber(store, chamber_id)
    kind = validation.require_choice(
        "treatment_type", treatment_type, declarations.PEST_TREATMENT_TYPES
    )
    planned = validation.parse_date("planned_date", planned_date) if planned_date else as_of
    running = pest.running_treatment(store, chamber_id)
    level = pest.chamber_infestation_level(store, chamber_id, today=as_of)
    blockers: list[str] = []
    if chamber.status == "decommissioned":
        blockers.append(f"chamber {chamber.code} is decommissioned")
    if running is not None:
        blockers.append(
            f"treatment {running.code} ({running.treatment_type}) already runs"
            f" in chamber {chamber.code} since {running.started_date}"
        )
    if kind in declarations.PEST_OPERATOR_REQUIRED_TYPES and not operator.strip():
        blockers.append(f"{kind} needs a named operator on the plan")
    return {
        "chamber_code": chamber.code,
        "chamber_status": chamber.status,
        "treatment_type": kind,
        "planned_date": planned.isoformat(),
        "infestation_level": level["level"],
        "worst_latest_catch": level["worst_latest_catch"],
        "active_traps": level["active_traps"],
        "running_treatment": running.code if running is not None else None,
        "would_overlap": running is not None,
        "blockers": blockers,
        "reading": (
            "treatment could be planned and started as previewed"
            if not blockers
            else "treatment would refuse: " + "; ".join(blockers)
        ),
    }


def check_preview(
    store: Store,
    trap_id: int,
    *,
    catch_count: int,
    action: str = "none",
    today: datetime.date | None = None,
) -> dict[str, object]:
    """What recording this reading would do, before it is recorded."""
    as_of = validation.resolve_today(today)
    trap = pest.get_trap(store, trap_id)
    chamber = get_chamber(store, trap.chamber_id)
    count = validation.require_int("catch_count", catch_count, minimum=0)
    decided = validation.require_choice("action", action, declarations.PEST_CHECK_ACTIONS)
    blockers: list[str] = []
    if not trap.is_active:
        blockers.append(f"trap {trap.code} is {trap.status}; only active traps are checked")
    if decided == "replace_lure":
        blockers.append("replace_lure needs the new lure_expires_date at recording")
    if decided == "retire_trap":
        blockers.append("retire_trap needs a reason at recording")
    escalates = count >= declarations.PEST_ESCALATION_CATCH
    return {
        "trap_code": trap.code,
        "chamber_code": chamber.code,
        "as_of": as_of.isoformat(),
        "catch_count": count,
        "action": decided,
        "escalates": escalates,
        "level_after": (
            "escalated"
            if escalates
            else "watch"
            if count >= declarations.PEST_WATCH_CATCH
            else "low"
            if count > 0
            else "clear"
        ),
        "trap_status_after": "retired" if decided == "retire_trap" else trap.status,
        "blockers": blockers,
        "reading": (
            f"catch {count} would flag trap {trap.code} at escalation"
            if escalates and not blockers
            else "check would land as previewed"
            if not blockers
            else "check needs more at recording: " + "; ".join(blockers)
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the pest reports."""
    return {
        "escalation_catch": declarations.PEST_ESCALATION_CATCH,
        "watch_catch": declarations.PEST_WATCH_CATCH,
        "check_interval_days": declarations.PEST_CHECK_INTERVAL_DAYS,
        "lure_warning_days": declarations.PEST_LURE_WARNING_DAYS,
        "thresholds": {
            "escalated": f"latest catch at or above {declarations.PEST_ESCALATION_CATCH}",
            "watch": f"latest catch at or above {declarations.PEST_WATCH_CATCH}",
            "overdue": f"unread past {declarations.PEST_CHECK_INTERVAL_DAYS} days",
            "lure_queue": f"expiry within {declarations.PEST_LURE_WARNING_DAYS} days",
            "level": "each active trap's latest check only, never an average",
        },
        "notes": [
            "A high catch is recorded and flagged, never refused at entry.",
            "Blanks through expired lures are silence, not clearance.",
            "Overdue clocks start at installation for never-read traps.",
            "Hotspots rank by mean per check beside the raw total.",
            "Unidentified catches keep their own tally line.",
            "One chamber runs one treatment at a time, schema included.",
            "Seed returns after clearance, not after completion.",
            "Fumigation and anoxia plans name their operator up front.",
            "Lost and retired traps are different audit stories.",
            "A replacement device is a new trap with its own history.",
            "Unmonitored chambers score as risk, not as safety.",
            "Escalation clears when a later check reads lower.",
            "Lure replacement rides on the check that found it spent.",
            "Maintenance chambers accept traps and treatments alike.",
            "Decommissioned chambers accept neither.",
            "Species attribution assigns a check's catch to its named species.",
            "Risk points order work; findings say what the work is.",
            "Quality grades watching discipline, not insect absence.",
            "Previews write nothing and name their blockers first.",
            "Planned treatments past their date unstarted are flagged.",
            "Trap age bands separate fresh hardware from coasting devices.",
            "Never-read share per age band exposes forgotten traps.",
            "Coverage counts monitored chambers, not installed traps.",
            "Chamber type grouping shows where blindness concentrates.",
            "Lure warning windows queue swaps before blanks go silent.",
            "Species tallies attribute whole catches to named species.",
            "Treatment history states clearance pending until the date.",
            "Risk scores price unmonitored chambers above small catches.",
            "Check previews rehearse escalation without recording a catch.",
            "Treatment previews name overlap and operator blockers first.",
            "Retired and lost traps leave active reports, not history.",
            "Monthly trend buckets by checked date, never entry date.",
            "Trap-age bands use installed date, not first check.",
            "Escalated latest counts read the newest check only.",
            "Coverage share rounds to one decimal for reporting.",
            "Unmonitored codes list chambers, not trap positions.",
            "Hotspot means divide by checks, not by traps.",
            "Species tally keeps unidentified catches visible.",
            "Overdue means strictly past due: anchor plus thirty days is "
            "the due date, and a trap read on that day is on time; the "
            "queue sorts longest silence first.",
            "The lure queue keeps already-expired lures listed and flagged "
            "beside those expiring inside the window, sorted by expiry "
            "date, because expired traps are still read.",
            "A chamber level reads the worst latest catch, never an "
            "average, and reports total latest catch beside it; traps "
            "installed but unread leave the level unmonitored.",
            "Hotspots default to a ninety-day window bounded by checked "
            "date on both ends, and count escalated checks inside the "
            "window beside total and worst catch.",
            "Species tally denominators are checks and distinct chambers; "
            "the unidentified line counts only checks with a catch above "
            "zero and no species named.",
            "Seed may return when no treatment is running and either none "
            "ever completed or today has reached the last clearance date; a "
            "merely planned treatment blocks nothing.",
            "Chamber quality deducts forty-five with no active trap, "
            "thirty-five when none was ever read, thirty at escalation and "
            "fifteen at watch, plus five per weak trap scoring under "
            "seventy-five, capped at twenty; decommissioned chambers grade "
            "clean.",
            "Trap quality deducts thirty-five for never read, thirty for an "
            "expired lure, twenty-five for overdue, twenty for a pheromone "
            "trap with no expiry, and grades closed traps clean because "
            "they are history, not neglect.",
            "Trap age bands split at ninety days, one year, and three years "
            "from the installed date, each reporting never-read share and "
            "escalated-latest count within the band.",
            "Check preview derives its level from the hypothetical count "
            "alone, not the chamber's other traps, and names companion- "
            "field blockers before anything is recorded.",
            "A trap nobody can reach is a trap nobody reads; siting is a "
            "rota decision as much as an entomological one.",
            "Perimeter traps read the pressure outside the door, so a "
            "summer surge is forecast before it is a vault problem.",
            "Counting in grid sections turns a heavy card from an estimate "
            "into evidence a second checker can recount.",
            "Parasitoid wasps are witnesses, not defendants: they testify "
            "that a host population is feeding nearby.",
            "Packaging reinfests cleaned shelves faster than seed does; "
            "cardboard and pallets belong in every inspection.",
            "Exposure clocks start at the seed core, not at the switch; air "
            "temperature is a promise, core temperature is the treatment.",
            "An emergence jar of treated seed, held warm and watched, "
            "catches survivors while they are still a sample and not a "
            "chamber.",
            "Time-to-rebound separates treatments that cleared from "
            "treatments that merely paused the population.",
            "A register hold without a physical tag relies on every "
            "colleague reading the register before touching the packet.",
            "Building changes invalidate trap maps silently; new racking "
            "and moved benches deserve a fresh siting walk.",
        ],
    }


__all__ = [
    "chamber_briefing",
    "chamber_quality",
    "check_preview",
    "checklist",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "store_briefing",
    "trap_quality",
    "treatment_preview",
]
