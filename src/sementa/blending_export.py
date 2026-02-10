"""Blending exports: flat registers a spreadsheet can audit.

Reports queue what demands action today; exports state the whole
register -- every recipe, component, run, draw, homogeneity
sample, and release decision as one flat row each -- for tracing
a bag of blended seed back to the formulation, component lots,
drawn weights, samples, decider, and checker behind its output
lot code. Each register carries its derived figures beside the
stored ones: a recipe's proportion sum and run counts, a draw's
actual proportion against its target, a sample's marker
deviation and verification lag, a release's validity span.

Export discipline:

- Rows are flat and total: no nested payloads, dates in ISO
  form, blanks where a figure does not exist yet (an unrecorded
  draw's actual proportion, an unexpired decision's validity),
  never the word None in a cell. Lists join with semicolons so
  the cell stays one cell.
- Nothing is judged against today. An export taken twice from
  the same register is byte-identical; overdue and expiring
  queues live in reports, and release age is the reader's
  subtraction.
- Draft and retired recipes, removed components, superseded
  draws, samples, and decisions stay in the register. Filtering
  to live work is the reader's pivot, not a deletion.
- Codes travel with every child row (recipe, run, component
  lot), so a merged printout stays attributable without joining
  tables. A draw's actual proportion divides by the total
  recorded draw in its own run and round, as completion judges
  it, and reads blank until the draw itself is recorded.
- Column tuples match row key order exactly, register by
  register, so the CSV header and the JSON row can never argue.
- CSV renders through guidance.render_csv, headers even when a
  register is empty, so partners can template against the shape.
- Money is integer cents in every cell that carries it.
"""

from sementa import blending, declarations, guidance, validation
from sementa.lots import get_lot
from sementa.store import Store

_RECIPE_COLUMNS = (
    "recipe_id",
    "recipe_code",
    "name",
    "crop_name",
    "blend_kind",
    "purpose",
    "target_batch_kg",
    "tolerance_percent",
    "target_marker_percent",
    "max_marker_deviation_percent",
    "max_cv_percent",
    "min_samples",
    "min_germination_percent",
    "min_purity_percent",
    "max_moisture_percent",
    "run_fee_cents",
    "sample_fee_cents",
    "status",
    "status_reason",
    "accepting",
    "included_components",
    "removed_components",
    "proportion_sum_percent",
    "run_count",
    "open_run_count",
    "released_run_count",
    "notes",
)
_COMPONENT_COLUMNS = (
    "component_id",
    "component_code",
    "recipe_code",
    "seed_lot_id",
    "seed_lot_code",
    "seed_lot_status",
    "component_role",
    "proportion_percent",
    "unit_cost_cents_per_kg",
    "sequence",
    "status",
    "status_reason",
    "included",
    "draw_count",
    "recorded_draw_count",
    "drawn_kg_total",
    "draw_cost_cents_total",
    "notes",
)
_RUN_COLUMNS = (
    "run_id",
    "run_code",
    "recipe_code",
    "blend_kind",
    "purpose",
    "crop_name",
    "output_lot_code",
    "operator",
    "equipment",
    "planned_batch_kg",
    "additive_kg",
    "output_kg",
    "loss_kg",
    "blend_round",
    "planned_date",
    "due_date",
    "started_date",
    "completed_date",
    "cost_cents",
    "status",
    "status_reason",
    "open",
    "current_draws",
    "current_draws_recorded",
    "drawn_kg_current_round",
    "verified_samples_current_round",
    "min_samples",
    "mean_marker_percent",
    "cv_percent",
    "max_cv_percent",
    "failed_samples_current_round",
    "standing_release_code",
    "standing_release_decision",
    "standing_release_expiry_date",
    "notes",
)
_DRAW_COLUMNS = (
    "draw_id",
    "draw_code",
    "run_code",
    "recipe_code",
    "component_code",
    "seed_lot_id",
    "seed_lot_code",
    "blend_round",
    "target_proportion_percent",
    "planned_kg",
    "drawn_kg",
    "actual_proportion_percent",
    "deviation_percent",
    "within_tolerance",
    "unit_cost_cents_per_kg",
    "cost_cents",
    "drawn_by",
    "drawn_date",
    "status",
    "status_reason",
    "recorded",
    "notes",
)
_SAMPLE_COLUMNS = (
    "sample_id",
    "sample_code",
    "run_code",
    "recipe_code",
    "blend_round",
    "sample_point",
    "sampler",
    "sample_date",
    "sample_kg",
    "marker_percent",
    "target_marker_percent",
    "max_marker_deviation_percent",
    "deviation_percent",
    "germination_percent",
    "purity_percent",
    "moisture_percent",
    "verdict",
    "passed",
    "failure_reasons",
    "verified_by",
    "verified_date",
    "verification_lag_days",
    "status",
    "status_reason",
    "notes",
)
_RELEASE_COLUMNS = (
    "release_id",
    "release_code",
    "run_code",
    "recipe_code",
    "output_lot_code",
    "decision",
    "decided_by",
    "checked_by",
    "operator",
    "decision_date",
    "expiry_date",
    "validity_days",
    "rationale",
    "status",
    "status_reason",
    "standing",
    "notes",
)


def recipe_register(store: Store) -> list[dict[str, object]]:
    """Every recipe, formulation targets and child counts stated."""
    rows: list[dict[str, object]] = []
    for recipe in blending.list_recipes(store, limit=10000):
        components = blending.recipe_components(store, recipe.id)
        runs = blending.recipe_runs(store, recipe.id)
        rows.append(
            {
                "recipe_id": recipe.id,
                "recipe_code": recipe.code,
                "name": recipe.name,
                "crop_name": recipe.crop_name,
                "blend_kind": recipe.blend_kind,
                "purpose": recipe.purpose,
                "target_batch_kg": recipe.target_batch_kg,
                "tolerance_percent": recipe.tolerance_percent,
                "target_marker_percent": recipe.target_marker_percent,
                "max_marker_deviation_percent": recipe.max_marker_deviation_percent,
                "max_cv_percent": recipe.max_cv_percent,
                "min_samples": recipe.min_samples,
                "min_germination_percent": recipe.min_germination_percent,
                "min_purity_percent": recipe.min_purity_percent,
                "max_moisture_percent": recipe.max_moisture_percent,
                "run_fee_cents": recipe.run_fee_cents,
                "sample_fee_cents": recipe.sample_fee_cents,
                "status": recipe.status,
                "status_reason": recipe.status_reason,
                "accepting": recipe.accepting,
                "included_components": sum(1 for row in components if row.included),
                "removed_components": sum(1 for row in components if not row.included),
                "proportion_sum_percent": blending.proportion_sum(store, recipe.id),
                "run_count": len(runs),
                "open_run_count": sum(1 for row in runs if row.open),
                "released_run_count": sum(1 for row in runs if row.status == "released"),
                "notes": recipe.notes,
            }
        )
    return rows


def component_register(store: Store) -> list[dict[str, object]]:
    """Every component, its lot and drawn totals beside the share."""
    draws = blending.list_draws(store, limit=10000)
    rows: list[dict[str, object]] = []
    for component in blending.list_components(store, limit=10000):
        recipe = blending.get_recipe(store, component.recipe_id)
        lot = get_lot(store, component.seed_lot_id)
        mine = [row for row in draws if row.component_id == component.id]
        recorded = [row for row in mine if row.recorded]
        rows.append(
            {
                "component_id": component.id,
                "component_code": component.code,
                "recipe_code": recipe.code,
                "seed_lot_id": component.seed_lot_id,
                "seed_lot_code": lot.code,
                "seed_lot_status": lot.status,
                "component_role": component.component_role,
                "proportion_percent": component.proportion_percent,
                "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
                "sequence": component.sequence,
                "status": component.status,
                "status_reason": component.status_reason,
                "included": component.included,
                "draw_count": len(mine),
                "recorded_draw_count": len(recorded),
                "drawn_kg_total": round(sum(row.drawn_kg for row in recorded), 2),
                "draw_cost_cents_total": sum(row.cost_cents for row in recorded),
                "notes": component.notes,
            }
        )
    return rows


def run_register(store: Store) -> list[dict[str, object]]:
    """Every run flat, current-round evidence and release stated.

    Loss reads blank until output is weighed; mean marker and
    coefficient of variation read blank until verified samples
    exist to compute them, never as an invented zero.
    """
    rows: list[dict[str, object]] = []
    for run in blending.list_runs(store, limit=10000):
        recipe = blending.get_recipe(store, run.recipe_id)
        totals = blending.draw_totals(store, run)
        stats = blending.homogeneity_stats(store, run.id)
        release = blending.standing_release(store, run.id)
        mean_marker = stats["mean_marker_percent"]
        cv = stats["cv_percent"]
        rows.append(
            {
                "run_id": run.id,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "blend_kind": recipe.blend_kind,
                "purpose": recipe.purpose,
                "crop_name": recipe.crop_name,
                "output_lot_code": run.output_lot_code,
                "operator": run.operator,
                "equipment": run.equipment,
                "planned_batch_kg": run.planned_batch_kg,
                "additive_kg": run.additive_kg,
                "output_kg": run.output_kg,
                "loss_kg": (
                    round(totals["drawn_kg"] + run.additive_kg - run.output_kg, 2)
                    if run.output_kg
                    else ""
                ),
                "blend_round": run.blend_round,
                "planned_date": run.planned_date.isoformat(),
                "due_date": run.due_date.isoformat(),
                "started_date": run.started_date.isoformat() if run.started_date else "",
                "completed_date": run.completed_date.isoformat() if run.completed_date else "",
                "cost_cents": run.cost_cents,
                "status": run.status,
                "status_reason": run.status_reason,
                "open": run.open,
                "current_draws": int(totals["components"]),
                "current_draws_recorded": int(totals["recorded"]),
                "drawn_kg_current_round": totals["drawn_kg"],
                "verified_samples_current_round": stats["verified_samples"],
                "min_samples": stats["min_samples"],
                "mean_marker_percent": mean_marker if mean_marker is not None else "",
                "cv_percent": cv if cv is not None else "",
                "max_cv_percent": stats["max_cv_percent"],
                "failed_samples_current_round": stats["failed_samples"],
                "standing_release_code": release.code if release else "",
                "standing_release_decision": release.decision if release else "",
                "standing_release_expiry_date": (
                    release.expiry_date.isoformat() if release and release.expiry_date else ""
                ),
                "notes": run.notes,
            }
        )
    return rows


def draw_register(store: Store) -> list[dict[str, object]]:
    """Every draw flat, actual proportion beside its target.

    Actual proportion divides by the total recorded draw in the
    draw's own run and round -- superseded draws excluded from
    both sides, as completion judges -- and deviation and
    tolerance read blank until the draw is recorded.
    """
    draws = blending.list_draws(store, limit=10000)
    totals: dict[tuple[int, int], float] = {}
    for draw in draws:
        if draw.recorded:
            key = (draw.run_id, draw.blend_round)
            totals[key] = round(totals.get(key, 0.0) + draw.drawn_kg, 2)
    rows: list[dict[str, object]] = []
    for draw in draws:
        run = blending.get_run(store, draw.run_id)
        recipe = blending.get_recipe(store, run.recipe_id)
        component = blending.get_component(store, draw.component_id)
        total = totals.get((draw.run_id, draw.blend_round), 0.0)
        if draw.recorded and total > 0:
            actual: object = round(draw.drawn_kg * 100.0 / total, 2)
            deviation: object = round(abs(float(str(actual)) - draw.target_proportion_percent), 2)
            within: object = float(str(deviation)) <= recipe.tolerance_percent
        else:
            actual = ""
            deviation = ""
            within = ""
        rows.append(
            {
                "draw_id": draw.id,
                "draw_code": draw.code,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "component_code": component.code,
                "seed_lot_id": draw.seed_lot_id,
                "seed_lot_code": get_lot(store, draw.seed_lot_id).code,
                "blend_round": draw.blend_round,
                "target_proportion_percent": draw.target_proportion_percent,
                "planned_kg": draw.planned_kg,
                "drawn_kg": draw.drawn_kg,
                "actual_proportion_percent": actual,
                "deviation_percent": deviation,
                "within_tolerance": within,
                "unit_cost_cents_per_kg": draw.unit_cost_cents_per_kg,
                "cost_cents": draw.cost_cents,
                "drawn_by": draw.drawn_by,
                "drawn_date": draw.drawn_date.isoformat() if draw.drawn_date else "",
                "status": draw.status,
                "status_reason": draw.status_reason,
                "recorded": draw.recorded,
                "notes": draw.notes,
            }
        )
    return rows


def sample_register(store: Store) -> list[dict[str, object]]:
    """Every homogeneity sample flat, figures beside their snapshot."""
    rows: list[dict[str, object]] = []
    for sample in blending.list_samples(store, limit=10000):
        run = blending.get_run(store, sample.run_id)
        recipe = blending.get_recipe(store, run.recipe_id)
        rows.append(
            {
                "sample_id": sample.id,
                "sample_code": sample.code,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "blend_round": sample.blend_round,
                "sample_point": sample.sample_point,
                "sampler": sample.sampler,
                "sample_date": sample.sample_date.isoformat(),
                "sample_kg": sample.sample_kg,
                "marker_percent": sample.marker_percent,
                "target_marker_percent": sample.target_marker_percent,
                "max_marker_deviation_percent": sample.max_marker_deviation_percent,
                "deviation_percent": sample.deviation_percent,
                "germination_percent": sample.germination_percent,
                "purity_percent": sample.purity_percent,
                "moisture_percent": sample.moisture_percent,
                "verdict": sample.verdict,
                "passed": sample.passed,
                "failure_reasons": sample.failure_reasons,
                "verified_by": sample.verified_by,
                "verified_date": sample.verified_date.isoformat() if sample.verified_date else "",
                "verification_lag_days": (
                    (sample.verified_date - sample.sample_date).days if sample.verified_date else ""
                ),
                "status": sample.status,
                "status_reason": sample.status_reason,
                "notes": sample.notes,
            }
        )
    return rows


def release_register(store: Store) -> list[dict[str, object]]:
    """Every release decision flat, decider and checker stated."""
    rows: list[dict[str, object]] = []
    for release in blending.list_releases(store, limit=10000):
        run = blending.get_run(store, release.run_id)
        recipe = blending.get_recipe(store, run.recipe_id)
        rows.append(
            {
                "release_id": release.id,
                "release_code": release.code,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "output_lot_code": run.output_lot_code,
                "decision": release.decision,
                "decided_by": release.decided_by,
                "checked_by": release.checked_by,
                "operator": run.operator,
                "decision_date": release.decision_date.isoformat(),
                "expiry_date": release.expiry_date.isoformat() if release.expiry_date else "",
                "validity_days": (
                    (release.expiry_date - release.decision_date).days
                    if release.expiry_date
                    else ""
                ),
                "rationale": release.rationale,
                "status": release.status,
                "status_reason": release.status_reason,
                "standing": release.standing,
                "notes": release.notes,
            }
        )
    return rows


def export_summary(store: Store) -> dict[str, object]:
    """Cover sheet: register sizes, statuses, and totals.

    The cover sheet for an export bundle: how many rows each
    register holds, where they stand, and the kilograms and
    cents the registers add up to, so a truncated file is caught
    by its own summary before anyone pivots it.
    """
    recipes = blending.list_recipes(store, limit=10000)
    components = blending.list_components(store, limit=10000)
    runs = blending.list_runs(store, limit=10000)
    draws = blending.list_draws(store, limit=10000)
    samples = blending.list_samples(store, limit=10000)
    releases = blending.list_releases(store, limit=10000)
    recorded = [row for row in draws if row.recorded]
    return {
        "recipes": len(recipes),
        "recipes_by_status": validation.status_counts(declarations.BLEND_RECIPE_STATUSES, recipes),
        "recipes_by_kind": {
            kind: sum(1 for row in recipes if row.blend_kind == kind)
            for kind in declarations.BLEND_KINDS
        },
        "components": len(components),
        "components_by_status": validation.status_counts(
            declarations.BLEND_COMPONENT_STATUSES, components
        ),
        "runs": len(runs),
        "runs_by_status": validation.status_counts(declarations.BLEND_RUN_STATUSES, runs),
        "planned_batch_kg_total": round(sum(row.planned_batch_kg for row in runs), 2),
        "output_kg_total": round(sum(row.output_kg for row in runs), 2),
        "run_fee_cents_total": sum(row.cost_cents for row in runs),
        "draws": len(draws),
        "draws_by_status": validation.status_counts(declarations.BLEND_DRAW_STATUSES, draws),
        "drawn_kg_total": round(sum(row.drawn_kg for row in recorded), 2),
        "draw_cost_cents_total": sum(row.cost_cents for row in recorded),
        "samples": len(samples),
        "samples_by_status": validation.status_counts(declarations.BLEND_SAMPLE_STATUSES, samples),
        "samples_by_verdict": {
            verdict: sum(1 for row in samples if row.verdict == verdict)
            for verdict in declarations.BLEND_VERDICTS
        },
        "releases": len(releases),
        "releases_by_status": validation.status_counts(
            declarations.BLEND_RELEASE_STATUSES, releases
        ),
        "releases_by_decision": {
            decision: sum(1 for row in releases if row.decision == decision)
            for decision in declarations.BLEND_RELEASE_DECISIONS
        },
    }


def recipes_csv(store: Store) -> str:
    """The recipe register as CSV, headers even when empty."""
    return guidance.render_csv(list(_RECIPE_COLUMNS), recipe_register(store))


def components_csv(store: Store) -> str:
    """The component register as CSV."""
    return guidance.render_csv(list(_COMPONENT_COLUMNS), component_register(store))


def runs_csv(store: Store) -> str:
    """The run register as CSV."""
    return guidance.render_csv(list(_RUN_COLUMNS), run_register(store))


def draws_csv(store: Store) -> str:
    """The draw register as CSV."""
    return guidance.render_csv(list(_DRAW_COLUMNS), draw_register(store))


def samples_csv(store: Store) -> str:
    """The sample register as CSV."""
    return guidance.render_csv(list(_SAMPLE_COLUMNS), sample_register(store))


def releases_csv(store: Store) -> str:
    """The release register as CSV."""
    return guidance.render_csv(list(_RELEASE_COLUMNS), release_register(store))


__all__ = [
    "component_register",
    "components_csv",
    "draw_register",
    "draws_csv",
    "export_summary",
    "recipe_register",
    "recipes_csv",
    "release_register",
    "releases_csv",
    "run_register",
    "runs_csv",
    "sample_register",
    "samples_csv",
]
