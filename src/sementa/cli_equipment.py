"""CLI handlers for equipment and calibration: spec, dispatch, format.

Calibration-due and dashboard exit 1 while equipment is overdue or
never calibrated, so trusted measurements cannot quietly expire.
"""

import argparse

from sementa import cli_support as cli
from sementa import equipment
from sementa.store import Store

_COMMANDS = (
    (
        "register",
        "register an equipment item",
        "--code! --name! --kind!@EQUIPMENT_KINDS --location= --chamber-id:int"
        " --acquired-date --calibration-interval-days=365:int ...notes",
    ),
    (
        "list",
        "list equipment",
        "--status@EQUIPMENT_STATUSES --kind@EQUIPMENT_KINDS --chamber-id:int ...page",
    ),
    ("show", "show one equipment item", "equipment_id:int"),
    ("status", "set equipment status", "equipment_id:int --status!@EQUIPMENT_STATUSES ...reason"),
    (
        "calibrate",
        "record a calibration",
        "equipment_id:int --calibrated-date! --result=pass@CALIBRATION_RESULTS"
        " --performed-by= --certificate-reference= ...notes",
    ),
    ("calibrations", "calibration history for one item", "equipment_id:int ...page"),
    ("calibration-status", "one item's calibration clock", "equipment_id:int"),
    ("due", "equipment due or overdue for calibration (exit 1 if overdue)", "--within-days=90:int"),
    ("dashboard", "equipment health (exit 1 if attention)"),
    ("history", "audit trail and calibrations for one item", "equipment_id:int"),
    ("processing-match", "processing equipment names vs registry"),
    ("sensors", "chamber sensor coverage and calibration state"),
    ("forecast", "calibration workload by due month", "--months=12:int"),
)


def _due(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    rows = equipment.calibration_due(store, within_days=args.within_days)
    return cli.flagged(rows, when=any(row["state"] != "due_soon" for row in rows))


def _dashboard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = equipment.equipment_dashboard(store)
    return cli.flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, cli.Handler] = {
    "register": cli.record(
        equipment.register_equipment,
        "code name kind location chamber_id acquired_date" " calibration_interval_days notes",
    ),
    "list": cli.listing(equipment.list_equipment, "status kind chamber_id limit offset"),
    "show": cli.record(equipment.get_equipment, by="equipment_id"),
    "status": cli.record(equipment.set_equipment_status, "status reason", by="equipment_id"),
    "calibrate": cli.record(
        equipment.record_calibration,
        "calibrated_date result performed_by certificate_reference notes",
        by="equipment_id",
    ),
    "calibrations": cli.listing(equipment.list_calibrations, "limit offset", by="equipment_id"),
    "calibration-status": cli.answer(equipment.calibration_status, by="equipment_id"),
    "due": _due,
    "dashboard": _dashboard,
    "history": cli.answer(equipment.equipment_history, by="equipment_id"),
    "processing-match": cli.answer(equipment.processing_equipment_match),
    "sensors": cli.answer(equipment.chamber_sensor_coverage),
    "forecast": cli.answer(equipment.calibration_forecast, "months"),
}

GROUP = cli.Group("equipment", "equipment registry and calibration", _COMMANDS, _HANDLERS)
