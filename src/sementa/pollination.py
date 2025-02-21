"""Insect pollination: colonies in cages, seed set as evidence.

Crossing plans parentage parent by parent and records pollen
moved by hand or by design. Regeneration cages ask a plainer
question: which insects were shut in with this accession while
it flowered, and did seed follow? A pollinator colony is that
living equipment -- ordered from a supplier, installed in a
cage or plot, activated for flowering, inspected for strength,
then removed alive or recorded dead. A pollination assignment
binds one colony to one accession, crop, and cage for one
flowering window, and completion demands the two numbers that
justify the exercise: visits observed and seed set percent.

- Strength starts as the supplier's expectation and is only
  ever overwritten by inspection of an installed or active
  colony; ordered colonies have not been seen, terminal ones
  will not be seen again.
- Installing stamps a date that cannot sit in the future.
  Activation is a separate step, from installed only, so a
  colony resting in its cage is not yet claimed as working.
- Removal needs a reason and a date on or after installation;
  death needs its date on the same anchor. Both dates land in
  removed_date, the day the colony stopped being available.
- Assignments may be planned against an ordered colony --
  flowering dates are known before suppliers deliver -- but
  never against a removed or dead one, and activation refuses
  a colony that is still only ordered.
- One colony cannot serve two overlapping flowering windows:
  planned and active assignments for the same colony refuse
  any window that touches theirs, endpoints included, because
  insects cannot be in two cages on the boundary day either.
- Activation may precede flowering (the colony is placed
  early) but never follows its end; completing after the end
  is ordinary, since seed set is counted once flowers finish.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class PollinatorColony(TimestampedRecord):
    """One bought colony of insects, ordered through removed."""

    code: str
    species: str
    supplier: str
    strength: str
    status: str
    installed_date: datetime.date | None
    removed_date: datetime.date | None
    location: str
    notes: str

    @property
    def live(self) -> bool:
        """Ordered, installed, or active: may still work."""
        return self.status in declarations.POLLINATOR_LIVE_COLONY_STATUSES

    @property
    def terminal(self) -> bool:
        """Removed or dead: never assignable again."""
        return self.status in declarations.POLLINATOR_TERMINAL_COLONY_STATUSES

    @property
    def strength_rank(self) -> int:
        """Weakest-first rank from declarations, for queue order."""
        return declarations.POLLINATOR_STRENGTH_RANK[self.strength]

    @property
    def service_days(self) -> int | None:
        """Installed to removed, once both ends are known."""
        if self.installed_date is None or self.removed_date is None:
            return None
        return (self.removed_date - self.installed_date).days

    DERIVED = ("live", "terminal", "strength_rank", "service_days")


class PollinationAssignment(TimestampedRecord):
    """One colony serving one accession through one flowering."""

    code: str
    colony_id: int
    accession_id: int
    crop_name: str
    cage_code: str
    flowering_start: datetime.date
    flowering_end: datetime.date
    status: str
    visits_observed: int | None
    seed_set_percent: float | None
    notes: str

    @property
    def open(self) -> bool:
        """Planned or active: still holds the colony."""
        return self.status in declarations.POLLINATION_OPEN_ASSIGNMENT_STATUSES

    @property
    def flowering_days(self) -> int:
        """Inclusive length of the flowering window, in days."""
        return (self.flowering_end - self.flowering_start).days + 1

    def flowering_on(self, day: datetime.date) -> bool:
        """Whether the window covers ``day``, endpoints included."""
        return self.flowering_start <= day <= self.flowering_end

    DERIVED = ("open", "flowering_days")


get_colony = make_getter("pollinator_colonies", "pollinator colony", PollinatorColony)
get_colony_by_code = make_code_getter("pollinator_colonies", "pollinator colony", PollinatorColony)
list_colonies = make_lister(
    "pollinator_colonies",
    PollinatorColony,
    "code, id",
    "status@POLLINATOR_COLONY_STATUSES species@POLLINATOR_SPECIES"
    " strength@POLLINATOR_STRENGTHS supplier location",
)
get_assignment = make_getter(
    "pollination_assignments", "pollination assignment", PollinationAssignment
)
get_assignment_by_code = make_code_getter(
    "pollination_assignments", "pollination assignment", PollinationAssignment
)
list_assignments = make_lister(
    "pollination_assignments",
    PollinationAssignment,
    "flowering_start, code, id",
    "status@POLLINATION_ASSIGNMENT_STATUSES colony_id accession_id crop_name cage_code",
)
colony_assignments = make_child_lister(
    "pollination_assignments",
    PollinationAssignment,
    "pollinator_colonies",
    "pollinator colony",
    "colony_id",
    "flowering_start, id",
)
accession_assignments = make_child_lister(
    "pollination_assignments",
    PollinationAssignment,
    "accessions",
    "accession",
    "accession_id",
    "flowering_start, id",
)

_move_colony = make_transition(
    "pollinator_colonies",
    declarations.POLLINATOR_COLONY_TRANSITIONS,
    "pollinator colony",
    "pollinator_colony",
    get_colony,
)
_move_assignment = make_transition(
    "pollination_assignments",
    declarations.POLLINATION_ASSIGNMENT_TRANSITIONS,
    "pollination assignment",
    "pollination_assignment",
    get_assignment,
)


def _append_note(existing: str, addition: str) -> str:
    """Notes accumulate as narrative; earlier words are never replaced."""
    return f"{existing}\n{addition}" if existing else addition


def assignments_by_status(store: Store, colony_id: int) -> dict[str, int]:
    """One colony's assignment counts, every status named at zero."""
    counts = dict.fromkeys(declarations.POLLINATION_ASSIGNMENT_STATUSES, 0)
    for assignment in colony_assignments(store, colony_id):
        counts[assignment.status] += 1
    return counts


def overlapping_assignments(
    store: Store,
    colony_id: int,
    flowering_start: datetime.date,
    flowering_end: datetime.date,
) -> list[PollinationAssignment]:
    """Open assignments whose windows touch the proposed window.

    Endpoints count as overlap: a colony finishing one cage on
    the day another starts flowering is being asked to be in
    two places on that day, however tidy the paperwork looks.
    """
    return [
        assignment
        for assignment in colony_assignments(store, colony_id)
        if assignment.open
        and assignment.flowering_start <= flowering_end
        and flowering_start <= assignment.flowering_end
    ]


def assignment_blockers(
    store: Store,
    colony_id: int,
    flowering_start: datetime.date,
    flowering_end: datetime.date,
) -> list[str]:
    """Why this colony cannot take this window yet, if so.

    Shared by assignment creation and its preview so rehearsal
    and refusal can never disagree; empty means assignable.
    """
    colony = get_colony(store, colony_id)
    blockers: list[str] = []
    if colony.terminal:
        blockers.append(
            f"colony {colony.code} is {colony.status};"
            " removed and dead colonies take no assignments"
        )
    blockers.extend(
        f"assignment {other.code} ({other.status}, cage {other.cage_code})"
        f" already holds colony {colony.code}"
        f" {other.flowering_start} to {other.flowering_end}"
        for other in overlapping_assignments(store, colony_id, flowering_start, flowering_end)
    )
    return blockers


def _flowering_window(
    flowering_start: str | datetime.date, flowering_end: str | datetime.date
) -> tuple[datetime.date, datetime.date]:
    """A flowering window whose end genuinely follows its start."""
    start = validation.parse_date("flowering_start", flowering_start)
    end = validation.parse_date("flowering_end", flowering_end)
    if end <= start:
        raise ValidationError(
            f"flowering_end {end} must follow flowering_start {start};"
            " a one-day window is a date, not a flowering"
        )
    return start, end


@transactional
def order_colony(
    store: Store,
    *,
    code: str,
    species: str,
    supplier: str,
    strength: str = "moderate",
    location: str = "",
    notes: str = "",
) -> PollinatorColony:
    """Put a colony on order, strength as the supplier promises."""
    values = validation.field_values(
        "species@POLLINATOR_SPECIES supplier:text120"
        " strength@POLLINATOR_STRENGTHS location:opt120 notes:opt",
        locals(),
    )
    colony_id = store.create_coded_record(
        "pollinator_colonies",
        code,
        {**values, "status": "ordered", "installed_date": None, "removed_date": None},
        "pollinator colony",
        "pollination.colony_ordered",
        "pollinator_colony",
    )
    return get_colony(store, colony_id)


@transactional
def install_colony(
    store: Store,
    colony_id: int,
    *,
    installed_date: str | datetime.date | None = None,
    location: str = "",
    today: datetime.date | None = None,
) -> PollinatorColony:
    """Settle the colony into its cage or plot, stamping the day.

    The date may be backdated to when the box was actually
    opened; a future installation is refused. A location given
    here replaces the ordered one, because cages get reassigned
    between ordering and delivery more often than plans admit.
    """
    colony = get_colony(store, colony_id)
    installed = validation.optional_past_date("installed_date", installed_date, today)
    extra: dict[str, object] = {"installed_date": installed.isoformat()}
    placed = validation.optional_text("location", location, max_length=120)
    if placed:
        extra["location"] = placed
    return _move_colony(
        store,
        colony,
        "installed",
        action="pollination.colony_installed",
        detail=f"installed={installed} location={placed or colony.location}",
        extra=extra,
    )


@transactional
def activate_colony(store: Store, colony_id: int) -> PollinatorColony:
    """Declare the installed colony working, not merely present."""
    colony = get_colony(store, colony_id)
    return _move_colony(
        store,
        colony,
        "active",
        action="pollination.colony_activated",
        detail=f"species={colony.species} strength={colony.strength}",
    )


@transactional
def inspect_colony(
    store: Store, colony_id: int, *, strength: str, notes: str = ""
) -> PollinatorColony:
    """Record inspected strength, overwriting the supplier's word.

    Only installed or active colonies can be inspected: an
    ordered colony has not been seen, and grading a removed or
    dead one would rewrite history the seed set was judged by.
    Inspection notes append, so the strength story stays legible.
    """
    colony = get_colony(store, colony_id)
    graded = validation.require_choice("strength", strength, declarations.POLLINATOR_STRENGTHS)
    if colony.status not in ("installed", "active"):
        raise RuleRefusedError(
            f"pollinator colony {colony.code} is {colony.status};"
            " only an installed or active colony can be inspected"
        )
    addition = validation.optional_text("notes", notes)
    if addition:
        store.update_field(
            "pollinator_colonies",
            "notes",
            _append_note(colony.notes, f"inspection: {addition}"),
            colony_id,
        )
    store.audited_update(
        "pollinator_colonies",
        "strength",
        graded,
        colony_id,
        "pollination.colony_inspected",
        "pollinator_colony",
        f"strength {colony.strength} -> {graded}",
    )
    return get_colony(store, colony_id)


def _closing_date(
    colony: PollinatorColony,
    field: str,
    value: str | datetime.date | None,
    today: datetime.date | None,
) -> datetime.date:
    """A removal or death date anchored to installation."""
    closed = validation.optional_past_date(field, value, today)
    if colony.installed_date is not None and closed < colony.installed_date:
        raise ValidationError(
            f"{field} {closed} predates colony {colony.code}" f" installed {colony.installed_date}"
        )
    return closed


@transactional
def remove_colony(
    store: Store,
    colony_id: int,
    *,
    reason: str,
    removed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> PollinatorColony:
    """Take a living colony out, reason and date on record.

    Reachable from installed and active; open assignments are
    left standing for the dashboard to name, because quietly
    cancelling them would hide cages left without insects.
    """
    colony = get_colony(store, colony_id)
    recorded = validation.require_reason(reason)
    removed = _closing_date(colony, "removed_date", removed_date, today)
    return _move_colony(
        store,
        colony,
        "removed",
        action="pollination.colony_removed",
        detail=f"removed={removed} {recorded}",
        extra={
            "removed_date": removed.isoformat(),
            "notes": _append_note(colony.notes, f"removed: {recorded}"),
        },
    )


@transactional
def mark_colony_dead(
    store: Store,
    colony_id: int,
    *,
    dead_date: str | datetime.date | None = None,
    reason: str = "",
    today: datetime.date | None = None,
) -> PollinatorColony:
    """Record a colony found dead, dated from installation on.

    The death date lands in removed_date -- the day the colony
    stopped being available -- and an optional reason (spray
    drift, queen failure, heat) appends to notes when known.
    """
    colony = get_colony(store, colony_id)
    died = _closing_date(colony, "dead_date", dead_date, today)
    extra: dict[str, object] = {"removed_date": died.isoformat()}
    recorded = validation.optional_text("reason", reason, max_length=300)
    if recorded:
        extra["notes"] = _append_note(colony.notes, f"dead: {recorded}")
    return _move_colony(
        store,
        colony,
        "dead",
        action="pollination.colony_dead",
        detail=f"dead={died} {recorded}".strip(),
        extra=extra,
    )


@transactional
def create_assignment(
    store: Store,
    *,
    code: str,
    colony_id: int,
    accession_id: int,
    crop_name: str,
    cage_code: str,
    flowering_start: str | datetime.date,
    flowering_end: str | datetime.date,
    notes: str = "",
) -> PollinationAssignment:
    """Reserve one colony for one accession's flowering window.

    Planning against an ordered colony is allowed; planning
    against a removed or dead one, or over a window the colony
    already holds, is refused with every blocker named.
    """
    colony = get_colony(store, colony_id)
    get_accession(store, accession_id)
    start, end = _flowering_window(flowering_start, flowering_end)
    blockers = assignment_blockers(store, colony_id, start, end)
    if blockers:
        raise RuleRefusedError(
            f"colony {colony.code} cannot take {start} to {end}: " + "; ".join(blockers)
        )
    values = validation.field_values("crop_name:text120 cage_code:text60 notes:opt", locals())
    assignment_id = store.create_coded_record(
        "pollination_assignments",
        code,
        {
            **values,
            "colony_id": colony_id,
            "accession_id": accession_id,
            "flowering_start": start.isoformat(),
            "flowering_end": end.isoformat(),
            "status": "planned",
            "visits_observed": None,
            "seed_set_percent": None,
        },
        "pollination assignment",
        "pollination.assignment_planned",
        "pollination_assignment",
    )
    return get_assignment(store, assignment_id)


@transactional
def activate_assignment(
    store: Store, assignment_id: int, *, today: datetime.date | None = None
) -> PollinationAssignment:
    """Put the colony on the flowers, if it is truly present.

    The colony must be installed or active -- an ordered colony
    pollinates nothing, and a removed or dead one is gone --
    and activation cannot follow the flowering end. Activating
    before flowering starts is placement, and is allowed.
    """
    assignment = get_assignment(store, assignment_id)
    colony = get_colony(store, assignment.colony_id)
    as_of = validation.resolve_today(today)
    if colony.status not in ("installed", "active"):
        raise RuleRefusedError(
            f"assignment {assignment.code} cannot activate:"
            f" colony {colony.code} is {colony.status}, not installed or active"
        )
    if as_of > assignment.flowering_end:
        raise RuleRefusedError(
            f"assignment {assignment.code} flowering ended"
            f" {assignment.flowering_end}; activation on {as_of} is too late"
        )
    return _move_assignment(
        store,
        assignment,
        "active",
        action="pollination.assignment_activated",
        detail=f"colony={colony.code} cage={assignment.cage_code} on={as_of}",
    )


def completion_blockers(
    store: Store,
    assignment_id: int,
    visits_observed: int | None,
    seed_set_percent: float | None,
) -> list[str]:
    """Why completion cannot record these numbers yet, if so.

    Shared by completion and its preview; invalid numbers are
    named as blockers here so a preview can list them all,
    while completion raises the first as a validation error.
    """
    assignment = get_assignment(store, assignment_id)
    blockers: list[str] = []
    if assignment.status != "active":
        blockers.append(
            f"assignment is {assignment.status}; only an active assignment can complete"
        )
    try:
        validation.require_int("visits_observed", visits_observed, minimum=0)
    except ValidationError as error:
        blockers.append(str(error))
    try:
        validation.require_number("seed_set_percent", seed_set_percent, minimum=0.0, maximum=100.0)
    except ValidationError as error:
        blockers.append(str(error))
    return blockers


@transactional
def complete_assignment(
    store: Store,
    assignment_id: int,
    *,
    visits_observed: int | None,
    seed_set_percent: float | None,
    notes: str = "",
) -> PollinationAssignment:
    """Close an assignment with visits counted and seed set judged.

    Both numbers are required, zero visits included: a cage
    where nothing visited and nothing set is evidence about the
    species or the timing, and recording it honestly is what
    makes next season's choice better than this season's.
    """
    assignment = get_assignment(store, assignment_id)
    visits = validation.require_int("visits_observed", visits_observed, minimum=0)
    seed_set = validation.require_number(
        "seed_set_percent", seed_set_percent, minimum=0.0, maximum=100.0
    )
    extra: dict[str, object] = {"visits_observed": visits, "seed_set_percent": seed_set}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = _append_note(assignment.notes, addition)
    return _move_assignment(
        store,
        assignment,
        "completed",
        action="pollination.assignment_completed",
        detail=f"visits={visits} seed_set={seed_set}",
        extra=extra,
    )


@transactional
def cancel_assignment(store: Store, assignment_id: int, *, reason: str) -> PollinationAssignment:
    """Call a planned or active assignment off, reason kept."""
    assignment = get_assignment(store, assignment_id)
    recorded = validation.require_reason(reason)
    return _move_assignment(
        store,
        assignment,
        "cancelled",
        action="pollination.assignment_cancelled",
        detail=recorded,
        extra={"notes": _append_note(assignment.notes, f"cancelled: {recorded}")},
    )


__all__ = [
    "PollinationAssignment",
    "PollinatorColony",
    "accession_assignments",
    "activate_assignment",
    "activate_colony",
    "assignment_blockers",
    "assignments_by_status",
    "cancel_assignment",
    "colony_assignments",
    "complete_assignment",
    "completion_blockers",
    "create_assignment",
    "get_assignment",
    "get_assignment_by_code",
    "get_colony",
    "get_colony_by_code",
    "inspect_colony",
    "install_colony",
    "list_assignments",
    "list_colonies",
    "mark_colony_dead",
    "order_colony",
    "overlapping_assignments",
    "remove_colony",
]
