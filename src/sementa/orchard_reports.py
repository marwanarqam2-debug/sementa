"""Orchard reports: occupancy, health, yield, isolation, and ageing.

A block can look fine from the gate and still be failing as a seed
factory: gaps where trees died unreplaced, disease moving down a row,
pollen arriving from a neighbour's compatible stand, crops picked and
never tested. These reports read the stand the way a manager walks
it -- how full, how healthy, how isolated, how old, and what the
harvest actually banked -- so thinning, roguing, and retirement
decisions rest on counts rather than impressions.
"""

import datetime
from typing import cast

from sementa import declarations, orchard, validation
from sementa.store import Store

# Standing blocks with their living trees: the join every orchard
# census shares, stated once as a literal fragment.
_STANDING_BLOCKS_JOIN = (
    " FROM orchard_blocks AS block"
    " LEFT JOIN orchard_trees AS tree"
    "  ON tree.block_id = block.id AND tree.removed_date IS NULL"
    " WHERE block.status IN ('planned', 'planted', 'bearing')"
    " GROUP BY block.id ORDER BY block.code"
)


def block_summary(
    store: Store, block_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One block with its stand, occupancy, and crop history totals."""
    block = orchard.get_block(store, block_id)
    living, productive = orchard.stand_counts(store, block_id)
    stand = store.fetch_one(
        "SELECT COUNT(DISTINCT accession_id) AS accessions,"
        " COUNT(DISTINCT NULLIF(clone_code, '')) AS clones"
        " FROM orchard_trees WHERE block_id = ? AND removed_date IS NULL",
        (block_id,),
    )
    crop = store.fetch_one(
        "SELECT COALESCE(SUM(CASE WHEN status = 'banked' THEN quantity_kg END), 0)"
        " AS banked_kg, COALESCE(SUM(CASE WHEN status = 'banked'"
        " THEN seeds_collected END), 0) AS banked_seeds, MAX(season_year) AS last_season,"
        " SUM(status IN ('recorded', 'tested')) AS pending"
        " FROM orchard_harvests WHERE block_id = ?",
        (block_id,),
    )
    width = (block.trees_per_row - 1) * block.spacing_m
    return {
        "block": block.as_dict(),
        "capacity": block.capacity,
        "area_ha": round(width * (block.row_count - 1) * block.row_spacing_m / 10000.0, 4),
        "age_years": validation.resolve_today(today).year - block.planting_year,
        "living_trees": living,
        "productive_trees": productive,
        "vacant_positions": block.capacity - living,
        "occupancy_percent": validation.percent(living, block.capacity),
        "accessions_represented": int(stand["accessions"]) if stand else 0,
        "clones_represented": int(stand["clones"]) if stand else 0,
        "health_counts": store.grouped_counts(
            "orchard_trees",
            "health_status",
            "block_id = ? AND removed_date IS NULL",
            (block_id,),
        ),
        "harvests_by_status": store.grouped_counts(
            "orchard_harvests", "status", "block_id = ?", (block_id,)
        ),
        "pending_harvests": int(crop["pending"] or 0) if crop else 0,
        "banked_kg": round(float(crop["banked_kg"]), 2) if crop else 0.0,
        "banked_seeds": int(crop["banked_seeds"]) if crop else 0,
        "last_harvest_season": crop["last_season"] if crop else None,
        "trees": [tree.as_dict() for tree in orchard.list_trees(store, block_id)],
        "harvests": [row.as_dict() for row in orchard.list_harvests(store, block_id)],
    }


def capacity_report(store: Store) -> dict[str, object]:
    """Every standing block's grid against the trees actually in it.

    Vacant positions are next season's beating-up list; a bearing
    block far under capacity is also under-pollinated, because the
    pollen cloud thins with the stand.
    """
    rows = store.query_dicts(
        "SELECT block.id AS block_id, block.code, block.status, block.purpose,"
        " block.site, block.row_count * block.trees_per_row AS capacity,"
        " COUNT(tree.id) AS living,"
        " COALESCE(SUM(tree.health_status IN ('healthy', 'stressed', 'diseased')), 0)"
        "  AS productive" + _STANDING_BLOCKS_JOIN
    )
    for row in rows:
        capacity = int(str(row["capacity"]))
        living = int(str(row["living"]))
        row["vacant_positions"] = capacity - living
        row["occupancy_percent"] = validation.percent(living, capacity)
    totals: dict[str, object] = {
        "blocks": len(rows),
        "capacity": sum(int(str(row["capacity"])) for row in rows),
        "living_trees": sum(int(str(row["living"])) for row in rows),
        "productive_trees": sum(int(str(row["productive"])) for row in rows),
    }
    totals["vacant_positions"] = int(str(totals["capacity"])) - int(str(totals["living_trees"]))
    totals["occupancy_percent"] = validation.percent(
        int(str(totals["living_trees"])), int(str(totals["capacity"]))
    )
    return {"blocks": rows, "totals": totals}


def health_census(store: Store) -> dict[str, object]:
    """Standing-tree health overall and per block, unhealthiest first.

    Diseased trees are a roguing decision; dead and missing trees
    still standing are a replanting decision. The census keeps the
    two apart instead of blending them into one sick number.
    """
    rows = store.query_dicts(
        "SELECT block.id AS block_id, block.code, block.status,"
        " COUNT(tree.id) AS living,"
        " COALESCE(SUM(tree.health_status = 'healthy'), 0) AS healthy,"
        " COALESCE(SUM(tree.health_status = 'stressed'), 0) AS stressed,"
        " COALESCE(SUM(tree.health_status = 'diseased'), 0) AS diseased,"
        " COALESCE(SUM(tree.health_status = 'dead'), 0) AS dead,"
        " COALESCE(SUM(tree.health_status = 'missing'), 0) AS missing" + _STANDING_BLOCKS_JOIN
    )
    for row in rows:
        living = int(str(row["living"]))
        unwell = sum(int(str(row[key])) for key in ("diseased", "dead", "missing"))
        row["unwell_trees"] = unwell
        row["unwell_percent"] = validation.percent(unwell, living)
    rows.sort(key=lambda row: (-(float(str(row["unwell_percent"] or 0))), str(row["code"])))
    overall = store.grouped_counts("orchard_trees", "health_status", "removed_date IS NULL")
    return {
        "standing_trees": sum(overall.values()),
        "by_health": overall,
        "diseased_trees": overall.get("diseased", 0),
        "dead_or_missing_trees": overall.get("dead", 0) + overall.get("missing", 0),
        "blocks": rows,
    }


def harvest_yield(store: Store, block_id: int | None = None) -> dict[str, object]:
    """Crop by season: picked, banked, rejected, and germination seen.

    Banked kilograms are the number the vault feels; picked-but-
    rejected seasons stay visible so a block that crops heavily and
    banks nothing cannot hide behind its picking weight.
    """
    if block_id is not None:
        orchard.get_block(store, block_id)
    rows = store.query_dicts(
        "SELECT season_year, COUNT(*) AS harvests,"
        " COUNT(DISTINCT block_id) AS blocks_cropping,"
        " ROUND(SUM(quantity_kg), 2) AS picked_kg,"
        " SUM(seeds_collected) AS seeds_collected,"
        " ROUND(COALESCE(SUM(CASE WHEN status = 'banked' THEN quantity_kg END), 0), 2)"
        "  AS banked_kg,"
        " COALESCE(SUM(CASE WHEN status = 'banked' THEN seeds_collected END), 0)"
        "  AS banked_seeds,"
        " SUM(status = 'rejected') AS rejected,"
        " SUM(status IN ('recorded', 'tested')) AS pending,"
        " ROUND(AVG(CASE WHEN status IN ('tested', 'banked')"
        "  THEN germination_percent END), 1) AS mean_germination_percent"
        " FROM orchard_harvests WHERE (? IS NULL OR block_id = ?)"
        " GROUP BY season_year ORDER BY season_year",
        (block_id, block_id),
    )
    totals: dict[str, object] = {
        "seasons": len(rows),
        "harvests": sum(int(str(row["harvests"])) for row in rows),
        "picked_kg": round(sum(float(str(row["picked_kg"])) for row in rows), 2),
        "banked_kg": round(sum(float(str(row["banked_kg"])) for row in rows), 2),
        "banked_seeds": sum(int(str(row["banked_seeds"])) for row in rows),
        "rejected": sum(int(str(row["rejected"])) for row in rows),
        "pending": sum(int(str(row["pending"])) for row in rows),
    }
    totals["banked_share_percent"] = validation.percent(
        float(str(totals["banked_kg"])), float(str(totals["picked_kg"]))
    )
    return {"block_id": block_id, "seasons": rows, "totals": totals}


def isolation_audit(
    store: Store, *, floor_m: float = declarations.ORCHARD_ISOLATION_FLOOR_M
) -> list[dict[str, object]]:
    """Planted/bearing blocks inside the isolation floor, worst first.

    A missing distance is listed ahead of a short one: unknown pollen
    neighbourhood is worse than a known shortfall somebody accepted.
    Planned blocks are excluded -- their isolation can still move.
    """
    floor = validation.require_number("floor_m", floor_m, minimum=0.0, maximum=100000.0)
    rows = store.query_dicts(
        "SELECT id AS block_id, code, status, site, purpose, isolation_distance_m"
        " FROM orchard_blocks WHERE status IN ('planted', 'bearing')"
        " AND (isolation_distance_m IS NULL OR isolation_distance_m < ?)"
        " ORDER BY isolation_distance_m IS NOT NULL, isolation_distance_m, code",
        (floor,),
    )
    for row in rows:
        distance = row["isolation_distance_m"]
        row["floor_m"] = floor
        row["missing"] = distance is None
        row["shortfall_m"] = None if distance is None else round(floor - float(str(distance)), 1)
    return rows


def ageing_blocks(
    store: Store,
    *,
    min_age_years: int = declarations.ORCHARD_AGEING_REVIEW_YEARS,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Standing blocks old enough to face a retirement review, oldest first."""
    minimum = validation.require_int("min_age_years", min_age_years, minimum=1, maximum=500)
    day = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT block.id AS block_id, block.code, block.status, block.site,"
        " block.planting_year, block.first_bearing_year,"
        " block.row_count * block.trees_per_row AS capacity,"
        " (SELECT COUNT(*) FROM orchard_trees AS tree"
        "  WHERE tree.block_id = block.id AND tree.removed_date IS NULL) AS living,"
        " (SELECT MAX(season_year) FROM orchard_harvests AS crop"
        "  WHERE crop.block_id = block.id) AS last_harvest_season,"
        " (SELECT ROUND(COALESCE(SUM(quantity_kg), 0), 2) FROM orchard_harvests AS crop"
        "  WHERE crop.block_id = block.id AND crop.status = 'banked') AS banked_kg"
        " FROM orchard_blocks AS block"
        " WHERE block.status IN ('planted', 'bearing') AND ? - block.planting_year >= ?"
        " ORDER BY block.planting_year, block.code",
        (day.year, minimum),
    )
    for row in rows:
        row["age_years"] = day.year - int(str(row["planting_year"]))
        first = row["first_bearing_year"]
        row["years_bearing"] = None if first is None else day.year - int(str(first))
        row["occupancy_percent"] = validation.percent(
            int(str(row["living"])), int(str(row["capacity"]))
        )
    return rows


def _stale_harvests(store: Store, day: datetime.date) -> list[dict[str, object]]:
    """Recorded crops still untested past the stale window."""
    cutoff = day - datetime.timedelta(days=declarations.ORCHARD_UNTESTED_HARVEST_DAYS)
    rows = store.query_dicts(
        "SELECT crop.id AS harvest_id, block.code AS block_code, crop.season_year,"
        " crop.harvest_date, crop.quantity_kg"
        " FROM orchard_harvests AS crop"
        " JOIN orchard_blocks AS block ON block.id = crop.block_id"
        " WHERE crop.status = 'recorded' AND crop.harvest_date < ?"
        " ORDER BY crop.harvest_date, crop.id",
        (cutoff.isoformat(),),
    )
    for row in rows:
        picked = datetime.date.fromisoformat(str(row["harvest_date"]))
        row["age_days"] = (day - picked).days
    return rows


def attention_list(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Every orchard problem queue as one severity-ranked work list."""
    day = validation.resolve_today(today)
    items: list[dict[str, object]] = []

    def add(kind: str, severity: str, block_code: object, detail: str, **extra: object) -> None:
        items.append(
            {
                "kind": kind,
                "severity": severity,
                "block_code": block_code,
                "detail": detail,
                **extra,
            }
        )

    census = health_census(store)
    for row in cast(list[dict[str, object]], census["blocks"]):
        if int(str(row["diseased"])):
            add(
                "diseased_trees",
                "high",
                row["code"],
                f"{row['diseased']} diseased tree(s) standing; rogue or treat",
                count=int(str(row["diseased"])),
            )
        dead = int(str(row["dead"])) + int(str(row["missing"]))
        if dead:
            add(
                "dead_or_missing_trees",
                "medium",
                row["code"],
                f"{dead} dead/missing tree(s) holding positions",
                count=dead,
            )
    low = declarations.ORCHARD_LOW_OCCUPANCY_PERCENT
    for row in cast(list[dict[str, object]], capacity_report(store)["blocks"]):
        occupancy = row["occupancy_percent"]
        if (
            row["status"] in ("planted", "bearing")
            and occupancy is not None
            and float(str(occupancy)) < low
        ):
            add(
                "low_occupancy",
                "medium",
                row["code"],
                f"occupancy {occupancy}% under the {low}% floor; beat up the gaps",
                occupancy_percent=occupancy,
            )
    for row in isolation_audit(store):
        severity = "high" if row["status"] == "bearing" else "medium"
        detail = (
            "isolation distance not recorded"
            if row["missing"]
            else f"isolation {row['isolation_distance_m']} m, {row['shortfall_m']} m short"
        )
        add(
            "isolation_shortfall",
            severity,
            row["code"],
            detail,
            isolation_distance_m=row["isolation_distance_m"],
        )
    for row in _stale_harvests(store, day):
        add(
            "untested_harvest",
            "high",
            row["block_code"],
            f"harvest {row['harvest_id']} picked {row['age_days']} days ago, untested",
            harvest_id=row["harvest_id"],
            age_days=row["age_days"],
        )
    for block in orchard.list_blocks(store, status="planned"):
        if block.planting_year < day.year:
            add(
                "overdue_planting",
                "medium",
                block.code,
                f"planned for {block.planting_year}, still not planted",
                planting_year=block.planting_year,
            )
    for row in ageing_blocks(store, today=day):
        if row["status"] == "bearing":
            add(
                "ageing_block",
                "low",
                row["code"],
                f"{row['age_years']} years from planting; retirement review due",
                age_years=row["age_years"],
            )
    items.sort(
        key=lambda item: (
            validation.SEVERITY_RANK[str(item["severity"])],
            str(item["block_code"]),
            str(item["kind"]),
        )
    )
    return items


def orchard_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Orchard health at a glance; unhealthy while any queue is non-empty."""
    day = validation.resolve_today(today)
    census = health_census(store)
    capacity = capacity_report(store)
    isolation = isolation_audit(store)
    stale = _stale_harvests(store, day)
    ageing = [row for row in ageing_blocks(store, today=day) if row["status"] == "bearing"]
    overdue = [
        block
        for block in orchard.list_blocks(store, status="planned")
        if block.planting_year < day.year
    ]
    low = declarations.ORCHARD_LOW_OCCUPANCY_PERCENT
    thin = [
        row
        for row in cast(list[dict[str, object]], capacity["blocks"])
        if row["status"] in ("planted", "bearing")
        and row["occupancy_percent"] is not None
        and float(str(row["occupancy_percent"])) < low
    ]
    banked = store.fetch_one(
        "SELECT ROUND(COALESCE(SUM(quantity_kg), 0), 2) AS kg,"
        " COALESCE(SUM(seeds_collected), 0) AS seeds"
        " FROM orchard_harvests WHERE status = 'banked'"
    )
    return validation.checked_dashboard(
        (int(str(census["diseased_trees"])), "{n} diseased tree(s) standing"),
        (int(str(census["dead_or_missing_trees"])), "{n} dead/missing tree(s) in positions"),
        (len(thin), "{n} planted/bearing block(s) under the occupancy floor"),
        (len(isolation), "{n} block(s) inside the isolation floor"),
        (len(stale), "{n} recorded harvest(s) stale and untested"),
        (len(overdue), "{n} planned block(s) past their planting year"),
        (len(ageing), "{n} bearing block(s) due a retirement review"),
        as_of=day.isoformat(),
        blocks=store.count("orchard_blocks"),
        by_status=store.grouped_counts("orchard_blocks", "status"),
        by_purpose=store.grouped_counts("orchard_blocks", "purpose"),
        standing_trees=census["standing_trees"],
        by_health=census["by_health"],
        capacity=capacity["totals"],
        harvests_by_status=store.grouped_counts("orchard_harvests", "status"),
        banked_kg=float(banked["kg"]) if banked else 0.0,
        banked_seeds=int(banked["seeds"]) if banked else 0,
        attention_items=attention_list(store, today=day),
    )
