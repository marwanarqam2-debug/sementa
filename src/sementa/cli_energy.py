"""CLI handlers for vault power resilience.

The group is "energy" because that is what the vault team calls
the plant room, and command names follow the resilience work --
source-add, fuel-deliver, test-record, outage-open, outage-close
-- so typing a step reminds the user of its gates: a test needs
load, duration, and result; an outage closes only with cause and
restored time; fuel cannot overfill or go negative. Reports that
demand action exit nonzero: open outages, fuel low, overdue
tests, due batteries, and an unhealthy dashboard fail loudly in
cron while there is still time to book the delivery or the load
bank. Guidance commands answer without any source on record,
keeping training material available on a fresh checkout. Preview
commands sit beside the gated operations they rehearse, so
whoever finds fuel-deliver also finds preview-fuel-delivery.
"""

from sementa import cli_support as cli
from sementa import energy, energy_analysis, energy_depth, energy_economics, energy_reports

_ENERGY_COMMANDS = (
    (
        "source-add",
        "register a power source, kind gates checked",
        "--code! --name! --kind!@ENERGY_SOURCE_KINDS"
        " --served-zone!@ENERGY_SERVED_ZONES --location="
        " --rated-capacity-kw!:float --fuel-type=none@ENERGY_FUEL_TYPES"
        " --fuel-capacity-litres=0:float --fuel-level-litres=0:float"
        " --fuel-low-litres=0:float --battery-installed-date"
        " --battery-due-date --last-test-date --last-test-result= ...notes",
    ),
    (
        "source-list",
        "list energy sources",
        "--status@ENERGY_SOURCE_STATUSES --kind@ENERGY_SOURCE_KINDS"
        " --served-zone@ENERGY_SERVED_ZONES --fuel-type@ENERGY_FUEL_TYPES ...page",
    ),
    ("source-show", "one energy source by id", "source_id:int"),
    ("source-maintenance", "hold plant out of the plan, reasoned", "source_id:int --reason!"),
    ("source-return", "return maintained plant to service", "source_id:int --reason!"),
    ("source-retire", "retire plant terminally, reasoned", "source_id:int --reason!"),
    (
        "fuel-deliver",
        "book fuel into a generator tank, headroom checked",
        "--code! --source-id!:int --quantity-litres!:float"
        " --event-date --supplier-reference= ...notes",
    ),
    (
        "fuel-use",
        "record fuel burned, stock never negative",
        "--code! --source-id!:int --quantity-litres!:float --event-date ...notes",
    ),
    (
        "test-record",
        "record a generator test: load, duration, result",
        "--code! --source-id!:int --load-kw!:float"
        " --duration-minutes!:int --result!@ENERGY_TEST_RESULTS"
        " --event-date ...notes",
    ),
    (
        "outage-open",
        "open an outage when power is lost",
        "--code! --source-id!:int --event-date --event-time! ...notes",
    ),
    (
        "outage-close",
        "close an outage with cause and restored time",
        "event_id:int --cause=@ENERGY_OUTAGE_CAUSES" " --restored-date --restored-time= ...notes",
    ),
    (
        "load-record",
        "snapshot demand against rated capacity",
        "--code! --source-id!:int --load-kw!:float" " --event-date --event-time= ...notes",
    ),
    (
        "battery-replace",
        "replace a UPS battery and reset its clock",
        "--code! --source-id!:int --event-date --battery-due-date"
        " --supplier-reference= ...notes",
    ),
    (
        "event-list",
        "list energy events, newest first",
        "--status@ENERGY_EVENT_STATUSES --kind@ENERGY_EVENT_KINDS" " --source-id:int ...page",
    ),
    ("event-show", "one energy event by id", "event_id:int"),
    ("outage-queue", "open outages, oldest first (exit 1 if any)"),
    ("fuel-low", "generators at or below fuel low level (exit 1 if any)"),
    (
        "test-overdue",
        "generator tests overdue or due soon (exit 1 if any)",
        "--within-days=7:int",
    ),
    (
        "battery-due",
        "UPS batteries due inside the window (exit 1 if any)",
        "--within-days=90:int",
    ),
    ("inventory", "kind-by-zone grid of live sources and capacity"),
    ("fuel-summary", "delivered, burned, and level per generator"),
    ("load-summary", "latest load reading per live source, hottest first"),
    ("source-summary", "one source whole: clocks and events", "source_id:int"),
    ("dashboard", "vault power health (exit 1 if attention)"),
    ("briefing", "vault power as the manager reads it"),
    ("source-briefing", "one source's standing and reading", "source_id:int"),
    ("checklist", "ordered steps for one resilience phase", "phase"),
    ("glossary", "energy terms in teaching order"),
    ("faq", "questions vault staff ask first"),
    ("quality", "housekeeping grade for one source", "source_id:int"),
    ("portfolio-quality", "every live source graded, worst first"),
    (
        "preview-fuel-delivery",
        "whether a delivery would land, writing nothing",
        "source_id:int --quantity-litres!:float",
    ),
    (
        "preview-fuel-use",
        "whether a fuel draw would land, writing nothing",
        "source_id:int --quantity-litres!:float",
    ),
    (
        "preview-outage-close",
        "whether an outage closure would land, gate checked",
        "event_id:int --cause=@ENERGY_OUTAGE_CAUSES" " --restored-date --restored-time=",
    ),
    ("methods", "energy definitions and thresholds"),
    ("horizon", "test and battery clocks by due month"),
    ("trend", "outages by event year"),
    ("causes", "closed outages ranked by cause"),
    ("zones", "live capacity by served zone, thinnest first"),
    ("fuel-balance", "delivered against burned fuel by year"),
    ("economics", "energy economics overview"),
)

_ENERGY_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(energy_economics.power_economics_summary),
    "source-add": cli.record(energy.register_source),
    "source-list": cli.listing(energy.list_sources),
    "source-show": cli.record(energy.get_source, by="source_id"),
    "source-maintenance": cli.record(energy.take_into_maintenance, by="source_id"),
    "source-return": cli.record(energy.return_to_service, by="source_id"),
    "source-retire": cli.record(energy.retire_source, by="source_id"),
    "fuel-deliver": cli.record(energy.record_fuel_delivery),
    "fuel-use": cli.record(energy.record_fuel_use),
    "test-record": cli.record(energy.record_generator_test),
    "outage-open": cli.record(energy.open_outage),
    "outage-close": cli.record(energy.close_outage, by="event_id"),
    "load-record": cli.record(energy.record_load_reading),
    "battery-replace": cli.record(energy.record_battery_replacement),
    "event-list": cli.listing(energy.list_events),
    "event-show": cli.record(energy.get_event, by="event_id"),
    "outage-queue": cli.flagged_answer(energy_reports.outage_queue),
    "fuel-low": cli.flagged_answer(energy_reports.fuel_low_sources),
    "test-overdue": cli.flagged_answer(energy_reports.test_overdue_queue),
    "battery-due": cli.flagged_answer(energy_reports.battery_due_queue),
    "inventory": cli.answer(energy_reports.resilience_inventory),
    "fuel-summary": cli.answer(energy_reports.fuel_summary),
    "load-summary": cli.answer(energy_reports.latest_load_readings),
    "source-summary": cli.answer(energy_reports.source_summary, by="source_id"),
    "dashboard": cli.dashboard(energy_reports.energy_dashboard),
    "briefing": cli.answer(energy_depth.briefing),
    "source-briefing": cli.answer(energy_depth.source_briefing, by="source_id"),
    "checklist": cli.answer(energy_depth.checklist),
    "glossary": cli.answer(energy_depth.glossary),
    "faq": cli.answer(energy_depth.frequently_asked),
    "quality": cli.answer(energy_depth.source_quality, by="source_id"),
    "portfolio-quality": cli.answer(energy_depth.portfolio_quality),
    "preview-fuel-delivery": cli.answer(energy_depth.fuel_delivery_preview, by="source_id"),
    "preview-fuel-use": cli.answer(energy_depth.fuel_use_preview, by="source_id"),
    "preview-outage-close": cli.answer(energy_depth.outage_close_preview, by="event_id"),
    "methods": cli.answer(energy_depth.method_notes),
    "horizon": cli.answer(energy_analysis.clock_horizon),
    "trend": cli.answer(energy_analysis.outage_trend),
    "causes": cli.answer(energy_analysis.cause_risk),
    "zones": cli.answer(energy_analysis.zone_resilience),
    "fuel-balance": cli.answer(energy_analysis.fuel_balance),
}

GROUP = cli.Group(
    "energy",
    "vault power resilience: sources, fuel, tests, outages",
    _ENERGY_COMMANDS,
    _ENERGY_HANDLERS,
)
