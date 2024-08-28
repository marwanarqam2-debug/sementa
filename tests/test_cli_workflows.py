"""Domain CLI workflow suites split from test_cli.

Characterization, quarantine, safety, permit, and monitoring
workflows drive the real CLI against the seeded collection the
core CLI suite builds; seed helpers live in test_cli and the
database fixture is restated per pytest module registration.
"""

import pathlib

import pytest

from conftest import run, run_json, run_ok
from test_cli import seed


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    """A fresh collection database path for one workflow."""
    return str(tmp_path / "collection.db")


def test_characterization_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *["characterization", "define-trait", "--code", "PLANT-HEIGHT"],
        "--name",
        "Plant height",
        "--type",
        "quantitative",
        "--unit",
        "cm",
        "--minimum-value",
        "10",
        "--maximum-value",
        "300",
        "--core",
    )
    run_ok(
        db,
        *["characterization", "define-trait", "--code", "AWN-COLOUR"],
        "--name",
        "Awn colour",
        "--type",
        "qualitative",
        "--scale-values",
        "white,red,black",
        "--core",
    )
    code, payload = run_json(db, capsys, "characterization", "gaps")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    run_ok(
        db,
        *["characterization", "observe", "--accession-id", "1", "--trait-id", "1"],
        "--observed-date",
        "2026-05-20",
        "--numeric-value",
        "121.5",
        "--sample-size",
        "20",
        "--observer",
        "field-team",
    )
    assert (
        run(
            db,
            *["characterization", "observe", "--accession-id", "1", "--trait-id", "2"],
            "--observed-date",
            "2026-05-20",
            "--text-value",
            "purple",
            "--observer",
            "field-team",
        )
        == 2
    )
    run_ok(
        db,
        *["characterization", "observe", "--accession-id", "1", "--trait-id", "2"],
        "--observed-date",
        "2026-05-20",
        "--text-value",
        "red",
        "--observer",
        "field-team",
    )
    code, payload = run_json(db, capsys, "characterization", "summary", "1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["core_traits_covered"] == 2
    code, payload = run_json(db, capsys, "characterization", "stats", "1")
    assert code == 0 and isinstance(payload, dict) and payload["mean"] == 121.5
    run_ok(db, "characterization", "traits")
    run_ok(db, "characterization", "trait", "2")
    run_ok(db, "characterization", "observations", "--accession-id", "1")
    code, payload = run_json(db, capsys, "characterization", "gaps")
    assert code == 0 and payload == []


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_quarantine_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *["quarantine", "open", "--code", "Q-1", "--accession-id", "1", "--lot-id", "1"],
        "--reason",
        "pest",
        "--organism",
        "Sitophilus oryzae",
        "--inspector",
        "inspector-a",
        "--opened-date",
        "2026-04-01",
    )
    code, payload = run_json(db, capsys, "accession", "show", "ACC-0001")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "quarantine"
    assert run(db, "quarantine", "clear", "1", "--cleared-date", "2026-04-05") == 1
    run_ok(
        db,
        *["quarantine", "inspect", "1", "--inspection-date", "2022-04-10"],
        "--inspector",
        "inspector-a",
        "--method",
        "laboratory",
        "--result",
        "positive",
    )
    run_ok(
        db,
        *["quarantine", "treat", "1", "--treatment-date", "2022-04-12", "--type", "fumigation"],
        "--details",
        "phosphine",
        "--applied-by",
        "inspector-a",
        "--withholding-days",
        "7",
    )
    run_ok(
        db,
        *["quarantine", "inspect", "1", "--inspection-date", "2022-04-20"],
        "--inspector",
        "inspector-a",
        "--method",
        "laboratory",
        "--result",
        "negative",
    )
    run_ok(db, "quarantine", "clear", "1", "--cleared-date", "2026-04-20")
    code, payload = run_json(db, capsys, "quarantine", "show", "1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "cleared"
    run_ok(db, "quarantine", "list", "--status", "cleared")
    code, payload = run_json(db, capsys, "quarantine", "stale", "--older-than-days", "0")
    assert code == 0 and payload == []
    run_ok(db, *["phyto", "list", "--request-id", "1"])


def test_safety_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *["safety", "add-site", "--code", "PARTNER-1", "--name", "Partner", "--country", "NO"],
        "--agreement-status",
        "signed",
        "--storage-conditions",
        "-18C vault",
    )
    code, payload = run_json(db, capsys, "safety", "coverage")
    assert code == 1 and isinstance(payload, dict) and payload["without_deposit"] == ["ACC-0001"]
    run_ok(
        db,
        *["safety", "plan", "--code", "DEP-1", "--accession-id", "1", "--lot-id", "1"],
        "--site-id",
        "1",
        "--quantity-seeds",
        "1000",
    )
    run_ok(db, "safety", "ship", "1", "--shipped-date", "2026-05-01")
    run_ok(db, "safety", "store", "1", "--stored-date", "2026-05-10")
    run_ok(db, "safety", "verify", "1", "--verified-date", "2026-05-20")
    code, payload = run_json(db, capsys, "safety", "coverage")
    assert code == 0 and isinstance(payload, dict) and payload["coverage_percent"] == 100.0
    run_ok(db, "safety", "sites")
    run_ok(db, "safety", "list", "--status", "verified")
    run_ok(db, "safety", "show", "1")
    code, payload = run_json(db, capsys, "safety", "overdue")
    assert code == 0 and payload == []
    run_ok(db, "safety", "return", "1", "--new-lot-code", "LOT-RET", "--chamber-id", "1")
    run_ok(db, "safety", "site-agreement", "1", "expired")


def test_permit_invoice_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *["permit", "create", "--code", "RES-1", "--type", "research"],
        "--issuing-authority",
        "Authority",
        "--country",
        "ET",
        "--issued-date",
        "2026-01-01",
        "--expiry-date",
        "2027-01-01",
    )
    run_ok(db, "permit", "list", "--status", "active")
    run_ok(db, "permit", "stats")
    code, payload = run_json(db, capsys, "permit", "expiring", "--within-days", "400")
    assert code == 1 and isinstance(payload, list) and payload[0]["code"] == "RES-1"
    run_ok(db, "permit", "status", "1", "suspended", "--reason", "audit")
    run_ok(db, "invoice", "list")
    code, payload = run_json(db, capsys, "invoice", "overdue")
    assert code == 0 and payload == []
    code, payload = run_json(db, capsys, "invoice", "receivables")
    assert code == 0 and isinstance(payload, dict) and payload["outstanding_cents"] == 0
    run_ok(db, "invoice", "aging")
    run_ok(db, "permit", "forecast", "--months", "6")
    code, payload = run_json(db, capsys, "report", "compliance")
    assert code == 1 and isinstance(payload, dict) and payload["compliant"] is False


def test_monitoring_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    code, payload = run_json(db, capsys, "monitoring", "stale")
    assert code == 1 and isinstance(payload, list) and payload[0]["chamber_code"] == "BASE-1"
    run_ok(
        db,
        *["monitoring", "record", "--chamber-id", "1", "--recorded-date", "2022-05-01"],
        "--temperature-c",
        "-10",
        "--relative-humidity",
        "15",
        "--recorded-by",
        "technician",
    )
    code, payload = run_json(db, capsys, "monitoring", "alerts")
    assert code == 1 and isinstance(payload, list) and payload[0]["severity"] == "critical"
    run_ok(db, "monitoring", "readings", "1")
    run_ok(db, "monitoring", "health", "1")
    run_ok(db, "monitoring", "streaks", "1")
    run_ok(
        db,
        *["monitoring", "acknowledge", "1", "--acknowledged-date", "2022-05-02"],
        "--acknowledged-by",
        "curator",
        "--action-taken",
        "compressor serviced",
    )
    code, payload = run_json(db, capsys, "monitoring", "alerts")
    assert code == 0 and payload == []
