"""CLI handlers for glasshouse compartments and bench bookings.

Commands follow the bench lifecycle: register a room, lodge a
request, preview it against the peak, confirm the promise,
activate when plants arrive, complete when benches clear. Exit
codes carry attention semantics: the dashboard, the contention
queue, and overdue active bookings exit 1 while they need a
curator, so season scripts fail loudly instead of filing silence.
Read-only reports never write, so occupancy and utilization are
safe from cron; previews sit beside the operations they rehearse
so a curator who finds confirm also finds preview-confirm.

Command names use bench language -- request, confirm, activate,
complete, contention -- rather than generic transitions, because
typing the named step reminds the operator of its gates: confirm
tests the peak and the room status, activate tests the window,
complete distinguishes cleared benches from an elapsed promise.
Guidance commands answer without any booking state, keeping the
checklists available on a fresh checkout for training.
"""

from sementa import cli_support as cli
from sementa import (
    glasshouse,
    glasshouse_depth,
    glasshouse_economics,
    glasshouse_reports,
)

_GLASSHOUSE_COMMANDS = (
    (
        "compartment-create",
        "register one glasshouse compartment",
        "--code! --name! --climate-zone!@GLASSHOUSE_CLIMATE_ZONES"
        " --bench-count!:int --bench-area-m2!:float"
        " --status=open@GLASSHOUSE_COMPARTMENT_STATUSES ...notes",
    ),
    (
        "compartment-list",
        "list compartments",
        "--status@GLASSHOUSE_COMPARTMENT_STATUSES --climate-zone@GLASSHOUSE_CLIMATE_ZONES ...page",
    ),
    ("compartment-show", "one compartment by id", "compartment_id:int"),
    (
        "compartment-status",
        "open, maintain, or close a compartment",
        "compartment_id:int status@GLASSHOUSE_COMPARTMENT_STATUSES",
    ),
    (
        "booking-request",
        "lodge an ask for benches (fences nothing yet)",
        "--code! --compartment-id!:int --accession-id:int"
        " --purpose!@GLASSHOUSE_BOOKING_PURPOSES --benches-reserved!:int"
        " --start-date! --end-date! --requester! ...notes",
    ),
    (
        "booking-list",
        "list bench bookings",
        "--status@GLASSHOUSE_BOOKING_STATUSES"
        " --purpose@GLASSHOUSE_BOOKING_PURPOSES"
        " --compartment-id:int --accession-id:int ...page",
    ),
    ("booking-show", "one bench booking by id", "booking_id:int"),
    ("confirm", "promise benches if every day fits", "booking_id:int"),
    ("activate", "plants on benches, inside the window", "booking_id:int"),
    ("complete", "benches cleared, or window elapsed", "booking_id:int"),
    ("cancel", "withdraw a booking, reason on record", "booking_id:int --reason!"),
    ("occupancy", "every room reserved/free on a date", "--on-date"),
    (
        "utilization",
        "bench-days used against capacity over a window",
        "--start-date! --end-date!",
    ),
    ("upcoming", "confirmed starts soon; late activations", "--within-days=14:int"),
    ("overdue", "active bookings past end (exit 1 if any)"),
    ("purpose-mix", "committed bench-days by purpose"),
    ("requester-load", "open benches and bench-days per requester"),
    (
        "economics",
        "glasshouse economics overview: bench-days and money",
        "--start-date --end-date --bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int --plants-per-bench:int --trays-per-bench:int",
    ),
    (
        "compartment-costs",
        "room cost and idle benches over a window, emptiest first",
        "--start-date! --end-date! --bench-cents-per-bench-day:int --heating-cents-per-m2-day:int",
    ),
    (
        "booking-unit-costs",
        "each booking priced to cents per plant and tray",
        "--bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int --plants-per-bench:int --trays-per-bench:int",
    ),
    (
        "purpose-cost-mix",
        "committed bench-days and money by purpose",
        "--bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int --plants-per-bench:int",
    ),
    (
        "accession-costs",
        "growing cost pooled by accession, unattributed last",
        "--bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int --plants-per-bench:int",
    ),
    (
        "unmet-demand",
        "requested asks at quoted value, fittable or not",
        "--bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int",
    ),
    (
        "seasonal-economics",
        "committed bench money by calendar quarter",
        "--bench-cents-per-bench-day:int --heating-cents-per-m2-day:int"
        " --handling-cents-per-booking:int",
    ),
    ("contention", "requests that cannot confirm (exit 1 if any)"),
    ("dashboard", "glasshouse health (exit 1 if attention)"),
    ("briefing", "the house, or one room, as managers read it", "--compartment-id:int"),
    ("quality", "audit-readiness grade for one compartment", "compartment_id:int"),
    ("portfolio-quality", "every compartment graded, worst first"),
    ("preview-confirm", "whether confirming would land", "booking_id:int"),
    (
        "preview-request",
        "whether a hypothetical ask could confirm",
        "--compartment-id!:int --benches-reserved!:int --start-date! --end-date!",
    ),
    ("checklist", "ordered steps for one glasshouse phase", "phase"),
    ("glossary", "glasshouse terms in teaching order"),
    ("faq", "questions new glasshouse staff ask first"),
    ("methods", "glasshouse definitions and thresholds"),
)

_GLASSHOUSE_HANDLERS: dict[str, cli.Handler] = {
    "compartment-create": cli.record(
        glasshouse.create_compartment,
    ),
    "compartment-list": cli.listing(
        glasshouse.list_compartments,
    ),
    "compartment-show": cli.record(glasshouse.get_compartment, by="compartment_id"),
    "compartment-status": cli.record(
        glasshouse.set_compartment_status, by="compartment_id", pos="status"
    ),
    "booking-request": cli.record(
        glasshouse.request_booking,
    ),
    "booking-list": cli.listing(
        glasshouse.list_bookings,
    ),
    "booking-show": cli.record(glasshouse.get_booking, by="booking_id"),
    "confirm": cli.record(glasshouse.confirm_booking, by="booking_id"),
    "activate": cli.record(glasshouse.activate_booking, by="booking_id"),
    "complete": cli.record(glasshouse.complete_booking, by="booking_id"),
    "cancel": cli.record(glasshouse.cancel_booking, by="booking_id"),
    "occupancy": cli.answer(
        glasshouse_reports.occupancy_by_compartment,
    ),
    "utilization": cli.answer(
        glasshouse_reports.utilization,
    ),
    "upcoming": cli.answer(
        glasshouse_reports.upcoming_starts,
    ),
    "overdue": cli.flagged_answer(glasshouse_reports.overdue_active),
    "purpose-mix": cli.answer(glasshouse_reports.purpose_mix),
    "requester-load": cli.answer(glasshouse_reports.requester_load),
    "economics": cli.answer(glasshouse_economics.economics_overview),
    "compartment-costs": cli.answer(glasshouse_economics.compartment_bench_costs),
    "booking-unit-costs": cli.answer(glasshouse_economics.booking_unit_costs),
    "purpose-cost-mix": cli.answer(glasshouse_economics.purpose_cost_mix),
    "accession-costs": cli.answer(glasshouse_economics.accession_costs),
    "unmet-demand": cli.answer(glasshouse_economics.unmet_demand_value),
    "seasonal-economics": cli.answer(glasshouse_economics.seasonal_economics),
    "contention": cli.flagged_answer(glasshouse_reports.contention_queue),
    "dashboard": cli.dashboard(glasshouse_reports.glasshouse_dashboard),
    "briefing": cli.answer(
        glasshouse_depth.glasshouse_briefing,
    ),
    "quality": cli.answer(glasshouse_depth.compartment_quality, by="compartment_id"),
    "portfolio-quality": cli.answer(glasshouse_depth.portfolio_quality),
    "preview-confirm": cli.answer(glasshouse_depth.confirm_preview, by="booking_id"),
    "preview-request": cli.answer(
        glasshouse_depth.request_preview,
    ),
    "checklist": cli.answer(
        glasshouse_depth.checklist,
    ),
    "glossary": cli.answer(glasshouse_depth.glossary),
    "faq": cli.answer(glasshouse_depth.frequently_asked),
    "methods": cli.answer(glasshouse_depth.method_notes),
}

GROUP = cli.Group(
    "glasshouse",
    "glasshouse compartments, bench bookings, and occupancy",
    _GLASSHOUSE_COMMANDS,
    _GLASSHOUSE_HANDLERS,
)
