"""Nursery transplant production: trays, counts, pricking, dispatch.

A seed bank that only stores seed eventually has to grow it.
This module is the growing: a protocol fixes the tray
geometry and the evidence bars, a batch sows one seed lot
into trays on a germination bench, counts partition checked
cells into healthy, empty, and abnormal, seedlings are
pricked out into pots and their survival checked days later,
the survivors harden off for a stated minimum of days, and a
dispatch decision -- checked by a second person who is
neither the decider nor the grower -- sends a stated quantity
to a recipient before the decision expires. Seedlings are
perishable in a way stored seed is not, so every stage carries
a date and the dispatch carries an expiry.

The gates, in the order seedlings meet them:

- Geometry before seed. Cells sown is trays times cells per
  tray; seed sown is cells times seeds per cell; both are
  checked against the bench capacity the protocol states and
  the seed the lot actually holds. A batch may not promise
  bench space or seed that does not exist.
- Emergence is counted, not assumed. A count partitions the
  cells it checked, states emerged seedlings inside the
  arithmetic the partition allows, and is verified by a second
  person. Pricking out waits for verified counts covering a
  stated share of the sown cells at or above the emergence
  floor and at or below the abnormal ceiling.
- Pricking out is bounded by emergence. Seedlings moved plus
  handling losses may not exceed the emerged seedlings the
  verified counts estimate, pots filled may not exceed
  seedlings moved or the destination's stated capacity, and
  survival is checked after the protocol's settling days by
  someone other than the hands that moved them.
- Hardening is days, not intentions. Seedlings spend at
  least the protocol's minimum days under a stated regime,
  the count out is checked by a second person, and retention
  through hardening clears the same survival floor.
- Dispatch is a second person and a quantity. The checker is
  neither decider nor grower, the quantity dispatched may not
  exceed the hardened seedlings on record, and the decision
  expires inside the protocol's validity window.
- Money is integer cents: protocol batch, per-tray, count,
  and dispatch fees, batch and event cost snapshots. No float
  money anywhere.
- Sowing records seed committed to trays; this module never
  edits seed_lots inventory. The quantity adjustment stays
  with the lots module and its audit.
"""

import datetime
import math
import typing
from collections.abc import Callable

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import SeedLot, get_lot
from sementa.nursery_rows import Row as Row
from sementa.nursery_rows import Rows as Rows
from sementa.nursery_rows import StatedDay as StatedDay
from sementa.nursery_rows import batch_identity as batch_identity
from sementa.nursery_rows import count_figures as count_figures
from sementa.nursery_rows import count_identity as count_identity
from sementa.nursery_rows import dispatch_identity as dispatch_identity
from sementa.nursery_rows import figures_from as figures_from
from sementa.nursery_rows import geometry_figures as geometry_figures
from sementa.nursery_rows import hardening_figures as hardening_figures
from sementa.nursery_rows import hardening_identity as hardening_identity
from sementa.nursery_rows import protocol_bars as protocol_bars
from sementa.nursery_rows import protocol_identity as protocol_identity
from sementa.nursery_rows import standing as standing
from sementa.nursery_rows import transplant_figures as transplant_figures
from sementa.nursery_rows import transplant_identity as transplant_identity
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.store import make_transition as _transition_for
from sementa.store import transactional as _atomic
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class NurseryProtocol(TimestampedRecord):
    """Tray geometry and evidence bars, frozen once active."""

    code: str
    name: str
    crop_name: str
    tray_kind: str
    purpose: str
    bench_kind: str
    cells_per_tray: int
    seeds_per_cell: int
    bench_capacity_cells: int
    min_emergence_percent: float
    min_count_coverage_percent: float
    max_abnormal_percent: float
    germination_min_days: int
    germination_max_days: int
    min_survival_percent: float
    survival_check_days: int
    min_hardening_days: int
    dispatch_validity_days: int
    target_height_cm: float
    batch_fee_cents: int
    per_tray_cost_cents: int
    count_fee_cents: int
    dispatch_fee_cents: int
    notes: str
    status_reason: str
    status: str

    @property
    def accepting(self) -> bool:
        """Active: new batches may be planned against it."""
        return self.status == "active"

    @property
    def trays_on_bench(self) -> int:
        """Whole trays the stated bench capacity holds."""
        if self.bench_capacity_cells <= 0 or self.cells_per_tray <= 0:
            return 0
        return self.bench_capacity_cells // self.cells_per_tray

    DERIVED = ("accepting", "trays_on_bench")


class NurseryBatch(TimestampedRecord):
    """One sowing of one lot, bench to dispatch."""

    code: str
    protocol_id: int
    seed_lot_id: int
    grower: str
    bench_location: str
    substrate_name: str
    substrate_expiry_date: datetime.date | None
    trays_sown: int
    cells_per_tray: int
    seeds_per_cell: int
    cells_sown: int
    seeds_sown: int
    planned_date: datetime.date
    due_date: datetime.date
    sown_date: datetime.date | None
    pricking_started_date: datetime.date | None
    hardening_started_date: datetime.date | None
    ready_date: datetime.date | None
    dispatched_date: datetime.date | None
    cost_cents: int
    dispatched_count: int
    status: str
    notes: str
    status_reason: str

    @property
    def open(self) -> bool:
        """Planned to quarantined: still owed an ending."""
        return self.status in declarations.NURSERY_BATCH_OPEN_STATUSES

    @property
    def substrate_expired_on(self) -> Callable[[datetime.date], bool]:
        """Predicate: substrate past expiry on a stated day."""

        def check(day: datetime.date) -> bool:
            return self.substrate_expiry_date is not None and self.substrate_expiry_date < day

        return check

    DERIVED = ("open",)


class NurseryCount(TimestampedRecord):
    """One germination count: a partition of checked cells."""

    code: str
    batch_id: int
    counted_by: str
    count_date: datetime.date
    cells_checked: int
    cells_with_seedling: int
    empty_cells: int
    abnormal_cells: int
    emerged_seedlings: int
    emergence_percent: float
    abnormal_percent: float
    min_emergence_percent: float
    max_abnormal_percent: float
    verdict: str
    failure_reasons: str
    verified_date: datetime.date | None
    verified_by: str
    notes: str
    status: str
    status_reason: str

    @property
    def passed(self) -> bool:
        return self.verdict == "pass"

    @property
    def occupied_cells(self) -> int:
        """Cells holding a seedling, healthy or abnormal."""
        return self.cells_with_seedling + self.abnormal_cells

    DERIVED = ("passed", "occupied_cells")


class NurseryTransplant(TimestampedRecord):
    """One pricking-out move and its survival check."""

    code: str
    batch_id: int
    transplanted_by: str
    transplant_date: datetime.date
    destination_kind: str
    destination_location: str
    destination_capacity: int
    seedlings_moved: int
    pots_filled: int
    handling_losses: int
    survivors_count: int
    survival_percent: float
    checked_date: datetime.date | None
    checked_by: str
    cost_cents: int
    status_reason: str
    notes: str
    status: str

    @property
    def survival_checked(self) -> bool:
        return self.status == "survival_checked"

    @property
    def net_moved(self) -> int:
        """Seedlings that reached a pot alive on the day."""
        return self.seedlings_moved - self.handling_losses

    DERIVED = ("survival_checked", "net_moved")


class NurseryHardening(TimestampedRecord):
    """One hardening-off run under a stated regime."""

    code: str
    batch_id: int
    regime: str
    location: str
    started_by: str
    started_date: datetime.date
    finished_date: datetime.date | None
    checked_by: str
    seedlings_in: int
    seedlings_out: int
    losses: int
    min_days: int
    days_hardened: int
    status: str
    cost_cents: int
    notes: str
    status_reason: str

    @property
    def completed(self) -> bool:
        return self.status == "completed"

    @property
    def retention_percent(self) -> float | None:
        """Share of seedlings in that came out, once completed."""
        if not self.completed or self.seedlings_in <= 0:
            return None
        return round(100.0 * self.seedlings_out / self.seedlings_in, 2)

    DERIVED = ("completed", "retention_percent")


class NurseryDispatch(TimestampedRecord):
    """Dispatch, hold, or reject -- checked by a second person."""

    code: str
    batch_id: int
    decision: str
    decided_by: str
    checked_by: str
    decision_date: datetime.date
    expiry_date: datetime.date | None
    quantity: int
    recipient_name: str
    status_reason: str
    rationale: str
    notes: str
    status: str

    @property
    def standing(self) -> bool:
        return self.status == "issued"

    DERIVED = ("standing",)


# Accessors are built from one registry table: table, label,
# record type, ordering, and filter spec per entity. The
# registry is the only place the six shapes are stated side by
# side, so a filter vocabulary typo fails at import for every
# entity at once rather than one lister at a time.
_EntitySpec = tuple[str, str, type[typing.Any], str, str]
_ENTITY_SPECS: dict[str, _EntitySpec] = {
    "protocol": (
        "nursery_protocols",
        "nursery protocol",
        NurseryProtocol,
        "code, id",
        "status@NURSERY_PROTOCOL_STATUSES tray_kind@NURSERY_TRAY_KINDS"
        " purpose@NURSERY_PURPOSES crop_name",
    ),
    "batch": (
        "nursery_batches",
        "nursery batch",
        NurseryBatch,
        "planned_date, code, id",
        "status@NURSERY_BATCH_STATUSES protocol_id seed_lot_id grower",
    ),
    "count": (
        "nursery_counts",
        "germination count",
        NurseryCount,
        "count_date, code, id",
        "status@NURSERY_COUNT_STATUSES verdict@NURSERY_VERDICTS" " batch_id counted_by",
    ),
    "transplant": (
        "nursery_transplants",
        "nursery transplant",
        NurseryTransplant,
        "transplant_date, code, id",
        "status@NURSERY_TRANSPLANT_STATUSES batch_id"
        " destination_kind@NURSERY_DESTINATION_KINDS transplanted_by",
    ),
    "hardening": (
        "nursery_hardening",
        "nursery hardening",
        NurseryHardening,
        "started_date, code, id",
        "status@NURSERY_HARDENING_STATUSES batch_id" " regime@NURSERY_HARDENING_REGIMES",
    ),
    "dispatch": (
        "nursery_dispatches",
        "nursery dispatch",
        NurseryDispatch,
        "decision_date, code, id",
        "status@NURSERY_DISPATCH_STATUSES"
        " decision@NURSERY_DISPATCH_DECISIONS batch_id decided_by",
    ),
}

_TRANSITION_TABLES: dict[str, dict[str, tuple[str, ...]]] = {
    key: getattr(declarations, f"NURSERY_{key.upper()}_TRANSITIONS") for key in _ENTITY_SPECS
}


def _accessors(
    key: str,
) -> tuple[
    Callable[[Store, int], typing.Any],
    Callable[[Store, str], typing.Any],
    Callable[..., list[typing.Any]],
]:
    table, label, record_type, order_by, filter_spec = _ENTITY_SPECS[key]
    return (
        make_getter(table, label, record_type),
        make_code_getter(table, label, record_type),
        make_lister(table, record_type, order_by, filter_spec),
    )


get_protocol, get_protocol_by_code, list_protocols = typing.cast(
    tuple[
        Callable[[Store, int], NurseryProtocol],
        Callable[[Store, str], NurseryProtocol],
        Callable[..., list[NurseryProtocol]],
    ],
    _accessors("protocol"),
)

get_batch, get_batch_by_code, list_batches = typing.cast(
    tuple[
        Callable[[Store, int], NurseryBatch],
        Callable[[Store, str], NurseryBatch],
        Callable[..., list[NurseryBatch]],
    ],
    _accessors("batch"),
)

get_count, get_count_by_code, list_counts = typing.cast(
    tuple[
        Callable[[Store, int], NurseryCount],
        Callable[[Store, str], NurseryCount],
        Callable[..., list[NurseryCount]],
    ],
    _accessors("count"),
)

get_transplant, get_transplant_by_code, list_transplants = typing.cast(
    tuple[
        Callable[[Store, int], NurseryTransplant],
        Callable[[Store, str], NurseryTransplant],
        Callable[..., list[NurseryTransplant]],
    ],
    _accessors("transplant"),
)

get_hardening, get_hardening_by_code, list_hardening = typing.cast(
    tuple[
        Callable[[Store, int], NurseryHardening],
        Callable[[Store, str], NurseryHardening],
        Callable[..., list[NurseryHardening]],
    ],
    _accessors("hardening"),
)

get_dispatch, get_dispatch_by_code, list_dispatches = typing.cast(
    tuple[
        Callable[[Store, int], NurseryDispatch],
        Callable[[Store, str], NurseryDispatch],
        Callable[..., list[NurseryDispatch]],
    ],
    _accessors("dispatch"),
)


def _child_lister(child: str, parent: str, foreign_key: str, order_by: str) -> typing.Any:
    """Child rows of one nursery record, from the registry specs."""
    child_table, child_type = _ENTITY_SPECS[child][0], _ENTITY_SPECS[child][2]
    parent_table, parent_label = _ENTITY_SPECS[parent][0], _ENTITY_SPECS[parent][1]
    return make_child_lister(
        child_table, child_type, parent_table, parent_label, foreign_key, order_by
    )


protocol_batches = _child_lister("batch", "protocol", "protocol_id", "planned_date, id")
batch_counts = _child_lister("count", "batch", "batch_id", "count_date, id")
batch_transplants = _child_lister("transplant", "batch", "batch_id", "transplant_date, id")
batch_hardening = _child_lister("hardening", "batch", "batch_id", "started_date, id")
batch_dispatches = _child_lister("dispatch", "batch", "batch_id", "decision_date, id")

_GETTERS: dict[str, Callable[[Store, int], typing.Any]] = {
    "protocol": get_protocol,
    "batch": get_batch,
    "count": get_count,
    "transplant": get_transplant,
    "hardening": get_hardening,
    "dispatch": get_dispatch,
}

_MOVERS: dict[str, Callable[..., typing.Any]] = {
    key: _transition_for(
        _ENTITY_SPECS[key][0],
        _TRANSITION_TABLES[key],
        _ENTITY_SPECS[key][1],
        f"nursery_{key}",
        _GETTERS[key],
    )
    for key in _ENTITY_SPECS
}


_RecordT = typing.TypeVar("_RecordT")


class _NotedRecord(typing.Protocol):
    """A nursery record carrying free-text notes."""

    notes: str


_NotedT = typing.TypeVar("_NotedT", bound=_NotedRecord)


def _move(
    key: str,
    store: Store,
    record: _RecordT,
    target: str,
    *,
    action: str,
    detail: str,
    extra: Row | None = None,
) -> _RecordT:
    """One lifecycle move through the entity's transition table."""
    moved = _MOVERS[key](store, record, target, action=action, detail=detail, extra=extra or {})
    return typing.cast(_RecordT, moved)


def _refuse(holds: list[str]) -> None:
    """Refuse with every named blocker, joined for the caller."""
    if holds:
        raise RuleRefusedError("; ".join(holds))


def _turn_away(message: str) -> typing.NoReturn:
    """Refuse one named gate, in the nursery's own words."""
    raise RuleRefusedError(message)


def _opening(status: str, notes: str) -> Row:
    """A fresh record's standing: stated status, no reason yet."""
    return {
        "status": status,
        "status_reason": "",
        "notes": validation.optional_text("notes", notes),
    }


def _plant_record(key: str, store: Store, code: str, stated: Row, event: str) -> int:
    """Create one coded nursery record under its registry spec."""
    table, label = _ENTITY_SPECS[key][0], _ENTITY_SPECS[key][1]
    return store.create_coded_record(table, code, stated, label, event, f"nursery_{key}")


def protocol_blockers(store: Store, protocol_id: int) -> list[str]:
    """Why this protocol cannot activate yet, every gate named.

    Shared by activation and its preview, so a preview that
    says ready and an activation that refuses is a bug in one
    of them, never an opinion. The checks are cross-field:
    geometry against its tray kind's bands, bench capacity
    against one tray, the germination window against itself,
    and a stated height where a buyer is promised one.
    """
    draft_protocol = get_protocol(store, protocol_id)
    protocol_holds: list[str] = []
    if draft_protocol.status != "draft":
        protocol_holds.append(
            f"protocol {draft_protocol.code} is {draft_protocol.status};"
            " only a draft protocol activates"
        )
    low, high = declarations.NURSERY_CELL_RANGES[draft_protocol.tray_kind]
    if not low <= draft_protocol.cells_per_tray <= high:
        protocol_holds.append(
            f"{draft_protocol.cells_per_tray} cells per tray sits outside the"
            f" {draft_protocol.tray_kind} band {low}-{high}; the kind and the"
            " geometry disagree about what is being sown into"
        )
    ceiling = declarations.NURSERY_MAX_SEEDS_PER_CELL[draft_protocol.tray_kind]
    if draft_protocol.seeds_per_cell > ceiling:
        protocol_holds.append(
            f"{draft_protocol.seeds_per_cell} seeds per cell exceeds the"
            f" {draft_protocol.tray_kind} ceiling of {ceiling}; the surplus"
            " is thinning work and tangled roots, not insurance"
        )
    if draft_protocol.bench_capacity_cells <= 0:
        protocol_holds.append(
            f"protocol {draft_protocol.code} states no bench capacity;"
            " bench space is reserved in cells, not in optimism"
        )
    elif draft_protocol.bench_capacity_cells < draft_protocol.cells_per_tray:
        protocol_holds.append(
            f"bench capacity {draft_protocol.bench_capacity_cells} cells holds"
            f" less than one {draft_protocol.cells_per_tray}-cell tray;"
            " a bench that fits no tray fits no batch"
        )
    if draft_protocol.germination_max_days < draft_protocol.germination_min_days:
        protocol_holds.append(
            f"germination window {draft_protocol.germination_min_days}-"
            f"{draft_protocol.germination_max_days} days ends before it starts"
        )
    if draft_protocol.purpose == "commercial_dispatch" and draft_protocol.target_height_cm <= 0:
        protocol_holds.append(
            f"protocol {draft_protocol.code} is commercial_dispatch with no"
            " target height; a buyer is promised a plant of a size"
        )
    if draft_protocol.min_count_coverage_percent <= 0:
        protocol_holds.append(
            "count coverage floor is zero; pricking out on no counted"
            " cells is emergence by assertion"
        )
    return protocol_holds


def seed_supply_blockers(store: Store, lot: SeedLot, seeds_needed: int) -> list[str]:
    """Why one seed lot cannot sow this geometry, named.

    Usable means the lots module still calls the lot live, seed
    is still counted in it, its accession has not been
    deaccessioned under it, and the counted seed covers the
    trays-times-cells-times-seeds arithmetic. Shared by batch
    planning, sowing, and previews so the three cannot disagree.
    """
    seed_supply_holds: list[str] = []
    if lot.status not in declarations.NURSERY_USABLE_LOT_STATUSES:
        seed_supply_holds.append(f"lot {lot.code} is {lot.status}; only a live lot can be sown")
    if lot.quantity_seeds <= 0:
        seed_supply_holds.append(f"lot {lot.code} holds no seed; sowing nothing grows nothing")
    elif seeds_needed > lot.quantity_seeds:
        seed_supply_holds.append(
            f"geometry needs {seeds_needed} seeds but lot {lot.code}"
            f" holds {lot.quantity_seeds}; trays do not multiply seed"
        )
    accession = store.fetch_one(
        "SELECT number, status FROM accessions WHERE id = ?", (lot.accession_id,)
    )
    if accession is not None and str(accession["status"]) == "deaccessioned":
        seed_supply_holds.append(
            f"lot {lot.code} belongs to deaccessioned accession {accession['number']}"
        )
    return seed_supply_holds


def bench_blockers(bench_protocol: NurseryProtocol, trays: int) -> list[str]:
    """Why this many trays do not fit the protocol's bench."""
    cells = trays * bench_protocol.cells_per_tray
    if cells <= bench_protocol.bench_capacity_cells:
        return []
    return [
        f"{trays} tray(s) occupy {cells} cells against a bench capacity"
        f" of {bench_protocol.bench_capacity_cells} cells"
        f" ({bench_protocol.trays_on_bench} whole tray(s));"
        " bench space is finite however the sowing is labelled"
    ]


def live_counts(store: Store, batch_id: int) -> list[NurseryCount]:
    """Counts still standing: superseded recounts are history."""
    return [row for row in batch_counts(store, batch_id) if row.status != "superseded"]


def verified_counts(store: Store, batch_id: int) -> list[NurseryCount]:
    """Verified counts: the evidence the gates may lean on."""
    return [row for row in batch_counts(store, batch_id) if row.status == "verified"]


def emergence_figures(store: Store, batch_id: int) -> Row:
    """Verified emergence pooled over checked cells, stated whole.

    Pooling divides total emerged seedlings by total seed in
    checked cells -- never an average of percentages, which
    would let a ten-cell count outvote a thousand-cell one.
    Coverage divides checked cells by sown cells. The estimate
    scales pooled emergence to the whole sowing and is the
    ceiling pricking-out is bounded by.
    """
    tray_batch = get_batch(store, batch_id)
    counted_protocol = get_protocol(store, tray_batch.protocol_id)
    counts = verified_counts(store, batch_id)
    checked = sum(row.cells_checked for row in counts)
    emerged = sum(row.emerged_seedlings for row in counts)
    abnormal = sum(row.abnormal_cells for row in counts)
    seed_in_checked = checked * tray_batch.seeds_per_cell
    emergence = round(100.0 * emerged / seed_in_checked, 2) if seed_in_checked else None
    return {
        "batch_code": tray_batch.code,
        "verified_counts": len(counts),
        "cells_checked": checked,
        "cells_sown": tray_batch.cells_sown,
        "coverage_percent": (
            round(100.0 * checked / tray_batch.cells_sown, 2) if tray_batch.cells_sown else None
        ),
        "min_count_coverage_percent": counted_protocol.min_count_coverage_percent,
        "emerged_seedlings": emerged,
        "seed_in_checked_cells": seed_in_checked,
        "emergence_percent": emergence,
        "min_emergence_percent": counted_protocol.min_emergence_percent,
        "abnormal_cells": abnormal,
        "abnormal_percent": round(100.0 * abnormal / checked, 2) if checked else None,
        "max_abnormal_percent": counted_protocol.max_abnormal_percent,
        "failed_counts": sum(1 for row in counts if not row.passed),
        "estimated_emerged_seedlings": (
            math.floor(emergence * tray_batch.seeds_sown / 100.0) if emergence is not None else None
        ),
        "latest_count_date": (
            max(row.count_date for row in counts).isoformat() if counts else None
        ),
    }


def count_failures(
    *,
    emergence_percent: float,
    min_emergence_percent: float,
    abnormal_percent: float,
    max_abnormal_percent: float,
) -> list[str]:
    """Every emergence standard the stated figures miss, named.

    Endpoints pass: emergence exactly at its floor and abnormal
    exactly at its ceiling meet the standard, as every protocol
    publishes it. Shared by recording and scenarios so the two
    cannot disagree about what a count proved.
    """
    failures: list[str] = []
    if emergence_percent < min_emergence_percent:
        failures.append(
            f"emergence {emergence_percent:g}% below floor" f" {min_emergence_percent:g}%"
        )
    if abnormal_percent > max_abnormal_percent:
        failures.append(
            f"abnormal seedlings {abnormal_percent:g}% of checked cells"
            f" above ceiling {max_abnormal_percent:g}%"
        )
    return failures


def pricking_blockers(store: Store, batch_id: int) -> list[str]:
    """Why seedlings may not be pricked out yet, gates named.

    Verified counts must cover the protocol's share of sown
    cells, pooled emergence must clear its floor, pooled
    abnormal must sit under its ceiling, and no verified count
    may have failed: a failed count is a bench position that
    did not emerge, and pooling must not average it away.
    """
    tray_batch = get_batch(store, batch_id)
    if tray_batch.status != "sown":
        return [
            f"batch {tray_batch.code} is {tray_batch.status};"
            " pricking out belongs on a sown batch"
        ]
    return _evidence_blockers(store, tray_batch)


def _evidence_blockers(store: Store, tray_batch: NurseryBatch) -> list[str]:
    """The count-evidence gates, shared by pricking and dispatch."""
    evidence_protocol = get_protocol(store, tray_batch.protocol_id)
    figures = emergence_figures(store, tray_batch.id)
    _evidence_holds: list[str] = []
    coverage = figures["coverage_percent"]
    if coverage is None or float(str(coverage)) < evidence_protocol.min_count_coverage_percent:
        _evidence_holds.append(
            f"verified counts cover {coverage if coverage is not None else 0:g}%"
            f" of {tray_batch.cells_sown} sown cells; the protocol requires"
            f" {evidence_protocol.min_count_coverage_percent:g}% before seedlings move"
        )
    emergence = figures["emergence_percent"]
    if emergence is None or float(str(emergence)) < evidence_protocol.min_emergence_percent:
        _evidence_holds.append(
            f"pooled emergence {emergence if emergence is not None else 0:g}%"
            f" below the {evidence_protocol.min_emergence_percent:g}% floor;"
            " pricking out a failed germination spends pots on empty cells"
        )
    abnormal = figures["abnormal_percent"]
    if abnormal is not None and float(str(abnormal)) > evidence_protocol.max_abnormal_percent:
        _evidence_holds.append(
            f"pooled abnormal seedlings {abnormal:g}% above the"
            f" {evidence_protocol.max_abnormal_percent:g}% ceiling"
        )
    failed = int(str(figures["failed_counts"]))
    if failed:
        _evidence_holds.append(
            f"{failed} verified count(s) failed the emergence standard;"
            " a failed count is not averaged away"
        )
    return _evidence_holds


def live_transplants(store: Store, batch_id: int) -> list[NurseryTransplant]:
    """Transplant events still standing, superseded excluded."""
    return [row for row in batch_transplants(store, batch_id) if row.status != "superseded"]


def transplant_totals(store: Store, batch_id: int) -> Row:
    """Moved, lost, potted, and survived across live transplants.

    Survival pools survivors over net moved seedlings of
    survival-checked events only: an unchecked move has no
    survival to pool, and stating it beside the checked total
    keeps the denominator honest.
    """
    events = live_transplants(store, batch_id)
    checked = [row for row in events if row.survival_checked]
    net_checked = sum(row.net_moved for row in checked)
    survivors = sum(row.survivors_count for row in checked)
    return {
        "transplant_events": len(events),
        "survival_checked_events": len(checked),
        "unchecked_events": len(events) - len(checked),
        "seedlings_moved": sum(row.seedlings_moved for row in events),
        "handling_losses": sum(row.handling_losses for row in events),
        "pots_filled": sum(row.pots_filled for row in events),
        "net_moved_checked": net_checked,
        "survivors": survivors,
        "survival_percent": (round(100.0 * survivors / net_checked, 2) if net_checked else None),
        "cost_cents": sum(row.cost_cents for row in events),
    }


def hardening_blockers(store: Store, batch_id: int) -> list[str]:
    """Why hardening may not start yet, gates named.

    Every live transplant must be survival-checked and pooled
    survival must clear the protocol floor: hardening seedlings
    that are still dying of the move only moves the dying
    outdoors.
    """
    tray_batch = get_batch(store, batch_id)
    hardening_protocol = get_protocol(store, tray_batch.protocol_id)
    if tray_batch.status not in ("pricking", "hardening"):
        return [
            f"batch {tray_batch.code} is {tray_batch.status};"
            " hardening belongs after pricking out"
        ]
    totals = transplant_totals(store, batch_id)
    hardening_holds: list[str] = []
    if int(str(totals["transplant_events"])) == 0:
        hardening_holds.append("no transplant event on record; nothing has been pricked out")
    unchecked = int(str(totals["unchecked_events"]))
    if unchecked:
        hardening_holds.append(
            f"{unchecked} transplant event(s) await a survival check;"
            " hardening waits for the settling days to speak"
        )
    survival = totals["survival_percent"]
    if survival is not None and float(str(survival)) < hardening_protocol.min_survival_percent:
        hardening_holds.append(
            f"pooled transplant survival {survival:g}% below the"
            f" {hardening_protocol.min_survival_percent:g}% floor"
        )
    live_hardening = [row for row in batch_hardening(store, batch_id) if row.status != "superseded"]
    if any(row.status == "under_way" for row in live_hardening):
        hardening_holds.append("a hardening record is already under way on this batch")
    if any(row.completed for row in live_hardening):
        hardening_holds.append(
            "hardening already completed on this batch;" " supersede it before hardening again"
        )
    return hardening_holds


def completed_hardening(store: Store, batch_id: int) -> NurseryHardening | None:
    """The completed hardening in force, if any."""
    done = [row for row in batch_hardening(store, batch_id) if row.completed]
    return done[-1] if done else None


def hardened_seedlings(store: Store, batch_id: int) -> int:
    """Seedlings that came out of completed hardening."""
    record = completed_hardening(store, batch_id)
    return record.seedlings_out if record is not None else 0


def _dispatch_context(
    store: Store, batch_id: int, decision: str
) -> tuple[NurseryBatch, NurseryProtocol, str]:
    """Batch, governing protocol, and the decision as stated."""
    tray_batch = get_batch(store, batch_id)
    chosen = validation.require_choice(
        "decision", decision, declarations.NURSERY_DISPATCH_DECISIONS
    )
    return tray_batch, get_protocol(store, tray_batch.protocol_id), chosen


def dispatch_blockers(store: Store, batch_id: int, *, decision: str = "dispatch") -> list[str]:
    """Why this dispatch decision cannot be taken yet.

    Dispatch carries the full gate -- count evidence, checked
    survival, completed hardening of at least the minimum
    days with retention over the floor. Hold and reject need a
    ready batch and a rationale; refusing seedlings must never
    be harder than dispatching them, or failing batches get
    dispatched for convenience.
    """
    tray_batch, bench_protocol, chosen = _dispatch_context(store, batch_id, decision)
    if tray_batch.status != "ready":
        return [f"batch {tray_batch.code} is {tray_batch.status}; only a ready batch is decided"]
    if chosen != "dispatch":
        return []
    dispatch_holds = _evidence_blockers(store, tray_batch)
    totals = transplant_totals(store, batch_id)
    if int(str(totals["unchecked_events"])):
        dispatch_holds.append("transplant survival is not fully checked on this batch")
    survival = totals["survival_percent"]
    if survival is None or float(str(survival)) < bench_protocol.min_survival_percent:
        dispatch_holds.append(
            f"pooled transplant survival"
            f" {survival if survival is not None else 0:g}% below the"
            f" {bench_protocol.min_survival_percent:g}% floor"
        )
    record = completed_hardening(store, batch_id)
    if record is None:
        dispatch_holds.append("no completed hardening on record; seedlings are not hardened")
    else:
        if record.days_hardened < bench_protocol.min_hardening_days:
            dispatch_holds.append(
                f"hardening ran {record.days_hardened} day(s) against a"
                f" minimum of {bench_protocol.min_hardening_days}"
            )
        retention = record.retention_percent
        if retention is None or retention < bench_protocol.min_survival_percent:
            dispatch_holds.append(
                f"hardening retention {retention if retention is not None else 0:g}%"
                f" below the {bench_protocol.min_survival_percent:g}% floor"
            )
        if record.seedlings_out <= 0:
            dispatch_holds.append("hardening produced no seedlings to dispatch")
    return dispatch_holds


def standing_dispatch(store: Store, batch_id: int) -> NurseryDispatch | None:
    """The dispatch decision currently in force, if any."""
    issued = [row for row in batch_dispatches(store, batch_id) if row.standing]
    return issued[-1] if issued else None


@_atomic
def create_protocol(
    store: Store,
    *,
    code: str,
    name: str,
    crop_name: str,
    tray_kind: str = "plug_tray",
    purpose: str = "regeneration",
    bench_kind: str = "germination_bench",
    cells_per_tray: int = 128,
    seeds_per_cell: int = 1,
    bench_capacity_cells: int = 0,
    min_emergence_percent: float = declarations.NURSERY_DEFAULT_MIN_EMERGENCE_PERCENT,
    min_count_coverage_percent: float = (declarations.NURSERY_DEFAULT_MIN_COUNT_COVERAGE_PERCENT),
    max_abnormal_percent: float = declarations.NURSERY_DEFAULT_MAX_ABNORMAL_PERCENT,
    germination_min_days: int = declarations.NURSERY_DEFAULT_GERMINATION_MIN_DAYS,
    germination_max_days: int = declarations.NURSERY_DEFAULT_GERMINATION_MAX_DAYS,
    min_survival_percent: float = declarations.NURSERY_DEFAULT_MIN_SURVIVAL_PERCENT,
    survival_check_days: int = declarations.NURSERY_DEFAULT_SURVIVAL_CHECK_DAYS,
    min_hardening_days: int = declarations.NURSERY_DEFAULT_MIN_HARDENING_DAYS,
    dispatch_validity_days: int = declarations.NURSERY_DEFAULT_DISPATCH_VALIDITY_DAYS,
    target_height_cm: float = 0.0,
    batch_fee_cents: int = 0,
    per_tray_cost_cents: int = 0,
    count_fee_cents: int = 0,
    dispatch_fee_cents: int = 0,
    notes: str = "",
) -> NurseryProtocol:
    """Draft one protocol: geometry and bars stated, nothing sown.

    Cross-field coherence -- cells inside the tray kind's band,
    bench holding a tray, windows the right way round -- is
    judged at activation, so a draft can be argued with while
    it is still a draft. Ranges that no protocol may state at
    all refuse here.
    """
    protocol_stated: Row = {
        "name": validation.require_text("name", name, max_length=120),
        "crop_name": validation.require_text("crop_name", crop_name, max_length=120),
        "tray_kind": validation.require_choice(
            "tray_kind", tray_kind, declarations.NURSERY_TRAY_KINDS
        ),
        "purpose": validation.require_choice("purpose", purpose, declarations.NURSERY_PURPOSES),
        "bench_kind": validation.require_choice(
            "bench_kind", bench_kind, declarations.NURSERY_BENCH_KINDS
        ),
        "cells_per_tray": validation.require_int(
            "cells_per_tray", cells_per_tray, minimum=1, maximum=10000
        ),
        "seeds_per_cell": validation.require_int(
            "seeds_per_cell", seeds_per_cell, minimum=1, maximum=100
        ),
        "bench_capacity_cells": validation.require_int(
            "bench_capacity_cells", bench_capacity_cells, minimum=0, maximum=10000000
        ),
        "min_emergence_percent": validation.require_number(
            "min_emergence_percent", min_emergence_percent, minimum=0.0, maximum=100.0
        ),
        "min_count_coverage_percent": validation.require_number(
            "min_count_coverage_percent",
            min_count_coverage_percent,
            minimum=0.0,
            maximum=100.0,
        ),
        "max_abnormal_percent": validation.require_number(
            "max_abnormal_percent", max_abnormal_percent, minimum=0.0, maximum=100.0
        ),
        "germination_min_days": validation.require_int(
            "germination_min_days", germination_min_days, minimum=0, maximum=365
        ),
        "germination_max_days": validation.require_int(
            "germination_max_days", germination_max_days, minimum=0, maximum=365
        ),
        "min_survival_percent": validation.require_number(
            "min_survival_percent", min_survival_percent, minimum=0.0, maximum=100.0
        ),
        "survival_check_days": validation.require_int(
            "survival_check_days", survival_check_days, minimum=0, maximum=365
        ),
        "min_hardening_days": validation.require_int(
            "min_hardening_days", min_hardening_days, minimum=1, maximum=365
        ),
        "dispatch_validity_days": validation.require_int(
            "dispatch_validity_days",
            dispatch_validity_days,
            minimum=1,
            maximum=declarations.NURSERY_MAX_DISPATCH_VALIDITY_DAYS,
        ),
        "target_height_cm": validation.require_number(
            "target_height_cm", target_height_cm, minimum=0.0, maximum=1000.0
        ),
        "batch_fee_cents": validation.require_int(
            "batch_fee_cents", batch_fee_cents, minimum=0, maximum=100000000
        ),
        "per_tray_cost_cents": validation.require_int(
            "per_tray_cost_cents", per_tray_cost_cents, minimum=0, maximum=100000000
        ),
        "count_fee_cents": validation.require_int(
            "count_fee_cents", count_fee_cents, minimum=0, maximum=100000000
        ),
        "dispatch_fee_cents": validation.require_int(
            "dispatch_fee_cents", dispatch_fee_cents, minimum=0, maximum=100000000
        ),
        **_opening("draft", notes),
    }
    protocol_id = _plant_record(
        "protocol", store, code, protocol_stated, "nursery.protocol_created"
    )
    return get_protocol(store, protocol_id)


_PROTOCOL_EDITABLE: dict[str, Callable[[object], object]] = {
    "cells_per_tray": lambda value: validation.require_int(
        "cells_per_tray", typing.cast(int, value), minimum=1, maximum=10000
    ),
    "seeds_per_cell": lambda value: validation.require_int(
        "seeds_per_cell", typing.cast(int, value), minimum=1, maximum=100
    ),
    "bench_capacity_cells": lambda value: validation.require_int(
        "bench_capacity_cells", typing.cast(int, value), minimum=0, maximum=10000000
    ),
    "min_emergence_percent": lambda value: validation.require_number(
        "min_emergence_percent", typing.cast(float, value), minimum=0.0, maximum=100.0
    ),
    "min_count_coverage_percent": lambda value: validation.require_number(
        "min_count_coverage_percent",
        typing.cast(float, value),
        minimum=0.0,
        maximum=100.0,
    ),
    "max_abnormal_percent": lambda value: validation.require_number(
        "max_abnormal_percent", typing.cast(float, value), minimum=0.0, maximum=100.0
    ),
    "germination_min_days": lambda value: validation.require_int(
        "germination_min_days", typing.cast(int, value), minimum=0, maximum=365
    ),
    "germination_max_days": lambda value: validation.require_int(
        "germination_max_days", typing.cast(int, value), minimum=0, maximum=365
    ),
    "min_survival_percent": lambda value: validation.require_number(
        "min_survival_percent", typing.cast(float, value), minimum=0.0, maximum=100.0
    ),
    "survival_check_days": lambda value: validation.require_int(
        "survival_check_days", typing.cast(int, value), minimum=0, maximum=365
    ),
    "min_hardening_days": lambda value: validation.require_int(
        "min_hardening_days", typing.cast(int, value), minimum=1, maximum=365
    ),
    "dispatch_validity_days": lambda value: validation.require_int(
        "dispatch_validity_days",
        typing.cast(int, value),
        minimum=1,
        maximum=declarations.NURSERY_MAX_DISPATCH_VALIDITY_DAYS,
    ),
    "target_height_cm": lambda value: validation.require_number(
        "target_height_cm", typing.cast(float, value), minimum=0.0, maximum=1000.0
    ),
    "tray_kind": lambda value: validation.require_choice(
        "tray_kind", typing.cast(str, value), declarations.NURSERY_TRAY_KINDS
    ),
    "purpose": lambda value: validation.require_choice(
        "purpose", typing.cast(str, value), declarations.NURSERY_PURPOSES
    ),
    "bench_kind": lambda value: validation.require_choice(
        "bench_kind", typing.cast(str, value), declarations.NURSERY_BENCH_KINDS
    ),
}


@_atomic
def update_protocol(
    store: Store, protocol_id: int, *, notes: str = "", **changes: object
) -> NurseryProtocol:
    """Revise geometry or bars while the protocol is still draft.

    Editable fields are a table, not a parameter list: naming a
    field outside the table refuses, so a frozen protocol's
    bars cannot be reached by spelling them creatively.
    """
    edited_protocol = get_protocol(store, protocol_id)
    if edited_protocol.status != "draft":
        _turn_away(
            f"protocol {edited_protocol.code} is {edited_protocol.status};"
            " geometry changes belong on a draft protocol,"
            " because an active protocol is frozen"
        )
    unknown = sorted(set(changes) - set(_PROTOCOL_EDITABLE))
    if unknown:
        raise ValidationError(f"protocol field(s) not editable: {', '.join(unknown)}")
    if not changes and not notes:
        raise ValidationError("update_protocol needs a figure or a note to change")
    for field, raw in changes.items():
        value = _PROTOCOL_EDITABLE[field](raw)
        store.audited_update(
            "nursery_protocols",
            field,
            value,
            protocol_id,
            "nursery.protocol_updated",
            "nursery_protocol",
            f"{field}={value}",
        )
    if notes:
        store.audited_update(
            "nursery_protocols",
            "notes",
            validation.append_note(edited_protocol.notes, validation.optional_text("notes", notes)),
            protocol_id,
            "nursery.protocol_updated",
            "nursery_protocol",
            "notes",
        )
    return get_protocol(store, protocol_id)


@_atomic
def activate_protocol(store: Store, protocol_id: int) -> NurseryProtocol:
    """Publish a draft protocol once geometry and bars cohere."""
    activating_protocol = get_protocol(store, protocol_id)
    _refuse(protocol_blockers(store, protocol_id))
    return _move(
        "protocol",
        store,
        activating_protocol,
        "active",
        action="nursery.protocol_activated",
        detail=(
            f"tray_kind={activating_protocol.tray_kind}"
            f" cells={activating_protocol.cells_per_tray}x{activating_protocol.seeds_per_cell}"
        ),
        extra={"status_reason": ""},
    )


def _protocol_standing_move(
    store: Store, protocol_id: int, target: str, reason: str, verb: str
) -> NurseryProtocol:
    """Suspend, reinstate, or retire, reason handling in one place."""
    standing_protocol = get_protocol(store, protocol_id)
    if target == "retired":
        open_batches = [row for row in protocol_batches(store, protocol_id) if row.open]
        if open_batches:
            _turn_away(
                f"protocol {standing_protocol.code} still holds {len(open_batches)}"
                " open batch(es); finish or cancel them before retiring"
            )
    recorded = validation.require_reason(reason) if verb != "reinstated" else ""
    extra: Row = {"status_reason": recorded}
    if recorded:
        extra["notes"] = validation.append_note(standing_protocol.notes, f"{verb}: {recorded}")
    return _move(
        "protocol",
        store,
        standing_protocol,
        target,
        action=f"nursery.protocol_{verb}",
        detail=recorded or f"tray_kind={standing_protocol.tray_kind}",
        extra=extra,
    )


@_atomic
def suspend_protocol(store: Store, protocol_id: int, *, reason: str) -> NurseryProtocol:
    """Stop new batches while a bench or substrate is questioned."""
    return _protocol_standing_move(store, protocol_id, "suspended", reason, "suspended")


@_atomic
def reinstate_protocol(store: Store, protocol_id: int) -> NurseryProtocol:
    """Return a suspended protocol to accepting batches."""
    return _protocol_standing_move(store, protocol_id, "active", "", "reinstated")


@_atomic
def retire_protocol(store: Store, protocol_id: int, *, reason: str) -> NurseryProtocol:
    """Retire a protocol once no open batch depends on it."""
    return _protocol_standing_move(store, protocol_id, "retired", reason, "retired")


@_atomic
def create_batch(
    store: Store,
    *,
    code: str,
    protocol_id: int,
    seed_lot_id: int,
    grower: str,
    trays_sown: int,
    bench_location: str = "",
    substrate_name: str = "",
    substrate_expiry_date: str | datetime.date | None = None,
    planned_date: str | datetime.date | None = None,
    notes: str = "",
    today: StatedDay = None,
) -> NurseryBatch:
    """Plan one sowing: geometry checked against bench and lot.

    The protocol must be active, the trays must fit its bench
    capacity, the seed arithmetic must fit the lot's counted
    seed, and stated substrate must be unexpired on the
    planned date. Geometry snapshots onto the batch, so the
    sowing is read against the tray it was planned in even
    after the protocol retires. Cost snapshots as the batch
    fee plus per-tray cost, in integer cents.
    """
    sowing_protocol = get_protocol(store, protocol_id)
    if not sowing_protocol.accepting:
        _turn_away(
            f"protocol {sowing_protocol.code} is {sowing_protocol.status};"
            " batches belong on an active protocol"
        )
    trays = validation.require_int("trays_sown", trays_sown, minimum=1, maximum=100000)
    planned = validation.optional_past_date(
        "planned_date", planned_date, validation.resolve_today(today)
    )
    geometry = geometry_figures(
        trays, sowing_protocol.cells_per_tray, sowing_protocol.seeds_per_cell
    )
    lot = get_lot(store, seed_lot_id)
    create_batch_holds = bench_blockers(sowing_protocol, trays)
    create_batch_holds.extend(seed_supply_blockers(store, lot, int(str(geometry["seeds"]))))
    expires = validation.optional_date("substrate_expiry_date", substrate_expiry_date)
    if expires is not None and expires < planned:
        create_batch_holds.append(
            f"substrate {substrate_name or 'unstated'} expired {expires}"
            f" before the planned sowing {planned};"
            " expired substrate does not receive seed"
        )
    _refuse(create_batch_holds)
    batch_stated: Row = {
        "protocol_id": protocol_id,
        "seed_lot_id": seed_lot_id,
        "grower": validation.require_text("grower", grower, max_length=80),
        "bench_location": validation.optional_text(
            "bench_location", bench_location, max_length=120
        ),
        "substrate_name": validation.optional_text(
            "substrate_name", substrate_name, max_length=120
        ),
        "substrate_expiry_date": expires.isoformat() if expires else None,
        "trays_sown": trays,
        "cells_per_tray": sowing_protocol.cells_per_tray,
        "seeds_per_cell": sowing_protocol.seeds_per_cell,
        "cells_sown": geometry["cells"],
        "seeds_sown": geometry["seeds"],
        "planned_date": planned.isoformat(),
        "due_date": (
            planned + datetime.timedelta(days=declarations.NURSERY_BATCH_DUE_DAYS)
        ).isoformat(),
        "sown_date": None,
        "pricking_started_date": None,
        "hardening_started_date": None,
        "ready_date": None,
        "dispatched_date": None,
        "dispatched_count": 0,
        "cost_cents": sowing_protocol.batch_fee_cents + trays * sowing_protocol.per_tray_cost_cents,
        **_opening("planned", notes),
    }
    batch_id = _plant_record("batch", store, code, batch_stated, "nursery.batch_planned")
    return get_batch(store, batch_id)


@_atomic
def sow_batch(
    store: Store,
    batch_id: int,
    *,
    sown_date: str | datetime.date | None = None,
    today: StatedDay = None,
) -> NurseryBatch:
    """Sow a planned batch; lot, protocol, substrate rechecked.

    Seed and substrate are judged again on the sowing day: a
    lot drawn down or a bale expired between planning and
    sowing refuses here, not at the first empty count.
    """
    tray_batch = get_batch(store, batch_id)
    sown_protocol = get_protocol(store, tray_batch.protocol_id)
    if not sown_protocol.accepting:
        _turn_away(
            f"protocol {sown_protocol.code} is {sown_protocol.status};"
            " a suspended protocol sows no batches"
        )
    sown = validation.optional_past_date("sown_date", sown_date, validation.resolve_today(today))
    sow_batch_holds = seed_supply_blockers(
        store, get_lot(store, tray_batch.seed_lot_id), tray_batch.seeds_sown
    )
    if tray_batch.substrate_expired_on(sown):
        sow_batch_holds.append(
            f"substrate {tray_batch.substrate_name or 'unstated'} expired"
            f" {tray_batch.substrate_expiry_date}; expired substrate"
            " does not receive seed"
        )
    _refuse(sow_batch_holds)
    if sown < tray_batch.planned_date:
        raise ValidationError(
            f"sown_date {sown} predates batch {tray_batch.code} planned {tray_batch.planned_date}"
        )
    return _move(
        "batch",
        store,
        tray_batch,
        "sown",
        action="nursery.batch_sown",
        detail=(
            f"trays={tray_batch.trays_sown} cells={tray_batch.cells_sown}"
            f" seeds={tray_batch.seeds_sown} bench={tray_batch.bench_location or 'unstated'}"
        ),
        extra={"sown_date": sown.isoformat(), "status_reason": ""},
    )


def _batch_reason_move(
    store: Store, batch_id: int, target: str, reason: str, verb: str
) -> NurseryBatch:
    """Cancel or quarantine: a reasoned stop, notes appended."""
    tray_batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move(
        "batch",
        store,
        tray_batch,
        target,
        action=f"nursery.batch_{verb}",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(tray_batch.notes, f"{verb}: {recorded}"),
        },
    )


@_atomic
def cancel_batch(store: Store, batch_id: int, *, reason: str) -> NurseryBatch:
    """Cancel a planned or sown batch, reason kept."""
    return _batch_reason_move(store, batch_id, "cancelled", reason, "cancelled")


@_atomic
def quarantine_batch(store: Store, batch_id: int, *, reason: str) -> NurseryBatch:
    """Stop a growing batch -- pest, disease, doubt -- reason kept."""
    return _batch_reason_move(store, batch_id, "quarantined", reason, "quarantined")


@_atomic
def resume_batch(store: Store, batch_id: int, *, reason: str, return_to: str) -> NurseryBatch:
    """Return a quarantined batch to the stage evidence justifies.

    The stage is named by the caller and judged against the
    record: pricking needs verified count evidence, hardening
    needs checked survival, ready needs completed hardening.
    Quarantine cannot be used to skip a gate by resuming past
    it.
    """
    tray_batch = get_batch(store, batch_id)
    stage = validation.require_choice("return_to", return_to, declarations.NURSERY_RESUME_STAGES)
    recorded = validation.require_reason(reason)
    if tray_batch.status != "quarantined":
        _turn_away(
            f"batch {tray_batch.code} is {tray_batch.status}; only a quarantined batch resumes"
        )
    resume_batch_holds: list[str] = []
    if stage in ("pricking", "hardening", "ready"):
        resume_batch_holds.extend(_evidence_blockers(store, tray_batch))
    if stage in ("hardening", "ready"):
        totals = transplant_totals(store, batch_id)
        if int(str(totals["unchecked_events"])) or not int(str(totals["survival_checked_events"])):
            resume_batch_holds.append(
                "transplant survival is not fully checked;"
                f" resuming into {stage} would skip the settling days"
            )
    if stage == "ready" and completed_hardening(store, batch_id) is None:
        resume_batch_holds.append(
            "no completed hardening on record; resuming into ready" " would skip the hardening days"
        )
    if stage == "sown" and tray_batch.sown_date is None:
        resume_batch_holds.append("batch was never sown; resuming into sown invents a sowing")
    _refuse(resume_batch_holds)
    extra: Row = {
        "status_reason": "",
        "notes": validation.append_note(tray_batch.notes, f"resumed into {stage}: {recorded}"),
    }
    if stage == "ready" and tray_batch.ready_date is None:
        extra["ready_date"] = validation.resolve_today(None).isoformat()
    return _move(
        "batch",
        store,
        tray_batch,
        stage,
        action="nursery.batch_resumed",
        detail=f"return_to={stage} {recorded}",
        extra=extra,
    )


@_atomic
def record_count(
    store: Store,
    *,
    code: str,
    batch_id: int,
    counted_by: str,
    cells_checked: int,
    cells_with_seedling: int,
    empty_cells: int,
    abnormal_cells: int,
    emerged_seedlings: int,
    count_date: str | datetime.date | None = None,
    notes: str = "",
    today: StatedDay = None,
) -> NurseryCount:
    """Count germination: partition the cells, state the emerged.

    The partition must sum to the cells checked, emerged
    seedlings must sit between one per occupied cell and the
    seeds those cells held, checked cells may not exceed the
    sowing, and the count date must fall inside the protocol's
    germination window after sowing. The verdict is computed
    from the snapshotted bars, never asserted.
    """
    tray_batch = get_batch(store, batch_id)
    if tray_batch.status != "sown":
        _turn_away(
            f"batch {tray_batch.code} is {tray_batch.status};"
            " germination counts belong on a sown batch"
        )
    counting_protocol = get_protocol(store, tray_batch.protocol_id)
    counted = validation.optional_past_date(
        "count_date", count_date, validation.resolve_today(today)
    )
    if tray_batch.sown_date is not None:
        age = (counted - tray_batch.sown_date).days
        if age < counting_protocol.germination_min_days:
            _turn_away(
                f"count on day {age} after sowing predates the"
                f" {counting_protocol.germination_min_days}-day germination window;"
                " that measures imbibition, not emergence"
            )
        if age > counting_protocol.germination_max_days:
            _turn_away(
                f"count on day {age} after sowing sits past the"
                f" {counting_protocol.germination_max_days}-day germination window;"
                " that measures the bench, not the batch"
            )
    figures: dict[str, int] = {
        field: validation.require_int(field, value, minimum=0, maximum=10000000)
        for field, value in {
            "cells_checked": cells_checked,
            "cells_with_seedling": cells_with_seedling,
            "empty_cells": empty_cells,
            "abnormal_cells": abnormal_cells,
            "emerged_seedlings": emerged_seedlings,
        }.items()
    }
    checked = figures["cells_checked"]
    if checked <= 0:
        raise ValidationError("cells_checked must count at least one cell")
    if checked > tray_batch.cells_sown:
        _turn_away(
            f"{checked} cells checked against {tray_batch.cells_sown} cells sown;"
            " a count cannot check cells the bench does not hold"
        )
    partition = figures["cells_with_seedling"] + figures["empty_cells"] + figures["abnormal_cells"]
    if partition != checked:
        _turn_away(
            f"healthy {figures['cells_with_seedling']} + empty"
            f" {figures['empty_cells']} + abnormal {figures['abnormal_cells']}"
            f" = {partition}, not the {checked} cells checked;"
            " every checked cell is exactly one of the three"
        )
    occupied = figures["cells_with_seedling"] + figures["abnormal_cells"]
    emerged = figures["emerged_seedlings"]
    if emerged < occupied:
        _turn_away(
            f"{emerged} emerged seedlings in {occupied} occupied cells;"
            " an occupied cell holds at least one seedling"
        )
    if emerged > occupied * tray_batch.seeds_per_cell:
        _turn_away(
            f"{emerged} emerged seedlings from {occupied} occupied cells"
            f" sown at {tray_batch.seeds_per_cell} seed(s) per cell;"
            " seedlings do not exceed the seed that made them"
        )
    emergence = round(100.0 * emerged / (checked * tray_batch.seeds_per_cell), 2)
    abnormal = round(100.0 * figures["abnormal_cells"] / checked, 2)
    failures = count_failures(
        emergence_percent=emergence,
        min_emergence_percent=counting_protocol.min_emergence_percent,
        abnormal_percent=abnormal,
        max_abnormal_percent=counting_protocol.max_abnormal_percent,
    )
    count_stated: Row = {
        **figures,
        "batch_id": batch_id,
        "counted_by": validation.require_text("counted_by", counted_by, max_length=80),
        "count_date": counted.isoformat(),
        "emergence_percent": emergence,
        "abnormal_percent": abnormal,
        "verdict": "pass" if not failures else "fail",
        "failure_reasons": "; ".join(failures),
        "min_emergence_percent": counting_protocol.min_emergence_percent,
        "max_abnormal_percent": counting_protocol.max_abnormal_percent,
        "verified_by": "",
        "verified_date": None,
        **_opening("recorded", notes),
    }
    count_id = _plant_record("count", store, code, count_stated, "nursery.count_recorded")
    return get_count(store, count_id)


@_atomic
def verify_count(
    store: Store,
    count_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: StatedDay = None,
) -> NurseryCount:
    """Verify a count by a second person, never its counter."""
    count = get_count(store, count_id)
    verifier = validation.require_text("verified_by", verified_by, max_length=80)
    if verifier == count.counted_by:
        _turn_away(
            f"count {count.code} was counted by {count.counted_by};"
            " verification is a second person"
        )
    verified = validation.optional_past_date(
        "verified_date", verified_date, validation.resolve_today(today)
    )
    if verified < count.count_date:
        raise ValidationError(
            f"verified_date {verified} predates count {count.code}" f" on {count.count_date}"
        )
    return _move(
        "count",
        store,
        count,
        "verified",
        action="nursery.count_verified",
        detail=f"verified_by={verifier} verdict={count.verdict}",
        extra={
            "status_reason": "",
            "verified_by": verifier,
            "verified_date": verified.isoformat(),
        },
    )


def _supersede(key: str, store: Store, record: _NotedT, reason: str, verb: str) -> _NotedT:
    """Retire one evidence record, reason kept, notes appended."""
    recorded = validation.require_reason(reason)
    return _move(
        key,
        store,
        record,
        "superseded",
        action=f"nursery.{key}_{verb}",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(record.notes, f"superseded: {recorded}"),
        },
    )


@_atomic
def supersede_count(store: Store, count_id: int, *, reason: str) -> NurseryCount:
    """Retire a count in favour of a recount, reason kept."""
    return _supersede("count", store, get_count(store, count_id), reason, "superseded")


@_atomic
def begin_pricking(
    store: Store,
    batch_id: int,
    *,
    started_date: str | datetime.date | None = None,
    today: StatedDay = None,
) -> NurseryBatch:
    """Open pricking-out once verified emergence clears its bars."""
    tray_batch = get_batch(store, batch_id)
    _refuse(pricking_blockers(store, batch_id))
    started = validation.optional_past_date(
        "started_date", started_date, validation.resolve_today(today)
    )
    if tray_batch.sown_date is not None and started < tray_batch.sown_date:
        raise ValidationError(
            f"started_date {started} predates batch {tray_batch.code} sown {tray_batch.sown_date}"
        )
    figures = emergence_figures(store, batch_id)
    return _move(
        "batch",
        store,
        tray_batch,
        "pricking",
        action="nursery.pricking_started",
        detail=(
            f"emergence={figures['emergence_percent']}%"
            f" coverage={figures['coverage_percent']}%"
            f" estimated={figures['estimated_emerged_seedlings']}"
        ),
        extra={"pricking_started_date": started.isoformat(), "status_reason": ""},
    )


@_atomic
def record_transplant(
    store: Store,
    *,
    code: str,
    batch_id: int,
    transplanted_by: str,
    seedlings_moved: int,
    pots_filled: int,
    destination_kind: str = "pot",
    destination_location: str = "",
    destination_capacity: int = 0,
    handling_losses: int = 0,
    transplant_date: str | datetime.date | None = None,
    notes: str = "",
    today: StatedDay = None,
) -> NurseryTransplant:
    """Prick out seedlings: bounded by emergence and destination.

    Moved plus losses, pooled over live events, may not exceed
    the emerged seedlings verified counts estimate; pots filled
    may not exceed seedlings moved or a stated destination
    capacity. Cost snapshots at the protocol's per-tray rate
    per destination tray-equivalent of pots, in integer cents
    -- stated plainly so the figure can be argued with.
    """
    tray_batch = get_batch(store, batch_id)
    if tray_batch.status != "pricking":
        _turn_away(
            f"batch {tray_batch.code} is {tray_batch.status};"
            " transplanting belongs on a pricking batch"
        )
    pricking_protocol = get_protocol(store, tray_batch.protocol_id)
    moved_on = validation.optional_past_date(
        "transplant_date", transplant_date, validation.resolve_today(today)
    )
    if tray_batch.pricking_started_date is not None and moved_on < tray_batch.pricking_started_date:
        raise ValidationError(
            f"transplant_date {moved_on} predates pricking started"
            f" {tray_batch.pricking_started_date}"
        )
    numbers: dict[str, int] = {
        field: validation.require_int(field, value, minimum=0, maximum=10000000)
        for field, value in {
            "seedlings_moved": seedlings_moved,
            "pots_filled": pots_filled,
            "destination_capacity": destination_capacity,
            "handling_losses": handling_losses,
        }.items()
    }
    if numbers["seedlings_moved"] <= 0 or numbers["pots_filled"] <= 0:
        raise ValidationError("a transplant moves and pots at least one seedling")
    if numbers["pots_filled"] > numbers["seedlings_moved"]:
        _turn_away(
            f"{numbers['pots_filled']} pots filled from"
            f" {numbers['seedlings_moved']} seedlings moved;"
            " a pot holds a seedling that was moved into it"
        )
    if numbers["handling_losses"] >= numbers["seedlings_moved"]:
        _turn_away(
            f"{numbers['handling_losses']} handling losses from"
            f" {numbers['seedlings_moved']} seedlings moved;"
            " a move that loses everything is a disposal, not a transplant"
        )
    capacity = numbers["destination_capacity"]
    if capacity and numbers["pots_filled"] > capacity:
        _turn_away(
            f"{numbers['pots_filled']} pots filled against a destination"
            f" capacity of {capacity}; the destination holds what it holds"
        )
    figures = emergence_figures(store, batch_id)
    estimated = figures["estimated_emerged_seedlings"]
    totals = transplant_totals(store, batch_id)
    claimed = (
        int(str(totals["seedlings_moved"]))
        + int(str(totals["handling_losses"]))
        + numbers["seedlings_moved"]
        + numbers["handling_losses"]
    )
    if estimated is not None and claimed > int(str(estimated)):
        _turn_away(
            f"moved plus losses would claim {claimed} seedlings against"
            f" an estimated {estimated} emerged;"
            " pricking out cannot exceed emergence"
        )
    transplant_stated: Row = {
        **numbers,
        "batch_id": batch_id,
        "transplanted_by": validation.require_text(
            "transplanted_by", transplanted_by, max_length=80
        ),
        "transplant_date": moved_on.isoformat(),
        "destination_kind": validation.require_choice(
            "destination_kind", destination_kind, declarations.NURSERY_DESTINATION_KINDS
        ),
        "destination_location": validation.optional_text(
            "destination_location", destination_location, max_length=120
        ),
        "survivors_count": 0,
        "survival_percent": 0.0,
        "checked_by": "",
        "checked_date": None,
        "cost_cents": round(
            numbers["pots_filled"]
            * pricking_protocol.per_tray_cost_cents
            / max(1, pricking_protocol.cells_per_tray)
        ),
        **_opening("moved", notes),
    }
    transplant_id = _plant_record(
        "transplant", store, code, transplant_stated, "nursery.transplant_moved"
    )
    return get_transplant(store, transplant_id)


@_atomic
def record_survival(
    store: Store,
    transplant_id: int,
    *,
    survivors_count: int,
    checked_by: str,
    checked_date: str | datetime.date | None = None,
    today: StatedDay = None,
) -> NurseryTransplant:
    """Check survival after the settling days, second person.

    Survivors divide by net moved seedlings -- moved minus
    handling losses -- because a seedling crushed in the hand
    never had the chance to die of the move. The checker is
    never the hands that pricked them out.
    """
    transplant = get_transplant(store, transplant_id)
    tray_batch = get_batch(store, transplant.batch_id)
    survival_protocol = get_protocol(store, tray_batch.protocol_id)
    checker = validation.require_text("checked_by", checked_by, max_length=80)
    if checker == transplant.transplanted_by:
        _turn_away(
            f"transplant {transplant.code} was moved by"
            f" {transplant.transplanted_by}; survival checking"
            " is a second person"
        )
    checked = validation.optional_past_date(
        "checked_date", checked_date, validation.resolve_today(today)
    )
    earliest = transplant.transplant_date + datetime.timedelta(
        days=survival_protocol.survival_check_days
    )
    if checked < earliest:
        _turn_away(
            f"survival checked {checked}, before the"
            f" {survival_protocol.survival_check_days}-day settling window"
            f" ending {earliest}; that counts handling, not survival"
        )
    survivors = validation.require_int(
        "survivors_count", survivors_count, minimum=0, maximum=10000000
    )
    if survivors > transplant.net_moved:
        _turn_away(
            f"{survivors} survivors from {transplant.net_moved} net moved"
            " seedlings; survival does not exceed the moved"
        )
    percent = round(100.0 * survivors / transplant.net_moved, 2)
    return _move(
        "transplant",
        store,
        transplant,
        "survival_checked",
        action="nursery.survival_checked",
        detail=f"survivors={survivors} survival={percent:g}% checked_by={checker}",
        extra={
            "survivors_count": survivors,
            "survival_percent": percent,
            "checked_by": checker,
            "checked_date": checked.isoformat(),
            "status_reason": "",
        },
    )


@_atomic
def supersede_transplant(store: Store, transplant_id: int, *, reason: str) -> NurseryTransplant:
    """Retire a misrecorded move, reason kept."""
    return _supersede(
        "transplant", store, get_transplant(store, transplant_id), reason, "superseded"
    )


@_atomic
def start_hardening(
    store: Store,
    *,
    code: str,
    batch_id: int,
    started_by: str,
    seedlings_in: int,
    regime: str = "outdoor_yard",
    location: str = "",
    started_date: str | datetime.date | None = None,
    notes: str = "",
    today: StatedDay = None,
) -> NurseryHardening:
    """Move survivors to the hardening regime; the clock starts.

    Seedlings in may not exceed checked survivors: hardening
    cannot begin with more plants than survival left. Starting
    from pricking moves the batch to hardening; starting again
    after a superseded record, with the batch already in
    hardening, leaves it there.
    """
    tray_batch = get_batch(store, batch_id)
    regime_protocol = get_protocol(store, tray_batch.protocol_id)
    _refuse(hardening_blockers(store, batch_id))
    started = validation.optional_past_date(
        "started_date", started_date, validation.resolve_today(today)
    )
    totals = transplant_totals(store, batch_id)
    survivors = int(str(totals["survivors"]))
    going_in = validation.require_int("seedlings_in", seedlings_in, minimum=1, maximum=10000000)
    if going_in > survivors:
        _turn_away(
            f"{going_in} seedlings into hardening against {survivors}"
            " checked survivors; hardening starts from survival,"
            " not from hope"
        )
    hardening_stated: Row = {
        "batch_id": batch_id,
        "regime": validation.require_choice(
            "regime", regime, declarations.NURSERY_HARDENING_REGIMES
        ),
        "location": validation.optional_text("location", location, max_length=120),
        "started_by": validation.require_text("started_by", started_by, max_length=80),
        "started_date": started.isoformat(),
        "finished_date": None,
        "checked_by": "",
        "seedlings_in": going_in,
        "seedlings_out": 0,
        "losses": 0,
        "min_days": regime_protocol.min_hardening_days,
        "days_hardened": 0,
        "cost_cents": 0,
        **_opening("under_way", notes),
    }
    hardening_id = _plant_record(
        "hardening", store, code, hardening_stated, "nursery.hardening_started"
    )
    if tray_batch.status == "pricking":
        _move(
            "batch",
            store,
            tray_batch,
            "hardening",
            action="nursery.batch_hardening",
            detail=f"seedlings_in={going_in} regime={hardening_stated['regime']}",
            extra={
                "hardening_started_date": started.isoformat(),
                "status_reason": "",
            },
        )
    else:
        store.audited_update(
            "nursery_batches",
            "hardening_started_date",
            started.isoformat(),
            batch_id,
            "nursery.batch_hardening",
            "nursery_batch",
            f"seedlings_in={going_in}",
        )
    return get_hardening(store, hardening_id)


@_atomic
def finish_hardening(
    store: Store,
    hardening_id: int,
    *,
    seedlings_out: int,
    checked_by: str,
    losses: int = 0,
    finished_date: str | datetime.date | None = None,
    today: StatedDay = None,
) -> NurseryHardening:
    """Complete hardening: minimum days run, count checked.

    The checker is a second person, never the starter and
    never the grower. Days hardened is finished minus started,
    judged against the snapshotted minimum; seedlings out plus
    losses may not exceed seedlings in, and retention must
    clear the protocol survival floor. The batch becomes ready
    only through this gate.
    """
    record = get_hardening(store, hardening_id)
    tray_batch = get_batch(store, record.batch_id)
    finished_protocol = get_protocol(store, tray_batch.protocol_id)
    if tray_batch.status != "hardening":
        _turn_away(
            f"batch {tray_batch.code} is {tray_batch.status};"
            " finishing hardening belongs on a hardening batch"
        )
    checker = validation.require_text("checked_by", checked_by, max_length=80)
    if checker == record.started_by:
        _turn_away(
            f"hardening {record.code} was started by {record.started_by};"
            " checking is a second person"
        )
    if checker == tray_batch.grower:
        _turn_away(
            f"batch {tray_batch.code} was grown by {tray_batch.grower};"
            " the grower does not check its hardening"
        )
    finished = validation.optional_past_date(
        "finished_date", finished_date, validation.resolve_today(today)
    )
    days = (finished - record.started_date).days
    if days < record.min_days:
        _turn_away(
            f"hardening ran {days} day(s) against a minimum of"
            f" {record.min_days}; seedlings dispatched soft"
            " meet the field unprepared"
        )
    going_out = validation.require_int("seedlings_out", seedlings_out, minimum=0, maximum=10000000)
    lost = validation.require_int("losses", losses, minimum=0, maximum=10000000)
    if going_out + lost > record.seedlings_in:
        _turn_away(
            f"{going_out} out plus {lost} losses exceeds"
            f" {record.seedlings_in} seedlings in;"
            " hardening does not multiply plants"
        )
    if going_out <= 0:
        _turn_away(
            "hardening produced no seedlings; a batch with nothing"
            " out is quarantined or rejected, not readied"
        )
    retention = round(100.0 * going_out / record.seedlings_in, 2)
    if retention < finished_protocol.min_survival_percent:
        _turn_away(
            f"hardening retention {retention:g}% below the"
            f" {finished_protocol.min_survival_percent:g}% floor;"
            " the regime is killing what pricking saved"
        )
    completed = _move(
        "hardening",
        store,
        record,
        "completed",
        action="nursery.hardening_completed",
        detail=(f"days={days} out={going_out} retention={retention:g}%" f" checked_by={checker}"),
        extra={
            "finished_date": finished.isoformat(),
            "checked_by": checker,
            "seedlings_out": going_out,
            "losses": lost,
            "days_hardened": days,
            "status_reason": "",
        },
    )
    _move(
        "batch",
        store,
        tray_batch,
        "ready",
        action="nursery.batch_ready",
        detail=f"hardened={going_out} days={days}",
        extra={"ready_date": finished.isoformat(), "status_reason": ""},
    )
    return completed


@_atomic
def supersede_hardening(store: Store, hardening_id: int, *, reason: str) -> NurseryHardening:
    """Retire a hardening record; the batch falls back a stage.

    An under-way record superseded returns the batch to
    pricking; a completed record superseded returns a ready
    batch to hardening, where a fresh record must earn the
    days again. Evidence removed is standing removed.
    """
    record = get_hardening(store, hardening_id)
    tray_batch = get_batch(store, record.batch_id)
    superseded = _supersede("hardening", store, record, reason, "superseded")
    fallback = {"under_way": "pricking", "completed": "hardening"}.get(record.status)
    if fallback is not None and tray_batch.status in ("hardening", "ready"):
        _move(
            "batch",
            store,
            tray_batch,
            fallback,
            action="nursery.batch_fell_back",
            detail=f"hardening {record.code} superseded",
            extra={"status_reason": ""},
        )
    return superseded


@_atomic
def record_dispatch(
    store: Store,
    *,
    code: str,
    batch_id: int,
    decision: str,
    decided_by: str,
    checked_by: str,
    rationale: str,
    recipient_name: str = "",
    quantity: int = 0,
    decision_date: str | datetime.date | None = None,
    expiry_date: str | datetime.date | None = None,
    notes: str = "",
    today: StatedDay = None,
) -> NurseryDispatch:
    """Decide a ready batch: dispatch, hold, or reject.

    The checker is a second person, never the decider and
    never the grower -- the hands that raised the seedlings do
    not sign them out, even through a colleague's decision.
    Dispatch quantity may not exceed hardened seedlings, a
    recipient is named, and expiry sits inside the protocol's
    validity window. Hold quarantines and reject rejects, on
    rationale alone.
    """
    tray_batch, bench_protocol, chosen = _dispatch_context(store, batch_id, decision)
    decider = validation.require_text("decided_by", decided_by, max_length=80)
    checker = validation.require_text("checked_by", checked_by, max_length=80)
    if checker == decider:
        _turn_away(
            f"dispatch on {tray_batch.code} was decided by {decider};"
            " checking is a second person"
        )
    if checker == tray_batch.grower:
        _turn_away(
            f"batch {tray_batch.code} was grown by {tray_batch.grower};"
            " the grower does not check its dispatch"
        )
    recorded_rationale = validation.require_text("rationale", rationale, max_length=1000)
    standing_now = standing_dispatch(store, batch_id)
    if standing_now is not None:
        _turn_away(
            f"dispatch {standing_now.code} already stands on batch"
            f" {tray_batch.code}; supersede it before deciding again"
        )
    _refuse(dispatch_blockers(store, batch_id, decision=chosen))
    decided = validation.optional_past_date(
        "decision_date", decision_date, validation.resolve_today(today)
    )
    if tray_batch.ready_date is not None and decided < tray_batch.ready_date:
        raise ValidationError(
            f"decision_date {decided} predates batch {tray_batch.code}"
            f" ready {tray_batch.ready_date}"
        )
    recipient = validation.optional_text("recipient_name", recipient_name, max_length=120)
    amount = validation.require_int("quantity", quantity, minimum=0, maximum=10000000)
    expires = validation.optional_date("expiry_date", expiry_date)
    if chosen == "dispatch":
        if not recipient:
            _turn_away("dispatch names no recipient; seedlings leave to someone")
        if amount <= 0:
            _turn_away("dispatch quantity is zero; nothing is dispatched")
        available = hardened_seedlings(store, batch_id)
        if amount > available:
            _turn_away(
                f"dispatch quantity {amount} exceeds {available}"
                " hardened seedlings; dispatch does not exceed hardening"
            )
        if expires is None:
            expires = decided + datetime.timedelta(days=bench_protocol.dispatch_validity_days)
        if expires < decided:
            raise ValidationError(f"expiry_date {expires} predates decision_date {decided}")
        latest = decided + datetime.timedelta(days=bench_protocol.dispatch_validity_days)
        if expires > latest:
            _turn_away(
                f"expiry_date {expires} sits past the"
                f" {bench_protocol.dispatch_validity_days}-day validity window"
                f" ending {latest}; seedlings are re-evidenced,"
                " not dispatched indefinitely"
            )
    elif amount or expires is not None:
        raise ValidationError(
            f"a {chosen} decision carries no quantity or expiry;"
            " only dispatch sends seedlings anywhere"
        )
    dispatch_stated: Row = {
        "batch_id": batch_id,
        "decision": chosen,
        "decided_by": decider,
        "checked_by": checker,
        "decision_date": decided.isoformat(),
        "expiry_date": expires.isoformat() if chosen == "dispatch" and expires else None,
        "recipient_name": recipient if chosen == "dispatch" else "",
        "quantity": amount if chosen == "dispatch" else 0,
        "rationale": recorded_rationale,
        **_opening("issued", notes),
    }
    dispatch_id = _plant_record(
        "dispatch", store, code, dispatch_stated, f"nursery.dispatch_{chosen}"
    )
    target = {"dispatch": "dispatched", "hold": "quarantined", "reject": "rejected"}[chosen]
    extra: Row = {"status_reason": "" if chosen == "dispatch" else recorded_rationale[:300]}
    if chosen == "dispatch":
        extra["dispatched_date"] = decided.isoformat()
        extra["dispatched_count"] = amount
        extra["cost_cents"] = tray_batch.cost_cents + bench_protocol.dispatch_fee_cents
    _move(
        "batch",
        store,
        tray_batch,
        target,
        action=f"nursery.batch_{target}",
        detail=f"decision={chosen} checked_by={checker}",
        extra=extra,
    )
    return get_dispatch(store, dispatch_id)


@_atomic
def supersede_dispatch(store: Store, dispatch_id: int, *, reason: str) -> NurseryDispatch:
    """Supersede a standing decision; the batch returns to ready.

    The correction path for a decision taken on wrong evidence:
    the decision stays readable with its reason, dispatched
    figures clear, and the batch owes a fresh checked decision
    on the same evidence.
    """
    dispatch = get_dispatch(store, dispatch_id)
    tray_batch = get_batch(store, dispatch.batch_id)
    superseded = _supersede("dispatch", store, dispatch, reason, "superseded")
    if tray_batch.status in ("dispatched", "quarantined", "rejected"):
        _move(
            "batch",
            store,
            tray_batch,
            "ready",
            action="nursery.batch_reopened",
            detail=f"dispatch {dispatch.code} superseded",
            extra={
                "status_reason": "",
                "dispatched_date": None,
                "dispatched_count": 0,
            },
        )
    return superseded


def batch_row(store: Store, tray_batch: NurseryBatch) -> Row:
    """One batch flat, geometry to dispatch stated in order."""
    row_protocol = get_protocol(store, tray_batch.protocol_id)
    emergence = emergence_figures(store, tray_batch.id)
    totals = transplant_totals(store, tray_batch.id)
    record = completed_hardening(store, tray_batch.id)
    dispatch = standing_dispatch(store, tray_batch.id)
    return {
        "batch_id": tray_batch.id,
        **batch_identity(tray_batch),
        **protocol_identity(row_protocol),
        "seed_lot_id": tray_batch.seed_lot_id,
        "seed_lot_code": get_lot(store, tray_batch.seed_lot_id).code,
        "status": tray_batch.status,
        "trays_sown": tray_batch.trays_sown,
        "cells_sown": tray_batch.cells_sown,
        "seeds_sown": tray_batch.seeds_sown,
        "planned_date": tray_batch.planned_date.isoformat(),
        "due_date": tray_batch.due_date.isoformat(),
        "sown_date": tray_batch.sown_date.isoformat() if tray_batch.sown_date else None,
        **figures_from(
            emergence,
            "verified_counts",
            "coverage_percent",
            "emergence_percent",
            "abnormal_percent",
            "estimated_emerged_seedlings",
        ),
        **figures_from(
            totals,
            "transplant_events",
            "seedlings_moved",
            "pots_filled",
            "survivors",
            "survival_percent",
        ),
        "hardened_seedlings": record.seedlings_out if record else 0,
        "days_hardened": record.days_hardened if record else None,
        "ready_date": tray_batch.ready_date.isoformat() if tray_batch.ready_date else None,
        "dispatch_code": dispatch.code if dispatch else None,
        "dispatch_decision": dispatch.decision if dispatch else None,
        "dispatch_expiry_date": (
            dispatch.expiry_date.isoformat() if dispatch and dispatch.expiry_date else None
        ),
        "dispatched_count": tray_batch.dispatched_count,
        "cost_cents": tray_batch.cost_cents,
    }


__all__ = [
    "NurseryBatch",
    "NurseryCount",
    "NurseryDispatch",
    "NurseryHardening",
    "NurseryProtocol",
    "NurseryTransplant",
    "activate_protocol",
    "batch_counts",
    "batch_dispatches",
    "batch_hardening",
    "batch_identity",
    "batch_row",
    "batch_transplants",
    "begin_pricking",
    "bench_blockers",
    "cancel_batch",
    "completed_hardening",
    "count_failures",
    "count_figures",
    "count_identity",
    "create_batch",
    "create_protocol",
    "dispatch_blockers",
    "dispatch_identity",
    "emergence_figures",
    "figures_from",
    "finish_hardening",
    "geometry_figures",
    "get_batch",
    "get_batch_by_code",
    "get_count",
    "get_count_by_code",
    "get_dispatch",
    "get_dispatch_by_code",
    "get_hardening",
    "get_hardening_by_code",
    "get_protocol",
    "get_protocol_by_code",
    "get_transplant",
    "get_transplant_by_code",
    "hardened_seedlings",
    "hardening_blockers",
    "hardening_figures",
    "hardening_identity",
    "list_batches",
    "list_counts",
    "list_dispatches",
    "list_hardening",
    "list_protocols",
    "list_transplants",
    "live_counts",
    "live_transplants",
    "pricking_blockers",
    "protocol_bars",
    "protocol_batches",
    "protocol_blockers",
    "protocol_identity",
    "quarantine_batch",
    "record_count",
    "record_dispatch",
    "record_survival",
    "record_transplant",
    "reinstate_protocol",
    "resume_batch",
    "retire_protocol",
    "seed_supply_blockers",
    "sow_batch",
    "standing",
    "standing_dispatch",
    "start_hardening",
    "supersede_count",
    "supersede_dispatch",
    "supersede_hardening",
    "supersede_transplant",
    "suspend_protocol",
    "transplant_figures",
    "transplant_identity",
    "transplant_totals",
    "update_protocol",
    "verified_counts",
    "verify_count",
]
