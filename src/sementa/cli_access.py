"""CLI handlers for operators and access policy: spec, dispatch.

``whoami`` always answers (exit 0) and reports ``known: false`` for
an unrecognised actor; ``check`` is the gate-shaped question and
exits 1 when the answer is no. Both are exempt from the strict-mode
read gate in ``cli.py`` so an operator can diagnose a lockout.
"""

import argparse

from sementa import access_control
from sementa import cli_support as cli
from sementa.store import Store

_OPERATOR_COMMANDS = (
    (
        "add",
        "enrol an operator (first must be an admin)",
        "--code!~operator-code --name! --role!@OPERATOR_ROLES",
    ),
    ("list", "list operators", "--role@OPERATOR_ROLES --status@OPERATOR_STATUSES ...page"),
    ("show", "show one operator by code", "code"),
    (
        "status",
        "suspend or reactivate an operator",
        "code --status!@OPERATOR_STATUSES --reason=~suspend-reason",
    ),
    ("whoami", "actor, role, and what they may do"),
    ("check", "exit 1 if the actor may not do this", "--action=mutate@OPERATOR_CHECK_ACTIONS"),
    ("enable-strict", "require a known active operator for every command (admin only)"),
    ("disable-strict", "return to local-owner mode (admin only)"),
    ("summary", "operator coverage and strict-mode state"),
)


def _status(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    operator = access_control.get_operator_by_code(store, args.code)
    return cli.record_result(
        access_control.set_operator_status(store, operator.id, args.status, reason=args.reason)
    )


def _check(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    result = access_control.check_permission(store, args.action)
    return cli.flagged(result, when=not result["allowed"])


_OPERATOR_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(access_control.create_operator, "code name role"),
    "list": cli.listing(access_control.list_operators, "role status limit offset"),
    "show": cli.record(access_control.get_operator_by_code, by="code"),
    "status": _status,
    "whoami": cli.answer(access_control.whoami),
    "check": _check,
    "summary": cli.answer(access_control.operator_summary),
    "enable-strict": lambda s, a: (access_control.set_strict_actor(s, True), 0),
    "disable-strict": lambda s, a: (access_control.set_strict_actor(s, False), 0),
}

GROUP = cli.Group(
    "operator", "operators, roles, and strict-actor mode", _OPERATOR_COMMANDS, _OPERATOR_HANDLERS
)
