"""Blending depth: briefings, run quality, previews.

The reports count; this module judges. A briefing translates the
blending position into sentences a manager can repeat in a
meeting, with the next action named. Run quality grades how
well an open run stands -- draws recorded, proportions true,
samples verified, variance inside the ceiling, decision in
date -- because a blend released on stale or unchecked samples
is a quality decision made by neglect. Previews rehearse the
gated moves: activating a recipe, completing a run, judging
homogeneity, taking a release decision, and formulating stated
proportions, naming every blocker before the curator commits.

Quality grading in practice:

- Grade open runs: planned, in progress, blended, quarantined.
  A released run is history, and grading history teaches
  nothing -- though run_quality still answers for one, noting
  its standing.
- Missing recorded draws and missing verified samples cost
  most, because release without them is borrowed confidence.
- Failed samples and over-ceiling variance cost separately:
  one wants a position investigated, the other the whole lot
  reblended, and merging them hides which remedy is owed.
- Previews rehearse through the same blocker logic as the
  operations, so ready in preview and refused in operation
  is a defect in one of them, never a difference of opinion.
"""

import datetime

from sementa import (
    blending,
    blending_guidance,
    blending_reports,
    declarations,
    guidance,
    validation,
)
from sementa.blending_notes import method_notes
from sementa.store import Store

# Guidance words live in blending_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = blending_guidance.checklist
glossary = blending_guidance.glossary
frequently_asked = blending_guidance.frequently_asked


def _blending_reading(
    overdue: int, variance: int, unverified: int, failed: int, awaiting: int
) -> str:
    """The one-sentence version of the blending position."""
    if not (overdue or variance or unverified or failed or awaiting):
        return (
            "no run overdue, no blend over the variance ceiling,"
            " no sample unverified or failed; blending is current"
        )
    if overdue:
        return (
            f"{overdue} blending run(s) are past their due date;"
            " finish or cancel them before component reservations"
            " rot into assumptions"
        )
    if variance:
        return (
            f"{variance} blended run(s) are over the homogeneity"
            " variance ceiling; reblend them before bagging"
            " teaches the field what the samples already know"
        )
    if unverified:
        return (
            f"{unverified} homogeneity sample(s) await"
            " verification; no release can lean on them until a"
            " second person checks the figures"
        )
    if failed:
        return (
            f"{failed} verified sample(s) failed the marker"
            " standard; investigate the position, reblend, or"
            " reject -- but decide on the evidence as it stands"
        )
    return (
        f"{awaiting} run(s) await draws or samples; weigh the"
        " components and walk the discharge while the blend is"
        " still one lot and not yet several bags"
    )


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The blending position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue = blending_reports.overdue_runs(store, today=as_of)
    variance = blending_reports.homogeneity_failures(store)
    unverified = blending_reports.unverified_samples(store, today=as_of)
    failed = blending_reports.failed_samples(store)
    awaiting = blending_reports.awaiting_draws(
        store, today=as_of
    ) + blending_reports.awaiting_samples(store, today=as_of)
    dashboard = blending_reports.blending_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _blending_reading(
            len(overdue), len(variance), len(unverified), len(failed), len(awaiting)
        ),
        "overdue_runs": overdue,
        "homogeneity_failures": variance,
        "unverified_samples": len(unverified),
        "failed_samples": len(failed),
        "awaiting_evidence": len(awaiting),
        "census": dashboard["census"],
        "release_outcomes": dashboard["release_outcomes"],
        "component_usage": dashboard["component_usage"],
        "cost_summary": dashboard["cost_summary"],
    }


def run_briefing(
    store: Store, run_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One run's standing, with a plain-language reading."""
    as_of = validation.resolve_today(today)
    summary = blending_reports.run_summary(store, run_id, today=as_of)
    run = blending.get_run(store, run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    release = blending.standing_release(store, run_id)
    stats = blending.homogeneity_stats(store, run_id)
    if release is not None and release.decision == "release":
        reading = (
            f"released for {recipe.purpose} under {release.code}"
            f" to {release.expiry_date}; output lot"
            f" {run.output_lot_code or 'unstated'} may go"
        )
    elif release is not None:
        reading = f"{release.decision} by decision {release.code}: {release.rationale}"
    elif run.status == "planned":
        reading = (
            f"planned {run.planned_batch_kg:g} kg of {recipe.name};"
            " component lots are claimed on paper only until the"
            " run starts and draws record"
        )
    elif run.status == "in_progress":
        totals = blending.draw_totals(store, run)
        reading = (
            f"blending round {run.blend_round}:"
            f" {int(totals['recorded'])} of {int(totals['components'])}"
            f" component draws recorded, {totals['drawn_kg']:g} kg drawn"
        )
    elif run.status == "quarantined":
        reading = (
            f"quarantined: {run.status_reason}; resume into a new"
            " round, or reject through a checked decision"
        )
    elif not blending.release_blockers(store, run_id):
        reading = (
            f"blended and homogeneous: mean marker"
            f" {stats['mean_marker_percent']:g}% at CV"
            f" {stats['cv_percent']:g}%; the run awaits only its"
            " release decision and checker"
        )
    else:
        blockers = "; ".join(blending.release_blockers(store, run_id))
        reading = f"blended but not releasable: {blockers}"
    return {**summary, "reading": reading}


def run_quality(
    store: Store, run_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one run still owed an ending."""
    as_of = validation.resolve_today(today)
    run = blending.get_run(store, run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    draws = blending.current_draws(store, run)
    unrecorded = [row for row in draws if not row.recorded]
    samples = blending.verified_samples(store, run)
    unverified = [
        row
        for row in blending.run_samples(store, run_id)
        if row.blend_round == run.blend_round and row.status == "recorded"
    ]
    stats = blending.homogeneity_stats(store, run_id)
    cv = stats["cv_percent"]
    stale_days = declarations.BLEND_SAMPLE_STALE_DAYS
    grade = guidance.Deductions()
    grade.note(
        f"run is {run.status}; grading is for the record",
        when=not run.open,
    )
    grade.deduct_all(
        (
            (
                25.0,
                f"{len(unrecorded)} component draw(s) unrecorded in round"
                f" {run.blend_round}; proportions are asserted, not weighed",
                run.status in ("in_progress", "blended") and bool(unrecorded),
            ),
            (
                25.0,
                f"{len(samples)} verified sample(s) against a minimum of"
                f" {recipe.min_samples}; homogeneity is asserted, not measured",
                run.status == "blended" and len(samples) < recipe.min_samples,
            ),
            (
                15.0,
                f"{int(str(stats['failed_samples']))} verified sample(s) failed"
                " the marker standard",
                int(str(stats["failed_samples"])) > 0,
            ),
            (
                15.0,
                f"marker CV {cv}% over the {recipe.max_cv_percent:g}% ceiling;"
                " the blend alternates rich and lean",
                cv is not None and float(str(cv)) > recipe.max_cv_percent,
            ),
            (
                10.0,
                f"verified samples older than {stale_days} days; last"
                " season's uniformity does not release this run",
                bool(samples)
                and max((as_of - row.sample_date).days for row in samples) > stale_days,
            ),
            (
                15.0,
                f"run overdue since {run.due_date}; component lots were"
                " reserved against a date, not indefinitely",
                run.open and run.due_date < as_of,
            ),
            (
                5.0,
                f"{len(unverified)} sample(s) awaiting verification",
                bool(unverified),
            ),
            (
                5.0,
                "no equipment recorded; a homogeneity failure cannot be"
                " traced to a mixer nobody named",
                run.open and not run.equipment,
            ),
            (
                5.0,
                "no output lot code stated; bags cannot be labelled"
                " against a lot that has no name",
                run.status == "blended" and not run.output_lot_code,
            ),
            (
                5.0,
                "no notes; formulation reasoning and run deviations unrecorded",
                not run.notes,
            ),
        )
    )
    return grade.payload(
        "run_code",
        run.code,
        status=run.status,
        recipe_code=recipe.code,
        blend_round=run.blend_round,
        verified_samples=len(samples),
        min_samples=recipe.min_samples,
        cv_percent=cv,
        max_cv_percent=recipe.max_cv_percent,
        due_date=run.due_date.isoformat(),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every open run graded, worst first: the call list."""
    open_runs = [
        row
        for row in blending.list_runs(store, limit=10000)
        if row.status in declarations.BLEND_RUN_OPEN_STATUSES
    ]
    return guidance.portfolio(store, open_runs, run_quality, today=today)


def recipe_preview(store: Store, recipe_id: int) -> dict[str, object]:
    """Whether a recipe would activate, every gate rehearsed."""
    recipe = blending.get_recipe(store, recipe_id)
    blockers = blending.recipe_blockers(store, recipe_id)
    return {
        "recipe_code": recipe.code,
        "recipe_status": recipe.status,
        "components": len(blending.included_components(store, recipe_id)),
        "proportion_sum_percent": blending.proportion_sum(store, recipe_id),
        "ready": not blockers,
        "blockers": blockers,
    }


def completion_preview(store: Store, run_id: int) -> dict[str, object]:
    """Whether a run would complete, draws and proportions judged."""
    run = blending.get_run(store, run_id)
    blockers = blending.completion_blockers(store, run_id)
    return {
        "run_code": run.code,
        "run_status": run.status,
        "blend_round": run.blend_round,
        "draw_totals": blending.draw_totals(store, run),
        "actual_proportions": blending.actual_proportions(store, run),
        "ready": not blockers,
        "blockers": blockers,
    }


def homogeneity_preview(store: Store, run_id: int) -> dict[str, object]:
    """The variance gate rehearsed on current verified samples."""
    run = blending.get_run(store, run_id)
    stats = blending.homogeneity_stats(store, run_id)
    blockers = [
        item
        for item in blending.release_blockers(store, run_id)
        if "sample" in item or "variation" in item or "marker" in item
    ]
    return {
        **stats,
        "run_status": run.status,
        "ready": run.status == "blended" and not blockers,
        "blockers": blockers,
    }


def release_preview(store: Store, run_id: int, *, decision: str = "release") -> dict[str, object]:
    """Whether a release decision would stand, gates rehearsed."""
    run = blending.get_run(store, run_id)
    blockers = blending.release_blockers(store, run_id, decision=decision)
    stats = blending.homogeneity_stats(store, run_id)
    return {
        "run_code": run.code,
        "run_status": run.status,
        "decision": decision,
        "operator": run.operator,
        **blending.stats_figures(
            stats, "verified_samples", "mean_marker_percent", "cv_percent", "max_cv_percent"
        ),
        "ready": not blockers,
        "blockers": blockers,
    }


def formulation_preview(
    store: Store,
    *,
    recipe_id: int,
    batch_kg: float = 0.0,
) -> dict[str, object]:
    """Stated formulation scaled to a batch, unrecorded.

    Shares the proportion arithmetic with activation and draw
    seeding, so a preview that sums to 100 and an activation
    that refuses on the sum is a bug in one of them. Batch
    weight defaults to the recipe target.
    """
    recipe = blending.get_recipe(store, recipe_id)
    batch = batch_kg if batch_kg > 0 else recipe.target_batch_kg
    rows: list[dict[str, object]] = []
    for component in blending.included_components(store, recipe_id):
        planned = round(batch * component.proportion_percent / 100.0, 2)
        rows.append(
            {
                "component_id": component.id,
                "seed_lot_id": component.seed_lot_id,
                "component_role": component.component_role,
                "proportion_percent": component.proportion_percent,
                "planned_kg": planned,
                "estimated_cost_cents": round(planned * component.unit_cost_cents_per_kg),
            }
        )
    total = blending.proportion_sum(store, recipe_id)
    blockers = blending.recipe_blockers(store, recipe_id)
    return {
        "recipe_code": recipe.code,
        "batch_kg": batch,
        "proportion_sum_percent": total,
        "sums_to_100": abs(total - 100.0) <= declarations.BLEND_SUM_TOLERANCE_PERCENT,
        "components": rows,
        "estimated_draw_cost_cents": sum(int(str(row["estimated_cost_cents"])) for row in rows),
        "run_fee_cents": recipe.run_fee_cents,
        "ready": not blockers,
        "blockers": blockers,
    }


__all__ = [
    "briefing",
    "checklist",
    "completion_preview",
    "formulation_preview",
    "frequently_asked",
    "glossary",
    "homogeneity_preview",
    "method_notes",
    "portfolio_quality",
    "recipe_preview",
    "release_preview",
    "run_briefing",
    "run_quality",
]
