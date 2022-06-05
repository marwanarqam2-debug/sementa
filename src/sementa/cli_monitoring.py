"""CLI handlers for storage monitoring: spec, dispatch, format."""

from __future__ import annotations

import argparse

from sementa import monitoring
from sementa.cli_support import (
    Handler,
    HandlerResult,
    Subparsers,
    add_group,
    cmd,
    dispatch,
    flagged,
    listing_payload,
    pick,
    record_result,
)
from sementa.store import Store

_COMMANDS = (
    cmd(
        "record",
        "record a chamber condition reading",
        "--chamber-id!:int --recorded-date! --temperature-c!:float"
        " --relative-humidity!:float --recorded-by! ...notes",
    ),
    cmd("readings", "readings for one chamber, newest first", "chamber_id:int"),
    cmd("alerts", "unacknowledged excursions (exit 1 if any)", "--severity@ALERT_SEVERITIES"),
    cmd(
        "acknowledge",
        "acknowledge an excursion with action taken",
        "reading_id:int --acknowledged-date! --acknowledged-by! --action-taken!",
    ),
    cmd("health", "condition summary for one chamber", "chamber_id:int --days=90:int"),
    cmd("streaks", "longest excursion run for one chamber", "chamber_id:int"),
    cmd("stale", "chambers without recent readings (exit 1 if any)", "--interval-days=7:int"),
)


def add_monitoring_commands(subparsers: Subparsers) -> None:
    add_group(
        subparsers, "monitoring", "chamber condition monitoring", "monitoring_command", _COMMANDS
    )


_HANDLERS: dict[str, Handler] = {
    "record": lambda s, a: record_result(
        monitoring.record_reading(
            s,
            **pick(a, "chamber_id recorded_date temperature_c relative_humidity recorded_by notes"),
        )
    ),
    "readings": lambda s, a: listing_payload(monitoring.readings_for_chamber(s, a.chamber_id)),
    "alerts": lambda s, a: flagged(monitoring.unacknowledged_alerts(s, severity=a.severity)),
    "acknowledge": lambda s, a: record_result(
        monitoring.acknowledge_alert(
            s, a.reading_id, **pick(a, "acknowledged_date acknowledged_by action_taken")
        )
    ),
    "health": lambda s, a: (monitoring.chamber_health(s, a.chamber_id, days=a.days), 0),
    "streaks": lambda s, a: (monitoring.excursion_streaks(s, a.chamber_id), 0),
    "stale": lambda s, a: flagged(monitoring.stale_chambers(s, interval_days=a.interval_days)),
}


def handle_monitoring(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.monitoring_command, _HANDLERS, store, args)
