"""Orchard depth: briefings, bench guidance, quality, and previews.

The reports count the stand; this module reads it. A briefing turns
one block's numbers into the next jobs in order, quality grading
turns hygiene findings into a score a manager can track season to
season, and the previews answer the two expensive questions before
they are asked in earnest: what would retiring this block strand,
and what crop should next season reasonably promise.
"""

import datetime
from typing import cast

from sementa import declarations, guidance, orchard, orchard_guidance, orchard_reports, validation
from sementa.store import Store

# Bench guidance lives in orchard_guidance/orchard_glossary so this
# module stays about reading one stand; the accessors are re-exported
# here because the CLI and older callers ask the depth module.
checklist = orchard_guidance.checklist
glossary = orchard_guidance.glossary
frequently_asked = orchard_guidance.frequently_asked


def block_briefing(
    store: Store, block_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One block as its manager reads it, next jobs first."""
    day = validation.resolve_today(today)
    summary = orchard_reports.block_summary(store, block_id, today=day)
    block = orchard.get_block(store, block_id)
    living = int(str(summary["living_trees"]))
    occupancy = summary["occupancy_percent"]
    actions: list[dict[str, object]] = []

    def add(code: str, detail: str) -> None:
        actions.append({"action": code, "detail": detail})

    if block.status == "planned":
        if not living:
            add("plant_stand", f"no trees planted into {block.capacity} positions")
        else:
            add("mark_planted", f"{living} tree(s) in; record the block as planted")
        if block.planting_year < day.year:
            add("overdue", f"planned for {block.planting_year}, still unplanted")
    elif block.status in ("planted", "bearing"):
        if (
            occupancy is not None
            and float(str(occupancy)) < declarations.ORCHARD_LOW_OCCUPANCY_PERCENT
        ):
            add("beat_up_gaps", f"occupancy {occupancy}%; replant the vacant positions")
        health = cast(dict[str, int], summary["health_counts"])
        diseased = health.get("diseased", 0)
        if diseased:
            add("rogue_diseased", f"{diseased} diseased tree(s) standing")
        if block.status == "planted" and int(str(summary["productive_trees"])):
            add("assess_bearing", "productive trees standing; judge first crop year")
        if block.status == "bearing":
            pending = int(str(summary["pending_harvests"]))
            if pending:
                add("settle_harvests", f"{pending} harvest(s) awaiting test or banking")
            last = summary["last_harvest_season"]
            if last is None or int(str(last)) < day.year - 1:
                add("explain_missing_crop", "no harvest recorded for last season")
            short = [
                row for row in orchard_reports.isolation_audit(store) if row["block_id"] == block_id
            ]
            if short:
                add("review_isolation", "inside the isolation floor; seed may be crossed")
    else:
        add("closed", f"block is {block.status}; record is history")
    return {
        "block_code": block.code,
        "status": block.status,
        "purpose": block.purpose,
        "site": block.site,
        "manager": block.manager,
        "age_years": summary["age_years"],
        "capacity": summary["capacity"],
        "living_trees": living,
        "productive_trees": summary["productive_trees"],
        "occupancy_percent": occupancy,
        "accessions_represented": summary["accessions_represented"],
        "clones_represented": summary["clones_represented"],
        "health_counts": summary["health_counts"],
        "banked_kg": summary["banked_kg"],
        "banked_seeds": summary["banked_seeds"],
        "last_harvest_season": summary["last_harvest_season"],
        "next_actions": actions,
    }


def block_quality(
    store: Store, block_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness score and findings for one block.

    Deductions mirror the dashboard queues -- isolation, occupancy,
    unwell trees, stale crops, unnamed management -- so improving the
    score and clearing the dashboard are the same work.
    """
    day = validation.resolve_today(today)
    block = orchard.get_block(store, block_id)
    summary = orchard_reports.block_summary(store, block_id, today=day)
    living = int(str(summary["living_trees"]))
    grade = guidance.Deductions()
    floor = declarations.ORCHARD_ISOLATION_FLOOR_M
    occupancy = summary["occupancy_percent"]
    health = cast(dict[str, int], summary["health_counts"])
    unwell = sum(health.get(key, 0) for key in ("diseased", "dead", "missing"))
    share = 100.0 * unwell / living if living else 0.0
    standing = block.status in ("planted", "bearing")
    grade.deduct_all(
        (
            (
                20.0 if block.status == "bearing" else 10.0,
                "isolation missing or inside the floor",
                standing
                and (block.isolation_distance_m is None or block.isolation_distance_m < floor),
            ),
            (
                20.0,
                f"occupancy {occupancy}% under the floor",
                standing
                and occupancy is not None
                and float(str(occupancy)) < declarations.ORCHARD_LOW_OCCUPANCY_PERCENT,
            ),
            (
                10.0,
                f"occupancy {occupancy}% thinning",
                standing
                and occupancy is not None
                and declarations.ORCHARD_LOW_OCCUPANCY_PERCENT <= float(str(occupancy)) < 75.0,
            ),
            (
                15.0 if share > 10.0 else 5.0,
                f"{unwell} unwell tree(s) standing ({share:.1f}%)",
                bool(living and unwell),
            ),
        )
    )
    grade.deduct(5.0, "no named manager", when=not block.manager)
    cutoff = day - datetime.timedelta(days=declarations.ORCHARD_UNTESTED_HARVEST_DAYS)
    stale = store.count(
        "orchard_harvests",
        "block_id = ? AND status = 'recorded' AND harvest_date < ?",
        (block_id, cutoff.isoformat()),
    )
    grade.deduct(min(20.0, stale * 10.0), f"{stale} stale untested harvest(s)", when=bool(stale))
    grade.deduct_all(
        (
            (
                10.0,
                "bearing two seasons with nothing banked",
                block.status == "bearing"
                and block.first_bearing_year is not None
                and day.year - block.first_bearing_year >= 2
                and not float(str(summary["banked_kg"])),
            ),
            (
                10.0,
                "past its planting year, still planned",
                block.status == "planned" and block.planting_year < day.year,
            ),
        )
    )
    return grade.payload("block_code", block.code, status=block.status)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every standing block graded, worst first."""
    rows = [
        block_quality(store, block.id, today=today)
        for block in orchard.list_blocks(store)
        if block.standing
    ]
    return sorted(rows, key=lambda row: (float(str(row["score"])), str(row["block_code"])))


def retire_preview(
    store: Store, block_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """What retiring (or removing) this block would strand, before deciding."""
    block = orchard.get_block(store, block_id)
    summary = orchard_reports.block_summary(store, block_id, today=today)
    pending = int(str(summary["pending_harvests"]))
    blockers: list[str] = []
    if block.status not in ("planted", "bearing"):
        blockers.append(f"status_{block.status}")
    if pending:
        blockers.append("pending_harvests")
    only_here = store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " COUNT(*) AS trees_here"
        " FROM orchard_trees AS tree JOIN accessions AS acc ON acc.id = tree.accession_id"
        " WHERE tree.block_id = ? AND tree.removed_date IS NULL"
        " AND NOT EXISTS (SELECT 1 FROM orchard_trees AS other"
        "  WHERE other.accession_id = tree.accession_id"
        "  AND other.block_id != tree.block_id AND other.removed_date IS NULL)"
        " GROUP BY acc.id ORDER BY acc.number",
        (block_id,),
    )
    clones = store.query_dicts(
        "SELECT DISTINCT clone_code FROM orchard_trees"
        " WHERE block_id = ? AND removed_date IS NULL AND clone_code != ''"
        " ORDER BY clone_code",
        (block_id,),
    )
    return {
        "block_code": block.code,
        "status": block.status,
        "can_retire": not blockers,
        "blockers": blockers,
        "living_trees": summary["living_trees"],
        "productive_trees": summary["productive_trees"],
        "trees_to_remove_for_removal": summary["living_trees"],
        "accessions_only_here": only_here,
        "clones_present": [str(row["clone_code"]) for row in clones],
        "pending_harvests": pending,
        "banked_kg": summary["banked_kg"],
        "last_harvest_season": summary["last_harvest_season"],
    }


def harvest_forecast(
    store: Store,
    block_id: int,
    *,
    season_year: int | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Next crop from the last three cropped seasons, range included.

    A mean without its range invites false precision, so the forecast
    carries the observed spread and a confidence word tied to how
    many seasons actually cropped. No history, no forecast.
    """
    day = validation.resolve_today(today)
    block = orchard.get_block(store, block_id)
    season = validation.require_int(
        "season_year",
        season_year if season_year is not None else day.year,
        minimum=1900,
        maximum=2100,
    )
    yield_rows = cast(
        list[dict[str, object]], orchard_reports.harvest_yield(store, block_id)["seasons"]
    )
    recent = yield_rows[-3:]
    productive = orchard.stand_counts(store, block_id)[1]
    if not recent:
        return {
            "block_code": block.code,
            "season_year": season,
            "eligible": block.status == "bearing",
            "seasons_observed": 0,
            "based_on_seasons": [],
            "forecast_kg": None,
            "forecast_range_kg": None,
            "forecast_seeds": None,
            "kg_per_productive_tree": None,
            "productive_trees": productive,
            "confidence": "none",
        }
    picked = [float(str(row["picked_kg"])) for row in recent]
    seeds = [int(str(row["seeds_collected"])) for row in recent]
    forecast_kg = round(sum(picked) / len(picked), 2)
    return {
        "block_code": block.code,
        "season_year": season,
        "eligible": block.status == "bearing",
        "seasons_observed": len(recent),
        "based_on_seasons": [int(str(row["season_year"])) for row in recent],
        "forecast_kg": forecast_kg,
        "forecast_range_kg": [min(picked), max(picked)],
        "forecast_seeds": round(sum(seeds) / len(seeds)),
        "kg_per_productive_tree": (round(forecast_kg / productive, 3) if productive else None),
        "productive_trees": productive,
        "confidence": {1: "low", 2: "medium"}.get(len(recent), "high"),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Orchard definitions and the thresholds every report applies."""
    return {
        "notes": [
            "Flowering is recorded as function -- pollen shed, receptivity, "
            "pollinator activity -- because calendar overlap alone does not "
            "make seed.",
            "Clone layout respects self-incompatibility and dichogamy, "
            "placing compatible pollinisers within ordinary bee flight of "
            "every tree.",
            "Harvest lots stay separate by block, clone group, and picking "
            "date until germination evidence justifies a recorded bulking.",
            "Extraction temperature, dewinging, and cleaning settings "
            "travel with the lot, so viability losses are traceable to a "
            "process step.",
            "Filled-seed estimation by cut test or X-ray precedes banking "
            "decisions, separating an empty crop from a dead one.",
            "Genetic thinning follows progeny and flowering evidence and is "
            "timed before pollen shed, never as cosmetic tidying.",
            "Soil-borne inoculum, cold-air pooling, and dry-year water are "
            "site facts checked before planting, not problems tending can "
            "cure.",
            "Alleys are managed as pollinator habitat and machinery road "
            "together, with mowing rotated around bloom.",
            "Replacement trees get establishment-grade guards, mulch, and "
            "watering, because competing with mature neighbours is harder, "
            "not easier.",
            "Retirement closes harvests, tests, salvage, and the final "
            "clone map before grubbing, so no accession leaves the record "
            "silently.",
        ],
        "capacity": "row_count * trees_per_row positions",
        "occupancy_percent": "standing trees / capacity; dead and missing stand",
        "productive_health": ["healthy", "stressed", "diseased"],
        "banking_germination_floor_percent": declarations.ORCHARD_BANKING_GERMINATION_FLOOR,
        "isolation_floor_m": declarations.ORCHARD_ISOLATION_FLOOR_M,
        "low_occupancy_percent": declarations.ORCHARD_LOW_OCCUPANCY_PERCENT,
        "ageing_review_years": declarations.ORCHARD_AGEING_REVIEW_YEARS,
        "untested_harvest_days": declarations.ORCHARD_UNTESTED_HARVEST_DAYS,
        "block_lifecycle": {
            status: list(targets)
            for status, targets in declarations.ORCHARD_BLOCK_TRANSITIONS.items()
        },
        "harvest_lifecycle": {
            status: list(targets)
            for status, targets in declarations.ORCHARD_HARVEST_TRANSITIONS.items()
        },
    }
