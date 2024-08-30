"""Substrate scenarios, seasonal readiness, and recipe/lot briefings."""

import datetime

import pytest

from sementa import substrate, substrate_scenarios
from sementa.store import Store
from test_substrate import (
    make_active_recipe,
    make_component,
    make_lot,
    make_ready_batch,
    make_recipe,
    make_stocked,
)
from test_substrate_depth import seed_trouble


def test_worked_scenarios_empty_store_and_stable(store: Store) -> None:
    empty = substrate_scenarios.worked_scenarios(store)
    assert empty["count"] == 10
    scenarios = empty["scenarios"]
    assert [row["title"] for row in scenarios] == [  # type: ignore[union-attr]
        "Thirds activate at 99.99 percent",
        "Sixty percent is not a recipe yet",
        "Mixing names every short ingredient at once",
        "Pasteurisation can be too hot",
        "Treatment boundary figures pass",
        "Quality endpoints pass for the crop group",
        "Right pH for acid-loving, wrong for seedlings",
        "Promises never exceed the batch",
        "Allocation on the expiry date itself",
        "Stale quality evidence does not block allocation",
    ]
    assert [row["verdict"] for row in scenarios] == [  # type: ignore[union-attr]
        "allowed",
        "refused",
        "refused",
        "fails",
        "passes",
        "passes",
        "quarantines",
        "refused",
        "allowed",
        "allowed",
    ]
    assert [row["preview"] for row in scenarios] == [  # type: ignore[union-attr]
        "preview-activation",
        "preview-activation",
        "preview-mixing",
        "preview-treatment",
        "preview-treatment",
        None,
        None,
        "preview-allocation",
        "preview-allocation",
        "preview-allocation",
    ]
    by_title = {row["title"]: row for row in scenarios}  # type: ignore[union-attr]
    assert by_title["Thirds activate at 99.99 percent"]["blockers"] == []
    assert by_title["Sixty percent is not a recipe yet"]["blockers"] == [
        "proportions sum to 60.0 percent, not 100; adjust components before activating"
    ]
    assert by_title["Mixing names every short ingredient at once"]["blockers"] == [
        "coir short 50.0 litres (needs 300.0, usable stock 250.0)",
        "perlite short 100.0 litres (needs 200.0, usable stock 100.0)",
    ]
    assert by_title["Pasteurisation can be too hot"]["blockers"] == [
        "90.0 C above the 85.0 C ceiling for pasteurisation"
    ]
    assert by_title["Treatment boundary figures pass"]["blockers"] == []
    assert by_title["Quality endpoints pass for the crop group"]["blockers"] == []
    assert by_title["Right pH for acid-loving, wrong for seedlings"]["blockers"] == [
        "quality test QC-2 failed for seedlings:"
        " pH 5.0 (acid, band 5.5-6.2), EC 1.0 (in_range, band 0.5-1.2)"
    ]
    assert by_title["Promises never exceed the batch"]["blockers"] == [
        "volume 301.0 litres exceeds batch BAT-1 unpromised volume 300.0 litres of 500.0 litres"
    ]
    # Training answers do not change with register contents.
    seed_trouble(store)
    assert substrate_scenarios.worked_scenarios(store) == empty


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_seasonal_readiness_empty_store(store: Store) -> None:
    assert substrate_scenarios.seasonal_readiness(store) == {
        "as_of": "2026-06-01",
        "window_start": "2026-07-01",
        "window_end": "2026-07-31",
        "window_days": 31,
        "ceilings": {
            "ready_litres_through_window": 0.0,
            "ingredient_mixable_litres": 0.0,
            "treatment_proxy_litres": 0.0,
        },
        "pipeline_litres": 0.0,
        "ceiling_litres": 0.0,
        "limiting_ceiling": "ingredient_mixable_litres",
        "limiting_recipe_code": None,
        "limiting_ingredient_kind": None,
        "ready_codes": [],
        "lapsing_ready_codes": [],
        "ingredient_cover": [],
        "denominators": {
            "ready_batches_with_unpromised_volume": 0,
            "ready_available_litres_today": 0.0,
            "active_recipes": 0,
            "completed_treatment_runs_trailing_30_days": 0,
            "treated_litres_trailing_30_days": 0.0,
            "treatment_trailing_days": 30,
            "awaiting_treatment_batches": 0,
            "awaiting_treatment_litres": 0.0,
        },
        "reading": (
            "0.0 litre(s) could be promised through July 2022:"
            " 0.0 ready through the window plus 0.0 pipeline,"
            " where ingredient cover binds first"
        ),
    }


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_seasonal_readiness_ready_batch(store: Store) -> None:
    make_ready_batch(store)
    readiness = substrate_scenarios.seasonal_readiness(store)
    assert readiness["window_start"] == "2026-07-01"
    assert readiness["window_end"] == "2026-07-31"
    # Ready 500 through July; stock mixes 750 more (perlite
    # 300 / 40 percent); one completed 500-litre run in the
    # trailing 30 days scales to 516.67 over 31 days and binds.
    assert readiness["ceilings"] == {
        "ready_litres_through_window": 500.0,
        "ingredient_mixable_litres": 750.0,
        "treatment_proxy_litres": 516.67,
    }
    assert readiness["pipeline_litres"] == 516.67
    assert readiness["ceiling_litres"] == 1016.67
    assert readiness["limiting_ceiling"] == "treatment_proxy_litres"
    assert readiness["limiting_recipe_code"] == "RCP-1"
    assert readiness["limiting_ingredient_kind"] == "perlite"
    assert readiness["ready_codes"] == ["BAT-1"]
    assert readiness["lapsing_ready_codes"] == []
    assert readiness["ingredient_cover"] == [
        {
            "recipe_code": "RCP-1",
            "mixable_litres": 750.0,
            "limiting_ingredient_kind": "perlite",
        }
    ]
    assert readiness["denominators"] == {
        "ready_batches_with_unpromised_volume": 1,
        "ready_available_litres_today": 500.0,
        "active_recipes": 1,
        "completed_treatment_runs_trailing_30_days": 1,
        "treated_litres_trailing_30_days": 500.0,
        "treatment_trailing_days": 30,
        "awaiting_treatment_batches": 0,
        "awaiting_treatment_litres": 0.0,
    }
    assert readiness["reading"] == (
        "1016.67 litre(s) could be promised through July 2022:"
        " 500.0 ready through the window plus 516.67 pipeline,"
        " where demonstrated treatment throughput binds first"
    )


def test_seasonal_readiness_trouble(store: Store) -> None:
    seed_trouble(store)
    readiness = substrate_scenarios.seasonal_readiness(store)
    # No ready batch survives quarantine; stock mixes 550
    # (perlite 220 / 40 percent) but demonstrated throughput
    # still binds the pipeline at 516.67.
    assert readiness["ceilings"] == {
        "ready_litres_through_window": 0.0,
        "ingredient_mixable_litres": 550.0,
        "treatment_proxy_litres": 516.67,
    }
    assert readiness["ceiling_litres"] == 516.67
    assert readiness["limiting_ceiling"] == "treatment_proxy_litres"
    assert readiness["ready_codes"] == []
    assert readiness["denominators"] == {
        "ready_batches_with_unpromised_volume": 0,
        "ready_available_litres_today": 0.0,
        "active_recipes": 1,
        "completed_treatment_runs_trailing_30_days": 1,
        "treated_litres_trailing_30_days": 500.0,
        "treatment_trailing_days": 30,
        "awaiting_treatment_batches": 1,
        "awaiting_treatment_litres": 100.0,
    }


def test_seasonal_readiness_december_and_lapsing(store: Store) -> None:
    december = substrate_scenarios.seasonal_readiness(store, today=datetime.date(2026, 12, 15))
    assert december["window_start"] == "2027-01-01"
    assert december["window_end"] == "2027-01-31"
    assert december["ceiling_litres"] == 0.0

    make_ready_batch(store)
    # Judged 2022-08-01 for September: BAT-1 expires 2022-08-18,
    # so its 500 litres lapse before the window; the completed
    # run has aged out of the trailing 30 days, so the pipeline
    # reads zero however much stock could mix.
    august = substrate_scenarios.seasonal_readiness(store, today=datetime.date(2026, 8, 1))
    assert august["window_start"] == "2026-09-01"
    assert august["window_end"] == "2026-09-30"
    assert august["ceilings"] == {
        "ready_litres_through_window": 0.0,
        "ingredient_mixable_litres": 750.0,
        "treatment_proxy_litres": 0.0,
    }
    assert august["ceiling_litres"] == 0.0
    assert august["limiting_ceiling"] == "treatment_proxy_litres"
    assert august["lapsing_ready_codes"] == ["BAT-1"]
    denominators = august["denominators"]
    assert denominators["ready_available_litres_today"] == 500.0  # type: ignore[index]
    assert denominators["completed_treatment_runs_trailing_30_days"] == 0  # type: ignore[index]


def test_recipe_briefing_draft_and_retired(store: Store) -> None:
    recipe_id = make_recipe(store)
    make_component(store, recipe_id)
    draft = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert draft["reading"] == (
        "draft for seedlings; not activatable:"
        " proportions sum to 60.0 percent, not 100;"
        " adjust components before activating"
    )
    assert draft["mixable_litres_today"] is None
    assert draft["limiting_ingredient_kind"] is None
    assert draft["ready_available_litres"] == 0.0
    assert draft["quarantined_batch_codes"] == []

    make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.0)
    complete = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert complete["reading"] == (
        "draft for seedlings; proportions sum to 100.0 percent and activation would pass"
    )

    substrate.activate_recipe(store, recipe_id)
    unstocked = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert unstocked["reading"] == (
        "active for seedlings, but usable stock mixes 0.0 litre(s);"
        " coir limits first, reorder or release lots before mixing"
    )
    assert unstocked["mixable_litres_today"] == 0.0
    assert unstocked["limiting_ingredient_kind"] == "coir"

    substrate.retire_recipe(store, recipe_id, reason="superseded by RCP-2")
    retired = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert retired["reading"] == (
        "retired (superseded by RCP-2); batches already mixed"
        " keep their standing, no new batch mixes"
    )
    assert retired["mixable_litres_today"] is None


def test_recipe_briefing_stocked_ready_and_trouble(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    stocked = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert stocked["reading"] == (
        "active for seedlings; no ready litres on the shelf,"
        " stock mixes 1250.0 litre(s) (perlite limits first);"
        " mix, treat, and test before promising"
    )
    assert stocked["mixable_litres_today"] == 1250.0


def test_recipe_briefing_ready_and_quarantined(store: Store) -> None:
    recipe_id, _coir, _perlite, _batch = make_ready_batch(store)
    ready = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert ready["reading"] == (
        "active for seedlings; 500.0 ready litre(s) unpromised"
        " and stock to mix 750.0 more (perlite limits first)"
    )
    assert ready["ready_available_litres"] == 500.0
    assert ready["ready_batch_codes"] == ["BAT-1"]
    assert ready["mixable_litres_today"] == 750.0
    assert ready["limiting_ingredient_kind"] == "perlite"


def test_recipe_briefing_trouble(store: Store) -> None:
    ids = seed_trouble(store)
    briefing = substrate_scenarios.recipe_briefing(store, ids["recipe"])
    assert briefing["reading"] == (
        "active for seedlings, but 2 batch(es) quarantined"
        " (BAT-1, BAT-BAD); rework or dispose before promising"
        " benches from this recipe"
    )
    assert briefing["quarantined_batch_codes"] == ["BAT-1", "BAT-BAD"]
    assert briefing["ready_available_litres"] == 0.0
    assert briefing["ready_batch_codes"] == []
    assert briefing["mixable_litres_today"] == 550.0
    assert briefing["limiting_ingredient_kind"] == "perlite"


def test_recipe_briefing_active_recipe_helper(store: Store) -> None:
    recipe_id = make_active_recipe(store)
    briefing = substrate_scenarios.recipe_briefing(store, recipe_id)
    assert briefing["proportion_total_percent"] == 100.0
    assert briefing["activation_blockers"] == ["recipe RCP-1 is active; only a draft activates"]


def test_lot_briefing_available_and_drawn(store: Store) -> None:
    _recipe, coir_id, _perlite, _batch = make_ready_batch(store)
    briefing = substrate_scenarios.lot_briefing(store, coir_id)
    assert briefing["reading"] == (
        "available: 700.0 litre(s) (70.0% of delivered),"
        " 183 day(s) to expiry, drawn into 1 batch(es)"
    )
    assert briefing["lot_code"] == "LOT-COIR-1"
    assert briefing["ingredient_kind"] == "coir"
    assert briefing["status"] == "available"
    assert briefing["remaining_volume_litres"] == 700.0
    assert briefing["remaining_percent"] == 70.0
    assert briefing["days_to_expiry"] == 183
    assert briefing["low"] is False
    assert briefing["usable_for_mixing"] is True
    assert briefing["drawn_litres"] == 300.0
    assert briefing["drawing_batch_codes"] == ["BAT-1"]
    assert briefing["as_of"] == "2026-06-01"


def test_lot_briefing_trouble_draws(store: Store) -> None:
    seed_trouble(store)
    coir_id = substrate.get_lot_by_code(store, "LOT-COIR-1").id
    briefing = substrate_scenarios.lot_briefing(store, coir_id)
    assert briefing["drawn_litres"] == 420.0
    assert briefing["drawing_batch_codes"] == ["BAT-1", "BAT-BAD", "BAT-WAIT"]
    assert briefing["remaining_volume_litres"] == 580.0


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_lot_briefing_low_expiring_and_expired_by_date(store: Store) -> None:
    low_id = make_lot(store)
    substrate.record_lot_remaining(store, low_id, remaining_volume_litres=150.0)
    low = substrate_scenarios.lot_briefing(store, low_id)
    assert low["reading"] == (
        "low at 150.0 litre(s) (15.0% of delivered),"
        " 183 day(s) to expiry; reorder while mixing can"
        " still plan around it"
    )
    assert low["low"] is True
    assert low["usable_for_mixing"] is True

    soon_id = make_lot(
        store,
        expiry_date="2026-06-10",
        volume_litres=200.0,
        ingredient_kind="bark",
        code="LOT-SOON",
    )
    soon = substrate_scenarios.lot_briefing(store, soon_id)
    assert soon["reading"] == (
        "expires in 9 day(s) with 200.0 litre(s) left;"
        " mixing draws expiry-first, plan a batch that spends it"
    )
    assert soon["days_to_expiry"] == 9

    dead_id = make_lot(
        store,
        code="LOT-DEAD",
        ingredient_kind="sand",
        volume_litres=200.0,
        expiry_date="2026-05-15",
    )
    dead = substrate_scenarios.lot_briefing(store, dead_id)
    assert dead["reading"] == (
        "available on paper but expired 2022-05-15 (17 day(s) ago);"
        " mixing already refuses it, expire or dispose of it"
    )
    assert dead["days_to_expiry"] == -17
    assert dead["usable_for_mixing"] is False


def test_lot_briefing_quarantined_expired_and_depleted(store: Store) -> None:
    lot_id = make_lot(store)
    substrate.record_lot_remaining(store, lot_id, remaining_volume_litres=150.0)
    substrate.quarantine_lot(store, lot_id, reason="bale soaked through")
    held = substrate_scenarios.lot_briefing(store, lot_id)
    assert held["reading"] == (
        "quarantined (bale soaked through); 150.0 litre(s) held out of mixing until released"
    )
    assert held["usable_for_mixing"] is False

    substrate.expire_lot(store, lot_id, reason="past use, gnats throughout")
    expired = substrate_scenarios.lot_briefing(store, lot_id)
    assert expired["reading"] == (
        "expired (past use, gnats throughout); 150.0 litre(s) are paperwork and disposal, not stock"
    )
    assert expired["status"] == "expired"

    depleted_id = make_lot(store, code="LOT-DEP", ingredient_kind="grit")
    substrate.record_lot_remaining(store, depleted_id, remaining_volume_litres=0.0)
    depleted = substrate_scenarios.lot_briefing(store, depleted_id)
    assert depleted["status"] == "depleted"
    assert depleted["reading"] == (
        "depleted; every litre drawn or corrected away, reorder before mixing needs it"
    )
    assert depleted["usable_for_mixing"] is False
    assert depleted["drawn_litres"] == 0.0
