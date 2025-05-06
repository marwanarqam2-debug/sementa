"""Irrigation quality, briefing, and guidance cases."""

import pytest

from conftest import run, run_json, run_ok
from sementa import irrigation_analysis, irrigation_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_irrigation_depth import seed_trouble


def test_guidance_and_methods(store: Store) -> None:
    expected = {
        "planning": 78,
        "scheduling": 73,
        "watering": 79,
        "monitoring": 74,
        "leaks": 79,
        "review": 76,
    }
    for phase, steps in expected.items():
        assert irrigation_depth.checklist(store, phase)["step_count"] == steps
    with pytest.raises(ValidationError, match="phase"):
        irrigation_depth.checklist(store, "lunch")
    terms = irrigation_depth.glossary(store)["terms"]
    assert len(terms) == 360  # type: ignore[arg-type]
    questions = irrigation_depth.frequently_asked(store)["questions"]
    assert len(questions) == 56  # type: ignore[arg-type]
    methods = irrigation_depth.method_notes(store)
    assert methods["tank_low_percent"] == 20.0
    assert methods["moisture_stale_days"] == 7


def test_irrigation_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "irrigation",
        "zone-add",
        "--code",
        "ZONE-1",
        "--name",
        "Brassica plot",
        "--site-kind",
        "regeneration",
        "--area-m2",
        "120",
        "--target-moisture-min-percent",
        "20",
        "--target-moisture-max-percent",
        "35",
        "--location",
        "Plot R3",
    )
    run_ok(
        db,
        "irrigation",
        "tank-add",
        "--code",
        "TANK-1",
        "--name",
        "Header tank",
        "--capacity-litres",
        "1000",
        "--level-litres",
        "800",
    )
    run_ok(
        db,
        "irrigation",
        "schedule-add",
        "--code",
        "SCH-1",
        "--zone-id",
        "1",
        "--tank-id",
        "1",
        "--start-date",
        "2026-05-25",
        "--end-date",
        "2026-06-20",
        "--planned-volume-litres",
        "100",
    )
    # Overlapping window refuses, endpoint included; preview says why.
    code, payload = run_json(
        db,
        capsys,
        "irrigation",
        "preview-schedule",
        "1",
        "--start-date",
        "2026-06-20",
        "--end-date",
        "2026-07-01",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert (
        run(
            db,
            "irrigation",
            "schedule-add",
            "--code",
            "SCH-2",
            "--zone-id",
            "1",
            "--tank-id",
            "1",
            "--start-date",
            "2026-06-20",
            "--end-date",
            "2026-07-01",
            "--planned-volume-litres",
            "50",
        )
        == 1
    )
    run_ok(db, "irrigation", "schedule-activate", "1")
    # A draw past capacity refuses at planning, preview first.
    code, payload = run_json(
        db,
        capsys,
        "irrigation",
        "preview-run",
        "1",
        "--tank-id",
        "1",
        "--volume-litres",
        "2000",
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    run_ok(
        db,
        "irrigation",
        "run-plan",
        "--code",
        "RUN-1",
        "--zone-id",
        "1",
        "--tank-id",
        "1",
        "--run-date",
        "2026-06-01",
        "--planned-volume-litres",
        "100",
        "--schedule-id",
        "1",
    )
    run_ok(db, "irrigation", "run-start", "1")
    run_ok(db, "irrigation", "run-complete", "1", "--actual-volume-litres", "90")
    run_ok(
        db,
        "irrigation",
        "moisture-record",
        "--code",
        "MST-1",
        "--zone-id",
        "1",
        "--moisture-percent",
        "12",
        "--reader",
        "sam",
        "--reading-date",
        "2026-06-01",
    )
    assert run(db, "irrigation", "dry-zones") == 1
    assert run(db, "irrigation", "dashboard") == 1
    run_ok(
        db,
        "irrigation",
        "leak-report",
        "--code",
        "LEAK-1",
        "--location",
        "third lateral",
        "--zone-id",
        "1",
        "--severity",
        "high",
    )
    assert run(db, "irrigation", "leak-queue") == 1
    assert run(db, "irrigation", "leak-close", "1") == 1  # no repair note
    run_ok(
        db,
        "irrigation",
        "leak-repair",
        "1",
        "--repair-note",
        "joint replaced, pressure held",
    )
    run_ok(db, "irrigation", "leak-close", "1")
    assert run(db, "irrigation", "leak-queue") == 0
    code, payload = run_json(db, capsys, "irrigation", "zone-list", "--status", "active")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "irrigation", "checklist", "watering")
    assert code == 0 and payload["phase"] == "watering"  # type: ignore[index]


def test_irrigation_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("irrigation", "glossary"),
        ("irrigation", "faq"),
        ("irrigation", "methods"),
        ("irrigation", "census"),
        ("irrigation", "briefing"),
        ("irrigation", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "irrigation", "dashboard") == 0  # empty register is healthy
    assert run(db, "irrigation", "dry-zones") == 0
    assert run(db, "irrigation", "low-tanks") == 0
    assert run(db, "irrigation", "overdue-runs") == 0
    code, payload = run_json(db, capsys, "irrigation", "run-list")
    assert code == 0 and payload == []


def test_analysis_readings(store: Store) -> None:
    seed_trouble(store)
    horizon = irrigation_analysis.schedule_horizon(store)
    assert horizon
    trend = irrigation_analysis.run_trend(store)
    assert trend[0]["completed"] == 1
    methods = irrigation_analysis.method_performance(store)
    assert methods
    burden = irrigation_analysis.leak_burden(store)
    assert burden and burden[0]["open"] == 1
    flags = irrigation_analysis.moisture_flags(store)
    assert flags and flags[0]["dry"] == 1
