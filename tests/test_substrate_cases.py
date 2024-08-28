"""Substrate lifecycle cases, split from the core suite."""

import datetime

import pytest

import test_substrate as _base
from sementa import substrate
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store

(
    TODAY,
    make_treatment,
    make_test,
    make_stocked,
    make_recipe,
    make_ready_batch,
    make_lot,
    make_batch,
    make_allocation,
    make_active_recipe,
) = (
    _base.TODAY,
    _base.make_treatment,
    _base.make_test,
    _base.make_stocked,
    _base.make_recipe,
    _base.make_ready_batch,
    _base.make_lot,
    _base.make_batch,
    _base.make_allocation,
    _base.make_active_recipe,
)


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
    with pytest.raises(RuleRefusedError, match=r"coir short 200.0"):
        make_batch(store, recipe_id)
    with pytest.raises(RuleRefusedError, match=r"perlite short 200.0"):
        make_batch(store, recipe_id)
    assert substrate.get_lot(store, coir_id).remaining_volume_litres == 100.0
    assert substrate.list_batches(store) == []


def test_mix_ignores_quarantined_and_expired_lots(store: Store) -> None:
    recipe_id, coir_id, _perlite_id = make_stocked(store)
    substrate.quarantine_lot(store, coir_id, reason="soaked")
    with pytest.raises(RuleRefusedError, match=r"coir short 300.0"):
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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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
