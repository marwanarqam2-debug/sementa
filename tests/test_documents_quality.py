"""Documents quality and portfolio cases."""

import pytest

from conftest import run, run_json, run_ok
from sementa import documents, documents_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_documents_depth import seed_register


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
        assert documents_depth.checklist(store, phase)["step_count"] == 35
    for phase in ("quality_control", "records"):
        assert documents_depth.checklist(store, phase)["step_count"] == 25
    with pytest.raises(ValidationError, match="phase"):
        documents_depth.checklist(store, "lunch")
    terms = documents_depth.glossary(store)["terms"]
    assert len(terms) == 174  # type: ignore[arg-type]
    questions = documents_depth.frequently_asked(store)["questions"]
    assert len(questions) == 26  # type: ignore[arg-type]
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
