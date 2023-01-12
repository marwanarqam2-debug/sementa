"""CLI handlers for seed processing batches: spec, dispatch, format.

Queue and dashboard exit 1 while batches are overdue or base-stored
lots lack a target-meeting drying record, so a weekly operations
check can gate on processing slipping without parsing payloads.
The analytics commands (yields, families, moisture-trend,
throughput, durations, equipment, matrix, failures) are read-only
reports over completed batches; timeline and next-step answer the
per-accession intake question. Search is free text over code,
equipment, operator, notes, and accession number.
"""

import argparse

from sementa import cli_support as cli
from sementa import processing, processing_reports
from sementa.store import Store

_PROCESSING_COMMANDS = (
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
    ("next-step", "recommended next processing step", "accession_id:int"),
    ("families", "completed processing by taxon family"),
    ("moisture-trend", "monthly drying moisture averages", "--months=12:int"),
    ("failures", "failed batches by step with reasons"),
    ("equipment", "batches and seed per equipment item"),
    ("matrix", "accessions by furthest completed step"),
    ("replan", "plan a replacement for a failed batch", "batch_id:int --code! --planned-date!"),
    ("search", "free-text batch search", "--text! ...page"),
    ("overdue-by-operator", "overdue batches grouped by operator"),
    ("scores", "per-accession processing completeness", "...limit"),
)


def _queue(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    rows = processing.processing_queue(store)
    return cli.flagged(rows, when=any(row["overdue"] for row in rows))


_PROCESSING_HANDLERS: dict[str, cli.Handler] = {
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
    "yields": cli.answer(processing_reports.step_yields),
    "moisture-risks": cli.flagged_answer(processing_reports.moisture_risks),
    "dashboard": cli.dashboard(processing_reports.processing_dashboard),
    "history": cli.answer(processing_reports.batch_history, by="batch_id"),
    "timeline": cli.answer(processing_reports.accession_timeline, by="accession_id"),
    "throughput": cli.answer(processing_reports.operator_throughput),
    "durations": cli.answer(processing_reports.step_durations),
    "next-step": cli.answer(processing_reports.next_step, by="accession_id"),
    "families": cli.answer(processing_reports.family_processing),
    "moisture-trend": cli.answer(processing_reports.moisture_trend, "months"),
    "failures": cli.answer(processing_reports.failure_summary),
    "equipment": cli.answer(processing_reports.equipment_utilization),
    "matrix": cli.answer(processing_reports.step_matrix),
    "replan": cli.record(processing.replan_failed, "code planned_date", by="batch_id"),
    "search": cli.answer(processing.search_batches, "text limit offset"),
    "overdue-by-operator": cli.answer(processing.overdue_by_operator),
    "scores": cli.answer(processing.processing_scores, "limit"),
}

GROUP = cli.Group(
    "processing", "seed processing batches", _PROCESSING_COMMANDS, _PROCESSING_HANDLERS
)
