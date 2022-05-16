"""CLI handlers for data quality: duplicates, completeness, orphans.

Exit-code contract follows the report handlers: 0 when a check finds
nothing, 1 when it flags candidates or incomplete/stale records, so
``quality dashboard`` can gate a cron job or a pre-export checklist.
"""

from __future__ import annotations

import argparse

from sementa import data_quality
from sementa.cli_support import HandlerResult
from sementa.store import Store


def add_quality_commands(subparsers: argparse._SubParsersAction[argparse.ArgumentParser]) -> None:
    quality = subparsers.add_parser("quality", help="data-quality and duplicate checks")
    quality_sub = quality.add_subparsers(dest="quality_command", required=True)

    duplicates = quality_sub.add_parser(
        "duplicates", help="duplicate accession/taxon candidates (exit 1 if any)"
    )
    duplicates.add_argument("--kind", choices=("accession", "taxon", "all"), default="all")
    duplicates.add_argument("--similarity", type=float, default=0.85)
    duplicates.add_argument("--limit", type=int, default=500)

    completeness = quality_sub.add_parser(
        "completeness", help="passport completeness below a percent (exit 1 if any)"
    )
    completeness.add_argument("--by", choices=("accession", "taxon", "family"), default="accession")
    completeness.add_argument("--below", type=float, default=100.0)
    completeness.add_argument("--limit", type=int, default=500)

    quality_sub.add_parser("orphans", help="unused registry rows, empty chambers (exit 1 if any)")

    stale = quality_sub.add_parser(
        "stale", help="accessions without recent lot/test activity (exit 1 if any)"
    )
    stale.add_argument("--older-than-days", type=int, default=1095)
    stale.add_argument("--limit", type=int, default=500)

    dashboard = quality_sub.add_parser(
        "dashboard", help="all quality checks with severity (exit 1 if any issue)"
    )
    dashboard.add_argument("--older-than-days", type=int, default=1095)
    dashboard.add_argument("--similarity", type=float, default=0.85)


def handle_quality(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.quality_command == "duplicates":
        accessions = (
            data_quality.duplicate_accession_candidates(
                store, similarity=args.similarity, limit=args.limit
            )
            if args.kind in ("accession", "all")
            else []
        )
        taxa = (
            data_quality.duplicate_taxon_candidates(
                store, similarity=args.similarity, limit=args.limit
            )
            if args.kind in ("taxon", "all")
            else []
        )
        if args.kind == "accession":
            return accessions, 1 if accessions else 0
        if args.kind == "taxon":
            return taxa, 1 if taxa else 0
        payload = {"accession_candidates": accessions, "taxon_candidates": taxa}
        return payload, 1 if accessions or taxa else 0
    if args.quality_command == "completeness":
        if args.by == "accession":
            rows = data_quality.accession_completeness(store, below=args.below, limit=args.limit)
        else:
            rows = data_quality.collection_completeness(
                store, group_by=args.by, below=args.below, limit=args.limit
            )
        return rows, 1 if rows else 0
    if args.quality_command == "orphans":
        orphans = data_quality.orphan_entities(store)
        return orphans, 1 if any(orphans.values()) else 0
    if args.quality_command == "stale":
        rows = data_quality.stale_accessions(
            store, older_than_days=args.older_than_days, limit=args.limit
        )
        return rows, 1 if rows else 0
    dashboard = data_quality.quality_dashboard(
        store, older_than_days=args.older_than_days, similarity=args.similarity
    )
    return dashboard, 0 if dashboard["healthy"] else 1
