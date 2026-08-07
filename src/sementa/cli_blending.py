"""CLI handlers for seed lot blending recipes to release.

The group is "blending" because that is the work: formulating a
lot its components were not. Command names follow the seed
instead -- recipe, component, run, draw, sample, release -- so
typing a step reminds the curator of its gates: proportions sum
to 100, component lots usable, draws recorded, homogeneity a
variance gate, release checked by a second person. Reports that
demand action exit nonzero: overdue runs, unverified and failed
samples, homogeneity failures, expiring releases, and an
unhealthy dashboard fail loudly in cron while remedies are
still cheap. Guidance commands answer without any recipe on
record. Preview commands sit beside the gated operations they
rehearse.

INTEGRATION: import this module in ``cli.py`` (alphabetical:
after ``cli_budget``, before ``cli_capa`` -- re-check) and add
``cli_blending.GROUP`` to the group tuple beside
``cli_certification.GROUP``.
"""

from sementa import (
    blending,
    blending_analysis,
    blending_depth,
    blending_economics,
    blending_export,
    blending_history,
    blending_planning,
    blending_reports,
    blending_scenarios,
)
from sementa import cli_support as cli

_BLENDING_COMMANDS = (
    (
        "recipe-add",
        "draft one blend recipe, targets stated",
        "--code! --name! --crop-name!"
        " --blend-kind=variety_mixture@BLEND_KINDS"
        " --purpose=commercial_sowing@BLEND_PURPOSES"
        " --target-batch-kg=0:float --tolerance-percent=2:float"
        " --target-marker-percent=0:float"
        " --max-marker-deviation-percent=5:float"
        " --max-cv-percent=5:float --min-samples=5:int"
        " --min-germination-percent=0:float"
        " --min-purity-percent=0:float"
        " --max-moisture-percent=100:float"
        " --run-fee-cents=0:int --sample-fee-cents=0:int ...notes",
    ),
    (
        "recipe-list",
        "list blend recipes",
        "--status@BLEND_RECIPE_STATUSES --blend-kind@BLEND_KINDS"
        " --purpose@BLEND_PURPOSES --crop-name ...page",
    ),
    ("recipe-show", "one blend recipe by id", "recipe_id:int"),
    ("recipe-activate", "publish a draft recipe, proportions sum to 100", "recipe_id:int"),
    ("recipe-suspend", "stop new runs, reason kept", "recipe_id:int --reason!"),
    ("recipe-reinstate", "return a suspended recipe to active", "recipe_id:int"),
    ("recipe-retire", "retire a recipe, no open runs", "recipe_id:int --reason!"),
    (
        "component-add",
        "add one component lot to a draft recipe",
        "--recipe-id!:int --seed-lot-id!:int --code="
        " --proportion-percent!:float"
        " --component-role=primary@BLEND_COMPONENT_ROLES"
        " --unit-cost-cents-per-kg=0:int --sequence=0:int ...notes",
    ),
    (
        "component-list",
        "list blend components",
        "--status@BLEND_COMPONENT_STATUSES --recipe-id:int"
        " --seed-lot-id:int --component-role@BLEND_COMPONENT_ROLES"
        " ...page",
    ),
    ("component-show", "one blend component by id", "component_id:int"),
    (
        "component-update",
        "revise one component while its recipe is draft",
        "component_id:int --proportion-percent:float"
        " --component-role@BLEND_COMPONENT_ROLES"
        " --unit-cost-cents-per-kg:int --sequence:int ...notes",
    ),
    (
        "component-remove",
        "remove one component from a draft recipe, reason kept",
        "component_id:int --reason!",
    ),
    (
        "run-add",
        "plan one run of an active recipe, draws seeded",
        "--code! --recipe-id!:int --operator!"
        " --planned-batch-kg!:float --output-lot-code="
        " --equipment= --additive-kg=0:float --planned-date ...notes",
    ),
    (
        "run-list",
        "list blending runs",
        "--status@BLEND_RUN_STATUSES --recipe-id:int --operator ...page",
    ),
    ("run-show", "one blending run by id", "run_id:int"),
    ("run-start", "start a planned run, lots rechecked", "run_id:int --started-date"),
    ("run-cancel", "cancel a planned or in-progress run", "run_id:int --reason!"),
    (
        "run-complete",
        "complete blending, draws in tolerance, output weighed",
        "run_id:int --output-kg!:float --completed-date" " --additive-kg:float",
    ),
    ("run-quarantine", "quarantine a run, reason kept", "run_id:int --reason!"),
    (
        "run-resume",
        "resume a quarantined run into a new round",
        "run_id:int --reason! --started-date",
    ),
    (
        "draw-list",
        "list blend draws",
        "--status@BLEND_DRAW_STATUSES --run-id:int" " --component-id:int --seed-lot-id:int ...page",
    ),
    ("draw-show", "one blend draw by id", "draw_id:int"),
    (
        "draw-record",
        "record the weight actually drawn from a component lot",
        "draw_id:int --drawn-kg!:float --drawn-by! --drawn-date ...notes",
    ),
    (
        "draw-supersede",
        "retire a draw for a corrected replacement, reason kept",
        "draw_id:int --reason!",
    ),
    (
        "sample-record",
        "record one homogeneity sample against the recipe target",
        "--code! --run-id!:int --sampler! --marker-percent!:float"
        " --sample-point=middle@BLEND_SAMPLE_POINTS"
        " --sample-kg=0:float --germination-percent=0:float"
        " --purity-percent=0:float --moisture-percent=0:float"
        " --sample-date ...notes",
    ),
    (
        "sample-list",
        "list homogeneity samples",
        "--status@BLEND_SAMPLE_STATUSES --verdict@BLEND_VERDICTS"
        " --run-id:int --sample-point@BLEND_SAMPLE_POINTS"
        " --sampler ...page",
    ),
    ("sample-show", "one homogeneity sample by id", "sample_id:int"),
    (
        "sample-verify",
        "verify a sample by a second person",
        "sample_id:int --verified-by! --verified-date",
    ),
    (
        "sample-supersede",
        "retire a sample for a resample, reason kept",
        "sample_id:int --reason!",
    ),
    (
        "release-record",
        "release, quarantine, or reject, checked by a second person",
        "--code! --run-id!:int"
        " --decision!@BLEND_RELEASE_DECISIONS --decided-by!"
        " --checked-by! --rationale! --decision-date"
        " --expiry-date ...notes",
    ),
    (
        "release-list",
        "list blend release decisions",
        "--status@BLEND_RELEASE_STATUSES"
        " --decision@BLEND_RELEASE_DECISIONS --run-id:int"
        " --decided-by ...page",
    ),
    ("release-show", "one blend release by id", "release_id:int"),
    (
        "release-supersede",
        "supersede a standing release, run returns to blended",
        "release_id:int --reason!",
    ),
    ("census", "runs by blend kind and status"),
    ("awaiting-draws", "in-progress runs owing component draws"),
    ("awaiting-samples", "blended runs short of verified samples"),
    ("awaiting-release", "release gate passes, decision still owed"),
    ("overdue-runs", "open runs past due date (exit 1 if any)"),
    ("unverified-samples", "samples awaiting a second person (exit 1 if any)"),
    ("failed-samples", "verified samples that failed (exit 1 if any)"),
    (
        "homogeneity-failures",
        "blended runs over the variance ceiling (exit 1 if any)",
    ),
    ("release-outcomes", "standing release decisions by kind"),
    ("component-usage", "kilograms and cents drawn per component lot"),
    ("expiring-releases", "releases expiring inside 30 days (exit 1 if any)"),
    ("cost-summary", "blending money in cents, by stream"),
    ("recipe-summary", "one recipe whole: components and runs", "recipe_id:int"),
    ("run-summary", "one run whole: draws to release", "run_id:int"),
    ("dashboard", "blending health (exit 1 if attention)"),
    ("briefing", "the blending position as managers read it"),
    ("run-briefing", "one run's standing in words", "run_id:int"),
    ("checklist", "ordered steps for one blending phase", "phase"),
    ("glossary", "blending terms in teaching order"),
    ("faq", "questions blending keepers ask first"),
    ("quality", "housekeeping grade for one run", "run_id:int"),
    ("portfolio-quality", "every open run graded, worst first"),
    ("preview-recipe", "whether a recipe would activate", "recipe_id:int"),
    ("preview-completion", "whether a run would complete", "run_id:int"),
    ("preview-homogeneity", "the variance gate on current samples", "run_id:int"),
    (
        "preview-release",
        "whether a release decision would stand",
        "run_id:int --decision=release@BLEND_RELEASE_DECISIONS",
    ),
    (
        "preview-formulation",
        "stated formulation scaled to a batch",
        "--recipe-id!:int --batch-kg=0:float",
    ),
    ("methods", "blending definitions, standards, thresholds"),
    ("scenarios", "worked blending judgements for training"),
    ("seasonal-readiness", "runs releasable through next month"),
    ("recipe-briefing", "one recipe's standing in words", "recipe_id:int"),
    ("sample-age-horizon", "open runs by verified-sample age"),
    ("blend-kind-profile", "evidence and outcome shape by blend kind"),
    ("purpose-profile", "evidence and outcome shape by purpose"),
    ("recipe-profile", "each recipe: runs, evidence, and money"),
    ("operator-profile", "each operator's blending record"),
    ("sampler-profile", "each sampler's homogeneity record"),
    ("sample-point-profile", "marker shape by sample point"),
    ("failure-reason-mix", "which release gate does the refusing"),
    ("release-turnaround", "planned to decided against the clock"),
    ("proportion-deviation-profile", "draw truth by component role"),
    ("homogeneity-profile", "runs by variance-gate standing"),
    ("release-expiry-profile", "standing releases by time left"),
    ("recipe-activation-plan", "draft recipes in activation order"),
    (
        "run-schedule-plan",
        "runs to move inside the horizon",
        "--horizon-days=30:int",
    ),
    ("draw-weighing-plan", "component draws still to weigh"),
    (
        "sample-capacity-plan",
        "samples blended runs still owe, batched",
        "--samples-per-session=10:int",
    ),
    ("verification-queue-plan", "recorded samples in verification order"),
    ("release-docket-plan", "blended runs a decider can take"),
    (
        "release-renewal-plan",
        "standing releases lapsing inside the horizon",
        "--horizon-days=90:int",
    ),
    ("export-recipes", "recipe register as CSV"),
    ("export-components", "component register as CSV"),
    ("export-runs", "run register as CSV"),
    ("export-draws", "draw register as CSV"),
    ("export-samples", "sample register as CSV"),
    ("export-releases", "release register as CSV"),
    ("export-summary", "register sizes, status counts, and totals"),
    ("recipe-trace", "one recipe whole: components to releases", "recipe_id:int"),
    (
        "component-trace",
        "one component lot: formulation to output lots",
        "component_id:int",
    ),
    ("run-trace", "one run whole: draws to decision", "run_id:int"),
    ("draw-trace", "one draw: weighing to consequence", "draw_id:int"),
    ("sample-trace", "one sample: probe to gate", "sample_id:int"),
    ("release-trace", "one decision whole: evidence to expiry", "release_id:int"),
    ("economics", "blending economics overview"),
)

_BLENDING_HANDLERS: dict[str, cli.Handler] = {
    "economics": cli.answer(blending_economics.blend_economics_summary),
    "recipe-add": cli.record(blending.create_recipe),
    "recipe-list": cli.listing(blending.list_recipes),
    "recipe-show": cli.record(blending.get_recipe, by="recipe_id"),
    "recipe-activate": cli.record(blending.activate_recipe, by="recipe_id"),
    "recipe-suspend": cli.record(blending.suspend_recipe, by="recipe_id"),
    "recipe-reinstate": cli.record(blending.reinstate_recipe, by="recipe_id"),
    "recipe-retire": cli.record(blending.retire_recipe, by="recipe_id"),
    "component-add": cli.record(blending.add_component),
    "component-list": cli.listing(blending.list_components),
    "component-show": cli.record(blending.get_component, by="component_id"),
    "component-update": cli.record(blending.update_component, by="component_id"),
    "component-remove": cli.record(blending.remove_component, by="component_id"),
    "run-add": cli.record(blending.create_run),
    "run-list": cli.listing(blending.list_runs),
    "run-show": cli.record(blending.get_run, by="run_id"),
    "run-start": cli.record(blending.start_run, by="run_id"),
    "run-cancel": cli.record(blending.cancel_run, by="run_id"),
    "run-complete": cli.record(blending.complete_run, by="run_id"),
    "run-quarantine": cli.record(blending.quarantine_run, by="run_id"),
    "run-resume": cli.record(blending.resume_run, by="run_id"),
    "draw-list": cli.listing(blending.list_draws),
    "draw-show": cli.record(blending.get_draw, by="draw_id"),
    "draw-record": cli.record(blending.record_draw, by="draw_id"),
    "draw-supersede": cli.record(blending.supersede_draw, by="draw_id"),
    "sample-record": cli.record(blending.record_sample),
    "sample-list": cli.listing(blending.list_samples),
    "sample-show": cli.record(blending.get_sample, by="sample_id"),
    "sample-verify": cli.record(blending.verify_sample, by="sample_id"),
    "sample-supersede": cli.record(blending.supersede_sample, by="sample_id"),
    "release-record": cli.record(blending.record_release),
    "release-list": cli.listing(blending.list_releases),
    "release-show": cli.record(blending.get_release, by="release_id"),
    "release-supersede": cli.record(blending.supersede_release, by="release_id"),
    "census": cli.answer(blending_reports.blending_census),
    "awaiting-draws": cli.answer(blending_reports.awaiting_draws),
    "awaiting-samples": cli.answer(blending_reports.awaiting_samples),
    "awaiting-release": cli.answer(blending_reports.awaiting_release),
    "overdue-runs": cli.flagged_answer(blending_reports.overdue_runs),
    "unverified-samples": cli.flagged_answer(blending_reports.unverified_samples),
    "failed-samples": cli.flagged_answer(blending_reports.failed_samples),
    "homogeneity-failures": cli.flagged_answer(blending_reports.homogeneity_failures),
    "release-outcomes": cli.answer(blending_reports.release_outcomes),
    "component-usage": cli.answer(blending_reports.component_usage),
    "expiring-releases": cli.flagged_answer(blending_reports.expiring_releases),
    "cost-summary": cli.answer(blending_reports.cost_summary),
    "recipe-summary": cli.answer(blending_reports.recipe_summary, by="recipe_id"),
    "run-summary": cli.answer(blending_reports.run_summary, by="run_id"),
    "dashboard": cli.dashboard(blending_reports.blending_dashboard),
    "briefing": cli.answer(blending_depth.briefing),
    "run-briefing": cli.answer(blending_depth.run_briefing, by="run_id"),
    "checklist": cli.answer(blending_depth.checklist),
    "glossary": cli.answer(blending_depth.glossary),
    "faq": cli.answer(blending_depth.frequently_asked),
    "quality": cli.answer(blending_depth.run_quality, by="run_id"),
    "portfolio-quality": cli.answer(blending_depth.portfolio_quality),
    "preview-recipe": cli.answer(blending_depth.recipe_preview, by="recipe_id"),
    "preview-completion": cli.answer(blending_depth.completion_preview, by="run_id"),
    "preview-homogeneity": cli.answer(blending_depth.homogeneity_preview, by="run_id"),
    "preview-release": cli.answer(blending_depth.release_preview, by="run_id"),
    "preview-formulation": cli.answer(blending_depth.formulation_preview),
    "methods": cli.answer(blending_depth.method_notes),
    "scenarios": cli.answer(blending_scenarios.worked_scenarios),
    "seasonal-readiness": cli.answer(blending_scenarios.seasonal_readiness),
    "recipe-briefing": cli.answer(blending_scenarios.recipe_briefing, by="recipe_id"),
    "sample-age-horizon": cli.answer(blending_analysis.sample_age_horizon),
    "blend-kind-profile": cli.answer(blending_analysis.blend_kind_profile),
    "purpose-profile": cli.answer(blending_analysis.purpose_profile),
    "recipe-profile": cli.answer(blending_analysis.recipe_profile),
    "operator-profile": cli.answer(blending_analysis.operator_profile),
    "sampler-profile": cli.answer(blending_analysis.sampler_profile),
    "sample-point-profile": cli.answer(blending_analysis.sample_point_profile),
    "failure-reason-mix": cli.answer(blending_analysis.failure_reason_mix),
    "release-turnaround": cli.answer(blending_analysis.release_turnaround),
    "proportion-deviation-profile": cli.answer(blending_analysis.proportion_deviation_profile),
    "homogeneity-profile": cli.answer(blending_analysis.homogeneity_profile),
    "release-expiry-profile": cli.answer(blending_analysis.release_expiry_profile),
    "recipe-activation-plan": cli.answer(blending_planning.recipe_activation_plan),
    "run-schedule-plan": cli.answer(blending_planning.run_schedule_plan),
    "draw-weighing-plan": cli.answer(blending_planning.draw_weighing_plan),
    "sample-capacity-plan": cli.answer(blending_planning.sample_capacity_plan),
    "verification-queue-plan": cli.answer(blending_planning.verification_queue_plan),
    "release-docket-plan": cli.answer(blending_planning.release_docket_plan),
    "release-renewal-plan": cli.answer(blending_planning.release_renewal_plan),
    "export-recipes": cli.answer(blending_export.recipes_csv),
    "export-components": cli.answer(blending_export.components_csv),
    "export-runs": cli.answer(blending_export.runs_csv),
    "export-draws": cli.answer(blending_export.draws_csv),
    "export-samples": cli.answer(blending_export.samples_csv),
    "export-releases": cli.answer(blending_export.releases_csv),
    "export-summary": cli.answer(blending_export.export_summary),
    "recipe-trace": cli.answer(blending_history.recipe_trace, by="recipe_id"),
    "component-trace": cli.answer(blending_history.component_trace, by="component_id"),
    "run-trace": cli.answer(blending_history.run_trace, by="run_id"),
    "draw-trace": cli.answer(blending_history.draw_trace, by="draw_id"),
    "sample-trace": cli.answer(blending_history.sample_trace, by="sample_id"),
    "release-trace": cli.answer(blending_history.release_trace, by="release_id"),
}

GROUP = cli.Group(
    "blending",
    "seed lot blending: recipes, components, runs, draws, samples, release",
    _BLENDING_COMMANDS,
    _BLENDING_HANDLERS,
)
