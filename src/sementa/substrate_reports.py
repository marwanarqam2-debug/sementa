"""Substrate reports: stock, expiry, and batches still owing proof.

The core module records recipes, lots, batches, treatments, tests,
and allocations; these reports read them back as media management.
Four questions dominate the morning. What can still be mixed --
usable ingredient stock by kind, low lots, lots expiring before
they can be used. What is ready to promise -- ready batches with
unpromised volume, separated from batches merely mixed. What is
stuck -- batches awaiting treatment, awaiting a quality test, or
quarantined with the reason attached. And what time is doing --
batches and lots expiring inside the warning window, and promises
still holding media that has since been quarantined or expired.

Reading the numbers honestly:

- Available batch volume is batch volume less allocated and used
  promises. Returned and cancelled promises release their volume.
- Expired is judged by date against today, not only by status: a
  ready batch past its expiry date is named expired here even if
  nobody has run expire-batch yet, because allocation already
  refuses it.
- Ingredient stock counts available, unexpired lots only.
  Quarantined stock is named apart, never folded into the figure a
  mixing plan argues from.
- The census names every crop group and status even at zero, so
  the grid's shape never changes between meetings.
"""

import datetime

from sementa import declarations, substrate, validation
from sementa.store import Store


def _latest_test(store: Store, batch_id: int) -> substrate.QualityTest | None:
    """A batch's most recent quality test, latest date then row."""
    tests = substrate.batch_quality_tests(store, batch_id)
    if not tests:
        return None
    return max(tests, key=lambda row: (row.test_date, row.id))


def _batch_row(
    store: Store, batch: substrate.SubstrateBatch, as_of: datetime.date
) -> dict[str, object]:
    """One batch with volume, expiry, and latest test judged."""
    recipe = substrate.get_recipe(store, batch.recipe_id)
    latest = _latest_test(store, batch.id)
    allocated = substrate.batch_allocated_litres(store, batch.id)
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "recipe_code": recipe.code,
        "crop_group": recipe.crop_group,
        "status": batch.status,
        "status_reason": batch.status_reason,
        "volume_litres": batch.volume_litres,
        "allocated_litres": allocated,
        "available_litres": round(batch.volume_litres - allocated, 2),
        "mixed_date": batch.mixed_date.isoformat(),
        "expiry_date": batch.expiry_date.isoformat(),
        "days_to_expiry": (batch.expiry_date - as_of).days,
        "expired_by_date": batch.expiry_date < as_of,
        "storage_kind": batch.storage_kind,
        "storage_location": batch.storage_location,
        "latest_test_code": latest.code if latest else None,
        "latest_test_date": latest.test_date.isoformat() if latest else None,
        "latest_test_passed": latest.passed if latest else None,
        "days_since_test": (as_of - latest.test_date).days if latest else None,
    }


def substrate_census(store: Store) -> dict[str, object]:
    """Recipes by crop group and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        group: dict.fromkeys(declarations.SUBSTRATE_RECIPE_STATUSES, 0)
        for group in declarations.SUBSTRATE_CROP_GROUPS
    }
    for recipe in substrate.list_recipes(store, limit=10000):
        grid[recipe.crop_group][recipe.status] += 1
    group_rows = [
        {
            "crop_group": group,
            **grid[group],
            "total": sum(grid[group].values()),
        }
        for group in declarations.SUBSTRATE_CROP_GROUPS
    ]
    return {
        "crop_groups": group_rows,
        "recipes_by_status": {
            status: sum(grid[group][status] for group in grid)
            for status in declarations.SUBSTRATE_RECIPE_STATUSES
        },
        "lots_by_status": store.grouped_counts("substrate_ingredient_lots", "status"),
        "batches_by_status": store.grouped_counts("substrate_batches", "status"),
        "allocations_by_status": store.grouped_counts("substrate_allocations", "status"),
    }


def ingredient_stock(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Usable stock per ingredient kind, every kind named at zero.

    Usable means available and unexpired today -- the same lots
    mixing would draw. Quarantined and expired remainders are
    stated beside, not inside, the usable figure.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for kind in declarations.SUBSTRATE_INGREDIENT_KINDS:
        lots = substrate.list_lots(store, ingredient_kind=kind, limit=10000)
        usable = [lot for lot in lots if lot.status == "available" and lot.expiry_date >= as_of]
        rows.append(
            {
                "ingredient_kind": kind,
                "usable_litres": round(sum(lot.remaining_volume_litres for lot in usable), 2),
                "usable_lots": len(usable),
                "quarantined_litres": round(
                    sum(lot.remaining_volume_litres for lot in lots if lot.status == "quarantined"),
                    2,
                ),
                "expired_litres": round(
                    sum(
                        lot.remaining_volume_litres
                        for lot in lots
                        if lot.status == "expired"
                        or (lot.status == "available" and lot.expiry_date < as_of)
                    ),
                    2,
                ),
                "next_expiry_date": min((lot.expiry_date for lot in usable), default=None),
            }
        )
        rows[-1]["next_expiry_date"] = (
            rows[-1]["next_expiry_date"].isoformat()  # type: ignore[union-attr]
            if rows[-1]["next_expiry_date"] is not None
            else None
        )
    rows.sort(key=lambda row: (float(str(row["usable_litres"])), str(row["ingredient_kind"])))
    return rows


def _lot_row(lot: substrate.IngredientLot, as_of: datetime.date) -> dict[str, object]:
    """One ingredient lot with remainder and expiry judged."""
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "ingredient_kind": lot.ingredient_kind,
        "supplier": lot.supplier,
        "status": lot.status,
        "status_reason": lot.status_reason,
        "initial_volume_litres": lot.initial_volume_litres,
        "remaining_volume_litres": lot.remaining_volume_litres,
        "remaining_percent": lot.remaining_percent,
        "expiry_date": lot.expiry_date.isoformat(),
        "days_to_expiry": (lot.expiry_date - as_of).days,
        "storage_kind": lot.storage_kind,
        "storage_location": lot.storage_location,
    }


def low_stock_lots(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Available lots at or below the low line, emptiest share first."""
    as_of = validation.resolve_today(today)
    rows = [
        _lot_row(lot, as_of)
        for lot in substrate.list_lots(store, status="available", limit=10000)
        if lot.low and lot.expiry_date >= as_of
    ]
    rows.sort(key=lambda row: (float(str(row["remaining_percent"])), str(row["lot_code"])))
    return rows


def expiring_lots(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SUBSTRATE_EXPIRY_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Available lots expiring inside the window, soonest first.

    These are use-first stock: mixing already draws expiry-first,
    so the queue exists to plan mixes that spend them in time.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = []
    for lot in substrate.list_lots(store, status="available", limit=10000):
        days = (lot.expiry_date - as_of).days
        if 0 <= days <= window and lot.remaining_volume_litres > 0:
            rows.append(_lot_row(lot, as_of))
    rows.sort(key=lambda row: (str(row["expiry_date"]), str(row["lot_code"])))
    return rows


def expired_stock(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Lots past expiry still holding volume, or marked expired.

    An available lot past its date is expired in fact whatever its
    status says; mixing already refuses it. The queue is the
    disposal and paperwork list.
    """
    as_of = validation.resolve_today(today)
    rows = [
        _lot_row(lot, as_of)
        for lot in substrate.list_lots(store, limit=10000)
        if lot.remaining_volume_litres > 0
        and (
            lot.status == "expired"
            or (lot.status in ("available", "quarantined") and lot.expiry_date < as_of)
        )
    ]
    rows.sort(key=lambda row: (str(row["expiry_date"]), str(row["lot_code"])))
    return rows


def batch_stock(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Every live batch with unpromised volume, soonest expiry first."""
    as_of = validation.resolve_today(today)
    rows = [
        _batch_row(store, batch, as_of)
        for batch in substrate.list_batches(store, limit=10000)
        if batch.live
    ]
    rows.sort(key=lambda row: (str(row["expiry_date"]), str(row["batch_code"])))
    return rows


def ready_batches(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Ready, unexpired batches holding unpromised volume.

    This is the allocatable shelf: batches that passed treatment
    and quality, are inside their shelf life, and still have
    litres nobody has promised.
    """
    as_of = validation.resolve_today(today)
    rows = [
        row
        for row in batch_stock(store, today=as_of)
        if row["status"] == "ready"
        and not row["expired_by_date"]
        and float(str(row["available_litres"])) > 0
    ]
    return rows


def _status_queue(store: Store, status: str, as_of: datetime.date) -> list[dict[str, object]]:
    """Live batches in one status, oldest mixed first."""
    rows = [
        _batch_row(store, batch, as_of)
        for batch in substrate.list_batches(store, status=status, limit=10000)
    ]
    rows.sort(key=lambda row: (str(row["mixed_date"]), str(row["batch_code"])))
    return rows


def awaiting_treatment(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Mixed batches still owing a passing heat run, oldest first."""
    return _status_queue(store, "mixed", validation.resolve_today(today))


def awaiting_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Treated batches still owing a passing pH/EC test."""
    return _status_queue(store, "treated", validation.resolve_today(today))


def quarantined_batches(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Quarantined batches with their reasons, oldest first.

    The reason separates chemistry (failed pH) from biology
    (failed treatment) from paperwork (held by hand), because the
    remedies -- adjust, retreat, inspect -- differ.
    """
    return _status_queue(store, "quarantined", validation.resolve_today(today))


def expiring_batches(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SUBSTRATE_EXPIRY_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Live batches expiring inside the warning window, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = [
        row
        for row in batch_stock(store, today=as_of)
        if 0 <= int(str(row["days_to_expiry"])) <= window
    ]
    rows.sort(key=lambda row: (str(row["expiry_date"]), str(row["batch_code"])))
    return rows


def expired_batches(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live batches past their expiry date, longest expired first.

    Status may still say ready; the date wins, allocation already
    refuses them, and this queue is the expire-or-dispose list.
    """
    as_of = validation.resolve_today(today)
    rows = [row for row in batch_stock(store, today=as_of) if row["expired_by_date"]]
    rows.sort(key=lambda row: (int(str(row["days_to_expiry"])), str(row["batch_code"])))
    return rows


def stale_quality(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SUBSTRATE_QUALITY_STALE_DAYS,
) -> list[dict[str, object]]:
    """Ready batches whose latest passing test is old evidence.

    pH drifts as media sits and leaches; a pass from last month
    does not describe this month's bench. Retest, do not assume.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = []
    for row in batch_stock(store, today=as_of):
        days = row["days_since_test"]
        if (
            row["status"] == "ready"
            and not row["expired_by_date"]
            and (days is None or int(str(days)) > window)
        ):
            rows.append(row)
    rows.sort(
        key=lambda row: (
            row["days_since_test"] is not None,
            -int(str(row["days_since_test"] or 0)),
            str(row["batch_code"]),
        )
    )
    return rows


def allocations_at_risk(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Allocated promises whose batch is no longer ready or in date.

    A batch quarantined by a failing retest, or expired while a
    bench waited, leaves promises that use will refuse. Naming
    them here lets the bench be re-promised from a ready batch
    instead of discovering it with trays in hand.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for allocation in substrate.list_allocations(store, status="allocated", limit=10000):
        batch = substrate.get_batch(store, allocation.batch_id)
        if batch.status == "ready" and batch.expiry_date >= as_of:
            continue
        rows.append(
            {
                "allocation_id": allocation.id,
                "allocation_code": allocation.code,
                "batch_code": batch.code,
                "batch_status": batch.status,
                "batch_status_reason": batch.status_reason,
                "batch_expiry_date": batch.expiry_date.isoformat(),
                "destination_kind": allocation.destination_kind,
                "destination_code": allocation.destination_code,
                "volume_litres": allocation.volume_litres,
                "allocated_date": allocation.allocated_date.isoformat(),
                "age_days": (as_of - allocation.allocated_date).days,
            }
        )
    rows.sort(key=lambda row: (-int(str(row["age_days"])), str(row["allocation_code"])))
    return rows


def allocation_use_by_destination(store: Store) -> list[dict[str, object]]:
    """Promised and used volume per destination kind, all named."""
    buckets: dict[str, dict[str, object]] = {
        kind: {
            "destination_kind": kind,
            "allocated_litres": 0.0,
            "used_litres": 0.0,
            "returned_litres": 0.0,
            "allocations": 0,
        }
        for kind in declarations.SUBSTRATE_DESTINATION_KINDS
    }
    for allocation in substrate.list_allocations(store, limit=10000):
        bucket = buckets[allocation.destination_kind]
        validation.bump(bucket, "allocations")
        if allocation.status == "allocated":
            validation.add_float(bucket, "allocated_litres", allocation.volume_litres)
        elif allocation.status == "used":
            validation.add_float(bucket, "used_litres", allocation.volume_litres)
        elif allocation.status == "returned":
            validation.add_float(bucket, "returned_litres", allocation.volume_litres)
    return [buckets[kind] for kind in declarations.SUBSTRATE_DESTINATION_KINDS]


def recipe_summary(
    store: Store, recipe_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One recipe whole: components, total, batches, band."""
    as_of = validation.resolve_today(today)
    recipe = substrate.get_recipe(store, recipe_id)
    components = substrate.recipe_components(store, recipe_id)
    ph_min, ph_max, ec_min, ec_max = declarations.SUBSTRATE_CROP_BANDS[recipe.crop_group]
    return {
        "recipe": recipe.as_dict(),
        "components": [row.as_dict() for row in components],
        "proportion_total_percent": substrate.recipe_proportion_total(store, recipe_id),
        "activation_blockers": substrate.activation_blockers(store, recipe_id),
        "batches_by_status": substrate.batches_by_status(store, recipe_id),
        "band": {
            "ph_min": ph_min,
            "ph_max": ph_max,
            "ec_min": ec_min,
            "ec_max": ec_max,
        },
        "as_of": as_of.isoformat(),
    }


def batch_summary(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One batch whole: draws, treatments, tests, allocations."""
    as_of = validation.resolve_today(today)
    batch = substrate.get_batch(store, batch_id)
    draws = []
    for draw in substrate.batch_ingredients(store, batch_id):
        lot = substrate.get_lot(store, draw.ingredient_lot_id)
        draws.append({**draw.as_dict(), "lot_code": lot.code})
    return {
        "batch": batch.as_dict(),
        "standing": _batch_row(store, batch, as_of),
        "ingredient_draws": draws,
        "treatments": [row.as_dict() for row in substrate.batch_treatments(store, batch_id)],
        "quality_tests": [row.as_dict() for row in substrate.batch_quality_tests(store, batch_id)],
        "allocations_by_status": substrate.allocations_by_status(store, batch_id),
        "available_litres": substrate.batch_available_litres(store, batch_id),
    }


def substrate_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: what is stuck, expiring, or at risk.

    Health is unforgiving about quarantined batches, expired stock
    still on the shelf, promises against batches that can no
    longer honour them, and batches owing treatment or quality
    proof, because each is a bench decision being made by neglect.
    Low and expiring-soon stock is stated as attention too, while
    reordering and use-first mixing are still cheap.
    """
    as_of = validation.resolve_today(today)
    quarantined = quarantined_batches(store, today=as_of)
    expired_b = expired_batches(store, today=as_of)
    expired_l = expired_stock(store, today=as_of)
    at_risk = allocations_at_risk(store, today=as_of)
    untreated = awaiting_treatment(store, today=as_of)
    untested = awaiting_quality(store, today=as_of)
    low = low_stock_lots(store, today=as_of)
    expiring_b = expiring_batches(store, today=as_of)
    stale = stale_quality(store, today=as_of)
    return validation.checked_dashboard(
        (len(quarantined), "{n} substrate batch(es) quarantined"),
        (len(at_risk), "{n} allocation(s) against batches no longer ready"),
        (len(expired_b), "{n} live batch(es) past their expiry date"),
        (len(expired_l), "{n} ingredient lot(s) expired still holding stock"),
        (len(untreated), "{n} mixed batch(es) awaiting treatment"),
        (len(untested), "{n} treated batch(es) awaiting a quality test"),
        (len(low), "{n} ingredient lot(s) at or below the low-stock line"),
        (
            len(expiring_b),
            "{n} batch(es) expiring within" f" {declarations.SUBSTRATE_EXPIRY_WARNING_DAYS} days",
        ),
        (len(stale), "{n} ready batch(es) with stale quality evidence"),
        as_of=as_of.isoformat(),
        census=substrate_census(store),
        ingredient_stock=ingredient_stock(store, today=as_of),
        ready_batches=ready_batches(store, today=as_of),
        quarantined_batches=quarantined,
        allocations_at_risk=at_risk,
        expired_batches=expired_b,
        expired_stock=expired_l,
        awaiting_treatment=untreated,
        awaiting_quality=untested,
        low_stock_lots=low,
        expiring_batches=expiring_b,
        stale_quality=stale,
        allocation_use_by_destination=allocation_use_by_destination(store),
    )


__all__ = [
    "allocation_use_by_destination",
    "allocations_at_risk",
    "awaiting_quality",
    "awaiting_treatment",
    "batch_stock",
    "batch_summary",
    "expired_batches",
    "expired_stock",
    "expiring_batches",
    "expiring_lots",
    "ingredient_stock",
    "low_stock_lots",
    "quarantined_batches",
    "ready_batches",
    "recipe_summary",
    "stale_quality",
    "substrate_census",
    "substrate_dashboard",
]
