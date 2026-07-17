"""Nursery history: traceability from protocol to dispatch and back.

Reports say what stands now; history answers the question
asked after something goes wrong. A recipient finds seedlings
that wilted on arrival -- which protocol set the geometry,
which seed lot was sown into which trays, what the counts
proved, who pricked them out and what survived, how long they
hardened under what regime, and who dispatched them checked
by whom? Or the other way round: a substrate bale is recalled
-- which batches sowed into it, which of those already
dispatched, and to whom?

Six traces walk the same chain from six starting points:
protocol, batch, count, transplant, hardening, and dispatch.
Every trace is read-only and built from the recorded
geometry, counts, moves, hardening, and decisions, never from
current standing arithmetic alone, so a retired protocol,
superseded count, misrecorded move, or overturned decision
still traces.

Reading the traces honestly:

- Count verdicts are read off their snapshotted bars, as
  recorded; a trace never re-judges last season's emergence
  against a protocol written since -- and an active protocol
  cannot be edited, which is the point of freezing it.
- Money is integer cents and seedlings are as recorded, so a
  batch trace reconciles with its register row for row.
- Timelines order dated facts as recorded; an event with no
  date yet is absent from the timeline and present in its
  register rows, never dated by invention. Protocols carry no
  business date of their own, so their traces timeline their
  batches.
- Unknown ids raise through the core getters, like every
  other nursery lookup.
"""

import datetime
import typing

from sementa import guidance, nursery, validation
from sementa.lots import get_lot
from sementa.store import Store

Event = tuple[datetime.date | None, str, str, str]


def _protocol_row(traced_protocol: nursery.NurseryProtocol) -> nursery.Row:
    return {
        "protocol_id": traced_protocol.id,
        **nursery.protocol_identity(traced_protocol),
        "name": traced_protocol.name,
        **{
            key: nursery.protocol_bars(traced_protocol)[key]
            for key in (
                "cells_per_tray",
                "seeds_per_cell",
                "bench_capacity_cells",
                "min_emergence_percent",
                "min_survival_percent",
                "min_hardening_days",
                "batch_fee_cents",
            )
        },
        **nursery.standing(traced_protocol.status, traced_protocol.status_reason),
        "trays_on_bench": traced_protocol.trays_on_bench,
    }


def _count_row(count: nursery.NurseryCount) -> nursery.Row:
    return {
        "count_id": count.id,
        "batch_id": count.batch_id,
        **nursery.count_identity(count, ""),
        **nursery.count_figures(count),
        "verified_by": count.verified_by or None,
        "verified_date": count.verified_date.isoformat() if count.verified_date else None,
        **nursery.standing(count.status, count.status_reason),
    }


def _transplant_row(transplant: nursery.NurseryTransplant) -> nursery.Row:
    return {
        "transplant_id": transplant.id,
        "batch_id": transplant.batch_id,
        **nursery.transplant_identity(transplant, ""),
        **nursery.transplant_figures(transplant),
        "checked_by": transplant.checked_by or None,
        "checked_date": (transplant.checked_date.isoformat() if transplant.checked_date else None),
        "cost_cents": transplant.cost_cents,
        **nursery.standing(transplant.status, transplant.status_reason),
    }


def _hardening_row(record: nursery.NurseryHardening) -> nursery.Row:
    return {
        "hardening_id": record.id,
        "batch_id": record.batch_id,
        **nursery.hardening_identity(record, ""),
        **nursery.hardening_figures(record),
        "retention_percent": record.retention_percent,
        **nursery.standing(record.status, record.status_reason),
    }


def _dispatch_row(dispatch: nursery.NurseryDispatch) -> nursery.Row:
    return {
        "dispatch_id": dispatch.id,
        "batch_id": dispatch.batch_id,
        **nursery.dispatch_identity(dispatch),
        "recipient_name": dispatch.recipient_name,
        "quantity": dispatch.quantity,
        "expiry_date": dispatch.expiry_date.isoformat() if dispatch.expiry_date else None,
        "rationale": dispatch.rationale,
        **nursery.standing(dispatch.status, dispatch.status_reason),
        "standing": dispatch.standing,
    }


def _batch_events(store: Store, tray_batch: nursery.NurseryBatch) -> list[Event]:
    """Every dated fact on one batch, as (date, kind, code, detail)."""
    events: list[Event] = [
        (
            tray_batch.planned_date,
            "batch_planned",
            tray_batch.code,
            f"{tray_batch.trays_sown} tray(s), {tray_batch.cells_sown} cells planned",
        ),
        (
            tray_batch.sown_date,
            "batch_sown",
            tray_batch.code,
            f"{tray_batch.seeds_sown} seeds into {tray_batch.substrate_name or 'substrate'}",
        ),
        (
            tray_batch.pricking_started_date,
            "pricking_started",
            tray_batch.code,
            "verified emergence cleared the bars",
        ),
        (
            tray_batch.hardening_started_date,
            "hardening_started",
            tray_batch.code,
            "survivors moved to the hardening regime",
        ),
        (tray_batch.ready_date, "batch_ready", tray_batch.code, "hardening completed"),
        (
            tray_batch.dispatched_date,
            "batch_dispatched",
            tray_batch.code,
            f"{tray_batch.dispatched_count} seedlings dispatched",
        ),
    ]
    counts = nursery.batch_counts(store, tray_batch.id)
    events += [
        (
            count.count_date,
            "count_recorded",
            count.code,
            f"{count.verdict} emergence {count.emergence_percent:g}%"
            f" over {count.cells_checked} cells",
        )
        for count in counts
    ]
    events += [
        (count.verified_date, "count_verified", count.code, f"verified by {count.verified_by}")
        for count in counts
    ]
    moves = nursery.batch_transplants(store, tray_batch.id)
    events += [
        (
            move.transplant_date,
            "transplant_moved",
            move.code,
            f"{move.seedlings_moved} seedlings to {move.destination_kind}",
        )
        for move in moves
    ]
    events += [
        (
            move.checked_date,
            "survival_checked",
            move.code,
            f"{move.survivors_count} survivors, {move.survival_percent:g}% survival",
        )
        for move in moves
    ]
    regimes = nursery.batch_hardening(store, tray_batch.id)
    events += [
        (
            regime.started_date,
            "hardening_record_started",
            regime.code,
            f"{regime.seedlings_in} seedlings under {regime.regime}",
        )
        for regime in regimes
    ]
    events += [
        (
            regime.finished_date,
            "hardening_completed",
            regime.code,
            f"{regime.seedlings_out} out after {regime.days_hardened} days",
        )
        for regime in regimes
    ]
    events += [
        (
            decision.decision_date,
            "dispatch_decided",
            decision.code,
            f"{decision.decision} checked by {decision.checked_by}",
        )
        for decision in nursery.batch_dispatches(store, tray_batch.id)
    ]
    return events


def _timeline(store: Store, batches: list[nursery.NurseryBatch]) -> nursery.Rows:
    """Dated facts across batches, recording order breaking ties."""
    collected: list[guidance.TimelineEvent] = []
    for tray_batch in batches:
        for when, kind, code, detail in _batch_events(store, tray_batch):
            guidance.dated_event(collected, when, kind, code, detail)
    return guidance.dated_timeline(collected)


def _decisions_on(
    store: Store, tray_batch: nursery.NurseryBatch
) -> tuple[nursery.Row, nursery.Rows]:
    dispatches = nursery.batch_dispatches(store, tray_batch.id)
    standing = nursery.standing_dispatch(store, tray_batch.id)
    return (
        {
            "dispatches_on_batch": [_dispatch_row(row) for row in dispatches],
            "standing_decision": standing.decision if standing else None,
        },
        _timeline(store, [tray_batch]),
    )


def _stamped(today: nursery.StatedDay, payload: nursery.Row) -> nursery.Row:
    """One trace payload, dated as of the stated day."""
    return {"as_of": validation.resolve_today(today).isoformat(), **payload}


def _child_trace(
    today: nursery.StatedDay,
    on_batch: nursery.Row,
    timeline: nursery.Rows,
    reading: str,
    **payload: object,
) -> nursery.Row:
    """One child record traced against its batch's decisions."""
    return _stamped(today, {**payload, **on_batch, "timeline": timeline, "reading": reading})


def _siblings(rows: list[typing.Any], row_of: typing.Any, exclude_id: int) -> nursery.Rows:
    """The batch's other records of one kind, the traced one left out."""
    return [row_of(row) for row in rows if row.id != exclude_id]


def protocol_trace(
    store: Store, protocol_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One protocol whole: geometry to batches to dispatches.

    The formulation-audit question in one answer -- what the
    protocol states, which batches executed it, and what they
    were decided. Outcome counts divide by standing decisions
    on the protocol's batches, stated beside them.
    """
    traced_protocol = nursery.get_protocol(store, protocol_id)
    batches = nursery.protocol_batches(store, protocol_id)
    batch_ids = {row.id for row in batches}
    dispatches = [
        row for row in nursery.list_dispatches(store, limit=10000) if row.batch_id in batch_ids
    ]
    standing = [row for row in dispatches if row.standing]
    if traced_protocol.status == "draft":
        holds = nursery.protocol_blockers(store, protocol_id)
        reading = (
            f"draft {traced_protocol.tray_kind} at {traced_protocol.cells_per_tray} cells"
            f" x {traced_protocol.seeds_per_cell} seed(s); "
            + ("ready to activate" if not holds else "; ".join(holds))
        )
    elif traced_protocol.status == "suspended":
        reading = f"suspended: {traced_protocol.status_reason};" " no new batches until reinstated"
    elif traced_protocol.status == "retired":
        reading = f"retired: {traced_protocol.status_reason}; its batches remain history"
    else:
        reading = (
            f"active {traced_protocol.tray_kind} for {traced_protocol.purpose};"
            f" {sum(1 for row in batches if row.open)} open batch(es)"
            f" of {len(batches)}"
        )
    return _stamped(
        today,
        {
            "protocol": _protocol_row(traced_protocol),
            "batches": [nursery.batch_row(store, row) for row in batches],
            "dispatches": [_dispatch_row(row) for row in dispatches],
            "denominators": {
                "batches": len(batches),
                "standing_decisions": len(standing),
                "superseded_decisions": len(dispatches) - len(standing),
            },
            "dispatched": sum(1 for row in standing if row.decision == "dispatch"),
            "held": sum(1 for row in standing if row.decision == "hold"),
            "rejected": sum(1 for row in standing if row.decision == "reject"),
            "dispatch_percent_of_standing": validation.percent(
                sum(1 for row in standing if row.decision == "dispatch"), len(standing)
            ),
            "cells_sown_total": sum(row.cells_sown for row in batches),
            "dispatched_seedlings_total": sum(row.dispatched_count for row in batches),
            "batch_cost_cents_total": sum(row.cost_cents for row in batches),
            "timeline": _timeline(store, batches),
            "reading": reading,
        },
    )


def batch_trace(store: Store, batch_id: int, *, today: nursery.StatedDay = None) -> nursery.Row:
    """One batch whole: protocol to counts to dispatch.

    The file a recipient, grower, or auditor asks for: the
    protocol it executed, the seed lot it sowed, every count,
    transplant, and hardening record including superseded ones
    with their reasons, and every decision including an
    overturned one. The reading names where the batch stands
    today, priority stated: standing decision first, then the
    stage it sits in and what that stage owes.
    """
    tray_batch = nursery.get_batch(store, batch_id)
    traced_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    standing = nursery.standing_dispatch(store, batch_id)
    figures = nursery.emergence_figures(store, batch_id)
    totals = nursery.transplant_totals(store, batch_id)
    if standing is not None and standing.decision == "dispatch":
        reading = (
            f"dispatched {standing.quantity} seedlings to"
            f" {standing.recipient_name} under {standing.code}"
            f" to {standing.expiry_date}"
        )
    elif standing is not None:
        reading = f"{standing.decision} by decision {standing.code}: {standing.rationale}"
    elif tray_batch.status in ("cancelled", "rejected"):
        reading = f"{tray_batch.status}: {tray_batch.status_reason}"
    elif tray_batch.status == "planned":
        reading = (
            f"planned {tray_batch.trays_sown} tray(s) of lot"
            f" {get_lot(store, tray_batch.seed_lot_id).code} under"
            f" {traced_protocol.name}, due {tray_batch.due_date}"
        )
    elif tray_batch.status == "sown":
        reading = (
            f"sown {tray_batch.sown_date}; emergence"
            f" {figures['emergence_percent']}% over"
            f" {figures['coverage_percent']}% verified coverage"
        )
    elif tray_batch.status == "pricking":
        reading = (
            f"pricking out: {totals['seedlings_moved']} moved,"
            f" {totals['survivors']} checked survivors"
        )
    elif tray_batch.status == "hardening":
        reading = (
            f"hardening since {tray_batch.hardening_started_date};" " the checked count out is owed"
        )
    elif tray_batch.status == "quarantined":
        reading = f"quarantined: {tray_batch.status_reason}; resume or reject on the record"
    elif not nursery.dispatch_blockers(store, batch_id):
        reading = (
            f"ready with {nursery.hardened_seedlings(store, batch_id)}"
            " hardened seedlings; only the dispatch decision is owed"
        )
    else:
        reading = "ready but not dispatchable: " + "; ".join(
            nursery.dispatch_blockers(store, batch_id)
        )
    return _stamped(
        today,
        {
            "batch": nursery.batch_row(store, tray_batch),
            "protocol": _protocol_row(traced_protocol),
            "counts": [_count_row(row) for row in nursery.batch_counts(store, batch_id)],
            "emergence": figures,
            "transplants": [
                _transplant_row(row) for row in nursery.batch_transplants(store, batch_id)
            ],
            "transplant_totals": totals,
            "hardening": [_hardening_row(row) for row in nursery.batch_hardening(store, batch_id)],
            "dispatches": [_dispatch_row(row) for row in nursery.batch_dispatches(store, batch_id)],
            "dispatch_blockers": nursery.dispatch_blockers(store, batch_id),
            "timeline": _timeline(store, [tray_batch]),
            "reading": reading,
        },
    )


def count_trace(store: Store, count_id: int, *, today: nursery.StatedDay = None) -> nursery.Row:
    """One germination count and everything that rests on it."""
    count = nursery.get_count(store, count_id)
    tray_batch = nursery.get_batch(store, count.batch_id)
    traced_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    on_batch, timeline = _decisions_on(store, tray_batch)
    carries = count.status == "verified"
    reading = (
        f"count {count.code} {count.verdict}: emergence"
        f" {count.emergence_percent:g}% over {count.cells_checked} cells"
        f" of batch {tray_batch.code} ({count.status});"
        + (" it carries the emergence gate" if carries else " it does not carry the gate")
    )
    count_payload: nursery.Row = dict(
        count=_count_row(count),
        batch=nursery.batch_row(store, tray_batch),
        protocol=_protocol_row(traced_protocol),
        carries_gate=carries,
        emergence=nursery.emergence_figures(store, tray_batch.id),
        sibling_counts=_siblings(nursery.batch_counts(store, tray_batch.id), _count_row, count_id),
    )
    return _child_trace(today, on_batch, timeline, reading, **count_payload)


def transplant_trace(
    store: Store, transplant_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One pricking-out move and everything that rests on it."""
    transplant = nursery.get_transplant(store, transplant_id)
    tray_batch = nursery.get_batch(store, transplant.batch_id)
    traced_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    on_batch, timeline = _decisions_on(store, tray_batch)
    reading = (
        f"transplant {transplant.code} {transplant.status}:"
        f" {transplant.seedlings_moved} seedlings to"
        f" {transplant.destination_kind} on batch {tray_batch.code}"
        + (
            f"; {transplant.survivors_count} survivors at" f" {transplant.survival_percent:g}%"
            if transplant.survival_checked
            else "; survival not yet checked"
        )
    )
    transplant_payload: nursery.Row = dict(
        transplant=_transplant_row(transplant),
        batch=nursery.batch_row(store, tray_batch),
        protocol=_protocol_row(traced_protocol),
        transplant_totals=nursery.transplant_totals(store, tray_batch.id),
        sibling_transplants=_siblings(
            nursery.batch_transplants(store, tray_batch.id), _transplant_row, transplant_id
        ),
    )
    return _child_trace(today, on_batch, timeline, reading, **transplant_payload)


def hardening_trace(
    store: Store, hardening_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One hardening record and everything that rests on it."""
    record = nursery.get_hardening(store, hardening_id)
    tray_batch = nursery.get_batch(store, record.batch_id)
    traced_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    on_batch, timeline = _decisions_on(store, tray_batch)
    if record.completed:
        reading = (
            f"hardening {record.code} completed: {record.seedlings_out}"
            f" of {record.seedlings_in} seedlings out after"
            f" {record.days_hardened} days under {record.regime}"
        )
    elif record.status == "under_way":
        reading = (
            f"hardening {record.code} under way since {record.started_date}"
            f" under {record.regime}; {record.min_days} days minimum owed"
        )
    else:
        reading = f"hardening {record.code} superseded: {record.status_reason}"
    hardening_payload: nursery.Row = dict(
        hardening=_hardening_row(record),
        batch=nursery.batch_row(store, tray_batch),
        protocol=_protocol_row(traced_protocol),
        hardened_seedlings=nursery.hardened_seedlings(store, tray_batch.id),
        sibling_hardening=_siblings(
            nursery.batch_hardening(store, tray_batch.id), _hardening_row, hardening_id
        ),
    )
    return _child_trace(today, on_batch, timeline, reading, **hardening_payload)


def dispatch_trace(
    store: Store, dispatch_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One dispatch decision whole: evidence to expiry to supersession."""
    decision_day = validation.resolve_today(today)
    dispatch = nursery.get_dispatch(store, dispatch_id)
    tray_batch = nursery.get_batch(store, dispatch.batch_id)
    traced_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
    on_batch, timeline = _decisions_on(store, tray_batch)
    if dispatch.status == "superseded":
        reading = f"superseded ({dispatch.status_reason}); this decision is history"
    elif dispatch.decision == "dispatch" and dispatch.expiry_date is not None:
        if dispatch.expiry_date < decision_day:
            reading = (
                f"dispatch {dispatch.code} expired {dispatch.expiry_date};"
                " seedlings still standing want a fresh decision"
            )
        else:
            reading = (
                f"dispatched {dispatch.quantity} seedlings to"
                f" {dispatch.recipient_name} under {dispatch.code}"
                f" to {dispatch.expiry_date};"
                f" {(dispatch.expiry_date - decision_day).days} day(s) remain"
            )
    elif dispatch.decision == "hold":
        reading = f"held by {dispatch.code}: {dispatch.rationale}"
    else:
        reading = f"rejected by {dispatch.code}: {dispatch.rationale}"
    return {
        "as_of": decision_day.isoformat(),
        "dispatch": _dispatch_row(dispatch),
        "batch": nursery.batch_row(store, tray_batch),
        "protocol": _protocol_row(traced_protocol),
        "grower": tray_batch.grower,
        "decision_age_days": (decision_day - dispatch.decision_date).days,
        "days_to_expiry": (
            (dispatch.expiry_date - decision_day).days if dispatch.expiry_date else None
        ),
        "validity_days": (
            (dispatch.expiry_date - dispatch.decision_date).days if dispatch.expiry_date else None
        ),
        "emergence": nursery.emergence_figures(store, tray_batch.id),
        "transplant_totals": nursery.transplant_totals(store, tray_batch.id),
        **on_batch,
        "timeline": timeline,
        "reading": reading,
    }


__all__ = [
    "batch_trace",
    "count_trace",
    "dispatch_trace",
    "hardening_trace",
    "protocol_trace",
    "transplant_trace",
]
