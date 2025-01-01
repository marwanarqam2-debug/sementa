"""Document reports, depth, guidance, and the documents CLI group."""

import datetime

import pytest

from conftest import run, run_json, run_ok
from sementa import documents, documents_depth, documents_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_documents import make_document, make_live, sign


def seed_register(store: Store) -> dict[str, int]:
    """One overdue live text, one due soon unsigned, drafts behind."""
    overdue = make_live(store, effective_date="2025-05-01", review_due_date="2026-05-01")
    sign(
        store,
        overdue,
        acknowledged_date="2026-04-01",
        training_required=True,
    )
    sign(store, overdue, code="ACK-2", staff_name="M. Haddad")
    due_soon = make_live(
        store,
        code="SOP-VIA-001",
        title="Germination testing procedure",
        area="viability",
        owner="M. Haddad",
        effective_date="2025-07-15",
        review_due_date="2026-07-15",
    )
    draft = make_document(
        store,
        code="POL-SAF-001",
        title="Chemical safety policy",
        doc_type="policy",
        area="safety",
        notes="",
    )
    in_review = make_document(
        store,
        code="FRM-DIS-001",
        title="Distribution packing form",
        doc_type="form",
        area="distribution",
        review_due_date="2027-06-01",
    )
    documents.submit_document(store, in_review)
    return {"overdue": overdue, "due_soon": due_soon, "draft": draft, "in_review": in_review}


def test_review_queue_and_overdue(store: Store) -> None:
    seed_register(store)
    queue = documents_reports.review_queue(store)
    assert [row["code"] for row in queue] == ["SOP-STO-001", "SOP-VIA-001"]
    assert queue[0]["overdue"] is True and queue[0]["days_overdue"] == 31
    assert queue[1]["due_soon"] is True and queue[1]["days_to_review"] == 44
    assert [r["code"] for r in documents_reports.review_queue(store, within_days=30)] == [
        "SOP-STO-001"
    ]
    overdue = documents_reports.overdue_reviews(store)
    assert [row["code"] for row in overdue] == ["SOP-STO-001"]
    with pytest.raises(ValidationError, match="within_days"):
        documents_reports.review_queue(store, within_days=-1)
    later = documents_reports.overdue_reviews(store, today=datetime.date(2026, 8, 1))
    assert [row["code"] for row in later] == ["SOP-STO-001", "SOP-VIA-001"]


def test_coverage_and_training_queue(store: Store) -> None:
    seed_register(store)
    coverage = {row["code"]: row for row in documents_reports.acknowledgement_coverage(store)}
    assert coverage["SOP-STO-001"]["acknowledged_count"] == 2
    assert coverage["SOP-STO-001"]["staff"] == ["J. Lind", "M. Haddad"]
    assert coverage["SOP-STO-001"]["training_outstanding_staff"] == ["J. Lind"]
    assert coverage["SOP-VIA-001"]["unacknowledged"] is True
    assert "POL-SAF-001" not in coverage  # unsigned draft is not coverage
    queue = documents_reports.training_queue(store)
    assert [row["code"] for row in queue] == ["ACK-1"]
    assert queue[0]["days_outstanding"] == 61 and queue[0]["stale"] is True
    assert queue[0]["document_code"] == "SOP-STO-001"


def test_owners_and_breakdown(store: Store) -> None:
    seed_register(store)
    owners = documents_reports.owner_workload(store)
    assert owners[0]["owner"] == "S. Okafor"  # overdue review leads
    assert owners[0]["overdue_reviews"] == 1
    assert owners[0]["training_outstanding"] == 1
    assert owners[0]["draft"] == 1 and owners[0]["in_review"] == 1
    breakdown = documents_reports.area_type_breakdown(store)
    areas = {row["area"]: row for row in breakdown["areas"]}
    assert areas["storage"]["effective"] == 1
    assert areas["storage"]["overdue_reviews"] == 1
    assert areas["facilities"]["effective"] == 0  # grid shape is stable
    types = {row["doc_type"]: row for row in breakdown["doc_types"]}
    assert types["procedure"]["effective"] == 2
    assert types["manual"]["effective"] == 0


def test_summary_and_dashboard(store: Store) -> None:
    ids = seed_register(store)
    summary = documents_reports.document_summary(store, ids["overdue"])
    assert summary["acknowledged_count"] == 2
    assert summary["training_outstanding"] == 1
    assert summary["overdue"] is True and summary["days_to_review"] == -31
    dashboard = documents_reports.documents_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "past their review date" in attention
    assert "no acknowledgements" in attention
    assert dashboard["documents_by_status"] == {
        "draft": 1,
        "in_review": 1,
        "effective": 2,
    }


def test_dashboard_healthy_when_current(store: Store) -> None:
    live_id = make_live(store)
    sign(store, live_id)
    dashboard = documents_reports.documents_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []
    assert documents_reports.review_queue(store) == []


def test_briefings(store: Store) -> None:
    ids = seed_register(store)
    briefing = documents_depth.briefing(store)
    assert briefing["overdue_reviews"] == ["SOP-STO-001"]
    assert "past their review date" in str(briefing["reading"])
    assert briefing["unacknowledged_effective"] == ["SOP-VIA-001"]
    reading = documents_depth.document_briefing(store, ids["overdue"])
    assert "review overdue" in str(reading["reading"])
    draft_reading = documents_depth.document_briefing(store, ids["draft"])
    assert "not yet reviewed" in str(draft_reading["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_register(store)
    quality = documents_depth.document_quality(store, ids["overdue"])
    assert quality["score"] == 65.0  # 100 - 30 overdue - 5 training owed
    assert any("overdue" in line for line in quality["findings"])  # type: ignore[union-attr]
    unsigned = documents_depth.document_quality(store, ids["due_soon"])
    assert unsigned["score"] == 75.0  # 100 - 10 due soon - 15 unsigned
    portfolio = documents_depth.portfolio_quality(store)
    assert portfolio[0]["document_code"] == "SOP-STO-001"  # worst first
    assert {row["document_code"] for row in portfolio} == {
        "SOP-STO-001",
        "SOP-VIA-001",
        "POL-SAF-001",
        "FRM-DIS-001",
    }


def test_previews(store: Store) -> None:
    ids = seed_register(store)
    preview = documents_depth.make_effective_preview(store, ids["in_review"])
    assert preview["ready"] is True and preview["blockers"] == []
    blocked = documents_depth.make_effective_preview(
        store, ids["draft"], review_due_date="2027-06-01"
    )
    assert blocked["ready"] is False
    assert any("in review" in line for line in blocked["blockers"])  # type: ignore[union-attr]
    duplicate = documents_depth.acknowledge_preview(
        store, document_id=ids["overdue"], staff_name="j. lind"
    )
    assert duplicate["ready"] is False
    assert any("duplicate" in line for line in duplicate["blockers"])  # type: ignore[union-attr]
    fresh = documents_depth.acknowledge_preview(
        store, document_id=ids["due_soon"], staff_name="A. Curator"
    )
    assert fresh["ready"] is True and fresh["acknowledged_count"] == 0
    # Previews write nothing.
    assert documents.get_document(store, ids["in_review"]).status == "in_review"


def test_guidance_and_methods(store: Store) -> None:
    for phase in (
        "drafting",
        "review",
        "approval",
        "acknowledgement",
        "training",
        "periodic_review",
    ):
        assert documents_depth.checklist(store, phase)["step_count"] == 30
    for phase in ("quality_control", "records"):
        assert documents_depth.checklist(store, phase)["step_count"] == 20
    with pytest.raises(ValidationError, match="phase"):
        documents_depth.checklist(store, "lunch")
    terms = documents_depth.glossary(store)["terms"]
    assert len(terms) == 156  # type: ignore[arg-type]
    questions = documents_depth.frequently_asked(store)["questions"]
    assert len(questions) == 20  # type: ignore[arg-type]
    methods = documents_depth.method_notes(store)
    assert methods["review_warning_days"] == 60
    assert methods["training_stale_days"] == 30


def test_documents_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "documents",
        "create",
        "--code",
        "SOP-STO-001",
        "--title",
        "Base vault storage procedure",
        "--doc-type",
        "procedure",
        "--owner",
        "S. Okafor",
        "--area",
        "storage",
        "--version-label",
        "3.2",
        "--notes",
        "annual re-read",
    )
    assert run(db, "documents", "make-effective", "1", "--review-due-date", "2026-05-01") == 1
    run_ok(db, "documents", "submit", "1")
    code, payload = run_json(db, capsys, "documents", "preview-effective", "1")
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    run_ok(
        db,
        "documents",
        "make-effective",
        "1",
        "--effective-date",
        "2026-05-01",
        "--review-due-date",
        "2026-05-20",
    )
    assert run(db, "documents", "review-queue") == 1  # review already past
    assert run(db, "documents", "overdue-reviews") == 1
    run_ok(
        db,
        "documents",
        "acknowledge",
        "--code",
        "ACK-1",
        "--document-id",
        "1",
        "--staff-name",
        "J. Lind",
        "--acknowledged-date",
        "2026-05-10",
        "--training-required",
    )
    assert (
        run(
            db,
            "documents",
            "acknowledge",
            "--code",
            "ACK-2",
            "--document-id",
            "1",
            "--staff-name",
            "j. lind",
        )
        == 1
    )
    run_ok(db, "documents", "complete-training", "1")
    code, payload = run_json(db, capsys, "documents", "list", "--status", "effective")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "documents", "checklist", "approval")
    assert code == 0 and payload["phase"] == "approval"  # type: ignore[index]
    assert run(db, "documents", "dashboard") == 1  # overdue review still flags


def test_documents_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("documents", "glossary"),
        ("documents", "faq"),
        ("documents", "methods"),
        ("documents", "coverage"),
        ("documents", "owners"),
        ("documents", "breakdown"),
        ("documents", "briefing"),
        ("documents", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "documents", "dashboard") == 0  # empty register is healthy
    assert run(db, "documents", "review-queue") == 0
    code, payload = run_json(db, capsys, "documents", "ack-list")
    assert code == 0 and payload == []


def test_analysis_horizon_trend_risk_lineage(store: Store) -> None:
    from sementa import documents_analysis

    assert documents_analysis.review_horizon(store) == []
    assert documents_analysis.acknowledgement_trend(store) == []
    seed_register(store)
    horizon = documents_analysis.review_horizon(store)
    assert horizon and all(int(str(row["documents"])) >= 1 for row in horizon)
    trend = documents_analysis.acknowledgement_trend(store)
    assert trend and sum(int(str(row["acknowledgements"])) for row in trend) >= 1
    risk = documents_analysis.owner_risk(store)
    assert risk and int(str(risk[0]["open"])) >= 1
    lineage = documents_analysis.version_lineage(store)
    assert isinstance(lineage, list)
