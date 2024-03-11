"""Controlled crossing: pollination planned parent by parent.

A regeneration grow-out multiplies an accession as a population; a crossing
block is the deliberate version: named parent lines meet under cage, bag,
distance, or hand, and every pollen transfer is an event with a mother, a
father, and a date both were in flower. It may hang off a regeneration cycle
when the crossing *is* that cycle's isolation. Isolation is entered, not
assumed: pollination exists only while pollinating, reached only through
isolated. Parent plants answer to the regeneration population floor (below
it takes a waiver); seed set is counted later, on the mother.
Why the states are strict: a planned block has parents on paper,
an isolated block has a barrier standing in the field, and a
pollinating block is the only place pollen is allowed to move.
Collapsing those states would let a register claim controlled
parentage for seed that was, in truth, open pollinated while a
cage was still in the store. Harvested and closed are separate
because seed in packets and a block signed off are different
facts, sometimes weeks apart. Cancelled keeps the season readable:
parents sown, events recorded, and the reason the cross was
abandoned all remain evidence for the next attempt. Parent lines
are named rather than counted anonymously because combinations,
not block totals, are what seed set and parentage are judged on.
Roles are explicit, and flowering windows belong to lines,
because synchrony is a property of pairs. The waiver exists because crossing below the floor with a reason
beats losing the accession while waiting for numbers. Linking to a regeneration cycle is optional, and wide-cross
parents may differ from the block accession, provided every
parent is active and named.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.regeneration import get_cycle, minimum_population
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_getter, make_lister
from sementa.taxa import get_taxon


class CrossingBlock(TimestampedRecord):
    code: str
    accession_id: int
    regeneration_cycle_id: int | None
    season: str
    isolation_method: str
    status: str
    planned_parents: int
    pollinator: str
    isolated_date: datetime.date | None
    harvested_date: datetime.date | None
    waiver_reason: str
    closure_reason: str
    notes: str

    @property
    def terminal(self) -> bool:
        return self.status in ("closed", "cancelled")

    DERIVED = ("terminal",)


class CrossingParent(TimestampedRecord):
    block_id: int
    label: str
    accession_id: int | None
    role: str
    plant_count: int
    flowering_start: datetime.date | None
    flowering_end: datetime.date | None
    removed_reason: str
    notes: str

    @property
    def removed(self) -> bool:
        return bool(self.removed_reason)

    @property
    def mother_capable(self) -> bool:
        return self.role in ("mother", "both")

    @property
    def father_capable(self) -> bool:
        return self.role in ("father", "both")

    def flowering_on(self, day: datetime.date) -> bool:
        return bool(
            self.flowering_start
            and self.flowering_end
            and self.flowering_start <= day <= self.flowering_end
        )

    DERIVED = ("removed", "mother_capable", "father_capable")


class CrossingEvent(TimestampedRecord):
    block_id: int
    event_date: datetime.date
    kind: str
    mother_label: str | None
    father_label: str | None
    flowers_treated: int
    seed_set_count: int | None
    operator: str
    notes: str

    @property
    def seed_set_percent(self) -> float | None:
        """Share of assessed flowers that set seed, on seed_set rows."""
        return (
            None
            if self.seed_set_count is None
            else validation.percent(self.seed_set_count, self.flowers_treated)
        )

    DERIVED = ("seed_set_percent",)


get_block = make_getter("crossing_blocks", "crossing block", CrossingBlock)
list_blocks = make_lister(
    "crossing_blocks",
    CrossingBlock,
    "season, code",
    {
        "status": declarations.CROSSING_STATUSES,
        "season": None,
        "accession_id": None,
        "isolation_method": declarations.CROSSING_ISOLATION_METHODS,
        "regeneration_cycle_id": None,
    },
)
get_parent = make_getter("crossing_parents", "crossing parent", CrossingParent)
_BLOCK = ("crossing_blocks", "crossing block", "block_id")
list_parents = make_child_lister("crossing_parents", CrossingParent, *_BLOCK, "label, id")
list_events = make_child_lister("crossing_events", CrossingEvent, *_BLOCK, "event_date, id")


def block_mating_system(store: Store, block: CrossingBlock) -> str:
    return get_taxon(store, get_accession(store, block.accession_id).taxon_id).mating_system


def minimum_parents(store: Store, block: CrossingBlock) -> int:
    return minimum_population(block_mating_system(store, block))


def active_parents(store: Store, block_id: int) -> list[CrossingParent]:
    return [parent for parent in list_parents(store, block_id) if not parent.removed]


@transactional
def create_block(
    store: Store,
    *,
    code: str,
    accession_id: int,
    season: str,
    planned_parents: int,
    isolation_method: str = "cage",
    pollinator: str = "",
    regeneration_cycle_id: int | None = None,
    notes: str = "",
) -> CrossingBlock:
    """Plan a block, optionally as a cycle's isolation. planned_parents
    counts parent plants; planning below the floor is allowed."""
    values = validation.field_values(
        "accession_id:int1 season:text40 planned_parents:int2..100000"
        " isolation_method@CROSSING_ISOLATION_METHODS pollinator:opt120 notes:opt",
        accession_id=accession_id,
        season=season,
        planned_parents=planned_parents,
        isolation_method=isolation_method,
        pollinator=pollinator,
        notes=notes,
    )
    accession = get_accession(store, accession_id)
    if accession.status != "active":
        raise RuleRefusedError(f"accession {accession.number} is {accession.status}, not active")
    if regeneration_cycle_id is not None:
        cycle = get_cycle(store, regeneration_cycle_id)
        if cycle.accession_id != accession_id:
            raise ValidationError(
                f"cycle {cycle.code} grows accession {cycle.accession_id}," f" not {accession_id}"
            )
        if cycle.status not in ("planned", "sown", "growing"):
            raise RuleRefusedError(
                f"cycle {cycle.code} is {cycle.status}; a block joins"
                " a cycle still in the ground"
            )
    block_id = store.create_coded_record(
        "crossing_blocks",
        code,
        {
            **values,
            "regeneration_cycle_id": regeneration_cycle_id,
            "status": "planned",
            "isolated_date": None,
            "harvested_date": None,
            "waiver_reason": "",
            "closure_reason": "",
        },
        "crossing block",
        "crossing.create",
        "crossing_block",
    )
    return get_block(store, block_id)


def _flowering_window(
    start: str | None, end: str | None
) -> tuple[datetime.date | None, datetime.date | None]:
    if (start is None) != (end is None):
        raise ValidationError("flowering_start and flowering_end come together or not at all")
    if start is None or end is None:
        return None, None
    first = validation.parse_date("flowering_start", start)
    last = validation.parse_date("flowering_end", end)
    validation.require_date_order("flowering_start", first, "flowering_end", last)
    return first, last


@transactional
def add_parent(
    store: Store,
    block_id: int,
    *,
    label: str,
    role: str = "both",
    plant_count: int = 1,
    accession_id: int | None = None,
    notes: str = "",
    flowering_start: str | None = None,
    flowering_end: str | None = None,
) -> CrossingParent:
    block = get_block(store, block_id)
    if block.status not in ("planned", "isolated"):
        raise RuleRefusedError(
            f"block {block.code} is {block.status}; parents settle" " before pollination begins"
        )
    values = validation.field_values(
        "label:code role@CROSSING_PARENT_ROLES plant_count:int1..100000 notes:opt",
        label=label,
        role=role,
        plant_count=plant_count,
        notes=notes,
    )
    first, last = _flowering_window(flowering_start, flowering_end)
    if accession_id is not None:
        parent_accession = get_accession(store, accession_id)
        if parent_accession.status != "active":
            raise RuleRefusedError(
                f"parent accession {parent_accession.number} is"
                f" {parent_accession.status}, cannot stand as a parent"
            )
    duplicate = store.fetch_one(
        "SELECT id FROM crossing_parents WHERE block_id = ?" " AND label = ?",
        (block_id, values["label"]),
    )
    if duplicate is not None:
        raise ConflictError(f"parent {values['label']} already stands in block {block.code}")
    parent_id = store.insert(
        "crossing_parents",
        {
            **values,
            "block_id": block_id,
            "accession_id": accession_id,
            "flowering_start": first.isoformat() if first else None,
            "flowering_end": last.isoformat() if last else None,
            "removed_reason": "",
        },
    )
    store.audit(
        "crossing.parent", "crossing_block", block_id, f"parent={values['label']} role={role}"
    )
    return get_parent(store, parent_id)


@transactional
def set_flowering(
    store: Store, parent_id: int, *, flowering_start: str, flowering_end: str
) -> CrossingParent:
    parent = get_parent(store, parent_id)
    block = get_block(store, parent.block_id)
    if block.status in ("harvested", "closed", "cancelled"):
        raise RuleRefusedError(
            f"block {block.code} is {block.status}; flowering windows" " are history now"
        )
    first = validation.parse_date("flowering_start", flowering_start)
    last = validation.parse_date("flowering_end", flowering_end)
    validation.require_date_order("flowering_start", first, "flowering_end", last)
    with store.transaction():
        store.execute(
            "UPDATE crossing_parents SET flowering_start = ?, flowering_end = ?" " WHERE id = ?",
            (first.isoformat(), last.isoformat(), parent_id),
        )
        store.audit(
            "crossing.flowering",
            "crossing_block",
            parent.block_id,
            f"parent={parent.label} {first}..{last}",
        )
    return get_parent(store, parent_id)


@transactional
def remove_parent(store: Store, parent_id: int, *, reason: str) -> CrossingParent:
    checked = validation.require_reason(reason)
    parent = get_parent(store, parent_id)
    block = get_block(store, parent.block_id)
    if parent.removed:
        raise ConflictError(f"parent {parent.label} is already removed from {block.code}")
    if block.status not in ("planned", "isolated", "pollinating"):
        raise RuleRefusedError(f"block {block.code} is {block.status}; no roguing" " after harvest")
    store.audited_update(
        "crossing_parents",
        "removed_reason",
        checked,
        parent_id,
        "crossing.parent_removed",
        "crossing_block",
        f"parent={parent.label}: {checked}",
    )
    return get_parent(store, parent_id)


def flowering_overlap_days(first: CrossingParent, second: CrossingParent) -> int:
    if (
        first.flowering_start is None
        or first.flowering_end is None
        or second.flowering_start is None
        or second.flowering_end is None
    ):
        return 0
    start = max(first.flowering_start, second.flowering_start)
    end = min(first.flowering_end, second.flowering_end)
    return max(0, (end - start).days + 1)


def _transition(
    store: Store,
    block: CrossingBlock,
    target: str,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> CrossingBlock:
    store.transition_record(
        "crossing_blocks",
        block,
        target,
        declarations.CROSSING_TRANSITIONS,
        label="crossing block",
        action=f"crossing.{target}",
        entity="crossing_block",
        detail=detail or f"{block.status} -> {target}",
        extra=extra,
    )
    return get_block(store, block.id)


@transactional
def isolate_block(
    store: Store,
    block_id: int,
    *,
    isolated_date: str | None = None,
    today: datetime.date | None = None,
) -> CrossingBlock:
    block = get_block(store, block_id)
    validation.require_transition(
        "crossing block", block.code, block.status, "isolated", declarations.CROSSING_TRANSITIONS
    )
    parents = active_parents(store, block_id)
    if not any(p.mother_capable for p in parents) or not any(p.father_capable for p in parents):
        raise RuleRefusedError(
            f"block {block.code} needs mother- and father-capable"
            " parents standing before isolation"
        )
    day = (
        validation.parse_past_date("isolated_date", isolated_date, today)
        if isolated_date
        else validation.resolve_today(today)
    )
    return _transition(
        store,
        block,
        "isolated",
        f"{block.isolation_method} isolation from {day}",
        {"isolated_date": day.isoformat()},
    )


@transactional
def begin_pollination(store: Store, block_id: int, *, waiver_reason: str = "") -> CrossingBlock:
    """Open pollination: floor met or waived, flowering shared."""
    block = get_block(store, block_id)
    validation.require_transition(
        "crossing block", block.code, block.status, "pollinating", declarations.CROSSING_TRANSITIONS
    )
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    mating = block_mating_system(store, block)
    if mating in ("outcrossing", "mixed") and block.isolated_date is None:
        raise RuleRefusedError(
            f"block {block.code} is {mating} with no isolation"
            " standing; pollination would be open crossing"
        )
    if block.isolation_method == "cage" and not block.pollinator:
        raise RuleRefusedError(f"block {block.code} is a cage with no pollinator named")
    plants = sum(p.plant_count for p in active_parents(store, block_id))
    minimum = minimum_population(mating)
    if plants < minimum and not waiver:
        raise RuleRefusedError(
            f"only {plants} parent plants; {mating} material needs"
            f" at least {minimum}, or a waiver reason"
        )
    parents = active_parents(store, block_id)
    best = max(
        (
            flowering_overlap_days(m, f)
            for m in parents
            if m.mother_capable
            for f in parents
            if f.father_capable
        ),
        default=0,
    )
    if best < 1:
        raise RuleRefusedError(
            f"no mother/father pair in {block.code} shares a"
            " flowering day; record windows or replan"
        )
    extra: dict[str, object] = {"waiver_reason": waiver} if waiver else {}
    detail = f"{plants} parent plants, best overlap {best} days"
    return _transition(
        store, block, "pollinating", detail + (f"; waiver: {waiver}" if waiver else ""), extra
    )


@transactional
def harvest_block(
    store: Store,
    block_id: int,
    *,
    harvested_date: str | None = None,
    today: datetime.date | None = None,
) -> CrossingBlock:
    block = get_block(store, block_id)
    validation.require_transition(
        "crossing block", block.code, block.status, "harvested", declarations.CROSSING_TRANSITIONS
    )
    row = store.fetch_one(
        "SELECT COUNT(*) AS events, MAX(event_date) AS last_pollination"
        " FROM crossing_events WHERE block_id = ?"
        " AND kind = 'pollination'",
        (block_id,),
    )
    if row is None or not int(row["events"]):
        raise RuleRefusedError(
            f"block {block.code} has no pollination events;"
            " no crossed seed to harvest (cancel it instead)"
        )
    day = (
        validation.parse_past_date("harvested_date", harvested_date, today)
        if harvested_date
        else validation.resolve_today(today)
    )
    last = datetime.date.fromisoformat(str(row["last_pollination"]))
    if day < last:
        raise ValidationError(f"harvested_date {day} predates last pollination {last}")
    return _transition(
        store, block, "harvested", f"harvested {day}", {"harvested_date": day.isoformat()}
    )


@transactional
def close_block(store: Store, block_id: int, *, reason: str = "") -> CrossingBlock:
    """Close harvested cleanly; closing earlier cancels, reason required."""
    block = get_block(store, block_id)
    note = validation.optional_text("reason", reason, max_length=300)
    if block.status == "harvested":
        return _transition(
            store, block, "closed", note or "closed after harvest", {"closure_reason": note}
        )
    if block.terminal:
        raise RuleRefusedError(f"block {block.code} is already {block.status}")
    if not note:
        raise RuleRefusedError(
            f"block {block.code} is {block.status}, not harvested;" " closing now needs a reason"
        )
    return _transition(store, block, "cancelled", note, {"closure_reason": note})


@transactional
def cancel_block(store: Store, block_id: int, *, reason: str) -> CrossingBlock:
    checked = validation.require_reason(reason)
    block = get_block(store, block_id)
    if block.status == "harvested":
        raise RuleRefusedError(
            f"block {block.code} is harvested; close it rather" " than cancelling the season away"
        )
    return close_block(store, block_id, reason=checked)
