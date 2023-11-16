"""Seed processing batches: cleaning, drying, sorting, treatment, packaging.

Processing is where intake seed becomes storable seed. Each batch
records what went in, what came out, and the moisture/purity change
the step achieved, so yield loss and drying quality are measured
rather than assumed. Completion rules are step-aware: drying must
report final moisture, cleaning and sorting must report output and
purity, and no step may output more seed than it took in.

The step order cleaning, drying, sorting, treatment, packaging is
the recommended intake sequence, not a hard gate: historical
accessions arrive with partial records, so the timeline reports
steps missing and next_step recommends rather than refuses. The
one hard storage rule is advisory too -- base-stored lots without a
completed drying at or under the moisture target surface as
moisture risks, because refusing to record existing lots would
hide exactly the longevity problem the report exists to show.

Read-only analytics over these batches live in
processing_reports.py. Failed batches keep their reason and can be
replanned as a traced replacement; the failure record is never
edited into a success.

Equipment and operator are recorded as names for now; the
equipment registry and calibration work will replace the free-text
equipment field with a reference, and operator throughput already
shows whose batches complete and whose slip. Until then the
utilization report groups by the recorded name exactly as written,
so inconsistent spellings stay visible instead of being silently
merged into a canonical item nobody verified.
"""

import datetime

from sementa import competency, declarations, validation
from sementa.accessions import require_live_accession
from sementa.equipment import require_usable_equipment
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
    accession = require_live_accession(store, accession_id, "and cannot be processed")
    require_usable_equipment(store, equipment)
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
    competency.require_for_operation(store, "complete_processing_batch")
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
    store: Store, batch_id: int, *, reason: str, today: datetime.date | None = None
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
        " acc.number AS accession_number, acc.id AS accession_id,"
        " batch.input_seeds AS input_seeds,"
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


def replan_failed(store: Store, batch_id: int, *, code: str, planned_date: str) -> ProcessingBatch:
    """Plan a replacement batch for a failed one, same step and input.

    The failed batch stays as evidence; the replacement carries a
    note naming it so the pair can be traced in either direction.
    """
    failed = get_batch(store, batch_id)
    if failed.status != "failed":
        raise RuleRefusedError(
            f"batch {failed.code} is {failed.status}; only failed batches replan"
        )
    return plan_batch(
        store,
        code=code,
        accession_id=failed.accession_id,
        lot_id=failed.lot_id,
        step=failed.step,
        planned_date=planned_date,
        input_seeds=failed.input_seeds,
        moisture_before=failed.moisture_before,
        purity_before=failed.purity_before,
        equipment=failed.equipment,
        operator=failed.operator,
        notes=f"replans failed batch {failed.code}: {failed.failure_reason}",
    )


def search_batches(
    store: Store, *, text: str, limit: int = 100, offset: int = 0
) -> list[dict[str, object]]:
    """Free-text batch search over code, equipment, operator, notes."""
    pattern = validation.like_pattern("text", text, max_length=120)
    limit, offset = validation.require_pagination(limit, offset)
    return store.query_dicts(
        "SELECT batch.id AS batch_id, batch.code AS code, batch.step AS step,"
        " batch.status AS status, acc.number AS accession_number,"
        " batch.equipment AS equipment, batch.operator AS operator,"
        " batch.planned_date AS planned_date"
        " FROM processing_batches AS batch"
        " JOIN accessions AS acc ON acc.id = batch.accession_id"
        " WHERE batch.code LIKE ? ESCAPE '\\' OR batch.equipment LIKE ? ESCAPE '\\'"
        " OR batch.operator LIKE ? ESCAPE '\\' OR batch.notes LIKE ? ESCAPE '\\'"
        " OR acc.number LIKE ? ESCAPE '\\'"
        " ORDER BY batch.planned_date DESC, batch.code LIMIT ? OFFSET ?",
        (pattern, pattern, pattern, pattern, pattern, limit, offset),
    )


def overdue_by_operator(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Overdue planned/in-progress batches grouped by operator."""
    as_of = validation.resolve_today(today)
    return store.query_dicts(
        "SELECT operator, COUNT(*) AS overdue_batches,"
        " MIN(planned_date) AS oldest_planned_date,"
        " CAST(julianday(?) - julianday(MIN(planned_date)) AS INTEGER)"
        "   AS max_days_waiting"
        " FROM processing_batches"
        " WHERE status IN ('planned','in_progress') AND planned_date < ?"
        " GROUP BY operator ORDER BY overdue_batches DESC, operator",
        (as_of.isoformat(), as_of.isoformat()),
    )


def processing_scores(store: Store, *, limit: int = 100) -> list[dict[str, object]]:
    """Per-accession processing completeness, least complete first.

    Score is completed steps over the five-step sequence, with the
    drying-target outcome called out separately because a complete
    sequence that never dried to target is not storage-ready.
    """
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    rows = store.query_dicts(
        "SELECT acc.number AS accession_number,"
        " COUNT(DISTINCT batch.step) AS steps_completed,"
        " MAX(CASE WHEN batch.step = 'drying'"
        "      AND batch.moisture_after <= ? THEN 1 ELSE 0 END) AS drying_at_target,"
        " MAX(batch.completed_date) AS last_completed_date"
        " FROM accessions AS acc"
        " LEFT JOIN processing_batches AS batch"
        "   ON batch.accession_id = acc.id AND batch.status = 'completed'"
        " WHERE acc.status != 'deaccessioned'"
        " GROUP BY acc.id"
        " ORDER BY steps_completed, acc.number LIMIT ?",
        (declarations.DRYING_TARGET_MOISTURE, window),
    )
    total_steps = len(declarations.PROCESSING_STEPS)
    for row in rows:
        completed = int(str(row["steps_completed"]))
        row["completeness_percent"] = round(100.0 * completed / total_steps, 1)
        row["storage_ready"] = bool(row["drying_at_target"]) and completed >= 2
    return rows
