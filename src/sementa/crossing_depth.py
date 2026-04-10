"""Crossing depth: briefings, bench guidance, quality, previews.

The register answers what happened; this module answers what a
curator should do next -- how a block reads before sign-off, which
steps each phase of the season demands, how audit-ready the record
is, and what cancelling or topping up parents would actually change
before anyone commits to either.
Depth answers the questions reports cannot: what should this
curator do next, how ready is this record for audit, and what
would a decision strand before it is taken. Briefings lead with
blockers because a season is short and background numbers can
wait. Quality deductions are hygiene only -- missing windows,
unnamed pollinators, unassessed harvests, shortfalls without
waivers -- because breeding merit belongs to curators and
geneticists, not to a scoring function. Previews exist for the
two expensive moments, cancelling and topping up parents, where
seeing stranded flowers or remaining shortfall changes the
decision. Method notes state floors and thresholds in one place
so partner correspondence, training, and the register argue from
the same numbers. Readings collect the rules a new curator must
internalise, each one traceable to a refusal, a report, or a
checklist step elsewhere in the crossing modules.
Portfolio quality ranks worst first because management attention
is finite and flowering windows are not. A portfolio sorted by
code would bury the block that needs parents this week beneath
closed history. Briefings include waiver and attention lines in
plain language because the reader may be a partner curator or an
auditor, not only the bench crew who wrote the events. Previews
never write: a preview that changed state would make curators
afraid to ask, and unasked questions are how cancellations strand
seed that a week of patience would have saved.
"""

import datetime
from typing import cast

from sementa import (
    crossing,
    crossing_events,
    crossing_guidance,
    crossing_reports,
    declarations,
    guidance,
    validation,
)
from sementa.store import Store

# Bench guidance lives in crossing_guidance/crossing_glossary so
# this module stays about reading one block; accessors re-exported
# here because the CLI asks the depth module.
checklist = crossing_guidance.checklist
glossary = crossing_guidance.glossary
frequently_asked = crossing_guidance.frequently_asked


def method_guidance(store: Store, method: str) -> dict[str, object]:
    """Working notes for one isolation method."""
    return guidance.guidance_payload("method", method, crossing_guidance.METHOD_GUIDANCE)


def block_briefing(store: Store, block_id: int, *, today: datetime.date | None = None) -> str:
    """One block as the curator reads it before signing the season off."""
    day = validation.resolve_today(today)
    summary = crossing_reports.block_summary(store, block_id)
    block = crossing.get_block(store, block_id)
    adequacy = crossing_reports.parent_adequacy(store, block_id)
    seed_set = summary["seed_set"]
    seed_set = cast(dict[str, object], seed_set)
    lines = [
        f"CROSSING BLOCK {block.code} -- season {block.season}, {block.status}",
        f"Isolation {block.isolation_method}"
        + (f", pollinator {block.pollinator}" if block.pollinator else "")
        + f"; mating system {summary['mating_system']}.",
        f"Parents: {adequacy['active_parent_plants']} plants standing"
        f" ({adequacy['mother_plants']} mother-capable,"
        f" {adequacy['father_plants']} father-capable) against a floor of"
        f" {adequacy['minimum_parents']} and a plan of"
        f" {adequacy['planned_parents']}.",
        f"Best flowering overlap {summary['best_overlap_days']} day(s);"
        f" events {summary['events_by_kind'] or 'none recorded'}.",
    ]
    if seed_set["flowers_assessed"]:
        lines.append(
            f"Seed set {seed_set['seed_set_percent']}%"
            f" ({seed_set['flowers_set']} of {seed_set['flowers_assessed']}"
            f" assessed flowers, {seed_set['assessed_percent']}% of"
            f" {seed_set['flowers_pollinated']} pollinated)."
        )
    elif seed_set["flowers_pollinated"]:
        lines.append(
            f"{seed_set['flowers_pollinated']} flowers pollinated,"
            " none assessed for seed set yet."
        )
    if block.waiver_reason:
        lines.append(f"Population waiver: {block.waiver_reason}")
    if block.closure_reason:
        lines.append(f"Closure: {block.closure_reason}")
    attention = [
        row
        for row in crossing_reports.attention_list(store, today=day)
        if row["block_id"] == block_id
    ]
    for row in attention:
        lines.append(f"ATTENTION [{row['severity']}] {row['check']}: {row['detail']}")
    return "\n".join(lines)


def block_quality(
    store: Store, block_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness score and findings for one block.

    Findings are record-hygiene, not breeding judgement: a block can
    grade audit-ready and still be the wrong cross, but a block that
    grades poorly cannot prove afterwards what cross it was.
    """
    day = validation.resolve_today(today)
    block = crossing.get_block(store, block_id)
    adequacy = crossing_reports.parent_adequacy(store, block_id)
    synchrony = crossing_reports.flowering_synchrony(store, block_id)
    totals = crossing_events.seed_set_totals(store, block_id)
    grade = guidance.Deductions()
    shortfall = int(str(adequacy["shortfall_vs_minimum"]))
    missing = cast(list[str], synchrony["parents_without_window"])
    grade.deduct(
        min(35.0, 5.0 + shortfall),
        f"{shortfall} parent plants below the mating-system floor",
        when=bool(shortfall and not block.waiver_reason),
    )
    grade.deduct(
        min(20.0, 5.0 * len(missing)),
        f"no flowering window for {', '.join(missing)}",
        when=bool(missing),
    )
    grade.deduct(
        25.0,
        "no mother/father pair shares a flowering day",
        when=block.status in ("isolated", "pollinating") and not synchrony["synchrony_possible"],
    )
    grade.deduct(
        10.0,
        "cage block with no pollinator named",
        when=block.isolation_method == "cage" and not block.pollinator,
    )
    grade.deduct(
        20.0,
        "harvested with no seed-set assessment",
        when=block.status in ("harvested", "closed") and not totals["flowers_assessed"],
    )
    attention = [
        row
        for row in crossing_reports.attention_list(store, today=day)
        if row["block_id"] == block_id and row["severity"] == "high"
    ]
    grade.deduct(
        min(20.0, 10.0 * len(attention)),
        f"{len(attention)} high-severity attention item(s) open",
        when=bool(attention),
    )
    return grade.payload("block_code", block.code, block_status=block.status)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every block graded, worst first."""
    return guidance.portfolio(store, crossing.list_blocks(store, limit=10000), block_quality, today)


def cancel_preview(store: Store, block_id: int) -> dict[str, object]:
    """What cancelling now would strand, before anyone signs it.

    Pollinated flowers and assessed seed set are work already spent;
    the preview states them so a cancellation is a decision about
    real seed, not about a row in a register.
    """
    block = crossing.get_block(store, block_id)
    totals = crossing_events.seed_set_totals(store, block_id)
    events = crossing.list_events(store, block_id)
    return {
        "block_code": block.code,
        "block_status": block.status,
        "cancellable": block.status in ("planned", "isolated", "pollinating"),
        "reason_required": True,
        "parent_lines_standing": len(crossing.active_parents(store, block_id)),
        "parent_plants_standing": sum(
            parent.plant_count for parent in crossing.active_parents(store, block_id)
        ),
        "events_recorded": len(events),
        "flowers_pollinated": totals["flowers_pollinated"],
        "flowers_set": totals["flowers_set"],
        "linked_regeneration_cycle_id": block.regeneration_cycle_id,
        "consequence": (
            "harvested seed exists; close the block instead"
            if block.status == "harvested"
            else "block and its events stay readable as cancelled history"
            if block.status in ("planned", "isolated", "pollinating")
            else f"block is already {block.status}"
        ),
    }


def parent_shortfall_preview(
    store: Store, block_id: int, *, additional_plants: int = 0
) -> dict[str, object]:
    """Adequacy if ``additional_plants`` parent plants were added.

    Answers the nursery question -- how many more plants of the
    standing lines must survive to clear the floor -- without
    writing anything. Role balance is reported as-is: extra plants
    of the wrong role do not fix a missing one.
    """
    extra = validation.require_int("additional_plants", additional_plants, minimum=0)
    adequacy = crossing_reports.parent_adequacy(store, block_id)
    standing = int(str(adequacy["active_parent_plants"]))
    minimum = int(str(adequacy["minimum_parents"]))
    planned = int(str(adequacy["planned_parents"]))
    projected = standing + extra
    return {
        "block_code": adequacy["block_code"],
        "block_status": adequacy["block_status"],
        "mating_system": adequacy["mating_system"],
        "minimum_parents": minimum,
        "planned_parents": planned,
        "standing_plants": standing,
        "additional_plants": extra,
        "projected_plants": projected,
        "plants_still_needed_for_minimum": max(0, minimum - projected),
        "plants_still_needed_for_plan": max(0, planned - projected),
        "roles_present": adequacy["roles_present"],
        "would_be_adequate": projected >= minimum and bool(adequacy["roles_present"]),
        "waiver_would_be_needed": projected < minimum,
    }


def method_notes(store: Store) -> dict[str, object]:
    """The crossing method as structured notes: floors and thresholds."""
    return {
        "isolation_methods": list(declarations.CROSSING_ISOLATION_METHODS),
        "parent_floor": {
            "basis": "regeneration minimum population for the mating system,"
            " counted in standing parent plants",
            "by_mating_system": dict(declarations.MINIMUM_REGENERATION_POPULATION),
            "waiver": "pollinating below the floor needs a waiver reason",
        },
        "flowering": {
            "overlap": "inclusive shared days between mother and father windows",
            "unrecorded_window": "overlaps nothing provably; pollination refused",
            "ending_alert_days": declarations.CROSSING_FLOWERING_ENDING_DAYS,
        },
        "seed_set": {
            "definition": "flowers that set seed over flowers assessed,"
            " per mother x father combination",
            "low_percent": declarations.CROSSING_LOW_SEED_SET_PERCENT,
            "assessed_cap": "assessed flowers never exceed pollinated flowers",
        },
        "stale_event_days": declarations.CROSSING_STALE_EVENT_DAYS,
        "lifecycle": {
            "statuses": list(declarations.CROSSING_STATUSES),
            "transitions": {
                status: list(targets)
                for status, targets in declarations.CROSSING_TRANSITIONS.items()
            },
        },
        "event_kinds": list(declarations.CROSSING_EVENT_KINDS),
        "parent_roles": list(declarations.CROSSING_PARENT_ROLES),
        "readings": [
            "Isolation is entered before pollen moves, never assumed.",
            "Parent plants are counted against the mating-system floor.",
            "A waiver records judgement; it does not erase the shortfall.",
            "Flowering windows are pairs of dates or honestly absent.",
            "Overlap is inclusive shared days between mother and father.",
            "Pollination requires both parents in flower on the day.",
            "Emasculation precedes hand pollination of that mother.",
            "Bagging precedes pollination and unbagging follows receptivity.",
            "A cage without a named pollinator is not yet a crossing unit.",
            "Distance isolation is inspected, not merely measured once.",
            "Volunteers inside isolation are unnamed parents until rogued.",
            "Seed set is counted later, on the mother, per combination.",
            "Assessed flowers never exceed pollinated flowers.",
            "Low seed set is investigated by combination, not averaged.",
            "Quiet blocks in season are crosses being missed.",
            "Harvest keeps mother lines separate where parentage matters.",
            "Packets carry block, mother, father, and season together.",
            "Cancellation before harvest always carries a reason.",
            "Harvested blocks close; they are never cancelled away.",
            "Quality grades rank record hygiene, not breeding merit.",
            "Previews state consequences before expensive decisions.",
            "Briefings put blockers before background numbers.",
            "Guidance phases follow the season from planning to harvest.",
            "Method guidance differs because isolation failures differ.",
            "Glossary order is teaching order for new crossing hands.",
            "Questions are reviewed when protocols or floors change.",
            "Thresholds live in declarations, stated exactly once.",
            "Attention lists exit nonzero while work is required.",
            "Parent adequacy separates plants, lines, and roles.",
            "Synchrony reports name parents without flowering windows.",
            "Season workload shows where bench time actually went.",
            "Operator attribution makes hand-work training possible.",
            "Roguing reasons teach the next season's parent selection.",
            "Spare parents protect the floor against ordinary losses.",
            "Wide crosses are deliberate, named, and active-accession only.",
            "Regeneration links show which cycle a block served.",
            "Audit readiness means parentage can be proved afterwards.",
            "Stray pollen is undetectable in the packet, so prevention rules.",
            "Records corrected by amendment keep the season honest.",
            "A closed block's seed set remains readable for planning.",
            "A breach is judged by its exposure window, not its discovery date.",
            "Equal seed per mother protects breadth better than bulk by yield.",
            "The pollinizer is a plant; the pollinator is an animal.",
            "Unpollinated bagged controls measure selfing nobody can see.",
            "Edge seed is evidence and is harvested separately from core seed.",
            "Test pollen viability before blaming incompatibility for failure.",
            "Cage layout is genetic design: fathers belong interspersed.",
            "Temporal isolation works only with windows recorded on both sides.",
            "Identity doubt quarantines a seed lot; it is never blended away.",
            "Contribution balance matters as much as the parent plant count.",
            "Sentinel plants measure the pollen pressure isolation must exclude.",
            "Pollen dose is standardised so seed set compares parentage, not brushes.",
            "Stored pollen is retested before a mother is asked to trust it.",
            "Visit counts by line reveal parents pollinators are silently skipping.",
            "Seeds per fruit and fruit set answer different questions; report both.",
            "Harvest follows a maturity index per combination, not the calendar.",
            "A waiver states effective population size, not only plants missing.",
            "Entry discipline is crossing technique: contamination walks in on people.",
            "Bud-stage scoring forecasts tomorrow's bench list from today's plants.",
            "Marker paternity audits turn parentage claims into measured rates.",
        ],
    }
