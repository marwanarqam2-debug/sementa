"""CLI handlers for regeneration grow-outs: spec, dispatch, format.

Due exits 1 while accessions need a grow-out, so the regeneration
queue can drive a seasonal planning check.
"""

import argparse

from sementa import cli_support as cli
from sementa import regeneration, reports
from sementa.store import Store

_REGENERATION_COMMANDS = (
    (
        "plan",
        "plan a grow-out cycle",
        "--code! --accession-id!:int --source-lot-id!:int --reason!@REGENERATION_REASONS --site!"
        " --isolation-method=none@ISOLATION_METHODS --isolation-distance-m:float"
        " --expected-harvest-date",
    ),
    ("list", "list grow-out cycles", "--status@REGENERATION_STATUSES --accession-id:int ...page"),
    ("show", "show a cycle with its plots", "cycle_id:int"),
    ("sow", "sow seed from the source lot", "cycle_id:int --seeds-sown!:int --sowing-date!"),
    ("establish", "record established plants", "cycle_id:int --plants-established!:int"),
    (
        "add-plot",
        "add a plot to a cycle",
        "cycle_id:int --plot-code! --row-count!:int --plants=0:int",
    ),
    (
        "harvest",
        "harvest into a fresh lot",
        "cycle_id:int --harvested-seeds!:int --new-lot-code! --chamber-id:int --waiver-reason=",
    ),
    ("close", "cancel a plan or fail a cycle", "cycle_id:int status@cancelled|failed --reason!"),
    ("due", "accessions needing regeneration (exit 1 if any)", "--low-stock-threshold=1500:int"),
)


def _harvest(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    cycle = regeneration.harvest_cycle(
        store,
        args.cycle_id,
        **cli.pick(args, "harvested_seeds new_lot_code chamber_id waiver_reason"),
    )
    return regeneration.cycle_summary(store, cycle.id), 0


_REGENERATION_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        regeneration.plan_cycle,
        "code accession_id source_lot_id reason site isolation_method isolation_distance_m "
        "expected_harvest_date",
    ),
    "list": cli.listing(regeneration.list_cycles, "accession_id limit offset", by="status"),
    "show": cli.answer(regeneration.cycle_summary, by="cycle_id"),
    "sow": cli.record(regeneration.sow_cycle, "seeds_sown sowing_date", by="cycle_id"),
    "establish": cli.record(regeneration.record_establishment, "plants_established", by="cycle_id"),
    "add-plot": cli.record(regeneration.add_plot, "plot_code row_count plants", by="cycle_id"),
    "harvest": _harvest,
    "close": cli.record(regeneration.close_cycle, "reason", by="cycle_id", pos="status"),
    "due": cli.flagged_answer(reports.regeneration_candidates, "low_stock_threshold"),
}

GROUP = cli.Group(
    "regeneration", "regeneration grow-outs", _REGENERATION_COMMANDS, _REGENERATION_HANDLERS
)
