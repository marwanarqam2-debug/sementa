"""Blending analysis: formulation shape, variance shape, money shape.

Reports queue the run, sample, or release demanding action today;
analysis reads the blending operation's shape -- how old the
verified homogeneity evidence under open runs is, which blend
kinds and purposes actually release, whose runs and whose samples
hold up, where in the discharge the marker drifts, which gate does
the refusing, how long release really takes against its clock,
how truly components are drawn against their proportions, and
when standing releases lapse. Every figure states its
denominator: a release share without the standing decisions
behind it, or a pass share without the verified samples behind
it, is decoration.

Reading the numbers honestly:

- A run's evidence is its verified samples in its current
  blending round, as in reports. Recorded and superseded samples
  enter only the sampler and sample-point profiles, where the
  work itself -- resamples included -- is the subject.
- Outcome counts read standing releases only; a superseded
  decision is history, not a second vote. Turnaround is the
  exception: every decision ever taken took the time it took.
- Draw proportions divide by the total recorded draw in the
  draw's own run and round, never by the planned batch: a short
  batch blended true is a different finding from a full batch
  blended wrong, exactly as completion judges it.
- Cents carry every fee and draw cost; a share names its base
  beside it and reads None on a zero base rather than inventing
  a figure. Vocabulary rows (kind, purpose, role, sample point)
  are named even at zero so the grid's shape never changes.
"""

import datetime
import statistics

from sementa import blending, declarations, validation
from sementa.store import Store


def _mean(values: list[float], digits: int = 2) -> float | None:
    """Mean of stated values, or None when nothing was measured."""
    return round(sum(values) / len(values), digits) if values else None


def _median(values: list[float], digits: int = 1) -> float | None:
    """Median beside the mean: one late release drags an average."""
    return round(statistics.median(values), digits) if values else None


def _recipes(store: Store) -> list[blending.BlendRecipe]:
    return blending.list_recipes(store, limit=10000)


def _runs(store: Store) -> list[blending.BlendRun]:
    return blending.list_runs(store, limit=10000)


def _standing(store: Store) -> list[blending.BlendRelease]:
    """Release decisions in force; superseded ones are history."""
    return [row for row in blending.list_releases(store, limit=10000) if row.standing]


def _recipe_by_id(store: Store) -> dict[int, blending.BlendRecipe]:
    return {row.id: row for row in _recipes(store)}


def _verified_current(
    store: Store, runs: list[blending.BlendRun]
) -> list[blending.HomogeneitySample]:
    """Verified samples in each run's current round: gate evidence."""
    rows: list[blending.HomogeneitySample] = []
    for run in runs:
        rows.extend(blending.verified_samples(store, run))
    return rows


def sample_age_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open runs grouped by the age of their verified samples.

    The oldest verified sample in the current round dates the
    evidence: a fresh sample at the discharge does not freshen
    last month's sample at the start, so the oldest piece is the
    one that ages. Buckets run unevidenced first, then inside the
    stale window split at a month and a quarter, then stale.
    Planned batch kilograms travel with the count -- ten stale
    tonnes and ten stale runs are different exposures. Shares
    divide by open runs; the stale share's denominator is
    evidenced open runs, stated beside it.
    """
    as_of = validation.resolve_today(today)
    stale_days = declarations.BLEND_SAMPLE_STALE_DAYS
    order = ["no_verified_samples", "0_30_days", "31_90_days", "stale_over_90"]
    buckets: dict[str, dict[str, object]] = {
        key: {"bucket": key, "runs": 0, "planned_batch_kg": 0.0, "run_codes": []} for key in order
    }
    evidenced = 0
    open_runs = [row for row in _runs(store) if row.open]
    for run in open_runs:
        samples = blending.verified_samples(store, run)
        if not samples:
            key = "no_verified_samples"
        else:
            evidenced += 1
            age = (as_of - min(row.sample_date for row in samples)).days
            if age <= 30:
                key = "0_30_days"
            elif age <= stale_days:
                key = "31_90_days"
            else:
                key = "stale_over_90"
        entry = buckets[key]
        validation.bump(entry, "runs")
        validation.add_float(entry, "planned_batch_kg", run.planned_batch_kg)
        codes = entry["run_codes"]
        if isinstance(codes, list):
            codes.append(run.code)
    rows: list[dict[str, object]] = []
    for key in order:
        entry = buckets[key]
        count = int(str(entry["runs"]))
        entry["share_of_open_percent"] = validation.percent(count, len(open_runs))
        entry["open_runs_denominator"] = len(open_runs)
        entry["evidenced_open_runs_denominator"] = evidenced
        entry["stale_window_days"] = stale_days
        rows.append(entry)
    return rows


def _group_profile(
    store: Store, key_field: str, vocabulary: tuple[str, ...]
) -> list[dict[str, object]]:
    """Recipes, runs, evidence, and outcomes for one grouping.

    Shared by blend kind and purpose so the two grids can never
    disagree about arithmetic. Sample pass share divides by the
    group's verified current-round samples, release share by its
    standing decisions, and both denominators sit in the row.
    Drawn kilograms and cents read recorded draws on the group's
    runs, all rounds: seed the register says moved.
    """
    recipes = _recipes(store)
    runs = _runs(store)
    by_id = {row.id: row for row in recipes}
    standing = _standing(store)
    run_by_id = {row.id: row for row in runs}
    recorded = blending.list_draws(store, status="recorded", limit=10000)
    rows: list[dict[str, object]] = []
    for key in vocabulary:
        mine_recipes = [row for row in recipes if getattr(row, key_field) == key]
        mine_runs = [row for row in runs if getattr(by_id[row.recipe_id], key_field) == key]
        samples = _verified_current(store, mine_runs)
        decisions = [
            row
            for row in standing
            if getattr(by_id[run_by_id[row.run_id].recipe_id], key_field) == key
        ]
        counts = {
            decision: sum(1 for row in decisions if row.decision == decision)
            for decision in declarations.BLEND_RELEASE_DECISIONS
        }
        mine_run_ids = {row.id for row in mine_runs}
        draws = [row for row in recorded if row.run_id in mine_run_ids]
        rows.append(
            {
                key_field: key,
                "recipes": len(mine_recipes),
                "active_recipes": sum(1 for row in mine_recipes if row.accepting),
                "runs": len(mine_runs),
                "open_runs": sum(1 for row in mine_runs if row.open),
                "planned_batch_kg": round(sum(row.planned_batch_kg for row in mine_runs), 2),
                "output_kg": round(sum(row.output_kg for row in mine_runs), 2),
                "verified_samples": len(samples),
                "samples_passed": sum(1 for row in samples if row.passed),
                "sample_pass_percent_of_verified": validation.percent(
                    sum(1 for row in samples if row.passed), len(samples)
                ),
                "standing_decisions": len(decisions),
                **counts,
                "release_percent_of_standing": validation.percent(
                    counts["release"], len(decisions)
                ),
                "recorded_draws": len(draws),
                "drawn_kg": round(sum(row.drawn_kg for row in draws), 2),
                "draw_cost_cents": sum(row.cost_cents for row in draws),
                "run_fee_cents": sum(row.cost_cents for row in mine_runs),
            }
        )
    return rows


def blend_kind_profile(store: Store) -> list[dict[str, object]]:
    """Each blend kind: formulations, runs, evidence, outcomes.

    Every kind is named even at zero recipes. A restoration mix
    and a lot consolidation fail differently -- one on variance
    across many small components, the other on a single lot's
    identity -- so pass and release shares sit per kind, each
    over its stated denominator.
    """
    return _group_profile(store, "blend_kind", declarations.BLEND_KINDS)


def purpose_profile(store: Store) -> list[dict[str, object]]:
    """Each purpose: formulations, runs, evidence, outcomes.

    Every purpose is named even at zero recipes. Commercial
    sowing and conservation distribution share arithmetic but not
    consequences, so the same denominators as the kind profile
    are stated per purpose rather than blended into one share.
    """
    return _group_profile(store, "purpose", declarations.BLEND_PURPOSES)


def recipe_profile(store: Store) -> list[dict[str, object]]:
    """Each recipe: formulation, run outcomes, evidence, money.

    One row per recipe on record, draft and retired included.
    Release share divides by the recipe's standing decisions and
    sample pass share by its verified current-round samples;
    mean coefficient of variation reads only runs with at least
    two verified samples in the current round, stated beside it,
    because a single sample has no spread to average.
    """
    standing = _standing(store)
    rows: list[dict[str, object]] = []
    for recipe in _recipes(store):
        runs = blending.recipe_runs(store, recipe.id)
        run_ids = {row.id for row in runs}
        decisions = [row for row in standing if row.run_id in run_ids]
        samples = _verified_current(store, runs)
        cvs: list[float] = []
        for run in runs:
            cv = blending.homogeneity_stats(store, run.id)["cv_percent"]
            if cv is not None:
                cvs.append(float(str(cv)))
        components = blending.included_components(store, recipe.id)
        rows.append(
            {
                "recipe_id": recipe.id,
                "recipe_code": recipe.code,
                "blend_kind": recipe.blend_kind,
                "purpose": recipe.purpose,
                "crop_name": recipe.crop_name,
                "status": recipe.status,
                "included_components": len(components),
                "proportion_sum_percent": blending.proportion_sum(store, recipe.id),
                "runs": len(runs),
                "open_runs": sum(1 for row in runs if row.open),
                "released_runs": sum(1 for row in runs if row.status == "released"),
                "standing_decisions": len(decisions),
                "release_percent_of_standing": validation.percent(
                    sum(1 for row in decisions if row.decision == "release"), len(decisions)
                ),
                "verified_samples": len(samples),
                "sample_pass_percent_of_verified": validation.percent(
                    sum(1 for row in samples if row.passed), len(samples)
                ),
                "runs_with_cv": len(cvs),
                "mean_cv_percent": _mean(cvs),
                "max_cv_percent": recipe.max_cv_percent,
                "output_kg": round(sum(row.output_kg for row in runs), 2),
                "run_fee_cents": sum(row.cost_cents for row in runs),
            }
        )
    rows.sort(key=lambda row: str(row["recipe_code"]))
    return rows


def operator_profile(store: Store) -> list[dict[str, object]]:
    """Each operator: runs blended, endings, loss, draw truth.

    Draw truth divides by the operator's recorded draws in each
    run's current round -- the draws completion judged -- and
    states how many sat inside the recipe tolerance. Process
    loss divides by drawn plus additive kilograms on runs that
    completed a round, stated beside it; a planned run has no
    loss to average. Release share divides by standing
    decisions on the operator's runs.
    """
    runs = _runs(store)
    standing = _standing(store)
    rows: list[dict[str, object]] = []
    for operator in sorted({row.operator for row in runs}):
        mine = [row for row in runs if row.operator == operator]
        mine_ids = {row.id for row in mine}
        decisions = [row for row in standing if row.run_id in mine_ids]
        proportions: list[dict[str, object]] = []
        for run in mine:
            proportions.extend(blending.actual_proportions(store, run))
        completed = [row for row in mine if row.output_kg > 0]
        drawn_plus = 0.0
        loss = 0.0
        for run in completed:
            totals = blending.draw_totals(store, run)
            drawn_plus += totals["drawn_kg"] + run.additive_kg
            loss += totals["drawn_kg"] + run.additive_kg - run.output_kg
        rows.append(
            {
                "operator": operator,
                "runs": len(mine),
                "open_runs": sum(1 for row in mine if row.open),
                "blended_or_beyond_runs": sum(
                    1 for row in mine if row.status in ("blended", "released", "rejected")
                ),
                "quarantined_runs": sum(1 for row in mine if row.status == "quarantined"),
                "cancelled_runs": sum(1 for row in mine if row.status == "cancelled"),
                "standing_decisions": len(decisions),
                "release_percent_of_standing": validation.percent(
                    sum(1 for row in decisions if row.decision == "release"), len(decisions)
                ),
                "recorded_current_draws": len(proportions),
                "draws_within_tolerance": sum(1 for row in proportions if row["within_tolerance"]),
                "within_tolerance_percent_of_recorded": validation.percent(
                    sum(1 for row in proportions if row["within_tolerance"]), len(proportions)
                ),
                "mean_draw_deviation_percent": _mean(
                    [float(str(row["deviation_percent"])) for row in proportions]
                ),
                "completed_rounds": len(completed),
                "drawn_plus_additive_kg": round(drawn_plus, 2),
                "loss_kg": round(loss, 2),
                "loss_percent_of_drawn_plus_additive": validation.percent(loss, drawn_plus),
                "output_kg": round(sum(row.output_kg for row in mine), 2),
            }
        )
    return rows


def _sample_bucket(
    buckets: dict[str, dict[str, object]], key_field: str, key: str
) -> dict[str, object]:
    """One sample-work bucket tallied: total, status, verdict."""
    entry = buckets.setdefault(
        key,
        {
            key_field: key,
            "samples": 0,
            "recorded": 0,
            "verified": 0,
            "superseded": 0,
            "verified_passed": 0,
            "verified_failed": 0,
        },
    )
    return entry


def _finish_sample_bucket(
    entry: dict[str, object], deviations: list[float], lags: list[float]
) -> None:
    """Pass and superseded shares plus deviation and lag, in place.

    Pass share divides by verified samples; superseded share by
    every sample in the bucket, resamples included, because the
    work itself is the subject here.
    """
    total = int(str(entry["samples"]))
    verified = int(str(entry["verified"]))
    entry["pass_percent_of_verified"] = validation.percent(
        int(str(entry["verified_passed"])), verified
    )
    entry["superseded_percent_of_samples"] = validation.percent(
        int(str(entry["superseded"])), total
    )
    entry["mean_marker_deviation_percent"] = _mean(deviations)
    entry["verified_with_lag"] = len(lags)
    entry["mean_verification_lag_days"] = _mean(lags, 1)


def sampler_profile(store: Store) -> list[dict[str, object]]:
    """Each sampler: samples taken, verdicts, verification lag.

    Every sample the sampler recorded counts, superseded
    included: a sampler whose probes keep being retired has a
    different record from one whose samples stand, and hiding
    the resamples would flatter both. Pass share divides by
    verified samples, stated beside it.
    """
    buckets: dict[str, dict[str, object]] = {}
    deviations: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    for sample in blending.list_samples(store, limit=10000):
        entry = _sample_bucket(buckets, "sampler", sample.sampler)
        validation.bump(entry, "samples")
        validation.bump(entry, sample.status)
        if sample.status == "verified":
            validation.bump(entry, "verified_passed" if sample.passed else "verified_failed")
            deviations.setdefault(sample.sampler, []).append(sample.deviation_percent)
            if sample.verified_date is not None:
                lags.setdefault(sample.sampler, []).append(
                    float((sample.verified_date - sample.sample_date).days)
                )
    rows: list[dict[str, object]] = []
    for sampler in sorted(buckets):
        entry = buckets[sampler]
        _finish_sample_bucket(entry, deviations.get(sampler, []), lags.get(sampler, []))
        rows.append(entry)
    return rows


def sample_point_profile(store: Store) -> list[dict[str, object]]:
    """Each sample point: verdicts and marker deviation there.

    Every point is named even at zero samples. A blend uniform
    at the start and lean at the discharge is segregating in the
    bag, and the point grid is where that shows: pass share
    divides by verified samples at the point, mean signed
    deviation over the same denominator says which way it leans.
    """
    buckets: dict[str, dict[str, object]] = {
        point: _sample_bucket({}, "sample_point", point)
        for point in declarations.BLEND_SAMPLE_POINTS
    }
    deviations: dict[str, list[float]] = {}
    signed: dict[str, list[float]] = {}
    lags: dict[str, list[float]] = {}
    for sample in blending.list_samples(store, limit=10000):
        entry = buckets[sample.sample_point]
        validation.bump(entry, "samples")
        validation.bump(entry, sample.status)
        if sample.status == "verified":
            validation.bump(entry, "verified_passed" if sample.passed else "verified_failed")
            deviations.setdefault(sample.sample_point, []).append(sample.deviation_percent)
            signed.setdefault(sample.sample_point, []).append(
                round(sample.marker_percent - sample.target_marker_percent, 2)
            )
            if sample.verified_date is not None:
                lags.setdefault(sample.sample_point, []).append(
                    float((sample.verified_date - sample.sample_date).days)
                )
    rows: list[dict[str, object]] = []
    for point in declarations.BLEND_SAMPLE_POINTS:
        entry = buckets[point]
        _finish_sample_bucket(entry, deviations.get(point, []), lags.get(point, []))
        entry["mean_signed_deviation_percent"] = _mean(signed.get(point, []))
        rows.append(entry)
    return rows


def failure_reason_mix(store: Store) -> list[dict[str, object]]:
    """Which release gate does the refusing, criterion by criterion.

    Each criterion states its own assessed denominator, because
    the gates assess different populations: marker deviation
    assesses verified current-round samples; coefficient of
    variation, mean marker, and the quality floors assess runs
    with enough verified samples to judge (two for spread, one
    for a mean); proportion tolerance assesses recorded
    current-round draws. A criterion with nothing assessed reads
    None, never a reassuring zero percent.
    """
    runs = _runs(store)
    recipes = _recipe_by_id(store)
    samples = _verified_current(store, runs)
    assessed: dict[str, int] = dict.fromkeys(
        (
            "marker_deviation",
            "coefficient_of_variation",
            "mean_marker_deviation",
            "germination_floor",
            "purity_floor",
            "moisture_ceiling",
            "proportion_tolerance",
        ),
        0,
    )
    failed: dict[str, int] = dict.fromkeys(assessed, 0)
    assessed["marker_deviation"] = len(samples)
    failed["marker_deviation"] = sum(1 for row in samples if not row.passed)
    for run in runs:
        recipe = recipes[run.recipe_id]
        stats = blending.homogeneity_stats(store, run.id)
        count = int(str(stats["verified_samples"]))
        if count >= 2:
            assessed["coefficient_of_variation"] += 1
            cv = stats["cv_percent"]
            if cv is not None and float(str(cv)) > recipe.max_cv_percent:
                failed["coefficient_of_variation"] += 1
        if count >= 1:
            assessed["mean_marker_deviation"] += 1
            mean_deviation = stats["mean_deviation_percent"]
            if (
                mean_deviation is not None
                and float(str(mean_deviation)) > recipe.max_marker_deviation_percent
            ):
                failed["mean_marker_deviation"] += 1
            for criterion, field, floor, above in (
                (
                    "germination_floor",
                    "mean_germination_percent",
                    recipe.min_germination_percent,
                    False,
                ),
                ("purity_floor", "mean_purity_percent", recipe.min_purity_percent, False),
                ("moisture_ceiling", "mean_moisture_percent", recipe.max_moisture_percent, True),
            ):
                assessed[criterion] += 1
                value = stats[field]
                if value is not None and (
                    float(str(value)) > floor if above else float(str(value)) < floor
                ):
                    failed[criterion] += 1
        for row in blending.actual_proportions(store, run):
            assessed["proportion_tolerance"] += 1
            if not row["within_tolerance"]:
                failed["proportion_tolerance"] += 1
    labels = {
        "marker_deviation": "verified sample marker outside its deviation band",
        "coefficient_of_variation": "run marker CV over the recipe ceiling",
        "mean_marker_deviation": "run mean marker outside its deviation band",
        "germination_floor": "run mean germination below the recipe floor",
        "purity_floor": "run mean purity below the recipe floor",
        "moisture_ceiling": "run mean moisture above the recipe ceiling",
        "proportion_tolerance": "recorded draw proportion outside recipe tolerance",
    }
    return [
        {
            "criterion": criterion,
            "label": labels[criterion],
            "assessed": assessed[criterion],
            "failed": failed[criterion],
            "failure_percent_of_assessed": validation.percent(
                failed[criterion], assessed[criterion]
            ),
        }
        for criterion in labels
    ]


def release_turnaround(store: Store) -> list[dict[str, object]]:
    """Planned to blended to decided, by blend kind, against due.

    Every kind is named even at zero runs. Every decision ever
    taken counts, superseded included, because it took the time
    it took; completion lag reads runs with a completed date in
    their current round, decision lag reads decisions against
    their run's completed date where one stands, and on-time
    share divides by runs that completed, stated beside it.
    """
    recipes = _recipe_by_id(store)
    runs = _runs(store)
    run_by_id = {row.id: row for row in runs}
    decisions = blending.list_releases(store, limit=10000)
    rows: list[dict[str, object]] = []
    for kind in declarations.BLEND_KINDS:
        mine = [row for row in runs if recipes[row.recipe_id].blend_kind == kind]
        completed = [row for row in mine if row.completed_date is not None]
        completion_lags = [
            float((row.completed_date - row.planned_date).days)
            for row in completed
            if row.completed_date is not None
        ]
        mine_ids = {row.id for row in mine}
        mine_decisions = [row for row in decisions if row.run_id in mine_ids]
        decision_lags: list[float] = []
        for row in mine_decisions:
            completed_date = run_by_id[row.run_id].completed_date
            if completed_date is not None:
                decision_lags.append(float((row.decision_date - completed_date).days))
        on_time = sum(
            1
            for row in completed
            if row.completed_date is not None and row.completed_date <= row.due_date
        )
        rows.append(
            {
                "blend_kind": kind,
                "runs": len(mine),
                "completed_runs": len(completed),
                "mean_planned_to_completed_days": _mean(completion_lags, 1),
                "median_planned_to_completed_days": _median(completion_lags),
                "completed_on_time": on_time,
                "on_time_percent_of_completed": validation.percent(on_time, len(completed)),
                "decisions_taken": len(mine_decisions),
                "decisions_with_completed_date": len(decision_lags),
                "mean_completed_to_decision_days": _mean(decision_lags, 1),
                "median_completed_to_decision_days": _median(decision_lags),
                "due_window_days": declarations.BLEND_RUN_DUE_DAYS,
            }
        )
    return rows


def proportion_deviation_profile(store: Store) -> list[dict[str, object]]:
    """Draw truth by component role, against stated proportions.

    Every role is named even at zero draws. Assessed draws are
    recorded draws in each run's current round, judged exactly
    as completion judges them: actual share of the total
    recorded draw against target, inside the recipe tolerance.
    Mean signed deviation over the same denominator says whether
    a role is systematically over- or under-drawn -- filler
    creeping up is a formulation change nobody approved.
    """
    components = {row.id: row for row in blending.list_components(store, limit=10000)}
    buckets: dict[str, dict[str, object]] = {
        role: {
            "component_role": role,
            "assessed_draws": 0,
            "within_tolerance": 0,
            "drawn_kg": 0.0,
        }
        for role in declarations.BLEND_COMPONENT_ROLES
    }
    absolute: dict[str, list[float]] = {}
    signed: dict[str, list[float]] = {}
    for run in _runs(store):
        for row in blending.actual_proportions(store, run):
            component = components[int(str(row["component_id"]))]
            entry = buckets[component.component_role]
            validation.bump(entry, "assessed_draws")
            if row["within_tolerance"]:
                validation.bump(entry, "within_tolerance")
            validation.add_float(entry, "drawn_kg", float(str(row["drawn_kg"])))
            absolute.setdefault(component.component_role, []).append(
                float(str(row["deviation_percent"]))
            )
            signed.setdefault(component.component_role, []).append(
                round(
                    float(str(row["actual_proportion_percent"]))
                    - float(str(row["target_proportion_percent"])),
                    2,
                )
            )
    rows: list[dict[str, object]] = []
    for role in declarations.BLEND_COMPONENT_ROLES:
        entry = buckets[role]
        assessed = int(str(entry["assessed_draws"]))
        entry["within_tolerance_percent_of_assessed"] = validation.percent(
            int(str(entry["within_tolerance"])), assessed
        )
        entry["mean_absolute_deviation_percent"] = _mean(absolute.get(role, []))
        entry["mean_signed_deviation_percent"] = _mean(signed.get(role, []))
        rows.append(entry)
    return rows


def homogeneity_profile(store: Store) -> list[dict[str, object]]:
    """Runs by homogeneity standing in their current round.

    Buckets separate what cannot yet be judged (no verified
    samples, or one -- a single sample has no spread) from what
    the variance gate judges: inside the recipe ceiling, or over
    it. Shares divide by every run on record, stated beside
    them; mean CV reads only the judged buckets' runs. A run
    over its ceiling with every sample passing is the blend
    this profile exists to count.
    """
    order = ["no_verified_samples", "one_verified_sample", "within_cv_ceiling", "over_cv_ceiling"]
    buckets: dict[str, dict[str, object]] = {
        key: {"bucket": key, "runs": 0, "output_kg": 0.0, "run_codes": []} for key in order
    }
    cvs: dict[str, list[float]] = {}
    runs = _runs(store)
    for run in runs:
        stats = blending.homogeneity_stats(store, run.id)
        count = int(str(stats["verified_samples"]))
        cv = stats["cv_percent"]
        if count == 0:
            key = "no_verified_samples"
        elif count == 1 or cv is None:
            key = "one_verified_sample"
        elif float(str(cv)) > float(str(stats["max_cv_percent"])):
            key = "over_cv_ceiling"
        else:
            key = "within_cv_ceiling"
        entry = buckets[key]
        validation.bump(entry, "runs")
        validation.add_float(entry, "output_kg", run.output_kg)
        codes = entry["run_codes"]
        if isinstance(codes, list):
            codes.append(run.code)
        if cv is not None and count >= 2:
            cvs.setdefault(key, []).append(float(str(cv)))
    rows: list[dict[str, object]] = []
    for key in order:
        entry = buckets[key]
        entry["share_of_runs_percent"] = validation.percent(int(str(entry["runs"])), len(runs))
        entry["runs_denominator"] = len(runs)
        entry["runs_with_cv"] = len(cvs.get(key, []))
        entry["mean_cv_percent"] = _mean(cvs.get(key, []))
        rows.append(entry)
    return rows


def release_expiry_profile(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Standing releases grouped by time left on the decision.

    Only standing release decisions carry an expiry; standing
    quarantine and reject decisions sit in the no-expiry bucket
    so the grid reconciles with every standing decision.
    Shares divide by standing decisions, and the expired share's
    denominator -- standing releases that could expire -- is
    stated beside it. Output kilograms travel with the count:
    an expired tonne and an expired bag are different recalls.
    """
    as_of = validation.resolve_today(today)
    order = ["expired", "0_30_days", "31_90_days", "91_180_days", "over_180_days", "no_expiry"]
    buckets: dict[str, dict[str, object]] = {
        key: {"bucket": key, "standing_decisions": 0, "output_kg": 0.0, "release_codes": []}
        for key in order
    }
    standing = _standing(store)
    run_by_id = {row.id: row for row in _runs(store)}
    releasable = 0
    for release in standing:
        if release.decision != "release" or release.expiry_date is None:
            key = "no_expiry"
        else:
            releasable += 1
            days = (release.expiry_date - as_of).days
            if days < 0:
                key = "expired"
            elif days <= 30:
                key = "0_30_days"
            elif days <= 90:
                key = "31_90_days"
            elif days <= 180:
                key = "91_180_days"
            else:
                key = "over_180_days"
        entry = buckets[key]
        validation.bump(entry, "standing_decisions")
        validation.add_float(entry, "output_kg", run_by_id[release.run_id].output_kg)
        codes = entry["release_codes"]
        if isinstance(codes, list):
            codes.append(release.code)
    rows: list[dict[str, object]] = []
    for key in order:
        entry = buckets[key]
        entry["share_of_standing_percent"] = validation.percent(
            int(str(entry["standing_decisions"])), len(standing)
        )
        entry["standing_decisions_denominator"] = len(standing)
        entry["standing_releases_denominator"] = releasable
        rows.append(entry)
    return rows


__all__ = [
    "blend_kind_profile",
    "failure_reason_mix",
    "homogeneity_profile",
    "operator_profile",
    "proportion_deviation_profile",
    "purpose_profile",
    "recipe_profile",
    "release_expiry_profile",
    "release_turnaround",
    "sample_age_horizon",
    "sample_point_profile",
    "sampler_profile",
]
