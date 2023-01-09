"""CLI handlers for seed longevity modelling and its forecasts."""

from sementa import cli_support as cli
from sementa import longevity, longevity_reports

_LONGEVITY_COMMANDS = (
    (
        "assess",
        "record a longevity assessment from model inputs",
        "--lot-id!:int --assessed-date! --initial-viability-percent!:float"
        " --sigma-years!:float --method=ellis_roberts@LONGEVITY_METHODS"
        " --threshold-percent:float --storage-temperature-c:float"
        " --seed-moisture-percent:float --confidence=medium@LONGEVITY_CONFIDENCE_LEVELS"
        " --assessor= ...notes",
    ),
    ("fit", "fit sigma from a lot's viability test history", "lot_id:int --assessor="),
    ("list", "list longevity assessments", "--lot-id:int --method@LONGEVITY_METHODS ...page"),
    ("latest", "latest assessment for one lot", "lot_id:int"),
    (
        "forecast",
        "lots crossing threshold soon (exit 1 if any)",
        "--within-years=10:float",
    ),
    ("monitoring-due", "lots past monitoring interval (exit 1 if any)"),
    ("unassessed", "live lots with no assessment (exit 1 if any)"),
    ("project", "modelled viability years ahead", "lot_id:int --years=10:float"),
    ("dashboard", "longevity health (exit 1 if attention)"),
)

_LONGEVITY_HANDLERS: dict[str, cli.Handler] = {
    "assess": cli.record(
        longevity.assess_lot,
        "lot_id assessed_date initial_viability_percent sigma_years method"
        " threshold_percent storage_temperature_c seed_moisture_percent"
        " confidence assessor notes",
    ),
    "fit": cli.record(longevity.fit_lot, "assessor", by="lot_id"),
    "list": cli.listing(longevity.list_assessments, "lot_id method limit offset"),
    "latest": cli.record(longevity.latest_assessment, by="lot_id"),
    "forecast": cli.flagged_answer(longevity_reports.threshold_forecast, "within_years"),
    "monitoring-due": cli.flagged_answer(longevity_reports.monitoring_due),
    "unassessed": cli.flagged_answer(longevity_reports.unassessed_lots),
    "project": cli.answer(longevity_reports.project_lot, "years", by="lot_id"),
    "dashboard": cli.dashboard(longevity_reports.longevity_dashboard),
}

GROUP = cli.Group("longevity", "seed longevity modelling", _LONGEVITY_COMMANDS, _LONGEVITY_HANDLERS)
