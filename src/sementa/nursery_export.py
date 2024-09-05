"""Nursery exports: flat registers a spreadsheet can audit.

Reports queue what demands action today; exports state the
whole register -- every protocol, batch, germination count,
transplant, hardening, and dispatch decision as one flat row
each -- for tracing a dispatched seedling back to the
protocol geometry, seed lot, bench, counts, pricking,
survival, hardening regime, decider, and checker behind it.
Each register carries its derived figures beside the stored
ones: a protocol's trays-on-bench and batch counts, a batch's
pooled emergence and survival, a count's occupied cells, a
transplant's net moved, a dispatch's validity span.

Export discipline:

- Rows are flat and total: no nested payloads, dates in ISO
  form, blanks where a figure does not exist yet, never the
  word None in a cell. Lists join with semicolons.
- Nothing is judged against today. An export taken twice from
  the same register is byte-identical; overdue and expiring
  queues live in reports.
- Draft and retired protocols, superseded counts, transplants,
  hardening records, and decisions stay in the register.
  Filtering to live work is the reader's pivot.
- Codes travel with every child row, so a merged printout
  stays attributable without joining tables.
- Column tuples match row key order exactly, register by
  register, so the CSV header and the JSON row never argue.
- CSV renders through guidance.render_csv, headers even when
  a register is empty. Money is integer cents in every cell.
"""

import collections

from sementa import declarations, guidance, nursery, validation
from sementa.lots import get_lot
from sementa.store import Store

_PROTOCOL_COLUMNS = tuple(
    [
        "protocol_id",
        "protocol_code",
        "tray_kind",
        "purpose",
        "bench_kind",
        "crop_name",
        "name",
        "cells_per_tray",
        "seeds_per_cell",
        "bench_capacity_cells",
        "trays_on_bench",
        "min_emergence_percent",
        "min_count_coverage_percent",
        "max_abnormal_percent",
        "germination_min_days",
        "germination_max_days",
        "min_survival_percent",
        "survival_check_days",
        "min_hardening_days",
        "dispatch_validity_days",
        "target_height_cm",
        "batch_fee_cents",
        "per_tray_cost_cents",
        "count_fee_cents",
        "dispatch_fee_cents",
        "status_reason",
        "status",
        "accepting",
        "batch_count",
        "open_batch_count",
        "dispatched_batch_count",
        "cells_sown_total",
        "notes",
    ]
)
_BATCH_COLUMNS = tuple(
    [
        "batch_id",
        "batch_code",
        "grower",
        "bench_location",
        "protocol_code",
        "tray_kind",
        "purpose",
        "bench_kind",
        "crop_name",
        "seed_lot_id",
        "seed_lot_code",
        "substrate_name",
        "substrate_expiry_date",
        "trays_sown",
        "cells_per_tray",
        "seeds_per_cell",
        "cells_sown",
        "seeds_sown",
        "planned_date",
        "due_date",
        "sown_date",
        "pricking_started_date",
        "hardening_started_date",
        "ready_date",
        "dispatched_date",
        "dispatched_count",
        "verified_counts",
        "coverage_percent",
        "emergence_percent",
        "abnormal_percent",
        "estimated_emerged_seedlings",
        "transplant_events",
        "seedlings_moved",
        "pots_filled",
        "survivors",
        "survival_percent",
        "hardened_seedlings",
        "days_hardened",
        "standing_dispatch_code",
        "standing_dispatch_decision",
        "standing_dispatch_expiry_date",
        "cost_cents",
        "status_reason",
        "status",
        "open",
        "notes",
    ]
)
_COUNT_COLUMNS = tuple(
    [
        "count_id",
        "count_code",
        "batch_code",
        "counted_by",
        "count_date",
        "protocol_code",
        "cells_checked",
        "cells_with_seedling",
        "empty_cells",
        "abnormal_cells",
        "occupied_cells",
        "emerged_seedlings",
        "emergence_percent",
        "abnormal_percent",
        "min_emergence_percent",
        "max_abnormal_percent",
        "passed",
        "verdict",
        "failure_reasons",
        "verified_by",
        "verified_date",
        "verification_lag_days",
        "notes",
        "status_reason",
        "status",
    ]
)
_TRANSPLANT_COLUMNS = tuple(
    [
        "transplant_id",
        "transplant_code",
        "batch_code",
        "transplanted_by",
        "transplant_date",
        "protocol_code",
        "destination_kind",
        "destination_location",
        "destination_capacity",
        "seedlings_moved",
        "pots_filled",
        "handling_losses",
        "net_moved",
        "survivors_count",
        "survival_percent",
        "checked_by",
        "checked_date",
        "check_lag_days",
        "cost_cents",
        "status_reason",
        "status",
        "survival_checked",
        "notes",
    ]
)
_HARDENING_COLUMNS = tuple(
    [
        "hardening_id",
        "hardening_code",
        "batch_code",
        "regime",
        "location",
        "started_by",
        "started_date",
        "protocol_code",
        "seedlings_in",
        "seedlings_out",
        "losses",
        "retention_percent",
        "min_days",
        "days_hardened",
        "finished_date",
        "checked_by",
        "cost_cents",
        "status_reason",
        "status",
        "completed",
        "notes",
    ]
)
_DISPATCH_COLUMNS = tuple(
    [
        "dispatch_id",
        "dispatch_code",
        "decision",
        "decided_by",
        "checked_by",
        "decision_date",
        "batch_code",
        "protocol_code",
        "grower",
        "recipient_name",
        "quantity",
        "expiry_date",
        "validity_days",
        "rationale",
        "status_reason",
        "status",
        "standing",
        "notes",
    ]
)


def _ordered(row: nursery.Row, columns: tuple[str, ...]) -> nursery.Row:
    """One register row rebuilt in its column order."""
    return {key: row[key] for key in columns}


def _blank(value: object) -> object:
    """None renders blank in a register cell, never as a word."""
    return "" if value is None else value


def protocol_register(store: Store) -> nursery.Rows:
    """Every protocol, geometry, bars, and child counts stated."""
    protocol_rows: nursery.Rows = []
    for source_protocol in nursery.list_protocols(store, limit=10000):
        batches = nursery.protocol_batches(store, source_protocol.id)
        protocol_rows.append(
            {
                "protocol_id": source_protocol.id,
                **nursery.protocol_identity(source_protocol),
                "name": source_protocol.name,
                **nursery.protocol_bars(source_protocol),
                "trays_on_bench": source_protocol.trays_on_bench,
                **nursery.standing(source_protocol.status, source_protocol.status_reason),
                "accepting": source_protocol.accepting,
                "batch_count": len(batches),
                "open_batch_count": sum(1 for row in batches if row.open),
                "dispatched_batch_count": sum(1 for row in batches if row.status == "dispatched"),
                "cells_sown_total": sum(row.cells_sown for row in batches),
                "notes": source_protocol.notes,
            }
        )
    # Column order is the contract: rebuild each row in it.
    return [_ordered(row, _PROTOCOL_COLUMNS) for row in protocol_rows]


def batch_register(store: Store) -> nursery.Rows:
    """Every batch flat, emergence to dispatch evidence stated.

    Pooled figures read blank until verified counts or checked
    transplants exist to compute them, never as invented zeros.
    """
    batch_rows: nursery.Rows = []
    for tray_batch in nursery.list_batches(store, limit=10000):
        source_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        figures = nursery.emergence_figures(store, tray_batch.id)
        totals = nursery.transplant_totals(store, tray_batch.id)
        record = nursery.completed_hardening(store, tray_batch.id)
        dispatch = nursery.standing_dispatch(store, tray_batch.id)
        row: nursery.Row = {
            "batch_id": tray_batch.id,
            **nursery.batch_identity(tray_batch),
            **nursery.protocol_identity(source_protocol),
            "seed_lot_id": tray_batch.seed_lot_id,
            "seed_lot_code": get_lot(store, tray_batch.seed_lot_id).code,
            "substrate_name": tray_batch.substrate_name,
            "substrate_expiry_date": (
                tray_batch.substrate_expiry_date.isoformat()
                if tray_batch.substrate_expiry_date
                else ""
            ),
            "trays_sown": tray_batch.trays_sown,
            "cells_per_tray": tray_batch.cells_per_tray,
            "seeds_per_cell": tray_batch.seeds_per_cell,
            "cells_sown": tray_batch.cells_sown,
            "seeds_sown": tray_batch.seeds_sown,
            "planned_date": tray_batch.planned_date.isoformat(),
            "due_date": tray_batch.due_date.isoformat(),
            "sown_date": tray_batch.sown_date.isoformat() if tray_batch.sown_date else "",
            "pricking_started_date": (
                tray_batch.pricking_started_date.isoformat()
                if tray_batch.pricking_started_date
                else ""
            ),
            "hardening_started_date": (
                tray_batch.hardening_started_date.isoformat()
                if tray_batch.hardening_started_date
                else ""
            ),
            "ready_date": tray_batch.ready_date.isoformat() if tray_batch.ready_date else "",
            "dispatched_date": (
                tray_batch.dispatched_date.isoformat() if tray_batch.dispatched_date else ""
            ),
            "dispatched_count": tray_batch.dispatched_count,
            "verified_counts": figures["verified_counts"],
            "coverage_percent": _blank(figures["coverage_percent"]),
            "emergence_percent": _blank(figures["emergence_percent"]),
            "abnormal_percent": _blank(figures["abnormal_percent"]),
            "estimated_emerged_seedlings": _blank(figures["estimated_emerged_seedlings"]),
            "transplant_events": totals["transplant_events"],
            "seedlings_moved": totals["seedlings_moved"],
            "pots_filled": totals["pots_filled"],
            "survivors": totals["survivors"],
            "survival_percent": _blank(totals["survival_percent"]),
            "hardened_seedlings": record.seedlings_out if record else 0,
            "days_hardened": record.days_hardened if record else "",
            "standing_dispatch_code": dispatch.code if dispatch else "",
            "standing_dispatch_decision": dispatch.decision if dispatch else "",
            "standing_dispatch_expiry_date": (
                dispatch.expiry_date.isoformat() if dispatch and dispatch.expiry_date else ""
            ),
            "cost_cents": tray_batch.cost_cents,
            **nursery.standing(tray_batch.status, tray_batch.status_reason),
            "open": tray_batch.open,
            "notes": tray_batch.notes,
        }
        batch_rows.append(_ordered(row, _BATCH_COLUMNS))
    return batch_rows


def count_register(store: Store) -> nursery.Rows:
    """Every germination count flat, partition beside its bars."""
    count_rows: nursery.Rows = []
    for count in nursery.list_counts(store, limit=10000):
        tray_batch = nursery.get_batch(store, count.batch_id)
        source_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        row: nursery.Row = {
            "count_id": count.id,
            **nursery.count_identity(count, tray_batch.code),
            "protocol_code": source_protocol.code,
            **nursery.count_figures(count),
            "occupied_cells": count.occupied_cells,
            "min_emergence_percent": count.min_emergence_percent,
            "max_abnormal_percent": count.max_abnormal_percent,
            "passed": count.passed,
            "verified_by": count.verified_by,
            "verified_date": (count.verified_date.isoformat() if count.verified_date else ""),
            "verification_lag_days": (
                (count.verified_date - count.count_date).days if count.verified_date else ""
            ),
            "notes": count.notes,
            **nursery.standing(count.status, count.status_reason),
        }
        count_rows.append(_ordered(row, _COUNT_COLUMNS))
    return count_rows


def transplant_register(store: Store) -> nursery.Rows:
    """Every pricking-out event flat, survival beside the move."""
    transplant_rows: nursery.Rows = []
    for transplant in nursery.list_transplants(store, limit=10000):
        tray_batch = nursery.get_batch(store, transplant.batch_id)
        source_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        row: nursery.Row = {
            "transplant_id": transplant.id,
            **nursery.transplant_identity(transplant, tray_batch.code),
            "protocol_code": source_protocol.code,
            **nursery.transplant_figures(transplant),
            "net_moved": transplant.net_moved,
            "checked_by": transplant.checked_by,
            "checked_date": (
                transplant.checked_date.isoformat() if transplant.checked_date else ""
            ),
            "check_lag_days": (
                (transplant.checked_date - transplant.transplant_date).days
                if transplant.checked_date
                else ""
            ),
            "cost_cents": transplant.cost_cents,
            **nursery.standing(transplant.status, transplant.status_reason),
            "survival_checked": transplant.survival_checked,
            "notes": transplant.notes,
        }
        transplant_rows.append(_ordered(row, _TRANSPLANT_COLUMNS))
    return transplant_rows


def hardening_register(store: Store) -> nursery.Rows:
    """Every hardening record flat, days beside the minimum."""
    hardening_rows: nursery.Rows = []
    for record in nursery.list_hardening(store, limit=10000):
        tray_batch = nursery.get_batch(store, record.batch_id)
        source_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        figures = nursery.hardening_figures(record)
        row: nursery.Row = {
            "hardening_id": record.id,
            **nursery.hardening_identity(record, tray_batch.code),
            "protocol_code": source_protocol.code,
            "seedlings_in": figures["seedlings_in"],
            "seedlings_out": figures["seedlings_out"],
            "losses": figures["losses"],
            "retention_percent": _blank(record.retention_percent),
            "min_days": figures["min_days"],
            "days_hardened": figures["days_hardened"],
            "finished_date": figures["finished_date"] or "",
            "checked_by": figures["checked_by"] or "",
            "cost_cents": record.cost_cents,
            **nursery.standing(record.status, record.status_reason),
            "completed": record.completed,
            "notes": record.notes,
        }
        hardening_rows.append(_ordered(row, _HARDENING_COLUMNS))
    return hardening_rows


def dispatch_register(store: Store) -> nursery.Rows:
    """Every dispatch decision flat, decider and checker stated."""
    dispatch_rows: nursery.Rows = []
    for dispatch in nursery.list_dispatches(store, limit=10000):
        tray_batch = nursery.get_batch(store, dispatch.batch_id)
        source_protocol = nursery.get_protocol(store, tray_batch.protocol_id)
        row: nursery.Row = {
            "dispatch_id": dispatch.id,
            **nursery.dispatch_identity(dispatch),
            "batch_code": tray_batch.code,
            "protocol_code": source_protocol.code,
            "grower": tray_batch.grower,
            "recipient_name": dispatch.recipient_name,
            "quantity": dispatch.quantity,
            "expiry_date": (dispatch.expiry_date.isoformat() if dispatch.expiry_date else ""),
            "validity_days": (
                (dispatch.expiry_date - dispatch.decision_date).days if dispatch.expiry_date else ""
            ),
            "rationale": dispatch.rationale,
            **nursery.standing(dispatch.status, dispatch.status_reason),
            "standing": dispatch.standing,
            "notes": dispatch.notes,
        }
        dispatch_rows.append(_ordered(row, _DISPATCH_COLUMNS))
    return dispatch_rows


def export_summary(store: Store) -> nursery.Row:
    """Register sizes, statuses, and totals for the bundle.

    The cover sheet states how many rows each register holds,
    where they stand, and the cells, seedlings, and cents the
    registers add up to, so a truncated file is caught by its
    own summary before anyone pivots it.
    """
    protocols = nursery.list_protocols(store, limit=10000)
    batches = nursery.list_batches(store, limit=10000)
    counts = nursery.list_counts(store, limit=10000)
    transplants = nursery.list_transplants(store, limit=10000)
    hardening = nursery.list_hardening(store, limit=10000)
    dispatches = nursery.list_dispatches(store, limit=10000)
    live_transplants = [row for row in transplants if row.status != "superseded"]
    by_tray = collections.Counter(row.tray_kind for row in protocols)
    by_destination = collections.Counter(row.destination_kind for row in live_transplants)
    return {
        "protocols": len(protocols),
        "protocols_by_status": validation.status_counts(
            declarations.NURSERY_PROTOCOL_STATUSES, protocols
        ),
        "protocols_by_tray_kind": {kind: by_tray[kind] for kind in declarations.NURSERY_TRAY_KINDS},
        "batches": len(batches),
        "batches_by_status": validation.status_counts(declarations.NURSERY_BATCH_STATUSES, batches),
        "trays_sown_total": sum(row.trays_sown for row in batches),
        "cells_sown_total": sum(row.cells_sown for row in batches),
        "seeds_sown_total": sum(row.seeds_sown for row in batches),
        "dispatched_seedlings_total": sum(row.dispatched_count for row in batches),
        "batch_cost_cents_total": sum(row.cost_cents for row in batches),
        "counts": len(counts),
        "counts_by_status": validation.status_counts(declarations.NURSERY_COUNT_STATUSES, counts),
        "counts_by_verdict": {
            verdict: sum(1 for row in counts if row.verdict == verdict)
            for verdict in declarations.NURSERY_VERDICTS
        },
        "cells_checked_total": sum(row.cells_checked for row in counts if row.status == "verified"),
        "transplants": len(transplants),
        "transplants_by_status": validation.status_counts(
            declarations.NURSERY_TRANSPLANT_STATUSES, transplants
        ),
        "transplants_by_destination": {
            kind: by_destination[kind] for kind in declarations.NURSERY_DESTINATION_KINDS
        },
        "seedlings_moved_total": sum(row.seedlings_moved for row in live_transplants),
        "survivors_total": sum(
            row.survivors_count for row in live_transplants if row.survival_checked
        ),
        "transplant_cost_cents_total": sum(row.cost_cents for row in live_transplants),
        "hardening": len(hardening),
        "hardening_by_status": validation.status_counts(
            declarations.NURSERY_HARDENING_STATUSES, hardening
        ),
        "dispatches": len(dispatches),
        "dispatches_by_status": validation.status_counts(
            declarations.NURSERY_DISPATCH_STATUSES, dispatches
        ),
        "dispatches_by_decision": {
            decision: sum(1 for row in dispatches if row.decision == decision)
            for decision in declarations.NURSERY_DISPATCH_DECISIONS
        },
    }


_REGISTERS = {
    "protocols": (_PROTOCOL_COLUMNS, protocol_register),
    "batches": (_BATCH_COLUMNS, batch_register),
    "counts": (_COUNT_COLUMNS, count_register),
    "transplants": (_TRANSPLANT_COLUMNS, transplant_register),
    "hardening": (_HARDENING_COLUMNS, hardening_register),
    "dispatches": (_DISPATCH_COLUMNS, dispatch_register),
}


def _csv(store: Store, name: str) -> str:
    columns, register = _REGISTERS[name]
    return guidance.render_csv(list(columns), register(store))


def protocols_csv(store: Store) -> str:
    """The protocol register as CSV, headers even when empty."""
    return _csv(store, "protocols")


def batches_csv(store: Store) -> str:
    """The batch register as CSV, headers even when empty."""
    return _csv(store, "batches")


def counts_csv(store: Store) -> str:
    """The count register as CSV, headers even when empty."""
    return _csv(store, "counts")


def transplants_csv(store: Store) -> str:
    """The transplant register as CSV, headers even when empty."""
    return _csv(store, "transplants")


def hardening_csv(store: Store) -> str:
    """The hardening register as CSV, headers even when empty."""
    return _csv(store, "hardening")


def dispatches_csv(store: Store) -> str:
    """The dispatch register as CSV, headers even when empty."""
    return _csv(store, "dispatches")


__all__ = [
    "batch_register",
    "batches_csv",
    "count_register",
    "counts_csv",
    "dispatch_register",
    "dispatches_csv",
    "export_summary",
    "hardening_csv",
    "hardening_register",
    "protocol_register",
    "protocols_csv",
    "transplant_register",
    "transplants_csv",
]
