"""CLI handlers for grower contracts and contract grow-outs.

Command names follow the seed: contract-add and activate for the
paper, plan, sow, growing, harvest, and return for the planting,
fail and cancel for the endings nobody wanted. The gates are the
point of the vocabulary -- sow refuses unsigned contracts, return
refuses unmeasured or below-floor lots without a waiver -- so the
help lines name them. Overdue and due-soon reports exit nonzero
while seed is stuck outside the bank or a harvest date is near,
and the dashboard does the same while anything needs attention,
so cron can watch a contracting season without a curator. The
two previews sit beside the gated moves they rehearse.
"""

from sementa import cli_support as cli
from sementa import growout, growout_analysis, growout_depth, growout_reports

_GROWOUT_COMMANDS = (
    (
        "contract-add",
        "draft a season contract with an outside grower",
        "--code! --grower-name! --grower-type!@GROWER_TYPES --country!"
        " --season-year!:int --payment-terms!@GROWER_PAYMENT_TERMS"
        " --contact-email= ...notes",
    ),
    (
        "contract-list",
        "list grower contracts",
        "--status@GROWER_CONTRACT_STATUSES --grower-type@GROWER_TYPES"
        " --payment-terms@GROWER_PAYMENT_TERMS --season-year:int"
        " --country --grower-name ...page",
    ),
    ("contract-show", "one grower contract by id", "contract_id:int"),
    ("activate", "sign a draft contract into activity", "contract_id:int --signed-date"),
    ("complete", "close a season with no plantings open", "contract_id:int ...notes"),
    ("terminate", "end a contract early, reason on record", "contract_id:int --reason!"),
    (
        "plan",
        "plan one accession planting under a contract",
        "--code! --contract-id!:int --accession-id!:int --crop-name!"
        " --area-hectares!:float --seed-sent-grams!:float"
        " --expected-harvest-date! ...notes",
    ),
    (
        "growout-list",
        "list contract grow-outs",
        "--status@GROWOUT_STATUSES --contract-id:int --accession-id:int" " --crop-name ...page",
    ),
    ("growout-show", "one grow-out by id", "growout_id:int"),
    ("sow", "seed into soil; contract must be active", "growout_id:int --sowing-date"),
    ("growing", "emergence confirmed, crop being tended", "growout_id:int ...notes"),
    (
        "harvest",
        "weigh the bulk harvest in the grower's store",
        "growout_id:int --harvested-grams!:float --harvested-date",
    ),
    (
        "return",
        "bank returned seed, germination judged",
        "growout_id:int --returned-grams!:float --germination-percent!:float"
        " --returned-date --waiver-reason=",
    ),
    ("fail", "record a planting lost, reason kept", "growout_id:int --reason!"),
    ("cancel", "call a planting off before harvest", "growout_id:int --reason!"),
    ("overdue", "seed owed back past its clock (exit 1 if any)", "--grace-days=30:int"),
    ("due-soon", "harvests near their expected date (exit 1 if any)", "--within-days=14:int"),
    ("workload", "open acreage and seed exposure per grower"),
    ("seasons", "each contracting season whole, failures stated"),
    ("yields", "multiplication and germination per lot and crop"),
    ("dashboard", "contracting health (exit 1 if attention)"),
    ("briefing", "the contracting programme as managers read it"),
    ("contract-briefing", "one contract's standing and reading", "contract_id:int"),
    ("checklist", "ordered steps for one season phase", "phase"),
    ("glossary", "grow-out terms in teaching order"),
    ("faq", "questions asked at the first contracting meeting"),
    ("quality", "housekeeping grade for one contract", "contract_id:int"),
    ("portfolio-quality", "every demanding contract graded, worst first"),
    (
        "preview-activate",
        "whether signing would land, writing nothing",
        "contract_id:int --signed-date",
    ),
    (
        "preview-return",
        "whether a return would bank, floor checked",
        "growout_id:int --returned-grams:float --germination-percent:float" " --waiver-reason=",
    ),
    ("methods", "grow-out definitions and thresholds"),
    ("trend", "returned multiplication by season year"),
    ("reliability", "grower reliability scores, worst first"),
    ("crops", "plantings and outcomes per crop"),
    ("forecast", "open plantings by return deadline, riskiest first"),
)

_GROWOUT_HANDLERS: dict[str, cli.Handler] = {
    "contract-add": cli.record(growout.create_contract),
    "contract-list": cli.listing(growout.list_contracts),
    "contract-show": cli.record(growout.get_contract, by="contract_id"),
    "activate": cli.record(growout.activate_contract, by="contract_id"),
    "complete": cli.record(growout.complete_contract, by="contract_id"),
    "terminate": cli.record(growout.terminate_contract, by="contract_id"),
    "plan": cli.record(growout.plan_growout),
    "growout-list": cli.listing(growout.list_growouts),
    "growout-show": cli.record(growout.get_growout, by="growout_id"),
    "sow": cli.record(growout.sow_growout, by="growout_id"),
    "growing": cli.record(growout.mark_growing, by="growout_id"),
    "harvest": cli.record(growout.harvest_growout, by="growout_id"),
    "return": cli.record(growout.return_growout, by="growout_id"),
    "fail": cli.record(growout.fail_growout, by="growout_id"),
    "cancel": cli.record(growout.cancel_growout, by="growout_id"),
    "overdue": cli.flagged_answer(growout_reports.overdue_returns),
    "due-soon": cli.flagged_answer(growout_reports.harvest_due_soon),
    "workload": cli.answer(growout_reports.grower_workload),
    "seasons": cli.answer(growout_reports.season_summary),
    "yields": cli.answer(growout_reports.yield_report),
    "dashboard": cli.dashboard(growout_reports.growout_dashboard),
    "briefing": cli.answer(growout_depth.briefing),
    "contract-briefing": cli.answer(growout_depth.contract_briefing, by="contract_id"),
    "checklist": cli.answer(growout_depth.checklist),
    "glossary": cli.answer(growout_depth.glossary),
    "faq": cli.answer(growout_depth.frequently_asked),
    "quality": cli.answer(growout_depth.contract_quality, by="contract_id"),
    "portfolio-quality": cli.answer(growout_depth.portfolio_quality),
    "preview-activate": cli.answer(growout_depth.activate_preview, by="contract_id"),
    "preview-return": cli.answer(growout_depth.return_preview, by="growout_id"),
    "methods": cli.answer(growout_depth.method_notes),
    "trend": cli.answer(growout_analysis.multiplication_trend),
    "reliability": cli.answer(growout_analysis.grower_reliability),
    "crops": cli.answer(growout_analysis.crop_summary),
    "forecast": cli.answer(growout_analysis.return_forecast),
}

GROUP = cli.Group(
    "growout", "grower contracts and contract grow-outs", _GROWOUT_COMMANDS, _GROWOUT_HANDLERS
)
