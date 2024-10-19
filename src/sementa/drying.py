"""Moisture equilibration: seed dried to target and proved stable.

Processing records that a drying step happened, with moisture
before and after. This module records the session that makes
sealing safe: a batch of one lot, a method, a target, and dated
readings until the seed stops giving up water. The distinction
matters because orthodox seed sealed wet dies quietly in the
vault, and a single low reading proves only that one sample, on
one day, read low.

- A batch starts above its target by construction; seed already
  at target needs no session and the register refuses the fiction.
- Readings attach while drying or equilibrated, never before the
  start date and never in the future.
- Equilibration is proved, not declared: at least two readings,
  the last two within tolerance of each other, the latest at or
  under target. Blockers are computed once and shared with the
  preview, so rehearsal and refusal cannot disagree.
- An equilibrated batch whose next reading climbs over target
  goes back to drying in the same transaction. Rooms get humid,
  silica exhausts, lids leak; the register follows the seed.
- Release stamps the final moisture from the latest reading --
  the number the vault inherits -- and is terminal. Failed and
  cancelled batches keep their readings as evidence.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot, require_live_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class DryingBatch(TimestampedRecord):
    """One lot in one drying session, from wet to proved stable."""

    code: str
    lot_id: int
    method: str
    operator: str
    target_moisture_percent: float
    initial_moisture_percent: float
    started_date: datetime.date
    status: str
    released_date: datetime.date | None
    final_moisture_percent: float | None
    notes: str

    @property
    def active(self) -> bool:
        """Still in the room: drying or equilibrated, not yet sealed away."""
        return self.status in declarations.DRYING_ACTIVE_STATUSES

    @property
    def moisture_to_shed(self) -> float:
        """Points between the wet seed that arrived and the target."""
        return round(self.initial_moisture_percent - self.target_moisture_percent, 3)

    @property
    def days_to_release(self) -> int | None:
        """Session length once released; None while the seed still dries."""
        if self.released_date is None:
            return None
        return (self.released_date - self.started_date).days

    DERIVED = ("active", "moisture_to_shed", "days_to_release")


class MoistureReading(TimestampedRecord):
    """One dated moisture measurement inside a drying session."""

    code: str
    batch_id: int
    reading_date: datetime.date
    moisture_percent: float
    temperature_c: float
    relative_humidity_percent: float
    reader: str
    notes: str

    DERIVED = ()


get_batch = make_getter("drying_batches", "drying batch", DryingBatch)
get_batch_by_code = make_code_getter("drying_batches", "drying batch", DryingBatch)
list_batches = make_lister(
    "drying_batches",
    DryingBatch,
    "started_date, code, id",
    "status@DRYING_STATUSES method@DRYING_METHODS lot_id operator",
)
get_reading = make_getter("moisture_readings", "moisture reading", MoistureReading)
get_reading_by_code = make_code_getter("moisture_readings", "moisture reading", MoistureReading)
list_readings = make_lister(
    "moisture_readings",
    MoistureReading,
    "reading_date, code, id",
    "batch_id reader",
)
batch_readings = make_child_lister(
    "moisture_readings",
    MoistureReading,
    "drying_batches",
    "drying batch",
    "batch_id",
    "reading_date, id",
)

_move_batch = make_transition(
    "drying_batches",
    declarations.DRYING_TRANSITIONS,
    "drying batch",
    "drying_batch",
    get_batch,
)


def _append_note(existing: str, addition: str) -> str:
    """Notes accumulate as narrative; earlier words are never replaced."""
    return f"{existing}\n{addition}" if existing else addition


def latest_reading(store: Store, batch_id: int) -> MoistureReading | None:
    """The most recent reading, or None before the first measurement."""
    readings = batch_readings(store, batch_id)
    return readings[-1] if readings else None


def equilibration_blockers(store: Store, batch_id: int) -> list[str]:
    """Why this batch cannot be called equilibrated yet, if so.

    Shared by the operation and its preview. Each blocker names
    the evidence missing, so the operator knows whether to wait,
    re-measure, or change the silica.
    """
    batch = get_batch(store, batch_id)
    readings = batch_readings(store, batch_id)
    blockers: list[str] = []
    if batch.status != "drying":
        blockers.append(f"batch is {batch.status}; only a drying batch can equilibrate")
    if len(readings) < declarations.DRYING_MIN_READINGS:
        blockers.append(
            f"{len(readings)} reading(s) on record;"
            f" equilibration needs {declarations.DRYING_MIN_READINGS}"
        )
        return blockers
    previous, latest = readings[-2], readings[-1]
    drift = abs(latest.moisture_percent - previous.moisture_percent)
    if drift > declarations.DRYING_EQUILIBRATION_TOLERANCE:
        blockers.append(
            f"last two readings differ by {drift:.2f} points"
            f" ({previous.moisture_percent} then {latest.moisture_percent});"
            f" stability means within {declarations.DRYING_EQUILIBRATION_TOLERANCE}"
        )
    if latest.moisture_percent > batch.target_moisture_percent:
        blockers.append(
            f"latest reading {latest.moisture_percent}% is over the"
            f" {batch.target_moisture_percent}% target"
        )
    return blockers


def active_batches(store: Store, *, operator: str | None = None) -> list[DryingBatch]:
    """Every batch still in a room, oldest session first."""
    rows = [batch for batch in list_batches(store, operator=operator, limit=10000) if batch.active]
    rows.sort(key=lambda batch: (batch.started_date, batch.code))
    return rows


@transactional
def start_batch(
    store: Store,
    *,
    code: str,
    lot_id: int,
    method: str,
    operator: str,
    target_moisture_percent: float,
    initial_moisture_percent: float,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> DryingBatch:
    """Open a drying session for a live lot that starts over target."""
    lot = require_live_lot(get_lot(store, lot_id), suffix=" and cannot be dried")
    started = (
        validation.parse_past_date("started_date", started_date, today)
        if started_date is not None
        else validation.resolve_today(today)
    )
    values = validation.field_values(
        "method@DRYING_METHODS operator:text120"
        " target_moisture_percent:num0.1..20 initial_moisture_percent:num0.1..70"
        " notes:opt",
        locals(),
    )
    if float(str(values["initial_moisture_percent"])) <= float(
        str(values["target_moisture_percent"])
    ):
        raise ValidationError(
            f"initial moisture {initial_moisture_percent}% is already at or under"
            f" the {target_moisture_percent}% target; no session is needed"
        )
    batch_id = store.create_coded_record(
        "drying_batches",
        code,
        {
            **values,
            "lot_id": lot.id,
            "started_date": started.isoformat(),
            "status": "drying",
            "released_date": None,
            "final_moisture_percent": None,
        },
        "drying batch",
        "drying.batch_started",
        "drying_batch",
    )
    return get_batch(store, batch_id)


@transactional
def record_reading(
    store: Store,
    *,
    code: str,
    batch_id: int,
    moisture_percent: float,
    temperature_c: float,
    relative_humidity_percent: float,
    reader: str,
    reading_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> MoistureReading:
    """Record one measurement; a climb over target reopens drying.

    The reopening is the honest move: an equilibrated batch that
    reads wet again was never stable, whatever the earlier pair
    of readings suggested.
    """
    batch = get_batch(store, batch_id)
    if not batch.active:
        raise RuleRefusedError(
            f"drying batch {batch.code} is {batch.status};"
            " readings attach only while drying or equilibrated"
        )
    measured = (
        validation.parse_past_date("reading_date", reading_date, today)
        if reading_date is not None
        else validation.resolve_today(today)
    )
    if measured < batch.started_date:
        raise ValidationError(
            f"reading_date {measured} predates batch {batch.code}" f" started {batch.started_date}"
        )
    values = validation.field_values(
        "moisture_percent:num0..70 temperature_c:num-20..80"
        " relative_humidity_percent:num0..100 reader:text120 notes:opt",
        locals(),
    )
    reading_id = store.create_coded_record(
        "moisture_readings",
        code,
        {**values, "batch_id": batch_id, "reading_date": measured.isoformat()},
        "moisture reading",
        "drying.reading_recorded",
        "moisture_reading",
    )
    if batch.status == "equilibrated" and moisture_percent > batch.target_moisture_percent:
        _move_batch(
            store,
            batch,
            "drying",
            action="drying.batch_reopened",
            detail=f"reading={moisture_percent} target={batch.target_moisture_percent}",
        )
    return get_reading(store, reading_id)


@transactional
def mark_equilibrated(store: Store, batch_id: int) -> DryingBatch:
    """Call the batch stable when the readings prove it, not before."""
    batch = get_batch(store, batch_id)
    blockers = equilibration_blockers(store, batch_id)
    if blockers:
        raise RuleRefusedError(
            f"drying batch {batch.code} is not equilibrated: " + "; ".join(blockers)
        )
    latest = latest_reading(store, batch_id)
    return _move_batch(
        store,
        batch,
        "equilibrated",
        action="drying.batch_equilibrated",
        detail=f"moisture={latest.moisture_percent if latest else ''}"
        f" target={batch.target_moisture_percent}",
    )


@transactional
def release_batch(
    store: Store,
    batch_id: int,
    *,
    released_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> DryingBatch:
    """Release proved-stable seed to storage at its final moisture."""
    batch = get_batch(store, batch_id)
    if batch.status != "equilibrated":
        raise RuleRefusedError(
            f"drying batch {batch.code} is {batch.status};"
            " only an equilibrated batch can be released"
        )
    released = (
        validation.parse_past_date("released_date", released_date, today)
        if released_date is not None
        else validation.resolve_today(today)
    )
    latest = latest_reading(store, batch_id)
    if latest is not None and released < latest.reading_date:
        raise ValidationError(
            f"released_date {released} predates the latest reading"
            f" {latest.reading_date} that proved stability"
        )
    extra: dict[str, object] = {
        "released_date": released.isoformat(),
        "final_moisture_percent": latest.moisture_percent if latest else None,
    }
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = _append_note(batch.notes, addition)
    return _move_batch(
        store,
        batch,
        "released",
        action="drying.batch_released",
        detail=f"final_moisture={extra['final_moisture_percent']}"
        f" target={batch.target_moisture_percent}",
        extra=extra,
    )


@transactional
def fail_batch(store: Store, batch_id: int, *, reason: str) -> DryingBatch:
    """Close a session that spoiled, with the reason on record."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move_batch(
        store,
        batch,
        "failed",
        action="drying.batch_failed",
        detail=recorded,
        extra={"notes": _append_note(batch.notes, f"failed: {recorded}")},
    )


@transactional
def cancel_batch(store: Store, batch_id: int, *, reason: str) -> DryingBatch:
    """Call a session off before release; readings stay as evidence."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move_batch(
        store,
        batch,
        "cancelled",
        action="drying.batch_cancelled",
        detail=recorded,
        extra={"notes": _append_note(batch.notes, f"cancelled: {recorded}")},
    )


__all__ = [
    "DryingBatch",
    "MoistureReading",
    "active_batches",
    "batch_readings",
    "cancel_batch",
    "equilibration_blockers",
    "fail_batch",
    "get_batch",
    "get_batch_by_code",
    "get_reading",
    "get_reading_by_code",
    "latest_reading",
    "list_batches",
    "list_readings",
    "mark_equilibrated",
    "record_reading",
    "release_batch",
    "start_batch",
]
