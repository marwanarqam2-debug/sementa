"""Energy quality cases."""

import pytest

from conftest import run, run_json, run_ok
from sementa import energy_analysis
from sementa.store import Store
from test_energy_depth import seed_store


def test_energy_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "energy",
        "source-add",
        "--code",
        "GEN-1",
        "--name",
        "Vault generator",
        "--kind",
        "generator",
        "--served-zone",
        "base_vault",
        "--location",
        "plant room",
        "--rated-capacity-kw",
        "100",
        "--fuel-type",
        "diesel",
        "--fuel-capacity-litres",
        "1000",
        "--fuel-level-litres",
        "200",
        "--fuel-low-litres",
        "250",
        "--last-test-date",
        "2026-04-20",
        "--last-test-result",
        "pass",
        "--notes",
        "auto-start",
    )
    run_ok(
        db,
        "energy",
        "source-add",
        "--code",
        "GRID-1",
        "--name",
        "Utility feed",
        "--kind",
        "grid",
        "--served-zone",
        "whole_site",
        "--rated-capacity-kw",
        "250",
    )
    assert run(db, "energy", "fuel-low") == 1
    assert run(db, "energy", "test-overdue") == 1
    code, payload = run_json(
        db,
        capsys,
        "energy",
        "preview-fuel-delivery",
        "1",
        "--quantity-litres",
        "900",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    run_ok(
        db,
        "energy",
        "fuel-deliver",
        "--code",
        "FUEL-D1",
        "--source-id",
        "1",
        "--quantity-litres",
        "500",
        "--supplier-reference",
        "INV-1",
    )
    assert run(db, "energy", "fuel-low") == 0
    # A test without load refuses through the CLI too.
    assert (
        run(
            db,
            "energy",
            "test-record",
            "--code",
            "TEST-0",
            "--source-id",
            "1",
            "--load-kw",
            "0",
            "--duration-minutes",
            "30",
            "--result",
            "pass",
        )
        == 1
    )
    run_ok(
        db,
        "energy",
        "test-record",
        "--code",
        "TEST-1",
        "--source-id",
        "1",
        "--load-kw",
        "60",
        "--duration-minutes",
        "30",
        "--result",
        "pass",
    )
    assert run(db, "energy", "test-overdue") == 0
    run_ok(
        db,
        "energy",
        "outage-open",
        "--code",
        "OUT-1",
        "--source-id",
        "2",
        "--event-date",
        "2026-05-31",
        "--event-time",
        "23:50",
    )
    assert run(db, "energy", "outage-queue") == 1
    # Closure without cause or restored time refuses.
    assert run(db, "energy", "outage-close", "3") == 1
    run_ok(
        db,
        "energy",
        "outage-close",
        "3",
        "--cause",
        "grid_failure",
        "--restored-date",
        "2026-06-01",
        "--restored-time",
        "00:20",
    )
    assert run(db, "energy", "outage-queue") == 0
    run_ok(
        db,
        "energy",
        "load-record",
        "--code",
        "LOAD-1",
        "--source-id",
        "1",
        "--load-kw",
        "55",
    )
    assert run(db, "energy", "dashboard") == 0
    code, payload = run_json(db, capsys, "energy", "source-list", "--kind", "generator")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "energy", "checklist", "outage_response")
    assert code == 0 and payload["phase"] == "outage_response"  # type: ignore[index]


def test_energy_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("energy", "glossary"),
        ("energy", "faq"),
        ("energy", "methods"),
        ("energy", "inventory"),
        ("energy", "fuel-summary"),
        ("energy", "load-summary"),
        ("energy", "briefing"),
        ("energy", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "energy", "dashboard") == 0  # empty store is healthy
    assert run(db, "energy", "outage-queue") == 0
    assert run(db, "energy", "fuel-low") == 0
    assert run(db, "energy", "battery-due") == 0
    code, payload = run_json(db, capsys, "energy", "event-list")
    assert code == 0 and payload == []


def test_analysis_readings(store: Store) -> None:
    seed_store(store)
    horizon = energy_analysis.clock_horizon(store)
    assert horizon[0]["period"] == "overdue"
    trend = energy_analysis.outage_trend(store)
    assert trend[0]["open"] == 1
    assert energy_analysis.cause_risk(store) == []
    zones = energy_analysis.zone_resilience(store)
    assert zones
    assert energy_analysis.fuel_balance(store) == []
