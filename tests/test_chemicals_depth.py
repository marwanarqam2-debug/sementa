"""Chemical reports, depth, guidance, and the chemicals CLI end to end."""

import datetime

import pytest

from conftest import run, run_json, run_ok
from sementa import chemicals, chemicals_analysis, chemicals_depth, chemicals_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_chemicals import make_agar, make_batch, make_ethanol, make_opened, make_product


def seed_store(store: Store) -> dict[str, int]:
    """TTC low and expiring with an expired lot; ethanol; bare agar."""
    ttc = make_product(store)
    current = make_opened(store, ttc, received_date="2022-01-15", expiry_date="2026-06-20")
    chemicals.consume(store, current, amount=80.0)  # 20 g left, reorder 25
    expired = make_batch(
        store,
        ttc,
        code="BATCH-TTC-OLD",
        lot_reference="LOT-7700",
        quantity_received=40.0,
        received_date="2025-01-10",
        expiry_date="2026-01-10",
    )
    ethanol = make_ethanol(store, reorder_level=500.0, sds_reference="SDS-ETOH-2026")
    make_batch(
        store,
        ethanol,
        code="BATCH-ETOH-1",
        lot_reference="LOT-E55",
        quantity_received=2000.0,
        expiry_date="2027-01-01",
    )
    agar = make_agar(store, reorder_level=0.0, notes="")
    return {"ttc": ttc, "current": current, "expired": expired, "ethanol": ethanol, "agar": agar}


def test_expiry_queues(store: Store) -> None:
    seed_store(store)
    expired = chemicals_reports.expired_in_stock(store)
    assert [row["code"] for row in expired] == ["BATCH-TTC-OLD"]
    assert expired[0]["days_to_expiry"] == -142  # expiry 01-10, today 06-01
    soon = chemicals_reports.expiring_soon_queue(store)
    assert [row["code"] for row in soon] == ["BATCH-TTC-1"]  # 19 days out
    assert soon[0]["days_to_expiry"] == 19 and soon[0]["usable"] is True
    assert chemicals_reports.expiring_soon_queue(store, within_days=7) == []
    with pytest.raises(ValidationError, match="within_days"):
        chemicals_reports.expiring_soon_queue(store, within_days=-1)


def test_expiring_queue_hazard_tiebreak(store: Store) -> None:
    seed_store(store)
    ethanol_batch = chemicals.get_batch_by_code(store, "BATCH-ETOH-1")
    chemicals.quarantine_batch(store, ethanol_batch.id, reason="cap cracked")
    held = chemicals_reports.quarantined_batches(store)
    assert [row["code"] for row in held] == ["BATCH-ETOH-1"]
    assert held[0]["quarantine_reason"] == "cap cracked"
    # Quarantined lots leave the expiring queue: not usable stock.
    assert chemicals_reports.expiring_soon_queue(store, within_days=365) != []
    codes = [row["code"] for row in chemicals_reports.expiring_soon_queue(store, within_days=365)]
    assert "BATCH-ETOH-1" not in codes


def test_low_stock_and_consumption(store: Store) -> None:
    ids = seed_store(store)
    low = chemicals_reports.low_stock_products(store)
    assert [row["product_code"] for row in low] == ["CHEM-TTC"]
    # The expired 40 g lot is not cover: fresh usable is 20 g.
    assert low[0]["usable_quantity"] == 20.0
    assert low[0]["cover_percent"] == 80.0 and low[0]["shortfall"] == 5.0
    consumption = {
        row["product_code"]: row for row in chemicals_reports.consumption_by_product(store)
    }
    ttc = consumption["CHEM-TTC"]
    assert ttc["quantity_received"] == 140.0 and ttc["quantity_remaining"] == 60.0
    assert ttc["consumed_quantity"] == 80.0 and ttc["disposed_remaining"] == 0.0
    assert ttc["consumed_percent"] == 57.1
    assert consumption["CHEM-AGAR"]["consumed_percent"] is None
    chemicals.dispose_expired(store, ids["expired"], reason="past expiry")
    after = {row["product_code"]: row for row in chemicals_reports.consumption_by_product(store)}
    assert after["CHEM-TTC"]["disposed_remaining"] == 40.0
    low_after = chemicals_reports.low_stock_products(store)
    assert low_after[0]["usable_quantity"] == 20.0  # disposal changed nothing


def test_inventory_grid(store: Store) -> None:
    seed_store(store)
    inventory = chemicals_reports.hazard_zone_inventory(store)
    zones = {row["storage_zone"]: row for row in inventory["zones"]}
    assert zones["desiccator"]["irritant"] == 1
    assert zones["desiccator"]["usable_batches"] == 2
    assert zones["flammables_cabinet"]["flammable"] == 1
    assert zones["general_store"]["none"] == 1
    assert zones["acids_cabinet"]["active_products"] == 0  # grid shape stable
    assert inventory["active_by_hazard"]["flammable"] == 1


def test_product_summary_and_dashboard(store: Store) -> None:
    ids = seed_store(store)
    summary = chemicals_reports.product_summary(store, ids["ttc"])
    assert summary["expired_batches"] == 1 and summary["expiring_soon_batches"] == 1
    assert summary["consumed_quantity"] == 80.0
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "expired" in attention and "expiring" in attention
    assert dashboard["products_by_status"] == {"active": 3}
    assert dashboard["batches_by_status"] == {"in_stock": 2, "opened": 1}


def test_dashboard_healthy_when_current(store: Store) -> None:
    product_id = make_product(store)
    batch_id = make_opened(store, product_id)
    chemicals.consume(store, batch_id, amount=10.0)
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_dashboard_flags_withdrawn_stock_and_missing_sds(store: Store) -> None:
    product_id = make_product(store, sds_reference="")
    make_batch(store, product_id)
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["missing_sds"] == ["CHEM-TTC"]
    chemicals.withdraw_product(store, product_id, reason="superseded reagent")
    dashboard = chemicals_reports.chemicals_dashboard(store)
    assert dashboard["withdrawn_with_stock"] == ["CHEM-TTC"]
    assert dashboard["missing_sds"] == []  # withdrawn leaves the SDS check


def test_briefings(store: Store) -> None:
    ids = seed_store(store)
    briefing = chemicals_depth.briefing(store)
    assert briefing["expired_batches"] == 1
    assert "expired" in str(briefing["reading"])
    product_reading = chemicals_depth.product_briefing(store, ids["ttc"])
    assert "expired" in str(product_reading["reading"])
    ethanol_reading = chemicals_depth.product_briefing(store, ids["ethanol"])
    assert "next expiry 2027-01-01" in str(ethanol_reading["reading"])
    agar_reading = chemicals_depth.product_briefing(store, ids["agar"])
    assert "no usable stock" in str(agar_reading["reading"])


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
    assert checklist["step_count"] == 20
    with pytest.raises(ValidationError, match="phase"):
        chemicals_depth.checklist(store, "lunch")
    terms = chemicals_depth.glossary(store)["terms"]
    assert len(terms) == 198  # type: ignore[arg-type]
    questions = chemicals_depth.frequently_asked(store)["questions"]
    assert len(questions) == 16  # type: ignore[arg-type]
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
