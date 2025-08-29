"""Substrate analysis: expiry horizon, stock cover, batch shape.

Reports queue the lot or batch demanding action today; analysis
reads the media operation's shape over time -- when ingredient
stock falls due, how many average batches the usable stock still
covers, which recipes and crop groups carry the volume, where
treatments and quality tests actually fail, and what share of
each stock is quarantined, expired, or handed back.  Every
figure states its denominator: a cover in batches without the
draws behind it, or a waste share without the stock behind it,
is decoration.
"""

import datetime
import typing

from sementa import declarations, substrate, validation
from sementa.store import Store


def lot_expiry_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Stock-holding lots grouped by expiry month, expired first.

    Retired and depleted lots are history and leave the horizon;
    quarantined lots stay, because their remainder still expires
    whether or not it may feed a batch.  ``available_litres``
    counts only available, unexpired remainder -- the part of
    each month's stock mixing could actually draw today.
    """
    as_of = validation.resolve_today(today)
    months: dict[str, dict[str, object]] = {}
    for lot in substrate.list_lots(store, limit=10000):
        if lot.status in ("retired", "depleted") or lot.remaining_volume_litres <= 0:
            continue
        key = "expired" if lot.expiry_date < as_of else lot.expiry_date.strftime("%Y-%m")
        entry = months.setdefault(
            key,
            {
                "period": key,
                "lots": 0,
                "quarantined_lots": 0,
                "remaining_litres": 0.0,
                "available_litres": 0.0,
                "ingredient_kinds": {},
            },
        )
        validation.bump(entry, "lots")
        if lot.status == "quarantined":
            validation.bump(entry, "quarantined_lots")
        validation.add_float(entry, "remaining_litres", lot.remaining_volume_litres)
        if lot.status == "available" and lot.expiry_date >= as_of:
            validation.add_float(entry, "available_litres", lot.remaining_volume_litres)
        kinds = typing.cast(dict[str, int], entry["ingredient_kinds"])
        kinds[lot.ingredient_kind] = kinds.get(lot.ingredient_kind, 0) + 1
    order = {"expired": ""}
    return [months[key] for key in sorted(months, key=lambda k: order.get(k, k))]


def ingredient_stock_cover(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Usable stock per ingredient, in average batches it covers.

    Cover divides usable litres (available, unexpired today) by
    the mean draw per batch that drew the ingredient, so the
    denominator is real mixing history, stated as
    ``batches_drawing`` beside ``drawn_litres``.  An ingredient
    never drawn has no mean draw and its cover is None, not a
    invented infinity.  Thinnest cover first.
    """
    as_of = validation.resolve_today(today)

    def bucket(kind: str) -> dict[str, object]:
        return {
            "ingredient_kind": kind,
            "lots": 0,
            "available_lots": 0,
            "low_lots": 0,
            "initial_litres": 0.0,
            "remaining_litres": 0.0,
            "usable_litres": 0.0,
            "held_litres": 0.0,
            "expired_litres": 0.0,
            "drawn_litres": 0.0,
            "drawing_batches": set(),
        }

    kinds = {kind: bucket(kind) for kind in declarations.SUBSTRATE_INGREDIENT_KINDS}
    for lot in substrate.list_lots(store, limit=10000):
        entry = kinds.setdefault(lot.ingredient_kind, bucket(lot.ingredient_kind))
        validation.bump(entry, "lots")
        validation.add_float(entry, "initial_litres", lot.initial_volume_litres)
        validation.add_float(entry, "remaining_litres", lot.remaining_volume_litres)
        if lot.low:
            validation.bump(entry, "low_lots")
        if lot.status == "available" and lot.expiry_date >= as_of:
            validation.bump(entry, "available_lots")
            validation.add_float(entry, "usable_litres", lot.remaining_volume_litres)
        elif lot.status == "quarantined":
            validation.add_float(entry, "held_litres", lot.remaining_volume_litres)
        if lot.expiry_date < as_of and lot.status not in ("retired", "depleted"):
            validation.add_float(entry, "expired_litres", lot.remaining_volume_litres)
    for draw in substrate.list_batch_ingredients(store, limit=10000):
        entry = kinds.setdefault(draw.ingredient_kind, bucket(draw.ingredient_kind))
        validation.add_float(entry, "drawn_litres", draw.volume_litres)
        typing.cast(set[int], entry["drawing_batches"]).add(draw.batch_id)
    rows: list[dict[str, object]] = []
    for entry in kinds.values():
        if not int(str(entry["lots"])) and not float(str(entry["drawn_litres"])):
            continue
        batches = len(typing.cast(set[int], entry["drawing_batches"]))
        drawn = float(str(entry["drawn_litres"]))
        mean_draw = round(drawn / batches, 2) if batches else None
        entry["batches_drawing"] = batches
        entry["mean_draw_litres"] = mean_draw
        entry["cover_batches"] = (
            round(float(str(entry["usable_litres"])) / mean_draw, 2) if mean_draw else None
        )
        entry["remaining_percent"] = validation.percent(
            float(str(entry["remaining_litres"])), float(str(entry["initial_litres"]))
        )
        del entry["drawing_batches"]
        rows.append(entry)
    return sorted(
        rows,
        key=lambda r: (
            r["cover_batches"] is None,
            float(str(r["cover_batches"])) if r["cover_batches"] is not None else 0.0,
            str(r["ingredient_kind"]),
        ),
    )


def batch_trend(store: Store) -> list[dict[str, object]]:
    """Batches by mixed year: volume, standing, ready share.

    Standing is today's status read against the year mixed, so
    a past year still quarantining batches shows the backlog it
    left behind.  Shares divide by that year's batch count.
    """
    years: dict[int, dict[str, object]] = {}
    for batch in substrate.list_batches(store, limit=10000):
        entry = years.setdefault(
            batch.mixed_date.year,
            {
                "year": batch.mixed_date.year,
                "batches": 0,
                "volume_litres": 0.0,
                "mixed": 0,
                "treated": 0,
                "ready": 0,
                "quarantined": 0,
                "closed": 0,
            },
        )
        validation.bump(entry, "batches")
        validation.add_float(entry, "volume_litres", batch.volume_litres)
        validation.bump(entry, batch.status if batch.live else "closed")
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        batches = int(str(entry["batches"]))
        entry["mean_volume_litres"] = round(float(str(entry["volume_litres"])) / batches, 2)
        entry["ready_percent"] = validation.percent(int(str(entry["ready"])), batches)
        entry["quarantined_percent"] = validation.percent(int(str(entry["quarantined"])), batches)
        rows.append(entry)
    return rows


def recipe_mix(store: Store) -> list[dict[str, object]]:
    """Each live or ever-mixed recipe's share of batch volume.

    A draft that never mixed still appears with zero batches --
    its absence from the mix is the finding -- while a retired
    recipe with no batches is history and leaves.  Volume share
    divides by all batch volume ever mixed.
    """
    components: dict[int, dict[str, object]] = {}
    for component in substrate.list_components(store, limit=10000):
        entry = components.setdefault(
            component.recipe_id, {"components": 0, "proportion_total_percent": 0.0}
        )
        validation.bump(entry, "components")
        validation.add_float(entry, "proportion_total_percent", component.proportion_percent)
    batches = substrate.list_batches(store, limit=10000)
    total_volume = round(sum(batch.volume_litres for batch in batches), 2)
    rows: list[dict[str, object]] = []
    for recipe in substrate.list_recipes(store, limit=10000):
        own = [batch for batch in batches if batch.recipe_id == recipe.id]
        if not recipe.live and not own:
            continue
        volume = round(sum(batch.volume_litres for batch in own), 2)
        shape = components.get(recipe.id, {"components": 0, "proportion_total_percent": 0.0})
        rows.append(
            {
                "recipe_code": recipe.code,
                "crop_group": recipe.crop_group,
                "status": recipe.status,
                "shelf_life_days": recipe.shelf_life_days,
                "components": shape["components"],
                "proportion_total_percent": shape["proportion_total_percent"],
                "batches": len(own),
                "batch_volume_litres": volume,
                "volume_share_percent": validation.percent(volume, total_volume),
                "ready_batches": sum(1 for batch in own if batch.status == "ready"),
                "quarantined_batches": sum(1 for batch in own if batch.status == "quarantined"),
                "mean_batch_litres": round(volume / len(own), 2) if own else None,
            }
        )
    return sorted(
        rows,
        key=lambda r: (-float(str(r["batch_volume_litres"])), str(r["recipe_code"])),
    )


def treatment_outcomes(store: Store) -> list[dict[str, object]]:
    """Treatment runs by method and planned year, fail share stated.

    Fail share divides by closed runs (completed plus failed);
    planned and cancelled runs prove nothing about the method.
    Means divide by measured runs only -- a run failed for a
    stuck valve carries no temperature and must not drag the
    method's average toward zero.
    """
    groups: dict[tuple[str, int], dict[str, object]] = {}
    temperature: dict[tuple[str, int], float] = {}
    duration: dict[tuple[str, int], int] = {}
    for run in substrate.list_treatments(store, limit=10000):
        key = (run.method, run.planned_date.year)
        entry = groups.setdefault(
            key,
            {
                "method": run.method,
                "year": run.planned_date.year,
                "runs": 0,
                "planned": 0,
                "completed": 0,
                "failed": 0,
                "cancelled": 0,
                "measured_runs": 0,
                "meets_threshold": 0,
            },
        )
        validation.bump(entry, "runs")
        validation.bump(entry, run.status)
        if run.temperature_c is not None and run.duration_minutes is not None:
            validation.bump(entry, "measured_runs")
            temperature[key] = round(temperature.get(key, 0.0) + run.temperature_c, 2)
            duration[key] = duration.get(key, 0) + run.duration_minutes
            if run.meets_threshold:
                validation.bump(entry, "meets_threshold")
    rows: list[dict[str, object]] = []
    for key in sorted(groups):
        entry = groups[key]
        closed = int(str(entry["completed"])) + int(str(entry["failed"]))
        measured = int(str(entry["measured_runs"]))
        entry["closed_runs"] = closed
        entry["fail_percent"] = validation.percent(int(str(entry["failed"])), closed)
        entry["mean_temperature_c"] = (
            round(temperature.get(key, 0.0) / measured, 2) if measured else None
        )
        entry["mean_duration_minutes"] = (
            round(duration.get(key, 0) / measured, 2) if measured else None
        )
        rows.append(entry)
    return rows


def quality_flags(store: Store) -> list[dict[str, object]]:
    """Quality tests by judged crop group, flag counts stated.

    Flags read against each test's snapshotted band, so a group
    whose band was later redrawn keeps its historical verdicts.
    Acid beside alkaline says which way to amend; a bare fail
    share cannot.  Means divide by the group's test count.
    """
    groups: dict[str, dict[str, object]] = {
        group: {
            "crop_group": group,
            "tests": 0,
            "passed": 0,
            "failed": 0,
            "acid": 0,
            "alkaline": 0,
            "ph_in_range": 0,
            "lean": 0,
            "salty": 0,
            "ec_in_range": 0,
            "tested_batches": set(),
        }
        for group in declarations.SUBSTRATE_CROP_GROUPS
    }
    ph_total: dict[str, float] = {}
    ec_total: dict[str, float] = {}
    for test in substrate.list_quality_tests(store, limit=10000):
        entry = groups[test.crop_group]
        validation.bump(entry, "tests")
        validation.bump(entry, "passed" if test.passed else "failed")
        validation.bump(entry, test.ph_flag if test.ph_flag != "in_range" else "ph_in_range")
        validation.bump(entry, test.ec_flag if test.ec_flag != "in_range" else "ec_in_range")
        typing.cast(set[int], entry["tested_batches"]).add(test.batch_id)
        ph_total[test.crop_group] = round(ph_total.get(test.crop_group, 0.0) + test.ph, 2)
        ec_total[test.crop_group] = round(ec_total.get(test.crop_group, 0.0) + test.ec_ms_cm, 2)
    rows: list[dict[str, object]] = []
    for group in declarations.SUBSTRATE_CROP_GROUPS:
        entry = groups[group]
        tests = int(str(entry["tests"]))
        if not tests:
            continue
        entry["batches_tested"] = len(typing.cast(set[int], entry["tested_batches"]))
        entry["pass_percent"] = validation.percent(int(str(entry["passed"])), tests)
        entry["mean_ph"] = round(ph_total[group] / tests, 2)
        entry["mean_ec_ms_cm"] = round(ec_total[group] / tests, 2)
        del entry["tested_batches"]
        rows.append(entry)
    return sorted(rows, key=lambda r: (-int(str(r["tests"])), str(r["crop_group"])))


def allocation_demand(store: Store) -> list[dict[str, object]]:
    """Allocations by destination kind, holding volume stated.

    Holding volume (allocated plus used) is the demand benches
    actually placed on batches; returned and cancelled volume
    is demand that evaporated, kept beside it.  Share divides
    by all holding litres across destination kinds.
    """
    kinds: dict[str, dict[str, object]] = {
        kind: {
            "destination_kind": kind,
            "allocations": 0,
            "allocated": 0,
            "used": 0,
            "returned": 0,
            "cancelled": 0,
            "holding_allocations": 0,
            "holding_litres": 0.0,
            "used_litres": 0.0,
            "returned_litres": 0.0,
            "cancelled_litres": 0.0,
            "destination_codes": set(),
        }
        for kind in declarations.SUBSTRATE_DESTINATION_KINDS
    }
    for allocation in substrate.list_allocations(store, limit=10000):
        entry = kinds[allocation.destination_kind]
        validation.bump(entry, "allocations")
        validation.bump(entry, allocation.status)
        typing.cast(set[str], entry["destination_codes"]).add(allocation.destination_code)
        if allocation.holding:
            validation.bump(entry, "holding_allocations")
            validation.add_float(entry, "holding_litres", allocation.volume_litres)
        if allocation.status in ("used", "returned", "cancelled"):
            validation.add_float(entry, f"{allocation.status}_litres", allocation.volume_litres)
    total_holding = round(sum(float(str(row["holding_litres"])) for row in kinds.values()), 2)
    rows: list[dict[str, object]] = []
    for kind in declarations.SUBSTRATE_DESTINATION_KINDS:
        entry = kinds[kind]
        if not int(str(entry["allocations"])):
            continue
        holding = int(str(entry["holding_allocations"]))
        entry["destinations"] = len(typing.cast(set[str], entry["destination_codes"]))
        entry["mean_holding_litres"] = (
            round(float(str(entry["holding_litres"])) / holding, 2) if holding else None
        )
        entry["holding_share_percent"] = validation.percent(
            float(str(entry["holding_litres"])), total_holding
        )
        del entry["destination_codes"]
        rows.append(entry)
    return sorted(
        rows,
        key=lambda r: (-float(str(r["holding_litres"])), str(r["destination_kind"])),
    )


def batch_ageing(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live batches by age since mixing, standing stated per band.

    A quarantined batch mixed last week is a rework job; one
    mixed two months ago is shelf life spent.  Expired-by-date
    counts live batches whose expiry passed whatever their
    status says, because that volume cannot be allocated.
    """
    as_of = validation.resolve_today(today)
    bands: dict[str, dict[str, object]] = {}
    age_total: dict[str, int] = {}
    for batch in substrate.list_batches(store, limit=10000):
        if not batch.live:
            continue
        age = (as_of - batch.mixed_date).days
        band = "0-14" if age <= 14 else "15-30" if age <= 30 else "31-60" if age <= 60 else "61+"
        entry = bands.setdefault(
            band,
            {
                "age_band": band,
                "batches": 0,
                "volume_litres": 0.0,
                "ready": 0,
                "quarantined": 0,
                "awaiting": 0,
                "expired_by_date": 0,
                "oldest_days": 0,
            },
        )
        validation.bump(entry, "batches")
        validation.add_float(entry, "volume_litres", batch.volume_litres)
        if batch.status in ("ready", "quarantined"):
            validation.bump(entry, batch.status)
        else:
            validation.bump(entry, "awaiting")
        if batch.expiry_date < as_of:
            validation.bump(entry, "expired_by_date")
        entry["oldest_days"] = max(int(str(entry["oldest_days"])), age)
        age_total[band] = age_total.get(band, 0) + age
    order = {"0-14": 0, "15-30": 1, "31-60": 2, "61+": 3}
    rows: list[dict[str, object]] = []
    for band in sorted(bands, key=lambda name: order[name]):
        entry = bands[band]
        entry["mean_age_days"] = round(age_total[band] / int(str(entry["batches"])), 2)
        rows.append(entry)
    return rows


def supplier_profile(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Ingredient lots by supplier: delivered, drawn, still usable.

    Drawn litres join batch draws back to the lot's supplier,
    so a supplier whose bales mostly expire unused reads
    differently from one whose stock turns over.  Remaining
    share divides by litres that supplier delivered.  Lots
    received without a supplier gather under ``unknown``.
    """
    as_of = validation.resolve_today(today)
    lots = substrate.list_lots(store, limit=10000)
    supplier_of = {lot.id: lot.supplier or "unknown" for lot in lots}
    profiles: dict[str, dict[str, object]] = {}
    next_expiry: dict[str, datetime.date] = {}

    def bucket(supplier: str) -> dict[str, object]:
        return {
            "supplier": supplier,
            "lots": 0,
            "depleted_lots": 0,
            "low_lots": 0,
            "initial_litres": 0.0,
            "remaining_litres": 0.0,
            "usable_litres": 0.0,
            "quarantined_litres": 0.0,
            "expired_litres": 0.0,
            "drawn_litres": 0.0,
            "ingredient_kinds": set(),
        }

    for lot in lots:
        supplier = supplier_of[lot.id]
        entry = profiles.setdefault(supplier, bucket(supplier))
        validation.bump(entry, "lots")
        typing.cast(set[str], entry["ingredient_kinds"]).add(lot.ingredient_kind)
        validation.add_float(entry, "initial_litres", lot.initial_volume_litres)
        validation.add_float(entry, "remaining_litres", lot.remaining_volume_litres)
        if lot.status == "depleted":
            validation.bump(entry, "depleted_lots")
        if lot.low:
            validation.bump(entry, "low_lots")
        if lot.status == "available" and lot.expiry_date >= as_of:
            validation.add_float(entry, "usable_litres", lot.remaining_volume_litres)
        if lot.status == "quarantined":
            validation.add_float(entry, "quarantined_litres", lot.remaining_volume_litres)
        if lot.expiry_date < as_of and lot.status not in ("retired", "depleted"):
            validation.add_float(entry, "expired_litres", lot.remaining_volume_litres)
        if lot.remaining_volume_litres > 0 and lot.status != "retired":
            known = next_expiry.get(supplier)
            if known is None or lot.expiry_date < known:
                next_expiry[supplier] = lot.expiry_date
    for draw in substrate.list_batch_ingredients(store, limit=10000):
        supplier = supplier_of.get(draw.ingredient_lot_id, "unknown")
        entry = profiles.setdefault(supplier, bucket(supplier))
        validation.add_float(entry, "drawn_litres", draw.volume_litres)
    rows: list[dict[str, object]] = []
    for supplier, entry in profiles.items():
        entry["ingredient_kinds"] = len(typing.cast(set[str], entry["ingredient_kinds"]))
        entry["remaining_percent"] = validation.percent(
            float(str(entry["remaining_litres"])), float(str(entry["initial_litres"]))
        )
        expiry = next_expiry.get(supplier)
        entry["next_expiry_date"] = expiry.isoformat() if expiry is not None else None
        rows.append(entry)
    return sorted(
        rows,
        key=lambda r: (-float(str(r["remaining_litres"])), str(r["supplier"])),
    )


def crop_group_demand(store: Store) -> list[dict[str, object]]:
    """Recipes, batch volume, and holding demand by crop group.

    Batches join their recipe's crop group; holding litres are
    allocated-plus-used promises against those batches.
    Unpromised ready litres subtract holding volume batch by
    batch, so an over-promised group cannot hide behind a
    ready batch nobody has claimed.  Shares divide by all
    batch volume and all holding litres respectively.
    """
    recipes = substrate.list_recipes(store, limit=10000)
    group_of = {recipe.id: recipe.crop_group for recipe in recipes}
    batches = substrate.list_batches(store, limit=10000)
    holding_by_batch: dict[int, float] = {}
    for allocation in substrate.list_allocations(store, limit=10000):
        if allocation.holding:
            holding_by_batch[allocation.batch_id] = round(
                holding_by_batch.get(allocation.batch_id, 0.0) + allocation.volume_litres,
                2,
            )
    groups: dict[str, dict[str, object]] = {
        group: {
            "crop_group": group,
            "recipes": 0,
            "active_recipes": 0,
            "batches": 0,
            "batch_volume_litres": 0.0,
            "ready_batches": 0,
            "quarantined_batches": 0,
            "holding_litres": 0.0,
            "unpromised_ready_litres": 0.0,
        }
        for group in declarations.SUBSTRATE_CROP_GROUPS
    }
    for recipe in recipes:
        entry = groups[recipe.crop_group]
        validation.bump(entry, "recipes")
        if recipe.status == "active":
            validation.bump(entry, "active_recipes")
    for batch in batches:
        entry = groups[group_of.get(batch.recipe_id, "general")]
        validation.bump(entry, "batches")
        validation.add_float(entry, "batch_volume_litres", batch.volume_litres)
        validation.add_float(entry, "holding_litres", holding_by_batch.get(batch.id, 0.0))
        if batch.status == "ready":
            validation.bump(entry, "ready_batches")
            validation.add_float(
                entry,
                "unpromised_ready_litres",
                round(batch.volume_litres - holding_by_batch.get(batch.id, 0.0), 2),
            )
        elif batch.status == "quarantined":
            validation.bump(entry, "quarantined_batches")
    total_volume = round(sum(batch.volume_litres for batch in batches), 2)
    total_holding = round(sum(holding_by_batch.values()), 2)
    rows: list[dict[str, object]] = []
    for group in declarations.SUBSTRATE_CROP_GROUPS:
        entry = groups[group]
        if not int(str(entry["recipes"])) and not int(str(entry["batches"])):
            continue
        batch_count = int(str(entry["batches"]))
        entry["mean_batch_litres"] = (
            round(float(str(entry["batch_volume_litres"])) / batch_count, 2)
            if batch_count
            else None
        )
        entry["volume_share_percent"] = validation.percent(
            float(str(entry["batch_volume_litres"])), total_volume
        )
        entry["holding_share_percent"] = validation.percent(
            float(str(entry["holding_litres"])), total_holding
        )
        rows.append(entry)
    return sorted(
        rows,
        key=lambda r: (-float(str(r["batch_volume_litres"])), str(r["crop_group"])),
    )


def waste_profile(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Flagged litres by waste kind, each against its own stock.

    Batch kinds divide by all batch volume, lot kinds by all
    litres delivered, allocation kinds by all litres ever
    promised: one shared denominator would compare unlike
    stocks.  Quarantined volume is at-risk, not yet waste, and
    an expired-by-date lot counts once as expired even while
    quarantined, so no litre is flagged twice within its stock.
    """
    as_of = validation.resolve_today(today)
    batches = substrate.list_batches(store, limit=10000)
    lots = substrate.list_lots(store, limit=10000)
    allocations = substrate.list_allocations(store, limit=10000)
    denominators = {
        "batch": round(sum(batch.volume_litres for batch in batches), 2),
        "lot": round(sum(lot.initial_volume_litres for lot in lots), 2),
        "allocation": round(sum(row.volume_litres for row in allocations), 2),
    }
    flagged: dict[str, tuple[str, list[float]]] = {
        "quarantined_batch": (
            "batch",
            [batch.volume_litres for batch in batches if batch.status == "quarantined"],
        ),
        "expired_batch": (
            "batch",
            [batch.volume_litres for batch in batches if batch.status == "expired"],
        ),
        "disposed_batch": (
            "batch",
            [batch.volume_litres for batch in batches if batch.status == "disposed"],
        ),
        "expired_lot": (
            "lot",
            [
                lot.remaining_volume_litres
                for lot in lots
                if lot.remaining_volume_litres > 0
                and (
                    lot.status == "expired"
                    or (lot.expiry_date < as_of and lot.status in ("available", "quarantined"))
                )
            ],
        ),
        "quarantined_lot": (
            "lot",
            [
                lot.remaining_volume_litres
                for lot in lots
                if lot.status == "quarantined"
                and lot.expiry_date >= as_of
                and lot.remaining_volume_litres > 0
            ],
        ),
        "returned_allocation": (
            "allocation",
            [row.volume_litres for row in allocations if row.status == "returned"],
        ),
        "cancelled_allocation": (
            "allocation",
            [row.volume_litres for row in allocations if row.status == "cancelled"],
        ),
    }
    rows: list[dict[str, object]] = []
    for kind, (stock, volumes) in flagged.items():
        if not volumes:
            continue
        litres = round(sum(volumes), 2)
        rows.append(
            {
                "waste_kind": kind,
                "records": len(volumes),
                "litres": litres,
                "denominator_litres": denominators[stock],
                "percent_of_denominator": validation.percent(litres, denominators[stock]),
            }
        )
    return rows


def storage_profile(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Lots and batches by storage kind, held volume stated.

    Total held adds lot remainder to batch volume -- two stocks
    sharing one roof -- and its share divides by held litres
    across all storage kinds.  Expired-by-date counts stock
    still recorded live past its date, lots and batches alike,
    because the walk to clear it is the same walk.
    """
    as_of = validation.resolve_today(today)

    def bucket(kind: str) -> dict[str, object]:
        return {
            "storage_kind": kind,
            "lots": 0,
            "lot_remaining_litres": 0.0,
            "usable_lot_litres": 0.0,
            "batches": 0,
            "live_batches": 0,
            "batch_volume_litres": 0.0,
            "ready_batches": 0,
            "quarantined_batches": 0,
            "expired_by_date_records": 0,
            "locations": set(),
        }

    kinds = {kind: bucket(kind) for kind in declarations.SUBSTRATE_STORAGE_KINDS}
    for lot in substrate.list_lots(store, limit=10000):
        entry = kinds.setdefault(lot.storage_kind, bucket(lot.storage_kind))
        validation.bump(entry, "lots")
        validation.add_float(entry, "lot_remaining_litres", lot.remaining_volume_litres)
        if lot.status == "available" and lot.expiry_date >= as_of:
            validation.add_float(entry, "usable_lot_litres", lot.remaining_volume_litres)
        if (
            lot.expiry_date < as_of
            and lot.remaining_volume_litres > 0
            and lot.status not in ("retired", "depleted")
        ):
            validation.bump(entry, "expired_by_date_records")
        if lot.storage_location:
            typing.cast(set[str], entry["locations"]).add(lot.storage_location)
    for batch in substrate.list_batches(store, limit=10000):
        entry = kinds.setdefault(batch.storage_kind, bucket(batch.storage_kind))
        validation.bump(entry, "batches")
        validation.add_float(entry, "batch_volume_litres", batch.volume_litres)
        if batch.live:
            validation.bump(entry, "live_batches")
            if batch.expiry_date < as_of:
                validation.bump(entry, "expired_by_date_records")
        if batch.status == "ready":
            validation.bump(entry, "ready_batches")
        elif batch.status == "quarantined":
            validation.bump(entry, "quarantined_batches")
        if batch.storage_location:
            typing.cast(set[str], entry["locations"]).add(batch.storage_location)
    rows: list[dict[str, object]] = []
    for entry in kinds.values():
        if not int(str(entry["lots"])) and not int(str(entry["batches"])):
            continue
        entry["total_held_litres"] = round(
            float(str(entry["lot_remaining_litres"])) + float(str(entry["batch_volume_litres"])),
            2,
        )
        entry["locations"] = len(typing.cast(set[str], entry["locations"]))
        rows.append(entry)
    total_held = round(sum(float(str(row["total_held_litres"])) for row in rows), 2)
    for entry in rows:
        entry["held_share_percent"] = validation.percent(
            float(str(entry["total_held_litres"])), total_held
        )
    return sorted(
        rows,
        key=lambda r: (-float(str(r["total_held_litres"])), str(r["storage_kind"])),
    )


__all__ = [
    "allocation_demand",
    "batch_ageing",
    "batch_trend",
    "crop_group_demand",
    "ingredient_stock_cover",
    "lot_expiry_horizon",
    "quality_flags",
    "recipe_mix",
    "storage_profile",
    "supplier_profile",
    "treatment_outcomes",
    "waste_profile",
]
