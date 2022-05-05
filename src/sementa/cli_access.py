"""CLI handlers for operators and access policy: parse, call, format.

``whoami`` always answers (exit 0) and reports ``known: false`` for
an unrecognised actor; ``check`` is the gate-shaped question and
exits 1 when the answer is no, matching the exit-code contract for
a negative answer. Both are exempt from the strict-mode read gate
in ``cli.py`` so an operator can diagnose why they are locked out.
"""

from __future__ import annotations

import argparse

from sementa import access_control, declarations
from sementa.access_control import CHECK_ACTIONS
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.store import Store


def add_access_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("operator", help="operators, roles, and strict-actor mode")
    sub = group.add_subparsers(dest="operator_command", required=True)
    add = sub.add_parser("add", help="enrol an operator (first must be an admin)")
    add.add_argument("--code", required=True, help="operator code; used as --actor")
    add.add_argument("--name", required=True)
    add.add_argument("--role", required=True, choices=declarations.OPERATOR_ROLES)
    listing = sub.add_parser("list", help="list operators")
    listing.add_argument("--role", choices=declarations.OPERATOR_ROLES)
    listing.add_argument("--status", choices=declarations.OPERATOR_STATUSES)
    page_arguments(listing)
    show = sub.add_parser("show", help="show one operator by code")
    show.add_argument("code")
    status = sub.add_parser("status", help="suspend or reactivate an operator")
    status.add_argument("code")
    status.add_argument("--status", required=True, choices=declarations.OPERATOR_STATUSES)
    status.add_argument("--reason", default="", help="required when suspending")
    sub.add_parser("whoami", help="actor, role, and what they may do")
    check = sub.add_parser("check", help="exit 1 if the actor may not do this")
    check.add_argument("--action", default="mutate", choices=CHECK_ACTIONS)
    sub.add_parser(
        "enable-strict",
        help="require a known active operator for every command (admin only)",
    )
    sub.add_parser("disable-strict", help="return to local-owner mode (admin only)")
    sub.add_parser("summary", help="operator coverage and strict-mode state")


def handle_operator(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.operator_command
    if command == "add":
        return record_result(
            access_control.create_operator(store, code=args.code, name=args.name, role=args.role)
        )
    if command == "list":
        return listing_payload(
            access_control.list_operators(
                store,
                role=args.role,
                status=args.status,
                limit=args.limit,
                offset=args.offset,
            )
        )
    if command == "show":
        return record_result(access_control.get_operator_by_code(store, args.code))
    if command == "status":
        operator = access_control.get_operator_by_code(store, args.code)
        return record_result(
            access_control.set_operator_status(store, operator.id, args.status, reason=args.reason)
        )
    if command == "whoami":
        return access_control.whoami(store), 0
    if command == "check":
        result = access_control.check_permission(store, args.action)
        return result, 0 if result["allowed"] else 1
    if command == "summary":
        return access_control.operator_summary(store), 0
    if command == "enable-strict":
        return access_control.set_strict_actor(store, True), 0
    return access_control.set_strict_actor(store, False), 0
