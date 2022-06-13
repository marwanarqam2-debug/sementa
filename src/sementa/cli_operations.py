"""CLI handlers for operations: seed lots and collection reports.

Below-floor, without-lots, and compliance reports exit 1 while they
flag anything; summary and chambers are headline views, exit 0.
"""

import argparse

from sementa import cli_support as cli
from sementa import lots, reports, viability_stats
from sementa.store import Store

_LOT = (
    (
        "add",
        "register a seed lot",
        "--code! --accession-id!:int --harvest-year!:int --quantity-seeds!:int --chamber-id:int"
        " --thousand-seed-weight-g:float --moisture-percent:float"
        " --container-type=foil_pouch@CONTAINER_TYPES",
    ),
    ("list", "list seed lots", "--accession-id:int --chamber-id:int --status@LOT_STATUSES ...page"),
    ("show", "show one seed lot by code", "code"),
    (
        "split",
        "split off a child lot",
        "lot_id:int --new-code! --quantity-seeds!:int --chamber-id:int",
    ),
    ("adjust", "recorded quantity adjustment", "lot_id:int --delta!:int --reason!"),
    ("move", "move a lot to another chamber", "lot_id:int --chamber-id:int"),
    ("discard", "discard a lot with a reason", "lot_id:int --reason!"),
)
_REPORT = (
    ("summary", "headline collection numbers"),
    ("chambers", "chamber utilisation"),
    ("below-floor", "lots below the viability floor"),
    ("without-lots", "active accessions with no live seed"),
    ("compliance", "compliance dashboard (exit 1 if attention needed)"),
)

_LOT_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        lots.create_lot,
        "code accession_id harvest_year quantity_seeds chamber_id"
        " thousand_seed_weight_g moisture_percent container_type",
    ),
    "list": cli.listing(lots.list_lots, "accession_id chamber_id status limit offset"),
    "show": cli.record(lots.get_lot_by_code, by="code"),
    "split": cli.record(lots.split_lot, "new_code quantity_seeds chamber_id", by="lot_id"),
    "adjust": cli.record(lots.adjust_lot_quantity, "delta reason", by="lot_id"),
    "move": cli.record(lots.move_lot, by="lot_id", pos="chamber_id"),
    "discard": cli.record(lots.discard_lot, "reason", by="lot_id"),
}


def _compliance(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = reports.compliance_dashboard(store)
    return cli.flagged(dashboard, when=not dashboard["compliant"])


_REPORT_HANDLERS: dict[str, cli.Handler] = {
    "summary": cli.answer(reports.collection_summary),
    "chambers": cli.answer(reports.chamber_utilisation),
    "below-floor": cli.flagged_answer(viability_stats.lots_below_viability_floor),
    "compliance": _compliance,
    "without-lots": cli.flagged_answer(reports.accessions_without_live_lots),
}

LOT = cli.Group("lot", "manage seed lots", _LOT, _LOT_HANDLERS)
REPORT = cli.Group("report", "collection reports", _REPORT, _REPORT_HANDLERS)
