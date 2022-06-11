"""CLI handlers for data quality: duplicates, completeness, orphans.

Exit-code contract follows the report handlers: 0 when a check finds
nothing, 1 when it flags candidates or incomplete/stale records, so
``quality dashboard`` can gate a cron job or a pre-export checklist.
"""

import argparse

from sementa import cli_support as cli
from sementa import data_quality
from sementa.store import Store

_COMMANDS = (
    (
        "duplicates",
        "duplicate accession/taxon candidates (exit 1 if any)",
        "--kind=all@accession|taxon|all --similarity=0.85:float ...limit",
    ),
    (
        "completeness",
        "passport completeness below a percent (exit 1 if any)",
        "--by=accession@accession|taxon|family --below=100.0:float ...limit",
    ),
    ("orphans", "unused registry rows, empty chambers (exit 1 if any)"),
    (
        "stale",
        "accessions without recent lot/test activity (exit 1 if any)",
        "--older-than-days=1095:int ...limit",
    ),
    (
        "dashboard",
        "all quality checks with severity (exit 1 if any issue)",
        "--older-than-days=1095:int --similarity=0.85:float",
    ),
)


def _duplicates(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    accessions = (
        data_quality.duplicate_accession_candidates(
            store, similarity=args.similarity, limit=args.limit
        )
        if args.kind in ("accession", "all")
        else []
    )
    taxa = (
        data_quality.duplicate_taxon_candidates(store, similarity=args.similarity, limit=args.limit)
        if args.kind in ("taxon", "all")
        else []
    )
    if args.kind == "accession":
        return cli.flagged(accessions)
    if args.kind == "taxon":
        return cli.flagged(taxa)
    payload = {"accession_candidates": accessions, "taxon_candidates": taxa}
    return cli.flagged(payload, when=bool(accessions or taxa))


def _completeness(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    if args.by == "accession":
        rows = data_quality.accession_completeness(store, below=args.below, limit=args.limit)
    else:
        rows = data_quality.collection_completeness(
            store, group_by=args.by, below=args.below, limit=args.limit
        )
    return cli.flagged(rows)


def _orphans(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    orphans = data_quality.orphan_entities(store)
    return cli.flagged(orphans, when=any(orphans.values()))


def _dashboard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = data_quality.quality_dashboard(
        store, older_than_days=args.older_than_days, similarity=args.similarity
    )
    return cli.flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, cli.Handler] = {
    "duplicates": _duplicates,
    "completeness": _completeness,
    "orphans": _orphans,
    "stale": cli.flagged_answer(data_quality.stale_accessions, "older_than_days limit"),
    "dashboard": _dashboard,
}


GROUP = cli.Group("quality", "data-quality and duplicate checks", _COMMANDS, _HANDLERS)
