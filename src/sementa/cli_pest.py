"""CLI handlers for pest traps, checks, treatments, and reports.

Commands follow the work in the chamber doorway: install a
trap, read it monthly, escalate or retire from the check itself,
plan and run a treatment, and keep seed out until clearance.
Attention commands -- overdue checks, dying lures, escalated
traps, the dashboard -- exit 1 while they have anything to say,
so a cron-driven round fails loudly instead of filing silence.
Guidance and previews answer without writing, which makes them
safe to run while arguing about whether a treatment is needed.
"""

from sementa import cli_support as cli
from sementa import pest, pest_depth, pest_reports

_PEST_COMMANDS = (
    (
        "trap-install",
        "place a trap in a chamber",
        "--code! --chamber-id!:int --trap-type!@PEST_TRAP_TYPES --target-pest!"
        " --position-label! --installed-date --lure-expires-date ...notes",
    ),
    (
        "trap-list",
        "list pest traps",
        "--status@PEST_TRAP_STATUSES --trap-type@PEST_TRAP_TYPES --chamber-id:int ...page",
    ),
    ("trap-show", "one trap by id", "trap_id:int"),
    ("trap-retire", "take a trap out of service, reason kept", "trap_id:int --reason!"),
    ("trap-lose", "mark a trap not found at its position", "trap_id:int --reason!"),
    (
        "check",
        "read one active trap",
        "trap_id:int --checker! --catch-count!:int --checked-date"
        " --species-identified= --action=none@PEST_CHECK_ACTIONS"
        " --lure-expires-date --reason= ...notes",
    ),
    ("checks", "one trap's readings, newest first", "trap_id:int"),
    (
        "treatment-plan",
        "plan a chamber treatment",
        "--code! --chamber-id!:int --treatment-type!@PEST_TREATMENT_TYPES"
        " --target-pest! --planned-date! --operator= --reason! ...notes",
    ),
    (
        "treatment-list",
        "list pest treatments",
        "--status@PEST_TREATMENT_STATUSES --treatment-type@PEST_TREATMENT_TYPES"
        " --chamber-id:int ...page",
    ),
    ("treatment-show", "one treatment by id", "treatment_id:int"),
    ("treatment-start", "begin a planned treatment", "treatment_id:int --started-date"),
    (
        "treatment-complete",
        "finish a treatment, stamp clearance",
        "treatment_id:int --clearance-date! --completed-date",
    ),
    ("treatment-cancel", "call off a treatment, reason kept", "treatment_id:int --reason!"),
    ("overdue", "traps unread past the interval (exit 1 if any)"),
    ("lures", "lures expiring soon (exit 1 if any)", "--within-days=14:int"),
    ("escalated", "traps whose latest catch escalated (exit 1 if any)"),
    ("hotspots", "catch concentration by chamber", "--within-days=90:int"),
    ("trend", "monthly catch across every trap"),
    ("species", "identified species by attributed catch"),
    ("history", "one chamber's treatment history", "chamber_id:int"),
    ("risk", "chambers ranked by pest risk, blindness included"),
    ("coverage", "monitoring density by chamber type, thinnest first"),
    ("trap-ages", "active traps by installed age and reading discipline"),
    ("dashboard", "pest health (exit 1 if attention)"),
    ("briefing", "the store's pest standing as managers read it"),
    ("chamber-briefing", "one chamber's level and next actions", "chamber_id:int"),
    ("checklist", "ordered steps for one pest phase", "phase"),
    ("glossary", "pest terms in teaching order"),
    ("faq", "questions new store staff ask first"),
    ("quality", "audit grade for one trap", "trap_id:int"),
    ("chamber-quality", "audit grade for one chamber", "chamber_id:int"),
    ("portfolio-quality", "every active trap graded, worst first"),
    (
        "preview-treatment",
        "whether a treatment could run here, writing nothing",
        "--chamber-id!:int --treatment-type!@PEST_TREATMENT_TYPES" " --planned-date --operator=",
    ),
    (
        "preview-check",
        "what recording this reading would do",
        "trap_id:int --catch-count!:int --action=none@PEST_CHECK_ACTIONS",
    ),
    ("methods", "pest definitions and thresholds"),
)

_PEST_HANDLERS: dict[str, cli.Handler] = {
    "trap-install": cli.record(
        pest.install_trap,
        "code chamber_id trap_type target_pest position_label"
        " installed_date lure_expires_date notes",
    ),
    "trap-list": cli.listing(pest.list_traps, "status trap_type chamber_id limit offset"),
    "trap-show": cli.record(pest.get_trap, by="trap_id"),
    "trap-retire": cli.record(pest.retire_trap, "reason", by="trap_id"),
    "trap-lose": cli.record(pest.lose_trap, "reason", by="trap_id"),
    "check": cli.record(
        pest.record_check,
        "checker catch_count checked_date species_identified action"
        " lure_expires_date reason notes",
        by="trap_id",
    ),
    "checks": cli.listing(pest.list_checks, by="trap_id"),
    "treatment-plan": cli.record(
        pest.plan_treatment,
        "code chamber_id treatment_type target_pest planned_date operator reason notes",
    ),
    "treatment-list": cli.listing(
        pest.list_treatments, "status treatment_type chamber_id limit offset"
    ),
    "treatment-show": cli.record(pest.get_treatment, by="treatment_id"),
    "treatment-start": cli.record(pest.start_treatment, "started_date", by="treatment_id"),
    "treatment-complete": cli.record(
        pest.complete_treatment, "clearance_date completed_date", by="treatment_id"
    ),
    "treatment-cancel": cli.record(pest.cancel_treatment, "reason", by="treatment_id"),
    "overdue": cli.flagged_answer(pest_reports.overdue_checks),
    "lures": cli.flagged_answer(pest_reports.lure_expiry_queue, "within_days"),
    "escalated": cli.flagged_answer(pest_reports.escalated_traps),
    "hotspots": cli.answer(pest_reports.catch_hotspots, "within_days"),
    "trend": cli.answer(pest_reports.catch_trend),
    "species": cli.answer(pest_reports.species_tally),
    "history": cli.answer(pest_reports.treatment_history, by="chamber_id"),
    "risk": cli.answer(pest_reports.chamber_risk_ranking),
    "coverage": cli.answer(pest_reports.coverage_by_chamber_type),
    "trap-ages": cli.answer(pest_reports.trap_age_profile),
    "dashboard": cli.dashboard(pest_reports.pest_dashboard),
    "briefing": cli.answer(pest_depth.store_briefing),
    "chamber-briefing": cli.answer(pest_depth.chamber_briefing, by="chamber_id"),
    "checklist": cli.answer(pest_depth.checklist, "phase"),
    "glossary": cli.answer(pest_depth.glossary),
    "faq": cli.answer(pest_depth.frequently_asked),
    "quality": cli.answer(pest_depth.trap_quality, by="trap_id"),
    "chamber-quality": cli.answer(pest_depth.chamber_quality, by="chamber_id"),
    "portfolio-quality": cli.answer(pest_depth.portfolio_quality),
    "preview-treatment": cli.answer(
        pest_depth.treatment_preview, "chamber_id treatment_type planned_date operator"
    ),
    "preview-check": cli.answer(pest_depth.check_preview, "catch_count action", by="trap_id"),
    "methods": cli.answer(pest_depth.method_notes),
}

GROUP = cli.Group(
    "pest",
    "storage pest traps, checks, and treatments",
    _PEST_COMMANDS,
    _PEST_HANDLERS,
)
