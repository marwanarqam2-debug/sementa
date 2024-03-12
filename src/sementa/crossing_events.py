"""Crossing bench events: emasculation to seed-set counting.

Events are the dated evidence parentage rests on: each kind is
gated by block state, pollination requires both parents in flower
on the day, and seed set is counted later on the mother, capped
by the flowers actually pollinated for that combination. The
block lifecycle lives in crossing.py; this module records what
hands did inside the isolation, and totals what it produced.
Event kinds follow the order a season produces them. Emasculation
and bagging prepare a mother; pollination is the act itself;
unbagging ends protection once receptivity passes; seed set is a
later count on the mother; inspection records that someone looked
at the isolation and what they found. Gating each kind by block
state prevents the register from describing impossible work: no
pollination before isolation, no seed set before pollination, no
new events once a block is closed or cancelled. Flowers treated
is recorded per event because denominators matter: seed set over
assessed flowers, assessed over pollinated, and pollinated over
planned are three different questions curators ask in sequence.
Cumulative caps stop assessed flowers exceeding pollinated ones
for a combination, which would otherwise let counts from two
seasons blend into a rate describing neither. Operator names are
kept because hand technique varies and training should follow
evidence. Notes stay free text because bench reality -- a torn
bag replaced, a storm during anthesis, a hive that absconded --
rarely fits a vocabulary, and forcing it into one would lose the
detail that explains a poor combination later.
Seed-set counting deserves its own discipline. Assessors count
flowers that set seed among flowers actually pollinated for that
combination, on the mother, after enough time has passed for
abortion to declare itself. Counting too early inflates the rate;
counting after harvest mixes mothers and destroys the denominator.
Unassessed combinations are reported as unassessed, never as
zero, because zero is a biological claim and unassessed is a
record-keeping fact. Low seed set triggers investigation in a
fixed order: synchrony first, then technique, then compatibility,
because the first two are correctable this season and the third
is information for the next crossing plan. Inspection events are
not filler: a dated inspection with no findings is evidence the
isolation stood intact on that day, which is exactly what an
auditor asks when parentage is questioned years later.
"""

import datetime
from typing import cast

from sementa import declarations, validation
from sementa.crossing import CrossingBlock, CrossingEvent, CrossingParent, get_block
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import record_from_row
from sementa.store import Store, transactional

_EVENT_STATES: dict[str, tuple[str, ...]] = {
    "emasculation": ("isolated", "pollinating"),
    "bagging": ("isolated", "pollinating"),
    "pollination": ("pollinating",),
    "seed_set": ("pollinating", "harvested"),
    "unbagging": ("isolated", "pollinating", "harvested"),
    "inspection": ("planned", "isolated", "pollinating", "harvested"),
}


def _parent_by_label(
    store: Store, block: CrossingBlock, label: str | None, side: str
) -> CrossingParent | None:
    if label is None:
        return None
    clean = validation.require_code(f"{side}_label", label)
    row = store.fetch_one(
        "SELECT * FROM crossing_parents WHERE block_id = ? AND label = ?", (block.id, clean)
    )
    if row is None:
        raise ValidationError(f"parent {clean} does not stand in block {block.code}")
    parent = record_from_row(CrossingParent, row)
    if parent.removed:
        raise RuleRefusedError(
            f"parent {clean} was removed from {block.code}"
            f" ({parent.removed_reason}); no new events"
        )
    return parent


def _event_totals(
    store: Store, block_id: int, kind: str, mother: str, father: str | None = None
) -> tuple[int, int]:
    row = store.fetch_one(
        "SELECT COUNT(*) AS events, COALESCE(SUM(flowers_treated), 0) AS flowers"
        " FROM crossing_events WHERE block_id = ? AND kind = ? AND mother_label = ?"
        " AND (? IS NULL OR father_label = ?)",
        (block_id, kind, mother, father, father),
    )
    return (int(row["events"]), int(row["flowers"])) if row else (0, 0)


def _check_event_shape(
    kind: str,
    flowers: int,
    seed_set: int | None,
    mother: CrossingParent | None,
    father: CrossingParent | None,
) -> None:
    if kind in ("pollination", "seed_set") and (mother is None or father is None):
        raise ValidationError(f"{kind} needs both a mother_label and a father_label")
    if kind in ("emasculation", "bagging", "unbagging") and (mother is None or father):
        raise ValidationError(f"{kind} names a mother_label only")
    if kind == "inspection" and (father is not None or flowers):
        raise ValidationError("inspection names at most a mother and treats no flowers")
    if kind != "inspection" and flowers < 1:
        raise ValidationError(f"{kind} needs flowers_treated of at least 1")
    if kind == "seed_set":
        if seed_set is None:
            raise ValidationError("seed_set needs seed_set_count, the flowers that set")
        if seed_set > flowers:
            raise ValidationError(f"seed_set_count {seed_set} exceeds flowers assessed {flowers}")
    elif seed_set is not None:
        raise ValidationError(
            f"seed_set_count belongs on a later seed_set event," f" not on {kind}"
        )
    if mother is not None and kind != "inspection" and not mother.mother_capable:
        raise ValidationError(f"parent {mother.label} is {mother.role} and cannot be a mother")
    if father is not None and not father.father_capable:
        raise ValidationError(f"parent {father.label} is {father.role} and cannot be a father")


@transactional
def record_event(
    store: Store,
    block_id: int,
    *,
    kind: str,
    event_date: str,
    mother_label: str | None = None,
    father_label: str | None = None,
    flowers_treated: int = 0,
    seed_set_count: int | None = None,
    operator: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> CrossingEvent:
    """Record one bench event, with the season's discipline enforced."""
    block = get_block(store, block_id)
    checked = validation.require_choice("kind", kind, declarations.CROSSING_EVENT_KINDS)
    day = validation.parse_past_date("event_date", event_date, today)
    flowers = validation.require_int("flowers_treated", flowers_treated, minimum=0)
    seed_set = (
        validation.require_int("seed_set_count", seed_set_count, minimum=0)
        if seed_set_count is not None
        else None
    )
    values = validation.field_values("operator:opt120 notes:opt", operator=operator, notes=notes)
    mother = _parent_by_label(store, block, mother_label, "mother")
    father = _parent_by_label(store, block, father_label, "father")
    _check_event_shape(checked, flowers, seed_set, mother, father)
    if block.status not in _EVENT_STATES[checked]:
        raise RuleRefusedError(
            f"block {block.code} is {block.status}; {checked}"
            f" is recorded while {' or '.join(_EVENT_STATES[checked])}"
        )
    if checked == "pollination":
        mother, father = cast(CrossingParent, mother), cast(CrossingParent, father)
        for parent in (mother, father):
            if parent.flowering_start is None:
                raise RuleRefusedError(
                    f"parent {parent.label} has no flowering window" " recorded; not taken on trust"
                )
            if not parent.flowering_on(day):
                raise RuleRefusedError(
                    f"parent {parent.label} flowers"
                    f" {parent.flowering_start}..{parent.flowering_end},"
                    f" not on {day}"
                )
        prerequisite = {"hand": "emasculation", "bagging": "bagging"}.get(block.isolation_method)
        if prerequisite and not _event_totals(store, block_id, prerequisite, mother.label)[0]:
            raise RuleRefusedError(
                f"{block.isolation_method} pollination of {mother.label}"
                f" needs a prior {prerequisite} event"
            )
    if checked == "unbagging":
        mother = cast(CrossingParent, mother)
        bagged = _event_totals(store, block_id, "bagging", mother.label)[0]
        unbagged = _event_totals(store, block_id, "unbagging", mother.label)[0]
        if unbagged >= bagged:
            raise RuleRefusedError(
                f"mother {mother.label}: {bagged} bagging, {unbagged}"
                " unbagging; nothing is bagged to open"
            )
    if checked == "seed_set":
        mother, father = cast(CrossingParent, mother), cast(CrossingParent, father)
        pollinated = _event_totals(store, block_id, "pollination", mother.label, father.label)[1]
        assessed = _event_totals(store, block_id, "seed_set", mother.label, father.label)[1]
        if not pollinated:
            raise RuleRefusedError(
                f"{mother.label} x {father.label} has no pollination"
                " events; seed set has nothing to assess"
            )
        if assessed + flowers > pollinated:
            raise ValidationError(
                f"assessing {flowers} more would total"
                f" {assessed + flowers}, over the {pollinated} pollinated"
                f" for {mother.label} x {father.label}"
            )
    event_id = store.insert(
        "crossing_events",
        {
            **values,
            "block_id": block_id,
            "event_date": day.isoformat(),
            "kind": checked,
            "mother_label": mother.label if mother else None,
            "father_label": father.label if father else None,
            "flowers_treated": flowers,
            "seed_set_count": seed_set,
        },
    )
    store.audit(
        f"crossing.{checked}",
        "crossing_block",
        block_id,
        f"{day} {mother.label if mother else '-'} x"
        f" {father.label if father else '-'} flowers={flowers}",
    )
    return store.record("crossing_events", "crossing event", CrossingEvent, event_id)


def seed_set_totals(store: Store, block_id: int) -> dict[str, object]:
    row = store.fetch_one(
        "SELECT COALESCE(SUM(CASE WHEN kind = 'pollination' THEN flowers_treated END), 0)"
        " AS pollinated, COALESCE(SUM(CASE WHEN kind = 'seed_set'"
        " THEN flowers_treated END), 0) AS assessed,"
        " COALESCE(SUM(seed_set_count), 0) AS set_flowers"
        " FROM crossing_events WHERE block_id = ?",
        (block_id,),
    )
    pollinated, assessed, set_flowers = (
        int(row[key]) if row else 0 for key in ("pollinated", "assessed", "set_flowers")
    )
    return {
        "flowers_pollinated": pollinated,
        "flowers_assessed": assessed,
        "flowers_set": set_flowers,
        "seed_set_percent": validation.percent(set_flowers, assessed),
        "assessed_percent": validation.percent(assessed, pollinated),
    }
