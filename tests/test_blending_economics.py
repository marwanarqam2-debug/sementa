"""Blending economics: unit costs, exposure, failure, expiry, rework."""

import datetime

import pytest

from sementa import blending, blending_economics
from sementa.blending_economics import ReworkTariff
from sementa.errors import ValidationError
from sementa.store import Store
from test_blending import (
    TODAY,
    add_verified_samples,
    make_active_recipe,
    make_blended_run,
    make_lots,
    make_recipe,
    make_release,
    make_released_run,
    make_run,
)


def test_empty_register_ledgers_are_empty(store: Store) -> None:
    assert blending_economics.recipe_unit_costs(store) == {}
    assert blending_economics.component_lot_exposure(store) == {}
    assert blending_economics.run_cost_ledger(store) == {}
    assert blending_economics.price_shock_curves(store) == {}
    assert blending_economics.open_draw_exposure(store) == {}
    assert blending_economics.homogeneity_failure_cost(store) == {}
    assert blending_economics.release_expiry_value_at_risk(store, today=TODAY) == {}
    assert blending_economics.quarantine_rework_cost(store, today=TODAY) == {}
    assert blending_economics.rejected_write_off_cost(store) == {}
    summary = blending_economics.blend_economics_summary(store, today=TODAY)
    assert summary["recipes"] == 0 and summary["sunk_cents"] == 0
    assert summary["gate_breach_rate_percent"] is None
    assert summary["standing_decisions"] == {"release": 0, "quarantine": 0, "reject": 0}
    assert summary["released_cents_per_kg"] is None


def test_recipe_unit_costs_rank_components(store: Store) -> None:
    make_active_recipe(store)
    line = blending_economics.recipe_unit_costs(store)["RCP-1"]
    # 60% at 400c plus 40% at 300c is 360c of ingredient per kg.
    assert line["ingredient_cents_per_kg"] == 360.0 and line["run_fee_cents_per_kg"] == 150.0
    assert line["sample_fee_cents_per_kg"] == 75.0 and line["all_in_cents_per_kg"] == 585.0
    assert line["target_batch_ingredient_cents"] == 36000
    assert line["target_batch_all_in_cents"] == 58500
    assert line["cheapest_component_cents_per_kg"] == 300
    assert line["priciest_component_cents_per_kg"] == 400 and (
        line["unpriced_proportion_percent"] == 0.0 and line["cost_concentration"] == 0.5556
    )
    lines = line["component_lines"]
    assert (
        isinstance(lines, list)
        and lines[0]["component_role"] == "primary"
        and (
            lines[0]["contribution_cents_per_kg"] == 240.0
            and lines[0]["cost_share_percent"] == 66.7
        )
    )
    assert lines[1]["contribution_cents_per_kg"] == 120.0


def test_recipe_unit_costs_name_unpriced_proportion(store: Store) -> None:
    lot_ids = make_lots(store)
    recipe_id = make_recipe(store, code="RCP-2", target_batch_kg=0.0)
    blending.add_component(
        store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=50.0
    )
    blending.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[1],
        proportion_percent=50.0,
        component_role="secondary",
        unit_cost_cents_per_kg=200,
    )
    line = blending_economics.recipe_unit_costs(store)["RCP-2"]
    assert line["ingredient_cents_per_kg"] == 100.0 and line["unpriced_proportion_percent"] == 50.0
    assert line["cheapest_component_cents_per_kg"] == 200
    # No target batch: fees have no kilogram to amortise over.
    assert line["all_in_cents_per_kg"] is None and line["run_fee_cents_per_kg"] is None


def test_component_lot_exposure_after_blended_run(store: Store) -> None:
    make_blended_run(store)
    ledger = blending_economics.component_lot_exposure(store)
    assert list(ledger) == ["LOT-A", "LOT-B"]  # ranked by draw spend
    primary = ledger["LOT-A"]
    assert (
        primary["recipes"] == ["RCP-1"]
        and primary["recipe_count"] == 1
        and (primary["recorded_draw_kg"] == 60.0 and primary["recorded_draw_cents"] == 24000)
    )
    assert primary["realised_cents_per_kg"] == 400.0 and primary["draw_spend_share_percent"] == 66.7
    assert primary["price_spread_cents_per_kg"] == 0
    assert ledger["LOT-B"]["recorded_draw_cents"] == 12000
    assert ledger["LOT-B"]["planned_open_cents"] == 0


def test_run_cost_ledger_released_run(store: Store) -> None:
    make_released_run(store)
    line = blending_economics.run_cost_ledger(store)["RUN-1"]
    assert line["recorded_draw_cents"] == 36000 and line["planned_current_draw_cents"] == 36000
    assert line["draw_variance_cents"] == 0 and line["run_fee_cents"] == 15000
    assert line["samples_recorded"] == 3 and line["sample_fee_cents"] == 7500
    assert line["sunk_cents"] == 58500 and (
        line["loss_kg"] == 2.0
        and line["loss_value_cents"] == 720
        and (line["carrying_value_cents"] == 57330 and line["sunk_cents_per_output_kg"] == 596.94)
    )
    assert line["sunk_cents_per_drawn_kg"] == 585.0 and line["draw_cents_per_drawn_kg"] == 360.0
    assert line["fee_share_of_sunk_percent"] == 38.5


def test_price_shock_curves_uniform_and_single_lot(store: Store) -> None:
    make_active_recipe(store)
    line = blending_economics.price_shock_curves(store)["RCP-1"]
    curve = line["uniform_curve"]
    assert isinstance(curve, tuple) and (-20.0, 28800, -7200) in curve
    assert (10.0, 39600, 3600) in curve and (50.0, 54000, 18000) in curve
    moves = line["single_lot_moves"]
    assert isinstance(moves, list)
    # Steepest stated shock is +50%; the primary lot carries it.
    assert moves[0]["component_role"] == "primary" and moves[0]["batch_delta_cents"] == 12000
    assert moves[0]["cents_per_kg_delta"] == 120.0 and line["worst_single_lot_delta_cents"] == 12000
    custom = blending_economics.price_shock_curves(store, shocks=[5.0])["RCP-1"]
    assert custom["uniform_curve"] == ((5.0, 37800, 1800),)
    with pytest.raises(ValidationError, match="at least one"):
        blending_economics.price_shock_curves(store, shocks=[])
    with pytest.raises(ValidationError):
        blending_economics.price_shock_curves(store, shocks=[-101.0])


def test_open_draw_exposure_locks_as_draws_record(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id)
    planned = blending_economics.open_draw_exposure(store)["RUN-1"]
    assert planned["exposed_planned_kg"] == 100.0 and planned["exposed_planned_cents"] == 36000
    assert planned["exposed_share_percent"] == 100.0 and planned["ten_percent_rise_cents"] == 3600
    blending.start_run(store, run_id, started_date="2026-05-21")
    draw = blending.current_draws(store, blending.get_run(store, run_id))[0]
    blending.record_draw(store, draw.id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-21")
    partly = blending_economics.open_draw_exposure(store)["RUN-1"]
    assert partly["locked_recorded_cents"] == 24000 and partly["exposed_planned_cents"] == 12000
    assert partly["exposed_share_percent"] == 33.3


def test_homogeneity_failure_cost_cv_breach(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    line = blending_economics.homogeneity_failure_cost(store)["RUN-1"]
    assert line["failed_samples"] == 0 and line["cv_percent"] == 8.33
    assert line["gate_breached"] is True and line["sunk_cents_at_risk"] == 58500
    assert line["output_kg_at_risk"] == 98.0
    next_round = line["next_round"]
    assert isinstance(next_round, dict) and next_round["redraw_cents"] == 36000
    assert (
        next_round["resample_cents"] == 7500
        and next_round["labour_cents"] == 12000
        and (
            line["rework_cents"] == 70500
            and line["failure_total_cents"] == 129000
            and (
                line["empirical_breach_rate_percent"] == 100.0
                and line["expected_rework_cents"] == 70500
            )
        )
    )


def test_homogeneity_failure_cost_failed_sample_and_pass(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(80.0, 60.0, 60.0))
    line = blending_economics.homogeneity_failure_cost(store)["RUN-1"]
    assert line["failed_samples"] == 1 and line["failed_share_percent"] == 33.3
    assert line["failed_sample_fee_cents"] == 2500 and line["gate_breached"] is True


def test_homogeneity_passing_gate_costs_no_rework(store: Store) -> None:
    make_released_run(store)
    line = blending_economics.homogeneity_failure_cost(store)["RUN-1"]
    assert line["gate_breached"] is False
    assert line["rework_cents"] == 0 and line["failure_total_cents"] == 0
    assert line["expected_rework_cents"] == 0


def test_release_expiry_value_at_risk(store: Store) -> None:
    make_released_run(store)
    line = blending_economics.release_expiry_value_at_risk(store, today=TODAY)["RUN-1"]
    assert line["release_code"] == "REL-1" and line["expiry_date"] == "2026-11-21"
    assert (
        line["days_to_expiry"] == 173
        and line["expiry_band"] == "beyond_90_days"
        and (
            line["carrying_value_cents"] == 57330
            and line["value_at_risk_cents"] == 2230
            and (
                line["value_per_remaining_day_cents"] == 331.39
                and line["renewal_sample_cents"] == 7500
            )
        )
    )
    assert line["renewal_share_of_value_percent"] == 13.1
    expired = blending_economics.release_expiry_value_at_risk(
        store, today=datetime.date(2026, 12, 1)
    )["RUN-1"]
    assert expired["expiry_band"] == "expired" and expired["days_to_expiry"] == -10
    assert expired["value_at_risk_cents"] == 57330
    assert expired["value_per_remaining_day_cents"] is None
    with pytest.raises(ValidationError, match="horizon_days"):
        blending_economics.release_expiry_value_at_risk(store, horizon_days=0)


def test_quarantine_rework_cost_prices_both_paths(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    make_release(store, run_id, decision="quarantine", rationale="variance over ceiling")
    line = blending_economics.quarantine_rework_cost(store, today=TODAY)["RUN-1"]
    assert (
        line["quarantine_decision_code"] == "REL-1"
        and line["sunk_cents"] == 58500
        and (
            line["held_days"] == 10
            and line["holding_cents"] == 2940
            and (
                line["reblend_incremental_cents"] == 81440
                and line["recovered_value_cents"] == 57330
            )
        )
    )
    assert line["net_reblend_cents"] == 82610 and line["disposal_cents"] == 4410
    assert line["net_write_off_cents"] == 62910 and line["cheaper_path"] == "write_off"
    assert line["saving_cents"] == 19700 and line["break_even_output_kg"] == 139.21


def test_quarantine_rework_custom_tariff_can_flip_path(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    blending.quarantine_run(store, run_id, reason="variance over ceiling")
    free = ReworkTariff(
        reblend_labour_cents=0,
        disposal_cents_per_kg=900,
        holding_cents_per_kg_day=0,
        quarantine_inspection_cents=0,
    )
    line = blending_economics.quarantine_rework_cost(store, free, today=TODAY)["RUN-1"]
    assert line["reblend_incremental_cents"] == 58500 and line["disposal_cents"] == 88200
    assert line["cheaper_path"] == "reblend"
    with pytest.raises(ValidationError, match="must be a non-negative"):
        blending_economics.quarantine_rework_cost(
            store, ReworkTariff(disposal_cents_per_kg=-1), today=TODAY
        )


def test_rejected_and_cancelled_write_offs(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id)
    make_release(store, run_id, decision="reject", rationale="identity doubted")
    line = blending_economics.rejected_write_off_cost(store)["RUN-1"]
    assert line["ending"] == "rejected" and line["sunk_cents"] == 58500
    assert line["kilograms_written_off"] == 98.0 and line["disposal_cents"] == 4410
    assert line["write_off_total_cents"] == 62910


def test_cancelled_run_write_off_is_fee_only(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id)
    blending.cancel_run(store, run_id, reason="order withdrawn")
    line = blending_economics.rejected_write_off_cost(store)["RUN-1"]
    assert (
        line["ending"] == "cancelled"
        and line["sunk_cents"] == 15000
        and (line["kilograms_written_off"] == 0.0 and line["write_off_total_cents"] == 15000)
    )


def test_summary_joins_ledgers_for_released_run(store: Store) -> None:
    make_released_run(store)
    assert blending_economics.open_draw_exposure(store) == {}
    summary = blending_economics.blend_economics_summary(store, today=TODAY)
    assert summary["recipes"] == 1 and summary["runs"] == 1
    assert summary["recorded_draw_cents"] == 36000 and summary["run_fee_cents"] == 15000
    assert summary["sample_fee_cents"] == 7500 and summary["sunk_cents"] == 58500
    assert summary["standing_decisions"] == {"release": 1, "quarantine": 0, "reject": 0} and (
        summary["released_output_kg"] == 98.0 and summary["released_cents_per_kg"] == 596.94
    )
    assert summary["released_carrying_value_cents"] == 57330
    assert summary["expiry_value_at_risk_cents"] == 2230
    assert summary["gate_judged_runs"] == 1 and summary["gate_breached_runs"] == 0
    by_status = summary["by_run_status"]
    assert isinstance(by_status, dict) and by_status["released"]["sunk_cents"] == 58500
    assert by_status["quarantined"]["runs"] == 0
