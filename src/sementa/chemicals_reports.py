"""Chemical store reports: expiry queues, low stock, shelf inventory.

The core module records products and batches; these reports read
the shelf back as bench management. Three questions dominate.
What is about to become unusable -- the expiring-soon queue and
the expired-in-stock list, ordered by expiry and then hazard,
because a flammable bottle expiring Friday outranks an irritant
expiring the same day. What is about to run out -- usable stock
against each product's reorder level, quarantined lots excluded
so a recalled bottle cannot silence the warning. And what is
actually where -- the hazard-by-zone inventory, which is the
list a safety walk checks cabinet by cabinet.

Reading the numbers honestly:

- Expired means expiry date before today; a batch expiring today
  is still usable today and sits in the expiring-soon queue.
- Low stock counts only in-stock and opened batches that are
  still in date. An expired lot within reach is a disposal job,
  not cover; depleted, disposed, and quarantined quantities are
  stated beside it in summaries, never folded into the figure.
- Consumption is received minus remaining across every batch,
  with disposed remainder named separately: reagent thrown away
  expired is waste to learn from, not bench use to claim.
- Quantities never sum across products, because units differ.
  Grids count products and batches; quantities stay per product.
- A withdrawn product still holding usable stock is flagged
  until the shelf is cleared, however tidy the paperwork looks.
"""

import datetime

from sementa import chemicals, declarations, validation
from sementa.store import Store


def _batch_rows(store: Store) -> list[dict[str, object]]:
    """Every batch with its product's identity joined in, unsorted."""
    return store.query_dicts(
        "SELECT b.id AS batch_id, b.code AS code, b.product_id AS product_id,"
        " p.code AS product_code, p.name AS product_name,"
        " p.hazard_class AS hazard_class, p.storage_zone AS storage_zone,"
        " p.unit AS unit, p.status AS product_status,"
        " b.lot_reference AS lot_reference,"
        " b.quantity_received AS quantity_received,"
        " b.quantity_remaining AS quantity_remaining,"
        " b.received_date AS received_date, b.expiry_date AS expiry_date,"
        " b.opened_date AS opened_date, b.status AS status,"
        " b.quarantine_reason AS quarantine_reason"
        " FROM chemical_batches AS b"
        " JOIN chemical_products AS p ON p.id = b.product_id",
        (),
    )


def _decorate(row: dict[str, object], as_of: datetime.date) -> dict[str, object]:
    """Date arithmetic every batch row carries, computed once here."""
    expiry = datetime.date.fromisoformat(str(row["expiry_date"]))
    row["days_to_expiry"] = (expiry - as_of).days
    row["expired"] = expiry < as_of
    row["usable"] = row["status"] in declarations.CHEMICAL_USABLE_BATCH_STATUSES
    row["consumed_quantity"] = round(
        float(str(row["quantity_received"])) - float(str(row["quantity_remaining"])), 6
    )
    return row


def _shelf_rows(store: Store, as_of: datetime.date) -> list[dict[str, object]]:
    """Batches physically on the shelf, soonest expiry first.

    Depleted and disposed lots have left the shelf; everything
    else, quarantined included, still occupies a cabinet and can
    still expire there. Hazard rank breaks expiry ties.
    """
    rows = [
        _decorate(row, as_of)
        for row in _batch_rows(store)
        if row["status"] not in ("depleted", "expired_disposed")
    ]
    rows.sort(
        key=lambda row: (
            str(row["expiry_date"]),
            declarations.CHEMICAL_HAZARD_RANK[str(row["hazard_class"])],
            str(row["code"]),
        )
    )
    return rows


def expiring_soon_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.CHEMICAL_EXPIRY_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Usable batches expiring inside the warning window, not yet past.

    This is the last cheap moment: plan the tetrazolium run that
    uses the lot up, return it, or reorder around it while the
    replacement can still arrive before the shelf empties.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    return [
        row
        for row in _shelf_rows(store, as_of)
        if row["usable"] and 0 <= int(str(row["days_to_expiry"])) <= window
    ]


def expired_in_stock(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Batches past expiry still occupying a cabinet, worst first.

    Quarantined lots are included: expiry does not stop mattering
    because a batch is on hold, and the disposal route is the
    same. Anything on this list is unusable for bench work today.
    """
    as_of = validation.resolve_today(today)
    return [row for row in _shelf_rows(store, as_of) if row["expired"]]


def quarantined_batches(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Lots on hold with their reasons, soonest expiry first.

    Quarantine without a review habit becomes a second, forgotten
    store. This queue is the review: release what cleared, dispose
    of what did not, and never let a hold outlive its expiry.
    """
    as_of = validation.resolve_today(today)
    return [row for row in _shelf_rows(store, as_of) if row["status"] == "quarantined"]


def low_stock_products(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active products at or below reorder level on usable stock.

    Products with no reorder level set are not flagged: zero means
    nobody has stated a threshold, and flagging every empty media
    jar would train the bench to ignore the list. Shortest cover
    first, judged as usable over reorder level.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for product in chemicals.list_products(store, status="active", limit=10000):
        if product.reorder_level <= 0:
            continue
        batches = chemicals.product_batches(store, product.id)
        usable_batches = [
            batch for batch in batches if batch.usable and not chemicals.is_expired(batch, as_of)
        ]
        usable = round(sum(batch.quantity_remaining for batch in usable_batches), 6)
        if usable > product.reorder_level:
            continue
        rows.append(
            {
                "product_id": product.id,
                "product_code": product.code,
                "name": product.name,
                "hazard_class": product.hazard_class,
                "storage_zone": product.storage_zone,
                "unit": product.unit,
                "usable_quantity": usable,
                "reorder_level": product.reorder_level,
                "shortfall": round(product.reorder_level - usable, 6),
                "cover_percent": validation.percent(usable, product.reorder_level),
                "usable_batches": len(usable_batches),
                "next_expiry": min((batch.expiry_date for batch in usable_batches), default=None),
                "as_of": as_of.isoformat(),
            }
        )
        next_expiry = rows[-1]["next_expiry"]
        if isinstance(next_expiry, datetime.date):
            rows[-1]["next_expiry"] = next_expiry.isoformat()
    rows.sort(
        key=lambda row: (
            float(str(row["cover_percent"] or 0.0)),
            str(row["product_code"]),
        )
    )
    return rows


def hazard_zone_inventory(store: Store) -> dict[str, object]:
    """Products and usable batches as a hazard-by-zone grid.

    Every zone and hazard is named even at zero, so the grid's
    shape never changes between safety walks and a flammable
    appearing in the general store cannot hide in a reshaped table
    -- although registration already refuses that pairing, the
    grid is how a walk proves the cabinets match the register.
    """
    grid: dict[str, dict[str, int]] = {
        zone: dict.fromkeys(declarations.CHEMICAL_HAZARD_CLASSES, 0)
        for zone in declarations.CHEMICAL_STORAGE_ZONES
    }
    usable_batches = dict.fromkeys(declarations.CHEMICAL_STORAGE_ZONES, 0)
    withdrawn = dict.fromkeys(declarations.CHEMICAL_STORAGE_ZONES, 0)
    products = chemicals.list_products(store, limit=10000)
    for product in products:
        if product.withdrawn:
            withdrawn[product.storage_zone] += 1
        else:
            grid[product.storage_zone][product.hazard_class] += 1
    zone_by_product = {product.id: product.storage_zone for product in products}
    for batch in chemicals.list_batches(store, limit=10000):
        if batch.usable:
            usable_batches[zone_by_product[batch.product_id]] += 1
    zones = [
        {
            "storage_zone": zone,
            **grid[zone],
            "active_products": sum(grid[zone].values()),
            "withdrawn_products": withdrawn[zone],
            "usable_batches": usable_batches[zone],
        }
        for zone in declarations.CHEMICAL_STORAGE_ZONES
    ]
    return {
        "zones": zones,
        "active_by_hazard": {
            hazard: sum(grid[zone][hazard] for zone in grid)
            for hazard in declarations.CHEMICAL_HAZARD_CLASSES
        },
    }


def consumption_by_product(store: Store) -> list[dict[str, object]]:
    """Received, remaining, and consumed per product, heaviest first.

    Consumed is received minus remaining over all batches, as the
    register defines it; the disposed remainder rides beside it so
    expiry waste is visible rather than flattering bench usage.
    Withdrawn products stay listed: their history still explains
    past ordering, and hiding it would rewrite the store's memory.
    """
    rows: list[dict[str, object]] = []
    for product in chemicals.list_products(store, limit=10000):
        batches = chemicals.product_batches(store, product.id)
        received = round(sum(batch.quantity_received for batch in batches), 6)
        remaining = round(sum(batch.quantity_remaining for batch in batches), 6)
        disposed = round(
            sum(
                batch.quantity_remaining for batch in batches if batch.status == "expired_disposed"
            ),
            6,
        )
        rows.append(
            {
                "product_id": product.id,
                "product_code": product.code,
                "name": product.name,
                "unit": product.unit,
                "status": product.status,
                "batches": len(batches),
                "quantity_received": received,
                "quantity_remaining": remaining,
                "consumed_quantity": round(received - remaining, 6),
                "disposed_remaining": disposed,
                "usable_quantity": chemicals.usable_quantity(store, product.id),
                "consumed_percent": validation.percent(received - remaining, received),
            }
        )
    rows.sort(key=lambda row: (-float(str(row["consumed_quantity"])), str(row["product_code"])))
    return rows


def product_summary(
    store: Store, product_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One product whole: substance, batches, stock, and expiry risk."""
    as_of = validation.resolve_today(today)
    product = chemicals.get_product(store, product_id)
    batches = chemicals.product_batches(store, product_id)
    usable_batches = [batch for batch in batches if batch.usable]
    fresh_batches = [batch for batch in usable_batches if not chemicals.is_expired(batch, as_of)]
    usable = chemicals.usable_quantity(store, product_id)
    fresh = round(sum(batch.quantity_remaining for batch in fresh_batches), 6)
    next_expiry = min((batch.expiry_date for batch in fresh_batches), default=None)
    return {
        "product": product.as_dict(),
        "batches": [batch.as_dict() for batch in batches],
        "batches_by_status": chemicals.batches_by_status(store, product_id),
        "usable_quantity": usable,
        "fresh_quantity": fresh,
        "quarantined_quantity": round(
            sum(batch.quantity_remaining for batch in batches if batch.status == "quarantined"),
            6,
        ),
        "consumed_quantity": round(sum(batch.consumed_quantity for batch in batches), 6),
        "next_expiry": next_expiry.isoformat() if next_expiry else None,
        "days_to_next_expiry": (next_expiry - as_of).days if next_expiry else None,
        "expired_batches": sum(
            1
            for batch in batches
            if batch.status not in ("depleted", "expired_disposed")
            and chemicals.is_expired(batch, as_of)
        ),
        "expiring_soon_batches": sum(
            1
            for batch in usable_batches
            if 0 <= (batch.expiry_date - as_of).days <= declarations.CHEMICAL_EXPIRY_WARNING_DAYS
        ),
        "low_stock": (
            product.status == "active"
            and product.reorder_level > 0
            and fresh <= product.reorder_level
        ),
    }


def chemicals_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: expired bottles, thin shelves, loose ends.

    Health is unforgiving about expired stock still in a cabinet
    and withdrawn products still holding usable reagent, because
    both are bottles somebody could pick up by mistake. Expiring
    soon and low stock are the ordering conversation, stated
    while it is still cheap.
    """
    as_of = validation.resolve_today(today)
    expired = expired_in_stock(store, today=as_of)
    expiring = expiring_soon_queue(store, today=as_of)
    low = low_stock_products(store, today=as_of)
    quarantined = quarantined_batches(store, today=as_of)
    withdrawn_stocked = [
        product.code
        for product in chemicals.list_products(store, status="withdrawn", limit=10000)
        if chemicals.usable_quantity(store, product.id) > 0
    ]
    missing_sds = [
        product.code
        for product in chemicals.list_products(store, status="active", limit=10000)
        if product.hazard_class != "none" and not product.sds_reference
    ]
    return validation.checked_dashboard(
        (len(expired), "{n} expired batch(es) still in the store"),
        (
            len(expiring),
            "{n} usable batch(es) expiring within"
            f" {declarations.CHEMICAL_EXPIRY_WARNING_DAYS} days",
        ),
        (len(low), "{n} product(s) at or below reorder level"),
        (len(quarantined), "{n} batch(es) held in quarantine"),
        (
            len(withdrawn_stocked),
            "{n} withdrawn product(s) still holding usable stock",
        ),
        (len(missing_sds), "{n} hazardous product(s) without an SDS reference"),
        as_of=as_of.isoformat(),
        products_by_status=store.grouped_counts("chemical_products", "status"),
        batches_by_status=store.grouped_counts("chemical_batches", "status"),
        expired_in_stock=expired,
        expiring_soon=expiring,
        low_stock=low,
        quarantined=quarantined,
        withdrawn_with_stock=withdrawn_stocked,
        missing_sds=missing_sds,
        inventory=hazard_zone_inventory(store),
    )


__all__ = [
    "chemicals_dashboard",
    "consumption_by_product",
    "expired_in_stock",
    "expiring_soon_queue",
    "hazard_zone_inventory",
    "low_stock_products",
    "product_summary",
    "quarantined_batches",
]
