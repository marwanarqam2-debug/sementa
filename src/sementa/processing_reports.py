"""Processing analytics: read-only reports over recorded batches.

Split from processing.py at the lifecycle/reporting seam: batches are
planned, started, completed, and failed there; everything here only
reads. Analytics aggregate completed batches only, so a planned or
failed batch never flatters yield, moisture, or throughput figures.
The dashboard composes the live queue with moisture risks so one
command answers whether intake processing is slipping.
"""

import datetime
import typing

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.processing import get_batch, list_batches, processing_queue
from sementa.store import Store


def step_yields(store: Store) -> list[dict[str, object]]:
    """Completed-batch yield and quality change aggregated by step."""
    return store.query_dicts(
        "SELECT step, COUNT(*) AS batches,"
        " SUM(input_seeds) AS input_seeds, SUM(output_seeds) AS output_seeds,"
        " ROUND(100.0 * SUM(output_seeds) / SUM(input_seeds), 2) AS yield_percent,"
        " ROUND(AVG(moisture_after - moisture_before), 2) AS avg_moisture_change,"
        " ROUND(AVG(purity_after - purity_before), 2) AS avg_purity_gain"
        " FROM processing_batches WHERE status = 'completed'"
        " GROUP BY step ORDER BY step"
    )


def moisture_risks(store: Store) -> list[dict[str, object]]:
    """Lots in base storage whose accession lacks a target-meeting drying.

    Base chambers assume dry seed; an accession stored there without
    a completed drying batch at or under the moisture target is a
    longevity risk worth surfacing, not a hard refusal, because
    historical lots predate processing records.
    """
    return store.query_dicts(
        "SELECT lot.id AS lot_id, lot.code AS lot_code, acc.number AS accession_number,"
        " ch.code AS chamber_code"
        " FROM seed_lots AS lot"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " JOIN chambers AS ch ON ch.id = lot.chamber_id"
        " WHERE ch.chamber_type = 'base' AND lot.status IN ('available','reserved')"
        " AND NOT EXISTS (SELECT 1 FROM processing_batches AS batch"
        "   WHERE batch.accession_id = acc.id AND batch.step = 'drying'"
        "   AND batch.status = 'completed' AND batch.moisture_after <= ?)"
        " ORDER BY acc.number, lot.code",
        (declarations.DRYING_TARGET_MOISTURE,),
    )


def processing_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    queue = processing_queue(store, today=today)
    overdue = [row for row in queue if row["overdue"]]
    risks = moisture_risks(store)
    by_status = store.grouped_counts("processing_batches", "status")
    attention = validation.attention_lines(
        (len(overdue), "{n} processing batch(es) overdue"),
        (len(risks), "{n} base-stored lot(s) without target drying"),
    )
    return {
        "as_of": validation.resolve_today(today).isoformat(),
        "by_status": by_status,
        "queue": queue,
        "overdue_count": len(overdue),
        "moisture_risks": risks,
        "step_yields": step_yields(store),
        "attention": attention,
        "healthy": not attention,
    }


def batch_history(store: Store, batch_id: int) -> list[dict[str, object]]:
    """Audit trail for one batch, oldest first."""
    batch = get_batch(store, batch_id)
    return store.query_dicts(
        "SELECT actor, action, detail, created_at FROM audit_log"
        " WHERE entity = 'processing_batch' AND entity_id = ? ORDER BY id",
        (batch.id,),
    )


def accession_timeline(store: Store, accession_id: int) -> dict[str, object]:
    """Every batch for one accession in planned order, with totals.

    The timeline answers the intake question -- has this accession
    been cleaned and dried, and what did processing cost in seed --
    without joining the queue and yield reports by hand.
    """
    accession = get_accession(store, accession_id)
    batches = list_batches(store, accession_id=accession_id, limit=500)
    completed = [batch for batch in batches if batch.status == "completed"]
    steps_done = sorted({batch.step for batch in completed})
    drying = [batch for batch in completed if batch.step == "drying"]
    return {
        "accession_number": accession.number,
        "batches": [batch.as_dict() for batch in batches],
        "steps_completed": steps_done,
        "steps_missing": [step for step in declarations.PROCESSING_STEPS if step not in steps_done],
        "seed_in": sum(batch.input_seeds for batch in completed),
        "seed_out": sum(batch.output_seeds or 0 for batch in completed),
        "drying_target_met": any(batch.meets_drying_target for batch in drying),
        "latest_moisture": drying[-1].moisture_after if drying else None,
    }


def operator_throughput(store: Store) -> list[dict[str, object]]:
    """Completed batches and seed processed per operator."""
    return store.query_dicts(
        "SELECT operator, COUNT(*) AS batches, SUM(input_seeds) AS seed_in,"
        " SUM(output_seeds) AS seed_out,"
        " ROUND(100.0 * SUM(output_seeds) / SUM(input_seeds), 2) AS yield_percent"
        " FROM processing_batches WHERE status = 'completed' AND operator != ''"
        " GROUP BY operator ORDER BY batches DESC, operator"
    )


def step_durations(store: Store) -> list[dict[str, object]]:
    """Planned-to-completed and started-to-completed days by step."""
    return store.query_dicts(
        "SELECT step, COUNT(*) AS batches,"
        " ROUND(AVG(julianday(completed_date) - julianday(planned_date)), 1)"
        "   AS avg_days_planned_to_done,"
        " ROUND(AVG(julianday(completed_date) - julianday(started_date)), 1)"
        "   AS avg_days_in_process,"
        " MAX(julianday(completed_date) - julianday(planned_date)) AS worst_days_late"
        " FROM processing_batches WHERE status = 'completed'"
        " GROUP BY step ORDER BY step"
    )


def next_step(store: Store, accession_id: int) -> dict[str, object]:
    """Recommended next processing step for an accession.

    Steps run cleaning, drying, sorting, treatment, packaging; the
    recommendation is the first step with no completed batch, unless
    one is already planned or in progress, in which case that batch
    is the answer instead of planning a duplicate.
    """
    timeline = accession_timeline(store, accession_id)
    batches = list_batches(store, accession_id=accession_id, limit=500)
    active = [batch for batch in batches if batch.status in ("planned", "in_progress")]
    if active:
        batch = active[0]
        return {
            "accession_number": timeline["accession_number"],
            "recommendation": "finish_active_batch",
            "step": batch.step,
            "batch_code": batch.code,
            "batch_status": batch.status,
        }
    missing = typing.cast(list[str], timeline["steps_missing"])
    if not missing:
        return {
            "accession_number": timeline["accession_number"],
            "recommendation": "processing_complete",
            "step": None,
            "batch_code": None,
            "batch_status": None,
        }
    return {
        "accession_number": timeline["accession_number"],
        "recommendation": "plan_next_step",
        "step": missing[0],
        "batch_code": None,
        "batch_status": None,
    }


def family_processing(store: Store) -> list[dict[str, object]]:
    """Completed processing aggregated by taxon family.

    Families differ in seed size and drying behaviour; family-level
    yield and moisture change show where the standard protocol is
    losing seed or under-drying.
    """
    return store.query_dicts(
        "SELECT taxon.family AS family, COUNT(*) AS batches,"
        " SUM(batch.input_seeds) AS seed_in, SUM(batch.output_seeds) AS seed_out,"
        " ROUND(100.0 * SUM(batch.output_seeds) / SUM(batch.input_seeds), 2)"
        "   AS yield_percent,"
        " ROUND(AVG(batch.moisture_after), 2) AS avg_final_moisture,"
        " ROUND(AVG(batch.purity_after), 2) AS avg_final_purity"
        " FROM processing_batches AS batch"
        " JOIN accessions AS acc ON acc.id = batch.accession_id"
        " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " WHERE batch.status = 'completed'"
        " GROUP BY taxon.family ORDER BY taxon.family"
    )


def moisture_trend(store: Store, *, months: int = 12) -> list[dict[str, object]]:
    """Monthly final-moisture average for completed drying batches."""
    window = validation.require_int("months", months, minimum=1, maximum=120)
    return store.query_dicts(
        "SELECT strftime('%Y-%m', completed_date) AS month, COUNT(*) AS batches,"
        " ROUND(AVG(moisture_before), 2) AS avg_moisture_before,"
        " ROUND(AVG(moisture_after), 2) AS avg_moisture_after,"
        " SUM(CASE WHEN moisture_after <= ? THEN 1 ELSE 0 END) AS at_target"
        " FROM processing_batches"
        " WHERE status = 'completed' AND step = 'drying'"
        " GROUP BY month ORDER BY month DESC LIMIT ?",
        (declarations.DRYING_TARGET_MOISTURE, window),
    )


def failure_summary(store: Store) -> dict[str, object]:
    """Failed batches by step with their recorded reasons."""
    rows = store.query_dicts(
        "SELECT code, step, failure_reason, planned_date FROM processing_batches"
        " WHERE status = 'failed' ORDER BY planned_date, code"
    )
    return {
        "failed_total": len(rows),
        "by_step": store.grouped_counts("processing_batches", "step", "status = 'failed'"),
        "failures": rows,
    }


def equipment_utilization(store: Store) -> list[dict[str, object]]:
    """Batches and seed processed per named equipment item.

    Equipment is free text until the equipment registry lands; the
    utilization view still shows which dryer or cleaner carries the
    load and which sits idle in the records.
    """
    return store.query_dicts(
        "SELECT equipment, COUNT(*) AS batches,"
        " SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,"
        " SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed,"
        " SUM(input_seeds) AS seed_in"
        " FROM processing_batches WHERE equipment != ''"
        " GROUP BY equipment ORDER BY batches DESC, equipment"
    )


def step_matrix(store: Store) -> dict[str, object]:
    """Accessions by furthest completed processing step.

    The funnel view: how many accessions have completed each step,
    and how many live accessions have no processing record at all.
    """
    rows = store.query_dicts(
        "SELECT step, COUNT(DISTINCT accession_id) AS accessions"
        " FROM processing_batches WHERE status = 'completed' GROUP BY step"
    )
    by_step = {str(row["step"]): int(str(row["accessions"])) for row in rows}
    live = store.count("accessions", "status != 'deaccessioned'")
    processed = store.fetch_one(
        "SELECT COUNT(DISTINCT accession_id) AS n FROM processing_batches"
        " WHERE status = 'completed'"
    )
    return {
        "accessions_by_step": {
            step: by_step.get(step, 0) for step in declarations.PROCESSING_STEPS
        },
        "live_accessions": live,
        "with_completed_processing": int(processed["n"]) if processed is not None else 0,
    }
