"""CLI handlers for seed health: health tests and dormancy treatments.

The group is ``seed-health``, not ``health``: ``sementa health``
already reports database and schema status, and renaming it would
break that contract. Handlers parse, call, and format only; every
rule lives in :mod:`sementa.seed_health`.
"""

from __future__ import annotations

import argparse

from sementa import declarations, dormancy, dormancy_reports, health_reports, seed_health
from sementa.cli_support import (
    HandlerResult,
    listing_payload,
    page_arguments,
    record_result,
    sample_test_arguments,
)
from sementa.store import Store


def add_seed_health_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("seed-health", help="seed-health testing and dormancy treatments")
    sub = group.add_subparsers(dest="seed_health_command", required=True)
    record = sub.add_parser("record-test", help="record a seed-health test")
    sample_test_arguments(record)
    record.add_argument("--organism", required=True, help="pathogen or pest name")
    record.add_argument("--method", required=True, choices=declarations.HEALTH_TEST_METHODS)
    record.add_argument("--infected-seeds", required=True, type=int)
    record.add_argument(
        "--result",
        choices=declarations.HEALTH_RESULTS,
        help="derived from the counts; assert only inconclusive",
    )
    tests = sub.add_parser("tests", help="list seed-health tests, newest first")
    tests.add_argument("--lot-id", type=int)
    tests.add_argument("--method", choices=declarations.HEALTH_TEST_METHODS)
    tests.add_argument("--result", choices=declarations.HEALTH_RESULTS)
    page_arguments(tests)
    show = sub.add_parser("show-test", help="show one seed-health test")
    show.add_argument("test_id", type=int)
    summary = sub.add_parser(
        "summary", help="latest result per organism for a lot (exit 1 if blocked)"
    )
    summary.add_argument("lot_id", type=int)
    sub.add_parser("positive", help="live lots blocked by a positive test (exit 1 if any)")
    sub.add_parser(
        "inconclusive",
        help="live lots whose latest test needs a retest (exit 1 if any)",
    )
    treat = sub.add_parser("record-treatment", help="record a dormancy treatment")
    treat.add_argument("--lot-id", required=True, type=int)
    treat.add_argument("--treatment-date", required=True)
    treat.add_argument("--method", required=True, choices=declarations.DORMANCY_METHODS)
    treat.add_argument("--duration-days", type=int, default=0)
    treat.add_argument("--temperature-c", type=float)
    treat.add_argument("--applied-by", required=True)
    treat.add_argument(
        "--viability-test-id", type=int, help="follow-up viability test, if already run"
    )
    treat.add_argument("--notes", default="")
    treatments = sub.add_parser("treatments", help="list dormancy treatments, newest first")
    treatments.add_argument("--lot-id", type=int)
    treatments.add_argument("--method", choices=declarations.DORMANCY_METHODS)
    page_arguments(treatments)
    link = sub.add_parser("link-test", help="link a treatment to its follow-up viability test")
    link.add_argument("treatment_id", type=int)
    link.add_argument("--viability-test-id", required=True, type=int)
    effectiveness = sub.add_parser(
        "effectiveness", help="germination before/after one dormancy treatment"
    )
    effectiveness.add_argument("treatment_id", type=int)
    sub.add_parser("organisms", help="latest-result summary per organism")
    sub.add_parser("retest-queue", help="inconclusive lots awaiting retest (exit 1 if any)")
    sub.add_parser("coverage", help="share of live lots with health evidence")
    stale = sub.add_parser("stale", help="lots with ageing health evidence (exit 1 if any)")
    stale.add_argument("--max-age-days", type=int, default=1095)
    sub.add_parser(
        "quarantine-suggestions",
        help="positive lots without an open case (exit 1 if any)",
    )
    sub.add_parser("methods", help="dormancy method usage and typical dose")
    sub.add_parser("effectiveness-summary", help="treatment verdicts tallied by method")


def handle_seed_health(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.seed_health_command
    if command == "record-test":
        return record_result(
            seed_health.record_health_test(
                store,
                lot_id=args.lot_id,
                test_date=args.test_date,
                organism=args.organism,
                method=args.method,
                seeds_tested=args.seeds_tested,
                infected_seeds=args.infected_seeds,
                result=args.result,
                analyst=args.analyst,
                notes=args.notes,
            )
        )
    if command == "tests":
        return listing_payload(
            seed_health.list_health_tests(
                store,
                lot_id=args.lot_id,
                method=args.method,
                result=args.result,
                limit=args.limit,
                offset=args.offset,
            )
        )
    if command == "show-test":
        return record_result(seed_health.get_health_test(store, args.test_id))
    if command == "summary":
        summary = seed_health.lot_health_summary(store, args.lot_id)
        return summary, 1 if summary["blocked_for_distribution"] else 0
    if command == "positive":
        flagged = health_reports.positive_lots(store)
        return flagged, 1 if flagged else 0
    if command == "inconclusive":
        flagged = health_reports.inconclusive_lots(store)
        return flagged, 1 if flagged else 0
    if command == "record-treatment":
        return record_result(
            dormancy.record_dormancy_treatment(
                store,
                lot_id=args.lot_id,
                treatment_date=args.treatment_date,
                method=args.method,
                duration_days=args.duration_days,
                temperature_c=args.temperature_c,
                applied_by=args.applied_by,
                viability_test_id=args.viability_test_id,
                notes=args.notes,
            )
        )
    if command == "treatments":
        return listing_payload(
            dormancy.list_dormancy_treatments(
                store,
                lot_id=args.lot_id,
                method=args.method,
                limit=args.limit,
                offset=args.offset,
            )
        )
    if command == "link-test":
        return record_result(
            dormancy.link_treatment_test(store, args.treatment_id, args.viability_test_id)
        )
    if command == "organisms":
        return health_reports.organism_summary(store), 0
    if command == "quarantine-suggestions":
        suggestions = health_reports.quarantine_suggestions(store)
        return suggestions, 1 if suggestions else 0
    if command == "stale":
        ageing = health_reports.stale_health_evidence(store, max_age_days=args.max_age_days)
        return ageing, 1 if ageing else 0
    if command == "coverage":
        return health_reports.coverage_summary(store), 0
    if command == "retest-queue":
        queue = health_reports.retest_queue(store)
        return queue, 1 if queue else 0
    if command == "methods":
        return dormancy_reports.method_summary(store), 0
    if command == "effectiveness-summary":
        return dormancy_reports.effectiveness_summary(store), 0
    effectiveness = dormancy.treatment_effectiveness(store, args.treatment_id)
    return effectiveness.as_dict(), 0
