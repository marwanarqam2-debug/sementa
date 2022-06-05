"""CLI handlers for data quality: duplicates, completeness, orphans.

Exit-code contract follows the report handlers: 0 when a check finds
nothing, 1 when it flags candidates or incomplete/stale records, so
``quality dashboard`` can gate a cron job or a pre-export checklist.
"""

from __future__ import annotations

import argparse

from sementa import data_quality
from sementa.cli_support import (
    Handler,
    HandlerResult,
    Subparsers,
    add_group,
    cmd,
    dispatch,
    flagged,
)
from sementa.store import Store

_COMMANDS = (
    cmd(
        "duplicates",
        "duplicate accession/taxon candidates (exit 1 if any)",
        "--kind=all@accession|taxon|all --similarity=0.85:float ...limit",
    ),
    cmd(
        "completeness",
        "passport completeness below a percent (exit 1 if any)",
        "--by=accession@accession|taxon|family --below=100.0:float ...limit",
    ),
    cmd("orphans", "unused registry rows, empty chambers (exit 1 if any)"),
    cmd(
        "stale",
        "accessions without recent lot/test activity (exit 1 if any)",
        "--older-than-days=1095:int ...limit",
    ),
    cmd(
        "dashboard",
        "all quality checks with severity (exit 1 if any issue)",
        "--older-than-days=1095:int --similarity=0.85:float",
    ),
)


def add_quality_commands(subparsers: Subparsers) -> None:
    add_group(
        subparsers, "quality", "data-quality and duplicate checks", "quality_command", _COMMANDS
    )


def _duplicates(store: Store, args: argparse.Namespace) -> HandlerResult:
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
        return flagged(accessions)
    if args.kind == "taxon":
        return flagged(taxa)
    payload = {"accession_candidates": accessions, "taxon_candidates": taxa}
    return flagged(payload, when=bool(accessions or taxa))


def _completeness(store: Store, args: argparse.Namespace) -> HandlerResult:
    if args.by == "accession":
        rows = data_quality.accession_completeness(store, below=args.below, limit=args.limit)
    else:
        rows = data_quality.collection_completeness(
            store, group_by=args.by, below=args.below, limit=args.limit
        )
    return flagged(rows)


def _orphans(store: Store, args: argparse.Namespace) -> HandlerResult:
    orphans = data_quality.orphan_entities(store)
    return flagged(orphans, when=any(orphans.values()))


def _dashboard(store: Store, args: argparse.Namespace) -> HandlerResult:
    dashboard = data_quality.quality_dashboard(
        store, older_than_days=args.older_than_days, similarity=args.similarity
    )
    return flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, Handler] = {
    "duplicates": _duplicates,
    "completeness": _completeness,
    "orphans": _orphans,
    "stale": lambda s, a: flagged(
        data_quality.stale_accessions(s, older_than_days=a.older_than_days, limit=a.limit)
    ),
    "dashboard": _dashboard,
}


def handle_quality(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.quality_command, _HANDLERS, store, args)
