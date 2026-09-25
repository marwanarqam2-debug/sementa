"""Chemical store economics: pricing a shelf the register never priced.

The chemical register is a safety record, not a ledger.  A product
knows its hazard class, its lawful cabinet, and the unit the bench
measures in; a batch knows how much arrived, how much remains, and
when the expiry clock runs out.  Neither knows what a gram of
tetrazolium cost, what the hazardous-waste contractor charges per
bottle, or what a month in the flammables cabinet is worth.  Every
money leg here is therefore a caller tariff in integer cents --
per declared bench unit, per batch, per batch-day, or per reorder
-- and an unstated tariff leaves its leg ``None`` with the
unpriced quantity named beside it, never a silent zero that would
make an unpriced reagent look free.

The organising idea is a fate partition: every unit ever received
sits in exactly one fate today -- drawn, fresh, expired, held in
quarantine, or binned -- and the five fates sum to the received
quantity for every batch, so no unit is counted twice or lost.

Quantities are never summed across units: millilitres of ethanol
and grams of tetrazolium share no total, quantity maps stay keyed
by unit, and only cents -- priced by the caller per declared unit
of each product -- are added across products.  The register dates
no consumption, quarantine, or disposal, so drawn value is a
quantity priced rather than dated spend, and cabinet occupancy
counts only batches still on the shelf, receipt to today.  Legs
answer different questions and are not all additive, so the
overview states them side by side and refuses a grand total.  A
rate over zero quantity is ``None``, never zero.
"""

import datetime
import typing

from sementa import chemicals, declarations, validation
from sementa.store import Store

Tariff = int | None

_caller_cents = validation.tariff
_bench_rate = validation.unit_rate
_all_legs = validation.sum_legs
_average_of = validation.mean_or_none
_middle_of = validation.median_or_none
_whole_cents = validation.priced_cents
_percent_of = validation.percent

_ON_SHELF_STATUSES = ("in_stock", "opened", "quarantined")
_CATALOGUE_LIMIT = 10000


class _Fate(typing.NamedTuple):
    """Where one batch's received quantity sits today, by fate."""

    bench_drawn: float
    shelf_fresh: float
    shelf_expired: float
    held_quarantine: float
    binned_disposal: float


_Catalogue = tuple[
    list[chemicals.ChemicalProduct],
    dict[int, chemicals.ChemicalProduct],
    list[chemicals.ChemicalBatch],
]


def _catalogue(store: Store) -> _Catalogue:
    """Every product and batch once, products also indexed by id."""
    products = chemicals.list_products(store, limit=_CATALOGUE_LIMIT)
    batches = chemicals.list_batches(store, limit=_CATALOGUE_LIMIT)
    return products, {product.id: product for product in products}, batches


def _batches_grouped(
    batches: list[chemicals.ChemicalBatch],
) -> dict[int, list[chemicals.ChemicalBatch]]:
    """Batches pooled under their product, expiry order preserved."""
    grouped: dict[int, list[chemicals.ChemicalBatch]] = {}
    for batch in batches:
        grouped.setdefault(batch.product_id, []).append(batch)
    return grouped


def _fate_of(batch: chemicals.ChemicalBatch, day: datetime.date) -> _Fate:
    """Partition one batch's received quantity into its five fates.

    Drawn is received minus remaining (a depleted lot counts wholly
    as drawn); the remainder lands in one shelf fate by status and
    expiry, so the five quantities always rebuild the delivery.
    """
    remaining = round(batch.quantity_remaining, 6)
    drawn = round(batch.quantity_received - remaining, 6)
    fresh = expired = held = binned = 0.0
    if batch.status == "depleted":
        drawn = round(batch.quantity_received, 6)
    elif batch.status == "expired_disposed":
        binned = remaining
    elif batch.status == "quarantined":
        held = remaining
    elif chemicals.is_expired(batch, day):
        expired = remaining
    else:
        fresh = remaining
    return _Fate(drawn, fresh, expired, held, binned)


def _cents_for(quantity: float, tariff: Tariff) -> int | None:
    """A quantity priced into whole cents, or None when unstated."""
    return None if tariff is None else _whole_cents(quantity, tariff)


def _flat_cents_for(count: int, tariff: Tariff) -> int | None:
    """A per-batch or per-order leg, or None when unstated."""
    return None if tariff is None else count * tariff


def _unpriced_quantity(quantity: float, tariff: Tariff) -> float:
    """Quantity left unvalued because its tariff was never stated."""
    return round(quantity, 6) if tariff is None else 0.0


def _unpriced_count(count: int, tariff: Tariff) -> int:
    """Batches, days, or orders left unvalued for want of a tariff."""
    return count if tariff is None else 0


def _quantities_by_unit(pairs: typing.Iterable[tuple[str, float]]) -> dict[str, float]:
    """Quantities pooled per bench unit, zero units omitted."""
    pooled: dict[str, float] = {}
    for unit, quantity in pairs:
        pooled[unit] = round(pooled.get(unit, 0.0) + quantity, 6)
    return {unit: pooled[unit] for unit in declarations.CHEMICAL_UNITS if pooled.get(unit)}


def _priced_pairs(pairs: list[tuple[str, float]], tariff: Tariff) -> int | None:
    """Unit-keyed quantities priced unit by unit, then added.

    Cents are summed across units, quantities never are; an
    unstated tariff leaves the leg ``None`` even at zero quantity.
    """
    if tariff is None:
        return None
    return sum(_whole_cents(qty, tariff) for qty in _quantities_by_unit(pairs).values())


def _ranked_by_money(
    rows: list[dict[str, object]], money_key: str, label_key: str
) -> list[dict[str, object]]:
    """Richest priced row first; unpriced rows last, never first."""
    return sorted(
        rows,
        key=lambda row: (
            row[money_key] is None,
            -float(str(row[money_key])) if row[money_key] is not None else 0.0,
            str(row[label_key]),
        ),
    )


def _held_days(batch: chemicals.ChemicalBatch, day: datetime.date) -> int | None:
    """Cabinet days from receipt to today, on-shelf batches only."""
    if batch.status not in _ON_SHELF_STATUSES:
        return None
    return max(0, (day - batch.received_date).days)


def _product_head(product: chemicals.ChemicalProduct, received_qty: float) -> dict[str, object]:
    """Identity columns every per-product economics row opens with."""
    return {
        "product_id": product.id,
        "product_code": product.code,
        "unit": product.unit,
        "quantity_received": received_qty,
    }


def shelf_valuation(
    store: Store,
    *,
    today: datetime.date | None = None,
    shelf_value_cents_per_unit: Tariff = None,
) -> list[dict[str, object]]:
    """What each product's shelf is worth, fate by fate.

    Fresh, expired, and quarantined remainders are valued apart:
    fresh stock is cover, expired stock is a disposal job wearing
    a price tag, and quarantined stock is money paused until a
    review decides.  Withdrawn products stay listed; richest
    shelf first, unpriced shelves last.
    """
    unit_tariff = _caller_cents("shelf_value_cents_per_unit", shelf_value_cents_per_unit)
    shelf_day = validation.resolve_today(today)
    products, _by_id, batches = _catalogue(store)
    grouped = _batches_grouped(batches)
    rows: list[dict[str, object]] = []
    for product in products:
        own = grouped.get(product.id, [])
        fates = [_fate_of(batch, shelf_day) for batch in own]
        fresh_qty = round(sum(fate.shelf_fresh for fate in fates), 6)
        expired_qty = round(sum(fate.shelf_expired for fate in fates), 6)
        held_qty = round(sum(fate.held_quarantine for fate in fates), 6)
        fresh_cents = _cents_for(fresh_qty, unit_tariff)
        expired_cents = _cents_for(expired_qty, unit_tariff)
        held_cents = _cents_for(held_qty, unit_tariff)
        on_shelf_qty = round(fresh_qty + expired_qty + held_qty, 6)
        fresh_expiries = [
            batch.expiry_date
            for batch in own
            if batch.usable and not chemicals.is_expired(batch, shelf_day)
        ]
        rows.append(
            {
                "product_id": product.id,
                "product_code": product.code,
                "hazard_class": product.hazard_class,
                "storage_zone": product.storage_zone,
                "unit": product.unit,
                "product_status": product.status,
                "withdrawn": product.withdrawn,
                "fresh_quantity": fresh_qty,
                "expired_quantity": expired_qty,
                "quarantined_quantity": held_qty,
                "on_shelf_quantity": on_shelf_qty,
                "fresh_value_cents": fresh_cents,
                "expired_value_cents": expired_cents,
                "quarantined_value_cents": held_cents,
                "shelf_value_cents": _all_legs([fresh_cents, expired_cents, held_cents]),
                "unpriced_fresh_quantity": _unpriced_quantity(fresh_qty, unit_tariff),
                "unpriced_expired_quantity": _unpriced_quantity(expired_qty, unit_tariff),
                "unpriced_quarantined_quantity": _unpriced_quantity(held_qty, unit_tariff),
                "fresh_share_percent": _percent_of(fresh_qty, on_shelf_qty),
                "fresh_cents_per_unit": _bench_rate(
                    float(fresh_cents) if fresh_cents is not None else None, fresh_qty
                ),
                "next_fresh_expiry": min(fresh_expiries).isoformat() if fresh_expiries else None,
                "as_of": shelf_day.isoformat(),
            }
        )
    return _ranked_by_money(rows, "shelf_value_cents", "product_code")


def batch_fate_ledger(
    store: Store,
    *,
    today: datetime.date | None = None,
    fate_value_cents_per_unit: Tariff = None,
    fate_disposal_cents_per_batch: Tariff = None,
) -> list[dict[str, object]]:
    """Every batch as a ledger line: received, fates, and cents.

    The audit view behind the product totals: each fate is priced
    on its own line and received value sums the fate legs, so the
    partition holds in cents too.  Disposal handling attaches only
    to batches that took, or still await, the waste route.
    """
    unit_tariff = _caller_cents("fate_value_cents_per_unit", fate_value_cents_per_unit)
    disposal_tariff = _caller_cents("fate_disposal_cents_per_batch", fate_disposal_cents_per_batch)
    ledger_day = validation.resolve_today(today)
    _products, by_id, batches = _catalogue(store)
    rows: list[dict[str, object]] = []
    for batch in batches:
        owner = by_id[batch.product_id]
        fate = _fate_of(batch, ledger_day)
        fate_cents = [
            _cents_for(fate.bench_drawn, unit_tariff),
            _cents_for(fate.shelf_fresh, unit_tariff),
            _cents_for(fate.shelf_expired, unit_tariff),
            _cents_for(fate.held_quarantine, unit_tariff),
            _cents_for(fate.binned_disposal, unit_tariff),
        ]
        waste_events = int(
            batch.status == "expired_disposed"
            or (batch.usable and chemicals.is_expired(batch, ledger_day))
        )
        rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "product_code": owner.code,
                "unit": owner.unit,
                "hazard_class": owner.hazard_class,
                "storage_zone": owner.storage_zone,
                "batch_status": batch.status,
                "received_date": batch.received_date.isoformat(),
                "expiry_date": batch.expiry_date.isoformat(),
                "opened_date": batch.opened_date.isoformat() if batch.opened_date else None,
                "quantity_received": round(batch.quantity_received, 6),
                "drawn_quantity": fate.bench_drawn,
                "fresh_quantity": fate.shelf_fresh,
                "expired_quantity": fate.shelf_expired,
                "quarantined_quantity": fate.held_quarantine,
                "disposed_quantity": fate.binned_disposal,
                "drawn_value_cents": fate_cents[0],
                "fresh_value_cents": fate_cents[1],
                "expired_value_cents": fate_cents[2],
                "quarantined_value_cents": fate_cents[3],
                "disposed_value_cents": fate_cents[4],
                "received_value_cents": _all_legs(fate_cents),
                "unpriced_received_quantity": _unpriced_quantity(
                    batch.quantity_received, unit_tariff
                ),
                "waste_events": waste_events,
                "disposal_handling_cents": _flat_cents_for(waste_events, disposal_tariff),
                "unpriced_waste_events": _unpriced_count(waste_events, disposal_tariff),
                "cabinet_days_held": _held_days(batch, ledger_day),
                "days_to_expiry": (batch.expiry_date - ledger_day).days,
                "waste_share_percent": _percent_of(
                    fate.shelf_expired + fate.binned_disposal, batch.quantity_received
                ),
            }
        )
    rows.sort(key=lambda r: (str(r["product_code"]), str(r["expiry_date"]), str(r["batch_code"])))
    return rows


def expiry_waste_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    waste_value_cents_per_unit: Tariff = None,
    waste_disposal_cents_per_batch: Tariff = None,
) -> list[dict[str, object]]:
    """What expiry threw away, per product, handling included.

    Waste is the expired remainder still in a cabinet plus the
    remainder already binned: reagent bought, shelved, and never
    drawn.  Value and handling add only while both are priced;
    waste share of received keeps large products honest.
    Zero-waste products stay listed.
    """
    unit_tariff = _caller_cents("waste_value_cents_per_unit", waste_value_cents_per_unit)
    disposal_tariff = _caller_cents(
        "waste_disposal_cents_per_batch", waste_disposal_cents_per_batch
    )
    waste_day = validation.resolve_today(today)
    products, _by_id, batches = _catalogue(store)
    grouped = _batches_grouped(batches)
    rows: list[dict[str, object]] = []
    for product in products:
        own = grouped.get(product.id, [])
        fates = [_fate_of(batch, waste_day) for batch in own]
        expired_qty = round(sum(fate.shelf_expired for fate in fates), 6)
        binned_qty = round(sum(fate.binned_disposal for fate in fates), 6)
        waste_qty = round(expired_qty + binned_qty, 6)
        received_qty = round(sum(batch.quantity_received for batch in own), 6)
        awaiting = sum(
            1 for batch in own if batch.usable and chemicals.is_expired(batch, waste_day)
        )
        binned_batches = sum(1 for batch in own if batch.status == "expired_disposed")
        waste_events = awaiting + binned_batches
        value_cents = _cents_for(waste_qty, unit_tariff)
        handling_cents = _flat_cents_for(waste_events, disposal_tariff)
        waste_total = _all_legs([value_cents, handling_cents])
        waste_batch_qtys = [
            fate.shelf_expired + fate.binned_disposal
            for fate in fates
            if fate.shelf_expired + fate.binned_disposal > 0
        ]
        overdue_days = [
            float((waste_day - batch.expiry_date).days)
            for batch in own
            if batch.usable and chemicals.is_expired(batch, waste_day)
        ]
        rows.append(
            {
                **_product_head(product, received_qty),
                "expired_on_shelf_quantity": expired_qty,
                "disposed_quantity": binned_qty,
                "waste_quantity": waste_qty,
                "waste_value_cents": value_cents,
                "batches_awaiting_disposal": awaiting,
                "batches_disposed": binned_batches,
                "waste_events": waste_events,
                "disposal_handling_cents": handling_cents,
                "waste_total_cents": waste_total,
                "unpriced_waste_quantity": _unpriced_quantity(waste_qty, unit_tariff),
                "unpriced_waste_events": _unpriced_count(waste_events, disposal_tariff),
                "waste_share_percent": _percent_of(waste_qty, received_qty),
                "waste_cents_per_received_unit": _bench_rate(
                    float(waste_total) if waste_total is not None else None, received_qty
                ),
                "mean_waste_quantity_per_waste_batch": _average_of(waste_batch_qtys, 6),
                "median_waste_quantity_per_waste_batch": _middle_of(waste_batch_qtys, 6),
                "mean_days_past_expiry": _average_of(overdue_days),
                "median_days_past_expiry": _middle_of(overdue_days),
            }
        )
    return _ranked_by_money(rows, "waste_total_cents", "product_code")


def cabinet_occupancy_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    cabinet_cents_per_batch_day: Tariff = None,
    cabinet_value_cents_per_unit: Tariff = None,
) -> list[dict[str, object]]:
    """Each cabinet as rented space: batch-days, value, commitment.

    Occupancy counts batches still on the shelf, quarantined
    included, receipt to today.  Every declared zone is named even
    when empty, with a per-day rate of ``None`` at zero batch-days.
    Commitment adds occupancy to the value sitting there.
    """
    day_tariff = _caller_cents("cabinet_cents_per_batch_day", cabinet_cents_per_batch_day)
    unit_tariff = _caller_cents("cabinet_value_cents_per_unit", cabinet_value_cents_per_unit)
    cabinet_day = validation.resolve_today(today)
    products, by_id, batches = _catalogue(store)
    rows: list[dict[str, object]] = []
    for zone in declarations.CHEMICAL_STORAGE_ZONES:
        zone_products = [product for product in products if product.storage_zone == zone]
        shelved = [
            batch
            for batch in batches
            if by_id[batch.product_id].storage_zone == zone and batch.status in _ON_SHELF_STATUSES
        ]
        batch_days = sum(_held_days(batch, cabinet_day) or 0 for batch in shelved)
        occupancy_cents = _flat_cents_for(batch_days, day_tariff)
        remaining_pairs = [
            (by_id[batch.product_id].unit, batch.quantity_remaining) for batch in shelved
        ]
        shelf_cents = _priced_pairs(remaining_pairs, unit_tariff)
        days_held = [float(_held_days(batch, cabinet_day) or 0) for batch in shelved]
        longest = max(shelved, key=lambda batch: _held_days(batch, cabinet_day) or 0, default=None)
        rows.append(
            {
                "storage_zone": zone,
                "active_products": sum(1 for p in zone_products if not p.withdrawn),
                "withdrawn_products": sum(1 for p in zone_products if p.withdrawn),
                "batches_on_shelf": len(shelved),
                "batch_days_held": batch_days,
                "occupancy_cents": occupancy_cents,
                "unpriced_batch_days": _unpriced_count(batch_days, day_tariff),
                "remaining_quantity_by_unit": _quantities_by_unit(remaining_pairs),
                "shelf_value_cents": shelf_cents,
                "unpriced_remaining_by_unit": (
                    _quantities_by_unit(remaining_pairs) if unit_tariff is None else {}
                ),
                "cabinet_commitment_cents": _all_legs([occupancy_cents, shelf_cents]),
                "occupancy_cents_per_batch_day": _bench_rate(
                    float(occupancy_cents) if occupancy_cents is not None else None,
                    float(batch_days),
                ),
                "mean_days_held": _average_of(days_held),
                "median_days_held": _middle_of(days_held),
                "longest_held_batch_code": longest.code if longest else None,
                "longest_held_days": _held_days(longest, cabinet_day) if longest else None,
            }
        )
    return _ranked_by_money(rows, "cabinet_commitment_cents", "storage_zone")


def quarantine_hold_cost(
    store: Store,
    *,
    today: datetime.date | None = None,
    hold_value_cents_per_unit: Tariff = None,
    hold_review_cents_per_batch: Tariff = None,
) -> list[dict[str, object]]:
    """Money paused in quarantine, per product holding a lot.

    Only products with a batch on hold appear.  Tied-up value and
    review handling add while both are priced.  No quarantine start
    date is recorded, so no per-day cost is invented; the expiry
    clock on held lots is stated instead.
    """
    unit_tariff = _caller_cents("hold_value_cents_per_unit", hold_value_cents_per_unit)
    review_tariff = _caller_cents("hold_review_cents_per_batch", hold_review_cents_per_batch)
    hold_day = validation.resolve_today(today)
    products, _by_id, batches = _catalogue(store)
    grouped = _batches_grouped(batches)
    rows: list[dict[str, object]] = []
    for product in products:
        held_batches = [
            batch for batch in grouped.get(product.id, []) if batch.status == "quarantined"
        ]
        if not held_batches:
            continue
        held_qty = round(sum(batch.quantity_remaining for batch in held_batches), 6)
        tied_cents = _cents_for(held_qty, unit_tariff)
        review_cents = _flat_cents_for(len(held_batches), review_tariff)
        hold_total = _all_legs([tied_cents, review_cents])
        expiry_gaps = [float((batch.expiry_date - hold_day).days) for batch in held_batches]
        rows.append(
            {
                "product_id": product.id,
                "product_code": product.code,
                "unit": product.unit,
                "hazard_class": product.hazard_class,
                "quarantined_batches": len(held_batches),
                "quarantined_quantity": held_qty,
                "tied_up_value_cents": tied_cents,
                "review_handling_cents": review_cents,
                "hold_total_cents": hold_total,
                "unpriced_quarantined_quantity": _unpriced_quantity(held_qty, unit_tariff),
                "unpriced_review_batches": _unpriced_count(len(held_batches), review_tariff),
                "expired_while_held_batches": sum(
                    1 for batch in held_batches if chemicals.is_expired(batch, hold_day)
                ),
                "expired_while_held_quantity": round(
                    sum(
                        batch.quantity_remaining
                        for batch in held_batches
                        if chemicals.is_expired(batch, hold_day)
                    ),
                    6,
                ),
                "mean_days_to_expiry": _average_of(expiry_gaps),
                "median_days_to_expiry": _middle_of(expiry_gaps),
                "soonest_held_expiry": min(b.expiry_date for b in held_batches).isoformat(),
                "hold_cents_per_quarantined_unit": _bench_rate(
                    float(hold_total) if hold_total is not None else None, held_qty
                ),
            }
        )
    return _ranked_by_money(rows, "hold_total_cents", "product_code")


def reorder_exposure(
    store: Store,
    *,
    today: datetime.date | None = None,
    restock_cents_per_unit: Tariff = None,
    restock_handling_cents_per_order: Tariff = None,
) -> list[dict[str, object]]:
    """What restoring cover to the reorder level would cost.

    Only active products with a stated reorder level appear: zero
    means nobody set a threshold, and pricing a shortfall against
    an unstated threshold would invent one.  Cover counts fresh
    usable stock alone; expired and quarantined remainders are
    named beside it because they must not silence the order.  One
    handling leg attaches at or below the level, thinnest first.
    """
    unit_tariff = _caller_cents("restock_cents_per_unit", restock_cents_per_unit)
    order_tariff = _caller_cents(
        "restock_handling_cents_per_order", restock_handling_cents_per_order
    )
    reorder_day = validation.resolve_today(today)
    products, _by_id, batches = _catalogue(store)
    grouped = _batches_grouped(batches)
    rows: list[dict[str, object]] = []
    for product in products:
        if product.withdrawn or product.reorder_level <= 0:
            continue
        fates = [_fate_of(batch, reorder_day) for batch in grouped.get(product.id, [])]
        fresh_qty = round(sum(fate.shelf_fresh for fate in fates), 6)
        shortfall = round(max(0.0, product.reorder_level - fresh_qty), 6)
        orders_needed = int(fresh_qty <= product.reorder_level)
        restock_cents = _cents_for(shortfall, unit_tariff)
        handling_cents = _flat_cents_for(orders_needed, order_tariff)
        exposure_total = _all_legs([restock_cents, handling_cents])
        rows.append(
            {
                "product_id": product.id,
                "product_code": product.code,
                "unit": product.unit,
                "fresh_quantity": fresh_qty,
                "reorder_level": product.reorder_level,
                "shortfall_quantity": shortfall,
                "cover_percent": _percent_of(fresh_qty, product.reorder_level),
                "orders_needed": orders_needed,
                "restock_value_cents": restock_cents,
                "order_handling_cents": handling_cents,
                "exposure_total_cents": exposure_total,
                "unpriced_shortfall_quantity": _unpriced_quantity(shortfall, unit_tariff),
                "unpriced_orders": _unpriced_count(orders_needed, order_tariff),
                "exposure_cents_per_shortfall_unit": _bench_rate(
                    float(exposure_total) if exposure_total is not None else None, shortfall
                ),
                "expired_not_cover_quantity": round(sum(fate.shelf_expired for fate in fates), 6),
                "quarantined_not_cover_quantity": round(
                    sum(fate.held_quarantine for fate in fates), 6
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            float(str(row["cover_percent"])) if row["cover_percent"] is not None else 0.0,
            str(row["product_code"]),
        )
    )
    return rows


def draw_economics(
    store: Store,
    *,
    today: datetime.date | None = None,
    drawn_value_cents_per_unit: Tariff = None,
) -> list[dict[str, object]]:
    """Bench consumption priced, with the stale-bottle tail named.

    Drawn quantity is what left the bottles for bench work; the
    register dates the opening but not each draw, so consumption
    is priced without pretending to date the spend.  Opened lots
    still sitting past the stale threshold carry a separate value:
    reagent whose seal broke long ago is the likeliest next waste,
    priced while planning the run that finishes it is still cheap.
    """
    unit_tariff = _caller_cents("drawn_value_cents_per_unit", drawn_value_cents_per_unit)
    draw_day = validation.resolve_today(today)
    products, _by_id, batches = _catalogue(store)
    grouped = _batches_grouped(batches)
    rows: list[dict[str, object]] = []
    for product in products:
        own = grouped.get(product.id, [])
        fates = [_fate_of(batch, draw_day) for batch in own]
        drawn_qty = round(sum(fate.bench_drawn for fate in fates), 6)
        received_qty = round(sum(batch.quantity_received for batch in own), 6)
        drawn_cents = _cents_for(drawn_qty, unit_tariff)
        opened_batches = [batch for batch in own if batch.status == "opened"]
        stale_batches = [
            batch
            for batch in opened_batches
            if batch.opened_date is not None
            and (draw_day - batch.opened_date).days > declarations.CHEMICAL_OPENED_STALE_DAYS
        ]
        stale_qty = round(sum(batch.quantity_remaining for batch in stale_batches), 6)
        opening_lags = [
            float((batch.opened_date - batch.received_date).days)
            for batch in own
            if batch.opened_date is not None
        ]
        rows.append(
            {
                **_product_head(product, received_qty),
                "drawn_quantity": drawn_qty,
                "drawn_value_cents": drawn_cents,
                "unpriced_drawn_quantity": _unpriced_quantity(drawn_qty, unit_tariff),
                "drawn_share_percent": _percent_of(drawn_qty, received_qty),
                "batches_on_record": len(own),
                "depleted_batches": sum(1 for b in own if b.status == "depleted"),
                "opened_batches": len(opened_batches),
                "mean_drawn_per_batch": _average_of([f.bench_drawn for f in fates], 6),
                "median_drawn_per_batch": _middle_of([f.bench_drawn for f in fates], 6),
                "drawn_cents_per_batch": _bench_rate(
                    float(drawn_cents) if drawn_cents is not None else None, float(len(own))
                ),
                "mean_days_receipt_to_opening": _average_of(opening_lags),
                "stale_opened_batches": len(stale_batches),
                "stale_remaining_quantity": stale_qty,
                "stale_value_cents": _cents_for(stale_qty, unit_tariff),
                "unpriced_stale_quantity": _unpriced_quantity(stale_qty, unit_tariff),
            }
        )
    return _ranked_by_money(rows, "drawn_value_cents", "product_code")


def _row_total(rows: list[dict[str, object]], key: str, priced: bool) -> int | None:
    """Sum one money column, None while any tariff behind it is unstated."""
    if not priced:
        return None
    return sum(int(str(row[key])) for row in rows if row[key] is not None)


def economics_overview(
    store: Store,
    *,
    today: datetime.date | None = None,
    overview_value_cents_per_unit: Tariff = None,
    overview_disposal_cents_per_batch: Tariff = None,
    overview_storage_cents_per_batch_day: Tariff = None,
    overview_review_cents_per_batch: Tariff = None,
    overview_restock_handling_cents_per_order: Tariff = None,
) -> dict[str, object]:
    """The chemical store's money on one page, legs kept apart.

    Totals are composed from the shelf, waste, cabinet, hold,
    reorder, and draw reports at the same tariffs, so the overview
    cannot disagree with the detail.  No grand total is offered:
    fate values rebuild what was received, while storage, handling,
    review, and reorder costs sit around that stock.
    """
    unit_tariff = _caller_cents("overview_value_cents_per_unit", overview_value_cents_per_unit)
    disposal_tariff = _caller_cents(
        "overview_disposal_cents_per_batch", overview_disposal_cents_per_batch
    )
    day_tariff = _caller_cents(
        "overview_storage_cents_per_batch_day", overview_storage_cents_per_batch_day
    )
    review_tariff = _caller_cents(
        "overview_review_cents_per_batch", overview_review_cents_per_batch
    )
    order_tariff = _caller_cents(
        "overview_restock_handling_cents_per_order", overview_restock_handling_cents_per_order
    )
    overview_day = validation.resolve_today(today)
    products, by_id, batches = _catalogue(store)
    shelf_rows = shelf_valuation(store, today=overview_day, shelf_value_cents_per_unit=unit_tariff)
    waste_rows = expiry_waste_cost(
        store,
        today=overview_day,
        waste_value_cents_per_unit=unit_tariff,
        waste_disposal_cents_per_batch=disposal_tariff,
    )
    cabinet_rows = cabinet_occupancy_cost(
        store,
        today=overview_day,
        cabinet_cents_per_batch_day=day_tariff,
        cabinet_value_cents_per_unit=unit_tariff,
    )
    hold_rows = quarantine_hold_cost(
        store,
        today=overview_day,
        hold_value_cents_per_unit=unit_tariff,
        hold_review_cents_per_batch=review_tariff,
    )
    reorder_rows = reorder_exposure(
        store,
        today=overview_day,
        restock_cents_per_unit=unit_tariff,
        restock_handling_cents_per_order=order_tariff,
    )
    draw_rows = draw_economics(store, today=overview_day, drawn_value_cents_per_unit=unit_tariff)
    fate_pairs: dict[str, list[tuple[str, float]]] = {
        "drawn": [],
        "fresh": [],
        "expired": [],
        "quarantined": [],
        "disposed": [],
    }
    for batch in batches:
        fate = _fate_of(batch, overview_day)
        unit = by_id[batch.product_id].unit
        fate_pairs["drawn"].append((unit, fate.bench_drawn))
        fate_pairs["fresh"].append((unit, fate.shelf_fresh))
        fate_pairs["expired"].append((unit, fate.shelf_expired))
        fate_pairs["quarantined"].append((unit, fate.held_quarantine))
        fate_pairs["disposed"].append((unit, fate.binned_disposal))
    unpriced_legs: list[dict[str, object]] = []
    if unit_tariff is None:
        unpriced_legs.append(
            {
                "leg": "reagent_value",
                "unpriced_quantity_by_unit": {
                    name: _quantities_by_unit(pairs) for name, pairs in fate_pairs.items()
                },
            }
        )
    if disposal_tariff is None:
        unpriced_legs.append(
            {
                "leg": "disposal_handling",
                "unpriced_waste_events": sum(
                    int(str(row["unpriced_waste_events"])) for row in waste_rows
                ),
            }
        )
    if day_tariff is None:
        unpriced_legs.append(
            {
                "leg": "cabinet_occupancy",
                "unpriced_batch_days": sum(
                    int(str(row["unpriced_batch_days"])) for row in cabinet_rows
                ),
            }
        )
    if review_tariff is None:
        unpriced_legs.append(
            {
                "leg": "quarantine_review",
                "unpriced_review_batches": sum(
                    int(str(row["unpriced_review_batches"])) for row in hold_rows
                ),
            }
        )
    if order_tariff is None:
        unpriced_legs.append(
            {
                "leg": "reorder_handling",
                "unpriced_orders": sum(int(str(row["unpriced_orders"])) for row in reorder_rows),
            }
        )
    return {
        "as_of": overview_day.isoformat(),
        "products": len(products),
        "batches": len(batches),
        "batches_on_shelf": sum(1 for b in batches if b.status in _ON_SHELF_STATUSES),
        "expired_batches_on_shelf": sum(
            1 for b in batches if b.usable and chemicals.is_expired(b, overview_day)
        ),
        "quarantined_batches": sum(1 for b in batches if b.status == "quarantined"),
        "products_below_reorder": sum(1 for row in reorder_rows if int(str(row["orders_needed"]))),
        "fate_quantity_by_unit": {
            name: _quantities_by_unit(pairs) for name, pairs in fate_pairs.items()
        },
        "fresh_value_cents": _row_total(shelf_rows, "fresh_value_cents", unit_tariff is not None),
        "expired_value_cents": _row_total(
            shelf_rows, "expired_value_cents", unit_tariff is not None
        ),
        "quarantined_value_cents": _row_total(
            shelf_rows, "quarantined_value_cents", unit_tariff is not None
        ),
        "shelf_value_cents": _row_total(shelf_rows, "shelf_value_cents", unit_tariff is not None),
        "drawn_value_cents": _row_total(draw_rows, "drawn_value_cents", unit_tariff is not None),
        "waste_total_cents": _row_total(
            waste_rows,
            "waste_total_cents",
            unit_tariff is not None and disposal_tariff is not None,
        ),
        "disposal_handling_cents": _row_total(
            waste_rows, "disposal_handling_cents", disposal_tariff is not None
        ),
        "cabinet_occupancy_cents": _row_total(
            cabinet_rows, "occupancy_cents", day_tariff is not None
        ),
        "quarantine_hold_total_cents": _row_total(
            hold_rows,
            "hold_total_cents",
            unit_tariff is not None and review_tariff is not None,
        ),
        "reorder_exposure_cents": _row_total(
            reorder_rows,
            "exposure_total_cents",
            unit_tariff is not None and order_tariff is not None,
        ),
        "batch_days_held": sum(int(str(row["batch_days_held"])) for row in cabinet_rows),
        "unpriced_legs": unpriced_legs,
        "mean_shelf_life_days": _average_of([float(b.shelf_life_days) for b in batches]),
        "median_shelf_life_days": _middle_of([float(b.shelf_life_days) for b in batches]),
        "mean_days_to_expiry_on_shelf": _average_of(
            [
                float((batch.expiry_date - overview_day).days)
                for batch in batches
                if batch.status in _ON_SHELF_STATUSES
            ]
        ),
        "additivity_note": (
            "fresh, expired, quarantined, disposed, and drawn value rebuild "
            "received value; storage, disposal handling, quarantine review, "
            "and reorder exposure are costs around that stock and must not "
            "be added to it"
        ),
    }


__all__ = [
    "Tariff",
    "batch_fate_ledger",
    "cabinet_occupancy_cost",
    "draw_economics",
    "economics_overview",
    "expiry_waste_cost",
    "quarantine_hold_cost",
    "reorder_exposure",
    "shelf_valuation",
]
