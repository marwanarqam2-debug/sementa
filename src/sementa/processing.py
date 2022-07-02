"""Seed processing batches: cleaning, drying, sorting, treatment, packaging.

Processing is where intake seed becomes storable seed. Each batch
records what went in, what came out, and the moisture/purity change
the step achieved, so yield loss and drying quality are measured
rather than assumed. Completion rules are step-aware: drying must
report final moisture, cleaning and sorting must report output and
purity, and no step may output more seed than it took in.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister


class ProcessingBatch(TimestampedRecord):
    code: str
    accession_id: int
    lot_id: int | None
    step: str
    status: str
    planned_date: datetime.date
    started_date: datetime.date | None
    completed_date: datetime.date | None
    input_seeds: int
    output_seeds: int | None
    moisture_before: float | None
    moisture_after: float | None
    purity_before: float | None
    purity_after: float | None
    equipment: str
    operator: str
    failure_reason: str
    notes: str

    DERIVED = ("yield_percent", "moisture_change", "purity_gain", "meets_drying_target")

    @property
    def yield_percent(self) -> float | None:
        if self.output_seeds is None:
            return None
        return round(100.0 * self.output_seeds / self.input_seeds, 2)

    @property
    def moisture_change(self) -> float | None:
        if self.moisture_before is None or self.moisture_after is None:
            return None
        return round(self.moisture_after - self.moisture_before, 2)

    @property
    def purity_gain(self) -> float | None:
        if self.purity_before is None or self.purity_after is None:
            return None
        return round(self.purity_after - self.purity_before, 2)

    @property
    def meets_drying_target(self) -> bool | None:
        if self.step != "drying" or self.moisture_after is None:
            return None
        return self.moisture_after <= declarations.DRYING_TARGET_MOISTURE


def plan_batch(
    store: Store,
    *,
    code: str,
    accession_id: int,
    step: str,
    planned_date: str,
    input_seeds: int,
    lot_id: int | None = None,
    moisture_before: float | None = None,
    purity_before: float | None = None,
    equipment: str = "",
    operator: str = "",
    notes: str = "",
) -> ProcessingBatch:
    """Plan a processing batch against an accession (and optional lot)."""
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(f"accession {accession.number} is deaccessioned")
    if lot_id is not None:
        lot = get_lot(store, lot_id)
        if lot.accession_id != accession_id:
            raise ValidationError(f"lot {lot.code} does not belong to accession {accession.number}")
    values = {
        **validation.field_values(
            "step@PROCESSING_STEPS planned_date:date input_seeds:int1"
            " moisture_before:opt-num0..100 purity_before:opt-num0..100"
            " equipment:opt120 operator:opt120 notes:opt",
            step=step,
            planned_date=planned_date,
            input_seeds=input_seeds,
            moisture_before=moisture_before,
            purity_before=purity_before,
            equipment=equipment,
            operator=operator,
            notes=notes,
        ),
        "accession_id": accession_id,
        "lot_id": lot_id,
        "status": "planned",
        "started_date": None,
        "completed_date": None,
        "output_seeds": None,
        "moisture_after": None,
        "purity_after": None,
        "failure_reason": "",
    }
    with store.transaction():
        batch_id = store.create_coded_record(
            "processing_batches",
            code,
            values,
            "processing batch",
            "processing.plan",
            "processing_batch",
        )
    return get_batch(store, batch_id)


get_batch = make_getter("processing_batches", "processing batch", ProcessingBatch)

list_batches = make_lister(
    "processing_batches",
    ProcessingBatch,
    "planned_date, code, id",
    {
        "status": declarations.PROCESSING_STATUSES,
        "step": declarations.PROCESSING_STEPS,
        "accession_id": "int",
        "operator": None,
    },
)


def _transition(
    store: Store,
    batch_id: int,
    target: str,
    *,
    action: str,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> ProcessingBatch:
    batch = get_batch(store, batch_id)
    store.transition_record(
        "processing_batches",
        batch,
        target,
        declarations.PROCESSING_TRANSITIONS,
        label="processing batch",
        action=action,
        entity="processing_batch",
        detail=detail,
        extra=extra,
    )
    return get_batch(store, batch_id)


def start_batch(
    store: Store,
    batch_id: int,
    *,
    started_date: str | None = None,
    today: datetime.date | None = None,
) -> ProcessingBatch:
    started = (
        validation.parse_date("started_date", started_date)
        if started_date
        else validation.resolve_today(today)
    )
    return _transition(
        store,
        batch_id,
        "in_progress",
        action="processing.start",
        extra={"started_date": started.isoformat()},
    )


def complete_batch(
    store: Store,
    batch_id: int,
    *,
    output_seeds: int | None = None,
    moisture_after: float | None = None,
    purity_after: float | None = None,
    completed_date: str | None = None,
    today: datetime.date | None = None,
) -> ProcessingBatch:
    """Complete a batch, enforcing the step's measurement rules."""
    batch = get_batch(store, batch_id)
    measured = validation.field_values(
        "output_seeds:opt-int0 moisture_after:opt-num0..100 purity_after:opt-num0..100",
        output_seeds=output_seeds,
        moisture_after=moisture_after,
        purity_after=purity_after,
    )
    if output_seeds is not None and output_seeds > batch.input_seeds:
        raise ValidationError(
            f"output_seeds {output_seeds} exceeds input_seeds {batch.input_seeds}"
        )
    if batch.step == "drying":
        if moisture_after is None:
            raise ValidationError("drying completion requires moisture_after")
        if batch.moisture_before is not None and moisture_after >= batch.moisture_before:
            raise RuleRefusedError(
                f"drying batch {batch.code} did not reduce moisture"
                f" ({batch.moisture_before}% -> {moisture_after}%)"
            )
    if batch.step in ("cleaning", "sorting"):
        if output_seeds is None:
            raise ValidationError(f"{batch.step} completion requires output_seeds")
        if purity_after is None:
            raise ValidationError(f"{batch.step} completion requires purity_after")
        if batch.purity_before is not None and purity_after < batch.purity_before:
            raise RuleRefusedError(
                f"{batch.step} batch {batch.code} reduced purity"
                f" ({batch.purity_before}% -> {purity_after}%)"
            )
    completed = (
        validation.parse_date("completed_date", completed_date)
        if completed_date
        else validation.resolve_today(today)
    )
    if batch.started_date is not None and completed < batch.started_date:
        raise ValidationError("completed_date is before started_date")
    return _transition(
        store,
        batch_id,
        "completed",
        action="processing.complete",
        detail=f"yield {output_seeds}/{batch.input_seeds}" if output_seeds is not None else "",
        extra={**measured, "completed_date": completed.isoformat()},
    )


def fail_batch(
    store: Store,
    batch_id: int,
    *,
    reason: str,
    today: datetime.date | None = None,
) -> ProcessingBatch:
    """Fail a planned or in-progress batch with a recorded reason."""
    batch = get_batch(store, batch_id)
    extra: dict[str, object] = {"failure_reason": validation.require_reason(reason)}
    if batch.started_date is None:
        extra["started_date"] = validation.resolve_today(today).isoformat()
    return _transition(
        store, batch_id, "failed", action="processing.fail", detail=reason, extra=extra
    )


def processing_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Planned and in-progress batches, oldest planned first, with lateness."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT batch.id AS batch_id, batch.code AS code, batch.step AS step,"
        " batch.status AS status, batch.planned_date AS planned_date,"
        " acc.number AS accession_number, batch.input_seeds AS input_seeds,"
        " batch.operator AS operator"
        " FROM processing_batches AS batch"
        " JOIN accessions AS acc ON acc.id = batch.accession_id"
        " WHERE batch.status IN ('planned','in_progress')"
        " ORDER BY batch.planned_date, batch.code"
    )
    for row in rows:
        planned = datetime.date.fromisoformat(str(row["planned_date"]))
        row["days_waiting"] = max(0, (as_of - planned).days)
        row["overdue"] = planned < as_of
    return rows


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
