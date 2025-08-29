"""Substrate reports, depth, guidance, and the CLI group end to end."""

import datetime

import pytest

from sementa import substrate, substrate_depth, substrate_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_substrate import (
    make_active_recipe,
    make_allocation,
    make_batch,
    make_lot,
    make_ready_batch,
    make_recipe,
    make_stocked,
    make_treatment,
)


def seed_trouble(store: Store) -> dict[str, int]:
    """One ready batch, one quarantined, one untreated, promises at risk."""
    _recipe, _coir, _perlite, ready_id = make_ready_batch(store)
    allocation_id = make_allocation(store, ready_id)
    # A second batch fails treatment and quarantines.
    recipe_id = substrate.get_batch(store, ready_id).recipe_id
    bad_id = make_batch(store, recipe_id, code="BAT-BAD", volume_litres=100.0)
    run_id = make_treatment(store, bad_id, code="TRT-BAD")
    substrate.complete_treatment(store, run_id, temperature_c=55.0, duration_minutes=45)
    # A third sits mixed, awaiting treatment.
    waiting_id = make_batch(store, recipe_id, code="BAT-WAIT", volume_litres=100.0)
    # Quarantining the ready batch strands its allocation.
    substrate.quarantine_batch(store, ready_id, reason="mould found in store")
    return {
        "ready": ready_id,
        "allocation": allocation_id,
        "bad": bad_id,
        "waiting": waiting_id,
        "recipe": recipe_id,
    }


def test_census_grid_shape_stable(store: Store) -> None:
    make_active_recipe(store)
    make_recipe(store, code="RCP-2", name="Orchid bark", crop_group="orchids")
    census = substrate_reports.substrate_census(store)
    groups = {row["crop_group"]: row for row in census["crop_groups"]}  # type: ignore[union-attr]
    assert groups["seedlings"]["active"] == 1
    assert groups["orchids"]["draft"] == 1
    assert groups["general"]["total"] == 0  # grid shape never changes
    assert census["recipes_by_status"] == {"draft": 1, "active": 1, "retired": 0}


def test_ingredient_stock_counts_usable_only(store: Store) -> None:
    recipe_id, coir_id, _perlite = make_stocked(store)
    make_batch(store, recipe_id)  # draws 300 coir, 200 perlite
    substrate.quarantine_lot(store, coir_id, reason="soaked")
    stock = {row["ingredient_kind"]: row for row in substrate_reports.ingredient_stock(store)}
    assert stock["coir"]["usable_litres"] == 0.0
    assert stock["coir"]["quarantined_litres"] == 700.0
    assert stock["perlite"]["usable_litres"] == 300.0
    assert stock["peat"]["usable_litres"] == 0.0  # every kind named
    assert stock["perlite"]["next_expiry_date"] == "2026-12-01"


def test_low_expiring_and_expired_stock_queues(store: Store) -> None:
    low_id = make_lot(store, volume_litres=1000.0)
    substrate.record_lot_remaining(store, low_id, remaining_volume_litres=150.0)
    make_lot(
        store,
        code="LOT-SOON",
        ingredient_kind="bark",
        volume_litres=200.0,
        expiry_date="2026-06-10",
    )
    make_lot(
        store,
        code="LOT-DEAD",
        ingredient_kind="sand",
        volume_litres=200.0,
        expiry_date="2026-05-01",
    )
    low = substrate_reports.low_stock_lots(store)
    assert [row["lot_code"] for row in low] == ["LOT-COIR-1"]
    assert low[0]["remaining_percent"] == 15.0
    soon = substrate_reports.expiring_lots(store)
    assert [row["lot_code"] for row in soon] == ["LOT-SOON"]
    assert soon[0]["days_to_expiry"] == 9
    dead = substrate_reports.expired_stock(store)
    assert [row["lot_code"] for row in dead] == ["LOT-DEAD"]
    with pytest.raises(ValidationError, match="within_days"):
        substrate_reports.expiring_lots(store, within_days=-1)


def test_batch_queues_by_standing(store: Store) -> None:
    ids = seed_trouble(store)
    quarantined = substrate_reports.quarantined_batches(store)
    assert [row["batch_code"] for row in quarantined] == ["BAT-1", "BAT-BAD"]
    assert "mould" in str(quarantined[0]["status_reason"])
    waiting = substrate_reports.awaiting_treatment(store)
    assert [row["batch_code"] for row in waiting] == ["BAT-WAIT"]
    assert substrate_reports.awaiting_quality(store) == []
    assert substrate_reports.ready_batches(store) == []  # ready one quarantined
    at_risk = substrate_reports.allocations_at_risk(store)
    assert [row["allocation_code"] for row in at_risk] == ["ALC-1"]
    assert at_risk[0]["batch_status"] == "quarantined"
    assert ids["ready"] != ids["bad"]


def test_ready_expiring_expired_and_stale(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    ready = substrate_reports.ready_batches(store)
    assert [row["batch_code"] for row in ready] == ["BAT-1"]
    assert ready[0]["available_litres"] == 500.0
    # Expiry 2022-08-18: inside a 90-day window, outside the 14-day one.
    assert substrate_reports.expiring_batches(store) == []
    soon = substrate_reports.expiring_batches(store, within_days=90)
    assert soon[0]["days_to_expiry"] == 78
    # Test was 2022-05-22; by July it is stale evidence.
    assert substrate_reports.stale_quality(store) == []
    stale = substrate_reports.stale_quality(store, today=datetime.date(2026, 7, 1))
    assert [row["batch_code"] for row in stale] == ["BAT-1"]
    assert stale[0]["days_since_test"] == 40
    # Past expiry by date, status still ready: named expired.
    expired = substrate_reports.expired_batches(store, today=datetime.date(2026, 8, 19))
    assert [row["batch_code"] for row in expired] == ["BAT-1"]
    assert substrate.get_batch(store, batch_id).status == "ready"


def test_summaries_and_dashboard(store: Store) -> None:
    ids = seed_trouble(store)
    summary = substrate_reports.batch_summary(store, ids["ready"])
    assert summary["available_litres"] == 300.0
    draws = summary["ingredient_draws"]
    assert {row["lot_code"] for row in draws} == {"LOT-COIR-1", "LOT-PER-1"}  # type: ignore[union-attr]
    recipe = substrate_reports.recipe_summary(store, ids["recipe"])
    assert recipe["proportion_total_percent"] == 100.0
    assert recipe["band"] == {  # type: ignore[comparison-overlap]
        "ph_min": 5.5,
        "ph_max": 6.2,
        "ec_min": 0.5,
        "ec_max": 1.2,
    }
    dashboard = substrate_reports.substrate_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "quarantined" in attention and "no longer ready" in attention
    assert "awaiting treatment" in attention


def test_dashboard_healthy_when_current(store: Store) -> None:
    make_ready_batch(store)
    dashboard = substrate_reports.substrate_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store) -> None:
    ids = seed_trouble(store)
    briefing = substrate_depth.briefing(store)
    assert "allocation" in str(briefing["reading"])  # at-risk outranks quarantine
    assert briefing["awaiting_treatment"] == 1
    bad = substrate_depth.batch_briefing(store, ids["bad"])
    assert "quarantined" in str(bad["reading"])
    waiting = substrate_depth.batch_briefing(store, ids["waiting"])
    assert "untreated" in str(waiting["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_trouble(store)
    bad = substrate_depth.batch_quality(store, ids["bad"])
    # Quarantined 30 + failed run 6; located, noted, in date.
    assert bad["score"] == 64.0
    assert bad["failed_treatments"] == 1
    waiting = substrate_depth.batch_quality(store, ids["waiting"])
    assert waiting["score"] == 85.0  # untreated 15
    portfolio = substrate_depth.portfolio_quality(store)
    assert portfolio[0]["batch_code"] == "BAT-BAD"  # worst first
    assert portfolio[0]["score"] == 64.0
    by_code = {row["batch_code"]: row for row in portfolio}
    assert by_code["BAT-1"]["score"] == 70.0  # quarantined, latest test passed
    substrate.dispose_batch(store, ids["waiting"], reason="surplus")
    codes = [row["batch_code"] for row in substrate_depth.portfolio_quality(store)]
    assert "BAT-WAIT" not in codes  # disposed leaves the roster
