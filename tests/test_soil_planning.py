"""Soil planning: walks, bench capacity, queues, budgets, campaigns."""

import datetime

import pytest

import test_soil as _base
from sementa import soil, soil_planning
from sementa.errors import ValidationError
from sementa.store import Store
from test_soil_depth import seed_trouble

make_batch = _base.make_batch
make_field = _base.make_field
make_line = _base.make_line
make_panel = _base.make_panel
make_plan = _base.make_plan
make_received_sample = _base.make_received_sample
make_running_batch = _base.make_running_batch
make_sample = _base.make_sample
make_schedule = _base.make_schedule
make_verified_panel = _base.make_verified_panel

TODAY = datetime.date(2026, 6, 1)


def test_empty_store_plans_answer_zero(store: Store) -> None:
    walk = soil_planning.resampling_plan(store, today=TODAY)
    assert walk["fields_to_walk"] == 0 and walk["walk_list"] == []
    capacity = soil_planning.batch_capacity_plan(store, today=TODAY)
    assert capacity["waiting_samples"] == 0 and capacity["new_batches_needed"] == 0
    queue = soil_planning.verification_queue_plan(store, today=TODAY)
    assert queue["panels_waiting"] == 0 and queue["oldest_age_days"] is None
    budget = soil_planning.amendment_budget_plan(store, today=TODAY)
    assert budget["total_cost_cents"] == 0 and budget["plans"] == []
    campaign = soil_planning.sampling_campaign_plan(store, today=TODAY)
    assert campaign["campaign_fields"] == 0 and campaign["bench_runs_needed"] == 0
    assert campaign["estimated_fee_cents"] is None  # no completed batch to price from
    watch = soil_planning.analyte_watch_plan(store)
    assert watch["watch_list"] == []
    with pytest.raises(ValidationError, match="horizon_days"):
        soil_planning.resampling_plan(store, horizon_days=0)
    with pytest.raises(ValidationError, match="suite"):
        soil_planning.batch_capacity_plan(store, suite="deluxe")


def test_resampling_plan_walks_overdue_and_unjudged(store: Store) -> None:
    seed_trouble(store)
    plan = soil_planning.resampling_plan(store, horizon_days=90, today=TODAY)
    walk = plan["walk_list"]
    assert isinstance(walk, list)
    codes = [row["field_code"] for row in walk]
    assert codes == ["FLD-1", "FLD-EMPTY"]  # overdue schedule first
    assert walk[0]["reason"] == "schedule_overdue"
    assert walk[0]["schedule_code"] == "SCH-LATE"
    assert walk[0]["days_to_due"] == -61
    assert walk[1]["reason"] == "no_verified_panel"
    assert walk[1]["sample_kind"] == "resample"  # SMP-STUCK sets the depth
    assert plan["denominators"] == {
        "live_fields": 2,
        "live_fields_scheduled_inside_horizon": 1,
        "stale_window_days": 365,
    }
    assert plan["area_hectares_to_walk"] == 25.0


def test_resampling_plan_skips_current_fields(store: Store) -> None:
    field_id, _sample, _batch, _panel = make_verified_panel(store)
    make_schedule(store, field_id, code="SCH-FAR", due_date="2027-05-01")
    plan = soil_planning.resampling_plan(store, horizon_days=90, today=TODAY)
    assert plan["fields_to_walk"] == 0


def test_batch_capacity_plan_assigns_fifo_and_overflows(store: Store) -> None:
    field_id = make_field(store)
    first = make_received_sample(store, field_id, code="SMP-A", sampled_date="2026-05-01")
    second = make_received_sample(
        store,
        field_id,
        code="SMP-B",
        sampled_date="2026-05-02",
        received_date="2026-05-04",
    )
    third = make_received_sample(
        store,
        field_id,
        code="SMP-C",
        sampled_date="2026-05-03",
        received_date="2026-05-05",
    )
    batch_id = make_batch(store, code="BAT-SMALL", capacity_samples=2)
    plan = soil_planning.batch_capacity_plan(store, new_batch_capacity=2, today=TODAY)
    assert plan["waiting_samples"] == 3
    batches = plan["planned_batches"]
    assert isinstance(batches, list) and len(batches) == 1
    assert batches[0]["batch_code"] == "BAT-SMALL"
    assert batches[0]["proposed_sample_codes"] == ["SMP-A", "SMP-B"]  # oldest first
    assert batches[0]["full_after_plan"] is True
    assert plan["overflow_sample_codes"] == ["SMP-C"]
    assert plan["new_batches_needed"] == 1
    assert plan["denominators"]["received_samples"] == 3
    # Nothing was assigned: the plan proposes, the gate disposes.
    assert soil.batch_sample_ids(store, batch_id) == []
    assert {first, second, third} == {1, 2, 3}
    # A suite filter that matches nothing leaves all three overflowing.
    filtered = soil_planning.batch_capacity_plan(store, suite="basic", today=TODAY)
    assert filtered["planned_batches"] == []
    assert filtered["overflow_samples"] == 3


def test_verification_queue_ranks_severity_then_age(store: Store) -> None:
    field_id = make_field(store)
    sample_id = make_received_sample(store, field_id)
    batch_id = make_running_batch(store, sample_id)
    make_panel(store, sample_id, batch_id)  # deficient, recorded
    other_field = make_field(store, code="FLD-2", name="Balanced field")
    other_sample = make_received_sample(
        store,
        other_field,
        code="SMP-2",
        sampled_date="2026-04-01",
        received_date="2026-04-02",
    )
    other_batch = make_running_batch(store, other_sample, code="BAT-2", planned_date="2026-04-03")
    make_panel(
        store,
        other_sample,
        other_batch,
        code="PNL-2",
        ph=6.5,
        organic_matter_percent=3.0,
        nitrogen_mg_kg=35.0,
        potassium_mg_kg=200.0,
        zinc_mg_kg=1.5,
        analysis_date="2026-04-10",
    )
    queue = soil_planning.verification_queue_plan(store, today=TODAY)
    rows = queue["queue"]
    assert isinstance(rows, list)
    # Deficient PNL-1 outranks older balanced PNL-2.
    assert [row["panel_code"] for row in rows] == ["PNL-1", "PNL-2"]
    assert rows[0]["queue_position"] == 1 and rows[0]["analyst"] == "lee"
    assert queue["panels_waiting"] == 2
    assert queue["waiting_by_analyst"] == {"lee": 2}
    assert queue["oldest_age_days"] == 52  # 2022-04-10 to 2022-06-01


def test_amendment_budget_plan_splits_draft_and_approved(store: Store) -> None:
    ids = seed_trouble(store)  # approved PLN-1, lime 120000, target 2022-06-20
    budget = soil_planning.amendment_budget_plan(store, horizon_days=90, today=TODAY)
    assert budget["approved_cost_cents"] == 120000
    assert budget["draft_cost_cents"] == 0
    assert budget["total_cost_cents"] == 120000
    kinds = budget["by_amendment_kind"]
    assert isinstance(kinds, list) and kinds[0]["amendment_kind"] == "lime"
    assert kinds[0]["total_kg"] == 18750.0
    assert kinds[0]["cost_share_percent"] == 100.0
    plans = budget["plans"]
    assert isinstance(plans, list) and plans[0]["overdue"] is False
    assert ids["plan"] == plans[0]["plan_id"]
    # A horizon ending before the target date excludes the money.
    narrow = soil_planning.amendment_budget_plan(store, horizon_days=7, today=TODAY)
    assert narrow["total_cost_cents"] == 0 and narrow["plans"] == []


def test_field_amendment_plan_names_uncovered(store: Store) -> None:
    ids = seed_trouble(store)  # approved plan carries a lime line for ph
    plan = soil_planning.field_amendment_plan(store, ids["field"], today=TODAY)
    assert plan["verdict"] == "deficient"
    suggestions = plan["suggestions"]
    assert isinstance(suggestions, list)
    by_analyte = {row["target_analyte"]: row for row in suggestions}
    assert by_analyte["ph"]["covered"] is True
    assert by_analyte["ph"]["covered_by_open_plan_codes"] == ["PLN-1"]
    assert by_analyte["potassium_mg_kg"]["covered"] is False
    assert by_analyte["potassium_mg_kg"]["amendment_kind"] == "potash_fertiliser"
    assert by_analyte["potassium_mg_kg"]["rate_kg_per_hectare"] is None
    assert plan["uncovered_suggestions"] == len(suggestions) - 1
    empty = soil_planning.field_amendment_plan(store, ids["empty"], today=TODAY)
    assert empty["suggestions"] == []
    assert "baseline sampling" in str(empty["reading"])


def test_sampling_campaign_batches_and_prices(store: Store) -> None:
    seed_trouble(store)
    campaign = soil_planning.sampling_campaign_plan(
        store, window_days=90, batch_capacity=1, today=TODAY
    )
    assert campaign["campaign_fields"] == 2
    assert campaign["bench_runs_needed"] == 2
    # One completed batch at 45000 cents prices the proxy.
    assert campaign["mean_completed_batch_fee_cents"] == 45000
    assert campaign["estimated_fee_cents"] == 90000
    denominators = campaign["denominators"]
    assert isinstance(denominators, dict)
    assert denominators["total_cores_to_pull"] == 30
    assert denominators["completed_batches_behind_fee_proxy"] == 1
    by_crop = campaign["by_crop_group"]
    assert isinstance(by_crop, list)
    assert by_crop[0]["crop_group"] == "cereals" and by_crop[0]["fields"] == 2


def test_analyte_watch_plan_ranks_directions(store: Store) -> None:
    seed_trouble(store)
    watch = soil_planning.analyte_watch_plan(store)
    rows = watch["watch_list"]
    assert isinstance(rows, list)
    keys = {(row["analyte"], row["direction"]) for row in rows}
    assert ("ph", "low") in keys and ("potassium_mg_kg", "low") in keys
    assert ("zinc_mg_kg", "low") in keys
    assert ("ec_ds_m", "high") not in keys
    ph_row = next(row for row in rows if row["analyte"] == "ph")
    assert ph_row["field_codes"] == ["FLD-1"]
    assert ph_row["fields_judged"] == 1
    assert ph_row["share_of_judged_percent"] == 100.0
    assert ph_row["suggested_amendment_kinds"] == {"lime": 1}
    assert watch["denominators"] == {
        "live_fields": 2,
        "live_fields_with_verified_panel": 1,
    }


def test_plans_are_read_only(store: Store) -> None:
    seed_trouble(store)
    before = (
        len(soil.list_fields(store, limit=10000)),
        len(soil.list_samples(store, limit=10000)),
        len(soil.list_plans(store, limit=10000)),
        len(soil.list_schedules(store, limit=10000)),
    )
    soil_planning.resampling_plan(store, today=TODAY)
    soil_planning.batch_capacity_plan(store, today=TODAY)
    soil_planning.verification_queue_plan(store, today=TODAY)
    soil_planning.amendment_budget_plan(store, today=TODAY)
    soil_planning.sampling_campaign_plan(store, today=TODAY)
    soil_planning.analyte_watch_plan(store)
    after = (
        len(soil.list_fields(store, limit=10000)),
        len(soil.list_samples(store, limit=10000)),
        len(soil.list_plans(store, limit=10000)),
        len(soil.list_schedules(store, limit=10000)),
    )
    assert before == after
    sample_id = make_sample(store, 1, code="SMP-EXTRA")
    assert sample_id > 0
    plan_id = make_plan(store, 1, code="PLN-EXTRA")
    make_line(store, plan_id, amendment_kind="compost", target_analyte="structure")
    assert soil.get_plan(store, plan_id).status == "draft"
