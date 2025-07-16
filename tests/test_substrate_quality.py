"""Substrate quality and CLI cases, split from depth."""

import pytest

from conftest import run, run_json, run_ok
from sementa import substrate, substrate_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_substrate import (
    make_batch,
    make_component,
    make_lot,
    make_recipe,
    make_test,
    make_treatment,
)


def test_previews_share_blockers(store: Store) -> None:
    recipe_id = make_recipe(store)
    make_component(store, recipe_id)
    preview = substrate_depth.activation_preview(store, recipe_id)
    assert preview["ready"] is False and preview["proportion_total_percent"] == 60.0
    make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.0)
    assert substrate_depth.activation_preview(store, recipe_id)["ready"] is True
    substrate.activate_recipe(store, recipe_id)
    short = substrate_depth.mixing_preview(store, recipe_id, volume_litres=500.0)
    assert short["ready"] is False
    assert "coir short" in str(short["blockers"])
    make_lot(store)
    make_lot(store, code="LOT-PER-1", ingredient_kind="perlite", volume_litres=500.0)
    enough = substrate_depth.mixing_preview(store, recipe_id, volume_litres=500.0)
    assert enough["ready"] is True
    plan = {row["ingredient_kind"]: row for row in enough["ingredient_plan"]}  # type: ignore[union-attr]
    assert plan["coir"]["required_litres"] == 300.0
    batch_id = make_batch(store, recipe_id)
    hot = substrate_depth.treatment_preview(
        store, batch_id, temperature_c=92.0, duration_minutes=60
    )
    assert hot["would_pass"] is False and "ceiling" in str(hot["blockers"])
    good = substrate_depth.treatment_preview(
        store, batch_id, temperature_c=75.0, duration_minutes=45
    )
    assert good["would_pass"] is True
    early = substrate_depth.allocation_preview(store, batch_id, volume_litres=100.0)
    assert early["ready"] is False and "only a ready batch" in str(early["blockers"])
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    make_test(store, batch_id)
    fits = substrate_depth.allocation_preview(store, batch_id, volume_litres=200.0)
    assert fits["ready"] is True and fits["available_after_litres"] == 300.0
    too_much = substrate_depth.allocation_preview(store, batch_id, volume_litres=501.0)
    assert too_much["ready"] is False


def test_guidance_and_methods(store: Store) -> None:
    for phase in ("recipes", "stock", "mixing", "treatment", "quality", "allocation"):
        assert substrate_depth.checklist(store, phase)["step_count"] == 20
    with pytest.raises(ValidationError, match="phase"):
        substrate_depth.checklist(store, "lunch")
    terms = substrate_depth.glossary(store)["terms"]
    assert len(terms) == 60  # type: ignore[arg-type]
    questions = substrate_depth.frequently_asked(store)["questions"]
    assert len(questions) == 24  # type: ignore[arg-type]
    methods = substrate_depth.method_notes(store)
    assert methods["lot_low_percent"] == 20.0
    bands = methods["crop_bands"]
    assert bands["seedlings"]["ec_max"] == 1.2  # type: ignore[index]
    thresholds = methods["treatment_thresholds"]
    assert thresholds["pasteurisation"]["max_temperature_c"] == 85.0  # type: ignore[index]
    assert len(methods["notes"]) == 38  # type: ignore[arg-type]


def test_substrate_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "substrate",
        "recipe-add",
        "--code",
        "RCP-1",
        "--name",
        "Seedling coir perlite",
        "--crop-group",
        "seedlings",
    )
    run_ok(
        db,
        "substrate",
        "component-add",
        "1",
        "--ingredient-kind",
        "coir",
        "--proportion-percent",
        "60",
    )
    # Activation refuses at 60 percent; preview says why.
    code, payload = run_json(db, capsys, "substrate", "preview-activation", "1")
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert run(db, "substrate", "recipe-activate", "1") == 1
    run_ok(
        db,
        "substrate",
        "component-add",
        "1",
        "--ingredient-kind",
        "perlite",
        "--proportion-percent",
        "40",
    )
    run_ok(db, "substrate", "recipe-activate", "1")
    run_ok(
        db,
        "substrate",
        "lot-receive",
        "--code",
        "LOT-COIR-1",
        "--ingredient-kind",
        "coir",
        "--volume-litres",
        "1000",
        "--expiry-date",
        "2026-12-01",
        "--received-date",
        "2026-05-01",
    )
    run_ok(
        db,
        "substrate",
        "lot-receive",
        "--code",
        "LOT-PER-1",
        "--ingredient-kind",
        "perlite",
        "--volume-litres",
        "500",
        "--expiry-date",
        "2026-12-01",
        "--received-date",
        "2026-05-01",
    )
    code, payload = run_json(
        db, capsys, "substrate", "preview-mixing", "1", "--volume-litres", "2000"
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    run_ok(
        db,
        "substrate",
        "batch-mix",
        "--code",
        "BAT-1",
        "--recipe-id",
        "1",
        "--volume-litres",
        "500",
        "--mixed-date",
        "2026-05-20",
        "--storage-location",
        "Bay 4",
    )
    # Untreated batch cannot allocate; dashboard flags the wait.
    assert (
        run(
            db,
            "substrate",
            "allocation-add",
            "--code",
            "ALC-1",
            "--batch-id",
            "1",
            "--destination-code",
            "BENCH-3",
            "--volume-litres",
            "200",
        )
        == 1
    )
    assert run(db, "substrate", "dashboard") == 1
    run_ok(
        db,
        "substrate",
        "treatment-plan",
        "--code",
        "TRT-1",
        "--batch-id",
        "1",
        "--planned-date",
        "2026-05-21",
    )
    run_ok(
        db,
        "substrate",
        "treatment-complete",
        "1",
        "--temperature-c",
        "75",
        "--duration-minutes",
        "45",
    )
    run_ok(
        db,
        "substrate",
        "quality-record",
        "--code",
        "QC-1",
        "--batch-id",
        "1",
        "--ph",
        "6.0",
        "--ec-ms-cm",
        "1.0",
        "--tester",
        "sam",
        "--test-date",
        "2026-05-22",
    )
    code, payload = run_json(db, capsys, "substrate", "ready-batches")
    assert code == 0 and payload[0]["available_litres"] == 500.0  # type: ignore[index]
    run_ok(
        db,
        "substrate",
        "allocation-add",
        "--code",
        "ALC-1",
        "--batch-id",
        "1",
        "--destination-code",
        "BENCH-3",
        "--volume-litres",
        "200",
        "--allocated-date",
        "2026-05-23",
    )
    assert (
        run(
            db,
            "substrate",
            "allocation-add",
            "--code",
            "ALC-2",
            "--batch-id",
            "1",
            "--destination-code",
            "BENCH-4",
            "--volume-litres",
            "301",
        )
        == 1
    )
    run_ok(db, "substrate", "allocation-use", "1")
    assert run(db, "substrate", "quarantined") == 0
    assert run(db, "substrate", "dashboard") == 0
    code, payload = run_json(db, capsys, "substrate", "batch-list", "--status", "ready")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "substrate", "checklist", "mixing")
    assert code == 0 and payload["phase"] == "mixing"  # type: ignore[index]


def test_substrate_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("substrate", "glossary"),
        ("substrate", "faq"),
        ("substrate", "methods"),
        ("substrate", "census"),
        ("substrate", "briefing"),
        ("substrate", "ingredient-stock"),
        ("substrate", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "substrate", "dashboard") == 0  # empty register is healthy
    assert run(db, "substrate", "quarantined") == 0
    assert run(db, "substrate", "low-stock") == 0
    assert run(db, "substrate", "allocations-at-risk") == 0
    code, payload = run_json(db, capsys, "substrate", "batch-list")
    assert code == 0 and payload == []
