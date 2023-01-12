"""CLI handlers for viability testing and its statistics.

Due and declining exit 1 while lots need retesting or are falling
fast; trend, forecast, summary, and sample-size are planning views.
"""

import argparse

from sementa import cli_support as cli
from sementa import viability, viability_analysis, viability_stats
from sementa.store import Store

_VIABILITY_COMMANDS = (
    (
        "record",
        "record a viability test",
        "...sample-test --normal-seedlings!:int --replicates=4:int --abnormal-seedlings=0:int"
        " --dormant-seeds=0:int --dead-seeds=0:int --method=germination@TEST_METHODS"
        " --purpose=monitoring@TEST_PURPOSES",
    ),
    ("list", "list viability tests", "--lot-id:int ...page"),
    ("due", "lots due for retest (exit 1 if any)", "--tested-only+~tested-only"),
    ("trend", "germination trend for one lot", "lot_id:int"),
    (
        "declining",
        "lots falling fast (exit 1 if any)",
        "--max-slope=-0.5:float --minimum-tests=2:int",
    ),
    ("forecast", "retests due per coming month", "--months=12:int"),
    ("summary", "seed-weighted germination by group", "--group-by=method@VIABILITY_GROUPINGS"),
    ("compare", "are two tests significantly different?", "first_test_id:int second_test_id:int"),
    (
        "sample-size",
        "seeds needed for a target margin",
        "--margin-percent!:float --expected-percent=90.0:float",
    ),
)


def _due(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    due = viability_stats.lots_due_for_retest(store, include_untested=not args.tested_only)
    return cli.flagged([item.as_dict() for item in due])


def _trend(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return viability_analysis.lot_trend(store, args.lot_id).as_dict(), 0


def _compare(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    first = viability.get_test(store, args.first_test_id)
    second = viability.get_test(store, args.second_test_id)
    return viability_analysis.compare_tests(first, second), 0


def _sample_size(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    payload = {
        "margin_percent": args.margin_percent,
        "expected_percent": args.expected_percent,
        "seeds_needed": viability_analysis.seeds_needed(args.margin_percent, args.expected_percent),
    }
    return payload, 0


_VIABILITY_HANDLERS: dict[str, cli.Handler] = {
    "record": cli.record(
        viability.record_test,
        "lot_id test_date seeds_tested normal_seedlings replicates abnormal_seedlings"
        " dormant_seeds dead_seeds method purpose analyst notes",
    ),
    "list": cli.listing(viability.list_tests, "lot_id limit offset"),
    "due": _due,
    "trend": _trend,
    "declining": cli.flagged_answer(viability_analysis.declining_lots, "max_slope minimum_tests"),
    "forecast": cli.answer(viability_stats.retest_forecast, "months"),
    "summary": cli.answer(viability_analysis.grouped_summary, by="group_by"),
    "compare": _compare,
    "sample-size": _sample_size,
}

GROUP = cli.Group("viability", "viability testing", _VIABILITY_COMMANDS, _VIABILITY_HANDLERS)
