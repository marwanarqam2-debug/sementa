"""CLI handlers for grants, budget lines, spend, and commitments."""

from sementa import (
    budget,
    budget_analysis,
    budget_briefing,
    budget_checklist,
    budget_export,
    budget_history,
    budget_lines,
    budget_methods,
    budget_quality,
    budget_reports,
    budget_scenarios,
    budget_spend,
)
from sementa import cli_support as cli

_BUDGET_COMMANDS = (
    (
        "add-grant",
        "record a proposed grant from a funder",
        "--code! --title! --funder! --funder-reference= --award!~usd"
        " --start-date! --end-date! --final-report-due ...notes",
    ),
    ("grants", "list grants", "--status@GRANT_STATUSES --funder ...page"),
    ("grant", "one grant with lines, deadlines, and virements", "grant_id:int"),
    (
        "transition",
        "activate, close, or terminate a grant",
        "grant_id:int target@active|closed|terminated --on-date ...reason",
    ),
    ("amend", "amend a grant award total", "grant_id:int --award!>new_award~usd ...reason"),
    (
        "extend",
        "extend a grant end date (no-cost extension)",
        "grant_id:int --end-date!>new_end_date ...reason",
    ),
    (
        "add-deadline",
        "add a funder reporting deadline",
        "grant_id:int --kind!@GRANT_REPORT_KINDS --due-date! ...notes",
    ),
    ("deadlines", "reporting deadlines of one grant", "grant_id:int"),
    (
        "settle-deadline",
        "mark a funder report submitted or waived",
        "deadline_id:int outcome@submitted|waived --submitted-date ...reason",
    ),
    (
        "add-line",
        "allocate part of an award to a category line",
        "grant_id:int --category!@BUDGET_CATEGORIES --allocated!~usd --label= ...notes",
    ),
    ("lines", "list budget lines", "--grant-id:int --category@BUDGET_CATEGORIES ...page"),
    ("line", "one line's allocation against its claims", "line_id:int"),
    (
        "reallocate",
        "move unclaimed allocation between lines of one grant",
        "--from-line-id!:int --to-line-id!:int --amount!~usd --moved-date ...reason",
    ),
    ("reallocations", "virement history of one grant", "grant_id:int"),
    (
        "commit",
        "reserve line funds for a purchase not yet invoiced",
        "--code! --line-id!:int --committed-date! --supplier! --amount!~usd"
        " --expected-date --description= ...notes",
    ),
    ("commitments", "list commitments", "--line-id:int --status@COMMITMENT_STATUSES ...page"),
    ("cancel-commitment", "release a commitment reservation", "commitment_id:int ...reason"),
    (
        "spend",
        "record expenditure against a budget line",
        "--code! --line-id!:int --spent-date! --payee! --amount!~usd"
        " --commitment-id:int --description= --reference= ...notes",
    ),
    (
        "expenditures",
        "list expenditures",
        "--line-id:int --status@EXPENDITURE_STATUSES ...page",
    ),
    ("approve", "approve pending expenditure", "expenditure_id:int --approved-by= --on-date"),
    ("reject", "reject pending expenditure", "expenditure_id:int --on-date ...reason"),
    ("burn", "spend pace against elapsed grant period", "--grant-id:int"),
    ("categories", "remaining balance by budget category", "--grant-id:int"),
    ("expiring", "active grants ending soon (exit 1 if any)", "--days=90:int"),
    ("reporting", "funder reports due soon (exit 1 if any)", "--days=30:int"),
    ("unspent", "balances handed back by closed grants"),
    ("queue", "unapproved expenditure, oldest first (exit 1 if any)"),
    ("ageing", "unapproved expenditure by age band"),
    ("stale-commitments", "open reservations past expectation (exit 1 if any)"),
    ("monthly", "approved spend by month for one grant", "grant_id:int"),
    ("funders", "award and spend totals by funder"),
    ("exhausted", "lines at least 90% claimed (exit 1 if any)", "--threshold-percent=90:int"),
    ("briefing", "one grant on one page", "grant_id:int"),
    ("funder-letter", "draft covering letter for next report", "grant_id:int"),
    ("line-card", "wall card for one budget line", "line_id:int"),
    ("forecast", "when unclaimed money runs out at pace", "grant_id:int"),
    ("concentration", "exposure to any single funder"),
    ("category-risk", "categories by claim pressure", "--grant-id:int"),
    ("throughput", "approval speed and approvers"),
    ("export-grants", "every grant as CSV"),
    ("export-lines", "budget lines of one grant as CSV", "grant_id:int"),
    ("export-spend", "expenditures of one grant as CSV", "grant_id:int"),
    ("certificate", "grant position statement", "grant_id:int"),
    ("checklist", "grant checklist for one phase", "phase"),
    ("category-guidance", "spending guidance for one category", "category@BUDGET_CATEGORIES"),
    ("glossary", "budget terms as used here"),
    ("faq", "grant questions answered once"),
    ("timeline", "dated events on one grant", "grant_id:int"),
    ("history", "grant portfolio by year"),
    ("annual", "prose annual finance report", "year:int"),
    ("methods", "what the money numbers mean"),
    ("category-notes", "what each category is for"),
    (
        "preview-reallocate",
        "what a virement does before recording it",
        "--from-line-id!:int --to-line-id!:int --amount!~usd",
    ),
    (
        "preview-extend",
        "whether an extension rescues pace",
        "grant_id:int --end-date!>new_end_date",
    ),
    ("preview-amend", "headroom an amendment buys", "grant_id:int --award!>new_award~usd"),
    ("quality", "audit-readiness grade for one grant", "grant_id:int"),
    ("portfolio-quality", "live grants by audit readiness"),
    ("failure-mode", "guidance when finance goes wrong", "mode"),
    ("dashboard", "budget health (exit 1 if attention)"),
)

_BUDGET_HANDLERS: dict[str, cli.Handler] = {
    "add-grant": cli.record(
        budget.create_grant,
        "code title funder funder_reference award start_date end_date" " final_report_due notes",
    ),
    "grants": cli.listing(budget.list_grants, "status funder limit offset"),
    "grant": cli.answer(budget_reports.grant_summary, by="grant_id"),
    "transition": cli.record(
        budget.transition_grant, "reason on_date", by="grant_id", pos="target"
    ),
    "amend": cli.record(budget.amend_award, "new_award reason", by="grant_id"),
    "extend": cli.record(budget.extend_grant, "new_end_date reason", by="grant_id"),
    "add-deadline": cli.record(budget.add_report_deadline, "kind due_date notes", by="grant_id"),
    "deadlines": cli.listing(budget.list_deadlines, by="grant_id"),
    "settle-deadline": cli.record(
        budget.settle_report_deadline,
        "submitted_date reason",
        by="deadline_id",
        pos="outcome",
    ),
    "add-line": cli.record(
        budget_lines.add_budget_line, "category allocated label notes", by="grant_id"
    ),
    "lines": cli.listing(budget.list_lines, "grant_id category limit offset"),
    "line": cli.answer(budget.line_balance, by="line_id"),
    "reallocate": cli.record(
        budget_lines.reallocate, "from_line_id to_line_id amount reason moved_date"
    ),
    "reallocations": cli.listing(budget.list_reallocations, by="grant_id"),
    "commit": cli.record(
        budget_spend.create_commitment,
        "code line_id committed_date supplier amount expected_date description notes",
    ),
    "commitments": cli.listing(budget_spend.list_commitments, "line_id status limit offset"),
    "cancel-commitment": cli.record(budget_spend.cancel_commitment, "reason", by="commitment_id"),
    "spend": cli.record(
        budget_spend.record_expenditure,
        "code line_id spent_date payee amount commitment_id description reference notes",
    ),
    "expenditures": cli.listing(budget_spend.list_expenditures, "line_id status limit offset"),
    "approve": cli.record(
        budget_spend.approve_expenditure, "approved_by on_date", by="expenditure_id"
    ),
    "reject": cli.record(budget_spend.reject_expenditure, "reason on_date", by="expenditure_id"),
    "burn": cli.answer(budget_reports.burn_rate, "grant_id"),
    "categories": cli.answer(budget_reports.remaining_by_category, "grant_id"),
    "expiring": cli.flagged_answer(budget_reports.expiring_soon, "days"),
    "reporting": cli.flagged_answer(budget_reports.reporting_due, "days"),
    "unspent": cli.answer(budget_reports.unspent_balances),
    "queue": cli.flagged_answer(budget_reports.unapproved_queue),
    "ageing": cli.answer(budget_reports.expenditure_ageing),
    "stale-commitments": cli.flagged_answer(budget_reports.stale_commitments),
    "monthly": cli.answer(budget_reports.spend_by_month, by="grant_id"),
    "funders": cli.answer(budget_reports.funder_totals),
    "exhausted": cli.flagged_answer(budget_reports.exhausted_lines, "threshold_percent"),
    "briefing": cli.answer(budget_briefing.grant_briefing, by="grant_id"),
    "funder-letter": cli.answer(budget_briefing.funder_letter, by="grant_id"),
    "line-card": cli.answer(budget_briefing.line_card, by="line_id"),
    "forecast": cli.answer(budget_analysis.exhaustion_forecast, by="grant_id"),
    "concentration": cli.answer(budget_analysis.funder_concentration),
    "category-risk": cli.answer(budget_analysis.category_risk, "grant_id"),
    "throughput": cli.answer(budget_analysis.approval_throughput),
    "export-grants": cli.answer(budget_export.grants_csv),
    "export-lines": cli.answer(budget_export.lines_csv, by="grant_id"),
    "export-spend": cli.answer(budget_export.expenditures_csv, by="grant_id"),
    "certificate": cli.answer(budget_export.grant_certificate, by="grant_id"),
    "checklist": cli.answer(budget_checklist.checklist, pos="phase"),
    "category-guidance": cli.answer(budget_checklist.category_guidance, pos="category"),
    "glossary": cli.answer(budget_checklist.glossary),
    "faq": cli.answer(budget_checklist.frequently_asked),
    "timeline": cli.answer(budget_history.grant_timeline, by="grant_id"),
    "history": cli.answer(budget_history.portfolio_history),
    "annual": cli.answer(budget_history.annual_report, pos="year"),
    "methods": cli.answer(budget_methods.method_notes),
    "category-notes": cli.answer(budget_methods.category_notes),
    "preview-reallocate": cli.answer(
        budget_scenarios.reallocation_preview, "from_line_id to_line_id amount"
    ),
    "preview-extend": cli.answer(budget_scenarios.extension_preview, "new_end_date", by="grant_id"),
    "preview-amend": cli.answer(budget_scenarios.amendment_preview, "new_award", by="grant_id"),
    "quality": cli.answer(budget_quality.grant_quality, by="grant_id"),
    "portfolio-quality": cli.answer(budget_quality.portfolio_quality),
    "failure-mode": cli.answer(budget_checklist.failure_mode_guidance, pos="mode"),
    "dashboard": cli.dashboard(budget_reports.budget_dashboard),
}

GROUP = cli.Group(
    "budget", "grants, budgets, and collection finance", _BUDGET_COMMANDS, _BUDGET_HANDLERS
)
