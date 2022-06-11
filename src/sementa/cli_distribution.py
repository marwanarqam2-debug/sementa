"""CLI handlers for distribution: recipients and requests under MTA.

Request show accepts an id or a code; transition answers with the
full summary so the operator sees items, fees, and state together
after every move.
"""

import argparse

from sementa import cli_support as cli
from sementa import distribution, parties
from sementa.store import Store

_RECIPIENT = (
    (
        "add",
        "register a recipient",
        "--code! --name! --type!@RECIPIENT_TYPES>recipient_type --country= --contact-email=",
    ),
    ("list", "list recipients", "--status@RECIPIENT_STATUSES ...page"),
    ("status", "activate or suspend a recipient", "recipient_id:int status@RECIPIENT_STATUSES"),
)
_DISTRIBUTION = (
    (
        "add",
        "open a distribution request",
        "--code! --recipient-id!:int --purpose!@DISTRIBUTION_PURPOSES --requested-date!"
        " --fee-per-item=0~usd --shipping=0~usd",
    ),
    ("list", "list distribution requests", "--status@REQUEST_STATUSES --recipient-id:int ...page"),
    ("show", "show a request with items and total", "request~request-ref"),
    (
        "add-item",
        "add a seed lot to a draft request",
        "request_id:int --lot-id!:int --quantity-seeds!:int",
    ),
    ("remove-item", "remove an item from a draft", "request_id:int item_id:int"),
    (
        "transition",
        "move a request's status",
        "request_id:int status@REQUEST_STATUSES --waiver-reason=",
    ),
    (
        "mta",
        "record material transfer agreement state",
        "request_id:int --reference= --status!@MTA_STATUSES",
    ),
    ("payment", "record payment state", "request_id:int payment_status@PAYMENT_STATUSES"),
)


def _add_request(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    request = distribution.create_request(
        store, **cli.pick(args, "code recipient_id purpose requested_date fee_per_item shipping")
    )
    return request.as_dict(item_count=0), 0


def _show_request(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    request_id = (
        int(args.request)
        if str(args.request).isdigit()
        else distribution.get_request_by_code(store, args.request).id
    )
    return distribution.request_summary(store, request_id), 0


def _remove_item(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    distribution.remove_item(store, args.request_id, args.item_id)
    return {"removed_item": args.item_id}, 0


def _transition(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    request = distribution.transition_request(
        store, args.request_id, args.status, waiver_reason=args.waiver_reason
    )
    return distribution.request_summary(store, request.id), 0


def _payment(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    request = distribution.set_payment(store, args.request_id, args.payment_status)
    return distribution.request_summary(store, request.id), 0


_RECIPIENT_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(parties.create_recipient, "code name recipient_type country contact_email"),
    "list": cli.listing(parties.list_recipients, "status limit offset"),
    "status": cli.record(parties.set_recipient_status, by="recipient_id", pos="status"),
}
_DISTRIBUTION_HANDLERS: dict[str, cli.Handler] = {
    "add": _add_request,
    "list": cli.listing(distribution.list_requests, "status recipient_id limit offset"),
    "show": _show_request,
    "add-item": cli.record(distribution.add_item, "lot_id quantity_seeds", by="request_id"),
    "remove-item": _remove_item,
    "transition": _transition,
    "mta": cli.record(distribution.set_mta, "reference status", by="request_id"),
    "payment": _payment,
}

RECIPIENT = cli.Group(
    "recipient", "manage distribution recipients", _RECIPIENT, _RECIPIENT_HANDLERS
)
DISTRIBUTION = cli.Group(
    "distribution", "distribution requests", _DISTRIBUTION, _DISTRIBUTION_HANDLERS
)
