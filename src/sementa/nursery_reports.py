"""Nursery reports: what is stuck, what failed, what expires.

The core module records protocols, batches, counts,
transplants, hardening, and dispatches; these reports read
them back as nursery management. Four questions dominate the
morning walk. What is stuck -- sown batches owing verified
counts, pricking batches owing survival checks, hardening
batches owing their minimum days, ready batches owing a
decision, batches past their due date with seedlings going
leggy in cells. What the evidence says -- counts that failed
emergence, batches whose pooled emergence refuses pricking.
What the bench says -- cells occupied by tray kind, substrate
expiring before the next sowing. And what time is doing --
dispatch decisions expiring with seedlings still standing.

Reading the numbers honestly:

- Evidence is verified counts and survival-checked
  transplants only; recorded and superseded rows queue for
  attention but never carry a gate.
- Outcome counts read standing dispatches only; a superseded
  decision is history, not a second vote.
- Overdue and expiring are judged by date against today;
  status alone never hides a missed dispatch or stale
  substrate.
- Money is integer cents, stated per stream so batch fees,
  tray costs, count fees, and dispatch fees never blur.
- The census names every tray kind and status even at zero,
  so the grid's shape never changes between meetings.
"""

import collections
import datetime
import typing

from sementa import declarations, nursery, validation
from sementa.lots import get_lot
from sementa.store import Store

BatchPredicate = typing.Callable[[nursery.NurseryBatch, datetime.date], bool]


def nursery_census(store: Store) -> nursery.Row:
    """Batches by tray kind and status, every cell named at zero."""
    protocols = {row.id: row for row in nursery.list_protocols(store, limit=10000)}
    grid: dict[str, collections.Counter[str]] = {
        kind: collections.Counter() for kind in declarations.NURSERY_TRAY_KINDS
    }
    cells: collections.Counter[str] = collections.Counter()
    for tray_batch in nursery.list_batches(store, limit=10000):
        kind = protocols[tray_batch.protocol_id].tray_kind
        grid[kind][tray_batch.status] += 1
        if tray_batch.open:
            cells[kind] += tray_batch.cells_sown
    kind_rows = [
        {
            "tray_kind": kind,
            **{status: grid[kind][status] for status in declarations.NURSERY_BATCH_STATUSES},
            "total": sum(grid[kind].values()),
            "open_cells": cells[kind],
        }
        for kind in declarations.NURSERY_TRAY_KINDS
    ]
    return {
        "tray_kinds": kind_rows,
        "batches_by_status": {
            status: sum(grid[kind][status] for kind in grid)
            for status in declarations.NURSERY_BATCH_STATUSES
        },
        "protocols_by_status": store.grouped_counts("nursery_protocols", "status"),
        "protocols_by_purpose": store.grouped_counts("nursery_protocols", "purpose"),
        "counts_by_status": store.grouped_counts("nursery_counts", "status"),
        "counts_by_verdict": store.grouped_counts("nursery_counts", "verdict"),
        "transplants_by_status": store.grouped_counts("nursery_transplants", "status"),
        "hardening_by_status": store.grouped_counts("nursery_hardening", "status"),
        "dispatches_by_decision": store.grouped_counts("nursery_dispatches", "decision"),
        "dispatches_by_status": store.grouped_counts("nursery_dispatches", "status"),
    }


def _queue(
    store: Store, predicate: BatchPredicate, today: nursery.StatedDay, *, reverse_due: bool = False
) -> nursery.Rows:
    """Open batches matching a predicate, due-date ordered rows."""
    bench_day = validation.resolve_today(today)
    queue_rows: nursery.Rows = []
    for tray_batch in nursery.list_batches(store, limit=10000):
        if not tray_batch.open or not predicate(tray_batch, bench_day):
            continue
        row = nursery.batch_row(store, tray_batch)
        row["age_days"] = (bench_day - tray_batch.planned_date).days
        row["days_to_due"] = (tray_batch.due_date - bench_day).days
        queue_rows.append(row)
    queue_rows.sort(
        key=lambda row: (int(str(row["days_to_due"])), str(row["batch_code"])),
        reverse=reverse_due,
    )
    return queue_rows


def awaiting_counts(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Sown batches whose verified counts cannot yet prick."""
    return _queue(
        store,
        lambda tray_batch, _day: (
            tray_batch.status == "sown" and bool(nursery.pricking_blockers(store, tray_batch.id))
        ),
        today,
    )


def awaiting_pricking(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Sown batches cleared to prick, still sitting on the bench."""
    return _queue(
        store,
        lambda tray_batch, _day: (
            tray_batch.status == "sown" and not nursery.pricking_blockers(store, tray_batch.id)
        ),
        today,
    )


def awaiting_survival(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Pricking batches with transplants owing a survival check."""

    def owing(tray_batch: nursery.NurseryBatch, _day: datetime.date) -> bool:
        totals = nursery.transplant_totals(store, tray_batch.id)
        return tray_batch.status == "pricking" and (
            int(str(totals["unchecked_events"])) > 0 or int(str(totals["transplant_events"])) == 0
        )

    return _queue(store, owing, today)


def awaiting_hardening(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Batches in hardening, minimum days still running."""
    awaiting_hardening_rows = _queue(
        store, lambda tray_batch, _day: tray_batch.status == "hardening", today
    )
    for row in awaiting_hardening_rows:
        live = [
            item
            for item in nursery.batch_hardening(store, int(str(row["batch_id"])))
            if item.status == "under_way"
        ]
        row["hardening_started_date"] = live[0].started_date.isoformat() if live else None
        row["days_hardening"] = (
            (validation.resolve_today(today) - live[0].started_date).days if live else None
        )
        row["min_days"] = live[0].min_days if live else None
    return awaiting_hardening_rows


def awaiting_dispatch(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Ready batches whose dispatch gate passes: the decider's queue."""
    return _queue(
        store,
        lambda tray_batch, _day: (
            tray_batch.status == "ready" and not nursery.dispatch_blockers(store, tray_batch.id)
        ),
        today,
    )


def overdue_batches(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Open batches past their due date, longest overdue first."""
    return _queue(store, lambda tray_batch, day: tray_batch.due_date < day, today)


def unverified_counts(store: Store, *, today: nursery.StatedDay = None) -> nursery.Rows:
    """Recorded counts awaiting a second person, oldest first."""
    waiting_day = validation.resolve_today(today)
    unverified_rows = [
        {
            **nursery.count_identity(count, nursery.get_batch(store, count.batch_id).code),
            "age_days": (waiting_day - count.count_date).days,
            "cells_checked": count.cells_checked,
            "emergence_percent": count.emergence_percent,
            "abnormal_percent": count.abnormal_percent,
            "verdict": count.verdict,
            "failure_reasons": count.failure_reasons,
        }
        for count in nursery.list_counts(store, status="recorded", limit=10000)
    ]
    unverified_rows.sort(key=lambda row: (str(row["count_date"]), str(row["count_code"])))
    return unverified_rows


def failed_counts(store: Store) -> nursery.Rows:
    """Verified counts that failed, the standard missed named."""
    return [
        {
            **nursery.count_identity(count, nursery.get_batch(store, count.batch_id).code),
            **nursery.count_figures(count),
        }
        for count in nursery.list_counts(store, status="verified", verdict="fail", limit=10000)
    ]


def emergence_failures(store: Store) -> nursery.Rows:
    """Sown batches pooled emergence refuses, figures stated.

    A batch can land here with no single failed count: counts
    each passing their own snapshot while the pooled emergence
    or coverage still falls short, which is exactly the
    shortfall pooling exists to catch.
    """
    emergence_failures_rows: nursery.Rows = []
    for tray_batch in nursery.list_batches(store, status="sown", limit=10000):
        holds = nursery.pricking_blockers(store, tray_batch.id)
        if not holds:
            continue
        figures = nursery.emergence_figures(store, tray_batch.id)
        emergence_failures_rows.append(
            {
                "batch_code": tray_batch.code,
                "protocol_code": nursery.get_protocol(store, tray_batch.protocol_id).code,
                **nursery.figures_from(
                    figures,
                    "verified_counts",
                    "coverage_percent",
                    "emergence_percent",
                    "abnormal_percent",
                    "failed_counts",
                ),
                "blockers": holds,
            }
        )
    emergence_failures_rows.sort(key=lambda row: str(row["batch_code"]))
    return emergence_failures_rows


def expiring_substrate(
    store: Store, *, today: nursery.StatedDay = None, within_days: int | None = None
) -> nursery.Rows:
    """Open batches whose substrate expires inside the window.

    Expired substrate is included and reads negative days: it
    already refuses sowing, and the queue that hides it until
    a sowing stops has failed at its job.
    """
    substrate_day = validation.resolve_today(today)
    window = (
        declarations.NURSERY_SUBSTRATE_EXPIRY_WARNING_DAYS if within_days is None else within_days
    )
    horizon = substrate_day + datetime.timedelta(days=window)
    expiring_rows = [
        {
            "batch_id": tray_batch.id,
            "batch_code": tray_batch.code,
            "substrate_name": tray_batch.substrate_name,
            "status": tray_batch.status,
            "substrate_expiry_date": (
                tray_batch.substrate_expiry_date.isoformat()
                if tray_batch.substrate_expiry_date
                else ""
            ),
            "days_to_expiry": (
                (tray_batch.substrate_expiry_date - substrate_day).days
                if tray_batch.substrate_expiry_date
                else 0
            ),
            "grower": tray_batch.grower,
        }
        for tray_batch in nursery.list_batches(store, limit=10000)
        if tray_batch.open
        and tray_batch.substrate_expiry_date is not None
        and tray_batch.substrate_expiry_date <= horizon
    ]
    expiring_rows.sort(key=lambda row: str(row["substrate_expiry_date"]))
    return expiring_rows


def dispatch_outcomes(store: Store) -> nursery.Rows:
    """Standing dispatch decisions by kind, zeros named."""
    standing = [row for row in nursery.list_dispatches(store, limit=10000) if row.standing]
    tally = collections.Counter(row.decision for row in standing)
    return [
        {"decision": decision, "total": tally[decision]}
        for decision in declarations.NURSERY_DISPATCH_DECISIONS
    ]


def bench_occupancy(store: Store) -> nursery.Rows:
    """Open cells by bench location against protocol capacity.

    Capacity is the largest stated bench capacity among the
    protocols occupying the location, because benches are
    shared and the protocol that reserved the most space is
    the reservation the location must honour.
    """
    protocols = {row.id: row for row in nursery.list_protocols(store, limit=10000)}
    occupied: collections.Counter[str] = collections.Counter()
    batches: collections.Counter[str] = collections.Counter()
    capacity: dict[str, int] = {}
    for tray_batch in nursery.list_batches(store, limit=10000):
        if not tray_batch.open or tray_batch.status == "planned":
            continue
        location = tray_batch.bench_location or "unstated"
        occupied[location] += tray_batch.cells_sown
        batches[location] += 1
        capacity[location] = max(
            capacity.get(location, 0), protocols[tray_batch.protocol_id].bench_capacity_cells
        )
    return [
        {
            "bench_location": location,
            "open_batches": batches[location],
            "occupied_cells": occupied[location],
            "bench_capacity_cells": capacity[location],
            "occupancy_percent": validation.percent(occupied[location], capacity[location]),
        }
        for location in sorted(occupied)
    ]


def expiring_dispatches(
    store: Store, *, today: nursery.StatedDay = None, within_days: int | None = None
) -> nursery.Rows:
    """Standing dispatches expiring inside the window, soonest first."""
    lapse_day = validation.resolve_today(today)
    window = (
        declarations.NURSERY_DISPATCH_EXPIRY_WARNING_DAYS if within_days is None else within_days
    )
    horizon = lapse_day + datetime.timedelta(days=window)
    expiring_rows: nursery.Rows = []
    for dispatch in nursery.list_dispatches(store, limit=10000):
        if not dispatch.standing or dispatch.decision != "dispatch":
            continue
        if dispatch.expiry_date is None or dispatch.expiry_date > horizon:
            continue
        tray_batch = nursery.get_batch(store, dispatch.batch_id)
        expiring_rows.append(
            {
                "dispatch_code": dispatch.code,
                "batch_code": tray_batch.code,
                "recipient_name": dispatch.recipient_name,
                "quantity": dispatch.quantity,
                "expiry_date": dispatch.expiry_date.isoformat(),
                "days_to_expiry": (dispatch.expiry_date - lapse_day).days,
            }
        )
    expiring_rows.sort(key=lambda row: str(row["expiry_date"]))
    return expiring_rows


def cost_summary(store: Store) -> nursery.Row:
    """Nursery money in cents, stream by stream.

    Batch costs are the fee-plus-trays snapshots charged at
    planning, dispatch fees ride the batches that dispatched,
    count fees are the protocol rate times verified counts,
    and transplant costs are the destination snapshots. Each
    stream is stated as what it is so nobody mistakes an
    estimate for an invoice.
    """
    batches = nursery.list_batches(store, limit=10000)
    verified = nursery.list_counts(store, status="verified", limit=10000)
    transplants = nursery.list_transplants(store, limit=10000)

    def count_fee(batch_id: int) -> int:
        tray_batch = nursery.get_batch(store, batch_id)
        return nursery.get_protocol(store, tray_batch.protocol_id).count_fee_cents

    return {
        "batch_cost_cents": sum(row.cost_cents for row in batches),
        "batches_charged": len(batches),
        "trays_sown": sum(row.trays_sown for row in batches),
        "cells_sown": sum(row.cells_sown for row in batches),
        "count_fee_cents": sum(count_fee(row.batch_id) for row in verified),
        "verified_counts": len(verified),
        "transplant_cost_cents": sum(
            row.cost_cents for row in transplants if row.status != "superseded"
        ),
        "seedlings_moved": sum(
            row.seedlings_moved for row in transplants if row.status != "superseded"
        ),
    }


def protocol_summary(
    store: Store, protocol_id: int, *, today: nursery.StatedDay = None
) -> nursery.Row:
    """One protocol whole: geometry, blockers, batches, outcomes."""
    governing_protocol = nursery.get_protocol(store, protocol_id)
    batches = nursery.protocol_batches(store, protocol_id)
    return {
        "protocol": governing_protocol.as_dict(),
        "activation_blockers": nursery.protocol_blockers(store, protocol_id),
        "batches": len(batches),
        "open_batches": sum(1 for row in batches if row.open),
        "batches_by_status": {
            status: sum(1 for row in batches if row.status == status)
            for status in declarations.NURSERY_BATCH_STATUSES
        },
        "cells_sown": sum(row.cells_sown for row in batches),
        "dispatched_seedlings": sum(row.dispatched_count for row in batches),
        "batch_cost_cents": sum(row.cost_cents for row in batches),
        "as_of": validation.resolve_today(today).isoformat(),
    }


def batch_summary(store: Store, batch_id: int, *, today: nursery.StatedDay = None) -> nursery.Row:
    """One batch whole: counts to dispatch, gates stated."""
    summary_day = validation.resolve_today(today)
    tray_batch = nursery.get_batch(store, batch_id)
    lot = get_lot(store, tray_batch.seed_lot_id)
    return {
        **nursery.batch_row(store, tray_batch),
        "as_of": summary_day.isoformat(),
        "days_to_due": (tray_batch.due_date - summary_day).days,
        "seed_lot_status": lot.status,
        "counts": [item.as_dict() for item in nursery.batch_counts(store, batch_id)],
        "emergence": nursery.emergence_figures(store, batch_id),
        "transplants": [item.as_dict() for item in nursery.batch_transplants(store, batch_id)],
        "transplant_totals": nursery.transplant_totals(store, batch_id),
        "hardening": [item.as_dict() for item in nursery.batch_hardening(store, batch_id)],
        "dispatches": [item.as_dict() for item in nursery.batch_dispatches(store, batch_id)],
        "pricking_blockers": nursery.pricking_blockers(store, batch_id),
        "hardening_blockers": nursery.hardening_blockers(store, batch_id),
        "dispatch_blockers": nursery.dispatch_blockers(store, batch_id),
    }


def nursery_dashboard(store: Store, *, today: nursery.StatedDay = None) -> nursery.Row:
    """The nursery position, attention named, healthy stated."""
    dashboard_day = validation.resolve_today(today)
    overdue = overdue_batches(store, today=dashboard_day)
    unverified = unverified_counts(store, today=dashboard_day)
    failed = failed_counts(store)
    emergence = emergence_failures(store)
    expired_substrate = [
        row
        for row in expiring_substrate(store, today=dashboard_day)
        if int(str(row["days_to_expiry"])) < 0
    ]
    expired_dispatches = [
        row
        for row in expiring_dispatches(store, today=dashboard_day)
        if int(str(row["days_to_expiry"])) < 0
    ]
    attention = validation.attention_lines(
        (len(overdue), "{n} nursery batch(es) past their due date"),
        (len(unverified), "{n} germination count(s) awaiting verification"),
        (len(failed), "{n} verified count(s) failed emergence"),
        (len(emergence), "{n} sown batch(es) emergence refuses to prick"),
        (len(expired_substrate), "{n} open batch(es) on expired substrate"),
        (len(expired_dispatches), "{n} dispatch(es) expired still standing"),
    )
    return validation.dashboard(
        attention,
        dashboard_day=dashboard_day.isoformat(),
        census=nursery_census(store),
        awaiting_counts=len(awaiting_counts(store, today=dashboard_day)),
        awaiting_pricking=len(awaiting_pricking(store, today=dashboard_day)),
        awaiting_survival=len(awaiting_survival(store, today=dashboard_day)),
        awaiting_hardening=len(awaiting_hardening(store, today=dashboard_day)),
        awaiting_dispatch=len(awaiting_dispatch(store, today=dashboard_day)),
        overdue_batches=overdue,
        unverified_counts=len(unverified),
        emergence_failures=emergence,
        bench_occupancy=bench_occupancy(store),
        dispatch_outcomes=dispatch_outcomes(store),
        cost_summary=cost_summary(store),
    )


__all__ = [
    "awaiting_counts",
    "awaiting_dispatch",
    "awaiting_hardening",
    "awaiting_pricking",
    "awaiting_survival",
    "batch_summary",
    "bench_occupancy",
    "cost_summary",
    "dispatch_outcomes",
    "emergence_failures",
    "expiring_dispatches",
    "expiring_substrate",
    "failed_counts",
    "nursery_census",
    "nursery_dashboard",
    "overdue_batches",
    "protocol_summary",
    "unverified_counts",
]
