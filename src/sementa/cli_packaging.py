"""CLI handlers for seed packets, seals, inspections, and shelf reports.

Commands follow the packet's life: seal it, shelve it, inspect
it on schedule, open it with a purpose, reseal or discard it
with the evidence recorded. Attention reports -- inspection
due, compromised queue, moisture risk, weight drift, and the
dashboard -- exit 1 while they have anything to say, so a cron
round fails loudly instead of filing silence. Guidance commands
answer without any packet existing, keeping bench training
available on a fresh register.
"""

import argparse

from sementa import cli_support as cli
from sementa import packaging, packaging_depth, packaging_reports
from sementa.store import Store

_PACKAGING_COMMANDS = (
    (
        "create",
        "seal one packet from a live lot",
        "--code! --lot-id!:int --quantity-seeds!:int"
        " --container-type=foil_packet@PACKAGING_CONTAINER_TYPES"
        " --seal-method=heat_seal@PACKAGING_SEAL_METHODS"
        " --chamber-id:int --sealed-date --moisture-percent:float"
        " --position-label= --waiver-reason= ...notes",
    ),
    (
        "list",
        "list seed packets",
        "--status@PACKAGING_PACKET_STATUSES"
        " --container-type@PACKAGING_CONTAINER_TYPES"
        " --lot-id:int --chamber-id:int ...page",
    ),
    ("show", "one packet by id", "packet_id:int"),
    (
        "open",
        "break a seal deliberately, purpose recorded",
        "packet_id:int --opened-date --purpose=",
    ),
    (
        "reseal",
        "close an opened or quarantined packet afresh",
        "packet_id:int --resealed-date"
        " --seal-method@PACKAGING_SEAL_METHODS"
        " --moisture-percent:float --chamber-id:int --waiver-reason=",
    ),
    ("quarantine", "pull a sealed packet from circulation", "packet_id:int ...reason"),
    ("discard", "end a packet, reason on record", "packet_id:int --reason!"),
    (
        "inspect",
        "record one look at a packet; bad seals quarantine",
        "packet_id:int --inspector! --inspected-date"
        " --seal-condition=intact@PACKAGING_SEAL_CONDITIONS"
        " --label-illegible+ --weight-grams:float"
        " --action=none@PACKAGING_INSPECTION_ACTIONS ...reason ...notes",
    ),
    ("inspections", "one packet's inspection history", "packet_id:int"),
    ("coverage", "packet coverage per live lot, least covered first"),
    ("lot", "one lot's packets, packaged and loose seed", "lot_id:int"),
    ("census", "live packets per chamber, unassigned included"),
    ("mix", "containers and seal methods in use, trouble rates"),
    ("seal-age", "age bands of the closures currently holding"),
    ("due", "sealed packets past inspection interval (exit 1 if any)"),
    ("compromised", "packets awaiting a seal verdict (exit 1 if any)"),
    ("moisture", "sealed wet or unmeasured packets (exit 1 if any)"),
    ("drift", "packets whose weight moved (exit 1 if any)"),
    ("outcomes", "what inspections have been finding, in aggregate"),
    ("reseals", "how often packets open and how long they stay open"),
    ("dashboard", "shelf health (exit 1 if attention)"),
    ("briefing", "the shelf as managers read it"),
    ("lot-briefing", "one lot's coverage and worst packet", "lot_id:int"),
    ("quality", "audit-readiness grade for one packet", "packet_id:int"),
    ("portfolio", "every live packet graded, worst first"),
    (
        "preview-pack",
        "whether a packet would seal, writing nothing",
        "--lot-id!:int --quantity-seeds!:int --moisture-percent:float",
    ),
    ("preview-open", "what opening would mean, seam uncut", "packet_id:int"),
    ("checklist", "ordered steps for one packaging phase", "phase"),
    ("glossary", "packaging terms in teaching order"),
    ("faq", "questions new bench staff ask first"),
    ("methods", "packaging thresholds and definitions"),
)


def _inspect(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    """Inspection row: the label switch inverts into the domain flag."""
    record = packaging.record_inspection(
        store,
        args.packet_id,
        inspector=args.inspector,
        inspected_date=args.inspected_date,
        seal_condition=args.seal_condition,
        label_legible=not args.label_illegible,
        weight_grams=args.weight_grams,
        action=args.action,
        reason=args.reason,
        notes=args.notes,
    )
    return cli.record_result(record)


_PACKAGING_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        packaging.create_packet,
        "code lot_id quantity_seeds container_type seal_method chamber_id"
        " sealed_date moisture_percent position_label waiver_reason notes",
    ),
    "list": cli.listing(
        packaging.list_packets, "status container_type lot_id chamber_id limit offset"
    ),
    "show": cli.record(packaging.get_packet, by="packet_id"),
    "open": cli.record(packaging.open_packet, "opened_date purpose", by="packet_id"),
    "reseal": cli.record(
        packaging.reseal_packet,
        "resealed_date seal_method moisture_percent chamber_id waiver_reason",
        by="packet_id",
    ),
    "quarantine": cli.record(packaging.quarantine_packet, "reason", by="packet_id"),
    "discard": cli.record(packaging.discard_packet, "reason", by="packet_id"),
    "inspect": _inspect,
    "inspections": cli.listing(packaging.list_packet_inspections, by="packet_id"),
    "coverage": cli.answer(packaging_reports.coverage_report),
    "lot": cli.answer(packaging_reports.lot_coverage, by="lot_id"),
    "census": cli.answer(packaging_reports.chamber_census),
    "mix": cli.answer(packaging_reports.container_mix),
    "seal-age": cli.answer(packaging_reports.seal_age_bands),
    "due": cli.flagged_answer(packaging_reports.inspection_due),
    "compromised": cli.flagged_answer(packaging_reports.compromised_queue),
    "moisture": cli.flagged_answer(packaging_reports.moisture_risk),
    "drift": cli.flagged_answer(packaging_reports.weight_drift),
    "outcomes": cli.answer(packaging_reports.inspection_outcomes),
    "reseals": cli.answer(packaging_reports.reseal_history),
    "dashboard": cli.dashboard(packaging_reports.packaging_dashboard),
    "briefing": cli.answer(packaging_depth.shelf_briefing),
    "lot-briefing": cli.answer(packaging_depth.lot_briefing, by="lot_id"),
    "quality": cli.answer(packaging_depth.packet_quality, by="packet_id"),
    "portfolio": cli.answer(packaging_depth.portfolio_quality),
    "preview-pack": cli.answer(
        packaging_depth.pack_preview, "lot_id quantity_seeds moisture_percent"
    ),
    "preview-open": cli.answer(packaging_depth.open_preview, by="packet_id"),
    "checklist": cli.answer(packaging_depth.checklist, "phase"),
    "glossary": cli.answer(packaging_depth.glossary),
    "faq": cli.answer(packaging_depth.frequently_asked),
    "methods": cli.answer(packaging_depth.method_notes),
}

GROUP = cli.Group(
    "packaging",
    "seed packets, container sealing, and packet inspections",
    _PACKAGING_COMMANDS,
    _PACKAGING_HANDLERS,
)
