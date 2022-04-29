"""CLI handlers for distribution: recipients and requests under MTA.

Extracted from cli_operations, which keeps lots, reports, and
transfer; distribution is its own workflow with its own rules.
"""

from __future__ import annotations

import argparse

from sementa import declarations, distribution, parties
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.store import Store


def add_distribution_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    recipient = subparsers.add_parser("recipient", help="manage distribution recipients")
    recipient_sub = recipient.add_subparsers(dest="recipient_command", required=True)
    recipient_add = recipient_sub.add_parser("add", help="register a recipient")
    recipient_add.add_argument("--code", required=True)
    recipient_add.add_argument("--name", required=True)
    recipient_add.add_argument(
        "--type", required=True, choices=declarations.RECIPIENT_TYPES, dest="recipient_type"
    )
    recipient_add.add_argument("--country", default="")
    recipient_add.add_argument("--contact-email", default="")
    recipients_parser = recipient_sub.add_parser("list", help="list recipients")
    recipients_parser.add_argument("--status", choices=declarations.RECIPIENT_STATUSES)
    page_arguments(recipients_parser)
    recipient_status = recipient_sub.add_parser("status", help="activate or suspend a recipient")
    recipient_status.add_argument("recipient_id", type=int)
    recipient_status.add_argument("status", choices=declarations.RECIPIENT_STATUSES)

    request = subparsers.add_parser("distribution", help="distribution requests")
    request_sub = request.add_subparsers(dest="distribution_command", required=True)
    request_add = request_sub.add_parser("add", help="open a distribution request")
    request_add.add_argument("--code", required=True)
    request_add.add_argument("--recipient-id", required=True, type=int)
    request_add.add_argument("--purpose", required=True, choices=declarations.DISTRIBUTION_PURPOSES)
    request_add.add_argument("--requested-date", required=True)
    request_add.add_argument("--fee-per-item", default="0", help="USD amount, exact cents")
    request_add.add_argument("--shipping", default="0", help="USD amount, exact cents")
    distribution_requests_parser = request_sub.add_parser("list", help="list distribution requests")
    distribution_requests_parser.add_argument("--status", choices=declarations.REQUEST_STATUSES)
    distribution_requests_parser.add_argument("--recipient-id", type=int)
    page_arguments(distribution_requests_parser)
    request_show = request_sub.add_parser("show", help="show a request with items and total")
    request_show.add_argument("request", help="request id or code")
    item = request_sub.add_parser("add-item", help="add a seed lot to a draft request")
    item.add_argument("request_id", type=int)
    item.add_argument("--lot-id", required=True, type=int)
    item.add_argument("--quantity-seeds", required=True, type=int)
    remove = request_sub.add_parser("remove-item", help="remove an item from a draft")
    remove.add_argument("request_id", type=int)
    remove.add_argument("item_id", type=int)
    transition = request_sub.add_parser("transition", help="move a request's status")
    transition.add_argument("request_id", type=int)
    transition.add_argument("status", choices=declarations.REQUEST_STATUSES)
    transition.add_argument("--waiver-reason", default="")
    mta = request_sub.add_parser("mta", help="record material transfer agreement state")
    mta.add_argument("request_id", type=int)
    mta.add_argument("--reference", default="")
    mta.add_argument("--status", required=True, choices=declarations.MTA_STATUSES)
    payment = request_sub.add_parser("payment", help="record payment state")
    payment.add_argument("request_id", type=int)
    payment.add_argument("payment_status", choices=declarations.PAYMENT_STATUSES)


def handle_recipient(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.recipient_command == "add":
        recipient = parties.create_recipient(
            store,
            code=args.code,
            name=args.name,
            recipient_type=args.recipient_type,
            country=args.country,
            contact_email=args.contact_email,
        )
        return record_result(recipient)
    if args.recipient_command == "list":
        recipients_rows = parties.list_recipients(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(recipients_rows)
    recipient = parties.set_recipient_status(store, args.recipient_id, args.status)
    return record_result(recipient)


def handle_distribution(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.distribution_command == "add":
        request = distribution.create_request(
            store,
            code=args.code,
            recipient_id=args.recipient_id,
            purpose=args.purpose,
            requested_date=args.requested_date,
            fee_per_item=args.fee_per_item,
            shipping=args.shipping,
        )
        return request.as_dict(item_count=0), 0
    if args.distribution_command == "list":
        requests = distribution.list_requests(
            store,
            status=args.status,
            recipient_id=args.recipient_id,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(requests)
    if args.distribution_command == "show":
        request_id = (
            int(args.request)
            if str(args.request).isdigit()
            else distribution.get_request_by_code(store, args.request).id
        )
        return distribution.request_summary(store, request_id), 0
    if args.distribution_command == "add-item":
        item = distribution.add_item(
            store, args.request_id, lot_id=args.lot_id, quantity_seeds=args.quantity_seeds
        )
        return record_result(item)
    if args.distribution_command == "remove-item":
        distribution.remove_item(store, args.request_id, args.item_id)
        return {"removed_item": args.item_id}, 0
    if args.distribution_command == "transition":
        request = distribution.transition_request(
            store, args.request_id, args.status, waiver_reason=args.waiver_reason
        )
        return distribution.request_summary(store, request.id), 0
    if args.distribution_command == "mta":
        request = distribution.set_mta(
            store, args.request_id, reference=args.reference, status=args.status
        )
        return record_result(request)
    request = distribution.set_payment(store, args.request_id, args.payment_status)
    return distribution.request_summary(store, request.id), 0
