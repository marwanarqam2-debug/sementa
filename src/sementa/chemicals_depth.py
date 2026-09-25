"""Chemical store depth: briefings, product quality, and previews.

The reports count bottles; this module judges the shelf. A
briefing translates expiry queues and low stock into sentences a
lab manager can repeat in a meeting, with the next action named.
Product quality grades how well one reagent's house is kept --
nothing expired within reach, cover above the reorder level, an
SDS reference on file -- because a store that cannot keep its
own dates will not persuade an auditor it kept the seed's.
Previews rehearse the two gated moves, consuming and disposing,
naming every blocker before the bench commits to the attempt.

Quality grading in practice:

- Grade products that still demand action: active products, plus
  withdrawn ones still holding usable stock. A withdrawn product
  with a clear shelf is history, and grading history teaches
  nothing.
- Expired batches within reach cost most, because the failure
  mode is somebody picking the bottle up.
- Expiring soon and low stock cost separately: one is a use-it
  or lose-it problem, the other an ordering problem, and the
  phone calls differ.
- Missing paperwork costs a little every time. An SDS reference
  nobody recorded is a spill nobody can look up.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never a difference of opinion.
"""

import datetime

from sementa import (
    chemicals,
    chemicals_guidance,
    chemicals_reports,
    declarations,
    guidance,
    validation,
)
from sementa.store import Store

# Guidance words live in chemicals_guidance; accessors re-exported
# here because the CLI asks the depth module, as other domains do.
checklist = chemicals_guidance.checklist
glossary = chemicals_guidance.glossary
frequently_asked = chemicals_guidance.frequently_asked


def _shelf_reading(expired: int, expiring: int, low: int, quarantined: int) -> str:
    """The one-sentence version of the chemical store's position."""
    if expired == 0 and expiring == 0 and low == 0 and quarantined == 0:
        return "no expired, expiring, low, or quarantined stock; the store is current"
    if expired:
        return (
            f"{expired} expired batch(es) still sit in the store; clear those"
            " cabinets before any bench work draws from them by mistake"
        )
    if low:
        return (
            f"{low} product(s) are at or below reorder level; order those"
            " first, they are the bench stoppages already scheduled"
        )
    if expiring:
        return (
            f"{expiring} usable batch(es) expire inside the warning window;"
            " plan bench work to use them or reorder around them"
        )
    return f"{quarantined} batch(es) held in quarantine; review each hold to a decision"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The chemical store as the lab manager reads it."""
    as_of = validation.resolve_today(today)
    expired = chemicals_reports.expired_in_stock(store, today=as_of)
    expiring = chemicals_reports.expiring_soon_queue(store, today=as_of)
    low = chemicals_reports.low_stock_products(store, today=as_of)
    quarantined = chemicals_reports.quarantined_batches(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _shelf_reading(len(expired), len(expiring), len(low), len(quarantined)),
        "expired_batches": len(expired),
        "expiring_soon_batches": len(expiring),
        "low_stock_products": [row["product_code"] for row in low],
        "quarantined_batches": [row["code"] for row in quarantined],
        "next_expiries": expiring[:5],
        "consumption_leaders": chemicals_reports.consumption_by_product(store)[:5],
        "inventory": chemicals_reports.hazard_zone_inventory(store),
    }


def product_briefing(
    store: Store, product_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One product's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = chemicals_reports.product_summary(store, product_id, today=as_of)
    product = chemicals.get_product(store, product_id)
    usable = float(str(summary["usable_quantity"]))
    expired = int(str(summary["expired_batches"]))
    if product.withdrawn:
        reading = f"withdrawn ({product.withdrawn_reason}); " + (
            f"{usable} {product.unit} usable stock still to clear"
            if usable > 0
            else "shelf clear, record kept for history"
        )
    elif expired:
        reading = (
            f"{expired} expired batch(es) still on the shelf;"
            " dispose of them before the next bench run"
        )
    elif summary["low_stock"]:
        reading = (
            f"usable stock {usable} {product.unit} at or below reorder"
            f" level {product.reorder_level}; order now"
        )
    elif summary["next_expiry"] is not None:
        reading = (
            f"{usable} {product.unit} usable in {product.storage_zone};"
            f" next expiry {summary['next_expiry']}"
            f" ({summary['days_to_next_expiry']} days)"
        )
    else:
        reading = f"active with no usable stock in {product.storage_zone}"
    return {**summary, "reading": reading}


def product_quality(
    store: Store, product_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one product that still demands action."""
    as_of = validation.resolve_today(today)
    product = chemicals.get_product(store, product_id)
    batches = chemicals.product_batches(store, product_id)
    summary = chemicals_reports.product_summary(store, product_id, today=as_of)
    grade = guidance.Deductions()
    expired = int(str(summary["expired_batches"]))
    grade.deduct(
        15.0 * expired,
        f"{expired} expired batch(es) still within reach of the bench",
        when=bool(expired),
    )
    usable = float(str(summary["usable_quantity"]))
    grade.deduct_all(
        (
            (
                20.0,
                f"withdrawn product still holding {usable} {product.unit} usable stock",
                product.withdrawn and usable > 0,
            ),
            (
                15.0,
                f"usable stock {usable} {product.unit} at or below reorder"
                f" level {product.reorder_level}",
                bool(summary["low_stock"]),
            ),
        )
    )
    expiring = int(str(summary["expiring_soon_batches"]))
    grade.deduct(
        5.0 * expiring,
        f"{expiring} usable batch(es) expiring inside"
        f" {declarations.CHEMICAL_EXPIRY_WARNING_DAYS} days",
        when=bool(expiring),
    )
    held = [batch for batch in batches if batch.status == "quarantined"]
    grade.deduct(
        8.0 * len(held),
        f"{len(held)} batch(es) held in quarantine awaiting a decision",
        when=bool(held),
    )
    stale_open = [
        batch
        for batch in batches
        if batch.status == "opened"
        and batch.opened_date is not None
        and (as_of - batch.opened_date).days > declarations.CHEMICAL_OPENED_STALE_DAYS
    ]
    grade.deduct_all(
        (
            (
                6.0 * len(stale_open),
                f"{len(stale_open)} opened batch(es) on the bench over"
                f" {declarations.CHEMICAL_OPENED_STALE_DAYS} days",
                bool(stale_open),
            ),
            (
                10.0,
                "hazardous product without an SDS reference on file",
                product.hazard_class != "none" and not product.sds_reference,
            ),
            (
                5.0,
                "no CAS number recorded; identity rests on the name alone",
                not product.cas_number,
            ),
            (
                5.0,
                "active product with no batches ever received",
                product.status == "active" and not batches,
            ),
            (
                3.0,
                "no notes; grade, supplier, and bench quirks unrecorded",
                not product.notes,
            ),
        )
    )
    return grade.payload(
        "product_code",
        product.code,
        status=product.status,
        hazard_class=product.hazard_class,
        storage_zone=product.storage_zone,
        usable_quantity=usable,
        unit=product.unit,
        expired_batches=expired,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every product still demanding action, worst first: the call list."""
    demanding = [
        product
        for product in chemicals.list_products(store, limit=10000)
        if product.status == "active" or chemicals.usable_quantity(store, product.id) > 0
    ]
    return guidance.portfolio(store, demanding, product_quality, today=today)


def consume_preview(
    store: Store,
    batch_id: int,
    *,
    amount: float,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a draw would land, and what stands in its way."""
    as_of = validation.resolve_today(today)
    batch = chemicals.get_batch(store, batch_id)
    product = chemicals.get_product(store, batch.product_id)
    drawn = validation.require_number("amount", amount, minimum=0.0, maximum=1000000.0)
    blockers = chemicals.consume_blockers(store, batch_id, amount=drawn, today=as_of)
    remaining_after = round(batch.quantity_remaining - drawn, 6)
    return {
        "batch_code": batch.code,
        "product_code": product.code,
        "status": batch.status,
        "unit": product.unit,
        "amount": drawn,
        "quantity_remaining": batch.quantity_remaining,
        "remaining_after": remaining_after if not blockers else None,
        "would_deplete": not blockers and remaining_after <= 0,
        "ready": not blockers,
        "blockers": blockers,
        "days_to_expiry": (batch.expiry_date - as_of).days,
    }


def dispose_preview(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether a write-off would land, eligibility checked in advance."""
    as_of = validation.resolve_today(today)
    batch = chemicals.get_batch(store, batch_id)
    product = chemicals.get_product(store, batch.product_id)
    blockers = chemicals.dispose_blockers(store, batch_id, today=as_of)
    return {
        "batch_code": batch.code,
        "product_code": product.code,
        "status": batch.status,
        "unit": product.unit,
        "quantity_remaining": batch.quantity_remaining,
        "expiry_date": batch.expiry_date.isoformat(),
        "expired": chemicals.is_expired(batch, as_of),
        "days_to_expiry": (batch.expiry_date - as_of).days,
        "quarantine_reason": batch.quarantine_reason or None,
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the chemical store reports."""
    return {
        "expiry_warning_days": declarations.CHEMICAL_EXPIRY_WARNING_DAYS,
        "opened_stale_days": declarations.CHEMICAL_OPENED_STALE_DAYS,
        "usable_batch_statuses": list(declarations.CHEMICAL_USABLE_BATCH_STATUSES),
        "required_zone": dict(declarations.CHEMICAL_REQUIRED_ZONE),
        "thresholds": {
            "expired": "expiry date before today; expiring today still usable",
            "low_stock": "usable quantity at or below a stated reorder level",
            "usable": "in-stock plus opened batches, quarantine excluded",
            "consumption": "received minus remaining, disposed waste beside it",
            "queue_order": "soonest expiry first, hazard worst first on ties",
        },
        "notes": [
            "Flammables and corrosives each have one lawful cabinet.",
            "Consumption requires an opened batch; seals are evidence.",
            "Expired stock is disposed of, never opened or drawn from.",
            "Quarantine is a hold with a reason, not a verdict.",
            "Release returns a lot to stock; re-opening is recorded.",
            "Disposal is for expired or quarantined batches only.",
            "Drawing the last of a bottle depletes it in the same move.",
            "Withdrawn products take no stock and feed no bench work.",
            "A CAS number may be absent, never malformed.",
            "Reorder cover excludes quarantined quantity on purpose.",
            "Quantities never sum across products; units differ.",
            "Disposed remainder is waste evidence, not bench usage.",
            "Oldest usable lot opens first; rotation by reaching.",
            "Opened dates are the first seal-break, kept through holds.",
            "Missing SDS references are spill lookups nobody can make.",
            "Previews name blockers with the operations' own logic.",
            "Short-dated deliveries are refused at the door.",
            "Grade and concentration are checked against bench need.",
            "Unlabelled bottles never reach a cabinet.",
            "Cold-chain indicators are read before shelving.",
            "Lot references match delivery notes exactly.",
            "New substances register before first shelving.",
            "Reorder levels follow measured bench consumption.",
            "Acids and bases separate within their cabinet.",
            "Oxidisers stay away from flammables and organics.",
            "Desiccator seals and indicators are checked weekly.",
            "Cold-room temperatures log with chemical checks.",
            "Decanted bottles copy expiry from the parent lot.",
            "Glass never stores above eye level.",
            "SDS is read before first use of a substance.",
            "Hygroscopic reagents reseal quickly after weighing.",
            "Draws record the same day, never from memory.",
            "Unused reagent never returns to its bottle.",
            "Changed appearance or smell triggers quarantine.",
            "Opened lots finish before sealed ones open.",
            "Spills follow the SDS route and get recorded.",
            "Expiring queues sort by days remaining weekly.",
            "Short-dated lots are offered to other benches.",
            "Opened reagents age faster than sealed stock.",
            "Expiry is never extended by relabelling.",
            "Horizon quarters inform annual ordering budgets.",
            "Expired stock sits separate and clearly labelled.",
            "Holds name who placed them and why.",
            "Recalled lots follow supplier guidance promptly.",
            "Waste never pours to drain unless SDS allows.",
            "Stocktakes count by cabinet, reconcile by product.",
            "Cover multiples below one reach management.",
            "Missing bottles are chased before records adjust.",
            "Peroxide formers carry test dates beside expiry dates.",
            "Cold bottles equilibrate sealed to prevent condensation.",
            "Flash point, not smell, judges flammability risk.",
            "Glove choice follows breakthrough time, not habit.",
            "Bonding prevents static ignition during solvent dispensing.",
            "Certificates of analysis must name the delivered lot.",
            "Retain samples never count as usable bench cover.",
            "Bulged containers are isolated, never opened to inspect.",
            "Waste labels carry contents, hazards, accumulation date.",
            "Controlled precursors reconcile against signed usage logs.",
        ],
    }


__all__ = [
    "briefing",
    "checklist",
    "consume_preview",
    "dispose_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "product_briefing",
    "product_quality",
]
