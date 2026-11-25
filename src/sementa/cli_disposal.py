"""CLI handlers for seed destruction orders and their proof trail.

The group is "disposal" because that is the word on the vault door
and in the quarantine notice alike. Command names follow the act --
request, approve, execute, certify -- so typing a step reminds the
curator of its gate: approval wants a second person and a date,
execution wants a witness and a manifest, certification wants the
reference itself. Queues that demand action exit nonzero: requests
awaiting approval, approved destructions overdue or due soon, and
executed orders still uncertified all fail loudly in cron while
there is still time to find an approver, a crew, or a certificate.
Guidance commands answer with no order on record, keeping the bench
discipline available on a fresh checkout. Preview commands sit
beside the gated operations they rehearse.
"""

from sementa import cli_support as cli
from sementa import (
    disposal,
    disposal_analysis,
    disposal_depth,
    disposal_economics,
    disposal_reports,
)

_DISPOSAL_COMMANDS = (
    (
        "request",
        "ask for seed to be destroyed, reason and method stated",
        "--code! --reason!@DESTRUCTION_REASONS --method!@DESTRUCTION_METHODS"
        " --requested-by! --scheduled-date ...notes",
    ),
    (
        "order-list",
        "list destruction orders",
        "--status@DESTRUCTION_ORDER_STATUSES --reason@DESTRUCTION_REASONS"
        " --method@DESTRUCTION_METHODS --requested-by --approved-by ...page",
    ),
    ("order-show", "one destruction order by id", "order_id:int"),
    (
        "approve",
        "authorise a destruction, approver never the requester",
        "order_id:int --approved-by! --scheduled-date",
    ),
    ("reject", "refuse a request, grounds on record", "order_id:int --reason!"),
    ("cancel", "call a destruction off before it happens", "order_id:int --reason!"),
    (
        "execute",
        "record the destruction done, witness named",
        "order_id:int --witness! --executed-date",
    ),
    (
        "certify",
        "close an executed order with its certificate reference",
        "order_id:int --certificate-reference! ...notes",
    ),
    (
        "add-item",
        "put one lot's seed on an order's manifest",
        "--code! --order-id!:int --lot-id!:int --quantity-seeds!:int ...notes",
    ),
    (
        "item-list",
        "list destruction manifest items",
        "--order-id:int --lot-id:int ...page",
    ),
    ("item-show", "one destruction item by id", "item_id:int"),
    ("pending", "requests awaiting approval, oldest first (exit 1 if any)"),
    ("overdue", "approved destructions past their date (exit 1 if any)"),
    (
        "due-soon",
        "approved destructions due inside the warning window (exit 1 if any)",
        "--within-days=7:int",
    ),
    ("uncertified", "executed destructions awaiting certificates (exit 1 if any)"),
    ("by-method", "orders and seed destroyed by destruction method"),
    ("by-reason", "orders and seed destroyed by destruction reason"),
    ("destroyed", "seeds destroyed by year, split by method"),
    ("summary", "one order whole: manifest, totals, next step", "order_id:int"),
    ("dashboard", "destruction health (exit 1 if attention)"),
    ("briefing", "the destruction position as managers read it"),
    ("order-briefing", "one order's standing and reading", "order_id:int"),
    ("checklist", "ordered steps for one disposal phase", "phase"),
    ("glossary", "destruction and disposal terms in teaching order"),
    ("faq", "questions requesters and witnesses ask first"),
    ("quality", "housekeeping grade for one open order", "order_id:int"),
    ("portfolio-quality", "every open order graded, worst first"),
    (
        "preview-approve",
        "whether approval would land, writing nothing",
        "order_id:int --approved-by= --scheduled-date",
    ),
    (
        "preview-execute",
        "whether execution would land, manifest and witness checked",
        "order_id:int --witness= --executed-date",
    ),
    ("methods", "destruction definitions and thresholds"),
    ("trend", "executed destruction by year, certification beside it"),
    ("requesters", "who asks for destruction and how requests end"),
    ("adherence", "executions against their scheduled dates"),
    ("backlog", "open orders by wait, longest-stuck first"),
    (
        "economics",
        "disposal economics overview: witness chain and money legs",
        "--overview-cents-per-destroyed-order:int"
        " --overview-cents-per-thousand-seeds-written-off:int"
        " --overview-cents-per-witnessed-order:int"
        " --overview-cents-per-thousand-seed-days-held:int"
        " --overview-cents-per-certificate:int"
        " --overview-cents-per-spared-order:int",
    ),
    (
        "method-route",
        "destruction route cost per method, orders and evidenced kilograms",
        "--method-cents-per-destroyed-order:int" " --method-cents-per-kilogram-destroyed:int",
    ),
    (
        "reason-writeoff",
        "seed value written off per destruction reason",
        "--reason-cents-per-thousand-seeds-written-off:int"
        " --reason-cents-per-destroyed-order:int",
    ),
    (
        "witness-chain",
        "watching priced per witness, segregation overlaps counted",
        "--witness-cents-per-order:int --witness-cents-per-thousand-seeds:int",
    ),
    (
        "queue-holding",
        "condemned seed waiting at each gate, priced by the wait",
        "--holding-cents-per-thousand-seed-days:int" " --holding-cents-per-open-order:int",
    ),
    (
        "certificate-proof",
        "proof filed against proof owing, forward closing priced",
        "--certificate-cents-per-order:int" " --certificate-cents-per-thousand-seeds:int",
    ),
    (
        "spared-seed",
        "refused and cancelled destructions: paperwork sunk, seed kept",
        "--spared-cents-per-order:int --spared-cents-per-manifest-item:int",
    ),
)

_DISPOSAL_HANDLERS: dict[str, cli.Handler] = {
    "request": cli.record(disposal.request_order),
    "order-list": cli.listing(disposal.list_orders),
    "order-show": cli.record(disposal.get_order, by="order_id"),
    "approve": cli.record(disposal.approve_order, by="order_id"),
    "reject": cli.record(disposal.reject_order, by="order_id"),
    "cancel": cli.record(disposal.cancel_order, by="order_id"),
    "execute": cli.record(disposal.execute_order, by="order_id"),
    "certify": cli.record(disposal.certify_order, by="order_id"),
    "add-item": cli.record(disposal.add_item),
    "item-list": cli.listing(disposal.list_items),
    "item-show": cli.record(disposal.get_item, by="item_id"),
    "pending": cli.flagged_answer(disposal_reports.pending_approvals),
    "overdue": cli.flagged_answer(disposal_reports.overdue_executions),
    "due-soon": cli.flagged_answer(disposal_reports.executions_due_soon),
    "uncertified": cli.flagged_answer(disposal_reports.uncertified_executions),
    "by-method": cli.answer(disposal_reports.method_breakdown),
    "by-reason": cli.answer(disposal_reports.reason_breakdown),
    "destroyed": cli.answer(disposal_reports.seeds_destroyed_by_year),
    "summary": cli.answer(disposal_reports.order_summary, by="order_id"),
    "dashboard": cli.dashboard(disposal_reports.disposal_dashboard),
    "briefing": cli.answer(disposal_depth.briefing),
    "order-briefing": cli.answer(disposal_depth.order_briefing, by="order_id"),
    "checklist": cli.answer(disposal_depth.checklist),
    "glossary": cli.answer(disposal_depth.glossary),
    "faq": cli.answer(disposal_depth.frequently_asked),
    "quality": cli.answer(disposal_depth.order_quality, by="order_id"),
    "portfolio-quality": cli.answer(disposal_depth.portfolio_quality),
    "preview-approve": cli.answer(disposal_depth.approve_preview, by="order_id"),
    "preview-execute": cli.answer(disposal_depth.execute_preview, by="order_id"),
    "methods": cli.answer(disposal_depth.method_notes),
    "trend": cli.answer(disposal_analysis.destruction_trend),
    "requesters": cli.answer(disposal_analysis.requester_summary),
    "adherence": cli.answer(disposal_analysis.schedule_adherence),
    "backlog": cli.answer(disposal_analysis.backlog_forecast),
    "economics": cli.answer(disposal_economics.economics_overview),
    "method-route": cli.answer(disposal_economics.method_route_cost),
    "reason-writeoff": cli.answer(disposal_economics.reason_writeoff_cost),
    "witness-chain": cli.answer(disposal_economics.witness_chain_cost),
    "queue-holding": cli.answer(disposal_economics.queue_holding_cost),
    "certificate-proof": cli.answer(disposal_economics.certificate_proof_cost),
    "spared-seed": cli.answer(disposal_economics.spared_seed_cost),
}

GROUP = cli.Group(
    "disposal",
    "seed destruction orders, witnessed execution, and certification",
    _DISPOSAL_COMMANDS,
    _DISPOSAL_HANDLERS,
)
