"""Blending history: traceability from formulation to release and back.

Reports say what stands now; history answers the question asked
after something goes wrong. A grower finds a blended lot that
germinates unevenly -- which recipe formulated it, from which
component lots in what proportions, drawn by whom, sampled where,
released by which decider and checker, and was that decision
superseded? Or the other way round: a component lot is found
mislabelled -- which recipes name it, which runs drew it, which
output lots carry it, and which of those already released?

Six traces walk the same chain from six starting points: recipe,
component, run, draw, sample, and release. Every trace is
read-only and built from the recorded formulation, draws,
samples, and decisions, never from current standing arithmetic
alone, so a retired recipe, removed component, superseded draw,
resampled probe, or overturned decision still traces.

Reading the traces honestly:

- Sample verdicts are read off their snapshotted marker target,
  as recorded; a trace never re-judges last round's blend
  against a recipe edited since -- and an active recipe cannot
  be edited, which is the point of freezing it.
- Money is integer cents and kilograms are as recorded, so a
  run trace reconciles with its draw register row for row.
- Timelines order dated facts as recorded; an event with no
  date yet (an unrecorded draw, an unverified sample) is absent
  from the timeline and present in its register rows, never
  dated by invention. Recipes and components carry no business
  date of their own, so their traces timeline their runs.
- Unknown ids raise through the core getters, like every other
  blending lookup.
"""

import datetime

from sementa import blending, guidance, validation
from sementa.lots import get_lot
from sementa.store import Store


def _recipe_row(store: Store, recipe: blending.BlendRecipe) -> dict[str, object]:
    """One recipe compactly: formulation, targets, standing."""
    return {
        "recipe_id": recipe.id,
        "recipe_code": recipe.code,
        "name": recipe.name,
        "crop_name": recipe.crop_name,
        "blend_kind": recipe.blend_kind,
        "purpose": recipe.purpose,
        "target_batch_kg": recipe.target_batch_kg,
        "tolerance_percent": recipe.tolerance_percent,
        "target_marker_percent": recipe.target_marker_percent,
        "max_cv_percent": recipe.max_cv_percent,
        "min_samples": recipe.min_samples,
        "run_fee_cents": recipe.run_fee_cents,
        "sample_fee_cents": recipe.sample_fee_cents,
        "status": recipe.status,
        "status_reason": recipe.status_reason,
        "proportion_sum_percent": blending.proportion_sum(store, recipe.id),
    }


def _component_row(store: Store, component: blending.BlendComponent) -> dict[str, object]:
    """One component with its lot named beside the proportion."""
    lot = get_lot(store, component.seed_lot_id)
    return {
        "component_id": component.id,
        "component_code": component.code,
        "recipe_id": component.recipe_id,
        "seed_lot_id": component.seed_lot_id,
        "seed_lot_code": lot.code,
        "seed_lot_status": lot.status,
        "component_role": component.component_role,
        "proportion_percent": component.proportion_percent,
        "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
        "sequence": component.sequence,
        "status": component.status,
        "status_reason": component.status_reason,
    }


def _run_row(store: Store, run: blending.BlendRun) -> dict[str, object]:
    """One run with draws, homogeneity, and release standing."""
    return blending.run_row(store, run)


def _draw_row(store: Store, draw: blending.BlendDraw) -> dict[str, object]:
    """One draw flat, planned beside recorded, lot named."""
    return {
        "draw_id": draw.id,
        "draw_code": draw.code,
        "run_id": draw.run_id,
        "component_id": draw.component_id,
        "seed_lot_id": draw.seed_lot_id,
        "seed_lot_code": get_lot(store, draw.seed_lot_id).code,
        "blend_round": draw.blend_round,
        "target_proportion_percent": draw.target_proportion_percent,
        "planned_kg": draw.planned_kg,
        "drawn_kg": draw.drawn_kg,
        "unit_cost_cents_per_kg": draw.unit_cost_cents_per_kg,
        "cost_cents": draw.cost_cents,
        "drawn_by": draw.drawn_by or None,
        "drawn_date": draw.drawn_date.isoformat() if draw.drawn_date else None,
        "status": draw.status,
        "status_reason": draw.status_reason,
    }


def _sample_row(sample: blending.HomogeneitySample) -> dict[str, object]:
    """One sample flat, figures beside their snapshotted bar."""
    return {
        "sample_id": sample.id,
        "sample_code": sample.code,
        "run_id": sample.run_id,
        "blend_round": sample.blend_round,
        "sample_point": sample.sample_point,
        "sampler": sample.sampler,
        "sample_date": sample.sample_date.isoformat(),
        "sample_kg": sample.sample_kg,
        "marker_percent": sample.marker_percent,
        "target_marker_percent": sample.target_marker_percent,
        "deviation_percent": sample.deviation_percent,
        "germination_percent": sample.germination_percent,
        "purity_percent": sample.purity_percent,
        "moisture_percent": sample.moisture_percent,
        "verdict": sample.verdict,
        "failure_reasons": sample.failure_reasons,
        "verified_by": sample.verified_by or None,
        "verified_date": sample.verified_date.isoformat() if sample.verified_date else None,
        "status": sample.status,
        "status_reason": sample.status_reason,
    }


def _release_row(release: blending.BlendRelease) -> dict[str, object]:
    """One release decision whole: decider, checker, expiry."""
    return {
        "release_id": release.id,
        "release_code": release.code,
        "run_id": release.run_id,
        "decision": release.decision,
        "decided_by": release.decided_by,
        "checked_by": release.checked_by,
        "decision_date": release.decision_date.isoformat(),
        "expiry_date": release.expiry_date.isoformat() if release.expiry_date else None,
        "rationale": release.rationale,
        "status": release.status,
        "status_reason": release.status_reason,
        "standing": release.standing,
    }


def _run_events(
    store: Store,
    events: list[tuple[datetime.date, int, dict[str, object]]],
    run: blending.BlendRun,
) -> None:
    """Planned, started, drawn, blended, sampled, decided."""
    guidance.dated_event(
        events, run.planned_date, "run_planned", run.code, f"{run.planned_batch_kg:g} kg planned"
    )
    guidance.dated_event(
        events, run.started_date, "run_started", run.code, f"round {run.blend_round}"
    )
    for draw in blending.run_draws(store, run.id):
        guidance.dated_event(
            events,
            draw.drawn_date,
            "draw_recorded",
            draw.code,
            f"{draw.drawn_kg:g} kg from {get_lot(store, draw.seed_lot_id).code}"
            f" round {draw.blend_round}",
        )
    guidance.dated_event(
        events, run.completed_date, "run_blended", run.code, f"output {run.output_kg:g} kg"
    )
    for sample in blending.run_samples(store, run.id):
        guidance.dated_event(
            events,
            sample.sample_date,
            "sample_recorded",
            sample.code,
            f"{sample.verdict} marker {sample.marker_percent:g}% at {sample.sample_point}",
        )
        guidance.dated_event(
            events,
            sample.verified_date,
            "sample_verified",
            sample.code,
            f"verified by {sample.verified_by}",
        )
    for release in blending.run_releases(store, run.id):
        guidance.dated_event(
            events,
            release.decision_date,
            "release_decided",
            release.code,
            f"{release.decision} checked by {release.checked_by}",
        )


def _on_run(
    store: Store, run: blending.BlendRun
) -> tuple[dict[str, object], list[dict[str, object]]]:
    """Decisions on one run, counts, and its timeline."""
    releases = blending.run_releases(store, run.id)
    standing = blending.standing_release(store, run.id)
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _run_events(store, events, run)
    return (
        {
            "releases_on_run": [_release_row(row) for row in releases],
            "standing_decision": standing.decision if standing else None,
        },
        guidance.dated_timeline(events),
    )


def recipe_trace(
    store: Store, recipe_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One recipe whole: components, runs, outcomes, money.

    The formulation-audit question in one answer -- what the
    recipe states, which lots carry it, which runs executed it,
    and what they were decided. Outcome counts divide by
    standing decisions on the recipe's runs, stated beside
    them; superseded decisions are counted separately as
    history. A suspended or retired recipe traces exactly like
    an active one.
    """
    as_of = validation.resolve_today(today)
    recipe = blending.get_recipe(store, recipe_id)
    components = blending.recipe_components(store, recipe_id)
    runs = blending.recipe_runs(store, recipe_id)
    run_ids = {row.id for row in runs}
    releases = [row for row in blending.list_releases(store, limit=10000) if row.run_id in run_ids]
    standing = [row for row in releases if row.standing]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    for run in runs:
        _run_events(store, events, run)
    if recipe.status == "draft":
        blockers = blending.recipe_blockers(store, recipe_id)
        reading = (
            f"draft at {blending.proportion_sum(store, recipe_id):g}% over"
            f" {len(blending.included_components(store, recipe_id))} included"
            " component(s); " + ("ready to activate" if not blockers else "; ".join(blockers))
        )
    elif recipe.status == "suspended":
        reading = f"suspended: {recipe.status_reason}; no new runs until reinstated"
    elif recipe.status == "retired":
        reading = f"retired: {recipe.status_reason}; its runs remain readable history"
    else:
        reading = (
            f"active {recipe.blend_kind} for {recipe.purpose};"
            f" {sum(1 for row in runs if row.open)} open run(s) of {len(runs)}"
        )
    return {
        "as_of": as_of.isoformat(),
        "recipe": _recipe_row(store, recipe),
        "components": [_component_row(store, row) for row in components],
        "runs": [_run_row(store, row) for row in runs],
        "releases": [_release_row(row) for row in releases],
        "denominators": {
            "runs": len(runs),
            "standing_decisions": len(standing),
            "superseded_decisions": len(releases) - len(standing),
        },
        "released": sum(1 for row in standing if row.decision == "release"),
        "quarantined": sum(1 for row in standing if row.decision == "quarantine"),
        "rejected": sum(1 for row in standing if row.decision == "reject"),
        "release_percent_of_standing": validation.percent(
            sum(1 for row in standing if row.decision == "release"), len(standing)
        ),
        "output_kg_total": round(sum(row.output_kg for row in runs), 2),
        "run_fee_cents_total": sum(row.cost_cents for row in runs),
        "timeline": guidance.dated_timeline(events),
        "reading": reading,
    }


def component_trace(
    store: Store, component_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One component lot's share and every run that drew it.

    The mislabelled-lot question for a single formulation line:
    which recipe names the lot at what proportion, which draws
    took seed from it in which rounds, and which output lots
    and standing decisions carry it. Sibling components are
    listed so the rest of the formulation is one glance away.
    Drawn totals read recorded draws only, superseded excluded,
    stated beside their count.
    """
    as_of = validation.resolve_today(today)
    component = blending.get_component(store, component_id)
    recipe = blending.get_recipe(store, component.recipe_id)
    lot = get_lot(store, component.seed_lot_id)
    draws = [
        row for row in blending.list_draws(store, limit=10000) if row.component_id == component_id
    ]
    recorded = [row for row in draws if row.recorded]
    run_ids = sorted({row.run_id for row in draws})
    runs = [blending.get_run(store, run_id) for run_id in run_ids]
    releases = [
        row for row in blending.list_releases(store, limit=10000) if row.run_id in set(run_ids)
    ]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    for run in runs:
        _run_events(store, events, run)
    reading = (
        f"lot {lot.code} is {component.proportion_percent:g}% of recipe"
        f" {recipe.code} as {component.component_role} ({component.status});"
        f" {len(recorded)} recorded draw(s) took"
        f" {round(sum(row.drawn_kg for row in recorded), 2):g} kg into"
        f" {len(runs)} run(s)"
    )
    return {
        "as_of": as_of.isoformat(),
        "component": _component_row(store, component),
        "recipe": _recipe_row(store, recipe),
        "seed_lot_code": lot.code,
        "seed_lot_status": lot.status,
        "lot_usable_blockers": blending.lot_usable_blockers(store, lot),
        "sibling_components": [
            _component_row(store, row)
            for row in blending.recipe_components(store, recipe.id)
            if row.id != component_id
        ],
        "draws": [_draw_row(store, row) for row in draws],
        "runs": [_run_row(store, row) for row in runs],
        "releases": [_release_row(row) for row in releases],
        "denominators": {"draws": len(draws), "recorded_draws": len(recorded)},
        "drawn_kg_total": round(sum(row.drawn_kg for row in recorded), 2),
        "draw_cost_cents_total": sum(row.cost_cents for row in recorded),
        "timeline": guidance.dated_timeline(events),
        "reading": reading,
    }


def run_trace(
    store: Store, run_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One run whole: formulation to draws to samples to decision.

    The file a buyer, grower, or auditor asks for: the recipe it
    executed, every draw and sample including superseded rounds
    with their reasons, every decision including an overturned
    one, and the homogeneity statistics as they stand. The
    reading names where the run stands today in one sentence,
    priority stated: standing decision first, then missing
    draws, then missing samples, then the release gate.
    """
    as_of = validation.resolve_today(today)
    run = blending.get_run(store, run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    draws = blending.run_draws(store, run_id)
    samples = blending.run_samples(store, run_id)
    releases = blending.run_releases(store, run_id)
    standing = blending.standing_release(store, run_id)
    stats = blending.homogeneity_stats(store, run_id)
    if standing is not None and standing.decision == "release":
        reading = (
            f"released for {recipe.purpose} under {standing.code}"
            f" to {standing.expiry_date}; output lot"
            f" {run.output_lot_code or 'unstated'} may go"
        )
    elif standing is not None:
        reading = f"{standing.decision} by decision {standing.code}: {standing.rationale}"
    elif run.status in ("cancelled", "rejected"):
        reading = f"{run.status}: {run.status_reason}"
    elif run.status == "planned":
        reading = (
            f"planned {run.planned_batch_kg:g} kg of {recipe.name}, due"
            f" {run.due_date}; component lots are claimed on paper only"
        )
    elif run.status == "in_progress":
        totals = blending.draw_totals(store, run)
        reading = (
            f"blending round {run.blend_round}: {int(totals['recorded'])} of"
            f" {int(totals['components'])} component draws recorded,"
            f" {totals['drawn_kg']:g} kg drawn"
        )
    elif run.status == "quarantined":
        reading = f"quarantined: {run.status_reason}; resume or reject on the record"
    elif not blending.release_blockers(store, run_id):
        reading = (
            f"blended and homogeneous: mean marker {stats['mean_marker_percent']:g}%"
            f" at CV {stats['cv_percent']:g}%; only the release decision is owed"
        )
    else:
        reading = "blended but not releasable: " + "; ".join(
            blending.release_blockers(store, run_id)
        )
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _run_events(store, events, run)
    return {
        "as_of": as_of.isoformat(),
        "run": _run_row(store, run),
        "recipe": _recipe_row(store, recipe),
        "components": [
            _component_row(store, row) for row in blending.recipe_components(store, recipe.id)
        ],
        "draws": [_draw_row(store, row) for row in draws],
        "actual_proportions": blending.actual_proportions(store, run),
        "samples": [_sample_row(row) for row in samples],
        "homogeneity": stats,
        "releases": [_release_row(row) for row in releases],
        "release_blockers": blending.release_blockers(store, run_id),
        "timeline": guidance.dated_timeline(events),
        "reading": reading,
    }


def draw_trace(
    store: Store, draw_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One draw and everything that rests on its weight.

    The scale-error question for a single weighing: the run and
    recipe it fed, the component lot it took from, whether it
    is the recorded draw of its round or a superseded one, and
    the decisions on the same run that a wrong weight would put
    in doubt. Sibling draws are listed so a replacement is one
    glance away.
    """
    as_of = validation.resolve_today(today)
    draw = blending.get_draw(store, draw_id)
    run = blending.get_run(store, draw.run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    component = blending.get_component(store, draw.component_id)
    on_run, timeline = _on_run(store, run)
    current = draw.blend_round == run.blend_round and draw.status != "superseded"
    reading = (
        f"draw {draw.code} {draw.status}: {draw.drawn_kg:g} kg of lot"
        f" {get_lot(store, draw.seed_lot_id).code} against {draw.planned_kg:g} kg"
        f" planned in round {draw.blend_round} of run {run.code}"
        + ("; it counts toward completion" if current and draw.recorded else "")
        + ("; it is history, not current evidence" if not current else "")
    )
    return {
        "as_of": as_of.isoformat(),
        "draw": _draw_row(store, draw),
        "run": _run_row(store, run),
        "recipe": _recipe_row(store, recipe),
        "component": _component_row(store, component),
        "is_current_round": draw.blend_round == run.blend_round,
        "sibling_draws": [
            _draw_row(store, row) for row in blending.run_draws(store, run.id) if row.id != draw_id
        ],
        **on_run,
        "timeline": timeline,
        "reading": reading,
    }


def sample_trace(
    store: Store, sample_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One homogeneity sample and everything that rests on it.

    The probe-mislabel question: which run and round the sample
    claimed to describe, where in the discharge it was taken,
    the snapshotted target it was judged against, whether it is
    verified evidence of the current round or a superseded
    resample, and the decisions on the same run that a wrong
    figure would put in doubt. Sibling samples are listed so
    the set it averaged with is one glance away.
    """
    as_of = validation.resolve_today(today)
    sample = blending.get_sample(store, sample_id)
    run = blending.get_run(store, sample.run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    on_run, timeline = _on_run(store, run)
    counts = sample.blend_round == run.blend_round and sample.status == "verified"
    reading = (
        f"sample {sample.code} {sample.verdict} at {sample.sample_point} of"
        f" run {run.code} round {sample.blend_round} ({sample.status});"
        f" marker {sample.marker_percent:g}% against target"
        f" {sample.target_marker_percent:g}%"
        + ("; it carries the homogeneity gate" if counts else "; it does not carry the gate")
    )
    return {
        "as_of": as_of.isoformat(),
        "sample": _sample_row(sample),
        "run": _run_row(store, run),
        "recipe": _recipe_row(store, recipe),
        "is_current_round": sample.blend_round == run.blend_round,
        "carries_gate": counts,
        "homogeneity": blending.homogeneity_stats(store, run.id),
        "sibling_samples": [
            _sample_row(row) for row in blending.run_samples(store, run.id) if row.id != sample_id
        ],
        **on_run,
        "timeline": timeline,
        "reading": reading,
    }


def release_trace(
    store: Store, release_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One release decision whole: evidence to expiry to supersession.

    The decision a buyer or auditor asks for: the run and recipe
    it judged, the homogeneity statistics as they stand, the
    decider and checker and why neither could be the operator,
    and whether the decision still stands or was superseded
    back to blended. Age and expiry are judged against today;
    the validity span is the decision's own arithmetic.
    """
    as_of = validation.resolve_today(today)
    release = blending.get_release(store, release_id)
    run = blending.get_run(store, release.run_id)
    recipe = blending.get_recipe(store, run.recipe_id)
    on_run, timeline = _on_run(store, run)
    if release.status == "superseded":
        reading = f"superseded ({release.status_reason}); this decision is history"
    elif release.decision == "release" and release.expiry_date is not None:
        if release.expiry_date < as_of:
            reading = (
                f"release {release.code} expired {release.expiry_date}; output lot"
                f" {run.output_lot_code or 'unstated'} wants fresh evidence"
            )
        else:
            reading = (
                f"released under {release.code} to {release.expiry_date};"
                f" {(release.expiry_date - as_of).days} day(s) of validity remain"
            )
    elif release.decision == "quarantine":
        reading = f"quarantined by {release.code}: {release.rationale}"
    else:
        reading = f"rejected by {release.code}: {release.rationale}"
    return {
        "as_of": as_of.isoformat(),
        "release": _release_row(release),
        "run": _run_row(store, run),
        "recipe": _recipe_row(store, recipe),
        "operator": run.operator,
        "decision_age_days": (as_of - release.decision_date).days,
        "days_to_expiry": (release.expiry_date - as_of).days if release.expiry_date else None,
        "validity_days": (
            (release.expiry_date - release.decision_date).days if release.expiry_date else None
        ),
        "homogeneity": blending.homogeneity_stats(store, run.id),
        "samples": [_sample_row(row) for row in blending.run_samples(store, run.id)],
        **on_run,
        "timeline": timeline,
        "reading": reading,
    }


__all__ = [
    "component_trace",
    "draw_trace",
    "recipe_trace",
    "release_trace",
    "run_trace",
    "sample_trace",
]
