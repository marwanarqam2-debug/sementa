"""CLI handlers for substrate recipes, lots, batches, and benches.

The group is "substrate" because that is the work: growing media
for glasshouse and regeneration benches. Command names follow the
media instead -- recipe, lot, batch, treatment, quality,
allocation -- so typing a step reminds the curator of its gates: a
recipe activates only at 100 percent, mixing deducts real lots or
refuses whole, a batch allocates only once treated and quality
passed, and promises never exceed the batch. Reports that demand
action exit nonzero: quarantined batches, expired stock, promises
against failed batches, low lots, and an unhealthy dashboard fail
loudly in cron while media can still be remade. Guidance commands
answer without any recipe on record. Preview commands sit beside
the gated operations they rehearse.
"""

from sementa import cli_support as cli
from sementa import (
    substrate,
    substrate_analysis,
    substrate_depth,
    substrate_economics,
    substrate_export,
    substrate_history,
    substrate_planning,
    substrate_reports,
    substrate_scenarios,
)

_SUBSTRATE_COMMANDS = (
    (
        "recipe-add",
        "register one draft growing-medium recipe",
        "--code! --name! --crop-group=general@SUBSTRATE_CROP_GROUPS"
        " --shelf-life-days=90:int ...notes",
    ),
    (
        "recipe-list",
        "list substrate recipes",
        "--status@SUBSTRATE_RECIPE_STATUSES" " --crop-group@SUBSTRATE_CROP_GROUPS ...page",
    ),
    (
        "component-add",
        "add one ingredient share to a draft recipe",
        "recipe_id:int --ingredient-kind!@SUBSTRATE_INGREDIENT_KINDS"
        " --proportion-percent!:float ...notes",
    ),
    ("component-remove", "remove one share from a draft recipe", "component_id:int"),
    ("recipe-activate", "activate a recipe summing to 100 percent", "recipe_id:int"),
    ("recipe-retire", "retire a recipe, reason kept", "recipe_id:int --reason!"),
    (
        "lot-receive",
        "register one delivered ingredient lot",
        "--code! --ingredient-kind!@SUBSTRATE_INGREDIENT_KINDS"
        " --volume-litres!:float --expiry-date! --supplier="
        " --received-date --storage-kind=dry_store@SUBSTRATE_STORAGE_KINDS"
        " --storage-location= ...notes",
    ),
    (
        "lot-list",
        "list ingredient lots, expiry first",
        "--status@SUBSTRATE_INGREDIENT_LOT_STATUSES"
        " --ingredient-kind@SUBSTRATE_INGREDIENT_KINDS"
        " --storage-kind@SUBSTRATE_STORAGE_KINDS --supplier ...page",
    ),
    (
        "lot-remaining",
        "correct a lot remainder to the counted stock",
        "lot_id:int --remaining-volume-litres!:float ...notes",
    ),
    ("lot-quarantine", "hold a lot out of mixing", "lot_id:int --reason!"),
    ("lot-release", "return a quarantined lot to stock", "lot_id:int"),
    ("lot-expire", "mark a lot expired or spoiled", "lot_id:int --reason!"),
    (
        "batch-mix",
        "mix one batch, deducting ingredient lots expiry-first",
        "--code! --recipe-id!:int --volume-litres!:float --mixed-date"
        " --storage-kind=dry_store@SUBSTRATE_STORAGE_KINDS"
        " --storage-location= ...notes",
    ),
    (
        "batch-list",
        "list substrate batches",
        "--status@SUBSTRATE_BATCH_STATUSES --recipe-id:int"
        " --storage-kind@SUBSTRATE_STORAGE_KINDS ...page",
    ),
    ("batch-quarantine", "hold a batch out of allocation", "batch_id:int --reason!"),
    ("batch-rework", "return a quarantined batch to mixed", "batch_id:int --reason!"),
    ("batch-expire", "mark a batch expired past its date", "batch_id:int --reason!"),
    ("batch-dispose", "dispose of a batch, promises settled", "batch_id:int --reason!"),
    (
        "treatment-plan",
        "plan one heat treatment run against a batch",
        "--code! --batch-id!:int --planned-date!"
        " --method=pasteurisation@SUBSTRATE_TREATMENT_METHODS"
        " --operator= ...notes",
    ),
    (
        "treatment-list",
        "list treatment runs",
        "--status@SUBSTRATE_TREATMENT_STATUSES --batch-id:int"
        " --method@SUBSTRATE_TREATMENT_METHODS ...page",
    ),
    (
        "treatment-complete",
        "close a run on measured temperature and duration",
        "treatment_id:int --temperature-c!:float"
        " --duration-minutes!:int --completed-date ...notes",
    ),
    ("treatment-fail", "record a run that broke down", "treatment_id:int --reason!"),
    ("treatment-cancel", "call a planned run off", "treatment_id:int --reason!"),
    (
        "quality-record",
        "record one pH/EC test; pass readies, fail quarantines",
        "--code! --batch-id!:int --ph!:float --ec-ms-cm!:float"
        " --tester! --crop-group@SUBSTRATE_CROP_GROUPS --test-date ...notes",
    ),
    (
        "quality-list",
        "list quality tests",
        "--batch-id:int --crop-group@SUBSTRATE_CROP_GROUPS --tester ...page",
    ),
    (
        "allocation-add",
        "promise ready batch volume to a bench or trial",
        "--code! --batch-id!:int --destination-code!"
        " --volume-litres!:float"
        " --destination-kind=bench@SUBSTRATE_DESTINATION_KINDS"
        " --allocated-date ...notes",
    ),
    (
        "allocation-list",
        "list substrate allocations",
        "--status@SUBSTRATE_ALLOCATION_STATUSES --batch-id:int"
        " --destination-kind@SUBSTRATE_DESTINATION_KINDS"
        " --destination-code ...page",
    ),
    ("allocation-use", "record promised media actually used", "allocation_id:int"),
    (
        "allocation-return",
        "release promised volume back to the batch",
        "allocation_id:int --reason!",
    ),
    (
        "allocation-cancel",
        "call a promise off before use",
        "allocation_id:int --reason!",
    ),
    ("census", "recipes by crop group and status"),
    ("ingredient-stock", "usable stock per ingredient kind"),
    ("low-stock", "lots at the low line (exit 1 if any)"),
    ("expired-stock", "expired lots holding stock (exit 1 if any)"),
    ("ready-batches", "ready batches with unpromised volume"),
    ("quarantined", "quarantined batches (exit 1 if any)"),
    ("expiring-batches", "batches expiring inside the warning window"),
    ("expired-batches", "live batches past expiry (exit 1 if any)"),
    ("allocations-at-risk", "promises against failed batches (exit 1 if any)"),
    ("dashboard", "substrate health (exit 1 if attention)"),
    ("briefing", "the media position as managers read it"),
    ("scenarios", "worked gate judgements for media training"),
    ("seasonal-readiness", "next month's media ceiling in litres"),
    ("recipe-briefing", "one recipe's standing in words", "recipe_id:int"),
    ("lot-briefing", "one ingredient lot's standing in words", "lot_id:int"),
    ("checklist", "ordered steps for one substrate phase", "phase"),
    ("glossary", "substrate terms in teaching order"),
    ("faq", "questions media keepers ask first"),
    ("quality", "housekeeping grade for one batch", "batch_id:int"),
    ("portfolio-quality", "every live batch graded, worst first"),
    ("preview-activation", "whether a recipe would activate", "recipe_id:int"),
    (
        "preview-mixing",
        "whether a batch would mix, stock rehearsed",
        "recipe_id:int --volume-litres:float --mixed-date",
    ),
    (
        "preview-treatment",
        "whether stated figures would pass a method window",
        "batch_id:int --method=pasteurisation@SUBSTRATE_TREATMENT_METHODS"
        " --temperature-c:float --duration-minutes:int",
    ),
    (
        "preview-allocation",
        "whether a volume would be promised from a batch",
        "batch_id:int --volume-litres:float --allocated-date",
    ),
    ("methods", "substrate definitions, bands, and thresholds"),
    ("lot-expiry-horizon", "ingredient lot expiries by month, expired first"),
    ("ingredient-stock-cover", "usable stock per ingredient, in average batches covered"),
    ("batch-trend", "batches by mixed year, ready and quarantined shares"),
    ("recipe-mix", "each recipe's share of mixed batch volume"),
    ("treatment-outcomes", "treatment runs by method and year, fail share"),
    ("quality-flags", "quality tests by crop group, pH/EC flag counts"),
    ("allocation-demand", "allocations by destination kind, holding volume"),
    ("batch-ageing", "live batches by age band since mixing"),
    ("supplier-profile", "ingredient lots by supplier, drawn and usable"),
    ("crop-group-demand", "recipes, batch volume, and demand by crop group"),
    ("waste-profile", "quarantined, expired, and returned litres by stock"),
    ("storage-profile", "lots and batches by storage kind, held volume"),
    (
        "reorder-plan",
        "ingredient orders to restore stated cover",
        "--lookback-days=90:int --target-cover-days=60:int",
    ),
    (
        "mixing-plan",
        "one proposed mix rehearsed lot by lot",
        "recipe_id:int --volume-litres!:float --mixed-date",
    ),
    ("treatment-queue-plan", "planned treatment runs, expiry first"),
    (
        "allocation-plan",
        "split a bench request across ready batches",
        "--volume-litres!:float"
        " --destination-kind=bench@SUBSTRATE_DESTINATION_KINDS"
        " --destination-code= --allocated-date"
        " --crop-group@SUBSTRATE_CROP_GROUPS",
    ),
    (
        "expiry-risk-plan",
        "ready litres expiring before demand",
        "--horizon-days=30:int --expected-demand-litres:float",
    ),
    (
        "ingredient-draw-history",
        "ingredient draws by mixed month",
        "--ingredient-kind@SUBSTRATE_INGREDIENT_KINDS",
    ),
    (
        "recipe-capacity-plan",
        "what each active recipe could still mix",
        "--batch-volume-litres=500:float",
    ),
    ("export-recipes", "every recipe with mix and crop band as CSV"),
    ("export-lots", "every ingredient lot, remainder judged, as CSV"),
    ("export-batches", "every batch, available litres stated, as CSV"),
    ("export-allocations", "every allocation, holding or released, as CSV"),
    ("export-treatments", "every treatment run against its window as CSV"),
    ("export-quality", "every quality test with band snapshot as CSV"),
    ("export-summary", "register sizes, status counts, and litres"),
    ("batch-trace", "one batch: recipe, lot draws, proof, destinations", "batch_id:int"),
    ("lot-trace", "one lot forward: draws, batches, benches reached", "lot_id:int"),
    ("recipe-trace", "one recipe: components, batches, outcomes", "recipe_id:int"),
    (
        "allocation-trace",
        "one promise back to batch, lots, and proof",
        "allocation_id:int",
    ),
    ("supplier-trace", "everything one supplier fed, share stated", "supplier"),
    (
        "destination-trace",
        "every allocation to one destination, standing stated",
        "destination_code --destination-kind@SUBSTRATE_DESTINATION_KINDS",
    ),
    ("economics", "substrate economics overview"),
)

_SUBSTRATE_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(lambda store: substrate_economics.economics_overview(store, {})),
    "recipe-add": cli.record(substrate.create_recipe),
    "recipe-list": cli.listing(substrate.list_recipes),
    "component-add": cli.record(substrate.add_component, by="recipe_id"),
    "component-remove": cli.record(substrate.remove_component, by="component_id"),
    "recipe-activate": cli.record(substrate.activate_recipe, by="recipe_id"),
    "recipe-retire": cli.record(substrate.retire_recipe, by="recipe_id"),
    "lot-receive": cli.record(substrate.receive_lot),
    "lot-list": cli.listing(substrate.list_lots),
    "lot-remaining": cli.record(substrate.record_lot_remaining, by="lot_id"),
    "lot-quarantine": cli.record(substrate.quarantine_lot, by="lot_id"),
    "lot-release": cli.record(substrate.release_lot, by="lot_id"),
    "lot-expire": cli.record(substrate.expire_lot, by="lot_id"),
    "batch-mix": cli.record(substrate.mix_batch),
    "batch-list": cli.listing(substrate.list_batches),
    "batch-quarantine": cli.record(substrate.quarantine_batch, by="batch_id"),
    "batch-rework": cli.record(substrate.rework_batch, by="batch_id"),
    "batch-expire": cli.record(substrate.expire_batch, by="batch_id"),
    "batch-dispose": cli.record(substrate.dispose_batch, by="batch_id"),
    "treatment-plan": cli.record(substrate.plan_treatment),
    "treatment-list": cli.listing(substrate.list_treatments),
    "treatment-complete": cli.record(substrate.complete_treatment, by="treatment_id"),
    "treatment-fail": cli.record(substrate.fail_treatment, by="treatment_id"),
    "treatment-cancel": cli.record(substrate.cancel_treatment, by="treatment_id"),
    "quality-record": cli.record(substrate.record_quality_test),
    "quality-list": cli.listing(substrate.list_quality_tests),
    "allocation-add": cli.record(substrate.allocate_batch),
    "allocation-list": cli.listing(substrate.list_allocations),
    "allocation-use": cli.record(substrate.mark_allocation_used, by="allocation_id"),
    "allocation-return": cli.record(substrate.return_allocation, by="allocation_id"),
    "allocation-cancel": cli.record(substrate.cancel_allocation, by="allocation_id"),
    "census": cli.answer(substrate_reports.substrate_census),
    "ingredient-stock": cli.answer(substrate_reports.ingredient_stock),
    "low-stock": cli.flagged_answer(substrate_reports.low_stock_lots),
    "expired-stock": cli.flagged_answer(substrate_reports.expired_stock),
    "ready-batches": cli.answer(substrate_reports.ready_batches),
    "quarantined": cli.flagged_answer(substrate_reports.quarantined_batches),
    "expiring-batches": cli.answer(substrate_reports.expiring_batches),
    "expired-batches": cli.flagged_answer(substrate_reports.expired_batches),
    "allocations-at-risk": cli.flagged_answer(substrate_reports.allocations_at_risk),
    "dashboard": cli.dashboard(substrate_reports.substrate_dashboard),
    "briefing": cli.answer(substrate_depth.briefing),
    "scenarios": cli.answer(substrate_scenarios.worked_scenarios),
    "seasonal-readiness": cli.answer(substrate_scenarios.seasonal_readiness),
    "recipe-briefing": cli.answer(substrate_scenarios.recipe_briefing, by="recipe_id"),
    "lot-briefing": cli.answer(substrate_scenarios.lot_briefing, by="lot_id"),
    "checklist": cli.answer(substrate_depth.checklist),
    "glossary": cli.answer(substrate_depth.glossary),
    "faq": cli.answer(substrate_depth.frequently_asked),
    "quality": cli.answer(substrate_depth.batch_quality, by="batch_id"),
    "portfolio-quality": cli.answer(substrate_depth.portfolio_quality),
    "preview-activation": cli.answer(substrate_depth.activation_preview, by="recipe_id"),
    "preview-mixing": cli.answer(substrate_depth.mixing_preview, by="recipe_id"),
    "preview-treatment": cli.answer(substrate_depth.treatment_preview, by="batch_id"),
    "preview-allocation": cli.answer(substrate_depth.allocation_preview, by="batch_id"),
    "methods": cli.answer(substrate_depth.method_notes),
    "lot-expiry-horizon": cli.answer(substrate_analysis.lot_expiry_horizon),
    "ingredient-stock-cover": cli.answer(substrate_analysis.ingredient_stock_cover),
    "batch-trend": cli.answer(substrate_analysis.batch_trend),
    "recipe-mix": cli.answer(substrate_analysis.recipe_mix),
    "treatment-outcomes": cli.answer(substrate_analysis.treatment_outcomes),
    "quality-flags": cli.answer(substrate_analysis.quality_flags),
    "allocation-demand": cli.answer(substrate_analysis.allocation_demand),
    "batch-ageing": cli.answer(substrate_analysis.batch_ageing),
    "supplier-profile": cli.answer(substrate_analysis.supplier_profile),
    "crop-group-demand": cli.answer(substrate_analysis.crop_group_demand),
    "waste-profile": cli.answer(substrate_analysis.waste_profile),
    "storage-profile": cli.answer(substrate_analysis.storage_profile),
    "reorder-plan": cli.answer(substrate_planning.reorder_plan),
    "mixing-plan": cli.answer(substrate_planning.mixing_plan, by="recipe_id"),
    "treatment-queue-plan": cli.answer(substrate_planning.treatment_queue_plan),
    "allocation-plan": cli.answer(substrate_planning.allocation_plan),
    "expiry-risk-plan": cli.answer(substrate_planning.expiry_risk_plan),
    "ingredient-draw-history": cli.answer(substrate_planning.ingredient_draw_history),
    "recipe-capacity-plan": cli.answer(substrate_planning.recipe_capacity_plan),
    "export-recipes": cli.answer(substrate_export.recipes_csv),
    "export-lots": cli.answer(substrate_export.lots_csv),
    "export-batches": cli.answer(substrate_export.batches_csv),
    "export-allocations": cli.answer(substrate_export.allocations_csv),
    "export-treatments": cli.answer(substrate_export.treatments_csv),
    "export-quality": cli.answer(substrate_export.quality_csv),
    "export-summary": cli.answer(substrate_export.export_summary),
    "batch-trace": cli.answer(substrate_history.batch_trace, by="batch_id"),
    "lot-trace": cli.answer(substrate_history.lot_trace, by="lot_id"),
    "recipe-trace": cli.answer(substrate_history.recipe_trace, by="recipe_id"),
    "allocation-trace": cli.answer(substrate_history.allocation_trace, by="allocation_id"),
    "supplier-trace": cli.answer(substrate_history.supplier_trace, pos="supplier"),
    "destination-trace": cli.answer(substrate_history.destination_trace, pos="destination_code"),
}

GROUP = cli.Group(
    "substrate",
    "growing-media recipes, ingredient lots, batches, and allocations",
    _SUBSTRATE_COMMANDS,
    _SUBSTRATE_HANDLERS,
)
