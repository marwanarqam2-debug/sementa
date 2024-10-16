"""Inventory variance: report math, resolution, overdue, coverage."""

import pytest

from conftest import make_lot
from sementa.chambers import set_chamber_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.inventory import cancel_audit, get_audit_by_code
from sementa.inventory_counts import complete_audit, count_for_lot
from sementa.inventory_variance import (
    chamber_audit_coverage,
    overdue_audits,
    variance_report,
)
from sementa.lots import adjust_lot_quantity, discard_lot, get_lot
from sementa.store import Store
from test_inventory_audits import active_chamber, count, plan, resolve, started


def test_variance_report_math(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = active_chamber(store)
    lots = [
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=qty)
        for n, qty in ((2, 1000), (3, 500), (4, 200), (5, 100))
    ]
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, lots[0], 900)
    count(store, audit_id, lots[1], 0)
    count(store, audit_id, lots[2], 260)
    report = variance_report(store, audit_id)
    assert report["chamber_code"] == "ACT-1" and report["status"] == "counting"
    assert (report["lots_expected"], report["lots_counted"], report["lots_uncounted"]) == (4, 3, 1)
    assert report["expected_seeds"] == 1800 and report["expected_seeds_counted_lots"] == 1700
    assert report["counted_seeds"] == 1160 and report["net_variance_seeds"] == -540
    assert report["variance_percent"] == -31.76 and report["shrinkage_percent"] == 31.76
    assert report["gross_missing_seeds"] == 600 and report["gross_extra_seeds"] == 60
    assert (report["missing_lots"], report["short_lots"], report["extra_lots"]) == (1, 1, 1)
    assert report["exact_lots"] == 0 and report["open_variances"] == 3
    lines = report["lines"]
    assert isinstance(lines, list) and lines[1]["variance_percent"] == -100.0
    assert lines[3]["counted_seeds"] is None and lines[3]["variance_seeds"] is None


def test_resolve_accept_adjust_recount(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = active_chamber(store)
    lot_a, lot_b, lot_c, lot_d = (
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=qty)
        for n, qty in ((2, 1000), (3, 500), (4, 200), (5, 300))
    )
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, lot_a, 900)
    count(store, audit_id, lot_b, 500)
    count(store, audit_id, lot_c, 150)
    count(store, audit_id, lot_d, 250)
    with pytest.raises(RuleRefusedError, match="counted exactly"):
        resolve(store, audit_id, lot_b, "accepted", "fine")
    with pytest.raises(ValidationError, match="accepted, adjusted or recount"):
        resolve(store, audit_id, lot_a, "unresolved", "later")
    with pytest.raises(ValidationError, match="resolution_note"):
        resolve(store, audit_id, lot_a, "accepted", " ")

    resolve(store, audit_id, lot_c, "recount", "jar unlabelled")
    with pytest.raises(ConflictError, match="already awaiting recount"):
        resolve(store, audit_id, lot_c, "recount", "again")
    count(store, audit_id, lot_c, 180)
    resolved = resolve(store, audit_id, lot_c, "adjusted", "recount confirmed")
    assert resolved.resolution == "adjusted" and get_lot(store, lot_c).quantity_seeds == 180

    # Seed moved after the snapshot: adjustment is counted-minus-current
    # (900 - 950), not the snapshot variance (-100) applied twice.
    adjust_lot_quantity(store, lot_a, delta=-50, reason="distribution shipped mid-count")
    resolve(store, audit_id, lot_a, "adjusted", "shelf is truth")
    assert get_lot(store, lot_a).quantity_seeds == 900
    with pytest.raises(ConflictError, match="already adjusted"):
        resolve(store, audit_id, lot_a, "accepted", "changed mind")
    with pytest.raises(ConflictError, match="cannot be recounted"):
        count(store, audit_id, lot_a, 901)

    complete_audit(store, audit_id, completed_date="2026-05-23")
    with pytest.raises(RuleRefusedError, match="recount needs a new audit"):
        resolve(store, audit_id, lot_d, "recount", "unsure")
    resolve(store, audit_id, lot_d, "accepted", "known shipment, paperwork filed")
    assert get_lot(store, lot_d).quantity_seeds == 300
    assert variance_report(store, audit_id)["open_variances"] == 0
    actions = [
        str(row["action"])
        for row in store.fetch_all(
            "SELECT action FROM audit_log WHERE entity = 'inventory_audit' ORDER BY id"
        )
    ]
    assert actions[:2] == ["inventory.plan", "inventory.start"]
    assert "inventory.resolve" in actions and "inventory.complete" in actions


def test_resolve_discarded_depleted_and_already_moved(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    chamber_id = active_chamber(store)
    gone, revived, waived, moved = (
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=100)
        for n in (2, 3, 4, 5)
    )
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, gone, 90)
    count(store, audit_id, revived, 150)
    count(store, audit_id, moved, 80)
    with pytest.raises(RuleRefusedError, match="was not counted"):
        resolve(store, audit_id, waived, "accepted", "skip")

    discard_lot(store, gone, reason="infestation found during count")
    with pytest.raises(RuleRefusedError, match="discarded"):
        resolve(store, audit_id, gone, "adjusted", "correct it")
    audit = get_audit_by_code(store, "AUD-1")
    assert count_for_lot(store, audit, gone).resolution == "unresolved"
    resolve(store, audit_id, gone, "accepted", "lot condemned")

    adjust_lot_quantity(store, revived, delta=-100, reason="sown in error, paperwork pending")
    assert get_lot(store, revived).status == "depleted"
    resolve(store, audit_id, revived, "adjusted", "found on shelf")
    lot = get_lot(store, revived)
    assert (lot.quantity_seeds, lot.status) == (150, "available")

    adjust_lot_quantity(store, moved, delta=-20, reason="distribution shipped mid-count")
    resolve(store, audit_id, moved, "adjusted", "already corrected")
    assert get_lot(store, moved).quantity_seeds == 80
    detail = store.fetch_one(
        "SELECT detail FROM audit_log WHERE action = 'inventory.resolve'"
        " AND detail LIKE '%already at counted%'"
    )
    assert detail is not None
    complete_audit(store, audit_id, completed_date="2026-05-23", waiver_reason="jar missing")


def test_overdue_audits(store: Store, seeded_ids: dict[str, int]) -> None:
    late = plan(store, "AUD-LATE", planned_date="2026-05-01", chamber_id=seeded_ids["chamber"])
    plan(store, "AUD-FUTURE", planned_date="2026-06-10")
    stalled = started(
        store, "AUD-STALL", planned_date="2026-05-25", chamber_id=seeded_ids["chamber"]
    )
    count(store, stalled, seeded_ids["lot"], 5000)
    overdue = overdue_audits(store)
    assert [row["audit_code"] for row in overdue] == ["AUD-LATE", "AUD-STALL"]
    assert overdue[0]["days_overdue"] == 31 and overdue[0]["chamber_code"] == "BASE-1"
    assert (overdue[1]["lots_expected"], overdue[1]["lots_counted"]) == (1, 1)
    assert [row["audit_code"] for row in overdue_audits(store, grace_days=10)] == ["AUD-LATE"]
    cancel_audit(store, late, reason="superseded")
    assert [row["audit_code"] for row in overdue_audits(store)] == ["AUD-STALL"]
    with pytest.raises(ValidationError, match="grace_days"):
        overdue_audits(store, grace_days=-1)


def test_chamber_audit_coverage(store: Store, seeded_ids: dict[str, int]) -> None:
    active_chamber(store)
    retired = active_chamber(store, "OLD-1")
    set_chamber_status(store, retired, "decommissioned")
    before = chamber_audit_coverage(store)
    assert [row["chamber_code"] for row in before] == ["ACT-1", "BASE-1"]
    assert all(row["audit_due"] and row["days_since_last_audit"] is None for row in before)

    audit_id = started(store, chamber_id=seeded_ids["chamber"])
    count(store, audit_id, seeded_ids["lot"], 5000)
    complete_audit(store, audit_id, completed_date="2026-05-22")
    rows = {row["chamber_code"]: row for row in chamber_audit_coverage(store)}
    assert rows["BASE-1"]["last_audit_code"] == "AUD-1"
    assert rows["BASE-1"]["days_since_last_audit"] == 10
    assert rows["BASE-1"]["audit_due"] is False and rows["ACT-1"]["audit_due"] is True
    assert rows["BASE-1"]["live_lots"] == 1 and rows["ACT-1"]["live_lots"] == 0
    strict = {row["chamber_code"]: row for row in chamber_audit_coverage(store, interval_days=5)}
    assert strict["BASE-1"]["audit_due"] is True

    whole = started(store, "AUD-ALL", planned_date="2026-05-28")
    count(store, whole, seeded_ids["lot"], 5000, counted_date="2026-05-29")
    complete_audit(store, whole, completed_date="2026-05-30")
    covered = {row["chamber_code"]: row for row in chamber_audit_coverage(store)}
    assert covered["ACT-1"]["last_completed_date"] == "2026-05-30"
    assert covered["ACT-1"]["last_audit_code"] == "AUD-ALL"
    assert covered["ACT-1"]["audit_due"] is False
