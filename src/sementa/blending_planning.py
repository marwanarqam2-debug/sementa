"""Blending planning: activations, weighing, sampling, dockets ahead.

Reports queue what demands action today and analysis reads the
shape of what already happened; planning argues from the same
records about what to do next -- which draft recipes are one
component from activating, which runs to start before their due
date rots, which component lots to weigh and in what order,
how many homogeneity samples the blended runs still owe and in
how many sessions, which recorded samples to verify first,
which blended runs a decider can honestly take, and which
standing releases lapse inside a horizon with blended seed
still in store. Nothing here writes: a plan is a proposal the
gated operations still judge when staff act on it, so a weighing
list can name an unusable lot and a docket can name a blocked
run without refusing anything.

Reading the numbers honestly:

- A run's evidence is its current round, as everywhere else.
  A docket built on last round's samples would release a
  reblend on evidence it never earned, so plans say plainly
  which piece is missing instead of borrowing the old round's.
- Every rate states its denominator. A share divides by the
  draft recipes, open runs, blended runs, or cents named beside
  it; where that base is zero the figure is None, never an
  invented infinity.
- Planning dates may sit in the future -- that is the point of
  a plan -- so due and expiry dates are judged against the
  stated horizon's end, not only against today. Money stays in
  integer cents; kilograms round to two places, as draw
  summaries state them.
- People are never invented. A verification plan names who must
  *not* verify (the sampler), a docket names the operator a
  checker must not be, and a renewal plan names the decider and
  checker of record; choosing the actual person is the
  manager's, stated in the reading.
"""

import datetime
import math

from sementa import blending, declarations, validation
from sementa.lots import get_lot
from sementa.store import Store


def _open_runs(store: Store) -> list[blending.BlendRun]:
    return [row for row in blending.list_runs(store, limit=10000) if row.open]


def _due_order(row: dict[str, object]) -> tuple[int, str]:
    """Due-date order, code tie-break: the schedule's own order."""
    return (int(str(row["days_to_due"])), str(row["run_code"]))


def recipe_activation_plan(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Draft recipes in activation order, blockers named per recipe.

    Ready drafts first -- proportions summing to 100 over at
    least two usable lots, exactly the activation gate -- then
    drafts by how far their proportion sum sits from 100, so
    the formulation closest to honest is argued with first.
    The gap is signed: a sum of 97 owes three points of
    component, a sum of 103 owes a removal. Denominators state
    every recipe and how many already stand active.
    """
    as_of = validation.resolve_today(today)
    recipes = blending.list_recipes(store, limit=10000)
    rows: list[dict[str, object]] = []
    for recipe in recipes:
        if recipe.status != "draft":
            continue
        blockers = blending.recipe_blockers(store, recipe.id)
        total = blending.proportion_sum(store, recipe.id)
        rows.append(
            {
                "recipe_id": recipe.id,
                "recipe_code": recipe.code,
                "name": recipe.name,
                "blend_kind": recipe.blend_kind,
                "purpose": recipe.purpose,
                "crop_name": recipe.crop_name,
                "included_components": len(blending.included_components(store, recipe.id)),
                "min_components": declarations.BLEND_MIN_COMPONENTS,
                "proportion_sum_percent": total,
                "proportion_gap_percent": round(100.0 - total, 2),
                "ready": not blockers,
                "blockers": blockers,
                "next_step": (
                    "activate the recipe"
                    if not blockers
                    else "clear the named blockers, then activate"
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            not bool(row["ready"]),
            abs(float(str(row["proportion_gap_percent"]))),
            str(row["recipe_code"]),
        )
    )
    return {
        "activation_list": rows,
        "as_of": as_of.isoformat(),
        "draft_recipes": len(rows),
        "ready_recipes": sum(1 for row in rows if row["ready"]),
        "denominators": {
            "recipes": len(recipes),
            "active_recipes": sum(1 for row in recipes if row.accepting),
            "draft_recipes": len(rows),
        },
        "reading": (
            f"{sum(1 for row in rows if row['ready'])} of {len(rows)} draft recipe(s)"
            " could activate today; the rest owe components, proportion"
            " points, or a usable lot, named per recipe"
        ),
    }


def run_schedule_plan(
    store: Store,
    *,
    horizon_days: int = 30,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Planned and in-progress runs to move inside the horizon.

    A run joins the schedule when its due date falls on or
    before the horizon's last day, most overdue first, because
    component lots were reserved against a blending date, not
    indefinitely. Lot usability is rechecked in the plan so a
    run whose component was drawn down since planning is named
    before the mixer is booked, not at the scale. Proposed date
    is the due date where it still stands in the future, else
    today; the plan does not pretend an overdue run can wait
    for a tidier week. Denominators state open runs by stage.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    open_runs = _open_runs(store)
    rows: list[dict[str, object]] = []
    for run in open_runs:
        if run.status not in ("planned", "in_progress") or run.due_date > horizon_end:
            continue
        recipe = blending.get_recipe(store, run.recipe_id)
        lot_blockers: list[str] = []
        for component in blending.included_components(store, run.recipe_id):
            lot_blockers.extend(
                blending.lot_usable_blockers(store, get_lot(store, component.seed_lot_id))
            )
        draws = blending.current_draws(store, run)
        rows.append(
            {
                "run_id": run.id,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "blend_kind": recipe.blend_kind,
                "operator": run.operator,
                "equipment": run.equipment,
                "status": run.status,
                "blend_round": run.blend_round,
                "planned_batch_kg": run.planned_batch_kg,
                "planned_date": run.planned_date.isoformat(),
                "due_date": run.due_date.isoformat(),
                "days_to_due": (run.due_date - as_of).days,
                "overdue": run.due_date < as_of,
                "proposed_date": max(run.due_date, as_of).isoformat()
                if run.due_date >= as_of
                else as_of.isoformat(),
                "draws_owed": sum(1 for row in draws if not row.recorded),
                "draws_total": len(draws),
                "lot_blockers": lot_blockers,
                "next_step": (
                    "resolve the named lot blockers before starting"
                    if lot_blockers and run.status == "planned"
                    else "start the run and record its draws"
                    if run.status == "planned"
                    else "record the owed draws and complete the run"
                ),
            }
        )
    rows.sort(key=_due_order)
    return {
        "schedule": rows,
        "as_of": as_of.isoformat(),
        "horizon_end": horizon_end.isoformat(),
        "horizon_days": horizon,
        "runs_to_move": len(rows),
        "planned_batch_kg_to_move": round(
            sum(float(str(row["planned_batch_kg"])) for row in rows), 2
        ),
        "denominators": {
            "open_runs": len(open_runs),
            "planned_runs": sum(1 for row in open_runs if row.status == "planned"),
            "in_progress_runs": sum(1 for row in open_runs if row.status == "in_progress"),
            "due_window_days": declarations.BLEND_RUN_DUE_DAYS,
        },
        "reading": (
            f"{len(rows)} run(s) fall due by {horizon_end},"
            f" {sum(1 for row in rows if row['overdue'])} already overdue;"
            " component lots are rechecked in the plan, not at the scale"
        ),
    }


def draw_weighing_plan(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Component draws still to weigh, run by run, oldest due first.

    Only in-progress runs owe weighing; a planned run's draws
    are promises until the run starts. Each owed draw states
    its lot, role, target proportion, and planned kilograms, so
    the scale list can be worked without reopening the recipe.
    Estimated cost is planned kilograms at the component unit
    cost in integer cents, stated as an estimate -- the
    recorded draw snapshots the real figure. Denominators state
    in-progress runs and their current-round draws.
    """
    as_of = validation.resolve_today(today)
    components = {row.id: row for row in blending.list_components(store, limit=10000)}
    rows: list[dict[str, object]] = []
    in_progress = [row for row in _open_runs(store) if row.status == "in_progress"]
    draws_total = 0
    for run in in_progress:
        recipe = blending.get_recipe(store, run.recipe_id)
        draws = blending.current_draws(store, run)
        draws_total += len(draws)
        owed = [row for row in draws if not row.recorded]
        if not owed:
            continue
        rows.append(
            {
                "run_id": run.id,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "operator": run.operator,
                "blend_round": run.blend_round,
                "due_date": run.due_date.isoformat(),
                "days_to_due": (run.due_date - as_of).days,
                "draws_owed": len(owed),
                "draws_total": len(draws),
                "planned_kg_owed": round(sum(row.planned_kg for row in owed), 2),
                "estimated_cost_cents": sum(
                    round(row.planned_kg * row.unit_cost_cents_per_kg) for row in owed
                ),
                "owed_draws": [
                    {
                        "draw_id": row.id,
                        "draw_code": row.code,
                        "seed_lot_code": get_lot(store, row.seed_lot_id).code,
                        "component_role": components[row.component_id].component_role,
                        "target_proportion_percent": row.target_proportion_percent,
                        "planned_kg": row.planned_kg,
                        "unit_cost_cents_per_kg": row.unit_cost_cents_per_kg,
                    }
                    for row in owed
                ],
                "next_step": "weigh and record each owed draw, then complete the run",
            }
        )
    rows.sort(key=_due_order)
    return {
        "weighing_list": rows,
        "as_of": as_of.isoformat(),
        "runs_owing_draws": len(rows),
        "draws_owed": sum(int(str(row["draws_owed"])) for row in rows),
        "planned_kg_owed": round(sum(float(str(row["planned_kg_owed"])) for row in rows), 2),
        "estimated_cost_cents": sum(int(str(row["estimated_cost_cents"])) for row in rows),
        "denominators": {
            "in_progress_runs": len(in_progress),
            "current_round_draws": draws_total,
        },
        "reading": (
            f"{sum(int(str(row['draws_owed'])) for row in rows)} component draw(s)"
            f" across {len(rows)} in-progress run(s) still owe the scale;"
            " proportions are asserted until they are weighed"
        ),
    }


def sample_capacity_plan(
    store: Store,
    *,
    samples_per_session: int = 10,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Homogeneity samples blended runs still owe, batched in sessions.

    Candidates are blended runs short of the recipe's verified
    sample minimum in the current round, most overdue first.
    Recorded but unverified samples are counted separately --
    that run owes a second person, not another probe -- and
    sample points already verified are named so the next probe
    walks an unsampled stretch of the discharge. Sessions batch
    the owed samples at the stated rate, rounding up, and the
    fee is the recipe sample rate times samples owed, in cents.
    Denominators state blended runs and how many already meet
    their minimum.
    """
    per_session = validation.require_int(
        "samples_per_session", samples_per_session, minimum=1, maximum=1000
    )
    as_of = validation.resolve_today(today)
    blended = [row for row in _open_runs(store) if row.status == "blended"]
    rows: list[dict[str, object]] = []
    meeting = 0
    for run in blended:
        recipe = blending.get_recipe(store, run.recipe_id)
        verified = blending.verified_samples(store, run)
        if len(verified) >= recipe.min_samples:
            meeting += 1
            continue
        recorded = [
            row
            for row in blending.run_samples(store, run.id)
            if row.blend_round == run.blend_round and row.status == "recorded"
        ]
        owed = recipe.min_samples - len(verified)
        rows.append(
            {
                "run_id": run.id,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "blend_round": run.blend_round,
                "due_date": run.due_date.isoformat(),
                "days_to_due": (run.due_date - as_of).days,
                "verified_samples": len(verified),
                "min_samples": recipe.min_samples,
                "samples_owed": owed,
                "unverified_samples": len(recorded),
                "verified_sample_points": sorted({row.sample_point for row in verified}),
                "sample_fee_cents_owed": owed * recipe.sample_fee_cents,
                "next_step": (
                    "verify the recorded samples by a second person first"
                    if recorded
                    else "sample unsampled points across the discharge"
                ),
            }
        )
    rows.sort(key=_due_order)
    owed_total = sum(int(str(row["samples_owed"])) for row in rows)
    return {
        "sampling_list": rows,
        "as_of": as_of.isoformat(),
        "samples_per_session": per_session,
        "runs_owing_samples": len(rows),
        "samples_owed": owed_total,
        "sessions_needed": math.ceil(owed_total / per_session) if owed_total else 0,
        "sample_fee_cents_owed": sum(int(str(row["sample_fee_cents_owed"])) for row in rows),
        "denominators": {
            "blended_runs": len(blended),
            "blended_meeting_minimum": meeting,
        },
        "reading": (
            f"{owed_total} verified sample(s) across {len(rows)} blended run(s)"
            f" still owe the probe or a second person, in"
            f" {math.ceil(owed_total / per_session) if owed_total else 0} session(s)"
            f" of {per_session}; homogeneity is asserted until they stand"
        ),
    }


def verification_queue_plan(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Recorded samples in verification order, oldest first.

    A recorded sample carries no gate weight until a second
    person verifies it, and the sampler is named as who must
    *not* verify rather than inventing who should. Failed
    verdicts queue in the same order as passes: a failed sample
    verified late delays the reblend decision it exists to
    force. Denominators state recorded and verified samples.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for sample in blending.list_samples(store, status="recorded", limit=10000):
        run = blending.get_run(store, sample.run_id)
        rows.append(
            {
                "sample_id": sample.id,
                "sample_code": sample.code,
                "run_code": run.code,
                "blend_round": sample.blend_round,
                "current_round": sample.blend_round == run.blend_round,
                "sample_point": sample.sample_point,
                "sampler": sample.sampler,
                "must_not_verify": sample.sampler,
                "sample_date": sample.sample_date.isoformat(),
                "age_days": (as_of - sample.sample_date).days,
                "marker_percent": sample.marker_percent,
                "verdict": sample.verdict,
                "failure_reasons": sample.failure_reasons,
                "next_step": "verify by a second person, never the sampler",
            }
        )
    rows.sort(key=lambda row: (str(row["sample_date"]), str(row["sample_code"])))
    return {
        "verification_queue": rows,
        "as_of": as_of.isoformat(),
        "samples_awaiting_verification": len(rows),
        "failed_awaiting_verification": sum(1 for row in rows if row["verdict"] == "fail"),
        "denominators": {
            "recorded_samples": len(rows),
            "verified_samples": len(blending.list_samples(store, status="verified", limit=10000)),
        },
        "reading": (
            f"{len(rows)} recorded sample(s) await a second person,"
            f" {sum(1 for row in rows if row['verdict'] == 'fail')} of them failed;"
            " no release can lean on them until they are verified"
        ),
    }


def release_docket_plan(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Blended runs a decider can take, ready first, blockers named.

    Ready means the release gate passes exactly as the
    operation judges it -- draws in tolerance, enough verified
    samples, none failed, mean marker on target, coefficient of
    variation under the ceiling, quality means inside floors --
    so a docket that says ready and a release that refuses is a
    bug in one of them. Blocked runs follow with every blocker
    named, because quarantine and reject remain honest decisions
    on a blocked run. The operator is named as who must not
    check; the decider and checker themselves are the manager's
    to choose. Denominators state blended runs and the ready
    share's base.
    """
    as_of = validation.resolve_today(today)
    blended = [row for row in _open_runs(store) if row.status == "blended"]
    rows: list[dict[str, object]] = []
    for run in blended:
        recipe = blending.get_recipe(store, run.recipe_id)
        stats = blending.homogeneity_stats(store, run.id)
        blockers = blending.release_blockers(store, run.id)
        rows.append(
            {
                "run_id": run.id,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "blend_kind": recipe.blend_kind,
                "purpose": recipe.purpose,
                "operator": run.operator,
                "must_not_check": run.operator,
                "output_lot_code": run.output_lot_code,
                "output_kg": run.output_kg,
                "blend_round": run.blend_round,
                "due_date": run.due_date.isoformat(),
                "days_to_due": (run.due_date - as_of).days,
                "verified_samples": stats["verified_samples"],
                "min_samples": stats["min_samples"],
                "mean_marker_percent": stats["mean_marker_percent"],
                "cv_percent": stats["cv_percent"],
                "max_cv_percent": stats["max_cv_percent"],
                "failed_samples": stats["failed_samples"],
                "ready": not blockers,
                "blockers": blockers,
                "next_step": (
                    "decide and check the release, checker neither decider nor operator"
                    if not blockers
                    else "clear the named blockers, or quarantine or reject on the record"
                ),
            }
        )
    rows.sort(key=lambda row: (not bool(row["ready"]), *_due_order(row)))
    ready = sum(1 for row in rows if row["ready"])
    return {
        "docket": rows,
        "as_of": as_of.isoformat(),
        "blended_runs": len(rows),
        "ready_runs": ready,
        "ready_percent_of_blended": validation.percent(ready, len(rows)),
        "output_kg_ready": round(
            sum(float(str(row["output_kg"])) for row in rows if row["ready"]), 2
        ),
        "denominators": {"blended_runs": len(blended)},
        "reading": (
            f"{ready} of {len(rows)} blended run(s) pass the release gate"
            " and await only a decider and a checker who is neither"
            " decider nor operator; the rest name their blockers"
        ),
    }


def release_renewal_plan(
    store: Store,
    *,
    horizon_days: int = 90,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Standing releases lapsing inside the horizon, soonest first.

    An expired release still standing is named first, because
    the blended lot is in store under a decision that no longer
    covers it. Renewal is fresh homogeneity evidence and a fresh
    checked decision, never an extension typed over the expiry:
    the plan states output kilograms at stake and the decider
    and checker of record so the fresh decision starts from the
    old one's names. Denominators state standing decisions and
    standing releases that could expire.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    standing = [row for row in blending.list_releases(store, limit=10000) if row.standing]
    rows: list[dict[str, object]] = []
    for release in standing:
        if release.decision != "release" or release.expiry_date is None:
            continue
        if release.expiry_date > horizon_end:
            continue
        run = blending.get_run(store, release.run_id)
        recipe = blending.get_recipe(store, run.recipe_id)
        rows.append(
            {
                "release_id": release.id,
                "release_code": release.code,
                "run_code": run.code,
                "recipe_code": recipe.code,
                "output_lot_code": run.output_lot_code,
                "output_kg": run.output_kg,
                "decided_by": release.decided_by,
                "checked_by": release.checked_by,
                "decision_date": release.decision_date.isoformat(),
                "expiry_date": release.expiry_date.isoformat(),
                "days_to_expiry": (release.expiry_date - as_of).days,
                "already_expired": release.expiry_date < as_of,
                "next_step": (
                    "fresh homogeneity samples and a fresh checked decision;"
                    " an expired release is not extended by typing"
                ),
            }
        )
    rows.sort(key=lambda row: (str(row["expiry_date"]), str(row["release_code"])))
    releasable = sum(1 for row in standing if row.decision == "release")
    return {
        "renewal_list": rows,
        "as_of": as_of.isoformat(),
        "horizon_end": horizon_end.isoformat(),
        "horizon_days": horizon,
        "releases_lapsing": len(rows),
        "already_expired": sum(1 for row in rows if row["already_expired"]),
        "output_kg_lapsing": round(sum(float(str(row["output_kg"])) for row in rows), 2),
        "denominators": {
            "standing_decisions": len(standing),
            "standing_releases": releasable,
            "release_validity_days": declarations.BLEND_RELEASE_VALIDITY_DAYS,
        },
        "reading": (
            f"{len(rows)} of {releasable} standing release(s) lapse by"
            f" {horizon_end}, {sum(1 for row in rows if row['already_expired'])}"
            " already expired; fresh evidence and a fresh decision renew them"
        ),
    }


__all__ = [
    "draw_weighing_plan",
    "recipe_activation_plan",
    "release_docket_plan",
    "release_renewal_plan",
    "run_schedule_plan",
    "sample_capacity_plan",
    "verification_queue_plan",
]
