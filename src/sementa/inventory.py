"""Inventory audits: planned cycle counts of physical seed lots.

An audit is planned for one chamber, or for the whole collection
when ``chamber_id`` is None (unchambered live lots included --
otherwise they could never be counted). Starting the audit is the
commitment point: every live lot in scope is snapshotted into
``audit_counts`` with its quantity at that moment, so later seed
movements surface as variance instead of silently rewriting what
the count was checked against. Counts are then recorded against
the snapshot, never against the lot's current quantity.

Completion requires every snapshotted lot counted, or a waiver
reason naming why the remainder could not be counted (a sealed
vault, a lot already shipped). Variances may still be open at
completion; recording counts and completing live in
:mod:`sementa.inventory_counts`; resolving discrepancies --
accept, adjust the lot, or recount -- lives in
:mod:`sementa.inventory_variance`.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import chambers, declarations, validation
from sementa.errors import ConflictError, RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister, utc_now


@dataclasses.dataclass(frozen=True)
class InventoryAudit(TimestampedRecord):
    code: str
    chamber_id: int | None
    planned_date: datetime.date
    status: str
    auditor: str
    notes: str
    started_date: datetime.date | None
    completed_date: datetime.date | None
    waiver_reason: str

    @property
    def scope(self) -> str:
        """Human scope label; the chamber code needs a lookup, this does not."""
        return "all" if self.chamber_id is None else f"chamber:{self.chamber_id}"

    DERIVED = ("scope",)


@dataclasses.dataclass(frozen=True)
class AuditCount(TimestampedRecord):
    audit_id: int
    lot_id: int
    expected_seeds: int
    counted_seeds: int | None
    counted_by: str
    counted_date: datetime.date | None
    resolution: str
    resolution_note: str

    @property
    def variance_seeds(self) -> int | None:
        """Counted minus snapshot expectation; None until counted."""
        if self.counted_seeds is None:
            return None
        return self.counted_seeds - self.expected_seeds

    @property
    def variance_percent(self) -> float | None:
        variance = self.variance_seeds
        if variance is None or not self.expected_seeds:
            return None
        return round(100.0 * variance / self.expected_seeds, 2)

    DERIVED = ("variance_seeds", "variance_percent")


def _require_countable_chamber(store: Store, chamber_id: int | None) -> None:
    """A scoped audit needs a chamber that still holds stock.

    Maintenance chambers may be counted (that is often the point);
    a decommissioned chamber holds no live lots by construction, so
    auditing it would only manufacture coverage. All-scope audits
    pass through: their snapshot decides what exists.
    """
    if chamber_id is None:
        return
    chamber = chambers.get_chamber(store, chamber_id)
    if chamber.status == "decommissioned":
        raise RuleRefusedError(f"chamber {chamber.code} is decommissioned and cannot be audited")


def plan_audit(
    store: Store,
    *,
    code: str,
    planned_date: str,
    auditor: str,
    chamber_id: int | None = None,
    notes: str = "",
) -> InventoryAudit:
    """Plan a cycle count; nothing is snapshotted until it starts.

    ``planned_date`` may be in the past: a plan recorded late is
    exactly what the overdue report exists to surface, so planning
    refuses no date.
    """
    values = {
        "chamber_id": (
            validation.require_int("chamber_id", chamber_id, minimum=1)
            if chamber_id is not None
            else None
        ),
        "planned_date": validation.parse_date("planned_date", planned_date).isoformat(),
        "status": "planned",
        "auditor": validation.require_text("auditor", auditor, max_length=120),
        "notes": validation.optional_text("notes", notes, max_length=500),
        "started_date": None,
        "completed_date": None,
        "waiver_reason": "",
    }
    with store.transaction():
        _require_countable_chamber(store, chamber_id)
        audit_id = store.create_coded_record(
            "inventory_audits", code, values, "inventory audit", "inventory.plan", "inventory_audit"
        )
    return get_audit(store, audit_id)


get_audit = make_getter("inventory_audits", "inventory audit", InventoryAudit)

get_audit_by_code = make_code_getter("inventory_audits", "inventory audit", InventoryAudit)

list_audits = make_lister(
    "inventory_audits",
    InventoryAudit,
    "planned_date, code, id",
    {"status": declarations.INVENTORY_AUDIT_STATUSES, "chamber_id": None},
)


def require_audit_transition(audit: InventoryAudit, target: str) -> None:
    """The audit lifecycle check, with its label and vocabulary bound."""
    validation.require_transition(
        "inventory audit",
        audit.code,
        audit.status,
        target,
        declarations.INVENTORY_AUDIT_TRANSITIONS,
    )


def _refuse_overlapping_count(store: Store, audit: InventoryAudit) -> None:
    """One counting audit per scope at a time.

    Two overlapping counts would snapshot the same lots and could
    each adjust the same variance, double-correcting the stock.
    An all-scope count overlaps every chamber count.
    """
    clash = store.fetch_one(
        "SELECT code FROM inventory_audits WHERE status = 'counting' AND id != ?"
        " AND (chamber_id IS NULL OR ? IS NULL OR chamber_id = ?)",
        (audit.id, audit.chamber_id, audit.chamber_id),
    )
    if clash is not None:
        raise ConflictError(
            f"audit {clash['code']} is already counting an overlapping scope;"
            f" finish or cancel it before starting {audit.code}"
        )


def start_audit(
    store: Store, audit_id: int, *, started_date: str, today: datetime.date | None = None
) -> InventoryAudit:
    """Start counting: snapshot every live lot in scope, atomically.

    Depleted and discarded lots are excluded -- there is no seed to
    count -- while reserved lots are included, because reserved
    seed is still physically on the shelf. An empty scope may start
    and complete: confirming a chamber is empty is a real count.
    """
    started = validation.parse_past_date("started_date", started_date, today)
    with store.transaction():
        audit = get_audit(store, audit_id)
        require_audit_transition(audit, "counting")
        _require_countable_chamber(store, audit.chamber_id)
        _refuse_overlapping_count(store, audit)
        cursor = store.execute(
            "INSERT INTO audit_counts (audit_id, lot_id, expected_seeds, counted_seeds,"
            " counted_by, counted_date, resolution, resolution_note, created_at)"
            " SELECT ?, id, quantity_seeds, NULL, '', NULL, 'unresolved', '', ?"
            " FROM seed_lots WHERE status IN (?, ?) AND (? IS NULL OR chamber_id = ?)",
            (
                audit_id,
                utc_now(),
                declarations.LIVE_LOT_STATUSES[0],
                declarations.LIVE_LOT_STATUSES[1],
                audit.chamber_id,
                audit.chamber_id,
            ),
        )
        store.execute(
            "UPDATE inventory_audits SET status = 'counting', started_date = ? WHERE id = ?",
            (started.isoformat(), audit_id),
        )
        store.audit(
            "inventory.start",
            "inventory_audit",
            audit_id,
            f"{audit.status} -> counting: {cursor.rowcount} lots snapshotted"
            f" scope={audit.scope}",
        )
    return get_audit(store, audit_id)


def cancel_audit(store: Store, audit_id: int, *, reason: str) -> InventoryAudit:
    """Cancel a planned or counting audit; its snapshot stays as evidence."""
    note = validation.require_reason(reason)
    with store.transaction():
        audit = get_audit(store, audit_id)
        require_audit_transition(audit, "cancelled")
        store.status_update(
            "inventory_audits",
            "cancelled",
            audit_id,
            "inventory.cancel",
            "inventory_audit",
            f"{audit.status} -> cancelled: {note}",
        )
    return get_audit(store, audit_id)


def audit_progress(store: Store, audit_id: int) -> dict[str, object]:
    """Counting progress for one audit without the full variance math.

    Planned audits have no snapshot yet, so their expected lot
    count is zero rather than a guess at scope size: scope is
    only fixed when counting starts and live lots are frozen
    into the snapshot. Percent counted is over snapshotted lots,
    and a completed audit with a waiver can legitimately sit
    below one hundred percent forever.
    """
    audit = get_audit(store, audit_id)
    row = store.fetch_one(
        "SELECT COUNT(*) AS snapshotted_lots,"
        " SUM(CASE WHEN counted_seeds IS NOT NULL THEN 1 ELSE 0 END)"
        "   AS counted_lots_so_far,"
        " SUM(expected_seeds) AS expected_seeds_snapshotted,"
        " SUM(counted_seeds) AS counted_seeds_so_far"
        " FROM audit_counts WHERE audit_id = ?",
        (audit_id,),
    )
    snapshotted = int(row["snapshotted_lots"]) if row is not None else 0
    counted = int(row["counted_lots_so_far"] or 0) if row is not None else 0
    return {
        "audit_code": audit.code,
        "status": audit.status,
        "scope": audit.scope,
        "snapshotted_lots": snapshotted,
        "counted_lots": counted,
        "uncounted_lots": snapshotted - counted,
        "percent_counted": (round(100.0 * counted / snapshotted, 2) if snapshotted else None),
        "expected_seeds_snapshotted": (
            int(row["expected_seeds_snapshotted"] or 0) if row is not None else 0
        ),
        "counted_seeds_so_far": (int(row["counted_seeds_so_far"] or 0) if row is not None else 0),
        "waiver_reason": audit.waiver_reason,
    }
