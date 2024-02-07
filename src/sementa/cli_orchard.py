"""CLI handlers for seed orchard blocks, trees, and harvests."""

from sementa import cli_support as cli
from sementa import orchard, orchard_depth, orchard_reports

_ORCHARD_COMMANDS = (
    (
        "create",
        "lay out a planned orchard block",
        "--code! --name! --site! --purpose=seed_production@ORCHARD_PURPOSES"
        " --focus-accession-id:int --planting-year!:int --row-count!:int"
        " --trees-per-row!:int --spacing-m!:float --row-spacing-m:float"
        " --isolation-distance-m:float --manager= ...notes",
    ),
    (
        "list",
        "list orchard blocks",
        "--status@ORCHARD_BLOCK_STATUSES --purpose@ORCHARD_PURPOSES --site ...page",
    ),
    ("show", "one block with stand, occupancy, and crop totals", "block_id:int"),
    (
        "transition",
        "move a block: planted, bearing, retired, or removed",
        "block_id:int target@ORCHARD_BLOCK_STATUSES --reason= --first-bearing-year:int",
    ),
    ("trees", "every tree row in one block, removals included", "block_id:int"),
    (
        "plant-tree",
        "plant one tree into one grid position",
        "block_id:int --accession-id!:int --row-number!:int --position!:int"
        " --planted-date! --clone-code= --rootstock="
        " --health-status=healthy@ORCHARD_TREE_HEALTH_STATUSES",
    ),
    (
        "tree-health",
        "record a health inspection of a standing tree",
        "tree_id:int --health-status!@ORCHARD_TREE_HEALTH_STATUSES",
    ),
    (
        "remove-tree",
        "take a tree out, reason recorded, position freed",
        "tree_id:int --reason! --removed-date",
    ),
    ("harvests", "every picking recorded for one block", "block_id:int"),
    (
        "record-harvest",
        "record one picking from a bearing block",
        "block_id:int --season-year!:int --harvest-date! --quantity-kg!:float"
        " --seeds-collected=0:int ...notes",
    ),
    (
        "harvest-transition",
        "test, bank, or reject one picking",
        "harvest_id:int target@ORCHARD_HARVEST_STATUSES"
        " --germination-percent:float --destination-lot-code= --reason=",
    ),
    ("capacity", "grid capacity against standing trees, per block"),
    ("health", "standing-tree health census, unhealthiest blocks first"),
    ("yield", "crop by season, picked against banked", "--block-id:int"),
    ("isolation", "blocks inside the isolation floor (exit 1 if any)"),
    ("ageing", "blocks due a retirement review (exit 1 if any)", "--min-age-years=30:int"),
    ("attention", "severity-ranked orchard work list (exit 1 if any)"),
    ("dashboard", "orchard health at a glance (exit 1 if attention)"),
    ("briefing", "one block as its manager reads it", "block_id:int"),
    ("checklist", "ordered steps for one orchard phase", "phase"),
    ("glossary", "orchard terms in teaching order"),
    ("faq", "questions new orchard staff ask first"),
    ("quality", "audit-readiness grade for one block", "block_id:int"),
    ("portfolio-quality", "every standing block graded, worst first"),
    ("preview-retire", "what retiring a block would strand", "block_id:int"),
    ("forecast", "next crop from recent seasons", "block_id:int --season-year:int"),
    ("methods", "orchard definitions and thresholds"),
)


_ORCHARD_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        orchard.create_block,
        "code name site purpose focus_accession_id planting_year row_count"
        " trees_per_row spacing_m row_spacing_m isolation_distance_m manager notes",
    ),
    "list": cli.listing(orchard.list_blocks, "status purpose site limit offset"),
    "show": cli.answer(orchard_reports.block_summary, by="block_id"),
    "transition": cli.record(
        orchard.transition_block, "reason first_bearing_year", by="block_id", pos="target"
    ),
    "trees": cli.listing(orchard.list_trees, by="block_id"),
    "plant-tree": cli.record(
        orchard.plant_tree,
        "accession_id row_number position planted_date clone_code rootstock" " health_status",
        by="block_id",
    ),
    "tree-health": cli.record(orchard.update_tree_health, "health_status", by="tree_id"),
    "remove-tree": cli.record(orchard.remove_tree, "reason removed_date", by="tree_id"),
    "harvests": cli.listing(orchard.list_harvests, by="block_id"),
    "record-harvest": cli.record(
        orchard.record_harvest,
        "season_year harvest_date quantity_kg seeds_collected notes",
        by="block_id",
    ),
    "harvest-transition": cli.record(
        orchard.transition_harvest,
        "germination_percent destination_lot_code reason",
        by="harvest_id",
        pos="target",
    ),
    "capacity": cli.answer(orchard_reports.capacity_report),
    "health": cli.answer(orchard_reports.health_census),
    "yield": cli.answer(orchard_reports.harvest_yield, "block_id"),
    "isolation": cli.flagged_answer(orchard_reports.isolation_audit),
    "ageing": cli.flagged_answer(orchard_reports.ageing_blocks, "min_age_years"),
    "attention": cli.flagged_answer(orchard_reports.attention_list),
    "dashboard": cli.dashboard(orchard_reports.orchard_dashboard),
    "briefing": cli.answer(orchard_depth.block_briefing, by="block_id"),
    "checklist": cli.answer(orchard_depth.checklist, "phase"),
    "glossary": cli.answer(orchard_depth.glossary),
    "faq": cli.answer(orchard_depth.frequently_asked),
    "quality": cli.answer(orchard_depth.block_quality, by="block_id"),
    "portfolio-quality": cli.answer(orchard_depth.portfolio_quality),
    "preview-retire": cli.answer(orchard_depth.retire_preview, by="block_id"),
    "forecast": cli.answer(orchard_depth.harvest_forecast, "season_year", by="block_id"),
    "methods": cli.answer(orchard_depth.method_notes),
}


GROUP = cli.Group(
    "orchard",
    "seed orchard and field genebank blocks",
    _ORCHARD_COMMANDS,
    _ORCHARD_HANDLERS,
)
