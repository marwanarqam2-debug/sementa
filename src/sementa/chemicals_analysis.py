"""Chemicals analysis: expiry horizon, draw pace, hazard load.

Reports queue the batches demanding action today; analysis reads
the shelf's shape over time -- when usable lots fall out of date,
how consumption accumulates by receipt year, which hazard classes
carry expired or quarantined weight, and how many months of cover
each product holds against its reorder level.
"""

import datetime

from sementa import chemicals, declarations, validation
from sementa.store import Store


def expiry_horizon(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Usable batches grouped by the quarter their expiry falls in."""
    as_of = validation.resolve_today(today)
    quarters: dict[str, dict[str, object]] = {}
    for batch in chemicals.list_batches(store, limit=10000):
        if not batch.usable:
            continue
        if batch.expiry_date < as_of:
            key = "expired"
        else:
            quarter = (batch.expiry_date.month - 1) // 3 + 1
            key = f"{batch.expiry_date.year}-Q{quarter}"
        entry = quarters.setdefault(
            key, {"period": key, "batches": 0, "quantity_remaining": 0.0, "codes": []}
        )
        validation.bump(entry, "batches")
        validation.add_float(entry, "quantity_remaining", batch.quantity_remaining, digits=6)
        codes = entry["codes"]
        if isinstance(codes, list):
            codes.append(batch.code)
    order = {"expired": ""}
    return [quarters[key] for key in sorted(quarters, key=lambda k: order.get(k, k))]


def consumption_trend(store: Store) -> list[dict[str, object]]:
    """Received, consumed, and disposed quantity by receipt year."""
    years: dict[int, dict[str, object]] = {}
    for batch in chemicals.list_batches(store, limit=10000):
        entry = years.setdefault(
            batch.received_date.year,
            {
                "year": batch.received_date.year,
                "batches": 0,
                "quantity_received": 0.0,
                "quantity_consumed": 0.0,
                "quantity_disposed": 0.0,
            },
        )
        validation.bump(entry, "batches")
        validation.add_float(entry, "quantity_received", batch.quantity_received, digits=6)
        validation.add_float(entry, "quantity_consumed", batch.consumed_quantity, digits=6)
        if batch.status == "expired_disposed":
            validation.add_float(entry, "quantity_disposed", batch.quantity_remaining, digits=6)
    return [years[year] for year in sorted(years)]


def hazard_risk(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Expired and quarantined weight ranked by hazard class."""
    as_of = validation.resolve_today(today)
    products = {p.id: p for p in chemicals.list_products(store, limit=10000)}
    classes: dict[str, dict[str, object]] = {}
    for hazard in declarations.CHEMICAL_HAZARD_CLASSES:
        classes[hazard] = {
            "hazard_class": hazard,
            "products": 0,
            "batches": 0,
            "expired_batches": 0,
            "quarantined_batches": 0,
            "withdrawn_products": 0,
        }
    for product in products.values():
        entry = classes[product.hazard_class]
        validation.bump(entry, "products")
        if product.withdrawn:
            validation.bump(entry, "withdrawn_products")
    for batch in chemicals.list_batches(store, limit=10000):
        owner = products.get(batch.product_id)
        if owner is None:
            continue
        entry = classes[owner.hazard_class]
        validation.bump(entry, "batches")
        if batch.usable and batch.expiry_date < as_of:
            validation.bump(entry, "expired_batches")
        if batch.status == "quarantined":
            validation.bump(entry, "quarantined_batches")
    rows = [row for row in classes.values() if int(str(row["products"])) > 0]
    return sorted(
        rows,
        key=lambda r: (
            -int(str(r["expired_batches"])) - int(str(r["quarantined_batches"])),
            str(r["hazard_class"]),
        ),
    )


def cover_forecast(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Usable cover against reorder level, thinnest cover first.

    Cover is expressed as a multiple of the reorder level: below
    one means the next order is already due, and products with no
    reorder level are reported last with cover unmeasured.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for product in chemicals.list_products(store, status="active", limit=10000):
        usable = 0.0
        soonest: datetime.date | None = None
        for batch in chemicals.product_batches(store, product.id):
            if batch.usable and batch.expiry_date >= as_of:
                usable += batch.quantity_remaining
                if soonest is None or batch.expiry_date < soonest:
                    soonest = batch.expiry_date
        cover = round(usable / product.reorder_level, 2) if product.reorder_level else None
        rows.append(
            {
                "code": product.code,
                "name": product.name,
                "unit": product.unit,
                "usable_quantity": round(usable, 6),
                "reorder_level": product.reorder_level,
                "cover_multiple": cover,
                "soonest_expiry": soonest.isoformat() if soonest else None,
                "days_to_soonest_expiry": (soonest - as_of).days if soonest else None,
            }
        )
    return sorted(
        rows,
        key=lambda r: (
            r["cover_multiple"] is None,
            float(str(r["cover_multiple"])) if r["cover_multiple"] is not None else 0.0,
            str(r["code"]),
        ),
    )


__all__ = ["consumption_trend", "cover_forecast", "expiry_horizon", "hazard_risk"]
