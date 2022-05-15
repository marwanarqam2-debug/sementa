"""Variance decisions and audit reporting: what a count found.

Counting lives in :mod:`sementa.inventory`; this module answers
the questions a finished or running count raises. How far is the
shelf from the snapshot (shrinkage, missing and extra lots)? What
is done about each discrepancy -- accept it, adjust the lot to the
counted quantity, or send it back for a recount? Which planned
counts are overdue, and which chambers have gone longest without a
completed count covering them?

Adjustment is the delicate operation. The lot's quantity may have
moved since the snapshot (a distribution shipped, a split was
taken), so the correction is counted-minus-current, never
counted-minus-expected: applying the snapshot variance on top of
intervening movements would correct the same seed twice. The
adjustment itself is delegated to ``lots.adjust_lot_quantity`` so
its reason, status, and audit rules apply unchanged, inside the
same transaction as the resolution.
"""

from __future__ import annotations

import datetime

from sementa import declarations, validation
from sementa.chambers import get_chamber
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.inventory import AuditCount, get_audit
from sementa.inventory_counts import count_for_lot, get_audit_count
from sementa.lots import adjust_lot_quantity, get_lot
from sementa.store import Store


def _percent(part: int, whole: int) -> float | None:
    return round(100.0 * part / whole, 2) if whole else None


def _variance_fields(expected: int, counted: int | None) -> dict[str, object]:
    """Derived variance fields shared by every count report.

    An uncounted lot has no variance at all -- not zero, which
    would claim the shelf agreed, and not the full expected
    quantity, which would claim the seed is missing. Keeping
    that distinction in one helper stops the per-audit report
    and the per-lot history from drifting apart on it.
    """
    if counted is None:
        return {"variance_seeds": None, "variance_percent": None, "agreed": None}
    variance = counted - expected
    return {
        "variance_seeds": variance,
        "variance_percent": _percent(variance, expected),
        "agreed": variance == 0,
    }


def variance_report(store: Store, audit_id: int) -> dict[str, object]:
    """Snapshot versus shelf for one audit, with per-lot lines.

    Percentages are computed over counted lots only: folding
    uncounted lots into the denominator would report a partial
    count as shrinkage. ``shrinkage_percent`` is the net shortfall
    as a positive number (zero when the shelf holds more than the
    snapshot); ``gross_missing_seeds``/``gross_extra_seeds`` keep
    offsetting errors visible instead of netting them away.
    """
    audit = get_audit(store, audit_id)
    rows = store.fetch_all(
        "SELECT c.lot_id AS lot_id, lot.code AS lot_code,"
        " acc.number AS accession_number, c.expected_seeds AS expected_seeds,"
        " c.counted_seeds AS counted_seeds, c.counted_by AS counted_by,"
        " c.counted_date AS counted_date, c.resolution AS resolution,"
        " c.resolution_note AS resolution_note"
        " FROM audit_counts AS c"
        " JOIN seed_lots AS lot ON lot.id = c.lot_id"
        " JOIN accessions AS acc ON acc.id = lot.accession_id"
        " WHERE c.audit_id = ? ORDER BY lot.code, c.id",
        (audit_id,),
    )
    lines: list[dict[str, object]] = []
    for row in rows:
        expected = int(row["expected_seeds"])
        counted = int(row["counted_seeds"]) if row["counted_seeds"] is not None else None
        lines.append(
            {
                "lot_id": int(row["lot_id"]),
                "lot_code": str(row["lot_code"]),
                "accession_number": str(row["accession_number"]),
                "expected_seeds": expected,
                "counted_seeds": counted,
                **_variance_fields(expected, counted),
                "counted_by": str(row["counted_by"]),
                "counted_date": row["counted_date"],
                "resolution": str(row["resolution"]),
                "resolution_note": str(row["resolution_note"]),
            }
        )
    counted_lines = [line for line in lines if line["counted_seeds"] is not None]
    variances = [int(str(line["variance_seeds"])) for line in counted_lines]
    expected_counted = sum(int(str(line["expected_seeds"])) for line in counted_lines)
    net = sum(variances)
    unresolved = sum(
        1
        for line in counted_lines
        if line["variance_seeds"] != 0 and line["resolution"] == "unresolved"
    )
    recount_pending = sum(1 for line in lines if line["resolution"] == "recount")
    return {
        "audit_code": audit.code,
        "status": audit.status,
        "scope": audit.scope,
        "chamber_code": (
            get_chamber(store, audit.chamber_id).code if audit.chamber_id is not None else None
        ),
        "auditor": audit.auditor,
        "planned_date": audit.planned_date.isoformat(),
        "started_date": audit.started_date.isoformat() if audit.started_date else None,
        "completed_date": audit.completed_date.isoformat() if audit.completed_date else None,
        "waiver_reason": audit.waiver_reason,
        "lots_expected": len(lines),
        "lots_counted": len(counted_lines),
        "lots_uncounted": len(lines) - len(counted_lines),
        "expected_seeds": sum(int(str(line["expected_seeds"])) for line in lines),
        "expected_seeds_counted_lots": expected_counted,
        "counted_seeds": sum(int(str(line["counted_seeds"])) for line in counted_lines),
        "net_variance_seeds": net,
        "variance_percent": _percent(net, expected_counted),
        "shrinkage_percent": _percent(max(0, -net), expected_counted) if net < 0 else 0.0,
        "gross_missing_seeds": -sum(variance for variance in variances if variance < 0),
        "gross_extra_seeds": sum(variance for variance in variances if variance > 0),
        "missing_lots": sum(
            1
            for line in counted_lines
            if line["counted_seeds"] == 0 and int(str(line["expected_seeds"])) > 0
        ),
        "short_lots": sum(
            1
            for line in counted_lines
            if 0 < int(str(line["counted_seeds"])) < int(str(line["expected_seeds"]))
        ),
        "exact_lots": sum(1 for variance in variances if variance == 0),
        "extra_lots": sum(1 for variance in variances if variance > 0),
        "unresolved_variances": unresolved,
        "recount_pending": recount_pending,
        "open_variances": unresolved + recount_pending,
        "lines": lines,
    }


def resolve_variance(
    store: Store, audit_id: int, *, lot_id: int, resolution: str, note: str
) -> AuditCount:
    """Decide one counted lot's discrepancy: accept, adjust, or recount.

    ``accepted`` leaves the lot quantity untouched -- the variance
    is explained, not corrected. ``adjusted`` moves the lot to the
    counted quantity through ``adjust_lot_quantity`` (which refuses
    discarded lots and revives depleted ones, so live-lot checks
    are deliberately not repeated here); when intervening movements
    already brought the lot to the counted figure, no adjustment is
    needed and none is faked. ``recount`` is only available while
    the audit is still counting, and is cleared by the next
    recorded count. Every decision needs its note.
    """
    decision = validation.require_choice(
        "resolution", resolution, declarations.AUDIT_COUNT_RESOLUTIONS
    )
    if decision == "unresolved":
        raise ValidationError("resolution must be accepted, adjusted or recount")
    reason = validation.require_text("resolution_note", note, max_length=240)
    with store.transaction():
        if decision in ("accepted", "adjusted"):
            # Accepting a discrepancy or rewriting the lot quantity
            # to match the count is a curator decision; asking for a
            # recount stays with the counting team.
            store.require_privileged(f"{decision} an inventory variance")
        audit = get_audit(store, audit_id)
        if audit.status not in ("counting", "completed"):
            raise RuleRefusedError(
                f"audit {audit.code} is {audit.status}; its variances cannot be resolved"
            )
        if decision == "recount" and audit.status != "counting":
            raise RuleRefusedError(f"audit {audit.code} is completed; a recount needs a new audit")
        count = count_for_lot(store, audit, lot_id)
        lot = get_lot(store, lot_id)
        if count.resolution in ("accepted", "adjusted"):
            raise ConflictError(
                f"lot {lot.code} variance in audit {audit.code}" f" is already {count.resolution}"
            )
        if decision == count.resolution:
            raise ConflictError(
                f"lot {lot.code} in audit {audit.code}" " is already awaiting recount"
            )
        if count.counted_seeds is None:
            raise RuleRefusedError(
                f"lot {lot.code} was not counted in audit"
                f" {audit.code}; there is no variance to resolve"
            )
        variance = count.counted_seeds - count.expected_seeds
        if variance == 0:
            raise RuleRefusedError(
                f"lot {lot.code} counted exactly in audit"
                f" {audit.code}; there is no variance to resolve"
            )
        detail = f"lot {lot.code} variance {variance:+d} {decision}: {reason}"
        if decision == "adjusted":
            delta = count.counted_seeds - lot.quantity_seeds
            if delta:
                prefixed = f"inventory audit {audit.code}: {reason}"
                adjust_lot_quantity(
                    store,
                    lot_id,
                    delta=delta,
                    reason=prefixed if len(prefixed) <= 300 else reason,
                )
            else:
                detail += " (lot already at counted quantity)"
        store.execute(
            "UPDATE audit_counts SET resolution = ?, resolution_note = ? WHERE id = ?",
            (decision, reason, count.id),
        )
        store.audit("inventory.resolve", "inventory_audit", audit_id, detail)
    return get_audit_count(store, count.id)


def overdue_audits(
    store: Store, *, grace_days: int = 0, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Planned or counting audits past their planned date, oldest first.

    Progress counts ride along so a stalled count (started, half
    the lots counted, planned date long gone) reads differently
    from a plan nobody began.
    """
    grace = validation.require_int("grace_days", grace_days, minimum=0, maximum=365)
    effective = validation.resolve_today(today)
    cutoff = effective - datetime.timedelta(days=grace)
    return store.query_dicts(
        "SELECT a.id AS audit_id, a.code AS audit_code, ch.code AS chamber_code,"
        " a.status AS status, a.planned_date AS planned_date, a.auditor AS auditor,"
        " CAST(julianday(?) - julianday(a.planned_date) AS INTEGER) AS days_overdue,"
        " (SELECT COUNT(*) FROM audit_counts AS c WHERE c.audit_id = a.id)"
        "  AS lots_expected,"
        " (SELECT COUNT(*) FROM audit_counts AS c WHERE c.audit_id = a.id"
        "   AND c.counted_seeds IS NOT NULL) AS lots_counted"
        " FROM inventory_audits AS a"
        " LEFT JOIN chambers AS ch ON ch.id = a.chamber_id"
        " WHERE a.status IN ('planned', 'counting') AND a.planned_date < ?"
        " ORDER BY a.planned_date, a.code",
        (effective.isoformat(), cutoff.isoformat()),
    )


def chamber_audit_coverage(
    store: Store, *, interval_days: int = 365, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Last completed count covering each chamber, longest-uncovered first.

    A completed all-scope audit covers every chamber -- its
    snapshot included their lots -- so coverage takes the latest
    completion among chamber-scoped and all-scope audits alike.
    Decommissioned chambers are excluded: they hold no stock and
    need no count. A chamber is due when it has never been covered
    or its last cover is older than ``interval_days``.
    """
    interval = validation.require_int("interval_days", interval_days, minimum=1, maximum=3650)
    effective = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT ch.id AS chamber_id, ch.code AS chamber_code, ch.status AS chamber_status,"
        " (SELECT COUNT(*) FROM seed_lots AS lot WHERE lot.chamber_id = ch.id"
        "   AND lot.status IN ('available', 'reserved')) AS live_lots,"
        " (SELECT MAX(a.completed_date) FROM inventory_audits AS a"
        "   WHERE a.status = 'completed'"
        "   AND (a.chamber_id = ch.id OR a.chamber_id IS NULL)) AS last_completed_date,"
        " (SELECT a.code FROM inventory_audits AS a WHERE a.status = 'completed'"
        "   AND (a.chamber_id = ch.id OR a.chamber_id IS NULL)"
        "   ORDER BY a.completed_date DESC, a.id DESC LIMIT 1) AS last_audit_code"
        " FROM chambers AS ch WHERE ch.status != 'decommissioned'"
        " ORDER BY last_completed_date, ch.code"
    )
    coverage: list[dict[str, object]] = []
    for row in rows:
        last = row["last_completed_date"]
        days_since = (
            (effective - datetime.date.fromisoformat(str(last))).days if last is not None else None
        )
        coverage.append(
            {
                **row,
                "days_since_last_audit": days_since,
                "audit_due": days_since is None or days_since > interval,
            }
        )
    return coverage


def lot_count_history(store: Store, lot_id: int) -> dict[str, object]:
    """Every audit count of one lot, oldest first, with drift.

    A single variance is an incident; the same lot short at three
    consecutive counts is a handling or recording problem. The
    history therefore carries each count's variance against its
    own snapshot plus a summary: how often the lot was counted,
    how often it disagreed, the cumulative signed variance, and
    whether the most recent count agreed exactly. Cancelled
    audits are excluded -- their snapshots were abandoned, and
    folding them in would manufacture disagreement that no
    completed count ever asserted.
    """
    lot = get_lot(store, lot_id)
    rows = store.query_dicts(
        "SELECT a.code AS audit_code, a.status AS audit_status,"
        " a.planned_date AS planned_date, a.completed_date AS completed_date,"
        " c.expected_seeds AS expected_seeds, c.counted_seeds AS counted_seeds,"
        " c.counted_by AS counted_by, c.counted_date AS counted_date,"
        " c.resolution AS resolution, c.resolution_note AS resolution_note"
        " FROM audit_counts AS c"
        " JOIN inventory_audits AS a ON a.id = c.audit_id"
        " WHERE c.lot_id = ? AND a.status != 'cancelled'"
        " ORDER BY COALESCE(c.counted_date, a.planned_date), a.id",
        (lot_id,),
    )
    entries: list[dict[str, object]] = []
    for row in rows:
        expected = int(str(row["expected_seeds"]))
        counted_raw = row["counted_seeds"]
        counted = int(str(counted_raw)) if counted_raw is not None else None
        entries.append({**row, **_variance_fields(expected, counted)})
    counted_entries = [entry for entry in entries if entry["counted_seeds"] is not None]
    disagreements = [entry for entry in counted_entries if entry["variance_seeds"] != 0]
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "current_quantity_seeds": lot.quantity_seeds,
        "audits_including_lot": len(entries),
        "times_counted": len(counted_entries),
        "times_disagreed": len(disagreements),
        "cumulative_variance_seeds": sum(
            int(str(entry["variance_seeds"])) for entry in counted_entries
        ),
        "last_count_agreed": (counted_entries[-1]["agreed"] if counted_entries else None),
        "repeat_disagreement": len(disagreements) >= 2,
        "entries": entries,
    }


def shrinkage_by_chamber(store: Store) -> list[dict[str, object]]:
    """Net and gross variance grouped by where counted lots live.

    Chamber-level shrinkage separates a storage problem (one room
    consistently short: mislabelled shelves, a leaking packet
    sealer, rodents) from collection-wide recording drift. Lots
    without a chamber group under a null chamber code rather than
    disappearing, because unchambered stock is exactly where
    counts most often disagree. Only counted lots in audits that
    were not cancelled contribute; an abandoned snapshot asserts
    nothing about the shelf.
    """
    rows = store.query_dicts(
        "SELECT ch.code AS chamber_code,"
        " COUNT(DISTINCT c.audit_id) AS audits_touching_chamber,"
        " COUNT(*) AS lots_counted_in_chamber,"
        " SUM(c.expected_seeds) AS expected_seeds_in_chamber,"
        " SUM(c.counted_seeds) AS counted_seeds_in_chamber,"
        " SUM(c.counted_seeds - c.expected_seeds) AS net_variance_in_chamber,"
        " SUM(CASE WHEN c.counted_seeds < c.expected_seeds"
        "      THEN c.expected_seeds - c.counted_seeds ELSE 0 END)"
        "   AS gross_missing_in_chamber,"
        " SUM(CASE WHEN c.counted_seeds > c.expected_seeds"
        "      THEN c.counted_seeds - c.expected_seeds ELSE 0 END)"
        "   AS gross_extra_in_chamber,"
        " SUM(CASE WHEN c.counted_seeds != c.expected_seeds"
        "       AND c.resolution IN ('unresolved', 'recount')"
        "      THEN 1 ELSE 0 END) AS open_variances_in_chamber"
        " FROM audit_counts AS c"
        " JOIN inventory_audits AS a ON a.id = c.audit_id"
        " JOIN seed_lots AS lot ON lot.id = c.lot_id"
        " LEFT JOIN chambers AS ch ON ch.id = lot.chamber_id"
        " WHERE c.counted_seeds IS NOT NULL AND a.status != 'cancelled'"
        " GROUP BY ch.code"
        " ORDER BY net_variance_in_chamber, ch.code"
    )
    summary: list[dict[str, object]] = []
    for row in rows:
        expected_here = int(str(row["expected_seeds_in_chamber"]))
        net_here = int(str(row["net_variance_in_chamber"]))
        summary.append(
            {
                **row,
                "variance_percent_in_chamber": _percent(net_here, expected_here),
                "shrinkage_percent_in_chamber": (
                    _percent(-net_here, expected_here) if net_here < 0 else 0.0
                ),
            }
        )
    return summary
