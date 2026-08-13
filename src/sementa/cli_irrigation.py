"""CLI handlers for irrigation zones, tanks, runs, and leaks.

The group is "irrigation" because that is the work: keeping
glasshouse, orchard, and regeneration plots watered from
sources that empty, through pipes that leak. Command names
follow the water instead -- zone, tank, schedule, run, leak --
so typing a step reminds the curator of its gates: a run
promises no more than the tank holds, a schedule touches no
other regime on the boundary day, a leak closes only with its
repair note. Reports that demand action exit nonzero: dry
zones, low tanks, open leaks, overdue runs, and an unhealthy
dashboard fail loudly in cron while water can still move.
Guidance commands answer without any zone on record, keeping
training material available on a fresh checkout. Preview
commands sit beside the gated operations they rehearse, so
whoever finds schedule-add also finds preview-schedule.
"""

from sementa import cli_support as cli
from sementa import (
    irrigation,
    irrigation_analysis,
    irrigation_depth,
    irrigation_economics,
    irrigation_reports,
)

_IRRIGATION_COMMANDS = (
    (
        "zone-add",
        "register one watered place and its moisture band",
        "--code! --name! --site-kind!@IRRIGATION_SITE_KINDS"
        " --area-m2!:float --target-moisture-min-percent!:float"
        " --target-moisture-max-percent!:float --location= ...notes",
    ),
    (
        "zone-list",
        "list irrigation zones",
        "--status@IRRIGATION_ZONE_STATUSES" " --site-kind@IRRIGATION_SITE_KINDS --location ...page",
    ),
    ("zone-show", "one irrigation zone by id", "zone_id:int"),
    ("zone-pause", "rest a zone, reason kept", "zone_id:int --reason!"),
    ("zone-resume", "return a paused zone to the roster", "zone_id:int"),
    (
        "tank-add",
        "register one water source and its level",
        "--code! --name! --capacity-litres!:float"
        " --source-kind=tank@IRRIGATION_SOURCE_KINDS"
        " --level-litres=0:float ...notes",
    ),
    (
        "tank-list",
        "list water sources",
        "--status@IRRIGATION_TANK_STATUSES" " --source-kind@IRRIGATION_SOURCE_KINDS ...page",
    ),
    (
        "tank-refill",
        "add water to a source, never past capacity",
        "tank_id:int --amount-litres!:float ...notes",
    ),
    (
        "tank-level",
        "correct a level to what the dip says",
        "tank_id:int --level-litres!:float ...notes",
    ),
    (
        "schedule-add",
        "promise one zone water over one window",
        "--code! --zone-id!:int --tank-id!:int --start-date!"
        " --end-date! --planned-volume-litres!:float"
        " --method=drip@IRRIGATION_METHODS --interval-days=1:int"
        " ...notes",
    ),
    (
        "schedule-list",
        "list watering schedules",
        "--status@IRRIGATION_SCHEDULE_STATUSES --zone-id:int"
        " --tank-id:int --method@IRRIGATION_METHODS ...page",
    ),
    ("schedule-activate", "start a schedule's regime", "schedule_id:int"),
    ("schedule-cancel", "call a schedule off, reason kept", "schedule_id:int --reason!"),
    (
        "run-plan",
        "plan one watering against today's level",
        "--code! --zone-id!:int --tank-id!:int --run-date!"
        " --planned-volume-litres!:float --schedule-id:int"
        " --operator= ...notes",
    ),
    (
        "run-list",
        "list watering runs",
        "--status@IRRIGATION_RUN_STATUSES --zone-id:int" " --tank-id:int --schedule-id:int ...page",
    ),
    ("run-start", "open the valve, level rechecked", "run_id:int --started-date"),
    (
        "run-complete",
        "close with the volume that flowed, deducted",
        "run_id:int --actual-volume-litres!:float --completed-date" " ...notes",
    ),
    ("run-fail", "record a failed watering, reason kept", "run_id:int --reason!"),
    ("run-cancel", "call a planned run off, reason kept", "run_id:int --reason!"),
    (
        "moisture-record",
        "record one moisture reading, flagged to band",
        "--code! --zone-id!:int --moisture-percent!:float"
        " --reader! --reading-date --depth-cm=15:float"
        " --method=probe@IRRIGATION_MOISTURE_METHODS ...notes",
    ),
    (
        "moisture-list",
        "list moisture readings",
        "--zone-id:int --method@IRRIGATION_MOISTURE_METHODS" " --reader ...page",
    ),
    (
        "leak-report",
        "report one leak against a zone or tank",
        "--code! --location! --zone-id:int --tank-id:int"
        " --severity=medium@IRRIGATION_LEAK_SEVERITIES"
        " --reported-date --estimated-loss-litres:float ...notes",
    ),
    (
        "leak-list",
        "list leak incidents",
        "--status@IRRIGATION_LEAK_STATUSES"
        " --severity@IRRIGATION_LEAK_SEVERITIES --zone-id:int"
        " --tank-id:int ...page",
    ),
    ("leak-repair", "record the repair, in words", "leak_id:int --repair-note!"),
    (
        "leak-close",
        "close a leak, repair note demanded",
        "leak_id:int --repair-note= --closed-date",
    ),
    ("census", "zones by site kind and status"),
    ("dry-zones", "active zones read dry (exit 1 if any)"),
    ("low-tanks", "active tanks at the low line (exit 1 if any)"),
    ("leak-queue", "open leaks, worst first (exit 1 if any)"),
    ("overdue-runs", "open runs past their date (exit 1 if any)"),
    ("dashboard", "irrigation health (exit 1 if attention)"),
    ("briefing", "the water position as managers read it"),
    ("checklist", "ordered steps for one irrigation phase", "phase"),
    ("glossary", "irrigation terms in teaching order"),
    ("faq", "questions water keepers ask first"),
    ("quality", "housekeeping grade for one zone", "zone_id:int"),
    ("portfolio-quality", "every live zone graded, worst first"),
    (
        "preview-schedule",
        "whether a window would schedule, writing nothing",
        "zone_id:int --start-date! --end-date!",
    ),
    (
        "preview-run",
        "whether a draw would be promised, gate rehearsed",
        "zone_id:int --tank-id!:int --volume-litres:float",
    ),
    ("methods", "irrigation definitions and thresholds"),
    ("horizon", "open schedule windows by ending month"),
    ("trend", "runs by run year"),
    ("methods-use", "schedules and planned volume by method"),
    ("leak-burden", "leaks by severity, worst first"),
    ("moisture-flags", "reading flags by site kind"),
    (
        "economics",
        "irrigation economics overview: delivery and loss money",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "zone-delivery-costs",
        "delivered water cost by zone, dearest cubic metre first",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "source-cost-comparison",
        "sources ranked by delivered cubic metre cost",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "schedule-adherence-cost",
        "promised against delivered water, deviation priced",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "leakage-loss-cost",
        "leak losses and repair labour, worst first",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "maintenance-cost-by-zone",
        "leak losses and repair visits by zone",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
    (
        "seasonal-economics",
        "delivery and leakage money by calendar quarter",
        "--water-cents-per-m3:int --energy-cents-per-m3:int --labour-cents-per-run:int",
    ),
)

_IRRIGATION_HANDLERS: dict[str, cli.Handler] = {
    "zone-add": cli.record(irrigation.create_zone),
    "zone-list": cli.listing(irrigation.list_zones),
    "zone-show": cli.record(irrigation.get_zone, by="zone_id"),
    "zone-pause": cli.record(irrigation.pause_zone, by="zone_id"),
    "zone-resume": cli.record(irrigation.resume_zone, by="zone_id"),
    "tank-add": cli.record(irrigation.create_tank),
    "tank-list": cli.listing(irrigation.list_tanks),
    "tank-refill": cli.record(irrigation.refill_tank, by="tank_id"),
    "tank-level": cli.record(irrigation.record_tank_level, by="tank_id"),
    "schedule-add": cli.record(irrigation.create_schedule),
    "schedule-list": cli.listing(irrigation.list_schedules),
    "schedule-activate": cli.record(irrigation.activate_schedule, by="schedule_id"),
    "schedule-cancel": cli.record(irrigation.cancel_schedule, by="schedule_id"),
    "run-plan": cli.record(irrigation.plan_run),
    "run-list": cli.listing(irrigation.list_runs),
    "run-start": cli.record(irrigation.start_run, by="run_id"),
    "run-complete": cli.record(irrigation.complete_run, by="run_id"),
    "run-fail": cli.record(irrigation.fail_run, by="run_id"),
    "run-cancel": cli.record(irrigation.cancel_run, by="run_id"),
    "moisture-record": cli.record(irrigation.record_moisture),
    "moisture-list": cli.listing(irrigation.list_readings),
    "leak-report": cli.record(irrigation.report_leak),
    "leak-list": cli.listing(irrigation.list_leaks),
    "leak-repair": cli.record(irrigation.repair_leak, by="leak_id"),
    "leak-close": cli.record(irrigation.close_leak, by="leak_id"),
    "census": cli.answer(irrigation_reports.zone_census),
    "dry-zones": cli.flagged_answer(irrigation_reports.dry_zones),
    "low-tanks": cli.flagged_answer(irrigation_reports.low_tanks),
    "leak-queue": cli.flagged_answer(irrigation_reports.leak_queue),
    "overdue-runs": cli.flagged_answer(irrigation_reports.overdue_runs),
    "dashboard": cli.dashboard(irrigation_reports.irrigation_dashboard),
    "briefing": cli.answer(irrigation_depth.briefing),
    "checklist": cli.answer(irrigation_depth.checklist),
    "glossary": cli.answer(irrigation_depth.glossary),
    "faq": cli.answer(irrigation_depth.frequently_asked),
    "quality": cli.answer(irrigation_depth.zone_quality, by="zone_id"),
    "portfolio-quality": cli.answer(irrigation_depth.portfolio_quality),
    "preview-schedule": cli.answer(irrigation_depth.schedule_preview, by="zone_id"),
    "preview-run": cli.answer(irrigation_depth.run_preview, by="zone_id"),
    "methods": cli.answer(irrigation_depth.method_notes),
    "horizon": cli.answer(irrigation_analysis.schedule_horizon),
    "trend": cli.answer(irrigation_analysis.run_trend),
    "methods-use": cli.answer(irrigation_analysis.method_performance),
    "leak-burden": cli.answer(irrigation_analysis.leak_burden),
    "moisture-flags": cli.answer(irrigation_analysis.moisture_flags),
    "economics": cli.answer(irrigation_economics.economics_overview),
    "zone-delivery-costs": cli.answer(irrigation_economics.zone_delivery_costs),
    "source-cost-comparison": cli.answer(irrigation_economics.source_cost_comparison),
    "schedule-adherence-cost": cli.answer(irrigation_economics.schedule_adherence_cost),
    "leakage-loss-cost": cli.answer(irrigation_economics.leakage_loss_cost),
    "maintenance-cost-by-zone": cli.answer(irrigation_economics.maintenance_cost_by_zone),
    "seasonal-economics": cli.answer(irrigation_economics.seasonal_economics),
}

GROUP = cli.Group(
    "irrigation",
    "irrigation zones, tanks, watering runs, moisture, and leaks",
    _IRRIGATION_COMMANDS,
    _IRRIGATION_HANDLERS,
)
