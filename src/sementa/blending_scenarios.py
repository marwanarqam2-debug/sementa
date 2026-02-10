"""Blending scenarios, seasonal readiness, and a recipe briefing.

Depth additions beside blending_depth: worked scenarios that
teach the gates, a next-month readiness ceiling, and a briefing
for one recipe (run_briefing already lives in blending_depth).
The reports count; these judge.

Design notes:

- Worked scenarios state their facts and judge them through the
  same primitives the previews and operations share --
  blending.sample_failures against a stated marker target, the
  proportion-sum and minimum-component declarations activation
  states, the actual-proportion arithmetic completion states,
  the coefficient-of-variation formula homogeneity_stats states,
  and the output, second-person, and round-evidence rules as
  the operations word them -- so a scenario answer and an
  operation refusal cannot drift apart in substance. They take
  ``store`` for CLI parity with certification_scenarios but read
  nothing from it: training must answer on an empty register,
  and previews proper need a recorded recipe or run. Each
  scenario names the preview or report command that rehearses
  its gate against live records, where one exists.
- Seasonal readiness is a ceiling in runs, not an average.
  Blended runs whose release gate already passes and whose
  verified samples stay inside the stale window through next
  month are releasable through the window; pipeline runs are
  the smaller of open runs owing evidence and what demonstrated
  decision throughput could clear. Releases valid through the
  window are counted beside the ceiling, because seed already
  released needs dispatch, not decisions. Denominators are
  stated beside every figure, because each input is a proxy
  with a named weakness.
- The recipe briefing follows run_briefing: the record plus a
  one-sentence reading whose priority order is stated, so the
  sentence a manager repeats names the next action.
"""

import datetime
import math

from sementa import blending, declarations, guidance, validation
from sementa.store import Store

# A 60/40 variety mixture that passes every stated gate, stated
# once so each scenario can move exactly one figure across its bar.
_TARGET_MARKER = 60.0
_MAX_DEVIATION = 5.0
_MAX_CV = declarations.BLEND_DEFAULT_MAX_CV_PERCENT
_TOLERANCE = declarations.BLEND_DEFAULT_TOLERANCE_PERCENT


def _sample_failures(marker: float) -> list[str]:
    """Judge one stated marker through the core sample primitive."""
    return blending.sample_failures(
        marker_percent=marker,
        target_marker_percent=_TARGET_MARKER,
        max_marker_deviation_percent=_MAX_DEVIATION,
    )


def _cv(markers: tuple[float, ...]) -> float:
    """Coefficient of variation as homogeneity_stats computes it.

    Sample standard deviation over mean, in percent: the same
    formula, stated here because the core function reads a
    recorded run and a scenario states its markers instead.
    """
    mean = round(sum(markers) / len(markers), 2)
    variance = sum((value - mean) ** 2 for value in markers) / (len(markers) - 1)
    return round(round(math.sqrt(variance), 2) * 100.0 / mean, 2)


def worked_scenarios(store: Store) -> dict[str, object]:
    """Worked blending judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and
    the answer the system gives, so a new blending keeper can
    test their intuition before a real lot depends on it. The
    scenarios are deliberately the ones that surprise people:
    endpoints that pass, a short batch blended true, samples
    averaging on target while alternating rich and lean, and a
    failed sample that a good mean cannot average away.
    Verdicts are precise about the operation: failing samples
    are recorded, while activation, completion, and release
    refusals write nothing.
    """
    _ = store
    endpoints = _sample_failures(55.0) + _sample_failures(65.0)
    sum_97 = 60.0 + 37.0
    sum_blockers = (
        [
            f"component proportions sum to {sum_97:g}%, not 100%;"
            " the formulation is missing or double-counting a share"
        ]
        if abs(sum_97 - 100.0) > declarations.BLEND_SUM_TOLERANCE_PERCENT
        else []
    )
    short_drawn = 48.0 + 32.0
    short_actual = (round(48.0 * 100.0 / short_drawn, 2), round(32.0 * 100.0 / short_drawn, 2))
    short_blockers = [
        f"actual proportion {actual:g}% outside the {_TOLERANCE:g}-point tolerance"
        for actual, target in zip(short_actual, (60.0, 40.0), strict=True)
        if abs(actual - target) > _TOLERANCE
    ]
    skewed_actual = (70.0, 30.0)
    skewed_blockers = [
        f"component drew {actual:g}% against a {target:g}% target, outside the"
        f" {_TOLERANCE:g}-point tolerance"
        for actual, target in zip(skewed_actual, (60.0, 40.0), strict=True)
        if abs(actual - target) > _TOLERANCE
    ]
    rich_lean = (55.0, 60.0, 65.0)
    rich_lean_failures = [failure for marker in rich_lean for failure in _sample_failures(marker)]
    rich_lean_cv = _cv(rich_lean)
    rich_lean_blockers = (
        [
            f"marker coefficient of variation {rich_lean_cv:g}% exceeds the"
            f" {_MAX_CV:g}% ceiling; the blend is not homogeneous"
        ]
        if rich_lean_cv > _MAX_CV
        else []
    )
    diluted = (54.0, 66.0) + (60.0,) * 8
    diluted_failures = [failure for marker in diluted for failure in _sample_failures(marker)]
    diluted_cv = _cv(diluted)
    germination_mean = round((76.0 + 78.0 + 80.0) / 3, 2)
    germination_blockers = (
        [f"mean germination {germination_mean:g}% below recipe floor 80%"]
        if germination_mean < 80.0
        else []
    )
    second_person = [
        "sample was recorded by lee; verification is a second person",
        "run was blended by sam; the operator does not check its release",
    ]
    drawn_total, additive, output = 100.0, 5.0, 106.0
    output_blockers = (
        [
            f"output {output:g} kg exceeds drawn {drawn_total:g} kg plus"
            f" additive {additive:g} kg; no blend gains seed from the mixer"
        ]
        if output > round(drawn_total + additive, 2)
        else []
    )
    round_blockers = [
        "0 verified homogeneity sample(s) in round 2; the recipe requires 3"
        " before release, and round 1 samples are history"
    ]
    scenarios = [
        guidance.worked_scenario(
            "Marker endpoints pass",
            "Samples at 55% and 65% marker against a 60% target"
            " with a 5-point maximum deviation.",
            "the sample standard includes its endpoints",
            "recorded" if not endpoints else "refused",
            "Pass on both. The deviation band is where homogeneity"
            " is made, and its edges are inside it; failing"
            " endpoints would reject a blend the recipe calls"
            " on target.",
            endpoints,
            "preview-homogeneity",
        ),
        guidance.worked_scenario(
            "Proportions summing to 97 do not activate",
            "Draft recipe with two usable component lots at 60%"
            " and 37%; fees, marker, and floors all stated.",
            "activation requires proportions summing to 100",
            "refused" if sum_blockers else "allowed",
            "Refused. A formulation summing to 97 is a missing"
            " component with good handwriting; revise a proportion"
            " or add the missing lot while the recipe is draft.",
            sum_blockers,
            "preview-recipe",
        ),
        guidance.worked_scenario(
            "A short batch blended true completes",
            "Planned 100 kg at 60/40; the scale records 48 kg"
            " and 32 kg drawn, output weighed under the drawn total.",
            "actual proportions divide by the total recorded draw",
            "allowed" if not short_blockers else "refused",
            "Completes. The denominator is what went into the"
            " mixer, not the planned batch: 48 and 32 are 60% and"
            " 40% of 80 kg, a short batch blended true, which is"
            " a different finding from a full batch blended wrong.",
            short_blockers,
            "preview-completion",
        ),
        guidance.worked_scenario(
            "A full batch blended wrong does not complete",
            "Planned 100 kg at 60/40; draws record 70 kg and"
            " 30 kg, every component drawn, output weighed.",
            "actual proportions sit inside the recipe tolerance",
            "refused" if skewed_blockers else "allowed",
            "Refused at completion, both components named. The"
            " batch is full and the formulation is not in it;"
            " supersede a draw only for a weighing error, never"
            " to edit proportions into tolerance.",
            skewed_blockers,
            "preview-completion",
        ),
        guidance.worked_scenario(
            "Rich and lean samples fail on variance alone",
            "Verified markers 55%, 60%, 65%: every sample inside"
            " its deviation band, mean exactly on the 60% target.",
            "release judges coefficient of variation, not only the mean",
            "refused" if rich_lean_blockers and not rich_lean_failures else "allowed",
            f"Release refused: CV {rich_lean_cv:g}% over the"
            f" {_MAX_CV:g}% ceiling. The blend alternates rich and"
            " lean and averages on target; quarantine and reblend"
            " it before bagging teaches the field what the samples"
            " already know.",
            rich_lean_blockers,
            "preview-release",
        ),
        guidance.worked_scenario(
            "A failed sample is not averaged away",
            "Ten verified markers: 54%, 66%, and eight at 60%."
            f" Mean on target, CV {diluted_cv:g}% inside the ceiling.",
            "release requires every verified sample passing",
            "refused" if diluted_failures and diluted_cv <= _MAX_CV else "allowed",
            "Release refused on the two failed samples alone."
            " Diluting a failure with more probes until the"
            " statistics forgive it is sampling until the answer"
            " improves; investigate the positions, reblend, or"
            " reject on the evidence as it stands.",
            diluted_failures,
            "preview-release",
        ),
        guidance.worked_scenario(
            "Homogeneous but dead seed does not release",
            "Markers on target and uniform; verified germination"
            " 76%, 78%, 80% against an 80% recipe floor.",
            "quality means sit inside the recipe floors at release",
            "refused" if germination_blockers else "allowed",
            f"Release refused: mean germination {germination_mean:g}%"
            " below the floor. A perfectly uniform blend of seed"
            " that will not grow is uniformly worthless;"
            " homogeneity never rescues viability.",
            germination_blockers,
            "preview-release",
        ),
        guidance.worked_scenario(
            "Second persons are not signatures",
            "Sampler lee offers to verify lee's own sample; on"
            " another run, operator sam offers to check a release"
            " ada decided, the office being busy.",
            "verification and checking are second persons",
            "refused",
            "Both refused, nothing written. The verifier and the"
            " checker are the last pairs of eyes between a figure"
            " and a released lot; busy is exactly when those pairs"
            " matter, and the operator's hands do not sign the"
            " blend out even through a colleague's decision.",
            second_person,
            "unverified-samples",
        ),
        guidance.worked_scenario(
            "No blend gains seed from the mixer",
            "Draws record 100 kg, additive coating 5 kg, and the"
            " completed output is weighed at 106 kg.",
            "output may not exceed drawn plus additive weight",
            "refused" if output_blockers else "allowed",
            "Refused. A formulated coating gains its coating, but"
            " no blend gains seed: 105 kg is the ceiling, and the"
            " difference under it is process loss, stated rather"
            " than hidden. Reweigh before arguing with arithmetic.",
            output_blockers,
            "preview-completion",
        ),
        guidance.worked_scenario(
            "A reblend earns its own evidence",
            "Round 1 verified three samples, the run was"
            " quarantined for variance, resumed into round 2,"
            " redrawn, and completed; release is proposed on"
            " round 1 samples.",
            "draws and samples are round-stamped evidence",
            "refused",
            "Refused. Last round's samples describe a blend that"
            " was sent back; round 2 must record its own draws"
            " and earn its own verified samples before any"
            " release gate will look at it.",
            round_blockers,
            "preview-release",
        ),
    ]
    return {
        "scenario_count": len(scenarios),
        "scenarios": scenarios,
        "denominators": {
            "target_marker_percent": _TARGET_MARKER,
            "max_marker_deviation_percent": _MAX_DEVIATION,
            "max_cv_percent": _MAX_CV,
            "tolerance_percent": _TOLERANCE,
            "sum_tolerance_percent": declarations.BLEND_SUM_TOLERANCE_PERCENT,
            "min_components": declarations.BLEND_MIN_COMPONENTS,
            "release_validity_days": declarations.BLEND_RELEASE_VALIDITY_DAYS,
        },
        "reading": (
            f"{len(scenarios)} worked judgement(s): endpoints pass, a short"
            " batch blended true completes, and the proportion, variance,"
            " failed-sample, quality-floor, second-person, output, and"
            " round-evidence gates refuse without writing"
        ),
    }


def seasonal_readiness(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Runs that could be released through next month.

    The ceiling adds two unlike things honestly instead of
    taking a false minimum of them. Releasable runs -- blended
    runs whose release gate passes today and whose oldest
    verified sample stays inside the stale window through the
    whole of next calendar month -- need only a decider and a
    checker. Pipeline runs still owe draws, samples, or a
    reblend, so they are the smaller of:

    - Open runs owing evidence whose due date falls on or
      before the window's end. A run due mid-window counts in
      full even though evidence gathered late leaves its
      decision after the window -- the ceiling is stated as a
      ceiling.
    - Demonstrated decision throughput: release decisions taken
      in the trailing 30 days, scaled to the window's length.
      It measures what the office actually decided, not its
      staffing, and reads zero on a register with no recent
      decision yet, which says nothing about the deciders.

    Releases already standing and valid through the window are
    counted beside the ceiling: that seed needs dispatch, not
    decisions, and conflating the two flatters both. An empty
    register answers zeros, not errors.
    """
    as_of = validation.resolve_today(today)
    window_start, window_end, window_days = validation.next_month_window(as_of)
    stale_days = declarations.BLEND_SAMPLE_STALE_DAYS
    open_runs = [row for row in blending.list_runs(store, limit=10000) if row.open]
    releasable_codes: list[str] = []
    lapsing_codes: list[str] = []
    owing: set[int] = set()
    for run in open_runs:
        samples = blending.verified_samples(store, run)
        ready = run.status == "blended" and not blending.release_blockers(store, run.id)
        if ready and samples:
            oldest = min(row.sample_date for row in samples)
            if (window_end - oldest).days <= stale_days:
                releasable_codes.append(run.code)
            elif (as_of - oldest).days <= stale_days:
                lapsing_codes.append(run.code)
            else:
                owing.add(run.id)
        elif run.due_date <= window_end:
            owing.add(run.id)
    trailing_start = as_of - datetime.timedelta(days=29)
    trailing_decisions = [
        row
        for row in blending.list_releases(store, limit=10000)
        if trailing_start <= row.decision_date <= as_of
    ]
    throughput = round(len(trailing_decisions) * window_days / 30)
    pipeline = min(len(owing), throughput)
    limiting = "runs_owing_evidence" if len(owing) <= throughput else "decision_throughput_proxy"
    limiting_words = (
        "runs owing evidence"
        if limiting == "runs_owing_evidence"
        else "demonstrated decision throughput"
    )
    ceiling = len(releasable_codes) + pipeline
    releases_valid = sum(
        1
        for row in blending.list_releases(store, limit=10000)
        if row.standing
        and row.decision == "release"
        and row.expiry_date is not None
        and row.expiry_date >= window_end
    )
    unverified = len(blending.list_samples(store, status="recorded", limit=10000))
    return {
        **validation.window_header(as_of, window_start, window_end, window_days),
        "ceilings": {
            "releasable_through_window": len(releasable_codes),
            "runs_owing_evidence": len(owing),
            "decision_throughput_proxy": throughput,
        },
        "pipeline_runs": pipeline,
        "ceiling_runs": ceiling,
        "limiting_ceiling": limiting,
        "releasable_run_codes": sorted(releasable_codes),
        "evidence_lapsing_run_codes": sorted(lapsing_codes),
        "releases_valid_through_window": releases_valid,
        "denominators": {
            "open_runs": len(open_runs),
            "stale_window_days": stale_days,
            "decisions_trailing_30_days": len(trailing_decisions),
            "trailing_days": 30,
            "unverified_sample_rows": unverified,
        },
        "reading": (
            f"{ceiling} run(s) could be released through"
            f" {window_start.strftime('%B %Y')}: {len(releasable_codes)}"
            f" already evidenced through the window plus {pipeline}"
            f" pipeline, where {limiting_words} binds first;"
            f" {releases_valid} release(s) already stand valid"
            " through the window"
        ),
    }


def recipe_briefing(
    store: Store, recipe_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One recipe's standing, with a plain-language reading of it.

    The reading follows the order a formulation meets the
    facts: retired and suspended first, then draft blockers,
    then an active recipe's open work -- a run awaiting its
    release decision before runs still blending, because seed
    already homogeneous should not wait behind seed still in
    the mixer -- then a recipe with no runs yet. Run and
    outcome counts divide by the recipe's runs and standing
    decisions, stated beside them.
    """
    as_of = validation.resolve_today(today)
    recipe = blending.get_recipe(store, recipe_id)
    components = blending.included_components(store, recipe_id)
    runs = blending.recipe_runs(store, recipe_id)
    run_ids = {row.id for row in runs}
    standing = [
        row
        for row in blending.list_releases(store, limit=10000)
        if row.standing and row.run_id in run_ids
    ]
    awaiting = [
        row
        for row in runs
        if row.status == "blended" and not blending.release_blockers(store, row.id)
    ]
    open_runs = [row for row in runs if row.open]
    if recipe.status == "retired":
        reading = f"retired: {recipe.status_reason}; a changed formulation is a new recipe"
    elif recipe.status == "suspended":
        reading = (
            f"suspended: {recipe.status_reason}; {len(open_runs)} open run(s)"
            " finish on their own evidence, no new runs until reinstated"
        )
    elif recipe.status == "draft":
        blockers = blending.recipe_blockers(store, recipe_id)
        reading = (
            f"draft {recipe.blend_kind} at"
            f" {blending.proportion_sum(store, recipe_id):g}% over"
            f" {len(components)} included component(s); "
            + ("ready to activate" if not blockers else "; ".join(blockers))
        )
    elif awaiting:
        reading = (
            f"active, with {len(awaiting)} blended run(s) passing the release"
            " gate and awaiting only a decider and checker;"
            f" {len(open_runs)} open run(s) in all"
        )
    elif open_runs:
        reading = (
            f"active {recipe.blend_kind} for {recipe.purpose};"
            f" {len(open_runs)} open run(s) still owe draws, samples,"
            " or a decision"
        )
    elif runs:
        reading = (
            f"active with no open runs; {len(runs)} run(s) on record,"
            f" {sum(1 for row in standing if row.decision == 'release')}"
            " standing release(s) behind it"
        )
    else:
        reading = (
            f"active {recipe.blend_kind} for {recipe.purpose}, proportions"
            " summing to 100 and lots usable; no run planned yet"
        )
    return {
        "as_of": as_of.isoformat(),
        "recipe": recipe.as_dict(),
        "recipe_code": recipe.code,
        "status": recipe.status,
        "included_components": len(components),
        "proportion_sum_percent": blending.proportion_sum(store, recipe_id),
        "activation_blockers": blending.recipe_blockers(store, recipe_id),
        "runs": len(runs),
        "open_runs": len(open_runs),
        "runs_by_status": {
            status: sum(1 for row in runs if row.status == status)
            for status in declarations.BLEND_RUN_STATUSES
        },
        "awaiting_release_run_codes": [row.code for row in awaiting],
        "standing_decisions": len(standing),
        "release_percent_of_standing": validation.percent(
            sum(1 for row in standing if row.decision == "release"), len(standing)
        ),
        "output_kg_total": round(sum(row.output_kg for row in runs), 2),
        "run_fee_cents_total": sum(row.cost_cents for row in runs),
        "reading": reading,
    }


__all__ = [
    "recipe_briefing",
    "seasonal_readiness",
    "worked_scenarios",
]
