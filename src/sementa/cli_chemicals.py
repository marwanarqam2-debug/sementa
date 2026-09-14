"""CLI handlers for the laboratory chemical store.

The group is "chemicals" because that is what bench staff call
the cabinets, and command names follow the shelf work --
register, receive, open, consume, quarantine, release, dispose
-- so typing a step reminds the user of its gates: flammables
and corrosives have one lawful cabinet each, consumption needs
an opened batch, and disposal is reserved for expired or
quarantined lots. Reports that demand action exit nonzero:
expired stock, batches expiring inside the warning window, low
stock, and an unhealthy dashboard fail loudly in cron while
there is still time to order or clear a cabinet. Guidance
commands answer without any product on record, keeping training
material available on a fresh checkout. Preview commands sit
beside the gated operations they rehearse, so whoever finds
consume also finds preview-consume.
"""

from sementa import (
    chemicals,
    chemicals_analysis,
    chemicals_depth,
    chemicals_economics,
    chemicals_reports,
)
from sementa import cli_support as cli

_CHEMICALS_COMMANDS = (
    (
        "product-add",
        "register a reagent substance, hazard gate checked",
        "--code! --name! --cas-number= --hazard-class!@CHEMICAL_HAZARD_CLASSES"
        " --storage-zone!@CHEMICAL_STORAGE_ZONES --unit!@CHEMICAL_UNITS"
        " --reorder-level=0:float --sds-reference= ...notes",
    ),
    (
        "product-list",
        "list chemical products",
        "--status@CHEMICAL_PRODUCT_STATUSES --hazard-class@CHEMICAL_HAZARD_CLASSES"
        " --storage-zone@CHEMICAL_STORAGE_ZONES --unit@CHEMICAL_UNITS ...page",
    ),
    ("product-show", "one chemical product by id", "product_id:int"),
    ("product-withdraw", "retire a substance, reason on record", "product_id:int --reason!"),
    (
        "batch-receive",
        "book one delivered lot onto the shelf",
        "--code! --product-id!:int --lot-reference! --quantity-received!:float"
        " --received-date! --expiry-date! ...notes",
    ),
    (
        "batch-list",
        "list chemical batches, soonest expiry first",
        "--status@CHEMICAL_BATCH_STATUSES --product-id:int ...page",
    ),
    ("batch-show", "one chemical batch by id", "batch_id:int"),
    ("batch-open", "break the seal, stamping the opened date", "batch_id:int --opened-date"),
    (
        "batch-consume",
        "draw reagent from an opened batch",
        "batch_id:int --amount!:float",
    ),
    (
        "batch-quarantine",
        "hold a suspect lot out of use",
        "batch_id:int --reason!",
    ),
    (
        "batch-release",
        "return a quarantined lot to the shelf",
        "batch_id:int --reason!",
    ),
    (
        "batch-dispose",
        "write off an expired or quarantined lot",
        "batch_id:int --reason!",
    ),
    ("expired", "batches past expiry still in store (exit 1 if any)"),
    (
        "expiring-soon",
        "usable batches expiring inside the window (exit 1 if any)",
        "--within-days=30:int",
    ),
    ("low-stock", "products at or below reorder level (exit 1 if any)"),
    ("quarantine-queue", "lots on hold with reasons, soonest expiry first"),
    ("inventory", "hazard-by-zone grid of products and usable batches"),
    ("consumption", "received, remaining, and consumed per product"),
    ("product-summary", "one product whole: stock and expiry risk", "product_id:int"),
    ("dashboard", "chemical store health (exit 1 if attention)"),
    ("briefing", "the shelf as lab managers read it"),
    ("product-briefing", "one product's standing and reading", "product_id:int"),
    ("checklist", "ordered steps for one store phase", "phase"),
    ("glossary", "chemical store terms in teaching order"),
    ("faq", "questions bench staff ask first"),
    ("quality", "housekeeping grade for one product", "product_id:int"),
    ("portfolio-quality", "every demanding product graded, worst first"),
    (
        "preview-consume",
        "whether a draw would land, writing nothing",
        "batch_id:int --amount!:float",
    ),
    (
        "preview-dispose",
        "whether a write-off would land, eligibility checked",
        "batch_id:int",
    ),
    ("methods", "chemical store definitions and thresholds"),
    ("horizon", "usable batches by expiry quarter"),
    ("trend", "received and consumed quantity by receipt year"),
    ("hazard-risk", "expired and quarantined weight by hazard class"),
    ("cover", "usable cover against reorder level, thinnest first"),
    (
        "economics",
        "chemical economics overview: fates and money legs",
        "--overview-value-cents-per-unit:int"
        " --overview-disposal-cents-per-batch:int"
        " --overview-storage-cents-per-batch-day:int"
        " --overview-review-cents-per-batch:int"
        " --overview-restock-handling-cents-per-order:int",
    ),
    (
        "shelf-valuation",
        "shelf value per product, fate by fate",
        "--shelf-value-cents-per-unit:int",
    ),
    (
        "batch-fates",
        "every batch as a fate ledger line",
        "--fate-value-cents-per-unit:int --fate-disposal-cents-per-batch:int",
    ),
    (
        "expiry-waste",
        "expiry waste value and disposal handling per product",
        "--waste-value-cents-per-unit:int --waste-disposal-cents-per-batch:int",
    ),
    (
        "cabinet-occupancy",
        "cabinet batch-days, occupancy, and commitment",
        "--cabinet-cents-per-batch-day:int --cabinet-value-cents-per-unit:int",
    ),
    (
        "quarantine-hold",
        "money paused in quarantine per product",
        "--hold-value-cents-per-unit:int --hold-review-cents-per-batch:int",
    ),
    (
        "reorder-exposure",
        "cost of restoring cover to the reorder level",
        "--restock-cents-per-unit:int --restock-handling-cents-per-order:int",
    ),
    (
        "draw-economics",
        "bench consumption priced, stale bottles named",
        "--drawn-value-cents-per-unit:int",
    ),
)

_CHEMICALS_HANDLERS: dict[str, cli.Handler] = {
    "product-add": cli.record(
        chemicals.register_product,
    ),
    "product-list": cli.listing(
        chemicals.list_products,
    ),
    "product-show": cli.record(chemicals.get_product, by="product_id"),
    "product-withdraw": cli.record(chemicals.withdraw_product, by="product_id"),
    "batch-receive": cli.record(
        chemicals.receive_batch,
    ),
    "batch-list": cli.listing(
        chemicals.list_batches,
    ),
    "batch-show": cli.record(chemicals.get_batch, by="batch_id"),
    "batch-open": cli.record(chemicals.open_batch, by="batch_id"),
    "batch-consume": cli.record(chemicals.consume, by="batch_id"),
    "batch-quarantine": cli.record(chemicals.quarantine_batch, by="batch_id"),
    "batch-release": cli.record(chemicals.release_batch, by="batch_id"),
    "batch-dispose": cli.record(chemicals.dispose_expired, by="batch_id"),
    "expired": cli.flagged_answer(chemicals_reports.expired_in_stock),
    "expiring-soon": cli.flagged_answer(
        chemicals_reports.expiring_soon_queue,
    ),
    "low-stock": cli.flagged_answer(chemicals_reports.low_stock_products),
    "quarantine-queue": cli.answer(chemicals_reports.quarantined_batches),
    "inventory": cli.answer(chemicals_reports.hazard_zone_inventory),
    "consumption": cli.answer(chemicals_reports.consumption_by_product),
    "product-summary": cli.answer(chemicals_reports.product_summary, by="product_id"),
    "dashboard": cli.dashboard(chemicals_reports.chemicals_dashboard),
    "briefing": cli.answer(chemicals_depth.briefing),
    "product-briefing": cli.answer(chemicals_depth.product_briefing, by="product_id"),
    "checklist": cli.answer(
        chemicals_depth.checklist,
    ),
    "glossary": cli.answer(chemicals_depth.glossary),
    "faq": cli.answer(chemicals_depth.frequently_asked),
    "quality": cli.answer(chemicals_depth.product_quality, by="product_id"),
    "portfolio-quality": cli.answer(chemicals_depth.portfolio_quality),
    "preview-consume": cli.answer(chemicals_depth.consume_preview, by="batch_id"),
    "preview-dispose": cli.answer(chemicals_depth.dispose_preview, by="batch_id"),
    "methods": cli.answer(chemicals_depth.method_notes),
    "horizon": cli.answer(chemicals_analysis.expiry_horizon),
    "trend": cli.answer(chemicals_analysis.consumption_trend),
    "hazard-risk": cli.answer(chemicals_analysis.hazard_risk),
    "cover": cli.answer(chemicals_analysis.cover_forecast),
    "economics": cli.answer(chemicals_economics.economics_overview),
    "shelf-valuation": cli.answer(chemicals_economics.shelf_valuation),
    "batch-fates": cli.answer(chemicals_economics.batch_fate_ledger),
    "expiry-waste": cli.answer(chemicals_economics.expiry_waste_cost),
    "cabinet-occupancy": cli.answer(chemicals_economics.cabinet_occupancy_cost),
    "quarantine-hold": cli.answer(chemicals_economics.quarantine_hold_cost),
    "reorder-exposure": cli.answer(chemicals_economics.reorder_exposure),
    "draw-economics": cli.answer(chemicals_economics.draw_economics),
}

GROUP = cli.Group(
    "chemicals",
    "laboratory chemical store: reagents, batches, expiry",
    _CHEMICALS_COMMANDS,
    _CHEMICALS_HANDLERS,
)
