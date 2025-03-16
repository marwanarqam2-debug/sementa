"""Disposal reports, depth, guidance, and the disposal CLI group."""

import datetime

import pytest

from sementa import disposal, disposal_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_disposal import make_item, make_order


def seed_programme(store: Store, lot_id: int) -> dict[str, int]:
    """Pending, overdue, uncertified, and certified orders side by side."""
    pending = make_order(store, code="DST-PEND", scheduled_date="2026-06-20")
    make_item(store, pending, lot_id, code="DST-PEND-A", quantity_seeds=100)

    overdue = make_order(store, code="DST-OVER", scheduled_date="2026-05-20")
    make_item(store, overdue, lot_id, code="DST-OVER-A", quantity_seeds=200)
    disposal.approve_order(store, overdue, approved_by="M. Haddad")

    uncertified = make_order(
        store,
        code="DST-EXEC",
        reason="contaminated",
        method="autoclave",
        scheduled_date="2026-04-02",
    )
    make_item(store, uncertified, lot_id, code="DST-EXEC-A", quantity_seeds=300)
    disposal.approve_order(store, uncertified, approved_by="M. Haddad")
    disposal.execute_order(store, uncertified, witness="J. Lind", executed_date="2026-04-01")

    certified = make_order(store, code="DST-CERT", scheduled_date="2025-11-10")
    make_item(store, certified, lot_id, code="DST-CERT-A", quantity_seeds=400)
    disposal.approve_order(store, certified, approved_by="M. Haddad")
    disposal.execute_order(store, certified, witness="J. Lind", executed_date="2025-11-15")
    disposal.certify_order(store, certified, certificate_reference="CERT-2025-9")
    return {
        "pending": pending,
        "overdue": overdue,
        "uncertified": uncertified,
        "certified": certified,
    }


def test_pending_overdue_uncertified_queues(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["lot"])
    pending = disposal_reports.pending_approvals(store)
    assert [row["code"] for row in pending] == ["DST-PEND"]
    assert pending[0]["total_seeds"] == 100 and pending[0]["stale"] is False
    order = disposal.get_order(store, ids["pending"])
    later = disposal.requested_on(order) + datetime.timedelta(days=20)
    aged = disposal_reports.pending_approvals(store, today=later)
    assert aged[0]["age_days"] == 20 and aged[0]["stale"] is True

    overdue = disposal_reports.overdue_executions(store)
    assert [row["code"] for row in overdue] == ["DST-OVER"]
    assert overdue[0]["days_overdue"] == 12  # due 05-20, today 06-01

    uncertified = disposal_reports.uncertified_executions(store)
    assert [row["code"] for row in uncertified] == ["DST-EXEC"]
    assert uncertified[0]["days_since_execution"] == 61
    assert uncertified[0]["stale"] is True


def test_due_soon_window(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["lot"])
    assert disposal_reports.executions_due_soon(store) == []
    soon_id = make_order(store, code="DST-SOON", scheduled_date="2026-06-05")
    make_item(store, soon_id, seeded_ids["lot"], code="DST-SOON-A", quantity_seeds=10)
    disposal.approve_order(store, soon_id, approved_by="M. Haddad")
    soon = disposal_reports.executions_due_soon(store)
    assert [row["code"] for row in soon] == ["DST-SOON"]
    assert soon[0]["days_until_due"] == 4
    assert disposal_reports.executions_due_soon(store, within_days=3) == []
    with pytest.raises(ValidationError, match="within_days"):
        disposal_reports.executions_due_soon(store, within_days=-1)


def test_breakdowns_and_destroyed_by_year(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["lot"])
    methods = {row["method"]: row for row in disposal_reports.method_breakdown(store)}
    assert methods["incineration"]["seeds_destroyed"] == 400
    assert methods["incineration"]["share_of_destroyed_percent"] == 57.1
    assert methods["autoclave"]["seeds_destroyed"] == 300  # uncertified counts
    assert methods["deep_burial"]["orders"] == 0  # shape stays stable
    assert methods["deep_burial"]["share_of_destroyed_percent"] == 0.0

    reasons = {row["reason"]: row for row in disposal_reports.reason_breakdown(store)}
    assert reasons["contaminated"]["executed"] == 1
    assert reasons["non_viable"]["certified"] == 1
    assert reasons["non_viable"]["requested"] == 1

    years = disposal_reports.seeds_destroyed_by_year(store)
    assert [(row["year"], row["seeds_destroyed"]) for row in years] == [
        (2025, 400),
        (2026, 300),
    ]
    assert years[1]["by_method"]["autoclave"] == 300  # type: ignore[index]
    assert years[0]["orders"] == 1
