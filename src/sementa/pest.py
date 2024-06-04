"""Storage pest management: traps, their readings, and treatments.

Stored-seed insects work quietly inside packets while every lot
record reads available, so this module is the register that
watches for them. A trap is a device at a findable position aimed
at a named pest; its code belongs to that physical device for
life, and a replacement is a new trap, so a catch series never
silently continues across hardware. A check is one dated reading
-- count, checker, species if identified, decision taken -- and
only lands on an active trap, never before installation and
never in the future. A treatment is a chamber-level intervention
with a planned date, a start, a completion, and a clearance
date; seed returns after clearance, not completion, because
fumigant and low-oxygen air needs its airing time.

A catch at or above the escalation threshold is recorded, never
refused: the number is the evidence a response is argued from,
and rejecting it would teach checkers to write smaller numbers.
Flagging belongs to reports. Lure replacement and retirement
ride on a check because the checker at the trap knows the lure
is spent. One chamber runs one treatment at a time, in the
schema as well as here. Decommissioned chambers take neither
traps nor treatments; maintenance chambers take both, since
maintenance is when traps move and harbourages get cleaned.
"""

import datetime

from sementa import declarations, validation
from sementa.chambers import Chamber, get_chamber, require_live_chamber
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class PestTrap(TimestampedRecord):
    """One placed device watching one chamber position for one pest."""

    code: str
    chamber_id: int
    trap_type: str
    target_pest: str
    position_label: str
    installed_date: datetime.date
    lure_expires_date: datetime.date | None
    status: str
    closed_reason: str
    notes: str

    @property
    def is_active(self) -> bool:
        return self.status == "active"

    @property
    def uses_lure(self) -> bool:
        """Whether this device carries a dated attractant at all."""
        return self.lure_expires_date is not None

    DERIVED = ("is_active", "uses_lure")


class TrapCheck(TimestampedRecord):
    """One dated reading of one trap, with the checker's decision."""

    trap_id: int
    checked_date: datetime.date
    checker: str
    catch_count: int
    species_identified: str
    action: str
    notes: str

    @property
    def escalates(self) -> bool:
        """At or above the catch that stops being routine monitoring."""
        return self.catch_count >= declarations.PEST_ESCALATION_CATCH

    @property
    def blank(self) -> bool:
        return self.catch_count == 0

    DERIVED = ("escalates", "blank")


class PestTreatment(TimestampedRecord):
    """One intervention against one chamber, planned to clearance."""

    code: str
    chamber_id: int
    treatment_type: str
    target_pest: str
    status: str
    planned_date: datetime.date
    started_date: datetime.date | None
    completed_date: datetime.date | None
    clearance_date: datetime.date | None
    operator: str
    reason: str
    closed_reason: str
    notes: str

    @property
    def is_open(self) -> bool:
        return self.status in ("planned", "in_progress")

    @property
    def is_running(self) -> bool:
        return self.status == "in_progress"

    @property
    def airing_days(self) -> int | None:
        """Completion-to-clearance gap; None until both dates exist."""
        if self.completed_date is None or self.clearance_date is None:
            return None
        return (self.clearance_date - self.completed_date).days

    DERIVED = ("is_open", "is_running", "airing_days")


get_trap = make_getter("pest_traps", "pest trap", PestTrap)
get_trap_by_code = make_code_getter("pest_traps", "pest trap", PestTrap)
list_traps = make_lister(
    "pest_traps",
    PestTrap,
    "chamber_id, code, id",
    {
        "status": declarations.PEST_TRAP_STATUSES,
        "trap_type": declarations.PEST_TRAP_TYPES,
        "chamber_id": None,
    },
)
get_check = make_getter("trap_checks", "trap check", TrapCheck)
list_checks = make_child_lister(
    "trap_checks", TrapCheck, "pest_traps", "pest trap", "trap_id", "checked_date DESC, id DESC"
)
get_treatment = make_getter("pest_treatments", "pest treatment", PestTreatment)
get_treatment_by_code = make_code_getter("pest_treatments", "pest treatment", PestTreatment)
list_treatments = make_lister(
    "pest_treatments",
    PestTreatment,
    "planned_date, code, id",
    {
        "status": declarations.PEST_TREATMENT_STATUSES,
        "treatment_type": declarations.PEST_TREATMENT_TYPES,
        "chamber_id": None,
    },
)


@transactional
def install_trap(
    store: Store,
    *,
    code: str,
    chamber_id: int,
    trap_type: str,
    target_pest: str,
    position_label: str,
    installed_date: str | datetime.date | None = None,
    lure_expires_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> PestTrap:
    """Place a trap in a live chamber, lure expiry after installation."""
    chamber = require_live_chamber(store, chamber_id, "and takes no new traps")
    installed = (
        validation.parse_past_date("installed_date", installed_date, today)
        if installed_date is not None
        else validation.resolve_today(today)
    )
    lure = validation.optional_date("lure_expires_date", lure_expires_date)
    if lure is not None and lure <= installed:
        raise ValidationError(
            f"lure_expires_date {lure} must fall after installed_date {installed};"
            " a lure already spent on day one watches nothing"
        )
    values = validation.field_values(
        "trap_type@PEST_TRAP_TYPES target_pest:text160 position_label:text160 notes:opt",
        trap_type=trap_type,
        target_pest=target_pest,
        position_label=position_label,
        notes=notes,
    )
    row = {
        **values,
        "chamber_id": chamber.id,
        "status": "active",
        "closed_reason": "",
        "installed_date": installed.isoformat(),
        "lure_expires_date": lure.isoformat() if lure else None,
    }
    trap_id = store.create_coded_record(
        "pest_traps", code, row, "pest trap", "pest.trap", "pest_trap"
    )
    return get_trap(store, trap_id)


def _close_trap(store: Store, trap: PestTrap, target: str, reason: str) -> PestTrap:
    """Retire or lose one trap, reason kept with the closing."""
    cleaned = validation.require_reason(reason)
    store.transition_record(
        "pest_traps",
        trap,
        target,
        declarations.PEST_TRAP_TRANSITIONS,
        label="pest trap",
        action=f"pest.trap_{target}",
        entity="pest_trap",
        detail=cleaned,
        extra={"closed_reason": cleaned},
    )
    return get_trap(store, trap.id)


@transactional
def retire_trap(store: Store, trap_id: int, *, reason: str) -> PestTrap:
    """Take a trap out of service deliberately, reason on record."""
    return _close_trap(store, get_trap(store, trap_id), "retired", reason)


@transactional
def lose_trap(store: Store, trap_id: int, *, reason: str) -> PestTrap:
    """Mark a trap not found at its position; the gap stays visible."""
    return _close_trap(store, get_trap(store, trap_id), "lost", reason)


def latest_check(store: Store, trap_id: int) -> TrapCheck | None:
    """The most recent reading of one trap, or None if never read."""
    get_trap(store, trap_id)
    row = store.fetch_one(
        "SELECT id FROM trap_checks WHERE trap_id = ?"
        " ORDER BY checked_date DESC, id DESC LIMIT 1",
        (trap_id,),
    )
    return get_check(store, int(row["id"])) if row is not None else None


@transactional
def record_check(
    store: Store,
    trap_id: int,
    *,
    checker: str,
    catch_count: int,
    checked_date: str | datetime.date | None = None,
    species_identified: str = "",
    action: str = "none",
    lure_expires_date: str | datetime.date | None = None,
    reason: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> TrapCheck:
    """Read one active trap; lure swaps and retirement ride along.

    ``replace_lure`` needs the new expiry and moves it onto the
    trap in the same transaction; ``retire_trap`` closes the trap
    with ``reason`` (or the notes, if that is where the checker
    wrote it). Passing either companion value with an action that
    does not use it is refused rather than silently dropped.
    """
    trap = get_trap(store, trap_id)
    if not trap.is_active:
        raise RuleRefusedError(f"trap {trap.code} is {trap.status}; only active traps check")
    checked = (
        validation.parse_past_date("checked_date", checked_date, today)
        if checked_date is not None
        else validation.resolve_today(today)
    )
    if checked < trap.installed_date:
        raise ValidationError(
            f"checked_date {checked} predates trap {trap.code}"
            f" installed_date {trap.installed_date}"
        )
    values = validation.field_values(
        "checker:text120 catch_count:int0 species_identified:opt160"
        " action@PEST_CHECK_ACTIONS notes:opt",
        checker=checker,
        catch_count=catch_count,
        species_identified=species_identified,
        action=action,
        notes=notes,
    )
    lure = validation.optional_date("lure_expires_date", lure_expires_date)
    if values["action"] == "replace_lure":
        if lure is None:
            raise ValidationError("action replace_lure needs lure_expires_date for the new lure")
        if lure <= checked:
            raise ValidationError(
                f"lure_expires_date {lure} must fall after checked_date {checked}"
            )
    elif lure is not None:
        raise ValidationError("lure_expires_date only applies with action replace_lure")
    closing = ""
    if values["action"] == "retire_trap":
        closing = validation.require_reason(reason or str(values["notes"]))
    elif reason.strip():
        raise ValidationError("reason only applies with action retire_trap")
    check_id = store.create_record(
        "trap_checks",
        {**values, "trap_id": trap.id, "checked_date": checked.isoformat()},
        "pest.check",
        "trap_check",
        f"trap={trap.code} catch={values['catch_count']} action={values['action']}",
    )
    if lure is not None:
        store.execute(
            "UPDATE pest_traps SET lure_expires_date = ? WHERE id = ?", (lure.isoformat(), trap.id)
        )
        store.audit("pest.lure_replaced", "pest_trap", trap.id, f"lure_expires={lure}")
    if closing:
        _close_trap(store, trap, "retired", closing)
    return get_check(store, check_id)


def running_treatment(store: Store, chamber_id: int) -> PestTreatment | None:
    """The treatment currently occupying one chamber, if any."""
    get_chamber(store, chamber_id)
    row = store.fetch_one(
        "SELECT id FROM pest_treatments WHERE chamber_id = ? AND status = 'in_progress'",
        (chamber_id,),
    )
    return get_treatment(store, int(row["id"])) if row is not None else None


@transactional
def plan_treatment(
    store: Store,
    *,
    code: str,
    chamber_id: int,
    treatment_type: str,
    target_pest: str,
    planned_date: str | datetime.date,
    operator: str = "",
    reason: str = "",
    notes: str = "",
) -> PestTreatment:
    """Plan one chamber intervention; gas and anoxia name an operator."""
    chamber = require_live_chamber(store, chamber_id, "and takes no treatments")
    kind = validation.require_choice(
        "treatment_type", treatment_type, declarations.PEST_TREATMENT_TYPES
    )
    named = validation.optional_text("operator", operator, max_length=120)
    if kind in declarations.PEST_OPERATOR_REQUIRED_TYPES and not named:
        raise ValidationError(f"{kind} needs a named operator on the plan before it starts")
    planned = validation.parse_date("planned_date", planned_date)
    values = validation.field_values(
        "target_pest:text160 reason:reason notes:opt",
        target_pest=target_pest,
        reason=reason,
        notes=notes,
    )
    row = {
        **values,
        "chamber_id": chamber.id,
        "treatment_type": kind,
        "status": "planned",
        "planned_date": planned.isoformat(),
        "started_date": None,
        "completed_date": None,
        "clearance_date": None,
        "operator": named,
        "closed_reason": "",
    }
    treatment_id = store.create_coded_record(
        "pest_treatments", code, row, "pest treatment", "pest.treatment", "pest_treatment"
    )
    return get_treatment(store, treatment_id)


def _require_treatment_move(treatment: PestTreatment, target: str) -> None:
    """Refuse an impossible lifecycle move before any date checks.

    A cancelled treatment started late is first of all cancelled;
    reporting the date order instead would send the operator to
    fix the wrong thing.
    """
    validation.require_transition(
        "pest treatment",
        treatment.code,
        treatment.status,
        target,
        declarations.PEST_TREATMENT_TRANSITIONS,
    )


@transactional
def start_treatment(
    store: Store,
    treatment_id: int,
    *,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> PestTreatment:
    """Begin a planned treatment; one running treatment per chamber."""
    treatment = get_treatment(store, treatment_id)
    _require_treatment_move(treatment, "in_progress")
    chamber = require_live_chamber(
        store, treatment.chamber_id, "and its planned treatments cannot start"
    )
    started = (
        validation.parse_past_date("started_date", started_date, today)
        if started_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("planned_date", treatment.planned_date, "started_date", started)
    if (
        treatment.treatment_type in declarations.PEST_OPERATOR_REQUIRED_TYPES
        and not treatment.operator
    ):
        raise RuleRefusedError(
            f"treatment {treatment.code} is {treatment.treatment_type}"
            " with no operator named; it cannot start unnamed"
        )
    occupant = running_treatment(store, chamber.id)
    if occupant is not None and occupant.id != treatment.id:
        raise ConflictError(
            f"chamber {chamber.code} already runs treatment {occupant.code}"
            f" ({occupant.treatment_type} since {occupant.started_date});"
            " one chamber, one treatment at a time"
        )
    store.transition_record(
        "pest_treatments",
        treatment,
        "in_progress",
        declarations.PEST_TREATMENT_TRANSITIONS,
        label="pest treatment",
        action="pest.treatment_started",
        entity="pest_treatment",
        detail=f"chamber={chamber.code} started={started}",
        extra={"started_date": started.isoformat()},
    )
    return get_treatment(store, treatment_id)


@transactional
def complete_treatment(
    store: Store,
    treatment_id: int,
    *,
    clearance_date: str | datetime.date,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> PestTreatment:
    """Finish a running treatment and stamp when seed may return."""
    treatment = get_treatment(store, treatment_id)
    _require_treatment_move(treatment, "completed")
    completed = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    if treatment.started_date is not None:
        validation.require_date_order(
            "started_date", treatment.started_date, "completed_date", completed
        )
    clearance = validation.parse_date("clearance_date", clearance_date)
    validation.require_date_order("completed_date", completed, "clearance_date", clearance)
    store.transition_record(
        "pest_treatments",
        treatment,
        "completed",
        declarations.PEST_TREATMENT_TRANSITIONS,
        label="pest treatment",
        action="pest.treatment_completed",
        entity="pest_treatment",
        detail=f"completed={completed} clearance={clearance}",
        extra={"completed_date": completed.isoformat(), "clearance_date": clearance.isoformat()},
    )
    return get_treatment(store, treatment_id)


@transactional
def cancel_treatment(store: Store, treatment_id: int, *, reason: str) -> PestTreatment:
    """Call off a planned or running treatment, reason kept."""
    treatment = get_treatment(store, treatment_id)
    _require_treatment_move(treatment, "cancelled")
    cleaned = validation.require_reason(reason)
    store.transition_record(
        "pest_treatments",
        treatment,
        "cancelled",
        declarations.PEST_TREATMENT_TRANSITIONS,
        label="pest treatment",
        action="pest.treatment_cancelled",
        entity="pest_treatment",
        detail=cleaned,
        extra={"closed_reason": cleaned},
    )
    return get_treatment(store, treatment_id)


def chamber_infestation_level(
    store: Store, chamber_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One chamber's current reading: latest check per active trap.

    Levels run unmonitored (no active trap has ever been read),
    clear (every latest reading blank), low (something caught,
    under the watch count), watch, and escalated. Only each
    trap's newest check counts: an old high catch followed by
    blanks is a problem that subsided, and averaging history
    would keep accusing the chamber for it.
    """
    chamber: Chamber = get_chamber(store, chamber_id)
    as_of = validation.resolve_today(today)
    traps = list_traps(store, chamber_id=chamber_id, status="active", limit=10000)
    readings: list[dict[str, object]] = []
    for trap in traps:
        check = latest_check(store, trap.id)
        if check is not None:
            readings.append(
                {
                    "trap_code": trap.code,
                    "checked_date": check.checked_date.isoformat(),
                    "catch_count": check.catch_count,
                    "species_identified": check.species_identified,
                    "age_days": (as_of - check.checked_date).days,
                }
            )
    worst = max((int(str(row["catch_count"])) for row in readings), default=0)
    level = (
        "unmonitored"
        if not readings
        else "escalated"
        if worst >= declarations.PEST_ESCALATION_CATCH
        else "watch"
        if worst >= declarations.PEST_WATCH_CATCH
        else "low"
        if worst > 0
        else "clear"
    )
    running = running_treatment(store, chamber_id)
    return {
        "chamber_id": chamber.id,
        "chamber_code": chamber.code,
        "chamber_status": chamber.status,
        "as_of": as_of.isoformat(),
        "level": level,
        "active_traps": len(traps),
        "traps_read": len(readings),
        "worst_latest_catch": worst,
        "total_latest_catch": sum(int(str(row["catch_count"])) for row in readings),
        "readings": readings,
        "running_treatment": running.code if running is not None else None,
    }


__all__ = [
    "PestTrap",
    "PestTreatment",
    "TrapCheck",
    "cancel_treatment",
    "chamber_infestation_level",
    "complete_treatment",
    "get_check",
    "get_trap",
    "get_trap_by_code",
    "get_treatment",
    "get_treatment_by_code",
    "install_trap",
    "latest_check",
    "list_checks",
    "list_traps",
    "list_treatments",
    "lose_trap",
    "plan_treatment",
    "record_check",
    "retire_trap",
    "running_treatment",
    "start_treatment",
]
