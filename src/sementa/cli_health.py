"""CLI handlers for seed health: health tests and dormancy treatments.

The group is ``seed-health``, not ``health``: ``sementa health``
already reports database and schema status, and renaming it would
break that contract. Every rule lives in the domain modules.
"""

import argparse

from sementa import cli_support as cli
from sementa import dormancy, dormancy_reports, health_reports, seed_health
from sementa.store import Store

_SEED_HEALTH_COMMANDS = (
    (
        "record-test",
        "record a seed-health test",
        "...sample-test --organism!~organism --method!@HEALTH_TEST_METHODS --infected-seeds!:int"
        " --result@HEALTH_RESULTS~health-result",
    ),
    (
        "tests",
        "list seed-health tests, newest first",
        "--lot-id:int --method@HEALTH_TEST_METHODS --result@HEALTH_RESULTS ...page",
    ),
    ("show-test", "show one seed-health test", "test_id:int"),
    ("summary", "latest result per organism for a lot (exit 1 if blocked)", "lot_id:int"),
    ("positive", "live lots blocked by a positive test (exit 1 if any)"),
    ("inconclusive", "live lots whose latest test needs a retest (exit 1 if any)"),
    (
        "record-treatment",
        "record a dormancy treatment",
        "--lot-id!:int --treatment-date! --method!@DORMANCY_METHODS --duration-days=0:int"
        " --temperature-c:float --applied-by! --viability-test-id:int~follow-up-test ...notes",
    ),
    (
        "treatments",
        "list dormancy treatments, newest first",
        "--lot-id:int --method@DORMANCY_METHODS ...page",
    ),
    (
        "link-test",
        "link a treatment to its follow-up viability test",
        "treatment_id:int --viability-test-id!:int",
    ),
    ("effectiveness", "germination before/after one dormancy treatment", "treatment_id:int"),
    ("organisms", "latest-result summary per organism"),
    ("retest-queue", "inconclusive lots awaiting retest (exit 1 if any)"),
    ("coverage", "share of live lots with health evidence"),
    ("stale", "lots with ageing health evidence (exit 1 if any)", "--max-age-days=1095:int"),
    ("quarantine-suggestions", "positive lots without an open case (exit 1 if any)"),
    ("methods", "dormancy method usage and typical dose"),
    ("effectiveness-summary", "treatment verdicts tallied by method"),
)


def _summary(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    summary = seed_health.lot_health_summary(store, args.lot_id)
    return cli.flagged(summary, when=bool(summary["blocked_for_distribution"]))


def _effectiveness(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return dormancy.treatment_effectiveness(store, args.treatment_id).as_dict(), 0


_SEED_HEALTH_HANDLERS: dict[str, cli.Handler] = {
    "record-test": cli.record(
        seed_health.record_health_test,
        "lot_id test_date organism method seeds_tested infected_seeds result analyst notes",
    ),
    "tests": cli.listing(seed_health.list_health_tests, "lot_id method result limit offset"),
    "show-test": cli.record(seed_health.get_health_test, by="test_id"),
    "summary": _summary,
    "positive": cli.flagged_answer(health_reports.positive_lots),
    "inconclusive": cli.flagged_answer(health_reports.inconclusive_lots),
    "record-treatment": cli.record(
        dormancy.record_dormancy_treatment,
        "lot_id treatment_date method duration_days temperature_c"
        " applied_by viability_test_id notes",
    ),
    "treatments": cli.listing(dormancy.list_dormancy_treatments, "lot_id method limit offset"),
    "link-test": cli.record(
        dormancy.link_treatment_test, by="treatment_id", pos="viability_test_id"
    ),
    "organisms": cli.answer(health_reports.organism_summary),
    "quarantine-suggestions": cli.flagged_answer(health_reports.quarantine_suggestions),
    "stale": cli.flagged_answer(health_reports.stale_health_evidence, "max_age_days"),
    "coverage": cli.answer(health_reports.coverage_summary),
    "retest-queue": cli.flagged_answer(health_reports.retest_queue),
    "methods": cli.answer(dormancy_reports.method_summary),
    "effectiveness-summary": cli.answer(dormancy_reports.effectiveness_summary),
    "effectiveness": _effectiveness,
}

GROUP = cli.Group(
    "seed-health",
    "seed-health testing and dormancy treatments",
    _SEED_HEALTH_COMMANDS,
    _SEED_HEALTH_HANDLERS,
)
