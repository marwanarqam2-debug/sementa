"""Substrate planning: orders, mixes, queues, and promises ahead.

Reports queue what demands action today and analysis reads the
shape of what already happened; planning argues from the same
records about what to do next -- how much ingredient to order
before cover runs out, which lots a proposed mix would draw,
which planned treatment runs to work first, how a bench request
splits across ready batches, and how many ready litres will
expire before demand can spend them.  Nothing here writes: a
plan is a proposal the gated operations still judge when staff
act on it, so a mixing plan can name a shortfall and an
allocation plan can fall short without refusing anything.

Reading the numbers honestly:

- Usable ingredient stock is the mixing gate's own definition --
  available lots, remainder above zero, unexpired on the date in
  question -- and lot draws are proposed first-expiry-first-out,
  the order mixing itself deducts in.  Quarantined and expired
  remainders never inflate a plan.
- Ready batch volume is unpromised volume: batch volume less
  allocated and used promises.  Returned and cancelled promises
  release their litres back into every plan here.
- Every rate states its denominator.  A daily draw divides by
  the lookback window in days, a cover divides usable litres by
  that rate, and a share divides by the month or shelf named
  beside it.  Where a denominator is zero the figure is None or
  zero by stated rule, never an invented infinity.
- Planning dates may sit in the future -- that is the point of
  a plan -- so usable stock and batch expiry are judged on the
  planned date, not on today.  Litres round to two places, as
  the core records them; daily rates round to four, and cover
  and order figures are computed from the unrounded rate before
  rounding, so the arithmetic a reader checks is the arithmetic
  that ran.
"""

import datetime
import math

from sementa import declarations, substrate, validation
from sementa.store import Store


def _plan_date(
    field: str, value: str | datetime.date | None, today: datetime.date | None
) -> datetime.date:
    """A planned date as given, defaulting to today when omitted."""
    if value is None:
        return validation.resolve_today(today)
    return validation.parse_date(field, value)


def _usable_lots(
    store: Store, ingredient_kind: str, on_date: datetime.date
) -> list[substrate.IngredientLot]:
    """Available, unexpired lots of one ingredient, expiry first.

    The mixing gate's lot set and order -- expiry, then received
    date, then row -- restated here so a plan proposes exactly
    the draws mixing would make.
    """
    lots = [
        lot
        for lot in substrate.list_lots(
            store, status="available", ingredient_kind=ingredient_kind, limit=10000
        )
        if lot.remaining_volume_litres > 0 and lot.expiry_date >= on_date
    ]
    lots.sort(key=lambda lot: (lot.expiry_date, lot.received_date, lot.id))
    return lots


def _usable_by_kind(
    store: Store, on_date: datetime.date
) -> dict[str, tuple[float, int, datetime.date | None]]:
    """Usable litres, lot count, and next expiry per ingredient kind."""
    usable: dict[str, tuple[float, int, datetime.date | None]] = {}
    for kind in declarations.SUBSTRATE_INGREDIENT_KINDS:
        lots = _usable_lots(store, kind, on_date)
        usable[kind] = (
            round(sum(lot.remaining_volume_litres for lot in lots), 2),
            len(lots),
            min((lot.expiry_date for lot in lots), default=None),
        )
    return usable


def _holding_by_batch(store: Store) -> dict[int, float]:
    """Allocated plus used litres per batch, in one pass."""
    holding: dict[int, float] = {}
    for allocation in substrate.list_allocations(store, limit=10000):
        if allocation.holding:
            holding[allocation.batch_id] = round(
                holding.get(allocation.batch_id, 0.0) + allocation.volume_litres, 2
            )
    return holding


def _available_litres(batch: substrate.SubstrateBatch, holding: dict[int, float]) -> float:
    """One batch's unpromised volume against the holding map."""
    return round(batch.volume_litres - holding.get(batch.id, 0.0), 2)


def reorder_plan(
    store: Store,
    *,
    lookback_days: int = 90,
    target_cover_days: int = 60,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Ingredient orders that restore a stated cover, thinnest first.

    Recent draw is batch-ingredient volume whose batch mixed in
    the inclusive window of ``lookback_days`` days ending today;
    the daily rate divides that draw by the window length, so a
    quiet month dilutes the rate exactly as stated.  Days of
    cover divide usable litres (available, unexpired today) by
    the unrounded daily rate, and the order is the litres that
    lift usable stock to ``target_cover_days`` at that rate,
    never below zero.  An ingredient with no recent draw has no
    rate to argue from: its cover is None and its order zero,
    however empty the shelf, because this plan will not invent
    demand the register never showed.  The projected runout date
    is today plus the whole days of cover.  Every ingredient
    kind is named, drawn or not, so the grid never changes shape.
    """
    window = validation.require_int("lookback_days", lookback_days, minimum=1, maximum=3650)
    target_days = validation.require_int(
        "target_cover_days", target_cover_days, minimum=1, maximum=3650
    )
    as_of = validation.resolve_today(today)
    window_start = as_of - datetime.timedelta(days=window - 1)
    batches = {batch.id: batch for batch in substrate.list_batches(store, limit=10000)}
    drawn: dict[str, float] = dict.fromkeys(declarations.SUBSTRATE_INGREDIENT_KINDS, 0.0)
    drawing: dict[str, set[int]] = {kind: set() for kind in declarations.SUBSTRATE_INGREDIENT_KINDS}
    draws_in_window = 0
    for draw in substrate.list_batch_ingredients(store, limit=10000):
        batch = batches.get(draw.batch_id)
        if batch is None or not window_start <= batch.mixed_date <= as_of:
            continue
        draws_in_window += 1
        drawn[draw.ingredient_kind] = round(drawn[draw.ingredient_kind] + draw.volume_litres, 2)
        drawing[draw.ingredient_kind].add(draw.batch_id)
    usable = _usable_by_kind(store, as_of)
    rows: list[dict[str, object]] = []
    for kind in declarations.SUBSTRATE_INGREDIENT_KINDS:
        usable_litres, usable_lots, next_expiry = usable[kind]
        daily_rate = drawn[kind] / window
        cover = round(usable_litres / daily_rate, 2) if daily_rate > 0 else None
        target_stock = round(daily_rate * target_days, 2)
        order = round(max(0.0, daily_rate * target_days - usable_litres), 2)
        rows.append(
            {
                "ingredient_kind": kind,
                "usable_litres": usable_litres,
                "usable_lots": usable_lots,
                "next_expiry_date": next_expiry.isoformat() if next_expiry else None,
                "drawn_recent_litres": drawn[kind],
                "batches_drawing_recent": len(drawing[kind]),
                "daily_draw_litres": round(daily_rate, 4),
                "days_of_cover": cover,
                "target_stock_litres": target_stock,
                "order_litres": order,
                "reorder_needed": order > 0,
                "projected_runout_date": (
                    (as_of + datetime.timedelta(days=math.floor(cover))).isoformat()
                    if cover is not None
                    else None
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            row["days_of_cover"] is None,
            float(str(row["days_of_cover"])) if row["days_of_cover"] is not None else 0.0,
            str(row["ingredient_kind"]),
        )
    )
    return {
        "as_of": as_of.isoformat(),
        "lookback_days": window,
        "window_start": window_start.isoformat(),
        "window_end": as_of.isoformat(),
        "target_cover_days": target_days,
        "ingredients": rows,
        "denominators": {
            "ingredient_kinds": len(rows),
            "draws_in_window": draws_in_window,
            "batches_drawing_in_window": len(set().union(*drawing.values()) if drawing else set()),
            "total_usable_litres": round(sum(row[0] for row in usable.values()), 2),
            "total_drawn_recent_litres": round(sum(drawn.values()), 2),
            "total_order_litres": round(sum(float(str(row["order_litres"])) for row in rows), 2),
            "kinds_needing_reorder": sum(1 for row in rows if row["reorder_needed"]),
        },
    }


def mixing_plan(
    store: Store,
    recipe_id: int,
    *,
    volume_litres: float,
    mixed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """One proposed mix rehearsed lot by lot, deducting nothing.

    Required litres per ingredient are the recipe proportion of
    the target volume, rounded as mixing rounds them; usable
    litres count only lots mixing could draw on the planned
    date, and the proposed draws spend those lots
    first-expiry-first-out, each lot's remainder after the draw
    stated.  Blockers are the mixing gate's own -- a draft or
    retired recipe, every short ingredient named at once -- so a
    feasible plan is one ``batch-mix`` would accept on that
    date, and the batch expiry it would stamp (mixed date plus
    the recipe's shelf life) is stated before anyone commits.
    ``max_mixable_litres`` is the scarcest component's usable
    stock divided by its proportion, with the limiting
    ingredient named; it is None only for a recipe with no
    components to judge.
    """
    recipe = substrate.get_recipe(store, recipe_id)
    volume = validation.require_number(
        "volume_litres", volume_litres, minimum=0.01, maximum=1_000_000.0
    )
    mixed = _plan_date("mixed_date", mixed_date, today)
    rows: list[dict[str, object]] = []
    mixable: list[tuple[float, str]] = []
    for component in substrate.recipe_components(store, recipe_id):
        required = round(volume * component.proportion_percent / 100.0, 2)
        lots = _usable_lots(store, component.ingredient_kind, mixed)
        usable_litres = round(sum(lot.remaining_volume_litres for lot in lots), 2)
        owed = required
        lot_draws: list[dict[str, object]] = []
        for lot in lots:
            if owed <= 0:
                break
            drawn = round(min(owed, lot.remaining_volume_litres), 2)
            if drawn <= 0:
                continue
            lot_draws.append(
                {
                    "lot_id": lot.id,
                    "lot_code": lot.code,
                    "expiry_date": lot.expiry_date.isoformat(),
                    "draw_litres": drawn,
                    "remaining_after_litres": round(lot.remaining_volume_litres - drawn, 2),
                }
            )
            owed = round(owed - drawn, 2)
        if component.proportion_percent > 0:
            mixable.append(
                (
                    usable_litres * 100.0 / component.proportion_percent,
                    component.ingredient_kind,
                )
            )
        rows.append(
            {
                "ingredient_kind": component.ingredient_kind,
                "proportion_percent": component.proportion_percent,
                "required_litres": required,
                "usable_litres": usable_litres,
                "usable_lots": len(lots),
                "shortfall_litres": round(max(0.0, required - usable_litres), 2),
                "remaining_after_mix_litres": round(usable_litres - required, 2),
                "lot_draws": lot_draws,
            }
        )
    blockers = substrate.mixing_blockers(store, recipe_id, volume, mixed)
    scarcest = min(mixable) if mixable else None
    return {
        "recipe_id": recipe.id,
        "recipe_code": recipe.code,
        "crop_group": recipe.crop_group,
        "recipe_status": recipe.status,
        "volume_litres": volume,
        "mixed_date": mixed.isoformat(),
        "batch_expiry_date": (mixed + datetime.timedelta(days=recipe.shelf_life_days)).isoformat(),
        "feasible": not blockers,
        "blockers": blockers,
        "max_mixable_litres": round(scarcest[0], 2) if scarcest else None,
        "limiting_ingredient_kind": scarcest[1] if scarcest else None,
        "ingredients": rows,
        "denominators": {
            "components": len(rows),
            "proportion_total_percent": substrate.recipe_proportion_total(store, recipe_id),
            "total_required_litres": round(
                sum(float(str(row["required_litres"])) for row in rows), 2
            ),
            "total_shortfall_litres": round(
                sum(float(str(row["shortfall_litres"])) for row in rows), 2
            ),
        },
    }


def treatment_queue_plan(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Planned treatment runs in the order the rig should work them.

    The queue is expiry-first: the batch closest to its expiry
    date leads, because a treatment that lands after expiry
    treats media nobody may allocate, then the oldest mixed
    batch, then the earliest planned date.  Overdue is judged
    against today -- planned before today and still planned --
    and named per run with its days overdue, because the queue
    order alone would bury a merely late run behind an expiring
    one.  A run planned after its batch's expiry is flagged
    rather than dropped: rescheduling it is a decision, and the
    plan's job is to make the decision visible.  Queued litres
    sum batch volume per run, so a batch with two planned runs
    counts twice; the distinct batch count beside it is the
    denominator that keeps that honest.
    """
    as_of = validation.resolve_today(today)
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}
    queued: list[tuple[substrate.TreatmentRun, substrate.SubstrateBatch]] = []
    for run in substrate.list_treatments(store, status="planned", limit=10000):
        queued.append((run, substrate.get_batch(store, run.batch_id)))
    queued.sort(
        key=lambda pair: (
            pair[1].expiry_date,
            pair[1].mixed_date,
            pair[0].planned_date,
            pair[0].code,
        )
    )
    rows: list[dict[str, object]] = []
    for sequence, (run, batch) in enumerate(queued, start=1):
        days_overdue = max(0, (as_of - run.planned_date).days)
        rows.append(
            {
                "sequence": sequence,
                "treatment_id": run.id,
                "treatment_code": run.code,
                "batch_id": batch.id,
                "batch_code": batch.code,
                "recipe_code": recipes[batch.recipe_id].code,
                "batch_status": batch.status,
                "method": run.method,
                "operator": run.operator,
                "planned_date": run.planned_date.isoformat(),
                "overdue": run.planned_date < as_of,
                "days_overdue": days_overdue,
                "due_today": run.planned_date == as_of,
                "batch_mixed_date": batch.mixed_date.isoformat(),
                "batch_age_days": (as_of - batch.mixed_date).days,
                "batch_expiry_date": batch.expiry_date.isoformat(),
                "days_to_batch_expiry": (batch.expiry_date - as_of).days,
                "planned_after_batch_expiry": run.planned_date > batch.expiry_date,
                "batch_volume_litres": batch.volume_litres,
                "storage_location": batch.storage_location,
            }
        )
    return {
        "as_of": as_of.isoformat(),
        "queue": rows,
        "denominators": {
            "planned_runs": len(rows),
            "overdue_runs": sum(1 for row in rows if row["overdue"]),
            "due_today_runs": sum(1 for row in rows if row["due_today"]),
            "future_runs": sum(1 for row in rows if not row["overdue"] and not row["due_today"]),
            "distinct_batches": len({batch.id for _run, batch in queued}),
            "queued_batch_litres": round(sum(batch.volume_litres for _run, batch in queued), 2),
            "overdue_batch_litres": round(
                sum(batch.volume_litres for run, batch in queued if run.planned_date < as_of),
                2,
            ),
            "runs_planned_after_batch_expiry": sum(
                1 for row in rows if row["planned_after_batch_expiry"]
            ),
        },
    }


def allocation_plan(
    store: Store,
    *,
    volume_litres: float,
    destination_kind: str = "bench",
    destination_code: str = "",
    allocated_date: str | datetime.date | None = None,
    crop_group: str | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """How one bench request splits across ready batches, expiry first.

    Candidates are ready batches unexpired on the planned
    allocation date, holding unpromised volume, and -- when a
    crop group is named -- mixed under a recipe for that group.
    They rank by expiry date, then mixed date, then code, and
    the proposal spends them in that order: each candidate's
    proposed litres are the smaller of its unpromised volume
    and the request still unfilled, with the remainder after
    the proposal and the running total stated.  Candidates the
    request never reaches stay in the list at zero proposed, so
    the shelf behind the proposal is visible.  A shortfall is
    reported, not refused -- mixing more is the remedy, and the
    denominators count ready batches excluded as expired by
    date, then of another crop group, then fully promised, in
    that sequence so no batch is counted twice.
    """
    volume = validation.require_number(
        "volume_litres", volume_litres, minimum=0.01, maximum=1_000_000.0
    )
    kind = validation.require_choice(
        "destination_kind", destination_kind, declarations.SUBSTRATE_DESTINATION_KINDS
    )
    code = validation.optional_text("destination_code", destination_code, max_length=80)
    group = validation.optional_choice("crop_group", crop_group, declarations.SUBSTRATE_CROP_GROUPS)
    allocated = _plan_date("allocated_date", allocated_date, today)
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}
    holding = _holding_by_batch(store)
    ready = substrate.list_batches(store, status="ready", limit=10000)
    expired = [batch for batch in ready if batch.expiry_date < allocated]
    in_date = [batch for batch in ready if batch.expiry_date >= allocated]
    other_group = [
        batch
        for batch in in_date
        if group is not None and recipes[batch.recipe_id].crop_group != group
    ]
    matching = [
        batch for batch in in_date if group is None or recipes[batch.recipe_id].crop_group == group
    ]
    candidates = [batch for batch in matching if _available_litres(batch, holding) > 0]
    candidates.sort(key=lambda batch: (batch.expiry_date, batch.mixed_date, batch.code))
    rows: list[dict[str, object]] = []
    remaining = volume
    cumulative = 0.0
    for rank, batch in enumerate(candidates, start=1):
        available = _available_litres(batch, holding)
        proposed = round(min(available, remaining), 2)
        remaining = round(remaining - proposed, 2)
        cumulative = round(cumulative + proposed, 2)
        rows.append(
            {
                "rank": rank,
                "batch_id": batch.id,
                "batch_code": batch.code,
                "recipe_code": recipes[batch.recipe_id].code,
                "crop_group": recipes[batch.recipe_id].crop_group,
                "mixed_date": batch.mixed_date.isoformat(),
                "expiry_date": batch.expiry_date.isoformat(),
                "days_to_expiry": (batch.expiry_date - allocated).days,
                "volume_litres": batch.volume_litres,
                "allocated_litres": holding.get(batch.id, 0.0),
                "available_litres": available,
                "proposed_litres": proposed,
                "remaining_after_proposal_litres": round(available - proposed, 2),
                "cumulative_proposed_litres": cumulative,
                "storage_location": batch.storage_location,
            }
        )
    return {
        "allocated_date": allocated.isoformat(),
        "destination_kind": kind,
        "destination_code": code,
        "crop_group": group,
        "requested_litres": volume,
        "proposed_litres": cumulative,
        "shortfall_litres": remaining,
        "feasible": remaining == 0,
        "batches_used": sum(1 for row in rows if float(str(row["proposed_litres"])) > 0),
        "candidates": rows,
        "denominators": {
            "ready_batches": len(ready),
            "candidate_batches": len(rows),
            "candidate_available_litres": round(
                sum(float(str(row["available_litres"])) for row in rows), 2
            ),
            "ready_batches_expired_by_date": len(expired),
            "ready_batches_other_crop_group": len(other_group),
            "ready_batches_fully_promised": len(matching) - len(candidates),
        },
    }


def expiry_risk_plan(
    store: Store,
    *,
    horizon_days: int = 30,
    expected_demand_litres: float | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Ready litres that expire before demand can spend them.

    Rows are ready batches holding unpromised volume and
    expiring on or before the horizon's last day, soonest
    expiry first, already-expired batches included and flagged
    -- their litres are at risk in full, because allocation
    already refuses them and no demand can rescue them.  Demand
    is spent expiry-first across the in-date rows, mirroring
    the allocation plan, so a batch's at-risk litres are its
    unpromised volume less the demand still unspent when its
    turn comes.  Expected demand is the caller's figure when
    given; otherwise it is holding allocation volume (allocated
    plus used) dated inside the trailing window of the same
    length ending today -- demand at the pace benches actually
    placed it, with the trailing litres and allocation count
    stated either way so the proxy can be judged.  The at-risk
    share divides by expiring plus already-expired ready
    litres, the whole shelf this plan is about.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=365)
    given = validation.optional_number(
        "expected_demand_litres", expected_demand_litres, minimum=0.0, maximum=1_000_000.0
    )
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    trailing_start = as_of - datetime.timedelta(days=horizon - 1)
    trailing = [
        allocation
        for allocation in substrate.list_allocations(store, limit=10000)
        if allocation.holding and trailing_start <= allocation.allocated_date <= as_of
    ]
    trailing_litres = round(sum(row.volume_litres for row in trailing), 2)
    demand = given if given is not None else trailing_litres
    recipes = {recipe.id: recipe for recipe in substrate.list_recipes(store, limit=10000)}
    holding = _holding_by_batch(store)
    shelf: list[tuple[substrate.SubstrateBatch, float]] = []
    ready_available = 0.0
    for batch in substrate.list_batches(store, status="ready", limit=10000):
        available = _available_litres(batch, holding)
        if available <= 0:
            continue
        if batch.expiry_date >= as_of:
            ready_available = round(ready_available + available, 2)
        if batch.expiry_date <= horizon_end:
            shelf.append((batch, available))
    shelf.sort(key=lambda pair: (pair[0].expiry_date, pair[0].mixed_date, pair[0].code))
    rows: list[dict[str, object]] = []
    unspent_demand = demand
    cumulative_at_risk = 0.0
    expiring_litres = 0.0
    expired_litres = 0.0
    for batch, available in shelf:
        expired_by_date = batch.expiry_date < as_of
        if expired_by_date:
            covered = 0.0
            expired_litres = round(expired_litres + available, 2)
        else:
            covered = round(min(available, unspent_demand), 2)
            unspent_demand = round(unspent_demand - covered, 2)
            expiring_litres = round(expiring_litres + available, 2)
        at_risk = round(available - covered, 2)
        cumulative_at_risk = round(cumulative_at_risk + at_risk, 2)
        rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "recipe_code": recipes[batch.recipe_id].code,
                "crop_group": recipes[batch.recipe_id].crop_group,
                "expiry_date": batch.expiry_date.isoformat(),
                "days_to_expiry": (batch.expiry_date - as_of).days,
                "expired_by_date": expired_by_date,
                "available_litres": available,
                "covered_by_demand_litres": covered,
                "at_risk_litres": at_risk,
                "cumulative_at_risk_litres": cumulative_at_risk,
                "storage_location": batch.storage_location,
            }
        )
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "expected_demand_litres": demand,
        "demand_source": "given" if given is not None else "trailing_holding_allocations",
        "batches": rows,
        "denominators": {
            "ready_available_litres": ready_available,
            "expiring_litres": expiring_litres,
            "expired_ready_litres": expired_litres,
            "at_risk_litres": cumulative_at_risk,
            "at_risk_percent_of_expiring_or_expired": validation.percent(
                cumulative_at_risk, round(expiring_litres + expired_litres, 2)
            ),
            "batches_at_risk": sum(1 for row in rows if float(str(row["at_risk_litres"])) > 0),
            "trailing_window_start": trailing_start.isoformat(),
            "trailing_window_end": as_of.isoformat(),
            "trailing_holding_litres": trailing_litres,
            "trailing_holding_allocations": len(trailing),
        },
    }


def ingredient_draw_history(
    store: Store, *, ingredient_kind: str | None = None
) -> dict[str, object]:
    """Ingredient draws by mixed month, the demand plans argue from.

    A draw is dated by its batch's mixed date, the day mixing
    spent the lot, and grouped by that month and ingredient
    kind: litres drawn, draw rows, distinct batches and lots
    behind them, and the mean draw dividing by draw rows.  The
    share divides by the month's total drawn across every
    ingredient kind, computed before any kind filter, so a
    filtered history still states the kind's weight in its
    month rather than a flattering hundred percent.  Rows run
    oldest month first, heaviest kind first within the month.
    The denominators -- draws, batches, lots, months, total
    litres -- describe the filtered rows when a kind is named.
    """
    kind = validation.optional_choice(
        "ingredient_kind", ingredient_kind, declarations.SUBSTRATE_INGREDIENT_KINDS
    )
    batches = {batch.id: batch for batch in substrate.list_batches(store, limit=10000)}
    month_totals: dict[str, float] = {}
    groups: dict[tuple[str, str], dict[str, object]] = {}
    group_batches: dict[tuple[str, str], set[int]] = {}
    group_lots: dict[tuple[str, str], set[int]] = {}
    for draw in substrate.list_batch_ingredients(store, limit=10000):
        batch = batches.get(draw.batch_id)
        if batch is None:
            continue
        period = batch.mixed_date.strftime("%Y-%m")
        month_totals[period] = round(month_totals.get(period, 0.0) + draw.volume_litres, 2)
        if kind is not None and draw.ingredient_kind != kind:
            continue
        entry = groups.setdefault(
            (period, draw.ingredient_kind),
            {
                "period": period,
                "ingredient_kind": draw.ingredient_kind,
                "drawn_litres": 0.0,
                "draws": 0,
            },
        )
        validation.add_float(entry, "drawn_litres", draw.volume_litres)
        validation.bump(entry, "draws")
        group_batches.setdefault((period, draw.ingredient_kind), set()).add(draw.batch_id)
        group_lots.setdefault((period, draw.ingredient_kind), set()).add(draw.ingredient_lot_id)
    rows: list[dict[str, object]] = []
    for (period, group_kind), entry in groups.items():
        draws = int(str(entry["draws"]))
        drawn_litres = float(str(entry["drawn_litres"]))
        rows.append(
            {
                "period": period,
                "ingredient_kind": entry["ingredient_kind"],
                "drawn_litres": drawn_litres,
                "draws": draws,
                "batches": len(group_batches[(period, group_kind)]),
                "lots": len(group_lots[(period, group_kind)]),
                "mean_draw_litres": round(drawn_litres / draws, 2) if draws else None,
                "month_total_litres": month_totals[period],
                "share_of_month_percent": validation.percent(drawn_litres, month_totals[period]),
            }
        )
    rows.sort(
        key=lambda row: (
            str(row["period"]),
            -float(str(row["drawn_litres"])),
            str(row["ingredient_kind"]),
        )
    )
    periods = sorted({str(row["period"]) for row in rows})
    return {
        "ingredient_kind": kind,
        "months": rows,
        "denominators": {
            "draws": sum(int(str(row["draws"])) for row in rows),
            "batches": len(set().union(*group_batches.values())) if group_batches else 0,
            "lots": len(set().union(*group_lots.values())) if group_lots else 0,
            "months": len(periods),
            "total_drawn_litres": round(sum(float(str(row["drawn_litres"])) for row in rows), 2),
            "first_period": periods[0] if periods else None,
            "last_period": periods[-1] if periods else None,
        },
    }


def recipe_capacity_plan(
    store: Store,
    *,
    batch_volume_litres: float = 500.0,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """What each active recipe could still mix, fullest shelf first.

    Mixable litres are the scarcest component's usable stock
    (available, unexpired today) divided by its proportion, the
    limiting ingredient named, because one short ingredient
    caps the whole recipe however deep the others sit.  Full
    batches divide that ceiling by the stated batch volume and
    floor it -- a part batch is leftover mixable litres, stated
    beside, not rounded up into a promise.  Ready litres of the
    same recipe sit beside the ceiling so made media and
    mixable media are not confused: only the ready litres can
    be promised today, and the mixable litres still owe mixing,
    treatment, and a quality test.  Draft and retired recipes
    leave the plan; only an active recipe may mix.  Stock is
    judged per recipe against the whole usable shelf, so two
    recipes sharing an ingredient each state their own ceiling
    and the ceilings must not be added together.
    """
    batch_volume = validation.require_number(
        "batch_volume_litres", batch_volume_litres, minimum=0.01, maximum=1_000_000.0
    )
    as_of = validation.resolve_today(today)
    usable = _usable_by_kind(store, as_of)
    holding = _holding_by_batch(store)
    ready_by_recipe: dict[int, tuple[int, float]] = {}
    for batch in substrate.list_batches(store, status="ready", limit=10000):
        available = _available_litres(batch, holding)
        if batch.expiry_date < as_of or available <= 0:
            continue
        count, litres = ready_by_recipe.get(batch.recipe_id, (0, 0.0))
        ready_by_recipe[batch.recipe_id] = (count + 1, round(litres + available, 2))
    rows: list[dict[str, object]] = []
    for recipe in substrate.list_recipes(store, status="active", limit=10000):
        components = substrate.recipe_components(store, recipe.id)
        shares = [
            (
                usable[component.ingredient_kind][0] * 100.0 / component.proportion_percent,
                component.ingredient_kind,
            )
            for component in components
            if component.proportion_percent > 0
        ]
        scarcest = min(shares) if shares else None
        mixable = round(scarcest[0], 2) if scarcest else None
        full_batches = math.floor(mixable / batch_volume) if mixable is not None else 0
        ready_count, ready_litres = ready_by_recipe.get(recipe.id, (0, 0.0))
        rows.append(
            {
                "recipe_id": recipe.id,
                "recipe_code": recipe.code,
                "crop_group": recipe.crop_group,
                "shelf_life_days": recipe.shelf_life_days,
                "components": len(components),
                "proportion_total_percent": substrate.recipe_proportion_total(store, recipe.id),
                "max_mixable_litres": mixable,
                "limiting_ingredient_kind": scarcest[1] if scarcest else None,
                "full_batches": full_batches,
                "leftover_mixable_litres": (
                    round(mixable - full_batches * batch_volume, 2) if mixable is not None else None
                ),
                "ready_batches": ready_count,
                "ready_available_litres": ready_litres,
            }
        )
    rows.sort(
        key=lambda row: (
            row["max_mixable_litres"] is None,
            -float(str(row["max_mixable_litres"]))
            if row["max_mixable_litres"] is not None
            else 0.0,
            str(row["recipe_code"]),
        )
    )
    return {
        "as_of": as_of.isoformat(),
        "batch_volume_litres": batch_volume,
        "recipes": rows,
        "denominators": {
            "active_recipes": len(rows),
            "usable_litres_by_kind": {
                kind: usable[kind][0] for kind in declarations.SUBSTRATE_INGREDIENT_KINDS
            },
            "ready_available_litres": round(
                sum(float(str(row["ready_available_litres"])) for row in rows), 2
            ),
        },
    }


__all__ = [
    "allocation_plan",
    "expiry_risk_plan",
    "ingredient_draw_history",
    "mixing_plan",
    "recipe_capacity_plan",
    "reorder_plan",
    "treatment_queue_plan",
]
