"""CLI handlers for field trials and pollinator observations."""

import argparse

from sementa import cli_support as cli
from sementa import trial_reports, trials
from sementa.store import Store

_TRIAL_COMMANDS = (
    (
        "plan",
        "plan a field trial for one accession",
        "--code! --accession-id!:int --site-name! --country! --season-year!:int"
        " --purpose=evaluation@TRIAL_PURPOSES --replicates=3:int"
        " --plot-size-m2:float --isolation=distance@ISOLATION_METHODS ...notes",
    ),
    (
        "list",
        "list field trials",
        "--accession-id:int --purpose@TRIAL_PURPOSES --status@TRIAL_STATUSES"
        " --season-year:int ...page",
    ),
    (
        "transition",
        "sow, grow, harvest, fail, or cancel a trial",
        "trial_id:int status@TRIAL_STATUSES --event-date ...reason",
    ),
    (
        "observe",
        "record one field visit's measurements",
        "trial_id:int --observation-date! --emergence-percent:float"
        " --flowering-percent:float --pollinator-visits-per-hour:float"
        " --seed-set-percent:float --yield-grams:float --plant-count:int"
        " --observer= ...notes",
    ),
    ("show", "one trial with observation means", "trial_id:int"),
    (
        "compare",
        "rank a season's trials by seed set",
        "--season-year!:int --purpose=evaluation@TRIAL_PURPOSES",
    ),
    ("pollinators", "visitation against seed set across trials"),
    ("unobserved", "planted trials with no observations (exit 1 if any)"),
    ("history", "every trial of one accession", "accession_id:int"),
    ("sites", "mean performance per trial site"),
    (
        "sowing-plan",
        "seed needed for a target stand per replicate",
        "--target-plants-per-replicate!:int --replicates=3:int"
        " --expected-germination-percent!:float"
        " --expected-emergence-percent=90:float --safety-margin-percent=20:float",
    ),
    ("dashboard", "trial programme health (exit 1 if attention)"),
)


def _sowing_plan(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    del store  # pure arithmetic; no collection state involved
    plan = trials.sowing_plan(
        target_plants_per_replicate=args.target_plants_per_replicate,
        replicates=args.replicates,
        expected_germination_percent=args.expected_germination_percent,
        expected_emergence_percent=args.expected_emergence_percent,
        safety_margin_percent=args.safety_margin_percent,
    )
    return plan, 0


_TRIAL_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        trials.plan_trial,
        "code accession_id site_name country season_year purpose replicates"
        " plot_size_m2 isolation notes",
    ),
    "list": cli.listing(trials.list_trials, "accession_id purpose status season_year limit offset"),
    "transition": cli.record(
        trials.transition_trial, "event_date reason", by="trial_id", pos="status"
    ),
    "observe": cli.record(
        trials.record_observation,
        "observation_date emergence_percent flowering_percent"
        " pollinator_visits_per_hour seed_set_percent yield_grams plant_count"
        " observer notes",
        by="trial_id",
    ),
    "show": cli.answer(trials.trial_summary, by="trial_id"),
    "compare": cli.answer(trial_reports.season_comparison, "season_year purpose"),
    "pollinators": cli.answer(trial_reports.pollinator_report),
    "unobserved": cli.flagged_answer(trial_reports.unobserved_trials),
    "history": cli.answer(trial_reports.accession_trial_history, by="accession_id"),
    "sites": cli.answer(trial_reports.site_comparison),
    "sowing-plan": _sowing_plan,
    "dashboard": cli.dashboard(trial_reports.trial_dashboard),
}

GROUP = cli.Group("trial", "field trials and pollinators", _TRIAL_COMMANDS, _TRIAL_HANDLERS)
