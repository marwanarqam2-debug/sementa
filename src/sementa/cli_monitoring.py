"""CLI handlers for storage monitoring: parse, call, format."""

from __future__ import annotations

import argparse

from sementa import declarations, monitoring
from sementa.cli_registry import HandlerResult, listing_payload, record_result
from sementa.store import Store


def add_monitoring_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("monitoring", help="chamber condition monitoring")
    sub = group.add_subparsers(dest="monitoring_command", required=True)
    reading = sub.add_parser("record", help="record a chamber condition reading")
    reading.add_argument("--chamber-id", required=True, type=int)
    reading.add_argument("--recorded-date", required=True)
    reading.add_argument("--temperature-c", required=True, type=float)
    reading.add_argument("--relative-humidity", required=True, type=float)
    reading.add_argument("--recorded-by", required=True)
    reading.add_argument("--notes", default="")
    readings = sub.add_parser("readings", help="readings for one chamber, newest first")
    readings.add_argument("chamber_id", type=int)
    alerts = sub.add_parser("alerts", help="unacknowledged excursions (exit 1 if any)")
    alerts.add_argument("--severity", choices=declarations.ALERT_SEVERITIES)
    ack = sub.add_parser("acknowledge", help="acknowledge an excursion with action taken")
    ack.add_argument("reading_id", type=int)
    ack.add_argument("--acknowledged-date", required=True)
    ack.add_argument("--acknowledged-by", required=True)
    ack.add_argument("--action-taken", required=True)
    health = sub.add_parser("health", help="condition summary for one chamber")
    health.add_argument("chamber_id", type=int)
    health.add_argument("--days", type=int, default=90)
    streaks = sub.add_parser("streaks", help="longest excursion run for one chamber")
    streaks.add_argument("chamber_id", type=int)
    stale = sub.add_parser("stale", help="chambers without recent readings (exit 1 if any)")
    stale.add_argument("--interval-days", type=int, default=7)


def handle_monitoring(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.monitoring_command
    if command == "record":
        return record_result(
            monitoring.record_reading(
                store,
                chamber_id=args.chamber_id,
                recorded_date=args.recorded_date,
                temperature_c=args.temperature_c,
                relative_humidity=args.relative_humidity,
                recorded_by=args.recorded_by,
                notes=args.notes,
            )
        )
    if command == "readings":
        return listing_payload(monitoring.readings_for_chamber(store, args.chamber_id))
    if command == "alerts":
        alerts = monitoring.unacknowledged_alerts(store, severity=args.severity)
        return alerts, 1 if alerts else 0
    if command == "acknowledge":
        return record_result(
            monitoring.acknowledge_alert(
                store,
                args.reading_id,
                acknowledged_date=args.acknowledged_date,
                acknowledged_by=args.acknowledged_by,
                action_taken=args.action_taken,
            )
        )
    if command == "health":
        return monitoring.chamber_health(store, args.chamber_id, days=args.days), 0
    if command == "streaks":
        return monitoring.excursion_streaks(store, args.chamber_id), 0
    stale = monitoring.stale_chambers(store, interval_days=args.interval_days)
    return stale, 1 if stale else 0
