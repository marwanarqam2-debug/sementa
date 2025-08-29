"""Substrate planning: reorder, mixing, queues, promises, expiry risk."""

import datetime

import pytest

from sementa import substrate, substrate_planning
from sementa.errors import ValidationError
from sementa.store import Store
from test_substrate import (
    make_allocation,
    make_batch,
    make_component,
    make_lot,
    make_recipe,
    make_stocked,
    make_test,
    make_treatment,
)
from test_substrate_depth import seed_trouble

TODAY = datetime.date(2026, 6, 1)


def rows(plan: dict[str, object], key: str) -> list[dict[str, object]]:
    """One plan section as row dicts."""
    return plan[key]  # type: ignore[return-value]


def denominators(plan: dict[str, object]) -> dict[str, object]:
    """One plan's denominators as a dict."""
    return plan["denominators"]  # type: ignore[return-value]


def by_kind(plan: dict[str, object]) -> dict[str, dict[str, object]]:
    """Reorder rows keyed by ingredient kind."""
    return {str(row["ingredient_kind"]): row for row in rows(plan, "ingredients")}


def make_ready_shelf(store: Store) -> int:
    """Three ready batches, 900 unpromised litres, staggered expiry.

    BAT-2: 500 litres mixed 2022-05-10, expires 2022-08-08.
    BAT-1: 500 mixed 2022-05-20, expires 2022-08-18, 200 allocated.
    BAT-3: 100 mixed 2022-05-25, expires 2022-08-23.
    """
    recipe_id, _coir, _perlite = make_stocked(store)
    shelf = (
        ("BAT-2", 500.0, "2026-05-10", "TRT-2", "2026-05-11", "QC-2", "2026-05-12"),
        ("BAT-1", 500.0, "2026-05-20", "TRT-1", "2026-05-21", "QC-1", "2026-05-22"),
        ("BAT-3", 100.0, "2026-05-25", "TRT-3", "2026-05-26", "QC-3", "2026-05-27"),
    )
    for code, volume, mixed, trt, planned, qc, tested in shelf:
        batch_id = make_batch(store, recipe_id, code=code, volume_litres=volume, mixed_date=mixed)
        run_id = make_treatment(store, batch_id, code=trt, planned_date=planned)
        substrate.complete_treatment(
            store, run_id, temperature_c=75.0, duration_minutes=45, completed_date=planned
        )
        make_test(store, batch_id, code=qc, test_date=tested)
        if code == "BAT-1":
            make_allocation(store, batch_id)
    return recipe_id


def test_reorder_plan_cover_and_order(store: Store) -> None:
    seed_trouble(store)  # draws 420 coir / 280 perlite on 2022-05-20
    plan = substrate_planning.reorder_plan(
        store, lookback_days=30, target_cover_days=60, today=TODAY
    )
    assert plan["window_start"] == "2026-05-03" and plan["window_end"] == "2026-06-01"
    ingredients = rows(plan, "ingredients")
    assert len(ingredients) == 9  # every kind named
    # Thinnest cover first: perlite 220 usable at 280/30 a day.
    assert [row["ingredient_kind"] for row in ingredients[:3]] == ["perlite", "coir", "bark"]
    perlite = by_kind(plan)["perlite"]
    assert perlite["usable_litres"] == 220.0 and perlite["usable_lots"] == 1
    assert perlite["drawn_recent_litres"] == 280.0
    assert perlite["batches_drawing_recent"] == 3
    assert perlite["daily_draw_litres"] == 9.3333
    assert perlite["days_of_cover"] == 23.57
    assert perlite["target_stock_litres"] == 560.0
    assert perlite["order_litres"] == 340.0 and perlite["reorder_needed"] is True
    assert perlite["projected_runout_date"] == "2026-06-24"
    assert perlite["next_expiry_date"] == "2026-12-01"
    coir = by_kind(plan)["coir"]
    assert coir["usable_litres"] == 580.0 and coir["daily_draw_litres"] == 14.0
    assert coir["days_of_cover"] == 41.43 and coir["order_litres"] == 260.0
    assert coir["projected_runout_date"] == "2026-07-12"
    peat = by_kind(plan)["peat"]  # never drawn: no rate, no invented order
    assert peat["days_of_cover"] is None and peat["order_litres"] == 0.0
    assert peat["projected_runout_date"] is None
    assert denominators(plan) == {
        "ingredient_kinds": 9,
        "draws_in_window": 6,
        "batches_drawing_in_window": 3,
        "total_usable_litres": 800.0,
        "total_drawn_recent_litres": 700.0,
        "total_order_litres": 600.0,
        "kinds_needing_reorder": 2,
    }
    # A 10-day window starting 2022-05-23 misses the 2022-05-20 mixes.
    quiet = substrate_planning.reorder_plan(store, lookback_days=10, today=TODAY)
    assert denominators(quiet)["draws_in_window"] == 0
    assert by_kind(quiet)["coir"]["days_of_cover"] is None
    assert denominators(quiet)["total_order_litres"] == 0.0
    with pytest.raises(ValidationError, match="lookback_days"):
        substrate_planning.reorder_plan(store, lookback_days=0, today=TODAY)
    with pytest.raises(ValidationError, match="target_cover_days"):
        substrate_planning.reorder_plan(store, target_cover_days=0, today=TODAY)


def test_mixing_plan_feasible_lot_draws(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    plan = substrate_planning.mixing_plan(
        store, recipe_id, volume_litres=500.0, mixed_date="2026-06-01", today=TODAY
    )
    assert plan["feasible"] is True and plan["blockers"] == []
    assert plan["recipe_code"] == "RCP-1" and plan["crop_group"] == "seedlings"
    assert plan["batch_expiry_date"] == "2026-08-30"  # mixed plus 90 days
    assert plan["max_mixable_litres"] == 1250.0  # 500 perlite at 40 percent
    assert plan["limiting_ingredient_kind"] == "perlite"
    ingredients = {str(row["ingredient_kind"]): row for row in rows(plan, "ingredients")}
    assert ingredients["coir"]["required_litres"] == 300.0
    assert ingredients["coir"]["usable_litres"] == 1000.0
    assert ingredients["coir"]["remaining_after_mix_litres"] == 700.0
    assert ingredients["coir"]["lot_draws"] == [
        {
            "lot_id": ingredients["coir"]["lot_draws"][0]["lot_id"],  # type: ignore[index]
            "lot_code": "LOT-COIR-1",
            "expiry_date": "2026-12-01",
            "draw_litres": 300.0,
            "remaining_after_litres": 700.0,
        }
    ]
    assert ingredients["perlite"]["required_litres"] == 200.0
    assert ingredients["perlite"]["remaining_after_mix_litres"] == 300.0
    assert denominators(plan) == {
        "components": 2,
        "proportion_total_percent": 100.0,
        "total_required_litres": 500.0,
        "total_shortfall_litres": 0.0,
    }
    # Planning writes nothing: stock is untouched.
    assert substrate.get_lot_by_code(store, "LOT-COIR-1").remaining_volume_litres == 1000.0


def test_mixing_plan_shortfall_fifo_and_future_date(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    make_lot(
        store,
        code="LOT-COIR-EARLY",
        volume_litres=100.0,
        received_date="2026-05-02",
        expiry_date="2026-07-01",
    )
    plan = substrate_planning.mixing_plan(
        store, recipe_id, volume_litres=2000.0, mixed_date="2026-06-01", today=TODAY
    )
    assert plan["feasible"] is False
    assert len(plan["blockers"]) == 2  # type: ignore[arg-type]
    assert "coir short 100.0" in " ".join(plan["blockers"])  # type: ignore[arg-type]
    assert "perlite short 300.0" in " ".join(plan["blockers"])  # type: ignore[arg-type]
    ingredients = {str(row["ingredient_kind"]): row for row in rows(plan, "ingredients")}
    coir = ingredients["coir"]
    assert coir["required_litres"] == 1200.0 and coir["usable_litres"] == 1100.0
    assert coir["shortfall_litres"] == 100.0
    assert coir["remaining_after_mix_litres"] == -100.0
    draws = coir["lot_draws"]
    codes = [draw["lot_code"] for draw in draws]  # type: ignore[union-attr]
    assert codes == ["LOT-COIR-EARLY", "LOT-COIR-1"]
    drawn = [draw["draw_litres"] for draw in draws]  # type: ignore[union-attr]
    assert drawn == [100.0, 1000.0]
    left = [draw["remaining_after_litres"] for draw in draws]  # type: ignore[union-attr]
    assert left == [0.0, 0.0]
    assert ingredients["perlite"]["shortfall_litres"] == 300.0
    assert denominators(plan)["total_shortfall_litres"] == 400.0
    # Judged on the planned date: by 2022-12-02 both lots have expired.
    late = substrate_planning.mixing_plan(
        store, recipe_id, volume_litres=500.0, mixed_date="2026-12-02", today=TODAY
    )
    late_rows = {str(row["ingredient_kind"]): row for row in rows(late, "ingredients")}
    assert late_rows["coir"]["usable_litres"] == 0.0
    assert late_rows["coir"]["shortfall_litres"] == 300.0
    assert late["max_mixable_litres"] == 0.0
    with pytest.raises(ValidationError, match="volume_litres"):
        substrate_planning.mixing_plan(store, recipe_id, volume_litres=0.0, today=TODAY)
    with pytest.raises(ValidationError, match="mixed_date"):
        substrate_planning.mixing_plan(
            store, recipe_id, volume_litres=10.0, mixed_date="June", today=TODAY
        )


def test_treatment_queue_plan_order_and_overdue(store: Store) -> None:
    ids = seed_trouble(store)
    recipe_id = ids["recipe"]
    late_id = make_batch(
        store, recipe_id, code="BAT-LATE", volume_litres=100.0, mixed_date="2026-05-28"
    )
    make_treatment(store, ids["waiting"], code="TRT-WAIT", planned_date="2026-05-25")
    make_treatment(store, ids["bad"], code="TRT-BAD2", planned_date="2026-06-10")
    make_treatment(store, ids["ready"], code="TRT-AFTER", planned_date="2026-09-01")
    make_treatment(store, late_id, code="TRT-LATE", planned_date="2026-05-29")
    plan = substrate_planning.treatment_queue_plan(store, today=TODAY)
    queue = rows(plan, "queue")
    # Batch expiry first (2026-08-18 trio by planned date), then BAT-LATE.
    assert [row["treatment_code"] for row in queue] == [
        "TRT-WAIT",
        "TRT-BAD2",
        "TRT-AFTER",
        "TRT-LATE",
    ]
    assert [row["sequence"] for row in queue] == [1, 2, 3, 4]
    wait = queue[0]
    assert wait["batch_code"] == "BAT-WAIT" and wait["batch_status"] == "mixed"
    assert wait["overdue"] is True and wait["days_overdue"] == 7
    assert wait["batch_age_days"] == 12 and wait["days_to_batch_expiry"] == 78
    assert wait["planned_after_batch_expiry"] is False
    assert queue[1]["overdue"] is False and queue[1]["batch_status"] == "quarantined"
    assert queue[2]["planned_after_batch_expiry"] is True  # planned 2022-09-01
    assert queue[2]["batch_volume_litres"] == 500.0
    assert queue[3]["overdue"] is True and queue[3]["days_overdue"] == 3
    assert queue[3]["batch_age_days"] == 4 and queue[3]["batch_expiry_date"] == "2026-08-26"
    assert denominators(plan) == {
        "planned_runs": 4,
        "overdue_runs": 2,
        "due_today_runs": 0,
        "future_runs": 2,
        "distinct_batches": 4,
        "queued_batch_litres": 800.0,
        "overdue_batch_litres": 200.0,
        "runs_planned_after_batch_expiry": 1,
    }


def test_allocation_plan_split_by_expiry(store: Store) -> None:
    make_ready_shelf(store)
    plan = substrate_planning.allocation_plan(
        store,
        volume_litres=700.0,
        destination_kind="bench",
        destination_code="BENCH-9",
        allocated_date="2026-06-01",
        today=TODAY,
    )
    assert plan["feasible"] is True and plan["shortfall_litres"] == 0.0
    assert plan["proposed_litres"] == 700.0 and plan["batches_used"] == 2
    candidates = rows(plan, "candidates")
    assert [row["batch_code"] for row in candidates] == ["BAT-2", "BAT-1", "BAT-3"]
    assert [row["proposed_litres"] for row in candidates] == [500.0, 200.0, 0.0]
    assert [row["available_litres"] for row in candidates] == [500.0, 300.0, 100.0]
    assert [row["remaining_after_proposal_litres"] for row in candidates] == [0.0, 100.0, 100.0]
    assert [row["cumulative_proposed_litres"] for row in candidates] == [500.0, 700.0, 700.0]
    assert candidates[0]["days_to_expiry"] == 68
    assert candidates[1]["allocated_litres"] == 200.0
    assert denominators(plan) == {
        "ready_batches": 3,
        "candidate_batches": 3,
        "candidate_available_litres": 900.0,
        "ready_batches_expired_by_date": 0,
        "ready_batches_other_crop_group": 0,
        "ready_batches_fully_promised": 0,
    }
    short = substrate_planning.allocation_plan(store, volume_litres=1000.0, today=TODAY)
    assert short["feasible"] is False and short["proposed_litres"] == 900.0
    assert short["shortfall_litres"] == 100.0 and short["batches_used"] == 3
    orchids = substrate_planning.allocation_plan(
        store, volume_litres=700.0, crop_group="orchids", today=TODAY
    )
    assert orchids["candidates"] == [] and orchids["shortfall_litres"] == 700.0
    assert denominators(orchids)["ready_batches_other_crop_group"] == 3
    # On 2022-08-09 BAT-2 is expired by date; BAT-1 alone covers 300.
    august = substrate_planning.allocation_plan(
        store, volume_litres=300.0, allocated_date="2026-08-09", today=TODAY
    )
    assert [row["batch_code"] for row in rows(august, "candidates")] == ["BAT-1", "BAT-3"]
    assert august["feasible"] is True
    assert denominators(august)["ready_batches_expired_by_date"] == 1
    with pytest.raises(ValidationError, match="destination_kind"):
        substrate_planning.allocation_plan(
            store, volume_litres=10.0, destination_kind="moon", today=TODAY
        )
    with pytest.raises(ValidationError, match="crop_group"):
        substrate_planning.allocation_plan(
            store, volume_litres=10.0, crop_group="moon", today=TODAY
        )


def test_allocation_plan_nothing_ready(store: Store) -> None:
    seed_trouble(store)  # the ready batch was quarantined, promise stranded
    plan = substrate_planning.allocation_plan(store, volume_litres=100.0, today=TODAY)
    assert plan["candidates"] == [] and plan["feasible"] is False
    assert plan["shortfall_litres"] == 100.0
    assert denominators(plan)["ready_batches"] == 0


def test_expiry_risk_plan_given_demand(store: Store) -> None:
    make_ready_shelf(store)
    plan = substrate_planning.expiry_risk_plan(
        store,
        horizon_days=30,
        expected_demand_litres=600.0,
        today=datetime.date(2026, 7, 20),
    )
    assert plan["horizon_end"] == "2026-08-19"
    assert plan["demand_source"] == "given"
    batches = rows(plan, "batches")
    # BAT-3 expires 2022-08-23, outside the horizon; it stays off the list.
    assert [row["batch_code"] for row in batches] == ["BAT-2", "BAT-1"]
    assert [row["available_litres"] for row in batches] == [500.0, 300.0]
    assert [row["covered_by_demand_litres"] for row in batches] == [500.0, 100.0]
    assert [row["at_risk_litres"] for row in batches] == [0.0, 200.0]
    assert batches[1]["cumulative_at_risk_litres"] == 200.0
    assert batches[0]["days_to_expiry"] == 19 and batches[1]["days_to_expiry"] == 29
    denom = denominators(plan)
    assert denom["ready_available_litres"] == 900.0
    assert denom["expiring_litres"] == 800.0 and denom["expired_ready_litres"] == 0.0
    assert denom["at_risk_litres"] == 200.0
    assert denom["at_risk_percent_of_expiring_or_expired"] == 25.0
    assert denom["batches_at_risk"] == 1
    # Trailing demand is stated even when the caller's figure is used:
    # the 200-litre allocation was dated 2022-05-23, outside the window.
    assert denom["trailing_window_start"] == "2026-06-21"
    assert denom["trailing_holding_litres"] == 0.0
    assert denom["trailing_holding_allocations"] == 0


def test_expiry_risk_plan_trailing_demand_and_expired(store: Store) -> None:
    make_ready_shelf(store)
    plan = substrate_planning.expiry_risk_plan(store, horizon_days=90, today=TODAY)
    assert plan["demand_source"] == "trailing_holding_allocations"
    assert plan["expected_demand_litres"] == 200.0  # ALC-1, allocated 2022-05-23
    batches = rows(plan, "batches")
    assert [row["batch_code"] for row in batches] == ["BAT-2", "BAT-1", "BAT-3"]
    assert [row["covered_by_demand_litres"] for row in batches] == [200.0, 0.0, 0.0]
    assert [row["at_risk_litres"] for row in batches] == [300.0, 300.0, 100.0]
    denom = denominators(plan)
    assert denom["expiring_litres"] == 900.0 and denom["at_risk_litres"] == 700.0
    assert denom["trailing_window_start"] == "2026-03-04"
    assert denom["trailing_holding_allocations"] == 1
    # By 2022-08-19 BAT-2 and BAT-1 are expired by date: demand cannot
    # rescue them, so all 800 litres are at risk and BAT-3 takes the demand.
    august = substrate_planning.expiry_risk_plan(
        store,
        horizon_days=30,
        expected_demand_litres=600.0,
        today=datetime.date(2026, 8, 19),
    )
    august_rows = rows(august, "batches")
    assert [row["expired_by_date"] for row in august_rows] == [True, True, False]
    assert [row["covered_by_demand_litres"] for row in august_rows] == [0.0, 0.0, 100.0]
    assert [row["at_risk_litres"] for row in august_rows] == [500.0, 300.0, 0.0]
    august_denom = denominators(august)
    assert august_denom["ready_available_litres"] == 100.0
    assert august_denom["expiring_litres"] == 100.0
    assert august_denom["expired_ready_litres"] == 800.0
    assert august_denom["at_risk_litres"] == 800.0
    assert august_denom["at_risk_percent_of_expiring_or_expired"] == 88.9
    assert august_denom["batches_at_risk"] == 2
    with pytest.raises(ValidationError, match="horizon_days"):
        substrate_planning.expiry_risk_plan(store, horizon_days=0, today=TODAY)
    with pytest.raises(ValidationError, match="expected_demand_litres"):
        substrate_planning.expiry_risk_plan(store, expected_demand_litres=-1.0, today=TODAY)


def test_ingredient_draw_history_by_month(store: Store) -> None:
    ids = seed_trouble(store)
    make_batch(store, ids["recipe"], code="BAT-JUN", volume_litres=100.0, mixed_date="2026-06-01")
    plan = substrate_planning.ingredient_draw_history(store)
    months = rows(plan, "months")
    assert [(row["period"], row["ingredient_kind"]) for row in months] == [
        ("2026-05", "coir"),
        ("2026-05", "perlite"),
        ("2026-06", "coir"),
        ("2026-06", "perlite"),
    ]
    may_coir = months[0]
    assert may_coir["drawn_litres"] == 420.0 and may_coir["draws"] == 3
    assert may_coir["batches"] == 3 and may_coir["lots"] == 1
    assert may_coir["mean_draw_litres"] == 140.0
    assert may_coir["month_total_litres"] == 700.0
    assert may_coir["share_of_month_percent"] == 60.0
    assert months[1]["drawn_litres"] == 280.0
    assert months[1]["mean_draw_litres"] == 93.33
    assert months[1]["share_of_month_percent"] == 40.0
    assert months[2]["drawn_litres"] == 60.0 and months[2]["month_total_litres"] == 100.0
    assert denominators(plan) == {
        "draws": 8,
        "batches": 4,
        "lots": 2,
        "months": 2,
        "total_drawn_litres": 800.0,
        "first_period": "2026-05",
        "last_period": "2026-06",
    }
    # Filtered to coir, the share still divides by the whole month.
    coir = substrate_planning.ingredient_draw_history(store, ingredient_kind="coir")
    assert [row["period"] for row in rows(coir, "months")] == ["2026-05", "2026-06"]
    assert rows(coir, "months")[0]["share_of_month_percent"] == 60.0
    assert denominators(coir)["total_drawn_litres"] == 480.0
    assert denominators(coir)["draws"] == 4 and denominators(coir)["lots"] == 1
    with pytest.raises(ValidationError, match="ingredient_kind"):
        substrate_planning.ingredient_draw_history(store, ingredient_kind="moon_dust")


def test_recipe_capacity_plan(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    bark_id = make_recipe(store, code="RCP-2", name="Orchid bark", crop_group="orchids")
    make_component(store, bark_id, ingredient_kind="bark", proportion_percent=100.0)
    substrate.activate_recipe(store, bark_id)
    make_lot(store, code="LOT-BARK-1", ingredient_kind="bark", volume_litres=300.0)
    make_recipe(store, code="RCP-3", name="Draft mix")  # drafts leave the plan
    plan = substrate_planning.recipe_capacity_plan(store, batch_volume_litres=500.0, today=TODAY)
    recipes = rows(plan, "recipes")
    assert [row["recipe_code"] for row in recipes] == ["RCP-1", "RCP-2"]
    assert recipes[0]["recipe_id"] == recipe_id
    assert recipes[0]["max_mixable_litres"] == 1250.0
    assert recipes[0]["limiting_ingredient_kind"] == "perlite"
    assert recipes[0]["full_batches"] == 2
    assert recipes[0]["leftover_mixable_litres"] == 250.0
    assert recipes[0]["ready_batches"] == 0
    assert recipes[0]["ready_available_litres"] == 0.0
    assert recipes[1]["max_mixable_litres"] == 300.0
    assert recipes[1]["limiting_ingredient_kind"] == "bark"
    assert recipes[1]["full_batches"] == 0
    assert recipes[1]["leftover_mixable_litres"] == 300.0
    denom = denominators(plan)
    assert denom["active_recipes"] == 2
    usable = denom["usable_litres_by_kind"]
    assert usable["coir"] == 1000.0 and usable["perlite"] == 500.0  # type: ignore[index]
    assert usable["bark"] == 300.0 and usable["peat"] == 0.0  # type: ignore[index]
    with pytest.raises(ValidationError, match="batch_volume_litres"):
        substrate_planning.recipe_capacity_plan(store, batch_volume_litres=0.0, today=TODAY)


def test_recipe_capacity_after_trouble_and_shelf(store: Store) -> None:
    seed_trouble(store)  # usable 580 coir / 220 perlite, ready batch quarantined
    plan = substrate_planning.recipe_capacity_plan(store, today=TODAY)
    recipe = rows(plan, "recipes")[0]
    assert recipe["max_mixable_litres"] == 550.0  # 220 perlite at 40 percent
    assert recipe["full_batches"] == 1 and recipe["leftover_mixable_litres"] == 50.0
    assert recipe["ready_available_litres"] == 0.0


def test_recipe_capacity_ready_shelf(store: Store) -> None:
    make_ready_shelf(store)  # usable 340 coir / 60 perlite, 900 ready litres
    plan = substrate_planning.recipe_capacity_plan(store, today=TODAY)
    recipe = rows(plan, "recipes")[0]
    assert recipe["max_mixable_litres"] == 150.0
    assert recipe["limiting_ingredient_kind"] == "perlite"
    assert recipe["full_batches"] == 0 and recipe["leftover_mixable_litres"] == 150.0
    assert recipe["ready_batches"] == 3 and recipe["ready_available_litres"] == 900.0
    assert denominators(plan)["ready_available_litres"] == 900.0


def test_empty_register_plans(store: Store) -> None:
    reorder = substrate_planning.reorder_plan(store, today=TODAY)
    assert len(rows(reorder, "ingredients")) == 9
    assert all(row["usable_litres"] == 0.0 for row in rows(reorder, "ingredients"))
    assert all(row["days_of_cover"] is None for row in rows(reorder, "ingredients"))
    assert denominators(reorder)["total_order_litres"] == 0.0
    queue = substrate_planning.treatment_queue_plan(store, today=TODAY)
    assert queue["queue"] == []
    assert denominators(queue)["planned_runs"] == 0
    assert denominators(queue)["queued_batch_litres"] == 0.0
    allocation = substrate_planning.allocation_plan(store, volume_litres=100.0, today=TODAY)
    assert allocation["candidates"] == [] and allocation["shortfall_litres"] == 100.0
    risk = substrate_planning.expiry_risk_plan(store, today=TODAY)
    assert risk["batches"] == [] and risk["expected_demand_litres"] == 0.0
    assert denominators(risk)["at_risk_litres"] == 0.0
    assert denominators(risk)["at_risk_percent_of_expiring_or_expired"] is None
    history = substrate_planning.ingredient_draw_history(store)
    assert history["months"] == []
    assert denominators(history)["months"] == 0
    assert denominators(history)["first_period"] is None
    assert denominators(history)["last_period"] is None
    capacity = substrate_planning.recipe_capacity_plan(store, today=TODAY)
    assert capacity["recipes"] == []
    assert denominators(capacity)["active_recipes"] == 0
    # A draft recipe with no components plans to blockers, not an error.
    draft_id = make_recipe(store)
    mixing = substrate_planning.mixing_plan(store, draft_id, volume_litres=100.0, today=TODAY)
    assert mixing["feasible"] is False and mixing["ingredients"] == []
    assert mixing["max_mixable_litres"] is None
    assert mixing["limiting_ingredient_kind"] is None
    assert "only an active recipe mixes" in " ".join(mixing["blockers"])  # type: ignore[arg-type]


def test_treatment_queue_due_today(store: Store) -> None:
    ids = seed_trouble(store)
    make_treatment(store, ids["waiting"], code="TRT-TODAY", planned_date="2026-06-01")
    plan = substrate_planning.treatment_queue_plan(store, today=TODAY)
    queue = rows(plan, "queue")
    assert len(queue) == 1
    assert queue[0]["due_today"] is True and queue[0]["overdue"] is False
    assert queue[0]["days_overdue"] == 0
    assert denominators(plan)["due_today_runs"] == 1
    assert denominators(plan)["future_runs"] == 0
