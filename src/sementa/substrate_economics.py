"""Substrate economics: pricing media the register never priced.

The substrate register records litres, proportions, and dates, but
no money: an ingredient lot knows its volume and expiry, not what
the bale cost.  This module therefore takes its prices from the
caller -- a price book mapping ingredient kind to cents per litre
-- and is explicit about the seam.  An ingredient missing from
the book is reported as unpriced and every total it touches is
either ``None`` or carries a priced-coverage percentage; a silent
zero would make peat look free and every recipe containing it
look cheap.  Volumes and rates that need no prices (yield,
fulfilment) are computed from the register alone.
"""

import collections
import datetime
import statistics
import typing

from sementa import declarations, substrate, validation
from sementa.errors import ValidationError
from sementa.store import Store

Row = dict[str, object]
PriceBook = typing.Mapping[str, float]


def _checked_prices(prices: PriceBook) -> dict[str, float]:
    """Validate a caller price book: known kinds, non-negative cents."""
    book: dict[str, float] = {}
    for kind, cents in prices.items():
        if kind not in declarations.SUBSTRATE_INGREDIENT_KINDS:
            raise ValidationError(f"unknown ingredient kind in price book: {kind}")
        value = float(cents)
        if value < 0:
            raise ValidationError(
                f"price for {kind} is {value} cents per litre; prices " "must not be negative"
            )
        book[kind] = value
    return book


def _pct(part: float, whole: float) -> float | None:
    """One-decimal percentage, None when the whole is empty."""
    return validation.percent(part, whole)


def _per(numerator: float, denominator: float, digits: int = 2) -> float | None:
    """A unit rate, or None over a zero denominator."""
    return round(numerator / denominator, digits) if denominator else None


def _value_cents(litres: float, price: float | None) -> int | None:
    """Value of a volume at a maybe-missing price, in whole cents."""
    return None if price is None else round(litres * price)


def _components_by_recipe(store: Store) -> dict[int, list[substrate.RecipeComponent]]:
    """Recipe components grouped once, instead of per-recipe queries."""
    grouped: dict[int, list[substrate.RecipeComponent]] = collections.defaultdict(list)
    for component in substrate.list_components(store, limit=10000):
        grouped[component.recipe_id].append(component)
    return grouped


def _recipe_unit_cost(
    components: list[substrate.RecipeComponent], book: dict[str, float]
) -> tuple[float | None, float, list[str]]:
    """Cents per litre of mix, priced coverage percent, unpriced kinds.

    The unit cost is ``None`` unless every component is priced:
    a part-priced recipe costed as if the rest were free would
    win every comparison it entered.  Coverage is the share of
    the recipe's stated proportion that carries a price.
    """
    total_proportion = sum(item.proportion_percent for item in components)
    priced_proportion = sum(
        item.proportion_percent for item in components if item.ingredient_kind in book
    )
    unpriced = sorted(
        {item.ingredient_kind for item in components if item.ingredient_kind not in book}
    )
    coverage = _pct(priced_proportion, total_proportion) or 0.0
    if unpriced or not components:
        return None, coverage, unpriced
    unit = sum(item.proportion_percent / 100.0 * book[item.ingredient_kind] for item in components)
    return round(unit, 4), coverage, unpriced


def recipe_cost_per_litre(
    store: Store, prices: PriceBook, *, include_retired: bool = False, batch_litres: float = 1000.0
) -> list[Row]:
    """What a litre of each recipe costs, ingredient by ingredient.

    ``cost_cents_per_litre`` follows the proportions as stated;
    ``normalised_cents_per_litre`` rescales them to sum to a
    hundred, which matters for a draft still short of a full mix
    -- the two agree on any activated recipe.  The breakdown
    names each ingredient's contribution and share, and the
    dominant ingredient is the one whose price the recipe is
    hostage to.  Unpriced recipes sort last with their missing
    kinds named, never first with a flattering zero.
    """
    if batch_litres <= 0:
        raise ValidationError(f"batch_litres {batch_litres} must be positive")
    book = _checked_prices(prices)
    components = _components_by_recipe(store)
    batches = substrate.list_batches(store, limit=10000)
    mixed_volume: dict[int, float] = collections.defaultdict(float)
    batch_count: collections.Counter[int] = collections.Counter()
    for batch in batches:
        mixed_volume[batch.recipe_id] += batch.volume_litres
        batch_count[batch.recipe_id] += 1
    rows: list[Row] = []
    for recipe in substrate.list_recipes(store, limit=10000):
        if recipe.status == "retired" and not include_retired:
            continue
        parts = components.get(recipe.id, [])
        unit, coverage, unpriced = _recipe_unit_cost(parts, book)
        proportion_total = round(sum(item.proportion_percent for item in parts), 2)
        breakdown: list[Row] = []
        for item in parts:
            price = book.get(item.ingredient_kind)
            contribution = (
                round(item.proportion_percent / 100.0 * price, 4) if price is not None else None
            )
            breakdown.append(
                {
                    "ingredient_kind": item.ingredient_kind,
                    "proportion_percent": item.proportion_percent,
                    "price_cents_per_litre": price,
                    "contribution_cents_per_litre": contribution,
                    "cost_share_percent": (
                        _pct(contribution, unit) if contribution is not None and unit else None
                    ),
                }
            )
        breakdown.sort(
            key=lambda row: -(
                float(str(row["contribution_cents_per_litre"]))
                if row["contribution_cents_per_litre"] is not None
                else -1.0
            )
        )
        normalised = (
            round(unit * 100.0 / proportion_total, 4)
            if unit is not None and proportion_total
            else None
        )
        rows.append(
            {
                "recipe_code": recipe.code,
                "recipe_name": recipe.name,
                "crop_group": recipe.crop_group,
                "status": recipe.status,
                "components": len(parts),
                "proportion_total_percent": proportion_total,
                "priced_coverage_percent": coverage,
                "unpriced_ingredients": unpriced,
                "cost_cents_per_litre": unit,
                "normalised_cents_per_litre": normalised,
                "cost_cents_per_batch": (round(unit * batch_litres) if unit is not None else None),
                "batch_litres": batch_litres,
                "dominant_ingredient": (breakdown[0]["ingredient_kind"] if breakdown else None),
                "dominant_cost_share_percent": (
                    breakdown[0]["cost_share_percent"] if breakdown else None
                ),
                "batches_mixed": batch_count[recipe.id],
                "volume_mixed_litres": round(mixed_volume[recipe.id], 2),
                "historical_ingredient_cents": (
                    round(unit * mixed_volume[recipe.id]) if unit is not None else None
                ),
                "breakdown": breakdown,
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["cost_cents_per_litre"] is None,
            -(row["cost_cents_per_litre"] or 0.0),  # type: ignore[operator]
            str(row["recipe_code"]),
        ),
    )


def recipe_price_tornado(
    store: Store, prices: PriceBook, *, shock_percent: float = 10.0, recipe_code: str | None = None
) -> list[Row]:
    """Rank ingredients by what a price shock does to recipe cost.

    Each row reprices one ingredient of one recipe by the shock
    and states the new cost per litre beside the move.  Sorted by
    absolute impact, the top rows are where a supplier negotiation
    or a substitution actually pays; an ingredient at five percent
    of a mix cannot matter however volatile its price.
    """
    if shock_percent <= -100.0:
        raise ValidationError(
            f"shock_percent {shock_percent} would price an ingredient " "at or below zero"
        )
    book = _checked_prices(prices)
    components = _components_by_recipe(store)
    rows: list[Row] = []
    for recipe in substrate.list_recipes(store, limit=10000):
        if recipe_code is not None and recipe.code != recipe_code:
            continue
        parts = components.get(recipe.id, [])
        unit, _coverage, unpriced = _recipe_unit_cost(parts, book)
        if unit is None:
            continue
        for item in parts:
            contribution = item.proportion_percent / 100.0 * book[item.ingredient_kind]
            delta = contribution * shock_percent / 100.0
            rows.append(
                {
                    "recipe_code": recipe.code,
                    "ingredient_kind": item.ingredient_kind,
                    "proportion_percent": item.proportion_percent,
                    "price_cents_per_litre": book[item.ingredient_kind],
                    "shocked_price_cents_per_litre": round(
                        book[item.ingredient_kind] * (1.0 + shock_percent / 100.0), 4
                    ),
                    "base_cents_per_litre": unit,
                    "shocked_cents_per_litre": round(unit + delta, 4),
                    "delta_cents_per_litre": round(delta, 4),
                    "delta_percent_of_recipe_cost": _pct(delta, unit),
                    "unpriced_ingredients": unpriced,
                }
            )
    if recipe_code is not None and not rows:
        raise ValidationError(f"recipe {recipe_code} is unknown or not fully priced")
    return sorted(
        rows,
        key=lambda row: (
            -abs(float(str(row["delta_cents_per_litre"]))),
            str(row["recipe_code"]),
            str(row["ingredient_kind"]),
        ),
    )


def ingredient_price_exposure(
    store: Store,
    prices: PriceBook,
    *,
    today: datetime.date | None = None,
    shocks_percent: typing.Iterable[float] = (10.0, 25.0, 50.0),
) -> list[Row]:
    """Exposure to each ingredient's price: stock plus annual draw.

    Holding a cheap ingredient in bulk is not exposure; needing
    to buy a dear one every month is.  The exposure base is
    therefore usable stock value plus one year of draws at the
    recorded draw rate (total drawn litres annualised over the
    span since the first batch that drew the ingredient, floored
    at thirty days).  Each shock reprices that base.  Recipe
    dependence -- how many live recipes use the ingredient and at
    what mean proportion -- says how hard substitution would be.
    """
    ladder = sorted({float(shock) for shock in shocks_percent})
    if not ladder or ladder[0] <= -100.0:
        raise ValidationError("shocks_percent must name shocks above -100 percent")
    book = _checked_prices(prices)
    as_of = validation.resolve_today(today)
    batches = {batch.id: batch for batch in substrate.list_batches(store, limit=10000)}
    drawn: dict[str, float] = collections.defaultdict(float)
    first_draw: dict[str, datetime.date] = {}
    for draw in substrate.list_batch_ingredients(store, limit=10000):
        drawn[draw.ingredient_kind] += draw.volume_litres
        batch = batches.get(draw.batch_id)
        if batch is not None:
            known = first_draw.get(draw.ingredient_kind, batch.mixed_date)
            first_draw[draw.ingredient_kind] = min(known, batch.mixed_date)
    usable: dict[str, float] = collections.defaultdict(float)
    held: dict[str, float] = collections.defaultdict(float)
    for lot in substrate.list_lots(store, limit=10000):
        held[lot.ingredient_kind] += lot.remaining_volume_litres
        if lot.status == "available" and lot.expiry_date >= as_of:
            usable[lot.ingredient_kind] += lot.remaining_volume_litres
    live_recipes = {
        recipe.id for recipe in substrate.list_recipes(store, limit=10000) if recipe.live
    }
    proportions: dict[str, list[float]] = collections.defaultdict(list)
    for recipe_id, parts in _components_by_recipe(store).items():
        if recipe_id not in live_recipes:
            continue
        for item in parts:
            proportions[item.ingredient_kind].append(item.proportion_percent)
    kinds = sorted(set(drawn) | set(held) | set(proportions))
    provisional: list[Row] = []
    for kind in kinds:
        price = book.get(kind)
        span = 30
        if kind in first_draw:
            span = max((as_of - first_draw[kind]).days, 30)
        annual_litres = round(drawn[kind] * 365.0 / span, 2)
        stock_value = _value_cents(usable[kind], price)
        annual_spend = _value_cents(annual_litres, price)
        base = (
            stock_value + annual_spend
            if stock_value is not None and annual_spend is not None
            else None
        )
        scenarios: dict[str, Row] = {}
        for shock in ladder:
            scenarios[f"{shock:+.0f}%"] = {
                "shock_percent": shock,
                "delta_cents": (round(base * shock / 100.0) if base is not None else None),
                "exposure_cents": (
                    round(base * (1.0 + shock / 100.0)) if base is not None else None
                ),
            }
        shares = proportions.get(kind, [])
        provisional.append(
            {
                "ingredient_kind": kind,
                "price_cents_per_litre": price,
                "priced": price is not None,
                "usable_stock_litres": round(usable[kind], 2),
                "held_stock_litres": round(held[kind], 2),
                "usable_stock_cents": stock_value,
                "drawn_litres_total": round(drawn[kind], 2),
                "annualised_draw_litres": annual_litres,
                "annual_spend_cents": annual_spend,
                "exposure_base_cents": base,
                "live_recipes_using": len(shares),
                "mean_proportion_percent": (round(statistics.mean(shares), 2) if shares else None),
                "max_proportion_percent": max(shares) if shares else None,
                "scenarios": scenarios,
            }
        )
    total_base = sum(
        int(str(row["exposure_base_cents"]))
        for row in provisional
        if row["exposure_base_cents"] is not None
    )
    for row in provisional:
        base_value = row["exposure_base_cents"]
        share = _pct(float(str(base_value)), total_base) if base_value is not None else None
        row["exposure_share_percent"] = share
        row["hhi_contribution"] = round(share * share) if share is not None else None
    return sorted(
        provisional,
        key=lambda row: (
            row["exposure_base_cents"] is None,
            -(row["exposure_base_cents"] or 0),  # type: ignore[operator]
            str(row["ingredient_kind"]),
        ),
    )


def _batch_volumes(store: Store) -> dict[int, dict[str, float]]:
    """Allocation litres per batch, split by allocation status."""
    volumes: dict[int, dict[str, float]] = collections.defaultdict(
        lambda: dict.fromkeys(declarations.SUBSTRATE_ALLOCATION_STATUSES, 0.0)
    )
    for allocation in substrate.list_allocations(store, limit=10000):
        volumes[allocation.batch_id][allocation.status] = round(
            volumes[allocation.batch_id][allocation.status] + allocation.volume_litres, 2
        )
    return volumes


def batch_yield_loss(
    store: Store, prices: PriceBook | None = None, *, today: datetime.date | None = None
) -> list[Row]:
    """Where every batch's litres went: used, promised, lost, waiting.

    The four buckets never double-count.  ``used`` reached a
    bench; ``allocated`` is still promised; the unpromised
    remainder is named by the batch's standing -- ``available``
    on a ready batch, ``in_process`` while treatment or testing
    is still owed, ``at_risk`` under quarantine, and
    ``written_off`` once expired or disposed.  Yield is used over
    mixed volume; loss is written-off over mixed volume.  With a
    price book each bucket is also valued at the recipe's cost
    per litre, ``None`` where that recipe is not fully priced.
    """
    book = _checked_prices(prices) if prices is not None else {}
    as_of = validation.resolve_today(today)
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}
    components = _components_by_recipe(store)
    unit_cost: dict[int, float | None] = {}
    if prices is not None:
        for recipe_id, parts in components.items():
            unit_cost[recipe_id] = _recipe_unit_cost(parts, book)[0]
    volumes = _batch_volumes(store)
    rows: list[Row] = []
    for batch in substrate.list_batches(store, limit=10000):
        split = volumes.get(
            batch.id, dict.fromkeys(declarations.SUBSTRATE_ALLOCATION_STATUSES, 0.0)
        )
        used = split["used"]
        allocated = split["allocated"]
        unpromised = round(max(batch.volume_litres - used - allocated, 0.0), 2)
        buckets = {"available": 0.0, "in_process": 0.0, "at_risk": 0.0, "written_off": 0.0}
        if batch.status in ("expired", "disposed"):
            buckets["written_off"] = unpromised
        elif batch.status == "quarantined":
            buckets["at_risk"] = unpromised
        elif batch.status == "ready":
            buckets["available"] = unpromised
        else:
            buckets["in_process"] = unpromised
        promised_ever = round(sum(split.values()), 2)
        unit = unit_cost.get(batch.recipe_id) if prices is not None else None
        recipe = recipes.get(batch.recipe_id)
        rows.append(
            {
                "batch_code": batch.code,
                "recipe_code": recipe.code if recipe else None,
                "crop_group": recipe.crop_group if recipe else None,
                "status": batch.status,
                "mixed_date": batch.mixed_date.isoformat(),
                "expiry_date": batch.expiry_date.isoformat(),
                "age_days": (as_of - batch.mixed_date).days,
                "days_to_expiry": (batch.expiry_date - as_of).days,
                "volume_litres": batch.volume_litres,
                "used_litres": used,
                "allocated_litres": allocated,
                "returned_litres": split["returned"],
                "cancelled_litres": split["cancelled"],
                "promised_ever_litres": promised_ever,
                "available_litres": buckets["available"],
                "in_process_litres": buckets["in_process"],
                "at_risk_litres": buckets["at_risk"],
                "written_off_litres": buckets["written_off"],
                "yield_percent": _pct(used, batch.volume_litres),
                "loss_percent": _pct(buckets["written_off"], batch.volume_litres),
                "promised_share_percent": _pct(used + allocated, batch.volume_litres),
                "used_of_promised_percent": _pct(used, promised_ever),
                "recipe_cents_per_litre": unit,
                "batch_value_cents": _value_cents(batch.volume_litres, unit),
                "used_value_cents": _value_cents(used, unit),
                "written_off_value_cents": _value_cents(buckets["written_off"], unit),
                "at_risk_value_cents": _value_cents(buckets["at_risk"], unit),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            -float(str(row["loss_percent"] or 0.0)),
            -float(str(row["written_off_litres"])),
            str(row["batch_code"]),
        ),
    )


def batch_yield_by_recipe(store: Store, prices: PriceBook | None = None) -> list[Row]:
    """Yield and loss folded to recipe, volume-weighted.

    A recipe mixed in small careful batches and one mixed in a
    single huge batch can share a yield percentage with utterly
    different money behind it, so litres and value sit beside
    every rate and the worst batch is named.
    """
    per_batch = batch_yield_loss(store, prices)
    grouped: dict[str, list[Row]] = collections.defaultdict(list)
    for row in per_batch:
        grouped[str(row["recipe_code"])].append(row)
    rows: list[Row] = []
    for recipe_code, members in grouped.items():
        volume = round(sum(float(str(row["volume_litres"])) for row in members), 2)
        used = round(sum(float(str(row["used_litres"])) for row in members), 2)
        written = round(sum(float(str(row["written_off_litres"])) for row in members), 2)
        at_risk = round(sum(float(str(row["at_risk_litres"])) for row in members), 2)
        worst = max(members, key=lambda row: float(str(row["loss_percent"] or 0.0)))
        written_values = [
            int(str(row["written_off_value_cents"]))
            for row in members
            if row["written_off_value_cents"] is not None
        ]
        rows.append(
            {
                "recipe_code": recipe_code,
                "crop_group": members[0]["crop_group"],
                "batches": len(members),
                "volume_litres": volume,
                "used_litres": used,
                "written_off_litres": written,
                "at_risk_litres": at_risk,
                "available_litres": round(
                    sum(float(str(row["available_litres"])) for row in members), 2
                ),
                "yield_percent": _pct(used, volume),
                "loss_percent": _pct(written, volume),
                "written_off_value_cents": (
                    sum(written_values) if len(written_values) == len(members) else None
                ),
                "worst_batch": worst["batch_code"],
                "worst_batch_loss_percent": worst["loss_percent"],
                "ready_batches": sum(row["status"] == "ready" for row in members),
                "quarantined_batches": sum(row["status"] == "quarantined" for row in members),
            }
        )
    return sorted(
        rows, key=lambda row: (-float(str(row["loss_percent"] or 0.0)), str(row["recipe_code"]))
    )


_GROUPINGS = ("destination_kind", "destination_code", "recipe_code", "crop_group")


def allocation_fulfilment_rates(
    store: Store, *, today: datetime.date | None = None, group_by: str = "destination_kind"
) -> list[Row]:
    """How much promised media actually got used, by destination.

    Fulfilment divides by closed allocations only -- used plus
    returned plus cancelled -- because a promise still standing
    has not failed yet.  Both the volume rate and the count rate
    are stated: one large return and ten small ones are different
    conversations.  Allocations still standing past their batch's
    expiry are named separately; they are promises the calendar
    has already broken.  ``group_by`` accepts destination kind or
    code, recipe code, or crop group.
    """
    if group_by not in _GROUPINGS:
        raise ValidationError(f"group_by {group_by} must be one of {', '.join(_GROUPINGS)}")
    as_of = validation.resolve_today(today)
    batches = {batch.id: batch for batch in substrate.list_batches(store, limit=10000)}
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}

    def key_of(allocation: substrate.SubstrateAllocation) -> str:
        batch = batches.get(allocation.batch_id)
        recipe = recipes.get(batch.recipe_id) if batch else None
        values = {
            "destination_kind": allocation.destination_kind,
            "destination_code": allocation.destination_code,
            "recipe_code": recipe.code if recipe else "unknown",
            "crop_group": recipe.crop_group if recipe else "unknown",
        }
        return values[group_by]

    grouped: dict[str, list[substrate.SubstrateAllocation]] = collections.defaultdict(list)
    for allocation in substrate.list_allocations(store, limit=10000):
        grouped[key_of(allocation)].append(allocation)
    promised_total = sum(
        allocation.volume_litres for members in grouped.values() for allocation in members
    )
    rows: list[Row] = []
    for key, members in grouped.items():
        by_status: dict[str, list[substrate.SubstrateAllocation]] = collections.defaultdict(list)
        for allocation in members:
            by_status[allocation.status].append(allocation)
        litres = {
            status: round(sum(item.volume_litres for item in by_status.get(status, [])), 2)
            for status in declarations.SUBSTRATE_ALLOCATION_STATUSES
        }
        closed_litres = litres["used"] + litres["returned"] + litres["cancelled"]
        closed_count = sum(
            len(by_status.get(status, [])) for status in ("used", "returned", "cancelled")
        )
        closure_days = [
            (item.closed_date - item.allocated_date).days
            for status in ("used", "returned", "cancelled")
            for item in by_status.get(status, [])
            if item.closed_date is not None
        ]
        stranded = [
            item
            for item in by_status.get("allocated", [])
            if (batch := batches.get(item.batch_id)) is not None and batch.expiry_date < as_of
        ]
        promised = round(sum(item.volume_litres for item in members), 2)
        rows.append(
            {
                "group": key,
                "group_by": group_by,
                "allocations": len(members),
                "promised_litres": promised,
                "promised_share_percent": _pct(promised, promised_total),
                "used_litres": litres["used"],
                "returned_litres": litres["returned"],
                "cancelled_litres": litres["cancelled"],
                "still_allocated_litres": litres["allocated"],
                "fulfilment_volume_percent": _pct(litres["used"], closed_litres),
                "fulfilment_count_percent": _pct(len(by_status.get("used", [])), closed_count),
                "return_volume_percent": _pct(litres["returned"], closed_litres),
                "cancellation_volume_percent": _pct(litres["cancelled"], closed_litres),
                "median_days_to_close": (statistics.median(closure_days) if closure_days else None),
                "mean_allocation_litres": _per(promised, len(members)),
                "stranded_allocations": len(stranded),
                "stranded_litres": round(sum(item.volume_litres for item in stranded), 2),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            row["fulfilment_volume_percent"] is None,
            float(str(row["fulfilment_volume_percent"] or 0.0)),
            str(row["group"]),
        ),
    )


def expiry_writeoff_value(
    store: Store, prices: PriceBook, *, today: datetime.date | None = None, horizon_days: int = 90
) -> Row:
    """Money already written off to expiry, and money about to be.

    Realised write-off counts expired or retired ingredient lots
    still holding volume, and the unpromised remainder of expired
    or disposed batches -- media that was paid for and never
    reached a bench.  At-risk value is the same remainder on lots
    and live batches expiring inside the horizon (including any
    already past their date but not yet marked), which is the
    figure a mixing plan can still rescue.  Unpriced kinds and
    recipes are listed and excluded from the totals, with the
    priced coverage of the litres involved stated, so a partial
    total never poses as a whole one.
    """
    if horizon_days < 0:
        raise ValidationError(f"horizon_days {horizon_days} must not be negative")
    book = _checked_prices(prices)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon_days)
    lot_realised: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    lot_at_risk: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    unpriced_kinds: set[str] = set()
    for lot in substrate.list_lots(store, limit=10000):
        remaining = lot.remaining_volume_litres
        if not remaining:
            continue
        if lot.status in ("expired", "retired"):
            target = lot_realised[lot.ingredient_kind]
        elif lot.expiry_date <= horizon_end:
            target = lot_at_risk[lot.ingredient_kind]
        else:
            continue
        target[0] = round(target[0] + remaining, 2)
        price = book.get(lot.ingredient_kind)
        if price is None:
            unpriced_kinds.add(lot.ingredient_kind)
        else:
            target[1] += remaining * price
    components = _components_by_recipe(store)
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}
    volumes = _batch_volumes(store)
    batch_realised: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    batch_at_risk: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    unpriced_recipes: set[str] = set()
    for batch in substrate.list_batches(store, limit=10000):
        split = volumes.get(
            batch.id, dict.fromkeys(declarations.SUBSTRATE_ALLOCATION_STATUSES, 0.0)
        )
        remainder = round(max(batch.volume_litres - split["used"] - split["allocated"], 0.0), 2)
        if not remainder:
            continue
        recipe = recipes.get(batch.recipe_id)
        code = recipe.code if recipe else "unknown"
        if batch.status in ("expired", "disposed"):
            target = batch_realised[code]
        elif batch.live and batch.expiry_date <= horizon_end:
            target = batch_at_risk[code]
        else:
            continue
        target[0] = round(target[0] + remainder, 2)
        unit = _recipe_unit_cost(components.get(batch.recipe_id, []), book)[0]
        if unit is None:
            unpriced_recipes.add(code)
        else:
            target[1] += remainder * unit

    def summarise(grouped: dict[str, list[float]], label: str) -> tuple[list[Row], float, int]:
        rows = [
            {label: key, "litres": values[0], "value_cents": round(values[1])}
            for key, values in sorted(grouped.items())
        ]
        return (
            rows,
            round(sum(values[0] for values in grouped.values()), 2),
            round(sum(values[1] for values in grouped.values())),
        )

    lot_dead_rows, lot_dead_litres, lot_dead_cents = summarise(lot_realised, "ingredient_kind")
    lot_risk_rows, lot_risk_litres, lot_risk_cents = summarise(lot_at_risk, "ingredient_kind")
    batch_dead_rows, batch_dead_litres, batch_dead_cents = summarise(batch_realised, "recipe_code")
    batch_risk_rows, batch_risk_litres, batch_risk_cents = summarise(batch_at_risk, "recipe_code")
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon_days,
        "horizon_end": horizon_end.isoformat(),
        "realised_lot_litres": lot_dead_litres,
        "realised_lot_cents": lot_dead_cents,
        "realised_batch_litres": batch_dead_litres,
        "realised_batch_cents": batch_dead_cents,
        "realised_total_cents": lot_dead_cents + batch_dead_cents,
        "at_risk_lot_litres": lot_risk_litres,
        "at_risk_lot_cents": lot_risk_cents,
        "at_risk_batch_litres": batch_risk_litres,
        "at_risk_batch_cents": batch_risk_cents,
        "at_risk_total_cents": lot_risk_cents + batch_risk_cents,
        "realised_by_ingredient": lot_dead_rows,
        "at_risk_by_ingredient": lot_risk_rows,
        "realised_by_recipe": batch_dead_rows,
        "at_risk_by_recipe": batch_risk_rows,
        "unpriced_ingredients": sorted(unpriced_kinds),
        "unpriced_recipes": sorted(unpriced_recipes),
    }


def inventory_valuation(
    store: Store, prices: PriceBook, *, today: datetime.date | None = None
) -> Row:
    """Working capital sitting in the substrate store, by ingredient.

    Usable stock is available and unexpired; quarantined and
    expired remainders are valued separately because they are
    money at risk, not money at work.  Live batch volume is
    valued at recipe cost beside the lot stock, with the caveat
    stated in the shape: the two are sequential forms of the same
    ingredients, so their sum is total media capital, not a
    double count to be added to anything else.
    """
    book = _checked_prices(prices)
    as_of = validation.resolve_today(today)
    per_kind: dict[str, dict[str, float]] = {}
    suppliers: dict[str, list[float]] = collections.defaultdict(lambda: [0.0, 0.0])
    for lot in substrate.list_lots(store, limit=10000):
        entry = per_kind.setdefault(
            lot.ingredient_kind,
            {"usable_litres": 0.0, "quarantined_litres": 0.0, "expired_litres": 0.0, "lots": 0.0},
        )
        entry["lots"] += 1
        if lot.status == "quarantined":
            entry["quarantined_litres"] += lot.remaining_volume_litres
        elif lot.status in ("expired", "retired") or lot.expiry_date < as_of:
            entry["expired_litres"] += lot.remaining_volume_litres
        elif lot.status == "available":
            entry["usable_litres"] += lot.remaining_volume_litres
            price = book.get(lot.ingredient_kind)
            if price is not None:
                suppliers[lot.supplier][0] += lot.remaining_volume_litres
                suppliers[lot.supplier][1] += lot.remaining_volume_litres * price
    ingredient_rows: list[Row] = []
    for kind in sorted(per_kind):
        entry = per_kind[kind]
        price = book.get(kind)
        ingredient_rows.append(
            {
                "ingredient_kind": kind,
                "price_cents_per_litre": price,
                "lots": int(entry["lots"]),
                "usable_litres": round(entry["usable_litres"], 2),
                "usable_cents": _value_cents(entry["usable_litres"], price),
                "quarantined_litres": round(entry["quarantined_litres"], 2),
                "quarantined_cents": _value_cents(entry["quarantined_litres"], price),
                "expired_litres": round(entry["expired_litres"], 2),
                "expired_cents": _value_cents(entry["expired_litres"], price),
            }
        )
    components = _components_by_recipe(store)
    live_batch_litres = 0.0
    live_batch_cents = 0
    unpriced_batches = 0
    for batch in substrate.list_batches(store, limit=10000):
        if not batch.live:
            continue
        live_batch_litres += batch.volume_litres
        unit = _recipe_unit_cost(components.get(batch.recipe_id, []), book)[0]
        if unit is None:
            unpriced_batches += 1
        else:
            live_batch_cents += round(batch.volume_litres * unit)
    usable_cents = sum(
        int(str(row["usable_cents"])) for row in ingredient_rows if row["usable_cents"] is not None
    )
    return {
        "as_of": as_of.isoformat(),
        "ingredients": ingredient_rows,
        "usable_stock_cents": usable_cents,
        "quarantined_cents": sum(
            int(str(row["quarantined_cents"]))
            for row in ingredient_rows
            if row["quarantined_cents"] is not None
        ),
        "expired_cents": sum(
            int(str(row["expired_cents"]))
            for row in ingredient_rows
            if row["expired_cents"] is not None
        ),
        "live_batch_litres": round(live_batch_litres, 2),
        "live_batch_cents": live_batch_cents,
        "unpriced_live_batches": unpriced_batches,
        "media_capital_cents": usable_cents + live_batch_cents,
        "unpriced_ingredients": sorted(
            str(row["ingredient_kind"])
            for row in ingredient_rows
            if row["price_cents_per_litre"] is None and float(str(row["usable_litres"])) > 0
        ),
        "usable_by_supplier": [
            {
                "supplier": name,
                "usable_litres": round(values[0], 2),
                "usable_cents": round(values[1]),
            }
            for name, values in sorted(suppliers.items(), key=lambda item: -item[1][1])
        ],
    }


def economics_overview(
    store: Store, prices: PriceBook, *, today: datetime.date | None = None
) -> Row:
    """Substrate money on one page, priced and unpriced alike."""
    as_of = validation.resolve_today(today)
    recipes = recipe_cost_per_litre(store, prices)
    priced = [row for row in recipes if row["cost_cents_per_litre"] is not None]
    exposure = ingredient_price_exposure(store, prices, today=as_of)
    yields = batch_yield_by_recipe(store, prices)
    total_volume = sum(float(str(row["volume_litres"])) for row in yields)
    total_used = sum(float(str(row["used_litres"])) for row in yields)
    total_written = sum(float(str(row["written_off_litres"])) for row in yields)
    fulfilment = allocation_fulfilment_rates(store, today=as_of)
    writeoff = expiry_writeoff_value(store, prices, today=as_of)
    valuation = inventory_valuation(store, prices, today=as_of)
    hhi = sum(
        int(str(row["hhi_contribution"])) for row in exposure if row["hhi_contribution"] is not None
    )
    return {
        "as_of": as_of.isoformat(),
        "dearest_recipe": priced[0]["recipe_code"] if priced else None,
        "cheapest_recipe": priced[-1]["recipe_code"] if priced else None,
        "unpriced_recipes": [
            row["recipe_code"] for row in recipes if row["cost_cents_per_litre"] is None
        ],
        "largest_price_exposure": (exposure[0]["ingredient_kind"] if exposure else None),
        "exposure_hhi": hhi,
        "overall_yield_percent": _pct(total_used, total_volume),
        "overall_loss_percent": _pct(total_written, total_volume),
        "worst_fulfilment_group": (fulfilment[0]["group"] if fulfilment else None),
        "realised_writeoff_cents": writeoff["realised_total_cents"],
        "at_risk_writeoff_cents": writeoff["at_risk_total_cents"],
        "usable_stock_cents": valuation["usable_stock_cents"],
        "media_capital_cents": valuation["media_capital_cents"],
    }


__all__ = [
    "allocation_fulfilment_rates",
    "batch_yield_by_recipe",
    "batch_yield_loss",
    "economics_overview",
    "expiry_writeoff_value",
    "ingredient_price_exposure",
    "inventory_valuation",
    "recipe_cost_per_litre",
    "recipe_price_tornado",
]
