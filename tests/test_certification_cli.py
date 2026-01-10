"""Certification CLI: guidance, reports, and flagged queues."""

import pytest

from conftest import run, run_json_line
from sementa.store import Store
from test_certification import make_application, make_certified


def _seed(db: str) -> None:
    store = Store(db, actor="curator")
    make_certified(store)
    second = make_application(store, 1, code="APP-2")
    from sementa import certification

    certification.submit_application(store, second, submitted_date="2026-05-10")
    store.close()


def test_cli_guidance_answers_empty(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json_line(db, capsys, "certification checklist scheme_standards")
    assert code == 0
    assert payload["step_count"] == 40  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "certification glossary")
    assert code == 0
    assert len(payload["terms"]) == 120  # type: ignore[index,arg-type]
    code, payload = run_json_line(db, capsys, "certification faq")
    assert code == 0
    assert len(payload["questions"]) == 48  # type: ignore[index,arg-type]
    code, payload = run_json_line(db, capsys, "certification methods")
    assert code == 0
    assert payload  # type: ignore[truthy-bool]


def test_cli_reports_on_seeded_register(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed(db)
    for command in (
        "certification scheme-list",
        "certification application-list",
        "certification decision-list",
        "certification decision-outcomes",
        "certification label-summary",
        "certification fee-summary",
        "certification export-summary",
        "certification scenarios",
        "certification seasonal-readiness",
    ):
        code, payload = run_json_line(db, capsys, command)
        assert code == 0, command
        assert payload is not None


def test_cli_flagged_queues_exit_one(db: str) -> None:
    _seed(db)
    assert run(db, "certification", "awaiting-inspection") == 1
    assert run(db, "certification", "awaiting-lab-test") == 1
    assert run(db, "certification", "dashboard") == 0


def test_cli_traces_and_briefing(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed(db)
    code, payload = run_json_line(db, capsys, "certification certificate-briefing 1")
    assert code == 0
    assert payload["decision_code"] == "DEC-1"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "certification application-trace 1")
    assert code == 0
    assert payload["application"]["application_code"] == "APP-1"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "certification scheme-trace 1")
    assert code == 0
    assert payload["scheme"]["scheme_code"] == "SCH-1"  # type: ignore[index]
