"""Pollination depth: briefings, colony quality, and previews.

The reports count; this module judges. A briefing translates
the season into sentences a manager can repeat in a meeting,
with the next action named. Colony quality grades how well a
colony's own record is kept -- strength inspected honestly,
location known, assignments completed with seed set counted --
because a colony nobody can find or grade will not be trusted
with the cage that matters. Previews rehearse the two gated
moves, assigning a window and completing with numbers, naming
every blocker before the curator commits to the attempt.

Quality grading in practice:

- Grade colonies that may still work: ordered, installed, or
  active. A removed colony's record is history, and grading
  history teaches nothing -- though colony_quality still
  answers for one, noting its terminal standing.
- Weak inspected strength costs most, because it predicts the
  seed set the whole exercise exists to produce.
- Overdue completions and stranded windows cost separately:
  one is counting owed, the other is a cage without insects.
- Low completed seed set costs once per colony, as a prompt
  to change species, timing, or supplier -- not as blame.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation
  that refuses is a bug in one of them, never an opinion.
"""

import datetime

from sementa import (
    declarations,
    guidance,
    pollination,
    pollination_guidance,
    pollination_reports,
    validation,
)
from sementa.store import Store

# Guidance words live in pollination_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = pollination_guidance.checklist
glossary = pollination_guidance.glossary
frequently_asked = pollination_guidance.frequently_asked


def _season_reading(overdue: int, missed: int, stranded: int, weak: int) -> str:
    """The one-sentence version of the pollination position."""
    if overdue == 0 and missed == 0 and stranded == 0 and weak == 0:
        return "no completions overdue and no colony weak or stranded; the season is current"
    if stranded:
        return (
            f"{stranded} open assignment(s) are held by removed or dead colonies;"
            " those cages need insects or honest cancellation first"
        )
    if overdue:
        return (
            f"{overdue} active assignment(s) are past flowering uncompleted;"
            " count visits and seed set before memory replaces observation"
        )
    if missed:
        return (
            f"{missed} planned assignment(s) missed their flowering;"
            " cancel them with reasons so the empty cages stay explained"
        )
    return f"{weak} colony(ies) inspected weak; swap or support them before peak flower"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The pollination season as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue = pollination_reports.overdue_assignments(store, today=as_of)
    missed = pollination_reports.missed_assignments(store, today=as_of)
    dashboard = pollination_reports.pollination_dashboard(store, today=as_of)
    stranded = dashboard["stranded_assignments"]
    weak = dashboard["weak_colonies"]
    return {
        "as_of": as_of.isoformat(),
        "reading": _season_reading(
            len(overdue),
            len(missed),
            len(stranded) if isinstance(stranded, list) else 0,
            len(weak) if isinstance(weak, list) else 0,
        ),
        "overdue_completions": len(overdue),
        "missed_assignments": len(missed),
        "ending_soon": dashboard["ending_soon"],
        "weak_colonies": weak,
        "stranded_assignments": stranded,
        "census": dashboard["census"],
        "seed_set_by_species": dashboard["seed_set_by_species"],
        "heaviest_colonies": pollination_reports.colony_workload(store, today=as_of)[:5],
    }


def colony_briefing(
    store: Store, colony_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One colony's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = pollination_reports.colony_summary(store, colony_id, today=as_of)
    colony = pollination.get_colony(store, colony_id)
    open_count = int(str(summary["open_assignments"]))
    overdue = int(str(summary["overdue_completions"]))
    if colony.status == "ordered":
        reading = (
            f"ordered from {colony.supplier} as {colony.species}, not yet installed;"
            f" {open_count} assignment(s) reserved against it"
        )
    elif colony.terminal:
        reading = (
            f"{colony.status} on {colony.removed_date} after"
            f" {colony.service_days} day(s) installed;"
            f" {open_count} open assignment(s) still name it"
        )
    elif overdue:
        reading = (
            f"{colony.status} at {colony.location or 'an unrecorded location'},"
            f" strength {colony.strength}; {overdue} completion(s) overdue"
        )
    else:
        reading = (
            f"{colony.status} at {colony.location or 'an unrecorded location'},"
            f" strength {colony.strength}; {open_count} open assignment(s),"
            " none overdue"
        )
    return {**summary, "reading": reading}


def colony_quality(
    store: Store, colony_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one colony that may still work."""
    as_of = validation.resolve_today(today)
    colony = pollination.get_colony(store, colony_id)
    assignments = pollination.colony_assignments(store, colony_id)
    grade = guidance.Deductions()
    grade.note(
        f"colony is {colony.status}; grading is for the record, not the roster",
        when=colony.terminal,
    )
    grade.deduct_all(
        (
            (
                25.0,
                "inspected weak; swap, support, or expect poor seed set",
                colony.status in ("installed", "active") and colony.strength == "weak",
            ),
            (
                8.0,
                "inspected only moderate; watch visit counts closely",
                colony.status in ("installed", "active") and colony.strength == "moderate",
            ),
            (
                12.0,
                "no location recorded; a colony nobody can find cannot be checked",
                colony.status in ("installed", "active") and not colony.location,
            ),
        )
    )
    overdue = [row for row in assignments if row.status == "active" and row.flowering_end < as_of]
    grade.deduct(
        12.0 * len(overdue),
        f"{len(overdue)} assignment(s) past flowering awaiting completion",
        when=bool(overdue),
    )
    missed = [row for row in assignments if row.status == "planned" and row.flowering_end < as_of]
    grade.deduct(
        10.0 * len(missed),
        f"{len(missed)} planned assignment(s) missed their flowering window",
        when=bool(missed),
    )
    stranded = [row for row in assignments if row.open] if colony.terminal else []
    grade.deduct_all(
        (
            (
                15.0 * len(stranded),
                f"{len(stranded)} open assignment(s) stranded on a {colony.status} colony",
                bool(stranded),
            ),
            (
                10.0,
                "active colony with no open assignment; insects idle while cages wait",
                colony.status == "active" and not any(row.open for row in assignments),
            ),
        )
    )
    low = [
        row
        for row in assignments
        if row.status == "completed"
        and row.seed_set_percent is not None
        and row.seed_set_percent < declarations.POLLINATION_LOW_SEED_SET_PERCENT
    ]
    grade.deduct_all(
        (
            (
                12.0,
                f"{len(low)} completed assignment(s) below the low seed-set line;"
                " change species, timing, or supplier before repeating",
                bool(low),
            ),
            (
                5.0,
                "no notes; supplier promises and inspection context unrecorded",
                not colony.notes,
            ),
        )
    )
    return grade.payload(
        "colony_code",
        colony.code,
        status=colony.status,
        species=colony.species,
        strength=colony.strength,
        open_assignments=sum(1 for row in assignments if row.open),
        overdue_completions=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live colony graded, worst first: the call list."""
    live = [
        colony
        for colony in pollination.list_colonies(store, limit=10000)
        if colony.status in declarations.POLLINATOR_LIVE_COLONY_STATUSES
    ]
    return guidance.portfolio(store, live, colony_quality, today=today)


def assign_preview(
    store: Store,
    colony_id: int,
    *,
    flowering_start: str | datetime.date,
    flowering_end: str | datetime.date,
) -> dict[str, object]:
    """Whether a window would assign, and what stands in its way."""
    colony = pollination.get_colony(store, colony_id)
    start = validation.parse_date("flowering_start", flowering_start)
    end = validation.parse_date("flowering_end", flowering_end)
    blockers: list[str] = []
    if end <= start:
        blockers.append(f"flowering_end {end} must follow flowering_start {start}")
    else:
        blockers = pollination.assignment_blockers(store, colony_id, start, end)
    overlaps = (
        pollination.overlapping_assignments(store, colony_id, start, end) if end > start else []
    )
    return {
        "colony_code": colony.code,
        "colony_status": colony.status,
        "species": colony.species,
        "strength": colony.strength,
        "flowering_start": start.isoformat(),
        "flowering_end": end.isoformat(),
        "ready": not blockers,
        "blockers": blockers,
        "overlapping_assignments": [row.code for row in overlaps],
    }


def complete_preview(
    store: Store,
    assignment_id: int,
    *,
    visits_observed: int | None = None,
    seed_set_percent: float | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether completion would land, numbers checked in advance."""
    as_of = validation.resolve_today(today)
    assignment = pollination.get_assignment(store, assignment_id)
    blockers = pollination.completion_blockers(
        store, assignment_id, visits_observed, seed_set_percent
    )
    return {
        "assignment_code": assignment.code,
        "status": assignment.status,
        "cage_code": assignment.cage_code,
        "flowering_end": assignment.flowering_end.isoformat(),
        "visits_observed": visits_observed,
        "seed_set_percent": seed_set_percent,
        "ready": not blockers,
        "blockers": blockers,
        "days_past_flowering_end": max(0, (as_of - assignment.flowering_end).days),
        "low_seed_set": seed_set_percent is not None
        and seed_set_percent < declarations.POLLINATION_LOW_SEED_SET_PERCENT,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the pollination reports."""
    return {
        "ending_soon_days": declarations.POLLINATION_ENDING_SOON_DAYS,
        "low_seed_set_percent": declarations.POLLINATION_LOW_SEED_SET_PERCENT,
        "species": list(declarations.POLLINATOR_SPECIES),
        "thresholds": {
            "overlap": "planned or active windows touching, endpoints included",
            "overdue_completion": "active past flowering_end, numbers still owed",
            "missed": "planned past flowering_end, never activated",
            "seed_set_averages": "completed assignments only, counts stated",
            "activation": "colony installed or active, on or before flowering_end",
        },
        "notes": [
            "Installed is a place; active is a claim the colony works.",
            "Strength is inspected, never merely promised by a supplier.",
            "Assignments may reserve ordered colonies; activation may not.",
            "Removed and dead colonies take no new assignments, ever.",
            "One colony cannot serve two windows that touch on a day.",
            "Completion demands visits and seed set, zero included.",
            "Low seed set recorded honestly beats a cage left open.",
            "Death and removal dates anchor to installation.",
            "Stranded assignments name cages left without insects.",
            "Workload includes idle colonies; they are the remedy.",
            "Seed-set averages state their completed counts beside them.",
            "Previews name blockers with the operations' own logic.",
            "Flowering forecasts come from bud stage, not habit.",
            "Colony size matches cage volume and flower count.",
            "Queen status and colony age are asked at ordering.",
            "Live-insect transport conditions are confirmed early.",
            "Feed and nesting material order with colonies.",
            "Mesh size is checked against smallest pollinator.",
            "Deliveries stagger across the flowering season.",
            "Spare colonies cover mid-flower deaths.",
            "Boxes open in shade, away from sprays.",
            "Sugar water precedes first foraging flights.",
            "Entrances orient away from prevailing wind.",
            "Colony codes mark hives and boxes clearly.",
            "Parasites and disease are inspected on arrival.",
            "Settling time precedes visit counting.",
            "Water sources sit inside every cage.",
            "Weak colonies are flagged to suppliers immediately.",
            "One colony serves one cage window at a time.",
            "Windows set from observed bud development.",
            "Overlaps preview before cages are promised.",
            "Terminal colonies never take new assignments.",
            "Cage codes match physical labels exactly.",
            "Weak colonies avoid key accessions.",
            "Visit counts use consistent hours and samples.",
            "Strength re-inspects when activity drops.",
            "Insecticides stay away from flowering cages.",
            "Spray exposure records the day it happens.",
            "Mesh integrity checks follow every storm.",
            "Seed-set counting diaries before harvest work.",
            "Completion requires visits and seed set together.",
            "Zero visits record honestly when true.",
            "Low seed set informs next season ordering.",
            "Stranded assignments are interrogated first.",
            "Species performance compares across years.",
            "Death patterns only show in honest records.",
            "Season closes with a truthful colony census.",
            "Idle strong colonies remedy overloaded weak ones.",
            "Apiary space is confirmed before ordering more colonies.",
            "Forage landscape around cages shapes colony strength.",
            "Spray notification agreements protect flowering cages.",
            "Supplier emergency contacts stay with the register.",
            "Transport routes and timing are planned for live insects.",
            "Hive stands level before colonies are placed.",
            "Entrances face away from busy footpaths.",
            "Shade cloth protects colonies in hot sites.",
            "Water quality is checked for every colony.",
            "Plot references anchor colony locations precisely.",
            "Accession flowering stage is confirmed weekly.",
            "Cage neighbours are checked for contamination risk.",
            "Isolation distances separate flowering cages.",
            "Crop stage records at assignment time.",
            "Weather delays trigger assignment reviews.",
            "Entrance traffic monitors at peak foraging hours.",
            "Pollen loads entering colonies show forage quality.",
            "Robbing between colonies is watched in dearth.",
            "Ventilation protects colonies in hot glasshouses.",
            "Flower density records beside visit counts.",
            "Seed-set samples photograph when counts dispute.",
            "Harvest labels reconcile with completed assignments.",
            "Counted samples store until season audit.",
            "Low seed set reports to curators promptly.",
            "Cage diaries close with completion dates.",
            "Suppliers compare by colony survival rates.",
            "Spray records audit against colony deaths.",
            "Forage planting plans follow season review.",
            "Cage mesh condition reviews annually.",
            "Pollination costs summarise per accession.",
            "Queen cells signal swarm preparation early.",
            "Brood patterns reveal queen performance honestly.",
            "Mite counts trigger treatment thresholds.",
            "Honey supers never block brood inspections.",
            "Entrance reducers guard weak colonies.",
            "Pollen traps sample forage diversity.",
            "Scale telemetry tracks colony weight change.",
            "Acoustic sensors flag queenless colonies.",
            "Hedgerows feed pollinators between crops.",
            "Cover crops bridge forage gaps in season.",
            "Colony insurance is checked where available.",
            "Delivery vehicle access reaches every cage.",
            "Mite monitoring supplies order in advance.",
            "Replacement terms cover dead arrivals.",
            "Hive lids carry inspection dates visibly.",
            "Colony weight records at installation.",
            "Rarest accessions receive strongest colonies.",
            "Backup colonies stand ready each flush.",
            "Visit counts bracket rainfall events.",
            "Harvested seed weighs per assignment.",
            "Empty pods count in seed-set samples.",
            "Suppliers rank by survival and seed set.",
        ],
    }


__all__ = [
    "assign_preview",
    "briefing",
    "checklist",
    "colony_briefing",
    "colony_quality",
    "complete_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
]
