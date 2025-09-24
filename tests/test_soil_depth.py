"""Soil reports, depth, guidance, and the CLI group end to end."""

import datetime

import pytest

from conftest import run, run_json
from sementa import soil, soil_depth, soil_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_soil import (
    make_batch,
    make_field,
    make_line,
    make_panel,
    make_plan,
    make_received_sample,
    make_sample,
    make_schedule,
    make_verified_panel,
)


def seed_trouble(store: Store) -> dict[str, int]:
    """One deficient field, one unjudged, overdue dues and batches."""
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id)
    make_line(store, plan_id)
    soil.approve_plan(store, plan_id)
    schedule_id = make_schedule(store, field_id, code="SCH-LATE", due_date="2026-04-01")
    empty_id = make_field(store, code="FLD-EMPTY", name="Unsampled field")
    stuck_id = make_sample(store, empty_id, code="SMP-STUCK", sampled_date="2026-04-15")
    batch_id = make_batch(store, code="BAT-LATE", planned_date="2026-05-01")
    return {
        "field": field_id,
        "panel": panel_id,
        "plan": plan_id,
        "schedule": schedule_id,
        "empty": empty_id,
        "stuck": stuck_id,
        "batch": batch_id,
    }


def test_census_grid_shape_stable(store: Store) -> None:
    make_verified_panel(store)
    make_field(store, code="FLD-VEG", name="Onion seed", crop_group="vegetables")
    census = soil_reports.soil_census(store)
    groups = {row["crop_group"]: row for row in census["crop_groups"]}  # type: ignore[union-attr]
    assert groups["cereals"]["active"] == 1
    assert groups["vegetables"]["active"] == 1
    assert groups["fibre"]["total"] == 0  # grid shape never changes
    assert census["fields_by_status"] == {
        "active": 2,
        "resting": 0,
        "retired": 0,
    }
    assert census["panels_by_status"] == {"verified": 1}


def test_queues_name_the_stuck_work(store: Store) -> None:
    seed_trouble(store)
    unreceived = soil_reports.awaiting_receipt(store)
    assert [row["sample_code"] for row in unreceived] == ["SMP-STUCK"]
    assert unreceived[0]["age_days"] == 47
    overdue = soil_reports.resampling_overdue(store)
    assert [row["schedule_code"] for row in overdue] == ["SCH-LATE"]
    assert overdue[0]["days_to_due"] == -61
    batches = soil_reports.overdue_batches(store)
    assert [row["batch_code"] for row in batches] == ["BAT-LATE"]
    assert soil_reports.unverified_panels(store) == []
    deficient = soil_reports.deficient_fields(store)
    assert [row["field_code"] for row in deficient] == ["FLD-1"]
    assert "potassium_mg_kg" in deficient[0]["low_analytes"]  # type: ignore[operator]
    stale = soil_reports.fields_without_recent_panel(store)
    assert [row["field_code"] for row in stale] == ["FLD-EMPTY"]
    assert stale[0]["days_since_panel"] is None
    with pytest.raises(ValidationError, match="within_days"):
        soil_reports.resampling_due(store, within_days=-1)


def test_nutrient_status_and_flag_counts(store: Store) -> None:
    seed_trouble(store)
    status = {row["crop_group"]: row for row in soil_reports.nutrient_status_by_crop(store)}
    assert status["cereals"]["deficient"] == 1
    assert status["cereals"]["fields"] == 2
    assert status["cereals"]["unjudged"] == 1
    assert status["general"]["fields"] == 0
    assert status["fibre"]["fields"] == 0  # every group named
    flags = {row["analyte"]: row for row in soil_reports.analyte_flag_counts(store)}
    assert flags["potassium_mg_kg"]["low"] == 1
    assert flags["potassium_mg_kg"]["fields_judged"] == 1
    assert flags["boron_mg_kg"]["in_range"] == 1
    assert flags["iron_mg_kg"]["fields_judged"] == 0  # never measured


def test_summaries_dashboard_and_costs(store: Store) -> None:
    ids = seed_trouble(store)
    summary = soil_reports.field_summary(store, ids["field"])
    standing = summary["standing"]
    assert isinstance(standing, dict)
    assert standing["verdict"] == "deficient"
    plan = soil_reports.plan_summary(store, ids["plan"])
    lines = plan["lines"]
    assert isinstance(lines, list)
    assert lines[0]["total_kg"] == 18750.0  # 1500 kg/ha over 12.5 ha
    assert plan["lines_cost_cents"] == 120000
    costs = soil_reports.cost_summary(store)
    assert costs["batch_fee_cents_completed"] == 45000
    assert costs["plans_estimated_cents_open"] == 120000
    turnaround = {row["suite"]: row for row in soil_reports.lab_turnaround(store)}
    assert turnaround["comprehensive"]["mean_turnaround_days"] == 9.0
    assert turnaround["basic"]["mean_turnaround_days"] is None
    dashboard = soil_reports.soil_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "resampling schedule(s) overdue" in attention
    assert "deficient" in attention


def test_dashboard_healthy_when_current(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    # Balanced ground, plan verified, resampling in the future.
    soil.supersede_panel(store, panel_id, reason="balanced rerun")
    sample_id = make_received_sample(
        store, field_id, code="SMP-OK", sampled_date="2026-05-20", received_date="2026-05-21"
    )
    batch_id = make_batch(store, code="BAT-OK", planned_date="2026-05-21")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-22")
    ok_panel_id = make_panel(
        store,
        sample_id,
        batch_id,
        code="PNL-OK",
        ph=6.5,
        organic_matter_percent=3.0,
        nitrogen_mg_kg=35.0,
        potassium_mg_kg=200.0,
        zinc_mg_kg=1.5,
        analysis_date="2026-05-25",
    )
    soil.complete_batch(store, batch_id, completed_date="2026-05-26")
    soil.verify_panel(store, ok_panel_id, verified_by="pat", verified_date="2026-05-27")
    make_schedule(store, field_id, code="SCH-FAR", due_date="2027-05-20")
    dashboard = soil_reports.soil_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store) -> None:
    ids = seed_trouble(store)
    briefing = soil_depth.briefing(store)
    assert "resampling" in str(briefing["reading"])  # overdue dues first
    field = soil_depth.field_briefing(store, ids["field"])
    assert "overdue" in str(field["reading"])
    empty = soil_depth.field_briefing(store, ids["empty"])
    assert "no verified panel" in str(empty["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_trouble(store)
    empty = soil_depth.field_quality(store, ids["empty"])
    # No panel 25 + thin? no (20 cores) + located, noted: 75.
    assert empty["score"] == 75.0
    assert empty["verdict"] is None
    field = soil_depth.field_quality(store, ids["field"])
    # Low analytes: ph, organic matter, nitrogen, potassium, zinc
    # = 5 x 4 capped 16; overdue schedule 15. Total 31 off.
    assert field["score"] == 69.0
    portfolio = soil_depth.portfolio_quality(store)
    assert portfolio[0]["field_code"] == "FLD-1"  # worst first
    soil.retire_field(store, ids["empty"], reason="rotation ended")
    codes = [row["field_code"] for row in soil_depth.portfolio_quality(store)]
    assert "FLD-EMPTY" not in codes  # retired leaves the roster


def test_previews_share_gates(store: Store) -> None:
    field_id, _sample_id, batch_id, panel_id = make_verified_panel(store)
    batch_preview = soil_depth.batch_completion_preview(store, batch_id)
    assert batch_preview["ready"] is False  # already completed
    plan_id = make_plan(store, panel_id)
    preview = soil_depth.plan_approval_preview(store, plan_id)
    assert preview["ready"] is False
    assert "no amendment lines" in str(preview["blockers"])
    make_line(store, plan_id)
    preview = soil_depth.plan_approval_preview(store, plan_id)
    assert preview["ready"] is True
    assert preview["estimated_cost_cents"] == 120000
    judged = soil_depth.interpretation_preview(
        store,
        crop_group="cereals",
        ph=6.5,
        ec_ds_m=0.9,
        organic_matter_percent=3.0,
        nitrogen_mg_kg=35.0,
        phosphorus_mg_kg=22.0,
        potassium_mg_kg=200.0,
    )
    assert judged["verdict"] == "balanced" and judged["ready"] is True
    missing = soil_depth.interpretation_preview(store, ph=6.5)
    assert missing["ready"] is False
    schedule = soil_depth.resampling_preview(store, field_id, due_date="2026-06-20")
    assert schedule["ready"] is True and schedule["days_to_due"] == 19


def test_guidance_counts_and_accessors(store: Store) -> None:
    for phase in (
        "sampling",
        "receipt_batches",
        "analysis",
        "interpretation",
        "amendment",
        "resampling",
    ):
        payload = soil_depth.checklist(store, phase)
        assert payload["step_count"] == 40, phase
        steps = payload["steps"]
        assert isinstance(steps, list)
        instructions = [str(step["instruction"]) for step in steps]
        assert len(set(instructions)) == 40, phase  # no filler repeats
    glossary = soil_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 120
    assert len({str(term["term"]) for term in terms}) == 120
    faq = soil_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 48
    assert len({str(row["question"]) for row in questions}) == 48
    with pytest.raises(ValidationError, match="phase must be one of"):
        soil_depth.checklist(store, "harvest")
    notes = soil_depth.method_notes(store)
    assert len(notes["notes"]) == 80  # type: ignore[arg-type]
    bands = notes["analyte_bands"]
    assert isinstance(bands, dict)
    assert bands["cereals"]["ph"] == {"low": 6.0, "high": 7.5}


def test_cli_soil_end_to_end(tmp_path: object, capsys: pytest.CaptureFixture[str]) -> None:
    db = str(tmp_path) + "/soil.db"  # type: ignore[operator]
    assert run(db, "soil", "glossary") == 0
    assert (
        run(
            db,
            "soil",
            "field-add",
            "--code",
            "FLD-1",
            "--name",
            "North wheat",
            "--area-hectares",
            "12.5",
            "--crop-group",
            "cereals",
            "--location",
            "Block A",
            "--notes",
            "rotation",
        )
        == 0
    )
    assert (
        run(
            db,
            "soil",
            "sample-collect",
            "--code",
            "SMP-1",
            "--field-id",
            "1",
            "--sampler",
            "sam",
            "--sampled-date",
            "2026-05-01",
            "--core-count",
            "20",
        )
        == 0
    )
    assert run(db, "soil", "awaiting-receipt") == 1  # flagged queue
    assert run(db, "soil", "sample-receive", "1", "--received-date", "2026-05-03") == 0
    assert (
        run(
            db,
            "soil",
            "batch-plan",
            "--code",
            "BAT-1",
            "--planned-date",
            "2026-05-05",
            "--analyst",
            "lee",
            "--fee-cents",
            "45000",
        )
        == 0
    )
    assert run(db, "soil", "batch-add-sample", "1", "--sample-id", "1") == 0
    assert run(db, "soil", "batch-start", "1", "--started-date", "2026-05-06") == 0
    code, payload = run_json(
        db,
        capsys,
        "soil",
        "preview-interpretation",
        "--ph",
        "5.4",
        "--ec-ds-m",
        "0.9",
        "--organic-matter-percent",
        "1.6",
        "--nitrogen-mg-kg",
        "14",
        "--phosphorus-mg-kg",
        "22",
        "--potassium-mg-kg",
        "95",
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["verdict"] == "deficient"
    assert (
        run(
            db,
            "soil",
            "panel-record",
            "--code",
            "PNL-1",
            "--sample-id",
            "1",
            "--batch-id",
            "1",
            "--analyst",
            "lee",
            "--ph",
            "5.4",
            "--ec-ds-m",
            "0.9",
            "--organic-matter-percent",
            "1.6",
            "--nitrogen-mg-kg",
            "14",
            "--phosphorus-mg-kg",
            "22",
            "--potassium-mg-kg",
            "95",
            "--analysis-date",
            "2026-05-10",
        )
        == 0
    )
    assert run(db, "soil", "batch-complete", "1", "--completed-date", "2026-05-11") == 0
    assert run(db, "soil", "unverified-panels") == 1
    assert (
        run(
            db,
            "soil",
            "panel-verify",
            "1",
            "--verified-by",
            "pat",
            "--verified-date",
            "2026-05-12",
        )
        == 0
    )
    assert (
        run(
            db,
            "soil",
            "plan-add",
            "--code",
            "PLN-1",
            "--panel-id",
            "1",
            "--planned-date",
            "2026-05-15",
            "--target-date",
            "2026-06-20",
        )
        == 0
    )
    assert (
        run(
            db,
            "soil",
            "plan-add-line",
            "1",
            "--amendment-kind",
            "lime",
            "--target-analyte",
            "ph",
            "--rate-kg-per-hectare",
            "1500",
            "--cost-cents",
            "120000",
        )
        == 0
    )
    assert run(db, "soil", "plan-approve", "1") == 0
    assert (
        run(
            db,
            "soil",
            "schedule-add",
            "--code",
            "SCH-1",
            "--field-id",
            "1",
            "--due-date",
            "2027-05-01",
            "--basis-panel-id",
            "1",
        )
        == 0
    )
    assert run(db, "soil", "checklist", "sampling") == 0
    assert run(db, "soil", "methods") == 0
    assert run(db, "soil", "dashboard") == 1  # deficient field flagged
    assert datetime.date(2026, 6, 1).isoformat() == "2026-06-01"
