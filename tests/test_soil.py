"""Soil fields, samples, batches, panels, plans, and schedules."""

import datetime

import pytest

from conftest import maker
from sementa import soil
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_field = maker(
    soil.create_field,
    code="FLD-1",
    name="North seed wheat",
    area_hectares=12.5,
    crop_group="cereals",
    texture="clay_loam",
    irrigation_kind="sprinkler",
    location="Block A",
    notes="wheat seed rotation",
)

make_sample = maker(
    soil.collect_sample,
    "field_id",
    code="SMP-1",
    sampler="sam",
    sample_kind="routine",
    sampled_date="2026-05-01",
    core_count=20,
)

make_batch = maker(
    soil.plan_batch,
    code="BAT-1",
    planned_date="2026-05-05",
    suite="comprehensive",
    lab_name="Central soil lab",
    analyst="lee",
    capacity_samples=10,
    fee_cents=45000,
)

make_panel = maker(
    soil.record_panel,
    "sample_id",
    "batch_id",
    code="PNL-1",
    analyst="lee",
    ph=5.4,
    ec_ds_m=0.9,
    organic_matter_percent=1.6,
    nitrogen_mg_kg=14.0,
    phosphorus_mg_kg=22.0,
    potassium_mg_kg=95.0,
    zinc_mg_kg=0.6,
    boron_mg_kg=0.8,
    analysis_date="2026-05-10",
)

make_plan = maker(
    soil.create_plan,
    "panel_id",
    code="PLN-1",
    planned_date="2026-05-15",
    target_date="2026-06-20",
)

make_line = maker(
    soil.add_line,
    "plan_id",
    amendment_kind="lime",
    target_analyte="ph",
    rate_kg_per_hectare=1500.0,
    application_method="incorporated",
    timing="before first irrigation",
    cost_cents=120000,
)

make_schedule = maker(
    soil.schedule_resampling,
    "field_id",
    code="SCH-1",
    due_date="2027-05-01",
    interval_days=365,
)


def make_received_sample(store: Store, field_id: int, **overrides: object) -> int:
    """One collected sample booked into the laboratory."""
    received_date = str(overrides.pop("received_date", "2026-05-03"))
    sample_id = make_sample(store, field_id, **overrides)
    soil.receive_sample(store, sample_id, received_date=received_date)
    return sample_id


def make_running_batch(store: Store, sample_id: int, **overrides: object) -> int:
    """One planned batch holding the sample, started at the bench."""
    batch_id = make_batch(store, **overrides)
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    return batch_id


def make_verified_panel(store: Store) -> tuple[int, int, int, int]:
    """Field, sample, batch, and verified deficient panel."""
    field_id = make_field(store)
    sample_id = make_received_sample(store, field_id)
    batch_id = make_running_batch(store, sample_id)
    panel_id = make_panel(store, sample_id, batch_id)
    soil.complete_batch(store, batch_id, completed_date="2026-05-11")
    soil.verify_panel(store, panel_id, verified_by="pat", verified_date="2026-05-12")
    return field_id, sample_id, batch_id, panel_id


def test_field_lifecycle_and_validation(store: Store) -> None:
    field_id = make_field(store)
    field = soil.get_field_by_code(store, "FLD-1")
    assert field.id == field_id and field.status == "active" and field.live
    assert field.status_reason == ""
    rested = soil.rest_field(store, field_id, notes="cover crop year")
    assert rested.status == "resting" and rested.live
    assert "cover crop" in rested.notes
    assert soil.reactivate_field(store, field_id).status == "active"
    retired = soil.retire_field(store, field_id, reason="sold for housing")
    assert retired.status == "retired" and not retired.live
    assert retired.status_reason == "sold for housing"
    with pytest.raises(RuleRefusedError, match="live field"):
        make_sample(store, field_id, code="SMP-X")
    with pytest.raises(ValidationError, match="crop_group"):
        make_field(store, code="FLD-2", crop_group="moon_crops")
    with pytest.raises(ConflictError, match="already exists"):
        make_field(store)
    with pytest.raises(NotFoundError):
        soil.get_field(store, 9999)


def test_sample_collection_gates(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_sample(store, field_id)
    sample = soil.get_sample(store, sample_id)
    assert sample.status == "collected" and sample.depth_cm == 20
    assert not sample.thin_composite and sample.turnaround_days is None
    thin_id = make_sample(store, field_id, code="SMP-THIN", core_count=6)
    assert soil.get_sample(store, thin_id).thin_composite
    with pytest.raises(ValidationError, match="must exceed"):
        make_sample(
            store,
            field_id,
            code="SMP-BAD",
            depth_top_cm=20,
            depth_bottom_cm=20,
        )
    with pytest.raises(ValidationError, match="in the future"):
        make_sample(store, field_id, code="SMP-FUT", sampled_date="2026-06-02")
    received = soil.receive_sample(store, sample_id, received_date="2026-05-03")
    assert received.status == "received" and received.turnaround_days == 2
    rejected = soil.reject_sample(store, thin_id, reason="bag unlabelled")
    assert rejected.status == "rejected"
    assert rejected.status_reason == "bag unlabelled"
    archived = soil.archive_sample(store, thin_id, reason="retake received")
    assert archived.status == "archived" and archived.status_reason == ""


def test_batch_assignment_capacity_and_release(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_received_sample(store, field_id)
    other_id = make_received_sample(store, field_id, code="SMP-2")
    batch_id = make_batch(store, capacity_samples=1)
    row_id = soil.add_sample_to_batch(store, batch_id, sample_id=sample_id).id
    with pytest.raises(RuleRefusedError, match="at capacity"):
        soil.add_sample_to_batch(store, batch_id, sample_id=other_id)
    second_id = make_batch(store, code="BAT-2")
    with pytest.raises(RuleRefusedError, match="already assigned to open"):
        soil.add_sample_to_batch(store, second_id, sample_id=sample_id)
    soil.remove_sample_from_batch(store, row_id, reason="wrong suite")
    soil.add_sample_to_batch(store, second_id, sample_id=sample_id)
    soil.start_batch(store, second_id, started_date="2026-05-06")
    assert soil.get_sample(store, sample_id).status == "in_analysis"
    failed = soil.fail_batch(store, second_id, reason="extractor fault")
    assert failed.status == "failed" and failed.closed_reason == "extractor fault"
    assert soil.get_sample(store, sample_id).status == "received"
    with pytest.raises(RuleRefusedError, match="no samples"):
        soil.start_batch(store, batch_id)


def test_panel_flags_verdict_and_snapshot(store: Store) -> None:
    _field, _sample, _batch, panel_id = make_verified_panel(store)
    panel = soil.get_panel(store, panel_id)
    assert panel.status == "verified" and panel.verified_by == "pat"
    assert panel.ph_flag == "acid" and panel.ec_flag == "in_range"
    assert panel.organic_matter_flag == "low"
    assert panel.nitrogen_flag == "low" and panel.potassium_flag == "low"
    assert panel.phosphorus_flag == "in_range"
    assert panel.flags["zinc_mg_kg"] == "low"
    assert panel.flags["boron_mg_kg"] == "in_range"
    assert "iron_mg_kg" not in panel.flags  # unmeasured, never zero
    assert panel.verdict == "deficient"
    assert panel.measured_micronutrients == 2
    # Cereals band snapshotted onto the panel.
    assert (panel.ph_min, panel.ph_max) == (6.0, 7.5)
    assert (panel.potassium_min, panel.potassium_max) == (120.0, 300.0)
    suggestions = soil.amendment_suggestions(panel.flags)
    kinds = {row["amendment_kind"] for row in suggestions}
    assert {"lime", "compost", "nitrogen_fertiliser", "potash_fertiliser", "zinc_sulphate"} <= kinds


def test_panel_recording_and_verification_gates(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_received_sample(store, field_id)
    batch_id = make_batch(store)
    with pytest.raises(RuleRefusedError, match="only while the batch runs"):
        make_panel(store, sample_id, batch_id)
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    stranger_id = make_received_sample(store, field_id, code="SMP-9")
    with pytest.raises(RuleRefusedError, match="not assigned"):
        make_panel(store, stranger_id, batch_id, code="PNL-9")
    panel_id = make_panel(store, sample_id, batch_id)
    with pytest.raises(RuleRefusedError, match="already has a panel"):
        make_panel(store, sample_id, batch_id, code="PNL-2")
    with pytest.raises(RuleRefusedError, match="second person"):
        soil.verify_panel(store, panel_id, verified_by="lee")
    with pytest.raises(RuleRefusedError, match="only a verified panel"):
        make_plan(store, panel_id)
    soil.verify_panel(store, panel_id, verified_by="pat")
    superseded = soil.supersede_panel(store, panel_id, reason="rerun ordered")
    assert superseded.status == "superseded"
    assert superseded.status_reason == "rerun ordered"


def test_batch_completion_requires_every_panel(store: Store) -> None:
    field_id = make_field(store)
    first_id = make_received_sample(store, field_id)
    second_id = make_received_sample(store, field_id, code="SMP-2")
    batch_id = make_batch(store)
    soil.add_sample_to_batch(store, batch_id, sample_id=first_id)
    soil.add_sample_to_batch(store, batch_id, sample_id=second_id)
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    make_panel(store, first_id, batch_id)
    blockers = soil.batch_completion_blockers(store, batch_id)
    assert len(blockers) == 1 and "SMP-2" in blockers[0]
    with pytest.raises(RuleRefusedError, match="cannot complete"):
        soil.complete_batch(store, batch_id)
    make_panel(store, second_id, batch_id, code="PNL-2")
    completed = soil.complete_batch(store, batch_id, completed_date="2026-05-11")
    assert completed.status == "completed" and completed.closed_reason == ""
    assert soil.get_sample(store, first_id).status == "reported"
    assert soil.get_sample(store, second_id).status == "reported"


def test_interpret_values_mixed_and_excess(store: Store) -> None:
    judged = soil.interpret_values(
        "vegetables",
        {
            "ph": 7.6,
            "ec_ds_m": 2.4,
            "organic_matter_percent": 3.0,
            "nitrogen_mg_kg": 90.0,
            "phosphorus_mg_kg": 10.0,
            "potassium_mg_kg": 250.0,
            "boron_mg_kg": 2.8,
        },
    )
    assert judged["verdict"] == "mixed"
    flags = judged["flags"]
    assert isinstance(flags, dict)
    assert flags["ph"] == "alkaline" and flags["ec_ds_m"] == "salty"
    assert flags["phosphorus_mg_kg"] == "low"
    assert "zinc_mg_kg" in judged["unmeasured_analytes"]  # type: ignore[operator]
    kinds = {
        row["amendment_kind"]
        for row in judged["suggestions"]  # type: ignore[union-attr]
    }
    assert "leaching_irrigation" in kinds and "elemental_sulphur" in kinds
    with pytest.raises(ValidationError, match="required on every panel"):
        soil.interpret_values("cereals", {"ph": 6.5})
    assert soil.analyte_flag("potassium_mg_kg", 120.0, "cereals") == "in_range"


def test_plan_lifecycle_and_costs(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id)
    plan = soil.get_plan(store, plan_id)
    assert plan.field_id == field_id and plan.crop_group == "cereals"
    assert plan.status == "draft" and plan.open
    with pytest.raises(RuleRefusedError, match="no amendment lines"):
        soil.approve_plan(store, plan_id)
    line_id = make_line(store, plan_id)
    with pytest.raises(RuleRefusedError, match="already has a lime"):
        make_line(store, plan_id)
    make_line(
        store,
        plan_id,
        amendment_kind="potash_fertiliser",
        target_analyte="potassium_mg_kg",
        rate_kg_per_hectare=180.0,
        cost_cents=80000,
    )
    assert soil.plan_estimated_cost_cents(store, plan_id) == 200000
    approved = soil.approve_plan(store, plan_id)
    assert approved.status == "approved"
    assert approved.estimated_cost_cents == 200000
    with pytest.raises(RuleRefusedError, match="only in draft"):
        soil.remove_line(store, line_id)
    applied = soil.apply_plan(store, plan_id, actual_cost_cents=215000, applied_date="2026-05-20")
    assert applied.status == "applied" and applied.cost_variance_cents == 15000
    with pytest.raises(RuleRefusedError, match="cannot move"):
        soil.cancel_plan(store, plan_id, reason="changed our minds")


def test_plan_verification_gates(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id)
    make_line(store, plan_id)
    soil.approve_plan(store, plan_id)
    soil.apply_plan(store, plan_id, actual_cost_cents=120000, applied_date="2026-05-20")
    # The carrying panel predates application: cannot verify.
    with pytest.raises(RuleRefusedError, match="not after"):
        soil.verify_plan(store, plan_id, verification_panel_id=panel_id)
    # A later verified panel from the same field verifies.
    sample_id = make_received_sample(
        store,
        field_id,
        code="SMP-V",
        sample_kind="verification",
        sampled_date="2026-05-25",
        received_date="2026-05-26",
    )
    batch_id = make_batch(store, code="BAT-V", planned_date="2026-05-26")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-27")
    proving_id = make_panel(
        store,
        sample_id,
        batch_id,
        code="PNL-V",
        ph=6.4,
        organic_matter_percent=2.4,
        nitrogen_mg_kg=30.0,
        potassium_mg_kg=180.0,
        zinc_mg_kg=1.2,
        analysis_date="2026-05-29",
    )
    soil.complete_batch(store, batch_id, completed_date="2026-05-30")
    with pytest.raises(RuleRefusedError, match="only a verified panel verifies"):
        soil.verify_plan(store, plan_id, verification_panel_id=proving_id)
    soil.verify_panel(store, proving_id, verified_by="pat", verified_date="2026-05-31")
    verified = soil.verify_plan(
        store,
        plan_id,
        verification_panel_id=proving_id,
        verified_date="2026-06-01",
    )
    assert verified.status == "verified" and not verified.open
    assert verified.verification_panel_id == proving_id
    assert soil.get_panel(store, proving_id).verdict == "balanced"


def test_schedule_lifecycle_and_spawn(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    schedule_id = make_schedule(store, field_id, basis_panel_id=panel_id)
    schedule = soil.get_schedule(store, schedule_id)
    assert schedule.status == "scheduled" and schedule.open
    wrong_depth_id = make_sample(
        store,
        field_id,
        code="SMP-DEEP",
        sampled_date="2026-05-20",
        depth_top_cm=20,
        depth_bottom_cm=40,
    )
    with pytest.raises(RuleRefusedError, match="owes 0-20"):
        soil.complete_schedule(store, schedule_id, sample_id=wrong_depth_id)
    answering_id = make_sample(store, field_id, code="SMP-NEXT", sampled_date="2026-05-21")
    completed = soil.complete_schedule(
        store, schedule_id, sample_id=answering_id, next_code="SCH-2"
    )
    assert completed.status == "completed" and not completed.open
    successor = soil.get_schedule_by_code(store, "SCH-2")
    assert successor.status == "scheduled"
    assert successor.due_date == datetime.date(2027, 5, 21)
    missed = soil.miss_schedule(store, successor.id, reason="flooded access")
    assert missed.status == "missed" and missed.closed_reason == "flooded access"
    with pytest.raises(RuleRefusedError, match="open resampling"):
        make_schedule(store, field_id, code="SCH-3")
        soil.retire_field(store, field_id, reason="rotation ended")


def test_latest_verified_panel_and_counts(store: Store) -> None:
    field_id, _sample, _batch, panel_id = make_verified_panel(store)
    latest = soil.latest_verified_panel(store, field_id)
    assert latest is not None and latest.id == panel_id
    assert soil.samples_by_status(store, field_id)["reported"] == 1
    assert soil.plans_by_status(store, field_id)["draft"] == 0
    row = soil.panel_row(latest)
    assert row["verdict"] == "deficient" and row["panel_code"] == "PNL-1"
    empty_id = make_field(store, code="FLD-EMPTY", name="Unsampled")
    assert soil.latest_verified_panel(store, empty_id) is None
