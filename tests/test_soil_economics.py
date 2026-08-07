"""Soil economics over seeded fields, plans, batches, and schedules."""

import datetime

import pytest

import test_soil as soil_makers
from sementa import soil
from sementa.soil_economics import (
    amendment_kind_unit_costs,
    amendment_spend_by_crop_group,
    batch_capacity_economics,
    deficiency_correction_ranking,
    economics_overview,
    field_economics_ledger,
    panel_turnaround_economics,
    plan_variance_by_crop_group,
    resampling_compliance_value,
    verified_correction_economics,
)
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def _seed(store: Store) -> dict[str, int]:
    """Cereals plan verified after spend; vegetables plan applied."""
    field_id, _sample, _batch, panel_id = soil_makers.make_verified_panel(store)
    plan_id = soil_makers.make_plan(store, panel_id)
    soil_makers.make_line(store, plan_id)  # lime for pH, 120000 cents
    soil_makers.make_line(
        store,
        plan_id,
        cost_cents=80000,
        rate_kg_per_hectare=180.0,
        target_analyte="potassium_mg_kg",
        amendment_kind="potash_fertiliser",
    )
    soil.approve_plan(store, plan_id)
    soil.apply_plan(store, plan_id, actual_cost_cents=215000, applied_date="2026-05-20")
    proving_sample = soil_makers.make_received_sample(
        store,
        field_id,
        received_date="2026-05-26",
        sampled_date="2026-05-25",
        sample_kind="verification",
        code="SMP-V",
    )
    proving_batch = soil_makers.make_batch(
        store, code="BAT-V", planned_date="2026-05-26", fee_cents=30000
    )
    soil.add_sample_to_batch(store, proving_batch, sample_id=proving_sample)
    soil.start_batch(store, proving_batch, started_date="2026-05-27")
    proving_panel = soil_makers.make_panel(
        store,
        proving_sample,
        proving_batch,
        analysis_date="2026-05-29",
        zinc_mg_kg=1.2,
        potassium_mg_kg=180.0,
        nitrogen_mg_kg=30.0,
        organic_matter_percent=2.4,
        ph=6.4,
        code="PNL-V",
    )
    soil.complete_batch(store, proving_batch, completed_date="2026-05-30")
    soil.verify_panel(store, proving_panel, verified_by="pat", verified_date="2026-05-31")
    soil.verify_plan(
        store, plan_id, verification_panel_id=proving_panel, verified_date="2026-06-01"
    )

    veg_field = soil_makers.make_field(
        store,
        code="FLD-2",
        name="South vegetables",
        area_hectares=4.0,
        crop_group="vegetables",
    )
    veg_sample = soil_makers.make_received_sample(store, veg_field, code="SMP-2")
    veg_batch = soil_makers.make_running_batch(store, veg_sample, code="BAT-2", fee_cents=20000)
    veg_panel = soil_makers.make_panel(
        store,
        veg_sample,
        veg_batch,
        code="PNL-2",
        ph=6.8,
        organic_matter_percent=3.0,
        nitrogen_mg_kg=50.0,
        phosphorus_mg_kg=10.0,
        potassium_mg_kg=200.0,
        zinc_mg_kg=None,
        boron_mg_kg=None,
    )
    soil.complete_batch(store, veg_batch, completed_date="2026-05-11")
    soil.verify_panel(store, veg_panel, verified_by="pat", verified_date="2026-05-12")
    veg_plan = soil_makers.make_plan(store, veg_panel, code="PLN-2")
    soil_makers.make_line(
        store,
        veg_plan,
        amendment_kind="phosphate_fertiliser",
        target_analyte="phosphorus_mg_kg",
        rate_kg_per_hectare=120.0,
        cost_cents=40000,
    )
    soil.approve_plan(store, veg_plan)
    soil.apply_plan(store, veg_plan, actual_cost_cents=36000, applied_date="2026-05-20")

    soil_makers.make_schedule(
        store, field_id, code="SCH-1", due_date="2026-05-01", basis_panel_id=panel_id
    )
    veg_schedule = soil_makers.make_schedule(store, veg_field, code="SCH-2", due_date="2026-05-20")
    answering = soil_makers.make_sample(
        store, veg_field, code="SMP-NEXT", sampled_date="2026-05-18"
    )
    soil.complete_schedule(
        store,
        veg_schedule,
        sample_id=answering,
        next_code="SCH-3",
        today=datetime.date(2026, 5, 19),
    )
    return {
        "field": field_id,
        "veg_field": veg_field,
        "plan": plan_id,
        "veg_plan": veg_plan,
    }


def test_amendment_spend_per_hectare_by_crop_group(store: Store) -> None:
    _seed(store)
    spend = amendment_spend_by_crop_group(store)
    cereals = spend["cereals"]
    assert cereals["estimated_cost_cents"] == 200000
    assert cereals["actual_cost_cents"] == 215000
    assert cereals["committed_area_hectares"] == 12.5
    assert cereals["estimated_cents_per_treated_hectare"] == 16000
    assert cereals["actual_cents_per_treated_hectare"] == 17200
    vegetables = spend["vegetables"]
    assert vegetables["actual_cents_per_treated_hectare"] == 9000
    assert spend["pulses"]["plans"] == 0
    assert spend["pulses"]["actual_cents_per_treated_hectare"] is None


def test_plan_variance_by_crop_group(store: Store) -> None:
    _seed(store)
    variance = plan_variance_by_crop_group(store)
    assert variance["cereals"]["variance_cents"] == 15000
    assert variance["cereals"]["variance_percent_of_estimated"] == 7.5
    assert variance["cereals"]["plans_over_by_tenth"] == 0
    assert variance["cereals"]["worst_plan_code"] == "PLN-1"
    assert variance["vegetables"]["variance_cents"] == -4000
    assert variance["vegetables"]["plans_under_estimate"] == 1


def test_amendment_kind_unit_costs(store: Store) -> None:
    _seed(store)
    kinds = amendment_kind_unit_costs(store)
    lime = kinds["lime"]
    assert lime["material_kg"] == 1500.0 * 12.5
    assert lime["cents_per_kg_material"] == pytest.approx(round(120000 / 18750, 2))
    assert lime["cents_per_treated_hectare"] == 9600
    assert kinds["phosphate_fertiliser"]["cents_per_treated_hectare"] == 10000
    assert "gypsum" not in kinds


def test_panel_turnaround_economics_nested(store: Store) -> None:
    _seed(store)
    turnaround = panel_turnaround_economics(store)
    overall = turnaround["overall"]
    assert isinstance(overall, dict)
    assert overall["panels"] == 3 and overall["verified_panels"] == 3
    assert overall["batch_fee_cents"] == 45000 + 30000 + 20000
    assert overall["fee_cents_per_verified_panel"] == round(95000 / 3)
    # Sampled 05-01, verified 05-12 twice; proving panel 05-25 to 05-31.
    assert overall["mean_sample_to_verified_days"] == pytest.approx(round((11 + 6 + 11) / 3, 1))
    by_lab = turnaround["by_lab"]
    assert isinstance(by_lab, dict) and "Central soil lab" in by_lab
    by_suite = turnaround["by_suite"]
    assert isinstance(by_suite, dict)
    assert by_suite["comprehensive"]["panels"] == 3  # type: ignore[index]


def test_batch_capacity_economics(store: Store) -> None:
    _seed(store)
    batches = batch_capacity_economics(store)
    first = batches["BAT-1"]
    assert first["assigned_samples"] == 1 and first["capacity_samples"] == 10
    assert first["capacity_used_percent"] == 10.0
    assert first["empty_slots"] == 9
    assert first["fee_cents_per_capacity_slot"] == 4500
    assert first["fee_cents_per_panel"] == 45000
    assert first["sunk_fee_cents"] == 0
    assert first["run_days"] == 5


def test_deficiency_correction_ranking(store: Store) -> None:
    _seed(store)
    ranking = deficiency_correction_ranking(store)
    by_analyte = {row["target_analyte"]: row for row in ranking}
    assert by_analyte["ph"]["mean_deficit"] == pytest.approx(0.6)
    assert by_analyte["ph"]["cents_per_treated_hectare"] == 9600
    assert by_analyte["potassium_mg_kg"]["mean_deficit"] == 25.0
    assert by_analyte["phosphorus_mg_kg"]["cents_per_treated_hectare"] == 10000
    assert ranking[0]["target_analyte"] == "potassium_mg_kg"  # 6400/ha, cheapest
    assert [row["rank"] for row in ranking] == [1, 2, 3]


def test_verified_correction_economics(store: Store) -> None:
    _seed(store)
    proven = verified_correction_economics(store)
    assert proven["ph"]["verified_plans"] == 1
    assert proven["ph"]["cents_per_verified_hectare"] == 9600
    assert proven["phosphorus_mg_kg"]["verified_plans"] == 0
    assert proven["phosphorus_mg_kg"]["cents_per_verified_plan"] is None
    assert proven["phosphorus_mg_kg"]["unproven_applied_cost_cents"] == 40000


def test_resampling_compliance_value(store: Store) -> None:
    _seed(store)
    value = resampling_compliance_value(store, today=TODAY)
    assert value["schedules"] == 3
    assert value["completed"] == 1 and value["completed_on_time"] == 1
    assert value["open_overdue"] == 1
    assert value["compliance_percent_of_due"] == 50.0
    # Cereals field 31 days overdue on 12.5 ha at 40 cents/ha/day.
    assert value["overdue_risk_cents"] == round(12.5 * 31 * 40)
    assert value["resample_cost_to_clear_overdue_cents"] == 18000
    overdue = value["overdue_fields"]
    assert isinstance(overdue, list) and overdue[0]["field_code"] == "FLD-1"
    with pytest.raises(ValueError, match="must not be negative"):
        resampling_compliance_value(store, today=TODAY, value_per_hectare_cents=-1)


def test_field_ledger_and_overview(store: Store) -> None:
    empty = economics_overview(store, today=TODAY)
    assert empty["total_soil_cost_cents"] == 0
    assert empty["cheapest_correction_analyte"] is None
    _seed(store)
    ledger = field_economics_ledger(store)
    cereals = ledger["FLD-1"]
    assert cereals["actual_amendment_cents"] == 215000
    assert cereals["bench_fee_share_cents"] == 45000 + 30000
    assert cereals["total_cents_per_hectare"] == round((215000 + 75000) / 12.5)
    assert ledger["FLD-2"]["bench_fee_share_cents"] == 20000
    overview = economics_overview(store, today=TODAY)
    assert overview["actual_amendment_cents"] == 251000
    assert overview["bench_fee_cents"] == 95000
    assert overview["dearest_crop_group_by_actual"] == "cereals"
    assert overview["cheapest_correction_analyte"] == "potassium_mg_kg"
    assert overview["compliance_percent_of_due"] == 50.0
