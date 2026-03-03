"""Blending reports, depth, guidance, and CLI."""

import pytest

from conftest import run, run_json
from sementa import blending, blending_depth, blending_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_blending import (
    add_verified_samples,
    make_active_recipe,
    make_blended_run,
    make_lots,
    make_recipe,
    make_released_run,
    make_run,
)


def test_census_and_queues(store: Store) -> None:
    run_id = make_blended_run(store)
    census = blending_reports.blending_census(store)
    kinds = census["blend_kinds"]
    assert isinstance(kinds, list)
    variety = next(row for row in kinds if row["blend_kind"] == "variety_mixture")
    assert variety["blended"] == 1 and variety["total"] == 1
    assert census["recipes_by_status"] == {"active": 1}
    assert [row["run_code"] for row in blending_reports.awaiting_samples(store)] == ["RUN-1"]
    assert blending_reports.awaiting_draws(store) == []
    assert blending_reports.awaiting_release(store) == []
    add_verified_samples(store, run_id)
    assert blending_reports.awaiting_samples(store) == []
    assert [row["run_code"] for row in blending_reports.awaiting_release(store)] == ["RUN-1"]


def test_awaiting_draws_and_overdue(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id, planned_date="2026-05-01")
    blending.start_run(store, run_id, started_date="2026-05-02")
    assert [row["run_code"] for row in blending_reports.awaiting_draws(store)] == ["RUN-1"]
    overdue = blending_reports.overdue_runs(store)
    assert len(overdue) == 1 and overdue[0]["days_to_due"] == -17
    dashboard = blending_reports.blending_dashboard(store)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list) and any("past their due date" in item for item in attention)


def test_unverified_failed_and_homogeneity_failures(store: Store) -> None:
    run_id = make_blended_run(store)
    sample = blending.record_sample(
        store,
        code="SMP-U",
        run_id=run_id,
        sampler="lee",
        marker_percent=60.0,
        sample_date="2026-05-23",
    )
    unverified = blending_reports.unverified_samples(store)
    assert [row["sample_code"] for row in unverified] == ["SMP-U"]
    blending.supersede_sample(store, sample.id, reason="wrong probe")
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    assert blending_reports.failed_samples(store) == []
    failures = blending_reports.homogeneity_failures(store)
    assert len(failures) == 1 and failures[0]["cv_percent"] == 8.33
    blending.record_sample(
        store,
        code="SMP-F",
        run_id=run_id,
        sampler="lee",
        marker_percent=90.0,
        sample_date="2026-05-24",
    )
    failed_sample = blending.get_sample_by_code(store, "SMP-F")
    blending.verify_sample(store, failed_sample.id, verified_by="pat")
    failed = blending_reports.failed_samples(store)
    assert [row["sample_code"] for row in failed] == ["SMP-F"]


def test_outcomes_usage_costs_and_expiry(store: Store) -> None:
    run_id, _release_id = make_released_run(store)
    assert blending_reports.release_outcomes(store) == [
        {"decision": "release", "total": 1},
        {"decision": "quarantine", "total": 0},
        {"decision": "reject", "total": 0},
    ]
    usage = blending_reports.component_usage(store)
    assert [row["drawn_kg"] for row in usage] == [60.0, 40.0]
    assert [row["cost_cents"] for row in usage] == [24000, 12000]
    costs = blending_reports.cost_summary(store)
    assert costs["run_fee_cents"] == 15000
    assert costs["sample_fee_cents"] == 7500
    assert costs["draw_cost_cents"] == 36000
    assert costs["drawn_kg"] == 100.0
    expiring = blending_reports.expiring_releases(store, within_days=365)
    assert len(expiring) == 1 and expiring[0]["run_code"] == "RUN-1"
    assert blending.get_run(store, run_id).status == "released"


def test_summaries_and_healthy_dashboard(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    summary = blending_reports.recipe_summary(store, recipe_id)
    assert summary["proportion_sum_percent"] == 100.0
    components = summary["components"]
    assert isinstance(components, list) and len(components) == 2
    assert components[0]["seed_lot_code"] == "LOT-A"
    dashboard = blending_reports.blending_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_run_summary_and_briefings(store: Store) -> None:
    run_id = make_blended_run(store)
    summary = blending_reports.run_summary(store, run_id)
    assert summary["status"] == "blended" and summary["drawn_kg"] == 100.0
    proportions = summary["actual_proportions"]
    assert isinstance(proportions, list)
    assert [row["actual_proportion_percent"] for row in proportions] == [60.0, 40.0]
    briefing = blending_depth.briefing(store)
    assert "await draws or samples" in str(briefing["reading"])
    run_briefing = blending_depth.run_briefing(store, run_id)
    assert "not releasable" in str(run_briefing["reading"])
    add_verified_samples(store, run_id)
    ready = blending_depth.run_briefing(store, run_id)
    assert "awaits only its release decision" in str(ready["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id, equipment="", notes="")
    quality = blending_depth.run_quality(store, run_id)
    assert quality["run_code"] == "RUN-1"
    findings = quality["findings"]
    assert isinstance(findings, list)
    assert any("equipment" in item for item in findings)
    portfolio = blending_depth.portfolio_quality(store)
    assert len(portfolio) == 1 and portfolio[0]["run_code"] == "RUN-1"


def test_previews_share_blocker_logic(store: Store) -> None:
    lot_ids = make_lots(store)
    recipe_id = make_recipe(store)
    blending.add_component(
        store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=60.0
    )
    preview = blending_depth.recipe_preview(store, recipe_id)
    assert preview["ready"] is False
    assert preview["proportion_sum_percent"] == 60.0
    formulation = blending_depth.formulation_preview(store, recipe_id=recipe_id)
    assert formulation["sums_to_100"] is False
    blending.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[1],
        proportion_percent=40.0,
        component_role="secondary",
        unit_cost_cents_per_kg=300,
    )
    formulation = blending_depth.formulation_preview(store, recipe_id=recipe_id, batch_kg=200.0)
    assert formulation["sums_to_100"] is True
    components = formulation["components"]
    assert isinstance(components, list)
    assert [row["planned_kg"] for row in components] == [120.0, 80.0]
    blending.activate_recipe(store, recipe_id)
    run_id = make_run(store, recipe_id)
    completion = blending_depth.completion_preview(store, run_id)
    assert completion["ready"] is False
    homogeneity = blending_depth.homogeneity_preview(store, run_id)
    assert homogeneity["verified_samples"] == 0 and homogeneity["cv_percent"] is None
    release = blending_depth.release_preview(store, run_id)
    assert release["ready"] is False
    assert any("only a blended run" in item for item in release["blockers"])


def test_guidance_counts_and_notes(store: Store) -> None:
    for phase in (
        "recipe_formulation",
        "component_lots",
        "blending_runs",
        "homogeneity_sampling",
        "release_decisions",
        "records_improvement",
    ):
        payload = blending_depth.checklist(store, phase)
        assert payload["step_count"] == 40
    with pytest.raises(ValidationError, match="phase must be one of"):
        blending_depth.checklist(store, "soup")
    glossary = blending_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 120
    faq = blending_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 48
    notes = blending_depth.method_notes(store)
    note_rows = notes["notes"]
    assert isinstance(note_rows, list) and len(note_rows) == 80
    assert notes["min_components"] == 2


def test_cli_blending_end_to_end(tmp_path: object, capsys: pytest.CaptureFixture[str]) -> None:
    db = str(tmp_path) + "/collection.db"  # type: ignore[operator]
    assert run(db, "blending", "dashboard") == 0
    seed = Store(db, actor="curator")
    lot_ids = make_lots(seed)
    seed.close()
    code, payload = run_json(
        db,
        capsys,
        "blending",
        "recipe-add",
        "--code",
        "RCP-1",
        "--name",
        "Wheat mixture",
        "--crop-name",
        "wheat",
        "--target-marker-percent",
        "60",
        "--min-samples",
        "3",
        "--run-fee-cents",
        "15000",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "draft"
    assert (
        run(
            db,
            "blending",
            "component-add",
            "--recipe-id",
            "1",
            "--seed-lot-id",
            str(lot_ids[0]),
            "--proportion-percent",
            "60",
        )
        == 0
    )
    assert (
        run(
            db,
            "blending",
            "component-add",
            "--recipe-id",
            "1",
            "--seed-lot-id",
            str(lot_ids[1]),
            "--proportion-percent",
            "40",
            "--component-role",
            "secondary",
        )
        == 0
    )
    code, payload = run_json(db, capsys, "blending", "preview-recipe", "1")
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    assert run(db, "blending", "recipe-activate", "1") == 0
    code, payload = run_json(
        db,
        capsys,
        "blending",
        "run-add",
        "--code",
        "RUN-1",
        "--recipe-id",
        "1",
        "--operator",
        "sam",
        "--planned-batch-kg",
        "100",
        "--output-lot-code",
        "LOT-BLEND-1",
        "--planned-date",
        "2026-05-20",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "planned"
    assert run(db, "blending", "run-start", "1", "--started-date", "2026-05-21") == 0
    # Flagged queue: unverified samples exit 1 once one exists;
    # before that, awaiting-draws answers cleanly.
    assert run(db, "blending", "awaiting-draws") == 0
    assert (
        run(
            db,
            "blending",
            "draw-record",
            "1",
            "--drawn-kg",
            "60",
            "--drawn-by",
            "sam",
            "--drawn-date",
            "2026-05-21",
        )
        == 0
    )
    assert (
        run(
            db,
            "blending",
            "draw-record",
            "2",
            "--drawn-kg",
            "40",
            "--drawn-by",
            "sam",
            "--drawn-date",
            "2026-05-21",
        )
        == 0
    )
    assert (
        run(
            db,
            "blending",
            "run-complete",
            "1",
            "--output-kg",
            "98",
            "--completed-date",
            "2026-05-22",
        )
        == 0
    )
    for index, marker in enumerate((59, 60, 61), start=1):
        assert (
            run(
                db,
                "blending",
                "sample-record",
                "--code",
                f"SMP-{index}",
                "--run-id",
                "1",
                "--sampler",
                "lee",
                "--marker-percent",
                str(marker),
                "--germination-percent",
                "90",
                "--purity-percent",
                "99",
                "--moisture-percent",
                "12",
                "--sample-date",
                "2026-05-23",
            )
            == 0
        )
    assert run(db, "blending", "unverified-samples") == 1
    for sample_id in ("1", "2", "3"):
        assert run(db, "blending", "sample-verify", sample_id, "--verified-by", "pat") == 0
    code, payload = run_json(db, capsys, "blending", "preview-release", "1")
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    assert (
        run(
            db,
            "blending",
            "release-record",
            "--code",
            "REL-1",
            "--run-id",
            "1",
            "--decision",
            "release",
            "--decided-by",
            "ada",
            "--checked-by",
            "ben",
            "--rationale",
            "evidence homogeneous",
            "--decision-date",
            "2026-05-25",
        )
        == 0
    )
    assert run(db, "blending", "dashboard") == 0
    code, payload = run_json(db, capsys, "blending", "glossary")
    assert code == 0 and isinstance(payload, dict)
    terms = payload["terms"]
    assert isinstance(terms, list) and len(terms) == 120
