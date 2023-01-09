"""CLI handlers for germplasm ordering: catalogue to delivery.

Catalogue and availability exit 1 when nothing is orderable, the
dashboard and overdue list exit 1 while parcels need attention,
so a weekly fulfilment check gates on exit codes alone.
"""

import argparse

from sementa import cli_support as cli
from sementa import ordering
from sementa.errors import ValidationError
from sementa.store import Store

_ORDER_COMMANDS = (
    (
        "catalogue",
        "accessions with proven orderable seed (exit 1 if none)",
        "--family --genus --origin-country --min-seeds=1:int ...page",
    ),
    ("availability", "orderable stock for one accession", "accession_id:int"),
    (
        "plan",
        "allocation plan for one order line",
        "accession_id:int --quantity-seeds!:int --allow-untested+",
    ),
    (
        "create",
        "open an order allocated to real lots",
        "--code! --recipient-id!:int --purpose!@DISTRIBUTION_PURPOSES"
        " --requested-date! --lines! --fee-per-item=0 --shipping=0"
        " --allow-untested+ --allow-partial+",
    ),
    ("pick-list", "chamber pick list for a submitted request", "request_id:int"),
    (
        "dispatch",
        "ship an approved request as a tracked parcel",
        "--code! --request-id!:int --carrier= --tracking-reference="
        " --dispatched-date --expected-date --packages=1:int"
        " --weight-grams:float ...notes",
    ),
    (
        "track",
        "update a shipment's tracking status",
        "shipment_id:int status@SHIPMENT_STATUSES --delivered-date",
    ),
    (
        "shipments",
        "list shipments",
        "--status@SHIPMENT_STATUSES --request-id:int ...page",
    ),
    ("overdue", "parcels past expected delivery (exit 1 if any)"),
    ("dashboard", "ordering health (exit 1 if attention)"),
)


def _parse_lines(raw: str) -> list[tuple[int, int]]:
    lines = []
    for part in raw.split(","):
        accession, sep, quantity = part.strip().partition(":")
        if not sep or not accession.isdigit() or not quantity.isdigit():
            raise ValidationError(
                f"order line {part!r} is not accession_id:quantity (e.g. 3:200,5:100)"
            )
        lines.append((int(accession), int(quantity)))
    return lines


def _create(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    summary = ordering.create_order(
        store,
        lines=_parse_lines(args.lines),
        **cli.pick(
            args,
            "code recipient_id purpose requested_date fee_per_item shipping"
            " allow_untested allow_partial",
        ),
    )
    return summary, 1 if summary["backorder_seeds"] else 0


def _catalogue(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    rows = ordering.catalogue(
        store, **cli.pick(args, "family genus origin_country min_seeds limit offset")
    )
    return rows, 0 if rows else 1


_ORDER_HANDLERS: dict[str, cli.Handler] = {
    "catalogue": _catalogue,
    "availability": cli.answer(ordering.availability, by="accession_id"),
    "plan": cli.answer(
        ordering.allocation_plan, "quantity_seeds allow_untested", by="accession_id"
    ),
    "create": _create,
    "pick-list": cli.answer(ordering.pick_list, by="request_id"),
    "dispatch": cli.record(
        ordering.record_shipment,
        "code request_id carrier tracking_reference dispatched_date"
        " expected_date packages weight_grams notes",
    ),
    "track": cli.record(ordering.update_shipment, "delivered_date", by="shipment_id", pos="status"),
    "shipments": cli.listing(ordering.list_shipments, "status request_id limit offset"),
    "overdue": cli.flagged_answer(ordering.overdue_deliveries),
    "dashboard": cli.dashboard(ordering.order_dashboard),
}

GROUP = cli.Group(
    "order", "germplasm ordering and shipment tracking", _ORDER_COMMANDS, _ORDER_HANDLERS
)
