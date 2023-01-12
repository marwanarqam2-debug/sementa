"""CLI handlers for storage monitoring: spec, dispatch, format.

Alerts and stale chambers are negative answers (exit 1 while any
remain), so a cron job can page on unacknowledged excursions or
silent sensors without parsing the payload.
"""

from sementa import cli_support as cli
from sementa import monitoring

_MONITORING_COMMANDS = (
    (
        "record",
        "record a chamber condition reading",
        "--chamber-id!:int --recorded-date! --temperature-c!:float --relative-humidity!:float"
        " --recorded-by! ...notes",
    ),
    ("readings", "readings for one chamber, newest first", "chamber_id:int"),
    ("alerts", "unacknowledged excursions (exit 1 if any)", "--severity@ALERT_SEVERITIES"),
    (
        "acknowledge",
        "acknowledge an excursion with action taken",
        "reading_id:int --acknowledged-date! --acknowledged-by! --action-taken!",
    ),
    ("health", "condition summary for one chamber", "chamber_id:int --days=90:int"),
    ("streaks", "longest excursion run for one chamber", "chamber_id:int"),
    ("stale", "chambers without recent readings (exit 1 if any)", "--interval-days=7:int"),
)


_MONITORING_HANDLERS: dict[str, cli.Handler] = {
    "record": cli.record(
        monitoring.record_reading,
        "chamber_id recorded_date temperature_c relative_humidity recorded_by notes",
    ),
    "readings": cli.listing(monitoring.readings_for_chamber, by="chamber_id"),
    "alerts": cli.flagged_answer(monitoring.unacknowledged_alerts, "severity"),
    "acknowledge": cli.record(
        monitoring.acknowledge_alert,
        "acknowledged_date acknowledged_by action_taken",
        by="reading_id",
    ),
    "health": cli.answer(monitoring.chamber_health, "days", by="chamber_id"),
    "streaks": cli.answer(monitoring.excursion_streaks, by="chamber_id"),
    "stale": cli.flagged_answer(monitoring.stale_chambers, "interval_days"),
}


GROUP = cli.Group(
    "monitoring", "chamber condition monitoring", _MONITORING_COMMANDS, _MONITORING_HANDLERS
)
