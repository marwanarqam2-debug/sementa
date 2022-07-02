"""CLI handlers for seed processing batches: spec, dispatch, format.

Queue and dashboard exit 1 while batches are overdue or base-stored
lots lack a target-meeting drying record.
"""

import argparse

from sementa import cli_support as cli
from sementa import processing
from sementa.store import Store

_COMMANDS = (
    (
        "plan",
        "plan a processing batch",
        "--code! --accession-id!:int --step!@PROCESSING_STEPS --planned-date!"
        " --input-seeds!:int --lot-id:int --moisture-before:float --purity-before:float"
        " --equipment= --operator= ...notes",
    ),
    (
        "list",
        "list processing batches",
        "--status@PROCESSING_STATUSES --step@PROCESSING_STEPS --accession-id:int"
        " --operator ...page",
    ),
    ("show", "show one batch", "batch_id:int"),
    ("start", "start a batch", "batch_id:int --started-date"),
    (
        "complete",
        "complete a batch with measurements",
        "batch_id:int --output-seeds:int --moisture-after:float --purity-after:float"
        " --completed-date",
    ),
    ("fail", "fail a batch with reason", "batch_id:int --reason!"),
    ("queue", "planned and in-progress batches (exit 1 if overdue)"),
    ("yields", "completed yield and quality change by step"),
    ("moisture-risks", "base-stored lots without target drying (exit 1 if any)"),
    ("dashboard", "processing health (exit 1 if attention)"),
    ("history", "audit trail for one batch", "batch_id:int"),
    ("timeline", "processing timeline for one accession", "accession_id:int"),
    ("throughput", "completed batches and seed per operator"),
    ("durations", "planned-to-completed days by step"),
)


def _queue(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    rows = processing.processing_queue(store)
    return cli.flagged(rows, when=any(row["overdue"] for row in rows))


def _dashboard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = processing.processing_dashboard(store)
    return cli.flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        processing.plan_batch,
        "code accession_id step planned_date input_seeds lot_id"
        " moisture_before purity_before equipment operator notes",
    ),
    "list": cli.listing(processing.list_batches, "status step accession_id operator limit offset"),
    "show": cli.record(processing.get_batch, by="batch_id"),
    "start": cli.record(processing.start_batch, "started_date", by="batch_id"),
    "complete": cli.record(
        processing.complete_batch,
        "output_seeds moisture_after purity_after completed_date",
        by="batch_id",
    ),
    "fail": cli.record(processing.fail_batch, "reason", by="batch_id"),
    "queue": _queue,
    "yields": cli.answer(processing.step_yields),
    "moisture-risks": cli.flagged_answer(processing.moisture_risks),
    "dashboard": _dashboard,
    "history": cli.answer(processing.batch_history, by="batch_id"),
    "timeline": cli.answer(processing.accession_timeline, by="accession_id"),
    "throughput": cli.answer(processing.operator_throughput),
    "durations": cli.answer(processing.step_durations),
}

GROUP = cli.Group("processing", "seed processing batches", _COMMANDS, _HANDLERS)
