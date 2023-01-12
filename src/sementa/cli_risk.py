"""CLI handlers for the risk register: spec, dispatch, format.

Dashboard, reviews, and actions exit 1 while extreme risks or
overdue work exist, so contingency review is scriptable.
"""

from sementa import cli_support as cli
from sementa import risk

_RISK_COMMANDS = (
    (
        "register",
        "register a risk",
        "--code! --title! --category!@RISK_CATEGORIES --likelihood!:int --impact!:int"
        " --scope-kind=collection@RISK_SCOPES --scope-id:int --owner="
        " --review-date --mitigation= --contingency= ...notes",
    ),
    (
        "list",
        "list risks",
        "--status@RISK_STATUSES --category@RISK_CATEGORIES --scope-kind@RISK_SCOPES ...page",
    ),
    ("show", "show one risk", "risk_id:int"),
    ("status", "set risk status", "risk_id:int --status!@RISK_STATUSES ...reason"),
    (
        "rescore",
        "re-score likelihood and impact after review",
        "risk_id:int --likelihood!:int --impact!:int ...reason",
    ),
    ("add-action", "add a mitigation action", "risk_id:int --title! --owner= --due-date ...notes"),
    ("actions", "mitigation actions for one risk", "risk_id:int ...page"),
    ("complete-action", "complete a mitigation action", "action_id:int --done-date"),
    ("register-report", "open risks ranked by score"),
    ("reviews", "overdue or unscheduled risk reviews (exit 1 if any)"),
    ("overdue-actions", "overdue mitigation actions (exit 1 if any)"),
    ("dashboard", "risk register health (exit 1 if attention)"),
    ("chambers", "chamber risks with seed at risk"),
    ("contingency-gaps", "high/extreme risks with no contingency plan"),
    ("history", "audit trail for one risk", "risk_id:int"),
)

_RISK_HANDLERS: dict[str, cli.Handler] = {
    "register": cli.record(
        risk.register_risk,
        "code title category likelihood impact scope_kind scope_id owner"
        " review_date mitigation contingency notes",
    ),
    "list": cli.listing(risk.list_risks, "status category scope_kind limit offset"),
    "show": cli.record(risk.get_risk, by="risk_id"),
    "status": cli.record(risk.set_risk_status, "status reason", by="risk_id"),
    "rescore": cli.record(risk.rescore_risk, "likelihood impact reason", by="risk_id"),
    "add-action": cli.record(risk.add_action, "title owner due_date notes", by="risk_id"),
    "actions": cli.listing(risk.list_actions, "limit offset", by="risk_id"),
    "complete-action": cli.record(risk.complete_action, "done_date", by="action_id"),
    "register-report": cli.answer(risk.risk_register),
    "reviews": cli.flagged_answer(risk.overdue_reviews),
    "overdue-actions": cli.flagged_answer(risk.overdue_actions),
    "dashboard": cli.dashboard(risk.risk_dashboard),
    "chambers": cli.answer(risk.chamber_risks),
    "contingency-gaps": cli.flagged_answer(risk.contingency_coverage),
    "history": cli.answer(risk.risk_history, by="risk_id"),
}

GROUP = cli.Group("risk", "risk register and contingency planning", _RISK_COMMANDS, _RISK_HANDLERS)
