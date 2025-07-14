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
    with pytest.raises(RuleRefusedError, match="sum to 60.0 percent"):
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


def test_lot_release_refuses_expired_by_date(store: Store) -> None:
    lot_id = make_lot(store, expiry_date="2026-05-15")
    substrate.quarantine_lot(store, lot_id, reason="held for inspection")
    with pytest.raises(RuleRefusedError, match="expired 2022-05-15"):
        substrate.release_lot(store, lot_id)


def test_lot_remaining_correction_depletes_and_revives(store: Store) -> None:
    lot_id = make_lot(store, volume_litres=200.0)
    counted = substrate.record_lot_remaining(
        store, lot_id, remaining_volume_litres=30.0, notes="torn bale"
    )
    assert counted.remaining_percent == 15.0 and counted.low
    assert "stock count: torn bale" in counted.notes
    with pytest.raises(ValidationError, match="remaining_volume_litres"):
        substrate.record_lot_remaining(store, lot_id, remaining_volume_litres=201.0)
    depleted = substrate.record_lot_remaining(store, lot_id, remaining_volume_litres=0.0)
    assert depleted.status == "depleted" and depleted.status_reason == ""
    revived = substrate.record_lot_remaining(store, lot_id, remaining_volume_litres=25.0)
    assert revived.status == "available" and revived.remaining_volume_litres == 25.0


def test_mix_deducts_stock_and_records_draws(store: Store) -> None:
    recipe_id, coir_id, perlite_id = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    batch = substrate.get_batch_by_code(store, "BAT-1")
    assert batch.id == batch_id and batch.status == "mixed" and batch.live
    assert batch.expiry_date == datetime.date(2026, 8, 18)  # mixed + 90 days
    assert batch.shelf_life_days == 90
    assert substrate.get_lot(store, coir_id).remaining_volume_litres == 700.0
    assert substrate.get_lot(store, perlite_id).remaining_volume_litres == 300.0
    draws = substrate.batch_ingredients(store, batch_id)
    assert [(row.ingredient_kind, row.volume_litres) for row in draws] == [
        ("coir", 300.0),
        ("perlite", 200.0),
    ]
    assert substrate.batches_by_status(store, recipe_id)["mixed"] == 1


def test_mix_draws_expiry_first_and_depletes(store: Store) -> None:
    recipe_id = make_active_recipe(store)
    old_id = make_lot(store, code="LOT-OLD", volume_litres=300.0, expiry_date="2026-07-01")
    new_id = make_lot(store, code="LOT-NEW", volume_litres=1000.0)
    make_lot(store, code="LOT-PER-1", ingredient_kind="perlite", volume_litres=500.0)
    batch_id = make_batch(store, recipe_id)
    old = substrate.get_lot(store, old_id)
    assert old.remaining_volume_litres == 0.0 and old.status == "depleted"
    assert substrate.get_lot(store, new_id).remaining_volume_litres == 1000.0
    coir_draws = [
        row for row in substrate.batch_ingredients(store, batch_id) if row.ingredient_kind == "coir"
    ]
    assert [row.ingredient_lot_id for row in coir_draws] == [old_id]


def test_mix_refuses_shortfall_and_deducts_nothing(store: Store) -> None:
    recipe_id = make_active_recipe(store)
    coir_id = make_lot(store, volume_litres=100.0)
    with pytest.raises(RuleRefusedError, match="coir short 200.0"):
        make_batch(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="perlite short 200.0"):
        make_batch(store, recipe_id)
    assert substrate.get_lot(store, coir_id).remaining_volume_litres == 100.0
    assert substrate.list_batches(store) == []


def test_mix_ignores_quarantined_and_expired_lots(store: Store) -> None:
    recipe_id, coir_id, _perlite_id = make_stocked(store)
    substrate.quarantine_lot(store, coir_id, reason="soaked")
    with pytest.raises(RuleRefusedError, match="coir short 300.0"):
        make_batch(store, recipe_id)
    substrate.release_lot(store, coir_id)
    expired_id = make_lot(
        store,
        code="LOT-EXP",
        ingredient_kind="perlite",
        volume_litres=500.0,
        expiry_date="2026-05-01",
    )
    assert substrate.get_lot(store, expired_id).status == "available"
    # Expired-by-date perlite adds nothing usable; stock still covers.
    make_batch(store, recipe_id)
    assert substrate.get_lot(store, expired_id).remaining_volume_litres == 500.0


def test_mix_requires_active_recipe(store: Store) -> None:
    recipe_id = make_recipe(store)
    with pytest.raises(RuleRefusedError, match="only an active recipe"):
        make_batch(store, recipe_id)


def test_treatment_pass_moves_batch_to_treated(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    done = substrate.complete_treatment(store, run_id, temperature_c=70.0, duration_minutes=30)
    assert done.status == "completed" and done.meets_threshold is True
    assert done.completed_date == TODAY and done.closed_reason == ""
    batch = substrate.get_batch(store, batch_id)
    assert batch.status == "treated" and batch.status_reason == ""
    with pytest.raises(RuleRefusedError, match="only a planned run"):
        substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)


def test_treatment_below_threshold_fails_and_quarantines(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    failed = substrate.complete_treatment(store, run_id, temperature_c=62.0, duration_minutes=20)
    assert failed.status == "failed" and failed.meets_threshold is False
    assert "below the 70.0 C minimum" in failed.closed_reason
    assert "below the 30 minute" in failed.closed_reason
    batch = substrate.get_batch(store, batch_id)
    assert batch.status == "quarantined"
    assert "TRT-1 failed" in batch.status_reason


def test_treatment_above_pasteurisation_ceiling_fails(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    failed = substrate.complete_treatment(store, run_id, temperature_c=92.0, duration_minutes=60)
    assert failed.status == "failed"
    assert "above the 85.0 C ceiling" in failed.closed_reason
    assert substrate.get_batch(store, batch_id).status == "quarantined"


def test_treatment_equipment_failure_does_not_quarantine(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    failed = substrate.fail_treatment(store, run_id, reason="steam valve stuck")
    assert failed.status == "failed" and failed.completed_date == TODAY
    assert substrate.get_batch(store, batch_id).status == "mixed"
    second = make_treatment(store, batch_id, code="TRT-2")
    cancelled = substrate.cancel_treatment(store, second, reason="rig booked out")
    assert cancelled.status == "cancelled" and cancelled.completed_date is None


def test_quality_pass_readies_and_snapshots_band(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    batch = substrate.get_batch(store, batch_id)
    assert batch.status == "ready" and batch.status_reason == ""
    test = substrate.get_quality_test_by_code(store, "QC-1")
    assert test.passed and test.ph_flag == "in_range" and test.ec_flag == "in_range"
    # Seedling band snapshotted onto the test.
    assert (test.ph_min, test.ph_max, test.ec_min, test.ec_max) == (5.5, 6.2, 0.5, 1.2)


def test_quality_endpoints_pass(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    test_id = make_test(store, batch_id, ph=5.5, ec_ms_cm=1.2)
    assert substrate.get_quality_test(store, test_id).passed
    assert substrate.get_batch(store, batch_id).status == "ready"


def test_quality_fail_quarantines_with_flags(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    test_id = make_test(store, batch_id, ph=7.1, ec_ms_cm=2.4)
    test = substrate.get_quality_test(store, test_id)
    assert not test.passed and test.ph_flag == "alkaline" and test.ec_flag == "salty"
    batch = substrate.get_batch(store, batch_id)
    assert batch.status == "quarantined" and "QC-1 failed" in batch.status_reason
    with pytest.raises(RuleRefusedError, match="only a treated or ready"):
        make_test(store, batch_id, code="QC-2")


def test_quality_requires_treated_batch_and_judges_named_crop(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="only a treated or ready"):
        make_test(store, batch_id)
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    # EC 2.4 fails seedlings but passes salt-tolerant judgement.
    test_id = make_test(store, batch_id, ec_ms_cm=2.4, crop_group="salt_tolerant", ph=6.5)
    test = substrate.get_quality_test(store, test_id)
    assert test.passed and test.crop_group == "salt_tolerant"
    assert substrate.get_batch(store, batch_id).status == "ready"


def test_rework_cycle_returns_batch_to_ready(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=60.0, duration_minutes=45)
    assert substrate.get_batch(store, batch_id).status == "quarantined"
    reworked = substrate.rework_batch(store, batch_id, reason="blended, retreating")
    assert reworked.status == "mixed" and reworked.status_reason == ""
    assert "reworked: blended" in reworked.notes
    second = make_treatment(store, batch_id, code="TRT-2")
    substrate.complete_treatment(store, second, temperature_c=75.0, duration_minutes=45)
    make_test(store, batch_id)
    assert substrate.get_batch(store, batch_id).status == "ready"


def test_allocation_never_exceeds_batch_volume(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    first = make_allocation(store, batch_id)
    assert substrate.get_allocation(store, first).holding
    assert substrate.batch_available_litres(store, batch_id) == 300.0
    with pytest.raises(RuleRefusedError, match="exceeds batch BAT-1"):
        make_allocation(store, batch_id, code="ALC-2", volume_litres=301.0)
    second = make_allocation(store, batch_id, code="ALC-2", volume_litres=300.0)
    assert substrate.batch_available_litres(store, batch_id) == 0.0
    returned = substrate.return_allocation(store, second, reason="bench plan changed")
    assert returned.status == "returned" and not returned.holding
    assert returned.closed_reason == "bench plan changed"
    assert substrate.batch_available_litres(store, batch_id) == 300.0
    assert substrate.allocations_by_status(store, batch_id) == {
        "allocated": 1,
        "used": 0,
        "returned": 1,
        "cancelled": 0,
    }


def test_allocation_requires_ready_unexpired_batch(store: Store) -> None:
    recipe_id, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="only a ready batch"):
        make_allocation(store, batch_id)
    run_id = make_treatment(store, batch_id)
    substrate.complete_treatment(store, run_id, temperature_c=75.0, duration_minutes=45)
    make_test(store, batch_id)
    with pytest.raises(RuleRefusedError, match="expired 2022-08-18"):
        make_allocation(
            store,
            batch_id,
            allocated_date="2026-08-19",
            today=datetime.date(2026, 8, 19),
        )


def test_allocation_use_rechecks_batch(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    allocation_id = make_allocation(store, batch_id)
    used = substrate.mark_allocation_used(store, allocation_id)
    assert used.status == "used" and used.closed_date == TODAY and used.holding
    assert substrate.batch_available_litres(store, batch_id) == 300.0
    second = make_allocation(store, batch_id, code="ALC-2", volume_litres=100.0)
    substrate.quarantine_batch(store, batch_id, reason="mould found in store")
    with pytest.raises(RuleRefusedError, match="not used until"):
        substrate.mark_allocation_used(store, second)
    cancelled = substrate.cancel_allocation(store, second, reason="batch quarantined")
    assert cancelled.status == "cancelled"
    assert substrate.batch_available_litres(store, batch_id) == 300.0


def test_batch_expire_and_dispose_gates(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    with pytest.raises(RuleRefusedError, match="not yet"):
        substrate.expire_batch(store, batch_id, reason="old")
    allocation_id = make_allocation(store, batch_id)
    with pytest.raises(RuleRefusedError, match="still holds 1 allocated"):
        substrate.dispose_batch(store, batch_id, reason="mould")
    substrate.return_allocation(store, allocation_id, reason="not needed")
    expired = substrate.expire_batch(
        store, batch_id, reason="shelf life over", today=datetime.date(2026, 8, 19)
    )
    assert expired.status == "expired" and expired.status_reason == "shelf life over"
    disposed = substrate.dispose_batch(store, batch_id, reason="composted")
    assert disposed.status == "disposed" and not disposed.live
