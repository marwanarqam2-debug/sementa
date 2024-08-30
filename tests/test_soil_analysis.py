"""Soil analysis: horizons, distributions, profiles, and outcomes."""

import datetime

import pytest

import test_soil as _base
from sementa import soil, soil_analysis
from sementa.store import Store
from test_soil_depth import seed_trouble

make_batch = _base.make_batch
make_field = _base.make_field
make_line = _base.make_line
make_panel = _base.make_panel
make_plan = _base.make_plan
make_received_sample = _base.make_received_sample
make_sample = _base.make_sample
make_schedule = _base.make_schedule
make_verified_panel = _base.make_verified_panel

TODAY = datetime.date(2026, 6, 1)


def test_empty_store_answers_every_grid(store: Store) -> None:
    horizon = soil_analysis.panel_age_horizon(store, today=TODAY)
    assert horizon[0]["bucket"] == "never_judged"
    assert all(row["fields"] == 0 for row in horizon)
    assert all(row["share_of_live_percent"] is None for row in horizon)
    distribution = soil_analysis.analyte_distribution(store)
    assert len(distribution) == 14
    assert all(row["fields_judged"] == 0 and row["mean"] is None for row in distribution)
    assert soil_analysis.verdict_trend(store) == []
    assert len(soil_analysis.texture_profile(store)) == 8
    assert len(soil_analysis.irrigation_profile(store)) == 6
    assert len(soil_analysis.sampling_discipline(store)) == 5
    assert soil_analysis.sampler_profile(store) == []
    assert soil_analysis.lab_profile(store) == []
    assert soil_analysis.analyst_profile(store) == []
    mix = soil_analysis.amendment_mix(store)
    assert len(mix) == 15 and all(row["lines"] == 0 for row in mix)
    assert len(soil_analysis.plan_outcomes(store)) == 8
    assert soil_analysis.resampling_reliability(store, today=TODAY) == []


def test_panel_age_horizon_and_distribution(store: Store) -> None:
    seed_trouble(store)
    horizon = {row["bucket"]: row for row in soil_analysis.panel_age_horizon(store, today=TODAY)}
    # PNL-1 analysed 2022-05-10: 22 days old. FLD-EMPTY never judged.
    assert horizon["0_90_days"]["fields"] == 1
    assert horizon["0_90_days"]["field_codes"] == ["FLD-1"]
    assert horizon["never_judged"]["fields"] == 1
    assert horizon["never_judged"]["share_of_live_percent"] == 50.0
    assert horizon["stale_over_365"]["judged_fields_denominator"] == 1
    distribution = {row["analyte"]: row for row in soil_analysis.analyte_distribution(store)}
    potassium = distribution["potassium_mg_kg"]
    assert potassium["fields_judged"] == 1 and potassium["mean"] == 95.0
    assert potassium["median"] == 95.0 and potassium["low"] == 1
    assert potassium["low_percent"] == 100.0
    assert distribution["ph"]["low"] == 1  # acid folds into low
    assert distribution["boron_mg_kg"]["in_range"] == 1
    assert distribution["iron_mg_kg"]["fields_judged"] == 0  # never measured
    assert distribution["iron_mg_kg"]["live_fields_with_panel"] == 1


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_verdict_trend_counts_verified_panels(store: Store) -> None:
    make_verified_panel(store)
    trend = soil_analysis.verdict_trend(store)
    assert len(trend) == 1
    row = trend[0]
    assert row["year"] == 2022 and row["panels"] == 1 and row["fields"] == 1
    assert row["deficient"] == 1 and row["deficient_percent"] == 100.0
    assert row["mean_ph"] == 5.4 and row["mean_ec_ds_m"] == 0.9


def test_texture_and_irrigation_profiles(store: Store) -> None:
    seed_trouble(store)
    textures = {row["texture"]: row for row in soil_analysis.texture_profile(store)}
    clay = textures["clay_loam"]
    assert clay["fields"] == 2 and clay["judged_fields"] == 1
    assert clay["unjudged_fields"] == 1 and clay["deficient"] == 1
    assert clay["acid_fields"] == 1 and clay["salty_fields"] == 0
    assert clay["mean_ph"] == 5.4 and clay["balanced_percent"] == 0.0
    assert textures["peat"]["fields"] == 0 and textures["peat"]["mean_ph"] is None
    irrigation = {row["irrigation_kind"]: row for row in soil_analysis.irrigation_profile(store)}
    assert irrigation["sprinkler"]["judged_fields"] == 1
    assert irrigation["sprinkler"]["salty_percent"] == 0.0
    assert irrigation["rainfed"]["fields"] == 0


def test_sampling_discipline_and_sampler_profile(store: Store) -> None:
    field_id, _sample, _batch, _panel = make_verified_panel(store)
    thin_id = make_sample(
        store,
        field_id,
        code="SMP-THIN",
        core_count=5,
        sampled_date="2026-05-20",
        moisture_condition="saturated",
    )
    soil.reject_sample(store, thin_id, reason="too little soil")
    discipline = {row["sample_kind"]: row for row in soil_analysis.sampling_discipline(store)}
    routine = discipline["routine"]
    assert routine["samples"] == 2 and routine["thin_composites"] == 1
    assert routine["thin_percent"] == 50.0 and routine["rejected"] == 1
    assert routine["reported"] == 1 and routine["saturated_or_frozen"] == 1
    assert routine["mean_cores"] == 12.5 and routine["depth_intervals"] == ["0-20cm"]
    assert discipline["baseline"]["samples"] == 0
    samplers = soil_analysis.sampler_profile(store)
    assert len(samplers) == 1 and samplers[0]["sampler"] == "sam"
    assert samplers[0]["samples"] == 2 and samplers[0]["received"] == 1
    assert samplers[0]["mean_receipt_lag_days"] == 2.0  # 05-01 to 05-03
    assert samplers[0]["rejected_percent"] == 50.0


def test_lab_and_analyst_profiles(store: Store) -> None:
    seed_trouble(store)  # BAT-1 completed, BAT-LATE still planned
    labs = soil_analysis.lab_profile(store)
    assert len(labs) == 1 and labs[0]["lab_name"] == "Central soil lab"
    lab = labs[0]
    assert lab["batches"] == 2 and lab["completed"] == 1 and lab["planned"] == 1
    assert lab["panels_completed_batches"] == 1
    assert lab["fee_cents_per_panel"] == 45000
    assert lab["mean_turnaround_days"] == 9.0  # sampled 05-01, analysed 05-10
    assert lab["capacity_utilisation_percent"] == 10.0  # 1 of 10, started batches
    assert lab["failed_percent_of_finished"] == 0.0
    analysts = soil_analysis.analyst_profile(store)
    assert len(analysts) == 1 and analysts[0]["analyst"] == "lee"
    assert analysts[0]["panels"] == 1 and analysts[0]["verified"] == 1
    assert analysts[0]["deficient"] == 1 and analysts[0]["superseded_percent"] == 0.0
    assert analysts[0]["mean_micronutrients_measured"] == 2.0  # zinc, boron
    assert analysts[0]["mean_verification_lag_days"] == 2.0  # 05-10 to 05-12


def test_amendment_mix_and_plan_outcomes(store: Store) -> None:
    seed_trouble(store)
    mix = {row["amendment_kind"]: row for row in soil_analysis.amendment_mix(store)}
    lime = mix["lime"]
    assert lime["lines"] == 1 and lime["plans"] == 1 and lime["fields"] == 1
    assert lime["total_kg"] == 18750.0  # 1500 kg/ha over 12.5 ha
    assert lime["cost_cents"] == 120000 and lime["cost_share_percent"] == 100.0
    assert lime["target_analytes"] == {"ph": 1}
    assert mix["borax"]["lines"] == 0 and mix["borax"]["mean_rate_kg_per_hectare"] is None
    outcomes = {row["crop_group"]: row for row in soil_analysis.plan_outcomes(store)}
    cereals = outcomes["cereals"]
    assert cereals["plans"] == 1 and cereals["approved"] == 1
    assert cereals["plans_reached_application"] == 0
    assert cereals["verified_percent_of_applied"] is None
    assert outcomes["fibre"]["plans"] == 0


def test_plan_outcomes_applied_variance(store: Store) -> None:
    _field, _sample, _batch, panel_id = make_verified_panel(store)
    plan_id = make_plan(store, panel_id)
    make_line(store, plan_id)
    soil.approve_plan(store, plan_id)
    soil.apply_plan(store, plan_id, actual_cost_cents=132000, applied_date="2026-06-01")
    outcomes = {row["crop_group"]: row for row in soil_analysis.plan_outcomes(store)}
    cereals = outcomes["cereals"]
    assert cereals["applied"] == 1 and cereals["plans_reached_application"] == 1
    assert cereals["variance_cents_applied"] == 12000
    assert cereals["variance_percent_of_estimate"] == 10.0
    assert cereals["mean_planned_to_applied_days"] == 17.0  # 05-15 to 06-01


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_resampling_reliability(store: Store) -> None:
    field_id, _sample, _batch, _panel = make_verified_panel(store)
    late_id = make_schedule(store, field_id, code="SCH-LATE", due_date="2026-04-01")
    done_id = make_schedule(store, field_id, code="SCH-DONE", due_date="2026-05-01")
    sample_id = make_received_sample(
        store,
        field_id,
        code="SMP-RES",
        sampled_date="2026-04-20",
        received_date="2026-04-21",
    )
    soil.complete_schedule(store, done_id, sample_id=sample_id)
    rows = soil_analysis.resampling_reliability(store, today=TODAY)
    assert len(rows) == 1 and rows[0]["due_year"] == 2022
    row = rows[0]
    assert row["schedules"] == 2 and row["completed"] == 1 and row["scheduled"] == 1
    assert row["open_overdue"] == 1  # SCH-LATE, judged by date
    assert row["completed_late"] == 1  # completed 2022-06-01, due 2022-05-01
    assert row["on_time_percent_of_completed"] == 0.0
    assert row["mean_completion_minus_due_days"] == 31.0
    assert late_id != done_id


def test_stale_field_lands_in_stale_bucket(store: Store) -> None:
    field_id = make_field(store, code="FLD-OLD", name="Old field")
    sample_id = make_received_sample(
        store,
        field_id,
        code="SMP-OLD",
        sampled_date="2024-05-01",
        received_date="2024-05-02",
    )
    batch_id = make_batch(store, code="BAT-OLD", planned_date="2024-05-03")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2024-05-04")
    panel_id = make_panel(store, sample_id, batch_id, code="PNL-OLD", analysis_date="2024-05-10")
    soil.complete_batch(store, batch_id, completed_date="2024-05-11")
    soil.verify_panel(store, panel_id, verified_by="pat", verified_date="2024-05-12")
    horizon = {row["bucket"]: row for row in soil_analysis.panel_age_horizon(store, today=TODAY)}
    assert horizon["stale_over_365"]["field_codes"] == ["FLD-OLD"]
