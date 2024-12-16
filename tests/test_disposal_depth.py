"""Disposal reports, depth, guidance, and the disposal CLI group."""

import datetime

import pytest

from conftest import run, run_json, run_ok, seed_cli_lot
from sementa import disposal, disposal_depth, disposal_reports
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


def test_order_summary_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["lot"])
    summary = disposal_reports.order_summary(store, ids["uncertified"])
    assert summary["total_seeds"] == 300 and summary["item_count"] == 1
    assert "certificate" in str(summary["next_step"])
    items = summary["items"]
    assert items[0]["lot_code"] == "LOT-1"  # type: ignore[index]

    dashboard = disposal_reports.disposal_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "past their scheduled date" in attention
    assert "uncertified beyond" in attention
    assert dashboard["orders_by_status"] == {
        "requested": 1,
        "approved": 1,
        "executed": 1,
        "certified": 1,
    }


def test_dashboard_healthy_and_empty_manifest_flag(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    assert disposal_reports.disposal_dashboard(store)["healthy"] is True
    order_id = make_order(store, scheduled_date="2026-12-01")
    disposal.approve_order(store, order_id, approved_by="M. Haddad")
    dashboard = disposal_reports.disposal_dashboard(store)
    assert dashboard["healthy"] is False  # approved but nothing to destroy
    assert dashboard["empty_approved_orders"] == ["DST-2026-01"]


def test_briefings(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["lot"])
    briefing = disposal_depth.briefing(store)
    assert briefing["open_orders"] == 3
    assert "missed their scheduled date" in str(briefing["reading"])
    assert briefing["seeds_awaiting_destruction"] == 300  # pending + overdue
    overdue_reading = disposal_depth.order_briefing(store, ids["overdue"])
    assert "date has passed" in str(overdue_reading["reading"])
    certified_reading = disposal_depth.order_briefing(store, ids["certified"])
    assert "CERT-2025-9" in str(certified_reading["reading"])
    pending_reading = disposal_depth.order_briefing(store, ids["pending"])
    assert "await a second person's approval" in str(pending_reading["reading"])


def test_quality_and_portfolio(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["lot"])
    overdue_quality = disposal_depth.order_quality(store, ids["overdue"])
    assert overdue_quality["score"] == 70.0  # 100 - 30 overdue
    empty_id = make_order(store, code="DST-EMPTY", scheduled_date=None, notes="")
    empty_quality = disposal_depth.order_quality(store, empty_id)
    assert empty_quality["score"] == 65.0  # empty manifest, undated, no notes
    portfolio = disposal_depth.portfolio_quality(store)
    codes = [row["order_code"] for row in portfolio]
    assert codes[0] == "DST-EMPTY" and "DST-CERT" not in codes  # worst first
    assert codes[-1] == "DST-PEND"


def test_previews(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["lot"])
    self_approval = disposal_depth.approve_preview(store, ids["pending"], approved_by="S. Okafor")
    assert self_approval["ready"] is False
    blockers = self_approval["blockers"]
    assert any("cannot approve" in line for line in blockers)  # type: ignore[union-attr]
    ready = disposal_depth.approve_preview(store, ids["pending"], approved_by="M. Haddad")
    assert ready["ready"] is True and ready["total_seeds"] == 100

    no_witness = disposal_depth.execute_preview(store, ids["overdue"])
    assert no_witness["ready"] is False
    blockers = no_witness["blockers"]
    assert any("witness is required" in line for line in blockers)  # type: ignore[union-attr]
    requester = disposal_depth.execute_preview(store, ids["overdue"], witness="s. okafor")
    assert requester["ready"] is False
    witnessed = disposal_depth.execute_preview(store, ids["overdue"], witness="J. Lind")
    assert witnessed["ready"] is True and witnessed["days_overdue"] == 12


def test_guidance_and_methods(store: Store) -> None:
    for phase in (
        "requesting",
        "approval",
        "staging",
        "execution",
        "certification",
        "review",
    ):
        assert disposal_depth.checklist(store, phase)["step_count"] == 13
    with pytest.raises(ValidationError, match="phase"):
        disposal_depth.checklist(store, "lunch")
    assert len(disposal_depth.glossary(store)["terms"]) == 46  # type: ignore[arg-type]
    assert len(disposal_depth.frequently_asked(store)["questions"]) == 10  # type: ignore[arg-type]
    methods = disposal_depth.method_notes(store)
    assert methods["approval_stale_days"] == 14
    assert methods["certificate_stale_days"] == 30


def test_disposal_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_lot(db)
    run_ok(
        db,
        "disposal",
        "request",
        "--code",
        "DST-2026-01",
        "--reason",
        "non_viable",
        "--method",
        "incineration",
        "--requested-by",
        "S. Okafor",
        "--scheduled-date",
        "2026-06-10",
    )
    assert run(db, "disposal", "pending") == 1  # exit 1 while awaiting approval
    run_ok(
        db,
        "disposal",
        "add-item",
        "--code",
        "DST-2026-01-A",
        "--order-id",
        "1",
        "--lot-id",
        "1",
        "--quantity-seeds",
        "1200",
    )
    code, payload = run_json(
        db, capsys, "disposal", "preview-approve", "1", "--approved-by", "S. Okafor"
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert run(db, "disposal", "approve", "1", "--approved-by", "S. Okafor") == 1
    run_ok(db, "disposal", "approve", "1", "--approved-by", "M. Haddad")
    assert run(db, "disposal", "pending") == 0
    assert run(db, "disposal", "execute", "1", "--witness", "S. Okafor") == 1
    run_ok(db, "disposal", "execute", "1", "--witness", "J. Lind")
    assert run(db, "disposal", "uncertified") == 1
    run_ok(db, "disposal", "certify", "1", "--certificate-reference", "CERT-8841")
    assert run(db, "disposal", "uncertified") == 0
    assert run(db, "disposal", "dashboard") == 0
    code, payload = run_json(db, capsys, "disposal", "order-list", "--status", "certified")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "disposal", "summary", "1")
    assert code == 0 and payload["total_seeds"] == 1200  # type: ignore[index]


def test_disposal_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("disposal", "glossary"),
        ("disposal", "faq"),
        ("disposal", "methods"),
        ("disposal", "by-method"),
        ("disposal", "by-reason"),
        ("disposal", "destroyed"),
        ("disposal", "briefing"),
        ("disposal", "portfolio-quality"),
        ("disposal", "checklist", "execution"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "disposal", "dashboard") == 0  # empty programme is healthy
    assert run(db, "disposal", "overdue") == 0
    assert run(db, "disposal", "due-soon") == 0
    code, payload = run_json(db, capsys, "disposal", "item-list")
    assert code == 0 and payload == []


def test_analysis_trend_requesters_adherence_backlog(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    from sementa import disposal_analysis

    assert disposal_analysis.destruction_trend(store) == []
    assert disposal_analysis.schedule_adherence(store)["executed_orders"] == 0
    seed_programme(store, seeded_ids["lot"])
    trend = disposal_analysis.destruction_trend(store)
    assert [row["year"] for row in trend] == sorted(row["year"] for row in trend)
    assert sum(int(str(row["seeds"])) for row in trend) == 700
    requesters = disposal_analysis.requester_summary(store)
    assert requesters[0]["requested_by"] == "S. Okafor"
    adherence = disposal_analysis.schedule_adherence(store)
    assert int(str(adherence["executed_orders"])) >= 2
    backlog = disposal_analysis.backlog_forecast(store)
    assert backlog and backlog[0]["waiting_for"] in ("approval", "execution", "certificate")
    waits = [int(str(row["days_waiting"])) for row in backlog]
    assert waits == sorted(waits, reverse=True)
