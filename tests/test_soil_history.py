"""Soil history: six traces from field to laboratory and back."""

import datetime

import pytest

from sementa import soil, soil_history
from sementa.errors import NotFoundError, ValidationError
from sementa.store import Store
from test_soil import (
    make_batch,
    make_line,
    make_panel,
    make_plan,
    make_received_sample,
    make_schedule,
    make_verified_panel,
)
from test_soil_depth import seed_trouble

TODAY = datetime.date(2026, 6, 1)


def test_field_trace_whole_story(store: Store) -> None:
    ids = seed_trouble(store)
    trace = soil_history.field_trace(store, ids["field"], today=TODAY)
    assert trace["field"]["field_code"] == "FLD-1"  # type: ignore[index]
    assert trace["samples_by_status"]["reported"] == 1  # type: ignore[index]
    assert trace["verified_panels"] == 1
    assert trace["verified_verdicts"]["deficient"] == 1  # type: ignore[index]
    assert trace["latest_verified_panel_code"] == "PNL-1"
    assert trace["analysts"] == ["lee"]
    assert trace["labs"] == ["Central soil lab"]
    panels = trace["panels"]
    assert isinstance(panels, list) and panels[0]["batch_code"] == "BAT-1"
    assert panels[0]["suggestions"]  # deficient panel argues amendments
    plans = trace["plans"]
    assert isinstance(plans, list) and plans[0]["plan_code"] == "PLN-1"
    assert plans[0]["lines"][0]["total_kg"] == 18750.0
    timeline = trace["timeline"]
    assert isinstance(timeline, list)
    events = [row["event"] for row in timeline]
    assert events[0] == "sample_collected"
    assert "panel_verified" in events and "plan_drafted" in events
    dates = [row["date"] for row in timeline]
    assert dates == sorted(dates)


def test_sample_trace_forward(store: Store) -> None:
    field_id, sample_id, _batch, _panel = make_verified_panel(store)
    schedule_id = make_schedule(store, field_id, code="SCH-1", due_date="2026-05-01")
    soil.complete_schedule(store, schedule_id, sample_id=sample_id)
    trace = soil_history.sample_trace(store, sample_id, today=TODAY)
    assert trace["sample"]["sample_code"] == "SMP-1"  # type: ignore[index]
    assert trace["field"]["field_code"] == "FLD-1"  # type: ignore[index]
    assignments = trace["assignments"]
    assert isinstance(assignments, list) and len(assignments) == 1
    assert assignments[0]["batch"]["batch_code"] == "BAT-1"
    panels = trace["panels"]
    assert isinstance(panels, list) and panels[0]["verdict"] == "deficient"
    discharged = trace["schedules_discharged"]
    assert isinstance(discharged, list)
    assert discharged[0]["schedule_code"] == "SCH-1"
    assert discharged[0]["completed_sample_code"] == "SMP-1"


def test_batch_trace_recall_direction(store: Store) -> None:
    ids = seed_trouble(store)
    trace = soil_history.batch_trace(store, ids["batch"], today=TODAY)
    # ids["batch"] is BAT-LATE, planned with nothing assigned.
    assert trace["batch"]["batch_code"] == "BAT-LATE"  # type: ignore[index]
    assert trace["assignments"] == [] and trace["panels"] == []
    assert trace["fee_cents_per_panel"] is None
    completed = soil.get_batch_by_code(store, "BAT-1")
    trace = soil_history.batch_trace(store, completed.id, today=TODAY)
    assert trace["field_codes"] == ["FLD-1"]
    assert trace["fee_cents_per_panel"] == 45000
    plans = trace["plans_on_its_panels"]
    assert isinstance(plans, list) and plans[0]["plan_code"] == "PLN-1"
    assert trace["plans_already_applied"] == 0  # approved, not applied
    assert trace["batch"]["completion_blockers"]  # type: ignore[index]


def test_panel_trace_both_ways(store: Store) -> None:
    ids = seed_trouble(store)
    trace = soil_history.panel_trace(store, ids["panel"], today=TODAY)
    assert trace["panel"]["panel_code"] == "PNL-1"  # type: ignore[index]
    assert trace["sample"]["sample_code"] == "SMP-1"  # type: ignore[index]
    assert trace["batch"]["lab_name"] == "Central soil lab"  # type: ignore[index]
    carried = trace["plans_carried"]
    assert isinstance(carried, list) and carried[0]["plan_code"] == "PLN-1"
    assert trace["plans_verified_by_it"] == []
    assert trace["age_days"] == 22
    assert trace["stale_by_date"] is False


def test_plan_trace_change_against_proof(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id)
    make_line(store, plan_id)  # lime targeting ph
    soil.approve_plan(store, plan_id)
    soil.apply_plan(store, plan_id, actual_cost_cents=120000, applied_date="2026-05-20")
    sample_id = make_received_sample(
        store,
        field_id,
        code="SMP-PROOF",
        sample_kind="verification",
        sampled_date="2026-05-25",
        received_date="2026-05-26",
    )
    batch_id = make_batch(store, code="BAT-PROOF", planned_date="2026-05-26")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-27")
    proof_id = make_panel(
        store,
        sample_id,
        batch_id,
        code="PNL-PROOF",
        ph=6.4,
        organic_matter_percent=3.0,
        nitrogen_mg_kg=35.0,
        potassium_mg_kg=200.0,
        zinc_mg_kg=1.5,
        analysis_date="2026-05-28",
    )
    soil.complete_batch(store, batch_id, completed_date="2026-05-29")
    soil.verify_panel(store, proof_id, verified_by="pat", verified_date="2026-05-30")
    soil.verify_plan(store, plan_id, verification_panel_id=proof_id, verified_date="2026-05-31")
    trace = soil_history.plan_trace(store, plan_id, today=TODAY)
    assert trace["evidence_panel"]["panel_code"] == "PNL-1"  # type: ignore[index]
    assert trace["proof_panel"]["panel_code"] == "PNL-PROOF"  # type: ignore[index]
    change = trace["targeted_change"]
    assert isinstance(change, list) and len(change) == 1
    assert change[0]["target_analyte"] == "ph"
    assert change[0]["evidence_value"] == 5.4
    assert change[0]["proof_value"] == 6.4
    assert change[0]["change"] == 1.0
    assert change[0]["evidence_flag"] == "acid"
    assert change[0]["proof_flag"] == "in_range"
    assert trace["days_applied_to_proof"] == 8
    panel_trace = soil_history.panel_trace(store, proof_id, today=TODAY)
    verified_by_it = panel_trace["plans_verified_by_it"]
    assert isinstance(verified_by_it, list)
    assert verified_by_it[0]["plan_code"] == "PLN-1"


def test_lab_trace_and_unknown_lab(store: Store) -> None:
    seed_trouble(store)
    trace = soil_history.lab_trace(store, " Central soil lab ", today=TODAY)
    assert trace["lab_name"] == "Central soil lab"
    batches = trace["batches"]
    assert isinstance(batches, list) and len(batches) == 2
    assert trace["batches_by_status"]["completed"] == 1  # type: ignore[index]
    assert trace["field_codes"] == ["FLD-1"]
    assert trace["fee_cents_total"] == 90000
    assert trace["fee_cents_completed"] == 45000
    assert trace["mean_turnaround_days"] == 9.0
    assert trace["panels_behind_turnaround"] == 1
    unknown = soil_history.lab_trace(store, "Nowhere lab", today=TODAY)
    assert unknown["batches"] == [] and unknown["panels"] == []
    assert unknown["mean_turnaround_days"] is None
    with pytest.raises(ValidationError):
        soil_history.lab_trace(store, "   ", today=TODAY)


def test_unknown_ids_raise(store: Store) -> None:
    with pytest.raises(NotFoundError):
        soil_history.field_trace(store, 999, today=TODAY)
    with pytest.raises(NotFoundError):
        soil_history.panel_trace(store, 999, today=TODAY)
    with pytest.raises(NotFoundError):
        soil_history.plan_trace(store, 999, today=TODAY)
