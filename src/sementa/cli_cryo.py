"""CLI handlers for cryopreservation units and their events."""

from sementa import cli_support as cli
from sementa import cryo, cryo_reports

_CRYO_COMMANDS = (
    (
        "store",
        "place material into a cryotank",
        "--code! --accession-id!:int --material-type!@CRYO_MATERIAL_TYPES"
        " --protocol! --vessel! --position= --stored-date! --vials!:int"
        " --propagules-per-vial:int --check-interval-years=5:float ...notes",
    ),
    (
        "list",
        "list cryo units",
        "--accession-id:int --material-type@CRYO_MATERIAL_TYPES"
        " --status@CRYO_UNIT_STATUSES ...page",
    ),
    ("show", "one unit with its event history", "unit_id:int"),
    (
        "event",
        "record a thaw, check, inventory, or transfer",
        "unit_id:int --kind!@CRYO_EVENT_KINDS --event-date! --vials-used=0:int"
        " --counted-vials:int --viability-percent:float --performed-by= ...notes",
    ),
    ("close", "discard or report a unit lost", "unit_id:int status@discarded|lost ...reason"),
    ("candidates", "recalcitrant accessions without cryo (exit 1 if any)"),
    ("due", "viability checks due soon (exit 1 if any)", "--within-days=180:int"),
    ("vessels", "stored contents per vessel"),
    ("dashboard", "cryo collection health (exit 1 if attention)"),
)

_CRYO_HANDLERS: dict[str, cli.Handler] = {
    "store": cli.record(
        cryo.store_unit,
        "code accession_id material_type protocol vessel position stored_date vials"
        " propagules_per_vial check_interval_years notes",
    ),
    "list": cli.listing(cryo.list_units, "accession_id material_type status limit offset"),
    "show": cli.answer(cryo.unit_summary, by="unit_id"),
    "event": cli.answer(
        cryo.record_event,
        "kind event_date vials_used counted_vials viability_percent performed_by notes",
        by="unit_id",
    ),
    "close": cli.record(cryo.close_unit, "reason", by="unit_id", pos="status"),
    "candidates": cli.flagged_answer(cryo_reports.cryo_candidates),
    "due": cli.flagged_answer(cryo_reports.checks_due, "within_days"),
    "vessels": cli.answer(cryo_reports.vessel_contents),
    "dashboard": cli.dashboard(cryo_reports.cryo_dashboard),
}

GROUP = cli.Group(
    "cryo", "cryopreservation and in-vitro collections", _CRYO_COMMANDS, _CRYO_HANDLERS
)
