"""CLI handlers for viability testing and its statistics."""

from __future__ import annotations

import argparse

from sementa import declarations, viability, viability_analysis, viability_stats
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
from sementa.store import Store


def add_viability_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("viability", help="viability testing")
    sub = group.add_subparsers(dest="viability_command", required=True)
    record = sub.add_parser("record", help="record a viability test")
    record.add_argument("--lot-id", required=True, type=int)
    record.add_argument("--test-date", required=True)
    record.add_argument("--seeds-tested", required=True, type=int)
    record.add_argument("--normal-seedlings", required=True, type=int)
    record.add_argument("--replicates", type=int, default=4)
    record.add_argument("--abnormal-seedlings", type=int, default=0)
    record.add_argument("--dormant-seeds", type=int, default=0)
    record.add_argument("--dead-seeds", type=int, default=0)
    record.add_argument("--method", default="germination", choices=declarations.TEST_METHODS)
    record.add_argument("--purpose", default="monitoring", choices=declarations.TEST_PURPOSES)
    record.add_argument("--analyst", required=True)
    record.add_argument("--notes", default="")
    listing = sub.add_parser("list", help="list viability tests")
    listing.add_argument("--lot-id", type=int)
    add_pagination_arguments(listing)
    due = sub.add_parser("due", help="lots due for retest (exit 1 if any)")
    due.add_argument("--tested-only", action="store_true", help="exclude never-tested lots")
    trend = sub.add_parser("trend", help="germination trend for one lot")
    trend.add_argument("lot_id", type=int)
    declining = sub.add_parser("declining", help="lots falling fast (exit 1 if any)")
    declining.add_argument("--max-slope", type=float, default=-0.5)
    declining.add_argument("--minimum-tests", type=int, default=2)
    forecast = sub.add_parser("forecast", help="retests due per coming month")
    forecast.add_argument("--months", type=int, default=12)
    summary = sub.add_parser("summary", help="seed-weighted germination by group")
    summary.add_argument("--group-by", default="method", choices=viability_analysis.GROUPINGS)
    compare = sub.add_parser("compare", help="are two tests significantly different?")
    compare.add_argument("first_test_id", type=int)
    compare.add_argument("second_test_id", type=int)
    sizing = sub.add_parser("sample-size", help="seeds needed for a target margin")
    sizing.add_argument("--margin-percent", required=True, type=float)
    sizing.add_argument("--expected-percent", type=float, default=90.0)


def handle_viability(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.viability_command
    if command == "record":
        return record_result(
            viability.record_test(
                store,
                lot_id=args.lot_id,
                test_date=args.test_date,
                seeds_tested=args.seeds_tested,
                normal_seedlings=args.normal_seedlings,
                replicates=args.replicates,
                abnormal_seedlings=args.abnormal_seedlings,
                dormant_seeds=args.dormant_seeds,
                dead_seeds=args.dead_seeds,
                method=args.method,
                purpose=args.purpose,
                analyst=args.analyst,
                notes=args.notes,
            )
        )
    if command == "list":
        tests = viability.list_tests(
            store, lot_id=args.lot_id, limit=args.limit, offset=args.offset
        )
        return listing_payload(tests)
    if command == "due":
        due = viability_stats.lots_due_for_retest(store, include_untested=not args.tested_only)
        return [item.as_dict() for item in due], 1 if due else 0
    if command == "trend":
        return viability_analysis.lot_trend(store, args.lot_id).as_dict(), 0
    if command == "declining":
        findings = viability_analysis.declining_lots(
            store, max_slope=args.max_slope, minimum_tests=args.minimum_tests
        )
        return findings, 1 if findings else 0
    if command == "forecast":
        return viability_stats.retest_forecast(store, months=args.months), 0
    if command == "summary":
        return viability_analysis.grouped_summary(store, args.group_by), 0
    if command == "compare":
        first = viability.get_test(store, args.first_test_id)
        second = viability.get_test(store, args.second_test_id)
        return viability_analysis.compare_tests(first, second), 0
    needed = viability_analysis.seeds_needed(args.margin_percent, args.expected_percent)
    payload = {
        "margin_percent": args.margin_percent,
        "expected_percent": args.expected_percent,
        "seeds_needed": needed,
    }
    return payload, 0
