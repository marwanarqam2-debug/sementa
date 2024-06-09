"""CLI handlers for backorders, reservations, and fulfilment reports.

Commands follow the promise lifecycle: compute a shortfall, open
the wait, fill it as stock arrives, hold seed while paperwork
settles, consume holds at dispatch, and sweep what lapses. Exit
codes carry attention semantics: overdue waits, expiring holds,
and an unhealthy dashboard exit 1 while they need a curator.
Read-only reports never write, so the queue and rates are safe
from cron; the sweep is the one command that closes records,
and its preview twin exists so nobody runs it blind.
Command names follow promise language: open, fill, reserve,
release, consume, sweep. Generic transition commands were avoided
where a step has prerequisites, because typing a named step
reminds the curator of its gates. Reports that demand action exit
nonzero so season scripts fail loudly while planting windows can
still be saved. Guidance commands answer without queue state,
keeping training material available on a fresh checkout before
any request exists in the register.
Preview commands sit beside the operations they rehearse in help
output, so a curator who finds sweep also finds preview-complete
style rehearsal for expiry. Guidance commands are grouped with
reports rather than writes, signalling they are safe to run in
training, cron, and partner correspondence preparation alike.
"""

from sementa import cli_support as cli
from sementa import fulfilment, fulfilment_depth, fulfilment_reports
from sementa import fulfilment_reservations as reservations

_FULFILMENT_COMMANDS = (
    (
        "backorder-create",
        "open a wait for unallocated seed",
        "--code! --request-id!:int --accession-id!:int --quantity-wanted!:int"
        " --priority=normal@FULFILMENT_PRIORITIES --requested-date --needed-by ...notes",
    ),
    (
        "backorder-open",
        "backorder exactly a request line's shortfall",
        "--code! --request-id!:int --accession-id!:int --line-quantity!:int"
        " --priority=normal@FULFILMENT_PRIORITIES --needed-by ...notes",
    ),
    (
        "backorder-list",
        "list backorders",
        "--status@FULFILMENT_BACKORDER_STATUSES --priority@FULFILMENT_PRIORITIES"
        " --request-id:int --accession-id:int ...page",
    ),
    ("backorder-show", "one backorder by id", "backorder_id:int"),
    (
        "shortfall",
        "unpromised gap on one request line",
        "--request-id!:int --accession-id!:int --quantity-wanted!:int",
    ),
    (
        "allocation-shortfall",
        "what today's orderable stock cannot cover",
        "--accession-id!:int --quantity-seeds!:int --allow-untested+",
    ),
    (
        "fill",
        "fill part or all of a wait from one lot",
        "backorder_id:int --lot-id!:int --quantity-seeds!:int --waiver-reason=",
    ),
    ("cancel", "cancel a wait's remainder, reason on record", "backorder_id:int --reason!"),
    ("queue", "open waits in needed-by then age order", "--limit=500:int"),
    ("overdue", "waits past needed-by (exit 1 if any)"),
    ("ageing", "open waits by age band, stale waits named"),
    ("rates", "fulfilment rate overall and by priority"),
    ("demand", "open demand per accession beside orderable seed"),
    ("request", "one request's items, waits, holds, and rate", "request_id:int"),
    ("recipients", "promise-keeping per recipient, poorest first"),
    ("cohorts", "backorders by month the wait began"),
    (
        "reserve",
        "hold lot seed for one request until an expiry",
        "--code! --lot-id!:int --request-id!:int --quantity-seeds!:int --reason!"
        " --held-date --expires-date ...notes",
    ),
    (
        "reservation-list",
        "list stock reservations",
        "--status@FULFILMENT_RESERVATION_STATUSES --lot-id:int --request-id:int ...page",
    ),
    ("reservation-show", "one stock reservation by id", "reservation_id:int"),
    ("release", "return held seed to the pool", "reservation_id:int ...reason"),
    ("consume", "close one hold as its seed ships", "reservation_id:int"),
    ("consume-request", "consume every live hold on a request", "request_id:int"),
    ("pressure", "lots carrying holds: held, free, next lapse"),
    ("expiring", "holds lapsing soon (exit 1 if any)", "--within-days=7:int"),
    ("lot", "one lot's stock, holds, free seed, and demand", "lot_id:int"),
    ("sweep", "expire lapsed holds and overdue waits"),
    ("dashboard", "fulfilment health (exit 1 if attention)"),
    ("briefing", "the waiting list as managers read it"),
    ("request-briefing", "one request's promise standing", "request_id:int"),
    ("checklist", "ordered steps for one fulfilment phase", "phase"),
    ("glossary", "fulfilment terms in teaching order"),
    ("faq", "questions new distribution staff ask first"),
    ("quality", "audit-readiness grade for one wait", "backorder_id:int"),
    ("portfolio-quality", "every open wait graded, worst first"),
    (
        "preview-fill",
        "whether a fill would land, writing nothing",
        "backorder_id:int --lot-id!:int --quantity-seeds!:int",
    ),
    ("preview-reserve", "whether a hold fits free seed", "--lot-id!:int --quantity-seeds!:int"),
    ("preview-sweep", "what the expiry sweep would close today"),
    ("methods", "fulfilment definitions and thresholds"),
)

_FULFILMENT_HANDLERS: dict[str, cli.Handler] = {
    "backorder-create": cli.record(
        fulfilment.create_backorder,
        "code request_id accession_id quantity_wanted priority requested_date needed_by notes",
    ),
    "backorder-open": cli.record(
        fulfilment.open_backorder_for_shortfall,
        "code request_id accession_id line_quantity priority needed_by notes",
    ),
    "backorder-list": cli.listing(
        fulfilment.list_backorders, "status priority request_id accession_id limit offset"
    ),
    "backorder-show": cli.record(fulfilment.get_backorder, by="backorder_id"),
    "shortfall": cli.answer(
        fulfilment.request_line_shortfall, "request_id accession_id quantity_wanted"
    ),
    "allocation-shortfall": cli.answer(
        fulfilment.allocation_shortfall, "accession_id quantity_seeds allow_untested"
    ),
    "fill": cli.record(
        fulfilment.fill_backorder, "lot_id quantity_seeds waiver_reason", by="backorder_id"
    ),
    "cancel": cli.record(fulfilment.cancel_backorder, "reason", by="backorder_id"),
    "queue": cli.answer(fulfilment_reports.backorder_queue, "limit"),
    "overdue": cli.flagged_answer(fulfilment_reports.overdue_backorders),
    "ageing": cli.answer(fulfilment_reports.ageing_report),
    "rates": cli.answer(fulfilment_reports.fulfilment_rates),
    "demand": cli.answer(fulfilment_reports.accession_demand),
    "request": cli.answer(fulfilment_reports.request_fulfilment, by="request_id"),
    "recipients": cli.answer(fulfilment_reports.recipient_fulfilment),
    "cohorts": cli.answer(fulfilment_reports.monthly_cohorts),
    "reserve": cli.record(
        reservations.reserve_stock,
        "code lot_id request_id quantity_seeds reason held_date expires_date notes",
    ),
    "reservation-list": cli.listing(
        fulfilment.list_reservations, "status lot_id request_id limit offset"
    ),
    "reservation-show": cli.record(fulfilment.get_reservation, by="reservation_id"),
    "release": cli.record(reservations.release_reservation, "reason", by="reservation_id"),
    "consume": cli.record(reservations.consume_reservation, by="reservation_id"),
    "consume-request": cli.answer(reservations.consume_request_reservations, by="request_id"),
    "pressure": cli.answer(fulfilment_reports.reservation_pressure),
    "expiring": cli.flagged_answer(fulfilment_reports.expiring_reservations, "within_days"),
    "lot": cli.answer(fulfilment_reports.lot_availability, by="lot_id"),
    "sweep": cli.answer(reservations.sweep_expired),
    "dashboard": cli.dashboard(fulfilment_reports.fulfilment_dashboard),
    "briefing": cli.answer(fulfilment_depth.queue_briefing),
    "request-briefing": cli.answer(fulfilment_depth.request_briefing, by="request_id"),
    "checklist": cli.answer(fulfilment_depth.checklist, "phase"),
    "glossary": cli.answer(fulfilment_depth.glossary),
    "faq": cli.answer(fulfilment_depth.frequently_asked),
    "quality": cli.answer(fulfilment_depth.wait_quality, by="backorder_id"),
    "portfolio-quality": cli.answer(fulfilment_depth.portfolio_quality),
    "preview-fill": cli.answer(
        fulfilment_depth.fill_preview, "lot_id quantity_seeds", by="backorder_id"
    ),
    "preview-reserve": cli.answer(fulfilment_depth.reserve_preview, "lot_id quantity_seeds"),
    "preview-sweep": cli.answer(fulfilment_depth.sweep_preview),
    "methods": cli.answer(fulfilment_depth.method_notes),
}

GROUP = cli.Group(
    "fulfilment",
    "backorders, stock reservations, and fulfilment rates",
    _FULFILMENT_COMMANDS,
    _FULFILMENT_HANDLERS,
)
