"""Substrate export registers, summary counts, and CSV rendering."""

from sementa import substrate, substrate_export
from sementa.store import Store
from test_substrate import (
    make_allocation,
    make_lot,
    make_ready_batch,
    make_test,
    make_treatment,
)
from test_substrate_depth import seed_trouble


def test_empty_store_registers_summary_and_csv_headers(store: Store) -> None:
    assert substrate_export.recipe_register(store) == []
    assert substrate_export.lot_register(store) == []
    assert substrate_export.batch_register(store) == []
    assert substrate_export.allocation_register(store) == []
    assert substrate_export.treatment_register(store) == []
    assert substrate_export.quality_register(store) == []
    assert substrate_export.export_summary(store) == {
        "recipes": 0,
        "recipes_by_status": {"draft": 0, "active": 0, "retired": 0},
        "lots": 0,
        "lots_by_status": {
            "available": 0,
            "quarantined": 0,
            "depleted": 0,
            "expired": 0,
            "retired": 0,
        },
        "lot_remaining_litres": 0.0,
        "batches": 0,
        "batches_by_status": {
            "mixed": 0,
            "treated": 0,
            "ready": 0,
            "quarantined": 0,
            "expired": 0,
            "disposed": 0,
        },
        "batch_volume_litres": 0.0,
        "batch_available_litres": 0.0,
        "allocations": 0,
        "allocations_by_status": {"allocated": 0, "used": 0, "returned": 0, "cancelled": 0},
        "allocation_holding_litres": 0.0,
        "treatments": 0,
        "treatments_by_status": {"planned": 0, "completed": 0, "failed": 0, "cancelled": 0},
        "quality_tests": 0,
        "quality_tests_passed": 0,
        "quality_tests_failed": 0,
    }
    # Headers render even with no rows, so imports can template.
    assert substrate_export.recipes_csv(store) == (
        "recipe_id,recipe_code,name,crop_group,status,status_reason,live,"
        "shelf_life_days,component_count,components,proportion_total_percent,"
        "ph_min,ph_max,ec_min,ec_max,batch_count,batch_volume_litres\n"
    )
    assert substrate_export.lots_csv(store).count("\n") == 1
    assert substrate_export.batches_csv(store).startswith("batch_id,batch_code,recipe_code,")
    assert substrate_export.allocations_csv(store).count("\n") == 1
    assert substrate_export.treatments_csv(store).count("\n") == 1
    assert substrate_export.quality_csv(store).count("\n") == 1


def test_recipe_and_lot_registers_exact(store: Store) -> None:
    seed_trouble(store)  # draws 420 coir / 280 perlite across three batches
    assert substrate_export.recipe_register(store) == [
        {
            "recipe_id": 1,
            "recipe_code": "RCP-1",
            "name": "Seedling coir perlite",
            "crop_group": "seedlings",
            "status": "active",
            "status_reason": "",
            "live": True,
            "shelf_life_days": 90,
            "component_count": 2,
            "components": "coir:60.0;perlite:40.0",
            "proportion_total_percent": 100.0,
            "ph_min": 5.5,
            "ph_max": 6.2,
            "ec_min": 0.5,
            "ec_max": 1.2,
            "batch_count": 3,
            "batch_volume_litres": 700.0,
        }
    ]
    assert substrate_export.lot_register(store) == [
        {
            "lot_id": 1,
            "lot_code": "LOT-COIR-1",
            "ingredient_kind": "coir",
            "supplier": "CoirCo",
            "status": "available",
            "status_reason": "",
            "initial_volume_litres": 1000.0,
            "remaining_volume_litres": 580.0,
            "drawn_litres": 420.0,
            "remaining_percent": 58.0,
            "low": False,
            "draw_count": 3,
            "received_date": "2026-05-01",
            "expiry_date": "2026-12-01",
            "storage_kind": "dry_store",
            "storage_location": "Bay 2",
        },
        {
            "lot_id": 2,
            "lot_code": "LOT-PER-1",
            "ingredient_kind": "perlite",
            "supplier": "CoirCo",
            "status": "available",
            "status_reason": "",
            "initial_volume_litres": 500.0,
            "remaining_volume_litres": 220.0,
            "drawn_litres": 280.0,
            "remaining_percent": 44.0,
            "storage_location": "Bay 2",
            "storage_kind": "dry_store",
            "expiry_date": "2026-12-01",
            "received_date": "2026-05-01",
            "draw_count": 3,
            "low": False,
        },
    ]


def test_batch_register_exact(store: Store) -> None:
    seed_trouble(store)
    rows = substrate_export.batch_register(store)
    assert rows[0] == {
        "batch_id": 1,
        "batch_code": "BAT-1",
        "recipe_code": "RCP-1",
        "crop_group": "seedlings",
        "status": "quarantined",
        "status_reason": "mould found in store",
        "live": True,
        "volume_litres": 500.0,
        "allocated_litres": 200.0,
        "available_litres": 300.0,
        "allocated_percent": 40.0,
        "mixed_date": "2026-05-20",
        "expiry_date": "2026-08-18",
        "shelf_life_days": 90,
        "storage_kind": "dry_store",
        "storage_location": "Bay 4",
        "ingredient_draws": "coir:LOT-COIR-1:300.0;perlite:LOT-PER-1:200.0",
        "treatment_count": 1,
        "quality_test_count": 1,
        "allocation_count": 1,
        "latest_test_code": "QC-1",
        "latest_test_passed": True,
    }
    assert rows[1]["batch_code"] == "BAT-BAD"
    assert rows[1]["status_reason"] == (
        "treatment TRT-BAD failed: 55.0 C below the 70.0 C minimum for pasteurisation"
    )
    assert rows[1]["allocated_litres"] == 0.0 and rows[1]["available_litres"] == 100.0
    assert rows[1]["ingredient_draws"] == "coir:LOT-COIR-1:60.0;perlite:LOT-PER-1:40.0"
    assert rows[1]["latest_test_code"] == "" and rows[1]["latest_test_passed"] == ""
    assert rows[2]["batch_code"] == "BAT-WAIT" and rows[2]["status"] == "mixed"
    assert rows[2]["treatment_count"] == 0 and rows[2]["available_litres"] == 100.0


def test_allocation_treatment_quality_registers_exact(store: Store) -> None:
    seed_trouble(store)
    assert substrate_export.allocation_register(store) == [
        {
            "allocation_id": 1,
            "allocation_code": "ALC-1",
            "batch_code": "BAT-1",
            "recipe_code": "RCP-1",
            "crop_group": "seedlings",
            "batch_status": "quarantined",
            "destination_kind": "bench",
            "destination_code": "BENCH-3",
            "volume_litres": 200.0,
            "share_of_batch_percent": 40.0,
            "allocated_date": "2026-05-23",
            "closed_date": "",
            "status": "allocated",
            "holding": True,
            "closed_reason": "",
        }
    ]
    treatments = substrate_export.treatment_register(store)
    assert treatments[0] == {
        "treatment_id": 1,
        "treatment_code": "TRT-1",
        "batch_code": "BAT-1",
        "method": "pasteurisation",
        "status": "completed",
        "open": False,
        "planned_date": "2026-05-21",
        "completed_date": "2026-06-01",
        "temperature_c": 75.0,
        "duration_minutes": 45,
        "min_temperature_c": 70.0,
        "max_temperature_c": 85.0,
        "min_duration_minutes": 30,
        "meets_threshold": True,
        "shortfall": "",
        "operator": "sam",
        "closed_reason": "",
    }
    assert treatments[1]["treatment_code"] == "TRT-BAD"
    assert treatments[1]["status"] == "failed" and treatments[1]["meets_threshold"] is False
    assert treatments[1]["shortfall"] == "55.0 C below the 70.0 C minimum for pasteurisation"
    assert treatments[1]["closed_reason"] == treatments[1]["shortfall"]
    assert substrate_export.quality_register(store) == [
        {
            "quality_test_id": 1,
            "quality_test_code": "QC-1",
            "batch_code": "BAT-1",
            "recipe_code": "RCP-1",
            "crop_group": "seedlings",
            "test_date": "2026-05-22",
            "ph": 6.0,
            "ph_min": 5.5,
            "ph_max": 6.2,
            "ph_flag": "in_range",
            "ec_ms_cm": 1.0,
            "ec_min": 0.5,
            "ec_max": 1.2,
            "ec_flag": "in_range",
            "passed": True,
            "tester": "sam",
        }
    ]


def test_export_summary_exact(store: Store) -> None:
    seed_trouble(store)
    assert substrate_export.export_summary(store) == {
        "recipes": 1,
        "recipes_by_status": {"draft": 0, "active": 1, "retired": 0},
        "lots": 2,
        "lots_by_status": {
            "available": 2,
            "quarantined": 0,
            "depleted": 0,
            "expired": 0,
            "retired": 0,
        },
        "lot_remaining_litres": 800.0,
        "batches": 3,
        "batches_by_status": {
            "mixed": 1,
            "treated": 0,
            "ready": 0,
            "quarantined": 2,
            "expired": 0,
            "disposed": 0,
        },
        "batch_volume_litres": 700.0,
        "batch_available_litres": 500.0,
        "allocations": 1,
        "allocations_by_status": {"allocated": 1, "used": 0, "returned": 0, "cancelled": 0},
        "allocation_holding_litres": 200.0,
        "treatments": 2,
        "treatments_by_status": {"planned": 0, "completed": 1, "failed": 1, "cancelled": 0},
        "quality_tests": 1,
        "quality_tests_passed": 1,
        "quality_tests_failed": 0,
    }


def test_csv_rendering_exact_and_no_none_cells(store: Store) -> None:
    seed_trouble(store)
    assert substrate_export.lots_csv(store) == (
        "lot_id,lot_code,ingredient_kind,supplier,status,status_reason,"
        "initial_volume_litres,remaining_volume_litres,drawn_litres,"
        "remaining_percent,low,draw_count,received_date,expiry_date,"
        "storage_kind,storage_location\n"
        "1,LOT-COIR-1,coir,CoirCo,available,,1000.0,580.0,420.0,58.0,False,3,"
        "2026-05-01,2026-12-01,dry_store,Bay 2\n"
        "2,LOT-PER-1,perlite,CoirCo,available,,500.0,220.0,280.0,44.0,False,3,"
        "2026-05-01,2026-12-01,dry_store,Bay 2\n"
    )
    assert substrate_export.quality_csv(store).splitlines()[1] == (
        "1,QC-1,BAT-1,RCP-1,seedlings,2026-05-22,6.0,5.5,6.2,in_range,"
        "1.0,0.5,1.2,in_range,True,sam"
    )
    registers = (
        (substrate_export.recipe_register(store), substrate_export.recipes_csv(store)),
        (substrate_export.batch_register(store), substrate_export.batches_csv(store)),
        (substrate_export.allocation_register(store), substrate_export.allocations_csv(store)),
        (substrate_export.treatment_register(store), substrate_export.treatments_csv(store)),
    )
    for rows, rendered in registers:
        assert rendered.splitlines()[0] == ",".join(rows[0])  # header is the row shape
        assert len(rendered.splitlines()) == len(rows) + 1
        assert "None" not in rendered


def test_blanks_flags_and_released_allocation(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = make_ready_batch(store)
    make_treatment(store, batch_id, code="TRT-PLAN", method="steam_sterilisation")
    allocation_id = make_allocation(store, batch_id, code="ALC-RET", volume_litres=50.0)
    substrate.return_allocation(store, allocation_id, reason="bench moved")
    make_test(store, batch_id, code="QC-BAD", ph=7.0, ec_ms_cm=2.0)  # quarantines
    low_id = make_lot(store, code="LOT-LOW", volume_litres=200.0)
    substrate.record_lot_remaining(store, low_id, remaining_volume_litres=30.0)
    planned = substrate_export.treatment_register(store)[-1]
    assert planned["treatment_code"] == "TRT-PLAN" and planned["open"] is True
    assert planned["completed_date"] == "" and planned["temperature_c"] == ""
    assert planned["duration_minutes"] == "" and planned["meets_threshold"] == ""
    assert planned["max_temperature_c"] == ""  # steam has no ceiling
    assert planned["min_temperature_c"] == 100.0 and planned["min_duration_minutes"] == 30
    failed = substrate_export.quality_register(store)[-1]
    assert failed["ph_flag"] == "alkaline" and failed["ec_flag"] == "salty"
    assert failed["passed"] is False
    assert (failed["ph_min"], failed["ph_max"]) == (5.5, 6.2)  # band snapshot kept
    low = [row for row in substrate_export.lot_register(store) if row["lot_code"] == "LOT-LOW"]
    assert low[0]["remaining_percent"] == 15.0 and low[0]["low"] is True
    released = substrate_export.allocation_register(store)[0]
    assert released["status"] == "returned" and released["holding"] is False
    assert released["closed_date"] == "2026-06-01"
    assert released["closed_reason"] == "bench moved"
    assert released["share_of_batch_percent"] == 10.0
    batch = substrate_export.batch_register(store)[0]
    assert batch["allocated_litres"] == 0.0 and batch["available_litres"] == 500.0
    assert batch["latest_test_code"] == "QC-BAD" and batch["latest_test_passed"] is False
