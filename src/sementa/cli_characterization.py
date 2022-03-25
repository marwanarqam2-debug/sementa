"""CLI handlers for characterization: parse, call, format."""

from __future__ import annotations

import argparse

from sementa import characterization, declarations
from sementa.cli_registry import (
    HandlerResult,
    add_pagination_arguments,
    listing_payload,
    record_result,
)
from sementa.store import Store


def add_characterization_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    group = subparsers.add_parser("characterization", help="trait characterization")
    sub = group.add_subparsers(dest="characterization_command", required=True)
    define = sub.add_parser("define-trait", help="define a trait and its scale or range")
    define.add_argument("--code", required=True)
    define.add_argument("--name", required=True)
    define.add_argument(
        "--type", required=True, choices=declarations.TRAIT_TYPES, dest="trait_type"
    )
    define.add_argument("--unit", default="")
    define.add_argument("--minimum-value", type=float)
    define.add_argument("--maximum-value", type=float)
    define.add_argument("--scale-values", default="", help="comma-separated qualitative states")
    define.add_argument("--core", action="store_true", help="core trait for completeness checks")
    traits_parser = sub.add_parser("traits", help="list trait definitions")
    traits_parser.add_argument("--type", choices=declarations.TRAIT_TYPES, dest="trait_type")
    add_pagination_arguments(traits_parser)
    trait_show = sub.add_parser("trait", help="show one trait with its scale")
    trait_show.add_argument("trait_id", type=int)
    observe = sub.add_parser("observe", help="record an observation")
    observe.add_argument("--accession-id", required=True, type=int)
    observe.add_argument("--trait-id", required=True, type=int)
    observe.add_argument("--observed-date", required=True)
    observe.add_argument("--numeric-value", type=float)
    observe.add_argument("--text-value", default="")
    observe.add_argument("--sample-size", type=int, default=1)
    observe.add_argument("--observer", required=True)
    observe.add_argument("--method", default="")
    observe.add_argument("--cycle-id", type=int)
    observations = sub.add_parser("observations", help="list observations")
    observations.add_argument("--accession-id", type=int)
    observations.add_argument("--trait-id", type=int)
    add_pagination_arguments(observations)
    summary = sub.add_parser("summary", help="latest trait values for an accession")
    summary.add_argument("accession_id", type=int)
    stats = sub.add_parser("stats", help="trait distribution across the collection")
    stats.add_argument("trait_id", type=int)
    sub.add_parser("gaps", help="accessions missing core traits (exit 1 if any)")


def handle_characterization(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.characterization_command
    if command == "define-trait":
        scale = [part.strip() for part in args.scale_values.split(",") if part.strip()]
        trait = characterization.define_trait(
            store,
            code=args.code,
            name=args.name,
            trait_type=args.trait_type,
            unit=args.unit,
            minimum_value=args.minimum_value,
            maximum_value=args.maximum_value,
            scale_values=scale,
            is_core=args.core,
        )
        return characterization.trait_summary(store, trait.id), 0
    if command == "traits":
        traits = characterization.list_traits(
            store, trait_type=args.trait_type, limit=args.limit, offset=args.offset
        )
        return listing_payload(traits)
    if command == "trait":
        return characterization.trait_summary(store, args.trait_id), 0
    if command == "observe":
        observation = characterization.record_observation(
            store,
            accession_id=args.accession_id,
            trait_id=args.trait_id,
            observed_date=args.observed_date,
            numeric_value=args.numeric_value,
            text_value=args.text_value,
            sample_size=args.sample_size,
            observer=args.observer,
            method=args.method,
            cycle_id=args.cycle_id,
        )
        return record_result(observation)
    if command == "observations":
        observations = characterization.list_observations(
            store,
            accession_id=args.accession_id,
            trait_id=args.trait_id,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(observations)
    if command == "summary":
        return characterization.accession_characterization(store, args.accession_id), 0
    if command == "stats":
        return characterization.trait_statistics(store, args.trait_id), 0
    gaps = characterization.core_trait_gaps(store)
    return gaps, 1 if gaps else 0
