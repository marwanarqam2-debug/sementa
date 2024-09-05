"""Nursery row shapes, built by picking named fields off records.

Every reader -- reports, exports, traces, plans -- wants the
same flat slices of a protocol, batch, count, transplant,
hardening, or dispatch, but not in the same order or company.
Rather than hand-writing a dict literal per slice, each shape
here is a field-name tuple and one picker walks it: dates
render ISO, blanks stay blank, and renaming a column breaks
exactly one tuple. The tuples are ordered for the reader who
meets them first -- identity before figures, the gate figures
before the money -- so a printed row reads as a sentence
about the plants, not as a table dump.
"""

from __future__ import annotations

import datetime
import typing

if typing.TYPE_CHECKING:
    from sementa.nursery import (
        NurseryBatch,
        NurseryCount,
        NurseryDispatch,
        NurseryHardening,
        NurseryProtocol,
        NurseryTransplant,
    )

RecordLike = typing.Any

# The shapes every nursery reader passes around: one flat row,
# a register of them, and a day the caller may leave unstated.
Row = dict[str, object]
Rows = list[Row]
StatedDay = datetime.date | None


def pick(record: RecordLike, fields: tuple[str, ...]) -> Row:
    """Named fields off one record, dates ISO, order preserved."""
    row: Row = {}
    for field in fields:
        value = getattr(record, field)
        row[field] = value.isoformat() if isinstance(value, datetime.date) else value
    return row


def prefixed(prefix: str, row: Row) -> Row:
    """One row with every key namespaced, for joined registers."""
    return {f"{prefix}_{key}": value for key, value in row.items()}


_PROTOCOL_IDENTITY = ("code", "tray_kind", "purpose", "bench_kind", "crop_name")
_BATCH_IDENTITY = ("code", "grower", "bench_location")
_COUNT_IDENTITY = ("code", "counted_by", "count_date")
_TRANSPLANT_IDENTITY = ("code", "transplanted_by", "transplant_date")
_HARDENING_IDENTITY = ("code", "regime", "location", "started_by", "started_date")
_DISPATCH_IDENTITY = ("code", "decision", "decided_by", "checked_by", "decision_date")


def protocol_identity(bench_protocol: NurseryProtocol) -> Row:
    """The protocol named the same way in every register."""
    row = pick(bench_protocol, _PROTOCOL_IDENTITY)
    row["protocol_code"] = row.pop("code")
    return {"protocol_code": row["protocol_code"], **row}


def batch_identity(tray_batch: NurseryBatch) -> Row:
    """One batch named with its grower and bench."""
    row = pick(tray_batch, _BATCH_IDENTITY)
    return {"batch_code": row.pop("code"), **row}


def count_identity(count: NurseryCount, batch_code: str) -> Row:
    """One germination count named with its batch."""
    row = pick(count, _COUNT_IDENTITY)
    return {"count_code": row.pop("code"), "batch_code": batch_code, **row}


def transplant_identity(transplant: NurseryTransplant, batch_code: str) -> Row:
    """One pricking-out event named with its batch."""
    row = pick(transplant, _TRANSPLANT_IDENTITY)
    return {"transplant_code": row.pop("code"), "batch_code": batch_code, **row}


def hardening_identity(hardening: NurseryHardening, batch_code: str) -> Row:
    """One hardening record named with its batch and regime."""
    row = pick(hardening, _HARDENING_IDENTITY)
    return {"hardening_code": row.pop("code"), "batch_code": batch_code, **row}


def dispatch_identity(dispatch: NurseryDispatch) -> Row:
    """One dispatch decision named with decider and checker."""
    row = pick(dispatch, _DISPATCH_IDENTITY)
    return {"dispatch_code": row.pop("code"), **row}


_PROTOCOL_BARS = tuple(
    [
        "cells_per_tray",
        "seeds_per_cell",
        "bench_capacity_cells",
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
    ]
)


def protocol_bars(bench_protocol: NurseryProtocol) -> Row:
    """Geometry, evidence bars, and fees as registers state them."""
    return pick(bench_protocol, _PROTOCOL_BARS)


def geometry_figures(trays: int, cells_per_tray: int, seeds_per_cell: int) -> Row:
    """Tray geometry expanded: cells, seed, and bench footprint.

    The three multiplications every nursery figure rests on,
    stated once so a batch row, a sowing preview, and a
    scenario can never disagree about what ten trays hold.
    """
    cells = trays * cells_per_tray
    return {
        "trays": trays,
        "cells_per_tray": cells_per_tray,
        "seeds_per_cell": seeds_per_cell,
        "cells": cells,
        "seeds": cells * seeds_per_cell,
    }


_COUNT_FIGURES = tuple(
    [
        "cells_checked",
        "cells_with_seedling",
        "empty_cells",
        "abnormal_cells",
        "emerged_seedlings",
        "emergence_percent",
        "abnormal_percent",
        "verdict",
        "failure_reasons",
    ]
)


def count_figures(count: NurseryCount) -> Row:
    """The cell partition and the verdict it earned."""
    return pick(count, _COUNT_FIGURES)


_TRANSPLANT_FIGURES = tuple(
    [
        "destination_kind",
        "destination_location",
        "destination_capacity",
        "seedlings_moved",
        "pots_filled",
        "handling_losses",
        "survivors_count",
        "survival_percent",
    ]
)


def transplant_figures(transplant: NurseryTransplant) -> Row:
    """Moved, potted, lost, and survived, in that order."""
    return pick(transplant, _TRANSPLANT_FIGURES)


_HARDENING_FIGURES = tuple(
    [
        "seedlings_in",
        "seedlings_out",
        "losses",
        "min_days",
        "days_hardened",
        "finished_date",
        "checked_by",
    ]
)


def hardening_figures(hardening: NurseryHardening) -> Row:
    """Seedlings in and out, days run against days owed."""
    row = pick(hardening, _HARDENING_FIGURES)
    row["finished_date"] = row["finished_date"] or None
    row["checked_by"] = row["checked_by"] or None
    return row


def standing(status: str, status_reason: str) -> Row:
    """Standing and its reason, closing every register row."""
    return {"status_reason": status_reason, "status": status}


def figures_from(source: Row, *keys: str) -> Row:
    """Named figures lifted from a computed summary dict."""
    return {key: source[key] for key in keys}


__all__ = [
    "Row",
    "Rows",
    "StatedDay",
    "batch_identity",
    "count_figures",
    "count_identity",
    "dispatch_identity",
    "figures_from",
    "geometry_figures",
    "hardening_figures",
    "hardening_identity",
    "pick",
    "prefixed",
    "protocol_bars",
    "protocol_identity",
    "standing",
    "transplant_figures",
    "transplant_identity",
]
