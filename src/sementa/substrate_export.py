"""Substrate exports: flat registers a spreadsheet can audit.

Reports queue what demands action today; exports state the whole
register, every recipe, lot, batch, allocation, treatment, and
quality test as one flat row each, for funder returns, bench
planning, and tracing a failed bench back to the bale it grew in.
Each register carries its derived figures beside the stored ones --
a lot's remaining percent and low flag, a batch's allocated and
available litres, a treatment's threshold window and shortfall, a
quality test's snapshotted band and flags -- so the spreadsheet
reader never has to recompute the judgement the register made.

Export discipline:

- Rows are flat and total: no nested payloads, dates in ISO form,
  blanks where a figure does not exist yet (an unmeasured run, an
  unclosed allocation), never the word None in a cell.
- Nothing is judged against today. An export taken twice from the
  same register is byte-identical; expiry queues live in reports.
- Retired, expired, and disposed history stays in the register.
  Filtering to live stock is the reader's pivot, not a deletion.
- Codes travel with every child row (batch, recipe, lot), so a
  merged printout stays attributable without joining tables.
- CSV renders through guidance.render_csv, headers even when a
  register is empty, so partners can template against the shape.
"""

from sementa import declarations, guidance, substrate, validation
from sementa.store import Store

_RECIPE_COLUMNS = (
    "recipe_id",
    "recipe_code",
    "name",
    "crop_group",
    "status",
    "status_reason",
    "live",
    "shelf_life_days",
    "component_count",
    "components",
    "proportion_total_percent",
    "ph_min",
    "ph_max",
    "ec_min",
    "ec_max",
    "batch_count",
    "batch_volume_litres",
)
_LOT_COLUMNS = (
    "lot_id",
    "lot_code",
    "ingredient_kind",
    "supplier",
    "status",
    "status_reason",
    "initial_volume_litres",
    "remaining_volume_litres",
    "drawn_litres",
    "remaining_percent",
    "low",
    "draw_count",
    "received_date",
    "expiry_date",
    "storage_kind",
    "storage_location",
)
_BATCH_COLUMNS = (
    "batch_id",
    "batch_code",
    "recipe_code",
    "crop_group",
    "status",
    "status_reason",
    "live",
    "volume_litres",
    "allocated_litres",
    "available_litres",
    "allocated_percent",
    "mixed_date",
    "expiry_date",
    "shelf_life_days",
    "storage_kind",
    "storage_location",
    "ingredient_draws",
    "treatment_count",
    "quality_test_count",
    "allocation_count",
    "latest_test_code",
    "latest_test_passed",
)
_ALLOCATION_COLUMNS = (
    "allocation_id",
    "allocation_code",
    "batch_code",
    "recipe_code",
    "crop_group",
    "batch_status",
    "destination_kind",
    "destination_code",
    "volume_litres",
    "share_of_batch_percent",
    "allocated_date",
    "closed_date",
    "status",
    "holding",
    "closed_reason",
)
_TREATMENT_COLUMNS = (
    "treatment_id",
    "treatment_code",
    "batch_code",
    "method",
    "status",
    "open",
    "planned_date",
    "completed_date",
    "temperature_c",
    "duration_minutes",
    "min_temperature_c",
    "max_temperature_c",
    "min_duration_minutes",
    "meets_threshold",
    "shortfall",
    "operator",
    "closed_reason",
)
_QUALITY_COLUMNS = (
    "quality_test_id",
    "quality_test_code",
    "batch_code",
    "recipe_code",
    "crop_group",
    "test_date",
    "ph",
    "ph_min",
    "ph_max",
    "ph_flag",
    "ec_ms_cm",
    "ec_min",
    "ec_max",
    "ec_flag",
    "passed",
    "tester",
)


def _recipes(store: Store) -> dict[int, substrate.SubstrateRecipe]:
    """Every recipe by id, for child rows naming their parent."""
    return {row.id: row for row in substrate.list_recipes(store, limit=10000)}


def _batches(store: Store) -> dict[int, substrate.SubstrateBatch]:
    """Every batch by id, for child rows naming their parent."""
    return {row.id: row for row in substrate.list_batches(store, limit=10000)}


def recipe_register(store: Store) -> list[dict[str, object]]:
    """Every recipe with its mix, crop band, and batches mixed."""
    rows: list[dict[str, object]] = []
    for recipe in substrate.list_recipes(store, limit=10000):
        components = substrate.recipe_components(store, recipe.id)
        batches = substrate.recipe_batches(store, recipe.id)
        ph_min, ph_max, ec_min, ec_max = declarations.SUBSTRATE_CROP_BANDS[recipe.crop_group]
        rows.append(
            {
                "recipe_id": recipe.id,
                "recipe_code": recipe.code,
                "name": recipe.name,
                "crop_group": recipe.crop_group,
                "status": recipe.status,
                "status_reason": recipe.status_reason,
                "live": recipe.live,
                "shelf_life_days": recipe.shelf_life_days,
                "component_count": len(components),
                "components": ";".join(
                    f"{row.ingredient_kind}:{row.proportion_percent}" for row in components
                ),
                "proportion_total_percent": substrate.recipe_proportion_total(store, recipe.id),
                "ph_min": ph_min,
                "ph_max": ph_max,
                "ec_min": ec_min,
                "ec_max": ec_max,
                "batch_count": len(batches),
                "batch_volume_litres": round(sum(row.volume_litres for row in batches), 2),
            }
        )
    return rows


def lot_register(store: Store) -> list[dict[str, object]]:
    """Every ingredient lot, remainder and low flag judged."""
    return [
        {
            "lot_id": lot.id,
            "lot_code": lot.code,
            "ingredient_kind": lot.ingredient_kind,
            "supplier": lot.supplier,
            "status": lot.status,
            "status_reason": lot.status_reason,
            "initial_volume_litres": lot.initial_volume_litres,
            "remaining_volume_litres": lot.remaining_volume_litres,
            "drawn_litres": round(lot.initial_volume_litres - lot.remaining_volume_litres, 2),
            "remaining_percent": lot.remaining_percent,
            "low": lot.low,
            "draw_count": len(substrate.lot_draws(store, lot.id)),
            "received_date": lot.received_date.isoformat(),
            "expiry_date": lot.expiry_date.isoformat(),
            "storage_kind": lot.storage_kind,
            "storage_location": lot.storage_location,
        }
        for lot in substrate.list_lots(store, limit=10000)
    ]


def batch_register(store: Store) -> list[dict[str, object]]:
    """Every batch with promised and available volume stated."""
    recipes = _recipes(store)
    lots = {row.id: row for row in substrate.list_lots(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for batch in substrate.list_batches(store, limit=10000):
        recipe = recipes[batch.recipe_id]
        allocated = float(substrate.batch_allocated_litres(store, batch.id))
        tests = substrate.batch_quality_tests(store, batch.id)
        latest = max(tests, key=lambda row: (row.test_date, row.id), default=None)
        rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "recipe_code": recipe.code,
                "crop_group": recipe.crop_group,
                "status": batch.status,
                "status_reason": batch.status_reason,
                "live": batch.live,
                "volume_litres": batch.volume_litres,
                "allocated_litres": allocated,
                "available_litres": round(batch.volume_litres - allocated, 2),
                "allocated_percent": round(100.0 * allocated / batch.volume_litres, 1),
                "mixed_date": batch.mixed_date.isoformat(),
                "expiry_date": batch.expiry_date.isoformat(),
                "shelf_life_days": batch.shelf_life_days,
                "storage_kind": batch.storage_kind,
                "storage_location": batch.storage_location,
                "ingredient_draws": ";".join(
                    f"{draw.ingredient_kind}:{lots[draw.ingredient_lot_id].code}"
                    f":{draw.volume_litres}"
                    for draw in substrate.batch_ingredients(store, batch.id)
                ),
                "treatment_count": len(substrate.batch_treatments(store, batch.id)),
                "quality_test_count": len(tests),
                "allocation_count": len(substrate.batch_allocations(store, batch.id)),
                "latest_test_code": latest.code if latest else "",
                "latest_test_passed": latest.passed if latest else "",
            }
        )
    return rows


def allocation_register(store: Store) -> list[dict[str, object]]:
    """Every promise of batch volume, holding or released."""
    recipes = _recipes(store)
    batches = _batches(store)
    rows: list[dict[str, object]] = []
    for allocation in substrate.list_allocations(store, limit=10000):
        batch = batches[allocation.batch_id]
        recipe = recipes[batch.recipe_id]
        rows.append(
            {
                "allocation_id": allocation.id,
                "allocation_code": allocation.code,
                "batch_code": batch.code,
                "recipe_code": recipe.code,
                "crop_group": recipe.crop_group,
                "batch_status": batch.status,
                "destination_kind": allocation.destination_kind,
                "destination_code": allocation.destination_code,
                "volume_litres": allocation.volume_litres,
                "share_of_batch_percent": round(
                    100.0 * allocation.volume_litres / batch.volume_litres, 1
                ),
                "allocated_date": allocation.allocated_date.isoformat(),
                "closed_date": (
                    allocation.closed_date.isoformat() if allocation.closed_date else ""
                ),
                "status": allocation.status,
                "holding": allocation.holding,
                "closed_reason": allocation.closed_reason,
            }
        )
    return rows


def treatment_register(store: Store) -> list[dict[str, object]]:
    """Every heat run against its method's threshold window."""
    batches = _batches(store)
    rows: list[dict[str, object]] = []
    for run in substrate.list_treatments(store, limit=10000):
        low, high, minutes = declarations.SUBSTRATE_TREATMENT_THRESHOLDS[run.method]
        measured = run.temperature_c is not None and run.duration_minutes is not None
        rows.append(
            {
                "treatment_id": run.id,
                "treatment_code": run.code,
                "batch_code": batches[run.batch_id].code,
                "method": run.method,
                "status": run.status,
                "open": run.open,
                "planned_date": run.planned_date.isoformat(),
                "completed_date": run.completed_date.isoformat() if run.completed_date else "",
                "temperature_c": run.temperature_c if run.temperature_c is not None else "",
                "duration_minutes": (
                    run.duration_minutes if run.duration_minutes is not None else ""
                ),
                "min_temperature_c": low,
                "max_temperature_c": high if high is not None else "",
                "min_duration_minutes": minutes,
                "meets_threshold": run.meets_threshold if measured else "",
                "shortfall": (
                    "; ".join(
                        substrate.treatment_shortfall(
                            run.method,
                            float(run.temperature_c or 0.0),
                            int(run.duration_minutes or 0),
                        )
                    )
                    if measured
                    else ""
                ),
                "operator": run.operator,
                "closed_reason": run.closed_reason,
            }
        )
    return rows


def quality_register(store: Store) -> list[dict[str, object]]:
    """Every pH/EC test with its snapshotted band and flags."""
    recipes = _recipes(store)
    batches = _batches(store)
    rows: list[dict[str, object]] = []
    for test in substrate.list_quality_tests(store, limit=10000):
        batch = batches[test.batch_id]
        rows.append(
            {
                "quality_test_id": test.id,
                "quality_test_code": test.code,
                "batch_code": batch.code,
                "recipe_code": recipes[batch.recipe_id].code,
                "crop_group": test.crop_group,
                "test_date": test.test_date.isoformat(),
                "ph": test.ph,
                "ph_min": test.ph_min,
                "ph_max": test.ph_max,
                "ph_flag": test.ph_flag,
                "ec_ms_cm": test.ec_ms_cm,
                "ec_min": test.ec_min,
                "ec_max": test.ec_max,
                "ec_flag": test.ec_flag,
                "passed": test.passed,
                "tester": test.tester,
            }
        )
    return rows


def export_summary(store: Store) -> dict[str, object]:
    """Register sizes and status counts, every status named.

    The cover sheet for an export bundle: how many rows each
    register holds, where they stand, and the litres the lot and
    batch registers add up to, so a truncated file is caught by
    its own summary before anyone pivots it.
    """
    recipes = substrate.list_recipes(store, limit=10000)
    lots = substrate.list_lots(store, limit=10000)
    batches = substrate.list_batches(store, limit=10000)
    allocations = substrate.list_allocations(store, limit=10000)
    treatments = substrate.list_treatments(store, limit=10000)
    tests = substrate.list_quality_tests(store, limit=10000)
    return {
        "recipes": len(recipes),
        "recipes_by_status": validation.status_counts(
            declarations.SUBSTRATE_RECIPE_STATUSES, recipes
        ),
        "lots": len(lots),
        "lots_by_status": validation.status_counts(
            declarations.SUBSTRATE_INGREDIENT_LOT_STATUSES, lots
        ),
        "lot_remaining_litres": round(sum(row.remaining_volume_litres for row in lots), 2),
        "batches": len(batches),
        "batches_by_status": validation.status_counts(
            declarations.SUBSTRATE_BATCH_STATUSES, batches
        ),
        "batch_volume_litres": round(sum(row.volume_litres for row in batches), 2),
        "batch_available_litres": round(
            sum(substrate.batch_available_litres(store, row.id) for row in batches), 2
        ),
        "allocations": len(allocations),
        "allocations_by_status": validation.status_counts(
            declarations.SUBSTRATE_ALLOCATION_STATUSES, allocations
        ),
        "allocation_holding_litres": round(
            sum(row.volume_litres for row in allocations if row.holding), 2
        ),
        "treatments": len(treatments),
        "treatments_by_status": validation.status_counts(
            declarations.SUBSTRATE_TREATMENT_STATUSES, treatments
        ),
        "quality_tests": len(tests),
        "quality_tests_passed": sum(1 for row in tests if row.passed),
        "quality_tests_failed": sum(1 for row in tests if not row.passed),
    }


def recipes_csv(store: Store) -> str:
    """The recipe register as CSV, headers even when empty."""
    return guidance.render_csv(list(_RECIPE_COLUMNS), recipe_register(store))


def lots_csv(store: Store) -> str:
    """The ingredient lot register as CSV."""
    return guidance.render_csv(list(_LOT_COLUMNS), lot_register(store))


def batches_csv(store: Store) -> str:
    """The batch register as CSV."""
    return guidance.render_csv(list(_BATCH_COLUMNS), batch_register(store))


def allocations_csv(store: Store) -> str:
    """The allocation register as CSV."""
    return guidance.render_csv(list(_ALLOCATION_COLUMNS), allocation_register(store))


def treatments_csv(store: Store) -> str:
    """The treatment register as CSV."""
    return guidance.render_csv(list(_TREATMENT_COLUMNS), treatment_register(store))


def quality_csv(store: Store) -> str:
    """The quality test register as CSV."""
    return guidance.render_csv(list(_QUALITY_COLUMNS), quality_register(store))


__all__ = [
    "allocation_register",
    "allocations_csv",
    "batch_register",
    "batches_csv",
    "export_summary",
    "lot_register",
    "lots_csv",
    "quality_csv",
    "quality_register",
    "recipe_register",
    "recipes_csv",
    "treatment_register",
    "treatments_csv",
]
