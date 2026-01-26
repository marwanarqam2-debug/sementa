"""Chemicals quality and portfolio cases."""

import datetime

import pytest

from conftest import run, run_json, run_ok
from sementa import chemicals, chemicals_analysis, chemicals_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_chemicals_depth import seed_store


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_store(store)
    chemicals.dispose_expired(store, ids["expired"], reason="past expiry")
    quality = chemicals_depth.product_quality(store, ids["ttc"])
    # 100 - 15 low stock - 5 expiring soon; expired lot now disposed.
    assert quality["score"] == 80.0
    assert any("reorder" in line for line in quality["findings"])  # type: ignore[union-attr]
    agar_quality = chemicals_depth.product_quality(store, ids["agar"])
    assert agar_quality["score"] == 87.0  # no CAS, no batches, no notes
    portfolio = chemicals_depth.portfolio_quality(store)
    assert portfolio[0]["product_code"] == "CHEM-TTC"  # worst first
    assert {row["product_code"] for row in portfolio} == {
        "CHEM-TTC",
        "CHEM-ETOH",
        "CHEM-AGAR",
    }


def test_quality_expired_costs_most(store: Store) -> None:
    ids = seed_store(store)
    quality = chemicals_depth.product_quality(store, ids["ttc"])
    # 100 - 15 expired - 15 low stock - 5 expiring soon.
    assert quality["score"] == 65.0
    later = chemicals_depth.product_quality(store, ids["ttc"], today=datetime.date(2027, 1, 1))
    assert float(str(later["score"])) < 65.0  # opened lot stale and expired


def test_previews(store: Store) -> None:
    ids = seed_store(store)
    preview = chemicals_depth.consume_preview(store, ids["current"], amount=20.0)
    assert preview["ready"] is True and preview["would_deplete"] is True
    assert preview["remaining_after"] == 0.0
    too_much = chemicals_depth.consume_preview(store, ids["current"], amount=25.0)
    assert too_much["ready"] is False
    blockers = too_much["blockers"]
    assert isinstance(blockers, list)
    assert any("exceeds remaining" in line for line in blockers)
    unopened = chemicals_depth.consume_preview(store, ids["expired"], amount=1.0)
    assert unopened["ready"] is False
    dispose = chemicals_depth.dispose_preview(store, ids["expired"])
    assert dispose["ready"] is True and dispose["expired"] is True
    live = chemicals_depth.dispose_preview(store, ids["current"])
    assert live["ready"] is False
    assert any("live stock" in line for line in live["blockers"])  # type: ignore[union-attr]


def test_guidance_and_methods(store: Store) -> None:
    checklist = chemicals_depth.checklist(store, "expiry_watch")
    assert checklist["step_count"] == 25
    with pytest.raises(ValidationError, match="phase"):
        chemicals_depth.checklist(store, "lunch")
    terms = chemicals_depth.glossary(store)["terms"]
    assert len(terms) == 216  # type: ignore[arg-type]
    questions = chemicals_depth.frequently_asked(store)["questions"]
    assert len(questions) == 22  # type: ignore[arg-type]
    methods = chemicals_depth.method_notes(store)
    assert methods["expiry_warning_days"] == 30
    assert methods["opened_stale_days"] == 180


def test_chemicals_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    # Wrong cabinet for a flammable is refused at registration.
    assert (
        run(
            db,
            "chemicals",
            "product-add",
            "--code",
            "CHEM-ETOH",
            "--name",
            "Ethanol 96%",
            "--cas-number",
            "64-17-5",
            "--hazard-class",
            "flammable",
            "--storage-zone",
            "general_store",
            "--unit",
            "ml",
        )
        == 1
    )
    run_ok(
        db,
        "chemicals",
        "product-add",
        "--code",
        "CHEM-TTC",
        "--name",
        "Tetrazolium chloride",
        "--cas-number",
        "298-96-4",
        "--hazard-class",
        "irritant",
        "--storage-zone",
        "desiccator",
        "--unit",
        "g",
        "--reorder-level",
        "25",
        "--sds-reference",
        "SDS-TTC-2026",
    )
    run_ok(
        db,
        "chemicals",
        "batch-receive",
        "--code",
        "BATCH-TTC-1",
        "--product-id",
        "1",
        "--lot-reference",
        "LOT-8841",
        "--quantity-received",
        "100",
        "--received-date",
        "2026-05-01",
        "--expiry-date",
        "2026-06-20",
    )
    assert run(db, "chemicals", "batch-consume", "1", "--amount", "10") == 1
    run_ok(db, "chemicals", "batch-open", "1", "--opened-date", "2026-05-10")
    code, payload = run_json(db, capsys, "chemicals", "preview-consume", "1", "--amount", "80")
    assert code == 0 and payload["ready"] is True  # type: ignore[index]
    assert run(db, "chemicals", "expiring-soon") == 1  # 19 days out
    assert run(db, "chemicals", "expired") == 0
    run_ok(db, "chemicals", "batch-consume", "1", "--amount", "80")
    assert run(db, "chemicals", "low-stock") == 1  # 20 g against reorder 25
    code, payload = run_json(db, capsys, "chemicals", "preview-dispose", "1")
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert run(db, "chemicals", "batch-dispose", "1", "--reason", "tidying") == 1
    run_ok(db, "chemicals", "batch-quarantine", "1", "--reason", "doubtful seal")
    run_ok(db, "chemicals", "batch-dispose", "1", "--reason", "held lot destroyed")
    assert run(db, "chemicals", "expiring-soon") == 0
    assert run(db, "chemicals", "dashboard") == 1  # shelf empty, reorder unmet
    run_ok(db, "chemicals", "product-withdraw", "1", "--reason", "protocol changed")
    assert run(db, "chemicals", "dashboard") == 0
    code, payload = run_json(db, capsys, "chemicals", "product-list", "--status", "withdrawn")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "chemicals", "checklist", "receiving")
    assert code == 0 and payload["phase"] == "receiving"  # type: ignore[index]


def test_chemicals_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("chemicals", "glossary"),
        ("chemicals", "faq"),
        ("chemicals", "methods"),
        ("chemicals", "inventory"),
        ("chemicals", "consumption"),
        ("chemicals", "briefing"),
        ("chemicals", "quarantine-queue"),
        ("chemicals", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "chemicals", "dashboard") == 0  # empty store is healthy
    assert run(db, "chemicals", "expired") == 0
    assert run(db, "chemicals", "low-stock") == 0
    code, payload = run_json(db, capsys, "chemicals", "batch-list")
    assert code == 0 and payload == []


def test_analysis_readings(store: Store) -> None:
    seed_store(store)
    horizon = chemicals_analysis.expiry_horizon(store)
    assert horizon[0]["period"] == "expired"
    assert horizon[0]["codes"] == ["BATCH-TTC-OLD"]
    periods = [row["period"] for row in horizon]
    assert periods == sorted(periods, key=lambda k: "" if k == "expired" else str(k))
    trend = chemicals_analysis.consumption_trend(store)
    years = [row["year"] for row in trend]
    assert years == sorted(years)
    assert sum(int(str(row["batches"])) for row in trend) == 3
    risk = chemicals_analysis.hazard_risk(store)
    irritant = next(row for row in risk if row["hazard_class"] == "irritant")
    assert irritant["expired_batches"] == 1
    cover = chemicals_analysis.cover_forecast(store)
    ttc = next(row for row in cover if row["code"] == "CHEM-TTC")
    assert ttc["usable_quantity"] == 20.0
    assert ttc["cover_multiple"] == 0.8
    agar = next(row for row in cover if row["code"] == "CHEM-AGAR")
    assert agar["cover_multiple"] is None
    assert cover[-1]["code"] == "CHEM-AGAR"
