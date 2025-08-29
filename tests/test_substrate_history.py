"""Substrate history traces: bale to bench, and bench back to bale."""

import datetime

import pytest

import test_substrate as _base
from sementa import substrate, substrate_history
from sementa.errors import NotFoundError, ValidationError
from sementa.store import Store

make_treatment = _base.make_treatment
make_test = _base.make_test
make_stocked = _base.make_stocked
make_recipe = _base.make_recipe
make_lot = _base.make_lot
make_batch = _base.make_batch
make_allocation = _base.make_allocation
make_active_recipe = _base.make_active_recipe

TODAY = datetime.date(2026, 6, 1)


def _rows(trace: dict[str, object], key: str) -> list[dict[str, object]]:
    """One trace list field, narrowed for exact assertions."""
    value = trace[key]
    assert isinstance(value, list)
    return value


def _destinations(trace: dict[str, object]) -> dict[str, dict[str, object]]:
    """Trace destinations keyed by destination code."""
    return {str(row["destination_code"]): row for row in _rows(trace, "destinations")}


def seed_trouble(store: Store) -> dict[str, int]:
    """Ready batch from three lots, a quarantined batch, three promises.

    BAT-1 (500 litres, 60/40 coir/perlite) draws its 300 coir litres
    expiry-first: all 200 of LOT-COIR-2 (expires 2022-09-01), then
    100 of LOT-COIR-1, plus 200 perlite. BAT-BAD (100 litres) draws
    60 more coir and 40 perlite, then fails treatment and
    quarantines. BAT-1 promises 200 litres to BENCH-3, 100 used at
    TRIAL-9, and 50 to BENCH-3 that come back.
    """
    recipe_id = make_active_recipe(store)
    coir_late = make_lot(store)  # LOT-COIR-1, CoirCo, 1000, expires 2022-12-01
    coir_early = make_lot(store, code="LOT-COIR-2", volume_litres=200.0, expiry_date="2026-09-01")
    perlite = make_lot(
        store,
        code="LOT-PER-1",
        ingredient_kind="perlite",
        volume_litres=500.0,
        supplier="PerliteCo",
    )
    ready_id = make_batch(store, recipe_id)
    treatment_id = make_treatment(store, ready_id)
    substrate.complete_treatment(
        store,
        treatment_id,
        temperature_c=75.0,
        duration_minutes=45,
        completed_date="2026-05-21",
    )
    make_test(store, ready_id)
    bench_id = make_allocation(store, ready_id)
    trial_id = make_allocation(
        store,
        ready_id,
        code="ALC-2",
        destination_kind="trial",
        destination_code="TRIAL-9",
        volume_litres=100.0,
    )
    substrate.mark_allocation_used(store, trial_id, used_date="2026-05-24")
    returned_id = make_allocation(
        store, ready_id, code="ALC-3", volume_litres=50.0, allocated_date="2026-05-24"
    )
    substrate.return_allocation(store, returned_id, reason="bench full", returned_date="2026-05-25")
    bad_id = make_batch(store, recipe_id, code="BAT-BAD", volume_litres=100.0)
    bad_run = make_treatment(store, bad_id, code="TRT-BAD")
    substrate.complete_treatment(
        store,
        bad_run,
        temperature_c=55.0,
        duration_minutes=45,
        completed_date="2026-05-21",
    )
    return {
        "recipe": recipe_id,
        "coir_late": coir_late,
        "coir_early": coir_early,
        "perlite": perlite,
        "ready": ready_id,
        "bad": bad_id,
        "bench": bench_id,
        "trial": trial_id,
        "returned": returned_id,
    }


def test_batch_trace_draws_proof_and_destinations(store: Store) -> None:
    ids = seed_trouble(store)
    trace = substrate_history.batch_trace(store, ids["ready"], today=TODAY)
    assert trace["as_of"] == "2026-06-01"
    batch = trace["batch"]
    assert batch["batch_code"] == "BAT-1"  # type: ignore[index]
    assert batch["status"] == "ready" and batch["recipe_code"] == "RCP-1"  # type: ignore[index]
    assert batch["allocated_litres"] == 300.0  # type: ignore[index]
    assert batch["available_litres"] == 200.0  # type: ignore[index]
    assert batch["expiry_date"] == "2026-08-18"  # type: ignore[index]
    assert batch["expired_by_date"] is False  # type: ignore[index]
    assert trace["proportion_total_percent"] == 100.0
    components = _rows(trace, "components")
    assert [(row["ingredient_kind"], row["proportion_percent"]) for row in components] == [
        ("coir", 60.0),
        ("perlite", 40.0),
    ]
    draws = _rows(trace, "ingredient_draws")
    assert [  # type: ignore[union-attr]
        (
            row["lot_code"],
            row["volume_litres"],
            row["supplier"],
            row["lot_expiry_date"],
            row["share_of_batch_percent"],
        )
        for row in draws
    ] == [
        ("LOT-COIR-2", 200.0, "CoirCo", "2026-09-01", 40.0),
        ("LOT-COIR-1", 100.0, "CoirCo", "2026-12-01", 20.0),
        ("LOT-PER-1", 200.0, "PerliteCo", "2026-12-01", 40.0),
    ]
    assert trace["drawn_litres"] == 500.0 and trace["drawn_share_percent"] == 100.0
    assert trace["suppliers"] == ["CoirCo", "PerliteCo"]
    assert trace["ingredient_kinds"] == ["coir", "perlite"]
    treatments = _rows(trace, "treatments")
    assert treatments[0]["status"] == "completed"  # type: ignore[index]
    assert treatments[0]["meets_threshold"] is True  # type: ignore[index]
    tests = _rows(trace, "quality_tests")
    assert tests[0]["quality_test_code"] == "QC-1"
    assert tests[0]["passed"] is True
    assert tests[0]["ph_flag"] == "in_range"
    assert tests[0]["ec_flag"] == "in_range"
    standing = batch["quality_standing"]  # type: ignore[index]
    assert standing["standing"] == "passed" and standing["latest_test_code"] == "QC-1"
    allocations = _rows(trace, "allocations")
    assert [(row["allocation_code"], row["status"]) for row in allocations] == [
        ("ALC-1", "allocated"),
        ("ALC-2", "used"),
        ("ALC-3", "returned"),
    ]
    assert trace["allocations_by_status"] == {
        "allocated": 1,
        "used": 1,
        "returned": 1,
        "cancelled": 0,
    }
    destinations = _destinations(trace)
    assert destinations["BENCH-3"] == {
        "destination_kind": "bench",
        "destination_code": "BENCH-3",
        "allocations": 2,
        "holding_litres": 200.0,
        "used_litres": 0.0,
        "returned_litres": 50.0,
        "cancelled_litres": 0.0,
        "attributable_holding_litres": 200.0,
        "attributable_used_litres": 0.0,
        "batch_codes": ["BAT-1"],
        "at_risk_allocations": 0,
    }
    assert destinations["TRIAL-9"]["used_litres"] == 100.0
    timeline = _rows(trace, "timeline")
    assert [(row["date"], row["event"], row["code"]) for row in timeline] == [
        ("2026-05-20", "mixed", "BAT-1"),
        ("2026-05-21", "treatment_planned", "TRT-1"),
        ("2026-05-21", "treatment_completed", "TRT-1"),
        ("2026-05-22", "quality_passed", "QC-1"),
        ("2026-05-23", "allocated", "ALC-1"),
        ("2026-05-23", "allocated", "ALC-2"),
        ("2026-05-24", "allocation_used", "ALC-2"),
        ("2026-05-24", "allocated", "ALC-3"),
        ("2026-05-25", "allocation_returned", "ALC-3"),
    ]


def test_lot_trace_forward_with_attributable_litres(store: Store) -> None:
    ids = seed_trouble(store)
    trace = substrate_history.lot_trace(store, ids["coir_early"], today=TODAY)
    assert trace["lot"]["code"] == "LOT-COIR-2"  # type: ignore[index]
    assert trace["lot"]["supplier"] == "CoirCo"  # type: ignore[index]
    assert trace["drawn_litres"] == 200.0
    assert trace["drawn_share_of_initial_percent"] == 100.0
    assert trace["recipe_codes"] == ["RCP-1"]
    assert [row["batch_code"] for row in trace["batches"]] == ["BAT-1"]  # type: ignore[union-attr]
    draws = _rows(trace, "draws")
    assert len(draws) == 1 and draws[0]["share_of_batch_percent"] == 40.0
    # 40 percent of BAT-1 is this lot, so 40 percent of each promise.
    draw_allocations = _rows(draws[0], "allocations")
    assert [row["attributable_litres"] for row in draw_allocations] == [
        80.0,
        40.0,
        20.0,
    ]
    destinations = _destinations(trace)
    assert destinations["BENCH-3"]["holding_litres"] == 200.0
    assert destinations["BENCH-3"]["attributable_holding_litres"] == 80.0
    assert destinations["BENCH-3"]["returned_litres"] == 50.0
    assert destinations["TRIAL-9"]["attributable_used_litres"] == 40.0


def test_lot_trace_across_two_batches(store: Store) -> None:
    ids = seed_trouble(store)
    trace = substrate_history.lot_trace(store, ids["coir_late"], today=TODAY)
    assert trace["drawn_litres"] == 160.0  # 100 into BAT-1, 60 into BAT-BAD
    assert trace["drawn_share_of_initial_percent"] == 16.0
    batches = _rows(trace, "batches")
    assert [(row["batch_code"], row["status"]) for row in batches] == [  # type: ignore[union-attr]
        ("BAT-1", "ready"),
        ("BAT-BAD", "quarantined"),
    ]
    assert batches[1]["quality_standing"]["standing"] == "untested"  # type: ignore[index]
    assert "below the 70" in batches[1]["status_reason"]  # type: ignore[index,operator]
    destinations = _destinations(trace)
    # Only BAT-1 promised anything; this lot is 20 percent of it.
    assert destinations["BENCH-3"]["attributable_holding_litres"] == 40.0
    assert destinations["TRIAL-9"]["attributable_holding_litres"] == 20.0


def test_recipe_trace_outcomes(store: Store) -> None:
    ids = seed_trouble(store)
    trace = substrate_history.recipe_trace(store, ids["recipe"], today=TODAY)
    assert trace["proportion_total_percent"] == 100.0
    assert trace["batches_by_status"] == {
        "mixed": 0,
        "treated": 0,
        "ready": 1,
        "quarantined": 1,
        "expired": 0,
        "disposed": 0,
    }
    assert trace["batch_volume_litres"] == 600.0
    assert trace["suppliers"] == ["CoirCo", "PerliteCo"]
    assert trace["outcomes"] == {
        "treatments_completed": 1,
        "treatments_failed": 1,
        "treatment_pass_rate_percent": 50.0,
        "quality_tests_total": 1,
        "quality_tests_passed": 1,
        "quality_tests_failed": 0,
        "quality_pass_rate_percent": 100.0,
        "allocated_litres": 200.0,
        "used_litres": 100.0,
        "returned_litres": 50.0,
        "cancelled_litres": 0.0,
        "holding_litres": 300.0,
    }
    batches = {row["batch_code"]: row for row in trace["batches"]}  # type: ignore[union-attr]
    assert batches["BAT-1"]["destination_codes"] == ["BENCH-3", "TRIAL-9"]
    assert batches["BAT-BAD"]["destination_codes"] == []
    assert [row["destination_code"] for row in _rows(trace, "destinations")] == [
        "BENCH-3",
        "TRIAL-9",
    ]


def test_allocation_trace_back_to_bale(store: Store) -> None:
    ids = seed_trouble(store)
    trace = substrate_history.allocation_trace(store, ids["trial"], today=TODAY)
    allocation = trace["allocation"]
    assert allocation["allocation_code"] == "ALC-2"  # type: ignore[index]
    assert allocation["destination_kind"] == "trial"  # type: ignore[index]
    assert allocation["quality_standing"] == "passed"  # type: ignore[index]
    assert allocation["latest_test_code"] == "QC-1"  # type: ignore[index]
    assert allocation["at_risk"] is False  # type: ignore[index]
    assert trace["share_of_batch_percent"] == 20.0
    assert trace["batch"]["batch_code"] == "BAT-1"  # type: ignore[index]
    assert trace["recipe"]["code"] == "RCP-1"  # type: ignore[index]
    assert trace["suppliers"] == ["CoirCo", "PerliteCo"]
    assert [row["lot_code"] for row in trace["ingredient_draws"]] == [  # type: ignore[union-attr]
        "LOT-COIR-2",
        "LOT-COIR-1",
        "LOT-PER-1",
    ]
    siblings = _rows(trace, "sibling_allocations")
    assert [row["allocation_code"] for row in siblings] == [
        "ALC-1",
        "ALC-3",
    ]


def test_supplier_trace_aggregates_lots_and_share(store: Store) -> None:
    seed_trouble(store)
    trace = substrate_history.supplier_trace(store, " CoirCo ", today=TODAY)
    assert trace["supplier"] == "CoirCo"
    assert [row["code"] for row in _rows(trace, "lots")] == ["LOT-COIR-2", "LOT-COIR-1"]
    assert trace["lots_by_status"] == {
        "available": 1,
        "quarantined": 0,
        "depleted": 1,
        "expired": 0,
        "retired": 0,
    }
    assert trace["ingredient_kinds"] == ["coir"]
    assert trace["initial_litres"] == 1200.0
    assert trace["remaining_litres"] == 840.0
    assert trace["drawn_litres"] == 360.0
    assert [row["batch_code"] for row in _rows(trace, "batches")] == [
        "BAT-1",
        "BAT-BAD",
    ]
    assert trace["recipe_codes"] == ["RCP-1"]
    destinations = _destinations(trace)
    # CoirCo supplied 300 of BAT-1's 500 litres: 60 percent of promises.
    assert destinations["BENCH-3"]["attributable_holding_litres"] == 120.0
    assert destinations["TRIAL-9"]["attributable_used_litres"] == 60.0
    perlite = substrate_history.supplier_trace(store, "PerliteCo", today=TODAY)
    assert perlite["drawn_litres"] == 240.0 and perlite["remaining_litres"] == 260.0


def test_destination_trace_standing_and_totals(store: Store) -> None:
    seed_trouble(store)
    trace = substrate_history.destination_trace(store, "BENCH-3", today=TODAY)
    assert trace["destination_kinds"] == ["bench"]
    codes = [row["allocation_code"] for row in _rows(trace, "allocations")]
    assert codes == ["ALC-1", "ALC-3"]
    assert trace["allocations_by_status"] == {
        "allocated": 1,
        "used": 0,
        "returned": 1,
        "cancelled": 0,
    }
    assert trace["litres_by_status"] == {
        "allocated": 200.0,
        "used": 0.0,
        "returned": 50.0,
        "cancelled": 0.0,
    }
    assert trace["holding_litres"] == 200.0
    assert trace["at_risk_allocations"] == 0
    assert [row["batch_code"] for row in trace["batches"]] == ["BAT-1"]  # type: ignore[union-attr]
    assert trace["recipe_codes"] == ["RCP-1"]
    assert trace["suppliers"] == ["CoirCo", "PerliteCo"]
    assert trace["first_allocated_date"] == "2026-05-23"
    assert trace["last_allocated_date"] == "2026-05-24"
    first = trace["allocations"][0]  # type: ignore[index]
    assert first["batch_status"] == "ready" and first["recipe_code"] == "RCP-1"
    assert first["quality_standing"] == "passed" and first["latest_test_passed"] is True
    # The same code under another kind is a different bench sign.
    assert (
        substrate_history.destination_trace(
            store, "BENCH-3", destination_kind="trial", today=TODAY
        )["allocations"]
        == []
    )
    with pytest.raises(ValidationError, match="destination_kind"):
        substrate_history.destination_trace(store, "BENCH-3", destination_kind="moon")


def test_at_risk_when_batch_quarantined_or_expired(store: Store) -> None:
    ids = seed_trouble(store)
    # Past BAT-1's 2022-08-18 expiry the open promise is at risk by date.
    expired = substrate_history.destination_trace(
        store, "BENCH-3", today=datetime.date(2026, 8, 19)
    )
    assert expired["at_risk_allocations"] == 1
    assert expired["batches"][0]["expired_by_date"] is True  # type: ignore[index]
    substrate.quarantine_batch(store, ids["ready"], reason="mould found in store")
    trace = substrate_history.destination_trace(store, "BENCH-3", today=TODAY)
    assert trace["at_risk_allocations"] == 1  # ALC-1 holds; ALC-3 already returned
    rows = {row["allocation_code"]: row for row in trace["allocations"]}  # type: ignore[union-attr]
    assert rows["ALC-1"]["at_risk"] is True
    assert rows["ALC-1"]["batch_status_reason"] == "mould found in store"
    assert rows["ALC-3"]["at_risk"] is False
    allocation = substrate_history.allocation_trace(store, ids["bench"], today=TODAY)
    assert allocation["allocation"]["at_risk"] is True  # type: ignore[index]


def test_unknown_ids_raise_through_getters(store: Store) -> None:
    seed_trouble(store)
    for trace in (
        substrate_history.batch_trace,
        substrate_history.lot_trace,
        substrate_history.recipe_trace,
        substrate_history.allocation_trace,
    ):
        with pytest.raises(NotFoundError):
            trace(store, 9999, today=TODAY)


def test_unknown_supplier_and_destination_trace_empty(store: Store) -> None:
    seed_trouble(store)
    supplier = substrate_history.supplier_trace(store, "NopeCo", today=TODAY)
    assert supplier["lots"] == [] and supplier["batches"] == []
    assert supplier["destinations"] == [] and supplier["ingredient_kinds"] == []
    assert supplier["initial_litres"] == 0.0 and supplier["drawn_litres"] == 0.0
    assert supplier["lots_by_status"] == {
        "available": 0,
        "quarantined": 0,
        "depleted": 0,
        "expired": 0,
        "retired": 0,
    }
    destination = substrate_history.destination_trace(store, "BENCH-99", today=TODAY)
    assert destination["allocations"] == [] and destination["batches"] == []
    assert destination["destination_kinds"] == [] and destination["suppliers"] == []
    assert destination["holding_litres"] == 0.0
    assert destination["first_allocated_date"] is None
    assert destination["last_allocated_date"] is None
    with pytest.raises(ValidationError, match="supplier must not be blank"):
        substrate_history.supplier_trace(store, "  ")
    with pytest.raises(ValidationError, match="destination_code must not be blank"):
        substrate_history.destination_trace(store, "")


def test_empty_recipe_lot_and_batch_trace_cleanly(store: Store) -> None:
    recipe_id = make_recipe(store, code="RCP-DRAFT")
    recipe = substrate_history.recipe_trace(store, recipe_id, today=TODAY)
    assert recipe["components"] == [] and recipe["batches"] == []
    assert recipe["proportion_total_percent"] == 0.0
    assert recipe["batch_volume_litres"] == 0.0 and recipe["destinations"] == []
    outcomes = recipe["outcomes"]
    assert outcomes["treatment_pass_rate_percent"] is None  # type: ignore[index]
    assert outcomes["quality_pass_rate_percent"] is None  # type: ignore[index]
    assert outcomes["holding_litres"] == 0.0  # type: ignore[index]
    lot_id = make_lot(store, code="LOT-BARK-1", ingredient_kind="bark")
    lot = substrate_history.lot_trace(store, lot_id, today=TODAY)
    assert lot["draws"] == [] and lot["batches"] == [] and lot["destinations"] == []
    assert lot["drawn_litres"] == 0.0 and lot["drawn_share_of_initial_percent"] == 0.0
    stocked_recipe, _coir, _perlite = make_stocked(store)
    batch_id = make_batch(store, stocked_recipe, code="BAT-WAIT", volume_litres=100.0)
    batch = substrate_history.batch_trace(store, batch_id, today=TODAY)
    assert batch["treatments"] == [] and batch["quality_tests"] == []
    assert batch["allocations"] == [] and batch["destinations"] == []
    standing = batch["batch"]["quality_standing"]  # type: ignore[index]
    assert standing["standing"] == "untested" and standing["latest_test_code"] is None
    assert [(row["event"], row["code"]) for row in _rows(batch, "timeline")] == [
        ("mixed", "BAT-WAIT")
    ]
