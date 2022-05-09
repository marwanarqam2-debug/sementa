"""Recording counts and completing an inventory audit.

The snapshot and lifecycle live in :mod:`sementa.inventory`; this
module is the counting itself. A count is recorded against the
snapshot row for its lot, so scope membership is decided by the
snapshot, not by where the lot sits now. Completion requires
every snapshotted lot counted, or a waiver reason naming why the
remainder could not be counted. Open variances do not block
completion -- the count is done even when its discrepancies are
not yet decided -- and are settled in
:mod:`sementa.inventory_variance`.
"""

from __future__ import annotations

import datetime

from sementa import validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.inventory import AuditCount, InventoryAudit, get_audit, require_audit_transition
from sementa.lots import get_lot
from sementa.records import record_from_row
from sementa.store import Store, make_child_lister, make_getter

get_audit_count = make_getter("audit_counts", "audit count", AuditCount)

counts_for_audit = make_child_lister(
    "audit_counts",
    AuditCount,
    "inventory_audits",
    "inventory audit",
    "audit_id",
    "lot_id, id",
)


def count_for_lot(store: Store, audit: InventoryAudit, lot_id: int) -> AuditCount:
    """The snapshot row for one lot, refusing lots outside the scope.

    Scope is membership of the snapshot, not the lot's current
    chamber: a lot moved after the start was still expected where
    the snapshot found it, and a lot moved in afterwards was not.
    """
    row = store.fetch_one(
        "SELECT * FROM audit_counts WHERE audit_id = ? AND lot_id = ?", (audit.id, lot_id)
    )
    if row is None:
        lot = get_lot(store, lot_id)
        raise RuleRefusedError(f"lot {lot.code} is not in the snapshot scope of audit {audit.code}")
    return record_from_row(AuditCount, row)


def record_count(
    store: Store,
    audit_id: int,
    *,
    lot_id: int,
    counted_seeds: int,
    counted_by: str,
    counted_date: str,
    today: datetime.date | None = None,
) -> AuditCount:
    """Record (or recount) one lot's physical count against the snapshot.

    Re-counting an unresolved or recount-flagged lot overwrites the
    earlier figure and clears its resolution: the newest count is
    the evidence. A lot whose variance was accepted or adjusted is
    settled and cannot be recounted under the same audit. The lot
    itself is not required to still be live -- a lot depleted or
    discarded after the snapshot still has a truthful count, often
    zero -- but it must be in the snapshot scope.
    """
    counted = validation.require_int("counted_seeds", counted_seeds, minimum=0)
    counter = validation.require_text("counted_by", counted_by, max_length=120)
    counted_on = validation.parse_past_date("counted_date", counted_date, today)
    with store.transaction():
        audit = get_audit(store, audit_id)
        if audit.status != "counting":
            raise RuleRefusedError(
                f"audit {audit.code} is {audit.status} and is not accepting counts"
            )
        if audit.started_date is not None and counted_on < audit.started_date:
            raise ValidationError(
                f"counted_date {counted_on} predates audit start {audit.started_date}"
            )
        existing = count_for_lot(store, audit, lot_id)
        if existing.resolution in ("accepted", "adjusted"):
            raise ConflictError(
                f"lot {get_lot(store, lot_id).code} variance in audit {audit.code}"
                f" is already {existing.resolution} and cannot be recounted"
            )
        store.execute(
            "UPDATE audit_counts SET counted_seeds = ?, counted_by = ?, counted_date = ?,"
            " resolution = 'unresolved', resolution_note = '' WHERE id = ?",
            (counted, counter, counted_on.isoformat(), existing.id),
        )
        recount = " recount" if existing.counted_seeds is not None else ""
        store.audit(
            "inventory.count",
            "inventory_audit",
            audit_id,
            f"lot {get_lot(store, lot_id).code} expected {existing.expected_seeds}"
            f" counted {counted} by {counter}{recount}",
        )
    return get_audit_count(store, existing.id)


def complete_audit(
    store: Store,
    audit_id: int,
    *,
    completed_date: str,
    waiver_reason: str = "",
    today: datetime.date | None = None,
) -> InventoryAudit:
    """Complete a count: every lot counted, or the gap waived in writing.

    Open variances do not block completion -- the count is done
    even when its discrepancies are not yet decided -- but uncounted
    lots do, unless ``waiver_reason`` records why they could not be
    counted. A waiver offered when nothing is uncounted is refused
    rather than stored, so a stored waiver always means a real gap.
    """
    completed = validation.parse_past_date("completed_date", completed_date, today)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    with store.transaction():
        audit = get_audit(store, audit_id)
        require_audit_transition(audit, "completed")
        if audit.started_date is not None and completed < audit.started_date:
            raise ValidationError(
                f"completed_date {completed} predates audit start {audit.started_date}"
            )
        row = store.fetch_one(
            "SELECT COUNT(*) AS n FROM audit_counts"
            " WHERE audit_id = ? AND counted_seeds IS NULL",
            (audit_id,),
        )
        uncounted = int(row["n"]) if row is not None else 0
        if uncounted and not waiver:
            raise RuleRefusedError(
                f"audit {audit.code} has {uncounted} uncounted lot(s);"
                " count them or record a waiver reason"
            )
        if waiver and not uncounted:
            raise ValidationError(
                f"audit {audit.code} has no uncounted lots; a waiver reason does not apply"
            )
        store.execute(
            "UPDATE inventory_audits SET status = 'completed', completed_date = ?,"
            " waiver_reason = ? WHERE id = ?",
            (completed.isoformat(), waiver, audit_id),
        )
        detail = f"{audit.status} -> completed"
        if uncounted:
            detail += f": {uncounted} uncounted waived: {waiver}"
        store.audit("inventory.complete", "inventory_audit", audit_id, detail)
    return get_audit(store, audit_id)
