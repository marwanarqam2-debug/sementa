"""Crossing reports: adequacy, synchrony, seed set, season workload.

A crossing block makes three promises -- enough parents to hold the
accession's diversity, parents in flower together, and seed from the
combinations attempted -- and these reports audit each one while the
season can still be corrected. Parent adequacy is judged in plants
against the regeneration minimum for the mating system, synchrony
in shared flowering days, and seed set per mother x father
combination, because a block average hides the pair that never set.
Reports are ordered for correction, not for archives. Adequacy
comes first because parent numbers can still be topped up before
isolation; synchrony next because flowering windows can still be
corrected or combinations replanned while buds are closed; seed
set by combination because a failing pair can still be re-crossed
while mothers remain receptive; workload last because it explains
the season rather than changing it. Attention severity reflects
recoverability: a shortfall before isolation is a nursery job, a
shortfall discovered at pollination is a waiver decision, and a
quiet block in full flower is seed already lost. Dashboard health
is deliberately unforgiving: any high-severity attention item
makes the ledger unhealthy, because crossing seasons are short
and a green dashboard that tolerates a lost cross teaches crews
to ignore it. Season workload counts events by kind so managers
can see whether emasculation, bagging, or inspection is where
bench hours actually go, and staff the next flowering peak for
the work that exists rather than the work that was planned.
Synchrony reporting names parents without windows separately from
pairs with zero overlap, because the remedies differ: record the
dates in one case, replan combinations or stagger sowing in the
other. Adequacy separates standing plants, parent lines, and
roles present, because forty plants of one mother line and forty
plants across balanced lines are different populations wearing
the same total. Seed-set reporting sorts unassessed combinations
last with a null rate, so they remain visible without pretending
to a number. Workload by season and kind lets managers compare
planned bench time with recorded events and notice phases where
work happens but is not being recorded, which is usually where
parentage evidence quietly thins.
Harvest timing is a parentage issue as well as a seed issue:
mothers harvested separately keep combinations distinct, while a
bulk harvest for convenience converts known crosses into a
mixture whose only honest label is the block. Germination samples
drawn per mother line let viability problems be traced to a
combination, a harvest date, or a drying batch instead of the
whole season. Closing a block is a curatorial sign-off that seed,
packets, counts, and records agree; it is deliberately separate
from harvest so discrepancies found in store can still be
recorded against an open block rather than amended into closed
history. Cancelled blocks remain in portfolio views at low
priority because their parents and events explain nursery space,
bench time, and missing seed in season reviews.
"""

import datetime
import itertools

from sementa import crossing, crossing_events, declarations, validation
from sementa.store import Store

_OPEN = ("planned", "isolated", "pollinating")


def parent_adequacy(store: Store, block_id: int) -> dict[str, object]:
    """Standing parent plants against plan and mating-system floor.

    Role split matters as much as the total: fifty plants that are
    all mothers pollinate nothing, so mother-capable and
    father-capable plants are counted separately and a missing role
    is named as its own shortfall.
    """
    block = crossing.get_block(store, block_id)
    parents = crossing.active_parents(store, block_id)
    plants = sum(parent.plant_count for parent in parents)
    mother_plants = sum(p.plant_count for p in parents if p.mother_capable)
    father_plants = sum(p.plant_count for p in parents if p.father_capable)
    minimum = crossing.minimum_parents(store, block)
    return {
        "block_code": block.code,
        "block_status": block.status,
        "mating_system": crossing.block_mating_system(store, block),
        "minimum_parents": minimum,
        "planned_parents": block.planned_parents,
        "active_parent_lines": len(parents),
        "removed_parent_lines": len(crossing.list_parents(store, block_id)) - len(parents),
        "active_parent_plants": plants,
        "mother_plants": mother_plants,
        "father_plants": father_plants,
        "shortfall_vs_minimum": max(0, minimum - plants),
        "shortfall_vs_plan": max(0, block.planned_parents - plants),
        "percent_of_minimum": validation.percent(plants, minimum),
        "percent_of_plan": validation.percent(plants, block.planned_parents),
        "roles_present": mother_plants > 0 and father_plants > 0,
        "adequate": plants >= minimum and mother_plants > 0 and father_plants > 0,
        "waiver_reason": block.waiver_reason,
    }


def overlap_pairs(store: Store, block_id: int) -> list[dict[str, object]]:
    """Every mother-capable x father-capable active pair, overlap days.

    Includes a ``both`` parent paired with itself (a controlled
    self), whose overlap is its whole window. Synchrony is overlap
    as a share of the shorter parent's window.
    """
    crossing.get_block(store, block_id)
    parents = crossing.active_parents(store, block_id)
    mothers = [parent for parent in parents if parent.mother_capable]
    fathers = [parent for parent in parents if parent.father_capable]
    pairs = []
    for mother, father in itertools.product(mothers, fathers):
        days = crossing.flowering_overlap_days(mother, father)
        windows = [
            (parent.flowering_end - parent.flowering_start).days + 1
            for parent in (mother, father)
            if parent.flowering_start is not None and parent.flowering_end is not None
        ]
        shorter = min(windows) if len(windows) == 2 else 0
        pairs.append(
            {
                "mother_label": mother.label,
                "father_label": father.label,
                "overlap_days": days,
                "synchrony_percent": validation.percent(days, shorter),
                "self_pair": mother.label == father.label,
            }
        )
    pairs.sort(key=lambda row: (-int(str(row["overlap_days"])), str(row["mother_label"])))
    return pairs


def flowering_synchrony(store: Store, block_id: int) -> dict[str, object]:
    """The mother x father overlap matrix, summarised for planning.

    Zero-overlap pairs are the actionable rows: those combinations
    cannot be made this season however good the isolation is, and
    parents with no window recorded are named separately because
    their overlap is unknown, not zero.
    """
    block = crossing.get_block(store, block_id)
    parents = crossing.active_parents(store, block_id)
    pairs = overlap_pairs(store, block_id)
    overlaps = [int(str(pair["overlap_days"])) for pair in pairs]
    cross_pairs = [pair for pair in pairs if not pair["self_pair"]]
    return {
        "block_code": block.code,
        "parent_lines": len(parents),
        "parents_without_window": [
            parent.label for parent in parents if parent.flowering_start is None
        ],
        "pairs": pairs,
        "pair_count": len(pairs),
        "cross_pair_count": len(cross_pairs),
        "pairs_with_overlap": sum(1 for days in overlaps if days > 0),
        "zero_overlap_pairs": [
            f"{pair['mother_label']} x {pair['father_label']}"
            for pair in pairs
            if not int(str(pair["overlap_days"]))
        ],
        "best_overlap_days": max(overlaps, default=0),
        "mean_overlap_days": round(sum(overlaps) / len(overlaps), 2) if overlaps else None,
        "synchrony_possible": bool(overlaps) and max(overlaps) > 0,
    }


def seed_set_by_combination(store: Store, block_id: int | None = None) -> list[dict[str, object]]:
    """Seed set per mother x father combination, worst rate first.

    Combinations pollinated but never assessed keep a null rate and
    sort last among equals: unassessed is a missing count, not a
    failure, and ranking it as 0% would libel a cross nobody checked.
    """
    if block_id is not None:
        crossing.get_block(store, block_id)
    rows = store.query_dicts(
        "SELECT block.code AS block_code, event.block_id AS block_id,"
        " event.mother_label AS mother_label,"
        " event.father_label AS father_label,"
        " SUM(event.kind = 'pollination') AS pollination_events,"
        " COALESCE(SUM(CASE WHEN event.kind = 'pollination'"
        "   THEN event.flowers_treated END), 0) AS flowers_pollinated,"
        " COALESCE(SUM(CASE WHEN event.kind = 'seed_set'"
        "   THEN event.flowers_treated END), 0) AS flowers_assessed,"
        " COALESCE(SUM(event.seed_set_count), 0) AS flowers_set,"
        " MAX(CASE WHEN event.kind = 'pollination'"
        "   THEN event.event_date END) AS last_pollination"
        " FROM crossing_events AS event"
        " JOIN crossing_blocks AS block ON block.id = event.block_id"
        " WHERE event.kind IN ('pollination', 'seed_set')"
        " AND (? IS NULL OR event.block_id = ?)"
        " GROUP BY event.block_id, event.mother_label, event.father_label"
        " ORDER BY block.code, event.mother_label, event.father_label",
        (block_id, block_id),
    )
    for row in rows:
        assessed = int(str(row["flowers_assessed"]))
        set_flowers = int(str(row["flowers_set"]))
        pollinated = int(str(row["flowers_pollinated"]))
        rate = validation.percent(set_flowers, assessed)
        row["seed_set_percent"] = rate
        row["assessed_percent"] = validation.percent(assessed, pollinated)
        row["low_seed_set"] = bool(
            assessed and rate is not None and rate < declarations.CROSSING_LOW_SEED_SET_PERCENT
        )
    rows.sort(
        key=lambda row: (
            row["seed_set_percent"] is None,
            float(str(row["seed_set_percent"] or 0)),
            str(row["block_code"]),
            str(row["mother_label"]),
        )
    )
    return rows


def season_workload(store: Store, season: str | None = None) -> list[dict[str, object]]:
    """Blocks, parents, bench events, and seed set per season.

    The planning view for next year: how many cages a season really
    carried, how much hand work it took, and what fraction of
    assessed flowers set seed across the whole crossing programme.
    """
    checked = validation.optional_text("season", season, max_length=40) or None
    rows = store.query_dicts(
        "SELECT block.season AS season, COUNT(DISTINCT block.id) AS blocks,"
        " SUM(block.status IN ('planned','isolated','pollinating'))"
        "   AS open_blocks,"
        " SUM(block.status = 'harvested') AS harvested_blocks,"
        " SUM(block.status = 'closed') AS closed_blocks,"
        " SUM(block.status = 'cancelled') AS cancelled_blocks,"
        " COALESCE(SUM(block.planned_parents), 0) AS planned_parents"
        " FROM crossing_blocks AS block"
        " WHERE (? IS NULL OR block.season = ?)"
        " GROUP BY block.season ORDER BY block.season",
        (checked, checked),
    )
    for row in rows:
        name = str(row["season"])
        parents = store.query_dicts(
            "SELECT COUNT(*) AS lines,"
            " COALESCE(SUM(parent.plant_count), 0) AS plants"
            " FROM crossing_parents AS parent"
            " JOIN crossing_blocks AS block ON block.id = parent.block_id"
            " WHERE block.season = ? AND parent.removed_reason = ''",
            (name,),
        )[0]
        events = store.query_dicts(
            "SELECT event.kind AS kind, COUNT(*) AS events,"
            " COALESCE(SUM(event.flowers_treated), 0) AS flowers,"
            " COALESCE(SUM(event.seed_set_count), 0) AS set_flowers"
            " FROM crossing_events AS event"
            " JOIN crossing_blocks AS block ON block.id = event.block_id"
            " WHERE block.season = ? GROUP BY event.kind",
            (name,),
        )
        by_kind = {str(event["kind"]): event for event in events}
        assessed = int(str(by_kind.get("seed_set", {}).get("flowers", 0)))
        set_flowers = int(str(by_kind.get("seed_set", {}).get("set_flowers", 0)))
        row["active_parent_lines"] = parents["lines"]
        row["active_parent_plants"] = parents["plants"]
        row["events_by_kind"] = {
            kind: int(str(by_kind[kind]["events"])) for kind in sorted(by_kind)
        }
        row["flowers_pollinated"] = int(str(by_kind.get("pollination", {}).get("flowers", 0)))
        row["flowers_assessed"] = assessed
        row["flowers_set"] = set_flowers
        row["seed_set_percent"] = validation.percent(set_flowers, assessed)
    return rows


def _block_attention(
    store: Store, block: crossing.CrossingBlock, day: datetime.date
) -> list[dict[str, object]]:
    """Attention rows for one open or harvested block, worst first."""
    rows: list[dict[str, object]] = []

    def add(check: str, severity: str, detail: str) -> None:
        rows.append(
            {
                "block_id": block.id,
                "block_code": block.code,
                "season": block.season,
                "status": block.status,
                "check": check,
                "severity": severity,
                "detail": detail,
            }
        )

    adequacy = parent_adequacy(store, block.id)
    if block.status in _OPEN and not adequacy["adequate"] and not block.waiver_reason:
        add(
            "parent_shortfall",
            "high" if block.status == "pollinating" else "medium",
            f"{adequacy['active_parent_plants']} of"
            f" {adequacy['minimum_parents']} minimum parent plants standing",
        )
    parents = crossing.active_parents(store, block.id)
    windowless = [parent.label for parent in parents if parent.flowering_start is None]
    if block.status in ("isolated", "pollinating") and windowless:
        add(
            "flowering_window_missing",
            "medium",
            f"no flowering window for {', '.join(windowless)}",
        )
    if block.status == "isolated":
        endings = [parent.flowering_end for parent in parents if parent.flowering_end is not None]
        if endings and min(endings) <= day + datetime.timedelta(
            days=declarations.CROSSING_FLOWERING_ENDING_DAYS
        ):
            add(
                "flowering_ending",
                "high",
                f"earliest parent finishes flowering {min(endings)};" " pollination has not begun",
            )
        synchrony = flowering_synchrony(store, block.id)
        if parents and not synchrony["synchrony_possible"]:
            add(
                "no_flowering_overlap",
                "high",
                "no mother/father pair shares a flowering day",
            )
    events = crossing.list_events(store, block.id)
    if block.status == "pollinating":
        last = max((event.event_date for event in events), default=None)
        stale_from = block.isolated_date or day
        quiet_days = (day - (last or stale_from)).days
        if quiet_days > declarations.CROSSING_STALE_EVENT_DAYS:
            add(
                "pollination_quiet",
                "high",
                f"no event for {quiet_days} days while pollinating",
            )
        if not any(event.kind == "pollination" for event in events):
            add("no_pollination_yet", "medium", "pollinating with no pollination recorded")
    if block.status == "harvested":
        totals = crossing_events.seed_set_totals(store, block.id)
        if not int(str(totals["flowers_assessed"])):
            add(
                "seed_set_unassessed",
                "medium",
                "harvested with no seed-set count on any combination",
            )
    return rows


def attention_list(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Every block needing a decision, worst severity first.

    Closed and cancelled blocks are history and never appear; the
    list is the crossing programme's morning round.
    """
    day = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for block in crossing.list_blocks(store, limit=10000):
        if block.status in (*_OPEN, "harvested"):
            rows.extend(_block_attention(store, block, day))
    rows.sort(
        key=lambda row: (
            validation.SEVERITY_RANK[str(row["severity"])],
            str(row["block_code"]),
            str(row["check"]),
        )
    )
    return rows


def crossing_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Programme health: standing blocks, seed set, and attention."""
    day = validation.resolve_today(today)
    attention = attention_list(store, today=day)
    combinations = seed_set_by_combination(store)
    assessed = sum(int(str(row["flowers_assessed"])) for row in combinations)
    set_flowers = sum(int(str(row["flowers_set"])) for row in combinations)
    high = sum(1 for row in attention if row["severity"] == "high")
    return validation.checked_dashboard(
        (high, "{n} high-severity crossing item(s) need a decision"),
        (
            sum(1 for row in attention if row["check"] == "parent_shortfall"),
            "{n} block(s) below the parent-plant floor",
        ),
        (
            sum(1 for row in attention if row["check"] == "seed_set_unassessed"),
            "{n} harvested block(s) with no seed-set count",
        ),
        as_of=day.isoformat(),
        blocks=store.count("crossing_blocks"),
        by_status=store.grouped_counts("crossing_blocks", "status"),
        by_isolation_method=store.grouped_counts("crossing_blocks", "isolation_method"),
        seasons=store.grouped_counts("crossing_blocks", "season"),
        parent_lines=store.count("crossing_parents"),
        events_by_kind=store.grouped_counts("crossing_events", "kind"),
        combinations=len(combinations),
        low_seed_set_combinations=sum(1 for row in combinations if row["low_seed_set"]),
        seed_set_percent=validation.percent(set_flowers, assessed),
        attention_list=attention,
    )


def block_summary(store: Store, block_id: int) -> dict[str, object]:
    block = crossing.get_block(store, block_id)
    parents = crossing.list_parents(store, block_id)
    events = crossing.list_events(store, block_id)
    by_kind: dict[str, int] = {}
    for event in events:
        by_kind[event.kind] = by_kind.get(event.kind, 0) + 1
    plants = sum(parent.plant_count for parent in parents if not parent.removed)
    minimum = crossing.minimum_parents(store, block)
    standing = [parent for parent in parents if not parent.removed]
    best = max(
        (
            crossing.flowering_overlap_days(m, f)
            for m in standing
            if m.mother_capable
            for f in standing
            if f.father_capable
        ),
        default=0,
    )
    return {
        "block": block.as_dict(),
        "mating_system": crossing.block_mating_system(store, block),
        "minimum_parents": minimum,
        "active_parent_plants": plants,
        "active_parent_lines": len(standing),
        "removed_parent_lines": len(parents) - len(standing),
        "planned_parent_plants": block.planned_parents,
        "parent_shortfall": max(0, minimum - plants),
        "best_overlap_days": best,
        "events_by_kind": by_kind,
        "seed_set": crossing_events.seed_set_totals(store, block_id),
        "parents": [parent.as_dict() for parent in parents],
        "events": [event.as_dict() for event in events],
    }
