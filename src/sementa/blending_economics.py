"""Blending economics: what a kilogram of blend really carries.

``blending`` snapshots component unit costs, draw costs, and run and
sample fees; ``blending_analysis`` reads operational shape.  This
module prices the open decisions: recipe cost per kilogram, exposure
of open draws to component price moves, homogeneity failure and
quarantine rework cost, and value behind a release expiry.  Ledgers
are mappings keyed by recipe, run, or lot code; price exposure is a
shock curve of ``(shock_percent, batch_cents, delta_cents)`` tuples;
prices the register does not record arrive in a :class:`ReworkTariff`.

Money totals are integer cents; per-kilogram rates are cents at two
places, ``None`` over zero kilograms.  Sunk cost is every recorded
draw in every round plus the run fee plus one sample fee per sample
ever recorded, superseded included.  Carrying value allocates sunk
cost to surviving output (sunk x output / drawn-plus-additive).  A
gate breach is a failed verified current-round sample or a CV over
the recipe ceiling, exactly as release judges it.
"""

import collections
import datetime
import math
import typing

from sementa import blending, declarations, lots, validation
from sementa.errors import ValidationError
from sementa.store import Store

_LIMIT = 10000

Ledger = dict[str, object]
ShockPoint = tuple[float, int, int]


class ReworkTariff(typing.NamedTuple):
    """Caller-stated prices the register does not record, in cents."""

    reblend_labour_cents: int = 12000
    disposal_cents_per_kg: int = 45
    holding_cents_per_kg_day: int = 3
    quarantine_inspection_cents: int = 8000


def _checked_tariff(tariff: ReworkTariff | None) -> ReworkTariff:
    """The stated tariff, refused where a price runs backwards."""
    chosen = tariff if tariff is not None else ReworkTariff()
    for field in ReworkTariff._fields:
        value = getattr(chosen, field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValidationError(f"{field} must be a non-negative integer of cents: {value!r}")
    return chosen


def _per_kg(cents: float, kilograms: float) -> float | None:
    """Cents per kilogram at two places, None over no kilograms."""
    if kilograms <= 0:
        return None
    return round(cents / kilograms, 2)


def _share(part: float, whole: float) -> float | None:
    """Percentage share at one place, None over an empty whole."""
    return validation.percent(part, whole)


def _money(quantity_kg: float, cents_per_kg: float) -> int:
    """A kilogram quantity priced into whole cents, half up."""
    return math.floor(quantity_kg * cents_per_kg + 0.5)


class _Snapshot(typing.NamedTuple):
    """Every blending record the ledgers join, loaded once."""

    recipes: list[blending.BlendRecipe]
    components: dict[int, list[blending.BlendComponent]]
    runs: list[blending.BlendRun]
    draws: dict[int, list[blending.BlendDraw]]
    samples: dict[int, list[blending.HomogeneitySample]]
    releases: dict[int, list[blending.BlendRelease]]

    def recipe(self, recipe_id: int) -> blending.BlendRecipe:
        """The recipe behind an id, from the loaded register."""
        return next(row for row in self.recipes if row.id == recipe_id)

    def included(self, recipe_id: int) -> list[blending.BlendComponent]:
        """Included components of one recipe, sequence order kept."""
        return [row for row in self.components.get(recipe_id, []) if row.included]

    def standing(self, run_id: int) -> blending.BlendRelease | None:
        """The release decision in force on one run, if any."""
        issued = [row for row in self.releases.get(run_id, []) if row.standing]
        return issued[-1] if issued else None


def _load(store: Store) -> _Snapshot:
    """One pass over recipes, components, runs, draws, evidence."""
    components: dict[int, list[blending.BlendComponent]] = collections.defaultdict(list)
    for component in blending.list_components(store, limit=_LIMIT):
        components[component.recipe_id].append(component)
    draws: dict[int, list[blending.BlendDraw]] = collections.defaultdict(list)
    for draw in blending.list_draws(store, limit=_LIMIT):
        draws[draw.run_id].append(draw)
    samples: dict[int, list[blending.HomogeneitySample]] = collections.defaultdict(list)
    for sample in blending.list_samples(store, limit=_LIMIT):
        samples[sample.run_id].append(sample)
    releases: dict[int, list[blending.BlendRelease]] = collections.defaultdict(list)
    for release in blending.list_releases(store, limit=_LIMIT):
        releases[release.run_id].append(release)
    return _Snapshot(
        recipes=blending.list_recipes(store, limit=_LIMIT),
        components=dict(components),
        runs=blending.list_runs(store, limit=_LIMIT),
        draws=dict(draws),
        samples=dict(samples),
        releases=dict(releases),
    )


def _ingredient_cents_per_kg(components: list[blending.BlendComponent]) -> float:
    """Proportion-weighted component cost of one kilogram."""
    weighted = sum(row.proportion_percent * row.unit_cost_cents_per_kg for row in components)
    return round(weighted / 100.0, 2)


def _batch_ingredient_cents(recipe: blending.BlendRecipe, per_kg: float) -> int:
    """Ingredient cents for the recipe's stated target batch."""
    return _money(recipe.target_batch_kg, per_kg)


def recipe_unit_costs(store: Store) -> dict[str, Ledger]:
    """Cost per kilogram by recipe, component lines ranked by
    contribution.  Fees amortise over the target batch; concentration
    is the sum of squared cost shares; unpriced proportion is named.
    """
    unit_book = _load(store)
    unit_ledger: dict[str, Ledger] = {}
    for recipe in unit_book.recipes:
        components = unit_book.included(recipe.id)
        per_kg = _ingredient_cents_per_kg(components)
        lines: list[Ledger] = []
        for component in components:
            contribution = round(
                component.proportion_percent * component.unit_cost_cents_per_kg / 100.0,
                2,
            )
            lines.append(
                {
                    "component_id": component.id,
                    "seed_lot_id": component.seed_lot_id,
                    "component_role": component.component_role,
                    "proportion_percent": component.proportion_percent,
                    "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
                    "contribution_cents_per_kg": contribution,
                    "cost_share_percent": _share(contribution, per_kg),
                }
            )
        lines.sort(key=lambda line: -float(str(line["contribution_cents_per_kg"])))
        sample_spend = recipe.min_samples * recipe.sample_fee_cents
        fee_spread = recipe.run_fee_cents + sample_spend
        priced_components = [row for row in components if row.unit_cost_cents_per_kg > 0]
        unit_ledger[recipe.code] = {
            "recipe_id": recipe.id,
            "recipe_status": recipe.status,
            "blend_kind": recipe.blend_kind,
            "purpose": recipe.purpose,
            "crop_name": recipe.crop_name,
            "components": len(components),
            "proportion_sum_percent": round(sum(row.proportion_percent for row in components), 2),
            "target_batch_kg": recipe.target_batch_kg,
            "ingredient_cents_per_kg": per_kg,
            "run_fee_cents_per_kg": _per_kg(recipe.run_fee_cents, recipe.target_batch_kg),
            "sample_fee_cents_per_kg": _per_kg(sample_spend, recipe.target_batch_kg),
            "all_in_cents_per_kg": (
                round(per_kg + fee_spread / recipe.target_batch_kg, 2)
                if recipe.target_batch_kg > 0
                else None
            ),
            "target_batch_ingredient_cents": _batch_ingredient_cents(recipe, per_kg),
            "target_batch_all_in_cents": _batch_ingredient_cents(recipe, per_kg) + fee_spread,
            "cheapest_component_cents_per_kg": (
                min(row.unit_cost_cents_per_kg for row in priced_components)
                if priced_components
                else None
            ),
            "priciest_component_cents_per_kg": (
                max(row.unit_cost_cents_per_kg for row in priced_components)
                if priced_components
                else None
            ),
            "unpriced_proportion_percent": round(
                sum(
                    row.proportion_percent for row in components if row.unit_cost_cents_per_kg == 0
                ),
                2,
            ),
            "cost_concentration": round(
                sum(
                    (float(str(line["contribution_cents_per_kg"])) / per_kg) ** 2 for line in lines
                ),
                4,
            )
            if per_kg > 0
            else None,
            "component_lines": lines,
        }
    return unit_ledger


def component_lot_exposure(store: Store) -> dict[str, Ledger]:
    """Component money by lot code: formulation exposure (recipes,
    proportions, price spread) beside realised recorded-draw exposure.
    """
    lot_book = _load(store)
    by_lot: dict[int, Ledger] = {}
    draw_spend_total = 0
    for recipe in lot_book.recipes:
        for component in lot_book.included(recipe.id):
            entry = by_lot.setdefault(
                component.seed_lot_id,
                {
                    "seed_lot_id": component.seed_lot_id,
                    "recipes": [],
                    "component_roles": [],
                    "unit_costs_cents_per_kg": [],
                    "proportion_points": 0.0,
                    "recorded_draw_kg": 0.0,
                    "recorded_draw_cents": 0,
                    "planned_open_kg": 0.0,
                    "planned_open_cents": 0,
                },
            )
            typing.cast(list[str], entry["recipes"]).append(recipe.code)
            roles = typing.cast(list[str], entry["component_roles"])
            if component.component_role not in roles:
                roles.append(component.component_role)
            typing.cast(list[int], entry["unit_costs_cents_per_kg"]).append(
                component.unit_cost_cents_per_kg
            )
            entry["proportion_points"] = round(
                float(str(entry["proportion_points"])) + component.proportion_percent, 2
            )
    run_by_id = {run.id: run for run in lot_book.runs}
    for run_id, run_draws in lot_book.draws.items():
        run = run_by_id.get(run_id)
        for draw in run_draws:
            lot_entry = by_lot.get(draw.seed_lot_id)
            if lot_entry is None:
                continue
            if draw.recorded:
                lot_entry["recorded_draw_kg"] = round(
                    float(str(lot_entry["recorded_draw_kg"])) + draw.drawn_kg, 2
                )
                lot_entry["recorded_draw_cents"] = (
                    int(str(lot_entry["recorded_draw_cents"])) + draw.cost_cents
                )
                draw_spend_total += draw.cost_cents
            elif (
                draw.status == "planned"
                and run is not None
                and draw.blend_round == run.blend_round
                and run.open
            ):
                lot_entry["planned_open_kg"] = round(
                    float(str(lot_entry["planned_open_kg"])) + draw.planned_kg, 2
                )
                lot_entry["planned_open_cents"] = int(
                    str(lot_entry["planned_open_cents"])
                ) + _money(draw.planned_kg, draw.unit_cost_cents_per_kg)
    lot_ledger: dict[str, Ledger] = {}
    for lot_id, lot_entry in by_lot.items():
        prices = typing.cast(list[int], lot_entry["unit_costs_cents_per_kg"])
        drawn_kg = float(str(lot_entry["recorded_draw_kg"]))
        drawn_cents = int(str(lot_entry["recorded_draw_cents"]))
        lot_entry["recipe_count"] = len(typing.cast(list[str], lot_entry["recipes"]))
        lot_entry["lowest_unit_cost_cents_per_kg"] = min(prices) if prices else None
        lot_entry["highest_unit_cost_cents_per_kg"] = max(prices) if prices else None
        lot_entry["price_spread_cents_per_kg"] = (max(prices) - min(prices)) if prices else None
        lot_entry["realised_cents_per_kg"] = _per_kg(drawn_cents, drawn_kg)
        lot_entry["draw_spend_share_percent"] = _share(drawn_cents, draw_spend_total)
        lot_ledger[lots.get_lot(store, lot_id).code] = lot_entry
    return dict(
        sorted(
            lot_ledger.items(),
            key=lambda item: -int(str(item[1]["recorded_draw_cents"])),
        )
    )


class _RunMoney(typing.NamedTuple):
    """One run's sunk money, split the ways decisions need it."""

    recorded_draw_cents: int
    current_round_draw_cents: int
    drawn_kg: float
    current_drawn_kg: float
    planned_current_kg: float
    sample_count: int
    sample_fee_cents: int
    sunk_cents: int
    carrying_value_cents: int
    loss_kg: float | None
    loss_value_cents: int | None


def _run_money(snapshot: _Snapshot, run: blending.BlendRun) -> _RunMoney:
    """Sunk, carrying, and loss figures for one run, one pass."""
    recipe = snapshot.recipe(run.recipe_id)
    recorded = [row for row in snapshot.draws.get(run.id, []) if row.recorded]
    current = [row for row in recorded if row.blend_round == run.blend_round]
    planned_current = [
        row
        for row in snapshot.draws.get(run.id, [])
        if row.blend_round == run.blend_round and row.status != "superseded"
    ]
    draw_cents = sum(row.cost_cents for row in recorded)
    sample_count = len(snapshot.samples.get(run.id, []))
    sample_fees = sample_count * recipe.sample_fee_cents
    sunk = draw_cents + run.cost_cents + sample_fees
    drawn_kg = round(sum(row.drawn_kg for row in recorded), 2)
    current_kg = round(sum(row.drawn_kg for row in current), 2)
    into_mixer = current_kg + run.additive_kg
    carrying = _money(run.output_kg, sunk / into_mixer) if into_mixer > 0 else 0
    loss_kg = round(into_mixer - run.output_kg, 2) if run.output_kg > 0 else None
    draw_rate = draw_cents / drawn_kg if drawn_kg > 0 else 0.0
    return _RunMoney(
        recorded_draw_cents=draw_cents,
        current_round_draw_cents=sum(row.cost_cents for row in current),
        drawn_kg=drawn_kg,
        current_drawn_kg=current_kg,
        planned_current_kg=round(sum(row.planned_kg for row in planned_current), 2),
        sample_count=sample_count,
        sample_fee_cents=sample_fees,
        sunk_cents=sunk,
        carrying_value_cents=carrying if run.output_kg > 0 else 0,
        loss_kg=loss_kg,
        loss_value_cents=_money(loss_kg, draw_rate) if loss_kg is not None else None,
    )


def run_cost_ledger(store: Store) -> dict[str, Ledger]:
    """Cost per kilogram by run.  Current-round planned draw cents set
    against recorded cents; sunk per output kg against per drawn kg,
    the gap being priced process loss.
    """
    run_book = _load(store)
    run_ledger: dict[str, Ledger] = {}
    for run in run_book.runs:
        recipe = run_book.recipe(run.recipe_id)
        money = _run_money(run_book, run)
        planned_cents = sum(
            _money(row.planned_kg, row.unit_cost_cents_per_kg)
            for row in run_book.draws.get(run.id, [])
            if row.blend_round == run.blend_round and row.status != "superseded"
        )
        run_ledger[run.code] = {
            "run_id": run.id,
            "recipe_code": recipe.code,
            "run_status": run.status,
            "blend_round": run.blend_round,
            "operator": run.operator,
            "planned_batch_kg": run.planned_batch_kg,
            "planned_current_draw_kg": money.planned_current_kg,
            "planned_current_draw_cents": planned_cents,
            "drawn_kg_all_rounds": money.drawn_kg,
            "drawn_kg_current_round": money.current_drawn_kg,
            "recorded_draw_cents": money.recorded_draw_cents,
            "current_round_draw_cents": money.current_round_draw_cents,
            "draw_variance_cents": money.current_round_draw_cents - planned_cents,
            "run_fee_cents": run.cost_cents,
            "samples_recorded": money.sample_count,
            "sample_fee_cents": money.sample_fee_cents,
            "sunk_cents": money.sunk_cents,
            "output_kg": run.output_kg,
            "additive_kg": run.additive_kg,
            "loss_kg": money.loss_kg,
            "loss_value_cents": money.loss_value_cents,
            "carrying_value_cents": money.carrying_value_cents,
            "sunk_cents_per_output_kg": _per_kg(money.sunk_cents, run.output_kg),
            "sunk_cents_per_drawn_kg": _per_kg(money.sunk_cents, money.drawn_kg),
            "draw_cents_per_drawn_kg": _per_kg(money.recorded_draw_cents, money.drawn_kg),
            "fee_share_of_sunk_percent": _share(
                run.cost_cents + money.sample_fee_cents, money.sunk_cents
            ),
        }
    return run_ledger


def _checked_shocks(shocks: typing.Iterable[float]) -> tuple[float, ...]:
    """Shock percents as a sorted tuple, refused below minus 100."""
    checked: list[float] = []
    for shock in shocks:
        value = validation.require_number("shock_percent", shock, minimum=-100.0, maximum=10000.0)
        checked.append(value)
    if not checked:
        raise ValidationError("shocks must name at least one percent move")
    return tuple(sorted(set(checked)))


def price_shock_curves(
    store: Store, shocks: typing.Iterable[float] = (-20.0, -10.0, 10.0, 25.0, 50.0)
) -> dict[str, Ledger]:
    """Uniform component-price shock curve per recipe target batch,
    plus single-lot moves through the steepest stated shock.
    """
    moves = _checked_shocks(shocks)
    shock_book = _load(store)
    steepest = max(moves, key=abs)
    shock_ledger: dict[str, Ledger] = {}
    for recipe in shock_book.recipes:
        components = shock_book.included(recipe.id)
        per_kg = _ingredient_cents_per_kg(components)
        base_batch = _batch_ingredient_cents(recipe, per_kg)
        curve: tuple[ShockPoint, ...] = tuple(
            (
                move,
                _money(recipe.target_batch_kg, per_kg * (1.0 + move / 100.0)),
                _money(recipe.target_batch_kg, per_kg * (1.0 + move / 100.0)) - base_batch,
            )
            for move in moves
        )
        single_lot: list[Ledger] = []
        for component in components:
            contribution = component.proportion_percent * component.unit_cost_cents_per_kg / 100.0
            batch_delta = _money(recipe.target_batch_kg, contribution * steepest / 100.0)
            single_lot.append(
                {
                    "seed_lot_id": component.seed_lot_id,
                    "component_role": component.component_role,
                    "shock_percent": steepest,
                    "batch_delta_cents": batch_delta,
                    "cents_per_kg_delta": round(contribution * steepest / 100.0, 2),
                    "ingredient_share_percent": _share(contribution, per_kg),
                }
            )
        single_lot.sort(key=lambda line: -abs(int(str(line["batch_delta_cents"]))))
        shock_ledger[recipe.code] = {
            "recipe_status": recipe.status,
            "target_batch_kg": recipe.target_batch_kg,
            "base_ingredient_cents_per_kg": per_kg,
            "base_batch_ingredient_cents": base_batch,
            "uniform_curve": curve,
            "single_lot_moves": single_lot,
            "worst_single_lot_delta_cents": (
                single_lot[0]["batch_delta_cents"] if single_lot else 0
            ),
        }
    return shock_ledger


def open_draw_exposure(store: Store) -> dict[str, Ledger]:
    """Open runs only: planned draw cents still exposed to price moves
    beside recorded draw cents already locked at snapshot cost.
    """
    exposure_book = _load(store)
    exposure_ledger: dict[str, Ledger] = {}
    for run in exposure_book.runs:
        if not run.open:
            continue
        recipe = exposure_book.recipe(run.recipe_id)
        current = [
            row
            for row in exposure_book.draws.get(run.id, [])
            if row.blend_round == run.blend_round and row.status != "superseded"
        ]
        planned = [row for row in current if row.status == "planned"]
        recorded = [row for row in current if row.recorded]
        exposed_cents = sum(_money(row.planned_kg, row.unit_cost_cents_per_kg) for row in planned)
        locked_cents = sum(row.cost_cents for row in recorded)
        exposure_ledger[run.code] = {
            "recipe_code": recipe.code,
            "run_status": run.status,
            "blend_round": run.blend_round,
            "planned_draws": len(planned),
            "recorded_draws": len(recorded),
            "exposed_planned_kg": round(sum(row.planned_kg for row in planned), 2),
            "exposed_planned_cents": exposed_cents,
            "locked_recorded_kg": round(sum(row.drawn_kg for row in recorded), 2),
            "locked_recorded_cents": locked_cents,
            "exposed_share_percent": _share(exposed_cents, exposed_cents + locked_cents),
            "ten_percent_rise_cents": _money(1.0, exposed_cents * 0.10),
            "due_date": run.due_date.isoformat(),
        }
    return dict(
        sorted(
            exposure_ledger.items(), key=lambda item: -int(str(item[1]["exposed_planned_cents"]))
        )
    )


def _gate_state(
    snapshot: _Snapshot, run: blending.BlendRun
) -> tuple[list[blending.HomogeneitySample], float | None, bool]:
    """Verified current samples, their CV, and the gate verdict."""
    verified = [
        row
        for row in snapshot.samples.get(run.id, [])
        if row.blend_round == run.blend_round and row.status == "verified"
    ]
    markers = [row.marker_percent for row in verified]
    cv: float | None = None
    if len(markers) >= 2:
        mean = sum(markers) / len(markers)
        if mean > 0:
            variance = sum((value - mean) ** 2 for value in markers) / (len(markers) - 1)
            cv = round(math.sqrt(variance) * 100.0 / mean, 2)
    recipe = snapshot.recipe(run.recipe_id)
    breached = any(not row.passed for row in verified) or (
        cv is not None and cv > recipe.max_cv_percent
    )
    return verified, cv, breached


def _next_round_cents(snapshot: _Snapshot, run: blending.BlendRun, tariff: ReworkTariff) -> Ledger:
    """Priced ingredients of one further blending round."""
    recipe = snapshot.recipe(run.recipe_id)
    per_kg = _ingredient_cents_per_kg(snapshot.included(recipe.id))
    redraw = _money(run.planned_batch_kg, per_kg)
    resample = recipe.min_samples * recipe.sample_fee_cents
    total = redraw + recipe.run_fee_cents + resample + tariff.reblend_labour_cents
    return {
        "redraw_cents": redraw,
        "run_fee_cents": recipe.run_fee_cents,
        "resample_cents": resample,
        "labour_cents": tariff.reblend_labour_cents,
        "next_round_total_cents": total,
        "ingredient_cents_per_kg": per_kg,
    }


def homogeneity_failure_cost(store: Store, tariff: ReworkTariff | None = None) -> dict[str, Ledger]:
    """Per run with verified current samples: sunk money at risk,
    failed-assay fees, priced next round where the gate breached, and
    expected rework at the failure_ledger's empirical breach rate.
    """
    failure_tariff = _checked_tariff(tariff)
    failure_book = _load(store)
    states = {run.id: _gate_state(failure_book, run) for run in failure_book.runs}
    judged = [run for run in failure_book.runs if states[run.id][0]]
    breached_runs = [run for run in judged if states[run.id][2]]
    breach_rate = _share(len(breached_runs), len(judged))
    failure_ledger: dict[str, Ledger] = {}
    for run in judged:
        verified, cv, breached = states[run.id]
        recipe = failure_book.recipe(run.recipe_id)
        money = _run_money(failure_book, run)
        failed = [row for row in verified if not row.passed]
        next_round = _next_round_cents(failure_book, run, failure_tariff)
        rework = int(str(next_round["next_round_total_cents"])) if breached else 0
        failure_ledger[run.code] = {
            "recipe_code": recipe.code,
            "run_status": run.status,
            "blend_round": run.blend_round,
            "verified_samples": len(verified),
            "failed_samples": len(failed),
            "failed_share_percent": _share(len(failed), len(verified)),
            "cv_percent": cv,
            "max_cv_percent": recipe.max_cv_percent,
            "gate_breached": breached,
            "sunk_cents_at_risk": money.sunk_cents if breached else 0,
            "sunk_cents_total": money.sunk_cents,
            "failed_sample_fee_cents": len(failed) * recipe.sample_fee_cents,
            "output_kg_at_risk": run.output_kg if breached else 0.0,
            "next_round": next_round,
            "rework_cents": rework,
            "failure_total_cents": (money.sunk_cents + rework) if breached else 0,
            "empirical_breach_rate_percent": breach_rate,
            "expected_rework_cents": (
                _money(
                    1.0,
                    int(str(next_round["next_round_total_cents"])) * breach_rate / 100.0,
                )
                if breach_rate is not None
                else None
            ),
        }
    return failure_ledger


def release_expiry_value_at_risk(
    store: Store,
    *,
    today: datetime.date | None = None,
    horizon_days: int = 180,
) -> dict[str, Ledger]:
    """Standing releases only.  Carrying value phases into risk
    linearly over the horizon; expired weighs in full.  Renewal prices
    a fresh minimum sample set at the recipe sample fee.
    """
    if isinstance(horizon_days, bool) or horizon_days <= 0:
        raise ValidationError(f"horizon_days must be a positive integer: {horizon_days!r}")
    expiry_day = validation.resolve_today(today)
    expiry_book = _load(store)
    expiry_ledger: dict[str, Ledger] = {}
    for run in expiry_book.runs:
        release = expiry_book.standing(run.id)
        if release is None or release.decision != "release":
            continue
        recipe = expiry_book.recipe(run.recipe_id)
        money = _run_money(expiry_book, run)
        carrying = money.carrying_value_cents
        days_left = (
            (release.expiry_date - expiry_day).days if release.expiry_date is not None else None
        )
        if days_left is None:
            band = "no_expiry_stated"
            weight = 0.0
        elif days_left < 0:
            band = "expired"
            weight = 1.0
        elif days_left <= 30:
            band = "within_30_days"
            weight = max(0.0, (horizon_days - days_left) / horizon_days)
        elif days_left <= 90:
            band = "within_90_days"
            weight = max(0.0, (horizon_days - days_left) / horizon_days)
        else:
            band = "beyond_90_days"
            weight = max(0.0, (horizon_days - days_left) / horizon_days)
        renewal = recipe.min_samples * recipe.sample_fee_cents
        expiry_ledger[run.code] = {
            "release_code": release.code,
            "recipe_code": recipe.code,
            "output_kg": run.output_kg,
            "carrying_value_cents": carrying,
            "carrying_cents_per_kg": _per_kg(carrying, run.output_kg),
            "decision_date": release.decision_date.isoformat(),
            "expiry_date": release.expiry_date.isoformat() if release.expiry_date else None,
            "days_to_expiry": days_left,
            "expiry_band": band,
            "horizon_days": horizon_days,
            "value_at_risk_cents": _money(1.0, carrying * weight),
            "value_per_remaining_day_cents": (
                round(carrying / days_left, 2) if days_left is not None and days_left > 0 else None
            ),
            "renewal_sample_cents": renewal,
            "renewal_share_of_value_percent": _share(renewal, carrying),
        }
    return dict(
        sorted(
            expiry_ledger.items(),
            key=lambda item: (
                item[1]["days_to_expiry"] is None,
                int(str(item[1]["days_to_expiry"] or 0)),
            ),
        )
    )


def quarantine_rework_cost(
    store: Store,
    tariff: ReworkTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> dict[str, Ledger]:
    """Quarantined runs priced both ways: reblend (next round plus
    inspection and holding, output credited at the all-in rate) against
    write-off (disposal, no credit).  Sunk cost stands in both totals.
    """
    quarantine_tariff = _checked_tariff(tariff)
    quarantine_day = validation.resolve_today(today)
    quarantine_book = _load(store)
    unit_costs = recipe_unit_costs(store)
    quarantine_ledger: dict[str, Ledger] = {}
    for run in quarantine_book.runs:
        release = quarantine_book.standing(run.id)
        quarantined = run.status == "quarantined" or (
            release is not None and release.decision == "quarantine"
        )
        if not quarantined:
            continue
        recipe = quarantine_book.recipe(run.recipe_id)
        money = _run_money(quarantine_book, run)
        since = run.completed_date or run.planned_date
        held_days = max(0, (quarantine_day - since).days)
        held_kg = run.output_kg if run.output_kg > 0 else run.planned_batch_kg
        holding = _money(held_kg * held_days, quarantine_tariff.holding_cents_per_kg_day)
        next_round = _next_round_cents(quarantine_book, run, quarantine_tariff)
        reblend_incremental = (
            int(str(next_round["next_round_total_cents"]))
            + quarantine_tariff.quarantine_inspection_cents
            + holding
        )
        disposal = _money(held_kg, quarantine_tariff.disposal_cents_per_kg)
        unit = unit_costs[recipe.code]["all_in_cents_per_kg"]
        recovered = _money(run.output_kg, float(str(unit))) if unit is not None else 0
        net_reblend = money.sunk_cents + reblend_incremental - recovered
        net_write_off = money.sunk_cents + disposal
        quarantine_ledger[run.code] = {
            "recipe_code": recipe.code,
            "run_status": run.status,
            "blend_round": run.blend_round,
            "quarantine_decision_code": release.code if release else None,
            "sunk_cents": money.sunk_cents,
            "output_kg": run.output_kg,
            "held_since": since.isoformat(),
            "held_days": held_days,
            "holding_cents": holding,
            "inspection_cents": quarantine_tariff.quarantine_inspection_cents,
            "next_round": next_round,
            "reblend_incremental_cents": reblend_incremental,
            "recovered_value_cents": recovered,
            "net_reblend_cents": net_reblend,
            "disposal_cents": disposal,
            "net_write_off_cents": net_write_off,
            "cheaper_path": "reblend" if net_reblend <= net_write_off else "write_off",
            "saving_cents": abs(net_reblend - net_write_off),
            "break_even_output_kg": (
                round(reblend_incremental / float(str(unit)), 2)
                if unit is not None and float(str(unit)) > 0
                else None
            ),
        }
    return quarantine_ledger


def rejected_write_off_cost(store: Store, tariff: ReworkTariff | None = None) -> dict[str, Ledger]:
    """Rejected and cancelled runs: sunk cost plus disposal over the
    kilograms that existed, for comparison with open quarantine.
    """
    writeoff_tariff = _checked_tariff(tariff)
    writeoff_book = _load(store)
    writeoff_ledger: dict[str, Ledger] = {}
    for run in writeoff_book.runs:
        if run.status not in ("rejected", "cancelled"):
            continue
        money = _run_money(writeoff_book, run)
        kilograms = run.output_kg if run.output_kg > 0 else money.drawn_kg
        disposal = _money(kilograms, writeoff_tariff.disposal_cents_per_kg)
        writeoff_ledger[run.code] = {
            "recipe_code": writeoff_book.recipe(run.recipe_id).code,
            "ending": run.status,
            "blend_round": run.blend_round,
            "sunk_cents": money.sunk_cents,
            "kilograms_written_off": kilograms,
            "disposal_cents": disposal,
            "write_off_total_cents": money.sunk_cents + disposal,
            "status_reason": run.status_reason,
        }
    return writeoff_ledger


def blend_economics_summary(
    store: Store,
    tariff: ReworkTariff | None = None,
    *,
    today: datetime.date | None = None,
) -> Ledger:
    """Nested statement joining the ledgers above: draw spend, fees,
    sunk by ending, released value and expiry risk, quarantine money,
    open exposure, and gate breach rate.  Vocabulary named at zero.
    """
    summary_tariff = _checked_tariff(tariff)
    summary_day = validation.resolve_today(today)
    summary_book = _load(store)
    run_ledger = run_cost_ledger(store)
    expiry = release_expiry_value_at_risk(store, today=summary_day)
    quarantine = quarantine_rework_cost(store, summary_tariff, today=summary_day)
    failures = homogeneity_failure_cost(store, summary_tariff)
    exposure = open_draw_exposure(store)
    by_status: dict[str, Ledger] = {}
    for status in declarations.BLEND_RUN_STATUSES:
        rows = [run for run in summary_book.runs if run.status == status]
        by_status[status] = {
            "runs": len(rows),
            "sunk_cents": sum(int(str(run_ledger[run.code]["sunk_cents"])) for run in rows),
            "output_kg": round(sum(run.output_kg for run in rows), 2),
        }
    decisions: dict[str, int] = dict.fromkeys(declarations.BLEND_RELEASE_DECISIONS, 0)
    for run in summary_book.runs:
        release = summary_book.standing(run.id)
        if release is not None:
            decisions[release.decision] += 1
    released_rows = [run for run in summary_book.runs if run.status == "released"]
    released_sunk = sum(int(str(run_ledger[run.code]["sunk_cents"])) for run in released_rows)
    released_kg = round(sum(run.output_kg for run in released_rows), 2)
    judged = len(failures)
    breached = sum(1 for line in failures.values() if line["gate_breached"])
    return {
        "summary_day": summary_day.isoformat(),
        "recipes": len(summary_book.recipes),
        "runs": len(summary_book.runs),
        "recorded_draw_cents": sum(
            int(str(line["recorded_draw_cents"])) for line in run_ledger.values()
        ),
        "run_fee_cents": sum(run.cost_cents for run in summary_book.runs),
        "sample_fee_cents": sum(int(str(line["sample_fee_cents"])) for line in run_ledger.values()),
        "sunk_cents": sum(int(str(line["sunk_cents"])) for line in run_ledger.values()),
        "by_run_status": by_status,
        "standing_decisions": decisions,
        "released_output_kg": released_kg,
        "released_sunk_cents": released_sunk,
        "released_cents_per_kg": _per_kg(released_sunk, released_kg),
        "released_carrying_value_cents": sum(
            int(str(line["carrying_value_cents"])) for line in expiry.values()
        ),
        "expiry_value_at_risk_cents": sum(
            int(str(line["value_at_risk_cents"])) for line in expiry.values()
        ),
        "expired_releases": sum(1 for line in expiry.values() if line["expiry_band"] == "expired"),
        "quarantined_runs": len(quarantine),
        "quarantine_sunk_cents": sum(int(str(line["sunk_cents"])) for line in quarantine.values()),
        "quarantine_reblend_incremental_cents": sum(
            int(str(line["reblend_incremental_cents"])) for line in quarantine.values()
        ),
        "open_exposed_planned_cents": sum(
            int(str(line["exposed_planned_cents"])) for line in exposure.values()
        ),
        "gate_judged_runs": judged,
        "gate_breached_runs": breached,
        "gate_breach_rate_percent": _share(breached, judged),
        "expected_rework_cents": sum(
            int(str(line["expected_rework_cents"] or 0)) for line in failures.values()
        ),
    }


__all__ = [
    "Ledger",
    "ReworkTariff",
    "ShockPoint",
    "blend_economics_summary",
    "component_lot_exposure",
    "homogeneity_failure_cost",
    "open_draw_exposure",
    "price_shock_curves",
    "quarantine_rework_cost",
    "recipe_unit_costs",
    "rejected_write_off_cost",
    "release_expiry_value_at_risk",
    "run_cost_ledger",
]
