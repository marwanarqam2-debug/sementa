"""Fulfilment CLI: empty states and the lifecycle through the parser."""

import pytest

from conftest import run, run_json
from test_fulfilment_depth import seed_cli_db


def test_fulfilment_cli_empty(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json(db, capsys, "fulfilment", "dashboard")
    assert code == 0
    assert isinstance(payload, dict) and payload["healthy"] is True
    assert run(db, "fulfilment", "queue") == 0
    assert run(db, "fulfilment", "overdue") == 0
    assert run(db, "fulfilment", "glossary") == 0
    assert run(db, "fulfilment", "faq") == 0
    assert run(db, "fulfilment", "methods") == 0
    assert run(db, "fulfilment", "checklist", "dispatch") == 0
    assert run(db, "fulfilment", "checklist", "winging_it") == 2


def test_fulfilment_cli_lifecycle(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_db(db)
    code, payload = run_json(
        db,
        capsys,
        "fulfilment",
        "backorder-create",
        "--code",
        "BO-1",
        "--request-id",
        "1",
        "--accession-id",
        "1",
        "--quantity-wanted",
        "300",
        "--priority",
        "high",
        "--needed-by",
        "2026-09-01",
        "--notes",
        "planting",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "waiting"
    code, payload = run_json(db, capsys, "fulfilment", "queue")
    assert code == 0 and isinstance(payload, list) and payload[0]["code"] == "BO-1"
    code, payload = run_json(
        db,
        capsys,
        "fulfilment",
        "reserve",
        "--code",
        "RSV-1",
        "--lot-id",
        "1",
        "--request-id",
        "1",
        "--quantity-seeds",
        "300",
        "--reason",
        "paperwork",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "held"
    code, payload = run_json(
        db, capsys, "fulfilment", "fill", "1", "--lot-id", "1", "--quantity-seeds", "120"
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["status"] == "partially_filled"
    code, payload = run_json(db, capsys, "fulfilment", "rates")
    assert code == 0 and isinstance(payload, dict)
    overall = payload["overall"]
    assert isinstance(overall, dict) and overall["fulfilment_rate_percent"] == 40.0
    code, payload = run_json(db, capsys, "fulfilment", "preview-sweep")
    assert code == 0 and isinstance(payload, dict)
    assert payload["backorders_to_expire"] == []
    assert run(db, "fulfilment", "briefing") == 0
    assert run(db, "fulfilment", "quality", "1") == 0
    assert run(db, "fulfilment", "portfolio-quality") == 0
    assert run(db, "fulfilment", "lot", "1") == 0
    assert run(db, "fulfilment", "sweep") == 0
    # Over-reserving through the CLI is a domain refusal, exit 1.
    code, _payload = run_json(
        db,
        capsys,
        "fulfilment",
        "reserve",
        "--code",
        "RSV-2",
        "--lot-id",
        "1",
        "--request-id",
        "1",
        "--quantity-seeds",
        "99999",
        "--reason",
        "greedy",
    )
    assert code == 1
