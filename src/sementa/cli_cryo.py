"""CLI handlers for cryopreservation units and their events."""

from sementa import cli_support as cli
from sementa import cryo, cryo_economics, cryo_reports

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
    (
        "economics",
        "cryo economics overview: thermal budget and money legs",
        "--overview-cents-per-vial-year:int"
        " --overview-preparation-cents-per-initial-vial:int"
        " --overview-viability-cents-per-check:int"
        " --overview-thaw-cents-per-vial:int"
        " --overview-audit-cents-per-inventory:int"
        " --overview-replacement-cents-per-stranded-vial:int",
    ),
    (
        "vessel-ledger",
        "thermal vial-years and intake per vessel",
        "--vessel-cents-per-vial-year:int --vessel-intake-cents-per-unit:int",
    ),
    (
        "material-preparation",
        "preparation cost per material, initial vials and propagules",
        "--preparation-cents-per-initial-vial:int" " --preparation-cents-per-propagule:int",
    ),
    (
        "viability-cost",
        "viability checks sunk and overdue per material",
        "--viability-cents-per-check:int --viability-cents-per-vial-consumed:int",
    ),
    (
        "thaw-withdrawals",
        "thaw events and vials withdrawn per accession",
        "--thaw-cents-per-event:int --thaw-cents-per-vial:int",
    ),
    (
        "audit-transfers",
        "inventories, variance, and transfers per performer",
        "--audit-cents-per-inventory:int --audit-cents-per-transfer:int",
    ),
    (
        "closure-writeoffs",
        "thawed, discarded, and lost units priced to replace",
        "--closure-replacement-cents-per-stranded-vial:int"
        " --closure-handling-cents-per-unit:int",
    ),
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
    "economics": cli.answer(cryo_economics.economics_overview),
    "vessel-ledger": cli.answer(cryo_economics.vessel_thermal_ledger),
    "material-preparation": cli.answer(cryo_economics.material_preparation_cost),
    "viability-cost": cli.answer(cryo_economics.viability_check_cost),
    "thaw-withdrawals": cli.answer(cryo_economics.thaw_withdrawal_cost),
    "audit-transfers": cli.answer(cryo_economics.audit_transfer_cost),
    "closure-writeoffs": cli.answer(cryo_economics.closure_writeoff_cost),
}

GROUP = cli.Group(
    "cryo", "cryopreservation and in-vitro collections", _CRYO_COMMANDS, _CRYO_HANDLERS
)
