"""CLI handlers for operator competency and its enforcement switch."""

import argparse

from sementa import cli_support as cli
from sementa import competency
from sementa.store import Store

_COMPETENCY_COMMANDS = (
    (
        "grant",
        "assess an operator's competency",
        "--operator-id!:int --competency!@COMPETENCIES"
        " --level=competent@COMPETENCY_LEVELS --assessed-date!"
        " --expires-date --assessor= --evidence= ...notes",
    ),
    (
        "list",
        "list competency assessments",
        "--operator-id:int --competency@COMPETENCIES --status@COMPETENCY_STATUSES ...page",
    ),
    (
        "status",
        "suspend, revoke, or reactivate an assessment",
        "competency_id:int status@COMPETENCY_STATUSES ...reason",
    ),
    ("operator", "one operator's competencies and allowed operations", "operator_code"),
    (
        "check",
        "would an operator pass an operation's gate (exit 1 if not)",
        "operator_code operation",
    ),
    ("expiring", "assessments expiring soon (exit 1 if any)", "--within-days=90:int"),
    ("coverage", "current holders per competency"),
    ("dashboard", "competency health (exit 1 if attention)"),
    ("enforce", "turn competency enforcement on or off (admin)", "state@on|off"),
)


def _check(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    verdict = competency.check_operation(store, args.operator_code, args.operation)
    return verdict, 0 if verdict["allowed"] else 1


def _enforce(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return competency.set_enforcement(store, args.state == "on"), 0


_COMPETENCY_HANDLERS: dict[str, cli.Handler] = {
    "grant": cli.record(
        competency.grant_competency,
        "operator_id competency level assessed_date expires_date assessor evidence notes",
    ),
    "list": cli.listing(competency.list_competencies, "operator_id competency status limit offset"),
    "status": cli.record(
        competency.set_competency_status, "reason", by="competency_id", pos="status"
    ),
    "operator": cli.answer(competency.operator_profile, by="operator_code"),
    "check": _check,
    "expiring": cli.flagged_answer(competency.expiring_competencies, "within_days"),
    "coverage": cli.answer(competency.competency_coverage),
    "dashboard": cli.dashboard(competency.competency_dashboard),
    "enforce": _enforce,
}

GROUP = cli.Group(
    "competency", "operator competency and enforcement", _COMPETENCY_COMMANDS, _COMPETENCY_HANDLERS
)
