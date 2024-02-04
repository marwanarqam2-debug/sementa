"""Seed orchards and field genebank blocks: stands that crop seed.

A vault lot is finite; an orchard block is the living factory that
refills it: a grid of positions planted accession by accession --
often clone by clone on a named rootstock -- held far enough from
compatible pollen that the seed set is the seed the label claims.
The lifecycle is one-way (planned, planted, bearing, retired or
removed); a dead tree keeps its position until removal is recorded.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_getter, make_lister

# Health states in which a standing tree still sets a pickable crop;
# dead and missing trees hold a position, not a harvest.
_PRODUCTIVE_HEALTH = ("healthy", "stressed", "diseased")
_PLANTABLE_STATUSES = ("planned", "planted", "bearing")


class OrchardBlock(TimestampedRecord):
    code: str
    name: str
    site: str
    purpose: str
    focus_accession_id: int | None
    planting_year: int
    row_count: int
    trees_per_row: int
    spacing_m: float
    row_spacing_m: float
    isolation_distance_m: float | None
    status: str
    first_bearing_year: int | None
    status_reason: str
    manager: str
    notes: str

    @property
    def capacity(self) -> int:
        """Planting positions in the grid: rows times trees per row."""
        return self.row_count * self.trees_per_row

    @property
    def standing(self) -> bool:
        return self.status in _PLANTABLE_STATUSES

    DERIVED = ("capacity", "standing")


class OrchardTree(TimestampedRecord):
    block_id: int
    accession_id: int
    row_number: int
    position: int
    clone_code: str
    rootstock: str
    planted_date: datetime.date
    health_status: str
    removed_date: datetime.date | None
    removal_reason: str
    notes: str

    @property
    def standing(self) -> bool:
        return self.removed_date is None

    @property
    def productive(self) -> bool:
        return self.standing and self.health_status in _PRODUCTIVE_HEALTH

    DERIVED = ("standing", "productive")


class OrchardHarvest(TimestampedRecord):
    block_id: int
    season_year: int
    harvest_date: datetime.date
    quantity_kg: float
    seeds_collected: int
    germination_percent: float | None
    destination_lot_code: str
    status: str
    rejection_reason: str
    notes: str


get_block = make_getter("orchard_blocks", "orchard block", OrchardBlock)
list_blocks = make_lister(
    "orchard_blocks",
    OrchardBlock,
    "code",
    {
        "status": declarations.ORCHARD_BLOCK_STATUSES,
        "purpose": declarations.ORCHARD_PURPOSES,
        "site": None,
    },
)
get_tree = make_getter("orchard_trees", "orchard tree", OrchardTree)
get_harvest = make_getter("orchard_harvests", "orchard harvest", OrchardHarvest)
_BLOCK = ("orchard_blocks", "orchard block", "block_id")
list_trees = make_child_lister("orchard_trees", OrchardTree, *_BLOCK, "row_number, position, id")
list_harvests = make_child_lister(
    "orchard_harvests", OrchardHarvest, *_BLOCK, "season_year, harvest_date, id"
)


def stand_counts(store: Store, block_id: int) -> tuple[int, int]:
    """(standing, productive) tree counts; dead/missing stand but do not crop."""
    row = store.fetch_one(
        "SELECT COUNT(*) AS living, COALESCE(SUM(health_status IN"
        " ('healthy', 'stressed', 'diseased')), 0) AS productive"
        " FROM orchard_trees WHERE block_id = ? AND removed_date IS NULL",
        (block_id,),
    )
    return (int(row["living"]), int(row["productive"])) if row else (0, 0)


@transactional
def create_block(
    store: Store,
    *,
    code: str,
    name: str,
    site: str,
    planting_year: int,
    row_count: int,
    trees_per_row: int,
    spacing_m: float,
    purpose: str = "seed_production",
    focus_accession_id: int | None = None,
    row_spacing_m: float | None = None,
    isolation_distance_m: float | None = None,
    manager: str = "",
    notes: str = "",
) -> OrchardBlock:
    """Lay out a planned block; the grid is fixed, extensions are new blocks.

    A future planting year is allowed; row spacing defaults to square.
    """
    values = validation.field_values(
        "name:text200 site:text200 purpose@ORCHARD_PURPOSES"
        " focus_accession_id:opt-int1 planting_year:int1900..2100 row_count:int1..200"
        " trees_per_row:int1..500 spacing_m:num0.5..50 row_spacing_m:opt-num0.5..50"
        " isolation_distance_m:opt-num0..100000 manager:opt120 notes:opt",
        name=name,
        site=site,
        purpose=purpose,
        focus_accession_id=focus_accession_id,
        planting_year=planting_year,
        row_count=row_count,
        trees_per_row=trees_per_row,
        spacing_m=spacing_m,
        row_spacing_m=row_spacing_m,
        isolation_distance_m=isolation_distance_m,
        manager=manager,
        notes=notes,
    )
    if values["row_spacing_m"] is None:
        values["row_spacing_m"] = values["spacing_m"]
    if focus_accession_id is not None:
        focus = get_accession(store, focus_accession_id)
        if focus.status == "deaccessioned":
            raise RuleRefusedError(
                f"accession {focus.number} is deaccessioned; a block cannot be"
                " laid out around material the bank gave up"
            )
    block_id = store.create_coded_record(
        "orchard_blocks", code, {**values, "status": "planned"}, "orchard block", "orchard.create"
    )
    return get_block(store, block_id)


@transactional
def transition_block(
    store: Store,
    block_id: int,
    target: str,
    *,
    reason: str = "",
    first_bearing_year: int | None = None,
    today: datetime.date | None = None,
) -> OrchardBlock:
    """Move a block along its lifecycle, enforcing what each step means.

    Planted needs trees and its year reached; bearing a productive
    tree; closing a reason, no pending crop, ground cleared to remove.
    """
    block = get_block(store, block_id)
    checked = validation.require_choice("status", target, declarations.ORCHARD_BLOCK_STATUSES)
    validation.require_transition(
        "orchard block", block.code, block.status, checked, declarations.ORCHARD_BLOCK_TRANSITIONS
    )
    day = validation.resolve_today(today)
    extra: dict[str, object] = {}
    detail = f"{block.status} -> {checked}"
    if checked == "planted":
        if block.planting_year > day.year:
            raise RuleRefusedError(
                f"block {block.code} is laid out for {block.planting_year};"
                " it cannot be planted before its planting year"
            )
        if not stand_counts(store, block_id)[0]:
            raise RuleRefusedError(
                f"block {block.code} has no standing trees;"
                " plant the stand before marking it planted"
            )
    elif checked == "bearing":
        if not stand_counts(store, block_id)[1]:
            raise RuleRefusedError(
                f"block {block.code} has no productive trees; a stand of dead"
                " and missing trees does not come into bearing"
            )
        year = validation.require_int(
            "first_bearing_year",
            first_bearing_year if first_bearing_year is not None else day.year,
            minimum=block.planting_year,
            maximum=day.year,
        )
        extra["first_bearing_year"] = year
        detail = f"first bearing {year}"
    elif checked in ("retired", "removed"):
        extra["status_reason"] = validation.require_reason(reason)
        detail = str(extra["status_reason"])
        pending = store.count(
            "orchard_harvests", "block_id = ? AND status IN ('recorded', 'tested')", (block_id,)
        )
        if pending:
            raise RuleRefusedError(
                f"block {block.code} has {pending} harvest(s) neither banked nor"
                " rejected; settle the crop before closing the block"
            )
        if checked == "removed" and stand_counts(store, block_id)[0]:
            raise RuleRefusedError(
                f"block {block.code} still has standing trees; remove them"
                " tree by tree before removing the block"
            )
    store.transition_record(
        "orchard_blocks",
        block,
        checked,
        declarations.ORCHARD_BLOCK_TRANSITIONS,
        label="orchard block",
        action=f"orchard.{checked}",
        entity="orchard_block",
        detail=detail,
        extra=extra,
    )
    return get_block(store, block_id)


@transactional
def plant_tree(
    store: Store,
    block_id: int,
    *,
    accession_id: int,
    row_number: int,
    position: int,
    planted_date: str,
    clone_code: str = "",
    rootstock: str = "",
    health_status: str = "healthy",
) -> OrchardTree:
    """Plant one tree into one grid position of a standing block.

    Active accession, in-bounds free spot, not before planting year.
    """
    block = get_block(store, block_id)
    if not block.standing:
        raise RuleRefusedError(f"block {block.code} is {block.status}; nothing is planted into it")
    accession = get_accession(store, accession_id)
    if accession.status != "active":
        raise RuleRefusedError(
            f"accession {accession.number} is {accession.status};"
            " only active material is planted out"
        )
    row = validation.require_int("row_number", row_number, minimum=1, maximum=block.row_count)
    spot = validation.require_int("position", position, minimum=1, maximum=block.trees_per_row)
    planted = validation.parse_past_date("planted_date", planted_date)
    if planted.year < block.planting_year:
        raise ValidationError(
            f"planted_date {planted} predates block {block.code}"
            f" planting year {block.planting_year}"
        )
    occupant = store.fetch_one(
        "SELECT id FROM orchard_trees WHERE block_id = ? AND row_number = ?"
        " AND position = ? AND removed_date IS NULL",
        (block_id, row, spot),
    )
    if occupant is not None:
        raise ConflictError(
            f"row {row} position {spot} in block {block.code} already holds tree"
            f" {occupant['id']}; remove it before replanting the spot"
        )
    values = {
        **validation.field_values(
            "clone_code:opt80 rootstock:opt80" " health_status@ORCHARD_TREE_HEALTH_STATUSES",
            clone_code=clone_code,
            rootstock=rootstock,
            health_status=health_status,
        ),
        "block_id": block_id,
        "accession_id": accession_id,
        "row_number": row,
        "position": spot,
        "planted_date": planted.isoformat(),
    }
    tree_id = store.create_record(
        "orchard_trees",
        values,
        "orchard.plant_tree",
        "orchard_tree",
        f"{block.code} row {row} position {spot} accession {accession.number}",
    )
    return get_tree(store, tree_id)


@transactional
def update_tree_health(store: Store, tree_id: int, *, health_status: str) -> OrchardTree:
    """Record a fresh health inspection of a standing tree."""
    tree = get_tree(store, tree_id)
    checked = validation.require_choice(
        "health_status", health_status, declarations.ORCHARD_TREE_HEALTH_STATUSES
    )
    if not tree.standing:
        raise RuleRefusedError(
            f"tree {tree_id} was removed on {tree.removed_date}; its health record is closed"
        )
    validation.require_status_change("tree", f"#{tree_id}", tree.health_status, checked)
    store.audited_update(
        "orchard_trees",
        "health_status",
        checked,
        tree_id,
        "orchard.tree_health",
        "orchard_tree",
        f"{tree.health_status} -> {checked}",
    )
    return get_tree(store, tree_id)


@transactional
def remove_tree(
    store: Store,
    tree_id: int,
    *,
    reason: str,
    removed_date: str | None = None,
) -> OrchardTree:
    """Take a tree out, reason recorded; its position frees for replanting."""
    tree = get_tree(store, tree_id)
    checked_reason = validation.require_reason(reason)
    if not tree.standing:
        raise ConflictError(f"tree {tree_id} was already removed on {tree.removed_date}")
    removed = (
        validation.parse_past_date("removed_date", removed_date)
        if removed_date
        else validation.resolve_today(None)
    )
    validation.require_date_order("planted_date", tree.planted_date, "removed_date", removed)
    with store.transaction():
        store.execute(
            "UPDATE orchard_trees SET removed_date = ?, removal_reason = ? WHERE id = ?",
            (removed.isoformat(), checked_reason, tree_id),
        )
        store.audit("orchard.remove_tree", "orchard_tree", tree_id, checked_reason)
    return get_tree(store, tree_id)


@transactional
def record_harvest(
    store: Store,
    block_id: int,
    *,
    season_year: int,
    harvest_date: str,
    quantity_kg: float,
    seeds_collected: int = 0,
    notes: str = "",
) -> OrchardHarvest:
    """Record one picking from a bearing block; a season may hold many.

    Season is the growing year (January picks: the year just ended).
    """
    block = get_block(store, block_id)
    if block.status != "bearing":
        raise RuleRefusedError(
            f"block {block.code} is {block.status}; only a bearing block is harvested"
        )
    picked = validation.parse_past_date("harvest_date", harvest_date)
    season = validation.require_int("season_year", season_year, minimum=1900, maximum=2100)
    if season not in (picked.year, picked.year - 1):
        raise ValidationError(
            f"season_year {season} does not fit harvest_date {picked};"
            " a crop is picked in its season or the January after it"
        )
    first = block.first_bearing_year or block.planting_year
    if season < first:
        raise ValidationError(
            f"season_year {season} predates block {block.code} first bearing year {first}"
        )
    values = {
        **validation.field_values(
            "quantity_kg:num0.01..100000 seeds_collected:int0 notes:opt",
            quantity_kg=quantity_kg,
            seeds_collected=seeds_collected,
            notes=notes,
        ),
        "block_id": block_id,
        "season_year": season,
        "harvest_date": picked.isoformat(),
        "status": "recorded",
    }
    harvest_id = store.create_record(
        "orchard_harvests",
        values,
        "orchard.harvest_recorded",
        "orchard_harvest",
        f"{block.code} season {season} {values['quantity_kg']} kg",
    )
    row = store.require_row("orchard harvest", "orchard_harvests", harvest_id)
    return record_from_row(OrchardHarvest, row)


@transactional
def transition_harvest(
    store: Store,
    harvest_id: int,
    target: str,
    *,
    germination_percent: float | None = None,
    destination_lot_code: str = "",
    reason: str = "",
) -> OrchardHarvest:
    """Test, bank, or reject one crop, enforcing what each step means.

    Banked needs germination at/above the floor plus a named lot;
    rejected a reason. No code for transition_record to read.
    """
    harvest = get_harvest(store, harvest_id)
    checked = validation.require_choice("status", target, declarations.ORCHARD_HARVEST_STATUSES)
    validation.require_transition(
        "orchard harvest",
        f"#{harvest_id}",
        harvest.status,
        checked,
        declarations.ORCHARD_HARVEST_TRANSITIONS,
    )
    extra: dict[str, object] = {}
    detail = f"{harvest.status} -> {checked}"
    if checked == "tested":
        if germination_percent is None:
            raise ValidationError(
                "germination_percent is required to test a harvest;"
                " an untested crop cannot move to tested"
            )
        germination = validation.require_number(
            "germination_percent", germination_percent, minimum=0.0, maximum=100.0
        )
        extra["germination_percent"] = germination
        detail = f"germination {germination}%"
    elif checked == "banked":
        floor = declarations.ORCHARD_BANKING_GERMINATION_FLOOR
        if harvest.germination_percent is None or harvest.germination_percent < floor:
            raise RuleRefusedError(
                f"harvest {harvest_id} germinated at {harvest.germination_percent}%;"
                f" banking needs at least {floor}% -- reject it, do not bank it"
            )
        lot_code = (
            validation.require_code("destination_lot_code", destination_lot_code)
            if destination_lot_code.strip()
            else ""
        )
        if not lot_code:
            raise RuleRefusedError(
                f"harvest {harvest_id} names no destination lot;"
                " banked seed must land in a named lot"
            )
        extra["destination_lot_code"] = lot_code
        detail = f"banked as lot {lot_code}"
    elif checked == "rejected":
        extra["rejection_reason"] = validation.require_reason(reason)
        detail = str(extra["rejection_reason"])
    # One UPDATE: CHECKs tie status to its companion fields.
    fields = {"status": checked, **extra}
    assignments = ", ".join(f"{field} = ?" for field in fields)
    with store.transaction():
        store.execute(
            f"UPDATE orchard_harvests SET {assignments} WHERE id = ?",  # noqa: S608
            [*fields.values(), harvest_id],
        )
        store.audit(f"orchard.harvest_{checked}", "orchard_harvest", harvest_id, detail)
    return get_harvest(store, harvest_id)
