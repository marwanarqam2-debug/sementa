"""Seed treatment and priming: aliquots prepared for sowing.

A treatment batch is a measured handful of one stored lot -- the
aliquot -- put through a named protocol (osmopriming, film-coating,
pelleting, surface disinfection, scarification, cold stratification)
shortly before sowing or dispatch. The register answers one question:
did this protocol, on this lot, leave seed that germinates well
enough and cleanly enough to release, and who decided so?

The aliquot does not deduct from the lot. Lot quantity is the
storage ledger and moves when seed leaves the collection's control
(distribution, sowing, recorded adjustment); treated seed is still
the collection's, in a labelled tray. Deducting at planning would
strand quantity behind cancellations and double-count dispatch, so
quantity is capped against the lot at planning and re-checked at
starting, but the ledger is untouched here. Treatment is also not
processing: processing makes intake seed storable and is judged on
yield and moisture, while treatment starts from a finished lot and
is judged on germination and contamination afterwards.

Lifecycle: plan -> start -> complete -> released/rejected, cancel
only before completion. Priming, coating, and pelleting must report
post-treatment germination; other types may finish on other
evidence. Release needs germination over the floor or a waiver in
decision_reason, and a contamination breach blocks it on the same
terms. Observations belong to the bench window, not to planned or
judged batches.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister
from sementa.viability import latest_test


class TreatmentBatch(TimestampedRecord):
    """One aliquot of one lot under one named protocol."""

    code: str
    lot_id: int
    treatment_type: str
    protocol_name: str
    quantity_seeds: int
    status: str
    planned_date: datetime.date
    started_date: datetime.date | None
    completed_date: datetime.date | None
    operator: str
    post_germination_percent: float | None
    decision_reason: str
    notes: str

    @property
    def awaiting_decision(self) -> bool:
        """Completed but neither released nor rejected yet."""
        return self.status == "completed"

    @property
    def bench_days(self) -> int | None:
        """Days from start to completion, once both are known."""
        if self.started_date is None or self.completed_date is None:
            return None
        return (self.completed_date - self.started_date).days

    @property
    def germination_required(self) -> bool:
        return self.treatment_type in declarations.SEED_TREATMENT_GERMINATION_REQUIRED_TYPES

    @property
    def clears_release_floor(self) -> bool | None:
        """Whether measured germination clears the floor, if measured."""
        if self.post_germination_percent is None:
            return None
        return self.post_germination_percent >= declarations.SEED_TREATMENT_RELEASE_FLOOR_PERCENT

    DERIVED = ("awaiting_decision", "bench_days", "germination_required", "clears_release_floor")


class TreatmentObservation(TimestampedRecord):
    """One bench reading or note against a running batch."""

    batch_id: int
    observed_date: datetime.date
    kind: str
    value: float | None
    detail: str
    observer: str

    @property
    def contamination_breach(self) -> bool:
        """A contamination reading strictly over the release limit."""
        return (
            self.kind == "contamination"
            and self.value is not None
            and self.value > declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT
        )

    DERIVED = ("contamination_breach",)


get_batch = make_getter("treatment_batches", "treatment batch", TreatmentBatch)
get_batch_by_code = make_code_getter("treatment_batches", "treatment batch", TreatmentBatch)
list_batches = make_lister(
    "treatment_batches",
    TreatmentBatch,
    "planned_date, code, id",
    {
        "status": declarations.SEED_TREATMENT_STATUSES,
        "treatment_type": declarations.SEED_TREATMENT_TYPES,
        "lot_id": None,
        "operator": None,
    },
)
get_observation = make_getter(
    "treatment_observations", "treatment observation", TreatmentObservation
)
list_observations = make_child_lister(
    "treatment_observations",
    TreatmentObservation,
    "treatment_batches",
    "treatment batch",
    "batch_id",
    "observed_date, id",
)


def _aliquot_fits(store: Store, lot_id: int, quantity_seeds: int, when: str) -> None:
    """Lot is live and still holds the aliquot; checked at plan and start."""
    lot = require_live_lot(get_lot(store, lot_id), suffix=f" and cannot be treated {when}")
    if quantity_seeds > lot.quantity_seeds:
        raise ValidationError(
            f"quantity_seeds {quantity_seeds} exceeds lot {lot.code}"
            f" quantity {lot.quantity_seeds}; an aliquot cannot be"
            " larger than the lot it is drawn from"
        )


def _move(
    store: Store,
    batch: TreatmentBatch,
    target: str,
    action: str,
    detail: str,
    extra: dict[str, object],
) -> TreatmentBatch:
    """One lifecycle move through the shared transition table, then re-read."""
    store.transition_record(
        "treatment_batches",
        batch,
        target,
        declarations.SEED_TREATMENT_TRANSITIONS,
        label="treatment batch",
        action=action,
        entity="treatment_batch",
        detail=detail,
        extra=extra,
    )
    return get_batch(store, batch.id)


@transactional
def plan_batch(
    store: Store,
    *,
    code: str,
    lot_id: int,
    treatment_type: str,
    protocol_name: str,
    quantity_seeds: int,
    planned_date: str | datetime.date,
    operator: str,
    notes: str = "",
) -> TreatmentBatch:
    """Plan an aliquot against a live lot; planned_date may be future.

    The operator is named now, not later: workload reports read
    planned work as a commitment by a person.
    """
    quantity = validation.require_int("quantity_seeds", quantity_seeds, minimum=1)
    _aliquot_fits(store, lot_id, quantity, "at planning")
    values = validation.field_values(
        "treatment_type@SEED_TREATMENT_TYPES protocol_name:text160"
        " planned_date:date operator:text120 notes:opt",
        treatment_type=treatment_type,
        protocol_name=protocol_name,
        planned_date=planned_date,
        operator=operator,
        notes=notes,
    )
    batch_id = store.create_coded_record(
        "treatment_batches",
        code,
        {
            **values,
            "lot_id": lot_id,
            "quantity_seeds": quantity,
            "status": "planned",
            "started_date": None,
            "completed_date": None,
            "post_germination_percent": None,
            "decision_reason": "",
        },
        "treatment batch",
        "treatment.plan",
        "treatment_batch",
    )
    return get_batch(store, batch_id)


@transactional
def start_batch(
    store: Store,
    batch_id: int,
    *,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> TreatmentBatch:
    """Begin the protocol. Early starts are allowed, future ones are not."""
    batch = get_batch(store, batch_id)
    started = (
        validation.parse_past_date("started_date", started_date, today)
        if started_date is not None
        else validation.resolve_today(today)
    )
    _aliquot_fits(store, batch.lot_id, batch.quantity_seeds, "at starting")
    detail = f"started={started.isoformat()} planned={batch.planned_date.isoformat()}"
    return _move(
        store,
        batch,
        "in_progress",
        "treatment.start",
        detail,
        {"started_date": started.isoformat()},
    )


@transactional
def complete_batch(
    store: Store,
    batch_id: int,
    *,
    completed_date: str | datetime.date | None = None,
    post_germination_percent: float | None = None,
    today: datetime.date | None = None,
) -> TreatmentBatch:
    """Finish the protocol and record how the seed responded.

    Germination is mandatory for the germination-led types and
    optional for the rest; completion itself does not judge --
    release or rejection is a separate, attributable decision.
    """
    batch = get_batch(store, batch_id)
    completed = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    if batch.started_date is not None:
        validation.require_date_order(
            "started_date", batch.started_date, "completed_date", completed
        )
    germination = validation.optional_number(
        "post_germination_percent", post_germination_percent, minimum=0.0, maximum=100.0
    )
    if germination is None and batch.germination_required:
        raise ValidationError(
            f"{batch.treatment_type} batch {batch.code} cannot complete"
            " without post_germination_percent; germination response"
            " is what this treatment type is for"
        )
    detail = f"completed={completed.isoformat()}" + (
        f" germination={germination:.1f}%" if germination is not None else ""
    )
    return _move(
        store,
        batch,
        "completed",
        "treatment.complete",
        detail,
        {"completed_date": completed.isoformat(), "post_germination_percent": germination},
    )


def contamination_summary(store: Store, batch_id: int) -> dict[str, object]:
    """Worst contamination reading and whether it flags (any breach, not an average)."""
    get_batch(store, batch_id)
    row = store.fetch_one(
        "SELECT COUNT(*) AS readings, MAX(value) AS worst,"
        " SUM(value > ?) AS breaches FROM treatment_observations"
        " WHERE batch_id = ? AND kind = 'contamination' AND value IS NOT NULL",
        (declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT, batch_id),
    )
    readings = int(row["readings"]) if row is not None else 0
    breaches = int(row["breaches"] or 0) if row is not None else 0
    worst = float(row["worst"]) if row is not None and row["worst"] is not None else None
    return {
        "batch_id": batch_id,
        "contamination_readings": readings,
        "worst_contamination_percent": worst,
        "breaches": breaches,
        "limit_percent": declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT,
        "flagged": breaches > 0,
    }


def release_blockers(store: Store, batch: TreatmentBatch) -> list[str]:
    """Why this batch may not release cleanly; shared by gate and preview.

    Unmeasured germination on an optional type is no blocker; a
    measured figure under the floor always is, whatever the type.
    """
    blockers: list[str] = []
    if batch.status != "completed":
        blockers.append(f"batch is {batch.status}, not completed")
        return blockers
    germination = batch.post_germination_percent
    floor = declarations.SEED_TREATMENT_RELEASE_FLOOR_PERCENT
    if germination is not None and germination < floor:
        blockers.append(
            f"post-treatment germination {germination:.1f}% is under"
            f" the {floor:.0f}% release floor"
        )
    summary = contamination_summary(store, batch.id)
    if summary["flagged"]:
        worst = float(str(summary["worst_contamination_percent"]))
        blockers.append(
            f"contamination reached {worst:.1f}%, over the"
            f" {declarations.SEED_TREATMENT_CONTAMINATION_LIMIT_PERCENT:.0f}% limit"
        )
    return blockers


@transactional
def release_batch(store: Store, batch_id: int, *, waiver_reason: str = "") -> TreatmentBatch:
    """Release a completed aliquot for sowing or distribution.

    Clean release leaves decision_reason empty; a waived release
    stores the waiver there so the exception travels with the batch.
    """
    batch = get_batch(store, batch_id)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    blockers = release_blockers(store, batch)
    if blockers and batch.status == "completed" and not waiver:
        raise RuleRefusedError(
            f"treatment batch {batch.code} cannot release: "
            + "; ".join(blockers)
            + "; record a waiver reason or reject the batch"
        )
    detail = ("waiver: " + waiver) if waiver else "released over the floor"
    return _move(store, batch, "released", "treatment.release", detail, {"decision_reason": waiver})


@transactional
def reject_batch(store: Store, batch_id: int, *, reason: str) -> TreatmentBatch:
    """Judge a completed aliquot unfit; the reason is the lesson."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move(
        store, batch, "rejected", "treatment.reject", recorded, {"decision_reason": recorded}
    )


@transactional
def cancel_batch(store: Store, batch_id: int, *, reason: str) -> TreatmentBatch:
    """Abandon planned or running work; repeated cancellations are evidence."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move(
        store, batch, "cancelled", "treatment.cancel", recorded, {"decision_reason": recorded}
    )


# Value ranges per observation kind, mirroring the schema CHECKs.
# Visual is absent on purpose: it carries prose, never a number.
_VALUE_RANGES: dict[str, tuple[float, float]] = {
    "moisture": (0.0, 100.0),
    "germination": (0.0, 100.0),
    "contamination": (0.0, 100.0),
    "temperature": (-40.0, 80.0),
}


@transactional
def record_observation(
    store: Store,
    batch_id: int,
    *,
    observed_date: str | datetime.date | None = None,
    kind: str,
    value: float | None = None,
    detail: str = "",
    observer: str,
    today: datetime.date | None = None,
) -> TreatmentObservation:
    """Record one bench reading inside the batch's live window.

    Accepted while running and after completion (the final count
    often lands later), dated inside the started..completed window
    as far as known, and never in the future.
    """
    batch = get_batch(store, batch_id)
    if batch.status not in ("in_progress", "completed"):
        raise RuleRefusedError(
            f"treatment batch {batch.code} is {batch.status};"
            " observations belong to running or completed batches"
        )
    observed = (
        validation.parse_past_date("observed_date", observed_date, today)
        if observed_date is not None
        else validation.resolve_today(today)
    )
    if batch.started_date is not None and observed < batch.started_date:
        raise ValidationError(
            f"observed_date {observed} predates started_date {batch.started_date}"
        )
    if batch.completed_date is not None and observed > batch.completed_date:
        raise ValidationError(
            f"observed_date {observed} is after completed_date {batch.completed_date}"
        )
    checked_kind = validation.require_choice(
        "kind", kind, declarations.SEED_TREATMENT_OBSERVATION_KINDS
    )
    note = validation.optional_text("detail", detail, max_length=500)
    if checked_kind == "visual":
        if value is not None:
            raise ValidationError("visual observations carry detail, not a numeric value")
        if not note:
            raise ValidationError("visual observations need detail saying what was seen")
        measured: float | None = None
    else:
        low, high = _VALUE_RANGES[checked_kind]
        measured = validation.optional_number("value", value, minimum=low, maximum=high)
    observation_id = store.create_record(
        "treatment_observations",
        {
            "batch_id": batch_id,
            "observed_date": observed.isoformat(),
            "kind": checked_kind,
            "value": measured,
            "detail": note,
            "observer": validation.require_text("observer", observer, max_length=120),
        },
        "treatment.observe",
        "treatment_observation",
        f"batch={batch.code} kind={checked_kind}",
    )
    return get_observation(store, observation_id)


def germination_uplift(store: Store, batch_id: int) -> dict[str, object]:
    """Post-treatment germination against the lot's latest viability test.

    The baseline date rides on the payload -- uplift against last
    season's test is a different claim from last week's -- and
    unmeasured uplift is None, never zero.
    """
    batch = get_batch(store, batch_id)
    lot = get_lot(store, batch.lot_id)
    baseline = latest_test(store, batch.lot_id)
    baseline_percent = round(baseline.germination_percent, 1) if baseline is not None else None
    post = batch.post_germination_percent
    uplift = (
        round(post - baseline_percent, 1)
        if post is not None and baseline_percent is not None
        else None
    )
    if uplift is None:
        reading = "uplift unmeasured: baseline or post-treatment figure missing"
    elif uplift > 0:
        reading = f"treatment lifted germination by {uplift:.1f} points"
    elif uplift < 0:
        reading = f"germination fell {abs(uplift):.1f} points across treatment"
    else:
        reading = "germination unchanged across treatment"
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "lot_id": lot.id,
        "lot_code": lot.code,
        "treatment_type": batch.treatment_type,
        "protocol_name": batch.protocol_name,
        "status": batch.status,
        "baseline_germination_percent": baseline_percent,
        "baseline_test_date": baseline.test_date.isoformat() if baseline else None,
        "post_germination_percent": post,
        "uplift_points": uplift,
        "reading": reading,
    }


__all__ = [
    "TreatmentBatch",
    "TreatmentObservation",
    "cancel_batch",
    "complete_batch",
    "contamination_summary",
    "germination_uplift",
    "get_batch",
    "get_batch_by_code",
    "get_observation",
    "list_batches",
    "list_observations",
    "plan_batch",
    "record_observation",
    "reject_batch",
    "release_batch",
    "release_blockers",
    "start_batch",
]
