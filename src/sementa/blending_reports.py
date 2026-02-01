"""Blending reports: what is stuck, what failed, what is due.

The core module records recipes, components, runs, draws,
samples, and releases; these reports read them back as blending
management. Four questions dominate the morning. What is stuck
-- runs awaiting draws, blended runs awaiting samples, samples
recorded but unverified, runs past their due date. What the
evidence says -- samples that failed the marker standard, and
blended runs whose coefficient of variation refuses release
even though no single sample failed. What the lots say -- which
component lots have been drawn, how many kilograms, at what
cost. And what time is doing -- releases expiring with the
blended lot still in store.

Reading the numbers honestly:

- A run's standing is its current round. Draws and samples from
  before a quarantine-and-reblend are history; neither releases
  the new round.
- Outcome counts read standing releases only; a superseded
  decision is history, not a second vote.
- Overdue is judged by date against today; status alone never
  hides a missed blending date.
- Money is integer cents throughout, stated per stream so run
  fees, sample fees, and component draw costs never blur into
  one reassuring total.
- The census names every kind and status even at zero, so the
  grid's shape never changes between meetings.
"""

import datetime

from sementa import blending, declarations, validation
from sementa.lots import get_lot
from sementa.store import Store


def blending_census(store: Store) -> dict[str, object]:
    """Runs by blend kind and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        kind: dict.fromkeys(declarations.BLEND_RUN_STATUSES, 0) for kind in declarations.BLEND_KINDS
    }
    for run in blending.list_runs(store, limit=10000):
        recipe = blending.get_recipe(store, run.recipe_id)
        grid[recipe.blend_kind][run.status] += 1
    kind_rows = [
        {"blend_kind": kind, **grid[kind], "total": sum(grid[kind].values())}
        for kind in declarations.BLEND_KINDS
    ]
    return {
        "blend_kinds": kind_rows,
        "runs_by_status": {
            status: sum(grid[kind][status] for kind in grid)
            for status in declarations.BLEND_RUN_STATUSES
        },
        "recipes_by_status": store.grouped_counts("blend_recipes", "status"),
        "recipes_by_purpose": store.grouped_counts("blend_recipes", "purpose"),
        "components_by_status": store.grouped_counts("blend_components", "status"),
        "draws_by_status": store.grouped_counts("blend_draws", "status"),
        "samples_by_status": store.grouped_counts("blend_samples", "status"),
        "samples_by_verdict": store.grouped_counts("blend_samples", "verdict"),
        "releases_by_decision": store.grouped_counts("blend_releases", "decision"),
        "releases_by_status": store.grouped_counts("blend_releases", "status"),
    }


def _run_queue(
    store: Store, runs: list[blending.BlendRun], as_of: datetime.date
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for run in runs:
        row = blending.run_row(store, run)
        row["days_to_due"] = (run.due_date - as_of).days
        row["age_days"] = (as_of - run.planned_date).days
        rows.append(row)
    rows.sort(key=lambda row: (str(row["due_date"]), str(row["run_code"])))
    return rows


def _open_runs(store: Store) -> list[blending.BlendRun]:
    return [
        row
        for row in blending.list_runs(store, limit=10000)
        if row.status in declarations.BLEND_RUN_OPEN_STATUSES
    ]


def awaiting_draws(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """In-progress runs with component draws still unrecorded."""
    as_of = validation.resolve_today(today)
    waiting = [
        row
        for row in _open_runs(store)
        if row.status == "in_progress"
        and any(not draw.recorded for draw in blending.current_draws(store, row))
    ]
    return _run_queue(store, waiting, as_of)


def awaiting_samples(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Blended runs short of the recipe's verified sample count."""
    as_of = validation.resolve_today(today)
    waiting = []
    for run in _open_runs(store):
        if run.status != "blended":
            continue
        recipe = blending.get_recipe(store, run.recipe_id)
        if len(blending.verified_samples(store, run)) < recipe.min_samples:
            waiting.append(run)
    return _run_queue(store, waiting, as_of)


def awaiting_release(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Blended runs whose release gate passes: the decider's queue."""
    as_of = validation.resolve_today(today)
    ready = [
        row
        for row in _open_runs(store)
        if row.status == "blended" and not blending.release_blockers(store, row.id)
    ]
    return _run_queue(store, ready, as_of)


def overdue_runs(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open runs past their due date, longest overdue first."""
    as_of = validation.resolve_today(today)
    overdue = [row for row in _open_runs(store) if row.due_date < as_of]
    rows = _run_queue(store, overdue, as_of)
    rows.sort(key=lambda row: int(str(row["days_to_due"])))
    return rows


def unverified_samples(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Recorded samples awaiting a second person, oldest first."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for sample in blending.list_samples(store, status="recorded", limit=10000):
        run = blending.get_run(store, sample.run_id)
        rows.append(
            {
                "sample_code": sample.code,
                "run_code": run.code,
                "blend_round": sample.blend_round,
                "sample_point": sample.sample_point,
                "sampler": sample.sampler,
                "sample_date": sample.sample_date.isoformat(),
                "age_days": (as_of - sample.sample_date).days,
                "marker_percent": sample.marker_percent,
                "verdict": sample.verdict,
                "failure_reasons": sample.failure_reasons,
            }
        )
    rows.sort(key=lambda row: (str(row["sample_date"]), str(row["sample_code"])))
    return rows


def failed_samples(store: Store) -> list[dict[str, object]]:
    """Verified samples that failed, the standard missed named."""
    rows: list[dict[str, object]] = []
    for sample in blending.list_samples(store, status="verified", verdict="fail", limit=10000):
        run = blending.get_run(store, sample.run_id)
        rows.append(
            {
                "sample_code": sample.code,
                "run_code": run.code,
                "blend_round": sample.blend_round,
                "sample_point": sample.sample_point,
                "sampler": sample.sampler,
                "sample_date": sample.sample_date.isoformat(),
                "marker_percent": sample.marker_percent,
                "target_marker_percent": sample.target_marker_percent,
                "deviation_percent": sample.deviation_percent,
                "failure_reasons": sample.failure_reasons,
            }
        )
    return rows


def homogeneity_failures(store: Store) -> list[dict[str, object]]:
    """Blended runs the variance gate refuses, statistics stated.

    A run can land here with no failed sample: every marker
    inside its deviation band, alternating rich and lean, mean
    on target, coefficient of variation over the ceiling. That
    is the blend homogeneity testing exists to refuse.
    """
    rows: list[dict[str, object]] = []
    for run in blending.list_runs(store, status="blended", limit=10000):
        stats = blending.homogeneity_stats(store, run.id)
        cv = stats["cv_percent"]
        if cv is None or float(str(cv)) <= float(str(stats["max_cv_percent"])):
            continue
        rows.append(
            {
                "run_code": run.code,
                "recipe_code": blending.get_recipe(store, run.recipe_id).code,
                "blend_round": run.blend_round,
                "verified_samples": stats["verified_samples"],
                "mean_marker_percent": stats["mean_marker_percent"],
                "target_marker_percent": stats["target_marker_percent"],
                "std_dev_percent": stats["std_dev_percent"],
                "cv_percent": cv,
                "max_cv_percent": stats["max_cv_percent"],
                "failed_samples": stats["failed_samples"],
            }
        )
    rows.sort(key=lambda row: -float(str(row["cv_percent"])))
    return rows


def release_outcomes(store: Store) -> list[dict[str, object]]:
    """Standing release decisions by kind, zeros named."""
    rows: list[dict[str, object]] = []
    standing = [row for row in blending.list_releases(store, limit=10000) if row.standing]
    for decision in declarations.BLEND_RELEASE_DECISIONS:
        subset = [row for row in standing if row.decision == decision]
        rows.append({"decision": decision, "total": len(subset)})
    return rows


def component_usage(store: Store) -> list[dict[str, object]]:
    """Kilograms and cents drawn per component lot, all rounds.

    Recorded draws only, superseded draws excluded: this is seed
    the register says moved, stated per lot so a component lot
    drawn across many recipes shows its total claim.
    """
    by_lot: dict[int, dict[str, object]] = {}
    for draw in blending.list_draws(store, status="recorded", limit=10000):
        entry = by_lot.setdefault(
            draw.seed_lot_id,
            {
                "seed_lot_id": draw.seed_lot_id,
                "seed_lot_code": get_lot(store, draw.seed_lot_id).code,
                "draws": 0,
                "drawn_kg": 0.0,
                "cost_cents": 0,
            },
        )
        entry["draws"] = int(str(entry["draws"])) + 1
        entry["drawn_kg"] = round(float(str(entry["drawn_kg"])) + draw.drawn_kg, 2)
        entry["cost_cents"] = int(str(entry["cost_cents"])) + draw.cost_cents
    rows = list(by_lot.values())
    rows.sort(key=lambda row: str(row["seed_lot_code"]))
    return rows


def expiring_releases(
    store: Store, *, today: datetime.date | None = None, within_days: int = 30
) -> list[dict[str, object]]:
    """Standing releases expiring inside the window, soonest first."""
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=within_days)
    rows: list[dict[str, object]] = []
    for release in blending.list_releases(store, limit=10000):
        if not release.standing or release.decision != "release":
            continue
        if release.expiry_date is None or release.expiry_date > horizon:
            continue
        run = blending.get_run(store, release.run_id)
        rows.append(
            {
                "release_code": release.code,
                "run_code": run.code,
                "output_lot_code": run.output_lot_code,
                "expiry_date": release.expiry_date.isoformat(),
                "days_to_expiry": (release.expiry_date - as_of).days,
            }
        )
    rows.sort(key=lambda row: str(row["expiry_date"]))
    return rows


def cost_summary(store: Store) -> dict[str, object]:
    """Blending money in cents, stream by stream.

    Run fees are the snapshots charged at planning; sample fees
    are the recipe rate times the verified sample count, stated
    as such so nobody mistakes an estimate for an invoice; draw
    costs are recorded kilograms times component unit costs.
    """
    runs = blending.list_runs(store, limit=10000)
    verified = [
        row for row in blending.list_samples(store, limit=10000) if row.status == "verified"
    ]

    def sample_fee(run_id: int) -> int:
        run = blending.get_run(store, run_id)
        return blending.get_recipe(store, run.recipe_id).sample_fee_cents

    recorded = blending.list_draws(store, status="recorded", limit=10000)
    return {
        "run_fee_cents": sum(row.cost_cents for row in runs),
        "runs_charged": len(runs),
        "sample_fee_cents": sum(sample_fee(row.run_id) for row in verified),
        "verified_samples": len(verified),
        "draw_cost_cents": sum(row.cost_cents for row in recorded),
        "recorded_draws": len(recorded),
        "drawn_kg": round(sum(row.drawn_kg for row in recorded), 2),
    }


def recipe_summary(store: Store, recipe_id: int) -> dict[str, object]:
    """One recipe whole: components, proportions, runs, outcomes."""
    recipe = blending.get_recipe(store, recipe_id)
    runs = blending.recipe_runs(store, recipe_id)
    components = []
    for component in blending.recipe_components(store, recipe_id):
        lot = get_lot(store, component.seed_lot_id)
        components.append(
            {
                **component.as_dict(),
                "seed_lot_code": lot.code,
                "seed_lot_status": lot.status,
                "quantity_seeds": lot.quantity_seeds,
                "usable_blockers": blending.lot_usable_blockers(store, lot),
            }
        )
    return {
        "recipe": recipe.as_dict(),
        "components": components,
        "proportion_sum_percent": blending.proportion_sum(store, recipe_id),
        "activation_blockers": blending.recipe_blockers(store, recipe_id),
        "runs": len(runs),
        "open_runs": sum(1 for row in runs if row.open),
        "runs_by_status": {
            status: sum(1 for row in runs if row.status == status)
            for status in declarations.BLEND_RUN_STATUSES
        },
        "run_fee_cents": sum(row.cost_cents for row in runs),
    }


def run_summary(
    store: Store, run_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One run whole: draws, proportions, samples, releases."""
    as_of = validation.resolve_today(today)
    run = blending.get_run(store, run_id)
    row = blending.run_row(store, run)
    return {
        **row,
        "as_of": as_of.isoformat(),
        "days_to_due": (run.due_date - as_of).days,
        "draws": [item.as_dict() for item in blending.run_draws(store, run_id)],
        "actual_proportions": blending.actual_proportions(store, run),
        "samples": [item.as_dict() for item in blending.run_samples(store, run_id)],
        "homogeneity": blending.homogeneity_stats(store, run_id),
        "releases": [item.as_dict() for item in blending.run_releases(store, run_id)],
        "release_blockers": blending.release_blockers(store, run_id),
    }


def blending_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The blending position, attention named, healthy stated."""
    as_of = validation.resolve_today(today)
    overdue = overdue_runs(store, today=as_of)
    unverified = unverified_samples(store, today=as_of)
    failed = failed_samples(store)
    variance = homogeneity_failures(store)
    expiring = [
        row for row in expiring_releases(store, today=as_of) if int(str(row["days_to_expiry"])) < 0
    ]
    attention = validation.attention_lines(
        (len(overdue), "{n} blending run(s) past their due date"),
        (len(unverified), "{n} homogeneity sample(s) awaiting verification"),
        (len(failed), "{n} verified homogeneity sample(s) failed"),
        (len(variance), "{n} blended run(s) over the homogeneity variance ceiling"),
        (len(expiring), "{n} release(s) expired with the blend still standing"),
    )
    return validation.dashboard(
        attention,
        as_of=as_of.isoformat(),
        census=blending_census(store),
        awaiting_draws=len(awaiting_draws(store, today=as_of)),
        awaiting_samples=len(awaiting_samples(store, today=as_of)),
        awaiting_release=len(awaiting_release(store, today=as_of)),
        overdue_runs=overdue,
        unverified_samples=len(unverified),
        homogeneity_failures=variance,
        release_outcomes=release_outcomes(store),
        component_usage=component_usage(store),
        cost_summary=cost_summary(store),
    )


__all__ = [
    "awaiting_draws",
    "awaiting_release",
    "awaiting_samples",
    "blending_census",
    "blending_dashboard",
    "component_usage",
    "cost_summary",
    "expiring_releases",
    "failed_samples",
    "homogeneity_failures",
    "overdue_runs",
    "recipe_summary",
    "release_outcomes",
    "run_summary",
    "unverified_samples",
]
