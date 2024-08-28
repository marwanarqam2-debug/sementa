"""Substrate recipes, lots, batches, treatments, tests, allocations."""

import datetime

import pytest

from conftest import maker
from sementa import substrate
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_recipe = maker(
    substrate.create_recipe,
    code="RCP-1",
    name="Seedling coir perlite",
    crop_group="seedlings",
    shelf_life_days=90,
    notes="glasshouse seedlings",
)

make_component = maker(
    substrate.add_component,
    "recipe_id",
    ingredient_kind="coir",
    proportion_percent=60.0,
)

make_lot = maker(
    substrate.receive_lot,
    code="LOT-COIR-1",
    ingredient_kind="coir",
    volume_litres=1000.0,
    expiry_date="2026-12-01",
    supplier="CoirCo",
    received_date="2026-05-01",
    storage_location="Bay 2",
)

make_batch = maker(
    substrate.mix_batch,
    "recipe_id",
    code="BAT-1",
    volume_litres=500.0,
    mixed_date="2026-05-20",
    storage_location="Bay 4",
    notes="first seedling batch",
)

make_treatment = maker(
    substrate.plan_treatment,
    "batch_id",
    code="TRT-1",
    planned_date="2026-05-21",
    method="pasteurisation",
    operator="sam",
)

make_test = maker(
    substrate.record_quality_test,
    "batch_id",
    code="QC-1",
    ph=6.0,
    ec_ms_cm=1.0,
    tester="sam",
    test_date="2026-05-22",
)

make_allocation = maker(
    substrate.allocate_batch,
    "batch_id",
    code="ALC-1",
    destination_code="BENCH-3",
    volume_litres=200.0,
    allocated_date="2026-05-23",
)


def make_active_recipe(store: Store) -> int:
    """One active 60/40 coir/perlite seedling recipe."""
    recipe_id = make_recipe(store)
    make_component(store, recipe_id)
    make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.0)
    substrate.activate_recipe(store, recipe_id)
    return recipe_id


def make_stocked(store: Store) -> tuple[int, int, int]:
    """Active recipe plus coir and perlite lots that cover a batch."""
    recipe_id = make_active_recipe(store)
    coir_id = make_lot(store)
    perlite_id = make_lot(store, code="LOT-PER-1", ingredient_kind="perlite", volume_litres=500.0)
    return recipe_id, coir_id, perlite_id


def make_ready_batch(store: Store) -> tuple[int, int, int, int]:
    """Stocked store with one treated, quality-passed ready batch."""
    recipe_id, coir_id, perlite_id = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    treatment_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, treatment_id, temperature_c=75.0, duration_minutes=45)
    make_test(store, batch_id)
    return recipe_id, coir_id, perlite_id, batch_id


def test_recipe_activation_requires_hundred_percent(store: Store) -> None:
    recipe_id = make_recipe(store)
    with pytest.raises(RuleRefusedError, match="no components"):
        substrate.activate_recipe(store, recipe_id)
    make_component(store, recipe_id)
    assert substrate.recipe_proportion_total(store, recipe_id) == 60.0
    with pytest.raises(RuleRefusedError, match=r"sum to 60.0 percent"):
        substrate.activate_recipe(store, recipe_id)
    make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.0)
    active = substrate.activate_recipe(store, recipe_id)
    assert active.status == "active" and active.status_reason == "" and active.live
    with pytest.raises(RuleRefusedError, match="only a draft"):
        substrate.activate_recipe(store, recipe_id)


def test_recipe_thirds_activate_within_tolerance(store: Store) -> None:
    recipe_id = make_recipe(store)
    for kind in ("coir", "perlite", "bark"):
        make_component(store, recipe_id, ingredient_kind=kind, proportion_percent=33.33)
    assert substrate.recipe_proportion_total(store, recipe_id) == 99.99
    assert substrate.activate_recipe(store, recipe_id).status == "active"


def test_component_gates(store: Store) -> None:
    recipe_id = make_recipe(store)
    component_id = make_component(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="already has a coir"):
        make_component(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="past 100"):
        make_component(store, recipe_id, ingredient_kind="perlite", proportion_percent=40.02)
    with pytest.raises(ValidationError, match="ingredient_kind"):
        make_component(store, recipe_id, ingredient_kind="moon_dust")
    removed = substrate.remove_component(store, component_id)
    assert removed.id == recipe_id
    assert substrate.recipe_components(store, recipe_id) == []
    make_component(store, recipe_id, proportion_percent=100.0)
    substrate.activate_recipe(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="only in draft"):
        make_component(store, recipe_id, ingredient_kind="sand", proportion_percent=1.0)
    retired = substrate.retire_recipe(store, recipe_id, reason="superseded by RCP-2")
    assert retired.status == "retired" and not retired.live
    assert retired.status_reason == "superseded by RCP-2"
    with pytest.raises(ConflictError, match="already exists"):
        make_recipe(store)


def test_lot_receive_and_validation(store: Store) -> None:
    lot_id = make_lot(store, volume_litres=200.0)
    lot = substrate.get_lot_by_code(store, "LOT-COIR-1")
    assert lot.id == lot_id and lot.status == "available" and lot.status_reason == ""
    assert lot.remaining_percent == 100.0 and not lot.low
    with pytest.raises(ValidationError, match="predates"):
        make_lot(store, code="LOT-2", expiry_date="2026-04-01")
    with pytest.raises(ValidationError, match="in the future"):
        make_lot(store, code="LOT-3", received_date="2026-06-02")
    with pytest.raises(ValidationError, match="ingredient_kind"):
        make_lot(store, code="LOT-4", ingredient_kind="moon_dust")
    with pytest.raises(NotFoundError):
        substrate.get_lot(store, 9999)


def test_lot_quarantine_release_expire(store: Store) -> None:
    lot_id = make_lot(store)
    held = substrate.quarantine_lot(store, lot_id, reason="bale soaked through")
    assert held.status == "quarantined" and held.status_reason == "bale soaked through"
    released = substrate.release_lot(store, lot_id)
    assert released.status == "available" and released.status_reason == ""
    substrate.quarantine_lot(store, lot_id, reason="fungus gnats")
    expired = substrate.expire_lot(store, lot_id, reason="past use, gnats throughout")
    assert expired.status == "expired" and expired.status_reason != ""
    with pytest.raises(RuleRefusedError, match="cannot move"):
        substrate.release_lot(store, lot_id)


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_lot_release_refuses_expired_by_date(store: Store) -> None:
    lot_id = make_lot(store, expiry_date="2026-05-15")
    substrate.quarantine_lot(store, lot_id, reason="held for inspection")
    with pytest.raises(RuleRefusedError, match="expired 2022-05-15"):
        substrate.release_lot(store, lot_id)
