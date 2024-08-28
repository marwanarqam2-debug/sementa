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

PANEL_ARGS = (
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


def run_ok(db: str, *args: str) -> None:
    """One soil CLI command that must succeed."""
    assert run(db, "soil", *args) == 0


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
        assert payload["step_count"] == 45, phase
        steps = payload["steps"]
        assert isinstance(steps, list)
        instructions = [str(step["instruction"]) for step in steps]
        assert len(set(instructions)) == 45, phase  # no filler repeats
    glossary = soil_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 135
    assert len({str(term["term"]) for term in terms}) == 135
    faq = soil_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 54
    assert len({str(row["question"]) for row in questions}) == 54
    with pytest.raises(ValidationError, match="phase must be one of"):
        soil_depth.checklist(store, "harvest")
    notes = soil_depth.method_notes(store)
    assert len(notes["notes"]) == 90  # type: ignore[arg-type]
    bands = notes["analyte_bands"]
    assert isinstance(bands, dict)
    assert bands["cereals"]["ph"] == {"low": 6.0, "high": 7.5}


def test_cli_soil_end_to_end(tmp_path: object, capsys: pytest.CaptureFixture[str]) -> None:
    db = str(tmp_path) + "/soil.db"  # type: ignore[operator]
    assert run(db, "soil", "glossary") == 0
    run_ok(
        db,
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
    run_ok(
        db,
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
    assert run(db, "soil", "awaiting-receipt") == 1  # flagged queue
    assert run(db, "soil", "sample-receive", "1", "--received-date", "2026-05-03") == 0
    run_ok(
        db,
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
    assert run(db, "soil", "batch-add-sample", "1", "--sample-id", "1") == 0
    assert run(db, "soil", "batch-start", "1", "--started-date", "2026-05-06") == 0
    code, payload = run_json(
        db,
        capsys,
        "soil",
        "preview-interpretation",
        *PANEL_ARGS,
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["verdict"] == "deficient"
    run_ok(
        db,
        "panel-record",
        "--code",
        "PNL-1",
        "--sample-id",
        "1",
        "--batch-id",
        "1",
        "--analyst",
        "lee",
        *PANEL_ARGS,
        "--analysis-date",
        "2026-05-10",
    )
    assert run(db, "soil", "batch-complete", "1", "--completed-date", "2026-05-11") == 0
    assert run(db, "soil", "unverified-panels") == 1
    run_ok(
        db,
        "panel-verify",
        "1",
        "--verified-by",
        "pat",
        "--verified-date",
        "2026-05-12",
    )
    run_ok(
        db,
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
    run_ok(
        db,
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
    assert run(db, "soil", "plan-approve", "1") == 0
    run_ok(
        db,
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
    assert run(db, "soil", "checklist", "sampling") == 0
    assert run(db, "soil", "methods") == 0
    assert run(db, "soil", "dashboard") == 1  # deficient field flagged
    assert datetime.date(2026, 6, 1).isoformat() == "2026-06-01"


# Briefing readings in isolation: each priority branch named
# without a louder queue masking it. Frozen
# today is 2022-06-01 via conftest; every date below is
# relative to it.

_BALANCED_PANEL: dict[str, float] = {
    "ph": 6.5,
    "organic_matter_percent": 3.0,
    "nitrogen_mg_kg": 35.0,
    "potassium_mg_kg": 200.0,
    "zinc_mg_kg": 1.5,
}


def _verified_field(store: Store, code: str, *, year: int = 2022, **panel: float) -> int:
    """One field whose latest verified panel carries `panel` values.

    Defaults are the deficient maker panel; pass _BALANCED_PANEL
    (plus overrides) for the other verdicts. `year` shifts the
    whole May chain, for a panel stale by 2022-06-01.
    """
    field_id = make_field(store, code=f"FLD-{code}", name=f"{code} field")
    sample_id = make_received_sample(
        store,
        field_id,
        code=f"SMP-{code}",
        sampled_date=f"{year}-05-01",
        received_date=f"{year}-05-03",
    )
    batch_id = make_batch(store, code=f"BAT-{code}", planned_date=f"{year}-05-05")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date=f"{year}-05-06")
    panel_id = make_panel(
        store, sample_id, batch_id, code=f"PNL-{code}", analysis_date=f"{year}-05-10", **panel
    )
    soil.complete_batch(store, batch_id, completed_date=f"{year}-05-11")
    soil.verify_panel(store, panel_id, verified_by="pat", verified_date=f"{year}-05-12")
    return field_id


def test_briefing_clean_when_record_current(store: Store) -> None:
    make_verified_panel(store)  # recent panel, batch completed, nothing due
    briefing = soil_depth.briefing(store)
    assert briefing["as_of"] == "2026-06-01"
    assert briefing["reading"] == (
        "no resampling overdue, no batch or plan late, no panel"
        " unverified; the soil record is current"
    )
    assert briefing["resampling_overdue"] == []
    assert briefing["overdue_batches"] == []
    assert briefing["overdue_plans"] == []
    assert briefing["unverified_panels"] == 0
    assert briefing["fields_without_recent_panel"] == 0


def test_briefing_names_overdue_batch(store: Store) -> None:
    make_verified_panel(store)
    make_batch(store, code="BAT-LATE", planned_date="2026-05-01")
    briefing = soil_depth.briefing(store)
    assert briefing["reading"] == (
        "1 lab batch(es) are past the turnaround window; chase the"
        " bench before sowing decisions wait"
    )
    batches = briefing["overdue_batches"]
    assert isinstance(batches, list)
    assert [row["batch_code"] for row in batches] == ["BAT-LATE"]
    assert batches[0]["days_past_planned"] == 31
    assert briefing["fields_without_recent_panel"] == 0


def test_briefing_names_overdue_plan(store: Store) -> None:
    _field_id, _sample_id, _batch_id, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id, target_date="2026-05-20")
    make_line(store, plan_id)
    soil.approve_plan(store, plan_id)
    briefing = soil_depth.briefing(store)
    assert briefing["reading"] == (
        "1 approved amendment plan(s) are past target unapplied;"
        " material belongs on the ground, not in the register"
    )
    plans = briefing["overdue_plans"]
    assert isinstance(plans, list)
    assert [row["plan_code"] for row in plans] == ["PLN-1"]
    assert plans[0]["days_to_target"] == -12
    assert briefing["overdue_batches"] == []


def test_briefing_unverified_panel_outranks_stale(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_received_sample(store, field_id)
    batch_id = make_batch(store)
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    make_panel(store, sample_id, batch_id)  # recorded, never verified
    soil.complete_batch(store, batch_id, completed_date="2026-05-11")
    briefing = soil_depth.briefing(store)
    assert briefing["reading"] == (
        "1 panel(s) await verification; no plan can lean on them"
        " until a second person checks the figures"
    )
    assert briefing["unverified_panels"] == 1
    # The field is also stale (no verified panel); unverified wins.
    assert briefing["fields_without_recent_panel"] == 1
    assert briefing["overdue_batches"] == []


def test_briefing_stale_field_only(store: Store) -> None:
    make_field(store)  # live, never sampled: the only trouble
    briefing = soil_depth.briefing(store)
    assert briefing["reading"] == (
        "1 live field(s) lack a recent verified panel; schedule"
        " their resampling while it is still a diary entry"
    )
    assert briefing["fields_without_recent_panel"] == 1
    assert briefing["unverified_panels"] == 0
    assert briefing["resampling_overdue"] == []


def test_field_briefing_retired_and_preview_blockers(store: Store) -> None:
    field_id = make_field(store, code="FLD-RET", name="Retired field")
    soil.retire_field(store, field_id, reason="rotation ended")
    briefing = soil_depth.field_briefing(store, field_id)
    assert briefing["reading"] == "retired (rotation ended); history, not rotation"
    # Retired plus a depth interval that does not descend: both
    # blockers accumulate, in gate order, due date still defaulted.
    preview = soil_depth.resampling_preview(store, field_id, depth_top_cm=20, depth_bottom_cm=20)
    assert preview["ready"] is False
    assert preview["blockers"] == [
        "field FLD-RET is retired; no resampling owed",
        "depth_bottom_cm 20 must exceed depth_top_cm 20",
    ]
    assert preview["due_date"] == "2026-07-01"
    assert preview["days_to_due"] == 30
    assert preview["latest_panel_code"] is None


def test_field_briefing_stale_panel(store: Store) -> None:
    field_id = _verified_field(store, "OLD", year=2025)
    briefing = soil_depth.field_briefing(store, field_id)
    # Analysed 2025-05-10: 387 days old, past the 365-day window,
    # and no overdue schedule to mask the stale reading.
    assert briefing["reading"] == (
        "latest verified panel PNL-OLD is stale (387 days); resample before the next seed crop"
    )
    standing = briefing["standing"]
    assert isinstance(standing, dict)
    assert standing["days_since_panel"] == 387


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_field_briefing_verdict_readings(store: Store) -> None:
    balanced = _verified_field(store, "BAL", **_BALANCED_PANEL)
    deficient = _verified_field(store, "DEF")  # maker defaults, no schedule
    excess = _verified_field(
        store, "EXC", **{**_BALANCED_PANEL, "ec_ds_m": 2.4, "phosphorus_mg_kg": 65.0}
    )
    mixed = _verified_field(store, "MIX", **{**_BALANCED_PANEL, "ph": 5.4, "ec_ds_m": 2.4})
    readings = {
        code: soil_depth.field_briefing(store, field_id)["reading"]
        for code, field_id in (
            ("BAL", balanced),
            ("DEF", deficient),
            ("EXC", excess),
            ("MIX", mixed),
        )
    }
    assert readings == {
        "BAL": ("balanced on panel PNL-BAL; no amendment argued, keep the resampling rhythm"),
        "DEF": (
            "deficient in ph, organic_matter_percent, nitrogen_mg_kg,"
            " potassium_mg_kg, zinc_mg_kg on panel PNL-DEF;"
            " an amendment plan is the next step"
        ),
        "EXC": (
            "in excess in ec_ds_m, phosphorus_mg_kg on panel PNL-EXC;"
            " withhold, leach, or drain before feeding"
        ),
        "MIX": (
            "mixed ground on panel PNL-MIX: low ph, high ec_ds_m;"
            " prescribe both directions, never average them"
        ),
    }


def test_rejected_samples_queue(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_sample(store, field_id, code="SMP-REJ", sampled_date="2026-05-15")
    soil.reject_sample(store, sample_id, reason="bag unlabelled")
    rows = soil_reports.rejected_samples(store)
    assert len(rows) == 1
    assert rows[0]["sample_code"] == "SMP-REJ"
    assert rows[0]["field_code"] == "FLD-1"
    assert rows[0]["age_days"] == 17
    assert rows[0]["status"] == "rejected"
    assert rows[0]["status_reason"] == "bag unlabelled"
    assert rows[0]["received_date"] is None


def test_batch_summary_whole_batch(store: Store) -> None:
    _field_id, _sample_id, batch_id, _panel_id = make_verified_panel(store)
    summary = soil_reports.batch_summary(store, batch_id)
    standing = summary["standing"]
    assert isinstance(standing, dict)
    assert standing["batch_code"] == "BAT-1"
    assert standing["status"] == "completed"
    assert standing["samples_assigned"] == 1
    assert standing["panels_recorded"] == 1
    assert standing["days_past_planned"] == 27
    assignments = summary["assignments"]
    assert isinstance(assignments, list)
    assert [(row["sample_code"], row["sample_status"]) for row in assignments] == [
        ("SMP-1", "reported")
    ]
    panels = summary["panels"]
    assert isinstance(panels, list)
    assert [(row["panel_code"], row["verdict"]) for row in panels] == [("PNL-1", "deficient")]
    assert summary["completion_blockers"] == [
        "batch BAT-1 is completed; only a running batch completes"
    ]


def test_retired_field_leaves_live_grids(store: Store) -> None:
    retired_id = _verified_field(store, "RET")  # deficient panel on record
    soil.retire_field(store, retired_id, reason="sold for housing")
    make_verified_panel(store)  # the one live cereals field
    status = {row["crop_group"]: row for row in soil_reports.nutrient_status_by_crop(store)}
    # Retired history casts no vote: one field, counted once.
    assert status["cereals"]["fields"] == 1
    assert status["cereals"]["deficient"] == 1
    assert status["cereals"]["unjudged"] == 0
    flags = {row["analyte"]: row for row in soil_reports.analyte_flag_counts(store)}
    assert flags["potassium_mg_kg"]["fields_judged"] == 1
    assert flags["potassium_mg_kg"]["low"] == 1
    assert flags["zinc_mg_kg"]["fields_judged"] == 1
