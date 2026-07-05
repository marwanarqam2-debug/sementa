"""Nursery planning: activations, counts, moves, dockets ahead.

Reports queue what demands action today and analysis reads the
shape of what already happened; planning argues from the same
records about what to do next -- which draft protocols are one
figure from activating, which batches to sow, count, prick,
harden, or decide before their due date rots, how many cells
still owe a verified count, where pricked seedlings can go,
which survival checks fall due, which ready batches a decider
can honestly take, and which standing dispatches lapse inside
a horizon with seedlings still standing. Nothing here writes:
a plan is a proposal the gated operations still judge when
staff act on it.

Reading the numbers honestly:

- Evidence is verified counts and checked survival, as
  everywhere else. A docket built on recorded counts would
  dispatch seedlings on evidence nobody verified, so plans
  say plainly which piece is missing.
- Every rate states its denominator. A share divides by the
  draft protocols, open batches, ready batches, or cells
  named beside it; where that base is zero the figure is
  None, never an invented infinity.
- Planning dates may sit in the future -- that is the point
  of a plan -- so due, substrate, and dispatch expiry dates
  are judged against the stated horizon's end, not only
  against today. Money stays in integer cents.
- People are never invented. A survival plan names who must
  *not* check (the transplanter), a docket names the grower a
  checker must not be, and a renewal plan names the decider
  and checker of record.
"""

import datetime
import math

from sementa import declarations, nursery, validation
from sementa.lots import get_lot
from sementa.store import Store


def _plan(
    reading: str,
    _rows: nursery.Rows,
    list_name: str,
    plan_day: datetime.date,
    denominators: nursery.Row,
    **extra: object,
) -> nursery.Row:
    """One plan payload: reading first, then the list it argues."""
    return {
        "reading": reading,
        list_name: _rows,
        "as_of": plan_day.isoformat(),
        "denominators": denominators,
        **extra,
    }


def _dated(tray_batch: nursery.NurseryBatch, day: datetime.date) -> nursery.Row:
    """Batch identity with its due date judged against a day."""
    return {
        "batch_id": tray_batch.id,
        "batch_code": tray_batch.code,
        "due_date": tray_batch.due_date.isoformat(),
        "days_to_due": (tray_batch.due_date - day).days,
    }


def _open_batches(store: Store) -> list[nursery.NurseryBatch]:
    return [row for row in nursery.list_batches(store, limit=10000) if row.open]


def protocol_activation_plan(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Draft protocols in activation order, blockers named.

    Ready drafts first -- geometry inside its tray kind's
    bands, bench holding a tray, windows coherent, exactly the
    activation gate -- then drafts by fewest blockers, so the
    protocol closest to honest is argued with first.
    """
    protocols = nursery.list_protocols(store, limit=10000)
    protocol_activation_rows: nursery.Rows = []
    for scheduled_protocol in protocols:
        if scheduled_protocol.status != "draft":
            continue
        protocol_activation_barriers = nursery.protocol_blockers(store, scheduled_protocol.id)
        protocol_activation_rows.append(
            {
                "protocol_id": scheduled_protocol.id,
                "protocol_code": scheduled_protocol.code,
                "name": scheduled_protocol.name,
                "tray_kind": scheduled_protocol.tray_kind,
                "purpose": scheduled_protocol.purpose,
                "crop_name": scheduled_protocol.crop_name,
                "cells_per_tray": scheduled_protocol.cells_per_tray,
                "seeds_per_cell": scheduled_protocol.seeds_per_cell,
                "bench_capacity_cells": scheduled_protocol.bench_capacity_cells,
                "trays_on_bench": scheduled_protocol.trays_on_bench,
                "ready": not protocol_activation_barriers,
                "blockers": protocol_activation_barriers,
                "next_step": (
                    "activate the protocol"
                    if not protocol_activation_barriers
                    else "settle the named holds before this protocol activates"
                ),
            }
        )
    protocol_activation_rows.sort(
        key=lambda row: (
            not bool(row["ready"]),
            len(row["blockers"]) if isinstance(row["blockers"], list) else 0,
            str(row["protocol_code"]),
        )
    )
    ready = sum(1 for row in protocol_activation_rows if row["ready"])
    return _plan(
        f"{ready} of {len(protocol_activation_rows)} draft protocol(s) could activate"
        " today; the rest owe geometry, bench capacity, or a"
        " coherent window, named per protocol",
        protocol_activation_rows,
        "activation_list",
        validation.resolve_today(today),
        {
            "protocols": len(protocols),
            "active_protocols": sum(1 for row in protocols if row.accepting),
            "draft_protocols": len(protocol_activation_rows),
        },
        draft_protocols=len(protocol_activation_rows),
        ready_protocols=ready,
    )


def batch_schedule_plan(
    store: Store, *, horizon_days: int = 30, today: nursery.StatedDay = None
) -> nursery.Row:
    """Open batches to move inside the horizon, next step named.

    Planned batches owe a sowing, sown batches owe counts or
    pricking, pricking batches owe survival checks, hardening
    batches owe their days, ready batches owe a decision,
    quarantined batches owe a resume or rejection. A batch
    whose substrate expires inside the horizon is flagged on
    its row, because scheduling a sowing past the bale's
    expiry is scheduling a refusal.
    """
    schedule_day = validation.resolve_today(today)
    horizon = schedule_day + datetime.timedelta(days=horizon_days)
    next_steps = {
        "planned": "sow the batch, lot and substrate rechecked",
        "sown": "verify the owed counts, then prick out",
        "pricking": "check survival, then start hardening",
        "hardening": "run the minimum days, then check the count out",
        "ready": "take the dispatch decision with a checker",
        "quarantined": "resume into the justified stage, or reject",
    }
    batch_schedule_rows: nursery.Rows = []
    for tray_batch in _open_batches(store):
        if tray_batch.due_date > horizon and tray_batch.planned_date > horizon:
            continue
        scheduled_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        batch_schedule_rows.append(
            {
                **_dated(tray_batch, schedule_day),
                "protocol_code": scheduled_protocol.code,
                "tray_kind": scheduled_protocol.tray_kind,
                "seed_lot_code": get_lot(store, tray_batch.seed_lot_id).code,
                "grower": tray_batch.grower,
                "status": tray_batch.status,
                "cells_sown": tray_batch.cells_sown,
                "planned_date": tray_batch.planned_date.isoformat(),
                "overdue": tray_batch.due_date < schedule_day,
                "substrate_expires_in_horizon": tray_batch.substrate_expiry_date is not None
                and tray_batch.substrate_expiry_date <= horizon,
                "next_step": next_steps[tray_batch.status],
            }
        )
    batch_schedule_rows.sort(key=lambda row: (int(str(row["days_to_due"])), str(row["batch_code"])))
    overdue = sum(1 for row in batch_schedule_rows if row["overdue"])
    return _plan(
        f"{len(batch_schedule_rows)} open batch(es) fall inside the {horizon_days}-day"
        f" horizon, {overdue} already overdue; work them in due-date"
        " order, sown batches first where emergence is waiting",
        batch_schedule_rows,
        "schedule",
        schedule_day,
        {"open_batches": len(_open_batches(store))},
        horizon_days=horizon_days,
        horizon_end=horizon.isoformat(),
        batches_in_horizon=len(batch_schedule_rows),
        overdue_batches=overdue,
    )


def count_coverage_plan(
    store: Store, *, cells_per_session: int = 500, today: nursery.StatedDay = None
) -> nursery.Row:
    """Cells sown batches still owe a verified count, batched.

    The shortfall is the protocol's coverage floor applied to
    sown cells, minus cells already verified; recorded but
    unverified counts are stated beside it, because verifying
    what exists is cheaper than counting again. Sessions round
    up: a part session still books the bench.
    """
    coverage_day = validation.resolve_today(today)
    per_session = max(1, cells_per_session)
    count_coverage_rows: nursery.Rows = []
    for tray_batch in _open_batches(store):
        if tray_batch.status != "sown":
            continue
        scheduled_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        figures = nursery.emergence_figures(store, tray_batch.id)
        owed_cells = math.ceil(
            scheduled_protocol.min_count_coverage_percent * tray_batch.cells_sown / 100.0
        )
        shortfall = max(0, owed_cells - int(str(figures["cells_checked"])))
        unverified = sum(
            1 for row in nursery.batch_counts(store, tray_batch.id) if row.status == "recorded"
        )
        if not shortfall and not unverified:
            continue
        count_coverage_rows.append(
            {
                **_dated(tray_batch, coverage_day),
                "protocol_code": scheduled_protocol.code,
                "cells_sown": tray_batch.cells_sown,
                "cells_checked": figures["cells_checked"],
                "coverage_percent": figures["coverage_percent"],
                "min_count_coverage_percent": scheduled_protocol.min_count_coverage_percent,
                "cells_owed": shortfall,
                "unverified_counts": unverified,
            }
        )
    count_coverage_rows.sort(key=lambda row: (int(str(row["days_to_due"])), str(row["batch_code"])))
    total_owed = sum(int(str(row["cells_owed"])) for row in count_coverage_rows)
    sessions = math.ceil(total_owed / per_session) if total_owed else 0
    return _plan(
        f"{total_owed} cell(s) owed a verified count across"
        f" {len(count_coverage_rows)} sown batch(es), {sessions} bench session(s)"
        " at the stated rate; verify recorded counts first where"
        " they already close the shortfall",
        count_coverage_rows,
        "count_list",
        coverage_day,
        {"sown_batches": sum(1 for row in _open_batches(store) if row.status == "sown")},
        cells_owed=total_owed,
        cells_per_session=per_session,
        sessions_needed=sessions,
    )


def transplant_capacity_plan(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Pricking batches: emerged seedlings still owing a pot.

    Remaining seedlings are the emergence estimate minus moved
    and losses; destination capacity already claimed is stated
    beside it, so the next move is planned against both the
    plants that exist and the pots that exist.
    """
    capacity_day = validation.resolve_today(today)
    transplant_capacity_rows: nursery.Rows = []
    for tray_batch in _open_batches(store):
        if tray_batch.status != "pricking":
            continue
        figures = nursery.emergence_figures(store, tray_batch.id)
        totals = nursery.transplant_totals(store, tray_batch.id)
        estimated = figures["estimated_emerged_seedlings"]
        claimed = int(str(totals["seedlings_moved"])) + int(str(totals["handling_losses"]))
        remaining = max(0, int(str(estimated)) - claimed) if estimated is not None else None
        capacity_claimed = sum(
            row.destination_capacity for row in nursery.live_transplants(store, tray_batch.id)
        )
        transplant_capacity_rows.append(
            {
                **_dated(tray_batch, capacity_day),
                "estimated_emerged_seedlings": estimated,
                "seedlings_moved": totals["seedlings_moved"],
                "handling_losses": totals["handling_losses"],
                "pots_filled": totals["pots_filled"],
                "seedlings_remaining": remaining,
                "destination_capacity_claimed": capacity_claimed,
                "next_step": "prick out the remaining seedlings"
                if remaining
                else "check survival, then harden",
            }
        )
    transplant_capacity_rows.sort(
        key=lambda row: (int(str(row["days_to_due"])), str(row["batch_code"]))
    )
    return _plan(
        f"{len(transplant_capacity_rows)} pricking batch(es) hold seedlings still owing"
        " a pot or a survival check; remaining counts divide by"
        " the emergence estimate, never by the sowing",
        transplant_capacity_rows,
        "transplant_list",
        capacity_day,
        {"pricking_batches": sum(1 for row in _open_batches(store) if row.status == "pricking")},
        seedlings_remaining=sum(
            int(str(row["seedlings_remaining"] or 0)) for row in transplant_capacity_rows
        ),
    )


def survival_check_plan(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Moved transplants in survival-check order, due first.

    Each row names the transplanter who must not check it and
    the earliest honest check date -- transplant date plus the
    protocol's settling days. Checks already due outrank
    checks still settling, because the first unblocks
    hardening and the second only waits.
    """
    survival_day = validation.resolve_today(today)
    survival_check_rows: nursery.Rows = []
    for transplant in nursery.list_transplants(store, status="moved", limit=10000):
        tray_batch = nursery.get_batch(store, transplant.batch_id)
        scheduled_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        earliest = transplant.transplant_date + datetime.timedelta(
            days=scheduled_protocol.survival_check_days
        )
        survival_check_rows.append(
            {
                "transplant_id": transplant.id,
                "transplant_code": transplant.code,
                "batch_code": tray_batch.code,
                "transplanted_by": transplant.transplanted_by,
                "must_not_check": transplant.transplanted_by,
                "transplant_date": transplant.transplant_date.isoformat(),
                "earliest_check_date": earliest.isoformat(),
                "check_due": earliest <= survival_day,
                "days_until_due": (earliest - survival_day).days,
                "net_moved": transplant.net_moved,
                "destination_kind": transplant.destination_kind,
            }
        )
    survival_check_rows.sort(
        key=lambda row: (
            not bool(row["check_due"]),
            str(row["earliest_check_date"]),
            str(row["transplant_code"]),
        )
    )
    due = sum(1 for row in survival_check_rows if row["check_due"])
    return _plan(
        f"{len(survival_check_rows)} transplant(s) await a survival check, {due}"
        " already due; the transplanter named on each row must"
        " not be the checker",
        survival_check_rows,
        "survival_queue",
        survival_day,
        {"moved_transplants": len(nursery.list_transplants(store, status="moved", limit=10000))},
        checks_awaiting=len(survival_check_rows),
        checks_due=due,
    )


def dispatch_docket_plan(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """Ready batches a decider can take, blockers named per batch.

    Ready batches first -- the full dispatch gate passing
    today -- then blocked batches by fewest blockers, so the
    docket reads as decisions owed, not as a wall of refusals.
    The grower is named on each row because the checker must
    not be them.
    """
    docket_day = validation.resolve_today(today)
    dispatch_docket_rows: nursery.Rows = []
    for tray_batch in _open_batches(store):
        if tray_batch.status != "ready":
            continue
        scheduled_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        dispatch_docket_barriers = nursery.dispatch_blockers(store, tray_batch.id)
        dispatch_docket_rows.append(
            {
                **_dated(tray_batch, docket_day),
                "protocol_code": scheduled_protocol.code,
                "purpose": scheduled_protocol.purpose,
                "grower": tray_batch.grower,
                "checker_must_not_be": tray_batch.grower,
                "hardened_seedlings": nursery.hardened_seedlings(store, tray_batch.id),
                "ready_date": tray_batch.ready_date.isoformat() if tray_batch.ready_date else None,
                "ready": not dispatch_docket_barriers,
                "blockers": dispatch_docket_barriers,
            }
        )
    dispatch_docket_rows.sort(
        key=lambda row: (
            not bool(row["ready"]),
            len(row["blockers"]) if isinstance(row["blockers"], list) else 0,
            int(str(row["days_to_due"])),
            str(row["batch_code"]),
        )
    )
    ready = sum(1 for row in dispatch_docket_rows if row["ready"])
    return _plan(
        f"{ready} of {len(dispatch_docket_rows)} ready batch(es) could be dispatched"
        " today; the rest name their blockers, and no checker may"
        " be the grower named on the row",
        dispatch_docket_rows,
        "docket",
        docket_day,
        {"open_batches": len(_open_batches(store))},
        ready_batches=len(dispatch_docket_rows),
        dispatchable_batches=ready,
    )


def dispatch_renewal_plan(
    store: Store,
    *,
    horizon_days: int = declarations.NURSERY_MAX_DISPATCH_VALIDITY_DAYS,
    today: nursery.StatedDay = None,
) -> nursery.Row:
    """Standing dispatches lapsing inside the horizon, soonest first.

    Expired dispatches are included and read negative days:
    seedlings still stand under a decision that no longer
    stands, and re-evidence -- a fresh checked decision -- is
    the only renewal there is. Decider and checker of record
    travel with each row.
    """
    renewal_day = validation.resolve_today(today)
    horizon = renewal_day + datetime.timedelta(days=horizon_days)
    standing = [row for row in nursery.list_dispatches(store, limit=10000) if row.standing]
    dispatch_renewal_rows: nursery.Rows = []
    for dispatch in standing:
        if dispatch.decision != "dispatch" or dispatch.expiry_date is None:
            continue
        if dispatch.expiry_date > horizon:
            continue
        tray_batch = nursery.get_batch(store, dispatch.batch_id)
        dispatch_renewal_rows.append(
            {
                "dispatch_id": dispatch.id,
                "dispatch_code": dispatch.code,
                "batch_code": tray_batch.code,
                "recipient_name": dispatch.recipient_name,
                "quantity": dispatch.quantity,
                "decided_by": dispatch.decided_by,
                "checked_by": dispatch.checked_by,
                "decision_date": dispatch.decision_date.isoformat(),
                "expiry_date": dispatch.expiry_date.isoformat(),
                "days_to_expiry": (dispatch.expiry_date - renewal_day).days,
                "expired": dispatch.expiry_date < renewal_day,
                "next_step": (
                    "fresh checked decision before seedlings move"
                    if dispatch.expiry_date < renewal_day
                    else "plant before expiry, or re-decide"
                ),
            }
        )
    dispatch_renewal_rows.sort(key=lambda row: str(row["expiry_date"]))
    expired = sum(1 for row in dispatch_renewal_rows if row["expired"])
    return _plan(
        f"{len(dispatch_renewal_rows)} standing dispatch(es) lapse inside the"
        f" {horizon_days}-day horizon; seedlings moved after expiry"
        " travel on evidence nobody stands behind",
        dispatch_renewal_rows,
        "renewal_list",
        renewal_day,
        {"standing_dispatches": sum(1 for row in standing if row.decision == "dispatch")},
        horizon_days=horizon_days,
        horizon_end=horizon.isoformat(),
        dispatches_in_horizon=len(dispatch_renewal_rows),
        expired_dispatches=expired,
        quantity_in_horizon=sum(int(str(row["quantity"])) for row in dispatch_renewal_rows),
    )


__all__ = [
    "batch_schedule_plan",
    "count_coverage_plan",
    "dispatch_docket_plan",
    "dispatch_renewal_plan",
    "protocol_activation_plan",
    "survival_check_plan",
    "transplant_capacity_plan",
]
