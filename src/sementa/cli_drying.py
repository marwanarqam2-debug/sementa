"""CLI handlers for moisture equilibration batches and readings.

Command names follow the session: start, reading, equilibrate,
release -- so typing a step reminds the operator of its gate.
Equilibrate refuses until two readings agree at or under target;
release refuses until equilibration is proved. Queues that
demand action exit nonzero: stalled sessions, batches still over
target, proved seed awaiting release, and an unhealthy dashboard
fail loudly in cron while the remedy is still cheap. Guidance
answers without any batch on record, and previews sit beside the
gated moves they rehearse.
"""

from sementa import cli_support as cli
from sementa import drying, drying_analysis, drying_depth, drying_economics, drying_reports

_DRYING_COMMANDS = (
    (
        "start",
        "open a drying session for a live lot over target",
        "--code! --lot-id!:int --method!@DRYING_METHODS --operator!"
        " --target-moisture-percent!:float --initial-moisture-percent!:float"
        " --started-date ...notes",
    ),
    (
        "batch-list",
        "list drying batches",
        "--status@DRYING_STATUSES --method@DRYING_METHODS --lot-id:int" " --operator ...page",
    ),
    ("batch-show", "one drying batch by id", "batch_id:int"),
    (
        "reading",
        "record one moisture measurement",
        "--code! --batch-id!:int --moisture-percent!:float"
        " --temperature-c!:float --relative-humidity-percent!:float"
        " --reader! --reading-date ...notes",
    ),
    (
        "reading-list",
        "list moisture readings",
        "--batch-id:int --reader ...page",
    ),
    ("reading-show", "one moisture reading by id", "reading_id:int"),
    ("equilibrate", "call a batch stable when readings prove it", "batch_id:int"),
    (
        "release",
        "release proved-stable seed to storage",
        "batch_id:int --released-date ...notes",
    ),
    ("fail", "close a spoiled session with its reason", "batch_id:int --reason!"),
    ("cancel", "call a session off, reason on record", "batch_id:int --reason!"),
    ("stalled", "active batches too old or unmeasured (exit 1 if any)"),
    ("above-target", "active batches still over target (exit 1 if any)"),
    ("release-ready", "equilibrated batches awaiting release (exit 1 if any)"),
    ("methods", "method speed and failures, stated together"),
    ("operators", "active sessions per operator, stalest first"),
    ("summary", "one session whole: readings, rate, blockers", "batch_id:int"),
    ("dashboard", "drying room health (exit 1 if attention)"),
    ("briefing", "the drying room as managers read it"),
    ("batch-briefing", "one session's standing and reading", "batch_id:int"),
    ("checklist", "ordered steps for one drying phase", "phase"),
    ("glossary", "equilibration terms in teaching order"),
    ("faq", "questions operators ask first"),
    ("quality", "housekeeping grade for one batch", "batch_id:int"),
    ("portfolio-quality", "every active session graded, worst first"),
    (
        "preview-equilibrate",
        "whether equilibration would record, writing nothing",
        "batch_id:int",
    ),
    (
        "preview-release",
        "whether release would land today, proof checked",
        "batch_id:int",
    ),
    ("method-notes", "equilibration definitions and thresholds"),
    ("trend", "drying slope and forecast for one batch", "batch_id:int"),
    ("forecast", "active batches by forecast, stalled first"),
    ("exposure", "room humidity a batch dried in", "batch_id:int"),
    ("season", "one season's drying record", "--year!:int"),
    (
        "economics",
        "drying economics overview: sessions and money legs",
        "--overview-cents-per-session-day:int"
        " --overview-reading-cents-each:int"
        " --overview-cents-per-kg-water:int"
        " --overview-cents-per-climb:int"
        " --overview-holding-cents-per-day:int"
        " --overview-handling-cents-per-batch:int",
    ),
    (
        "room-occupancy",
        "session-days and rent per drying method",
        "--occupancy-cents-per-session-day:int" " --occupancy-reading-cents-each:int",
    ),
    (
        "moisture-removal",
        "water shed priced per kilogram and per point",
        "--removal-cents-per-kg-water:int --removal-cents-per-point:int",
    ),
    (
        "climb-rework",
        "sessions that climbed back over target, priced",
        "--rework-cents-per-climb:int"
        " --rework-cents-per-regained-point:int"
        " --rework-cents-per-extra-reading:int",
    ),
    (
        "proof-holding",
        "equilibrated seed awaiting release, priced by day",
        "--holding-cents-per-day:int --holding-release-handling-cents:int",
    ),
    (
        "closed-sunk-cost",
        "failed and cancelled sessions, sunk legs apart",
        "--sunk-cents-per-session-day:int --sunk-reading-cents-each:int"
        " --sunk-handling-cents-per-batch:int",
    ),
    (
        "method-economics",
        "every drying method at one tariff, failures carried",
        "--method-cents-per-session-day:int --method-reading-cents-each:int",
    ),
)

_DRYING_HANDLERS: dict[str, cli.Handler] = {
    "start": cli.record(drying.start_batch),
    "batch-list": cli.listing(drying.list_batches),
    "batch-show": cli.record(drying.get_batch, by="batch_id"),
    "reading": cli.record(drying.record_reading),
    "reading-list": cli.listing(drying.list_readings),
    "reading-show": cli.record(drying.get_reading, by="reading_id"),
    "equilibrate": cli.record(drying.mark_equilibrated, by="batch_id"),
    "release": cli.record(drying.release_batch, by="batch_id"),
    "fail": cli.record(drying.fail_batch, by="batch_id"),
    "cancel": cli.record(drying.cancel_batch, by="batch_id"),
    "stalled": cli.flagged_answer(drying_reports.stalled_batches),
    "above-target": cli.flagged_answer(drying_reports.above_target_queue),
    "release-ready": cli.flagged_answer(drying_reports.release_ready_queue),
    "methods": cli.answer(drying_reports.method_performance),
    "operators": cli.answer(drying_reports.operator_load),
    "summary": cli.answer(drying_reports.batch_summary, by="batch_id"),
    "dashboard": cli.dashboard(drying_reports.drying_dashboard),
    "briefing": cli.answer(drying_depth.briefing),
    "batch-briefing": cli.answer(drying_depth.batch_briefing, by="batch_id"),
    "checklist": cli.answer(drying_depth.checklist),
    "glossary": cli.answer(drying_depth.glossary),
    "faq": cli.answer(drying_depth.frequently_asked),
    "quality": cli.answer(drying_depth.batch_quality, by="batch_id"),
    "portfolio-quality": cli.answer(drying_depth.portfolio_quality),
    "preview-equilibrate": cli.answer(drying_depth.equilibrate_preview, by="batch_id"),
    "preview-release": cli.answer(drying_depth.release_preview, by="batch_id"),
    "method-notes": cli.answer(drying_depth.method_notes),
    "trend": cli.answer(drying_analysis.moisture_trend, by="batch_id"),
    "forecast": cli.answer(drying_analysis.forecast_queue),
    "exposure": cli.answer(drying_analysis.humidity_exposure, by="batch_id"),
    "season": cli.answer(drying_analysis.season_summary),
    "economics": cli.answer(drying_economics.economics_overview),
    "room-occupancy": cli.answer(drying_economics.room_occupancy_cost),
    "moisture-removal": cli.answer(drying_economics.moisture_removal_cost),
    "climb-rework": cli.answer(drying_economics.climb_back_rework_cost),
    "proof-holding": cli.answer(drying_economics.proof_holding_cost),
    "closed-sunk-cost": cli.answer(drying_economics.closed_without_release_cost),
    "method-economics": cli.answer(drying_economics.method_economics_comparison),
}

GROUP = cli.Group(
    "drying",
    "moisture equilibration batches and readings",
    _DRYING_COMMANDS,
    _DRYING_HANDLERS,
)
