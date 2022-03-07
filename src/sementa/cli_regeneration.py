"""CLI handlers for regeneration grow-outs: parse, call, format."""

from __future__ import annotations

import argparse

from sementa import declarations, regeneration, reports
from sementa.cli_registry import HandlerResult, add_pagination_arguments, listing_payload
from sementa.store import Store


def add_regeneration_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    cycle = subparsers.add_parser("regeneration", help="regeneration grow-outs")
    sub = cycle.add_subparsers(dest="regeneration_command", required=True)
    plan = sub.add_parser("plan", help="plan a grow-out cycle")
    plan.add_argument("--code", required=True)
    plan.add_argument("--accession-id", required=True, type=int)
    plan.add_argument("--source-lot-id", required=True, type=int)
    plan.add_argument("--reason", required=True, choices=declarations.REGENERATION_REASONS)
    plan.add_argument("--site", required=True)
    plan.add_argument("--isolation-method", default="none", choices=declarations.ISOLATION_METHODS)
    plan.add_argument("--isolation-distance-m", type=float)
    plan.add_argument("--expected-harvest-date")
    listing = sub.add_parser("list", help="list grow-out cycles")
    listing.add_argument("--status", choices=declarations.REGENERATION_STATUSES)
    listing.add_argument("--accession-id", type=int)
    add_pagination_arguments(listing)
    show = sub.add_parser("show", help="show a cycle with its plots")
    show.add_argument("cycle_id", type=int)
    sow = sub.add_parser("sow", help="sow seed from the source lot")
    sow.add_argument("cycle_id", type=int)
    sow.add_argument("--seeds-sown", required=True, type=int)
    sow.add_argument("--sowing-date", required=True)
    establish = sub.add_parser("establish", help="record established plants")
    establish.add_argument("cycle_id", type=int)
    establish.add_argument("--plants-established", required=True, type=int)
    plot = sub.add_parser("add-plot", help="add a plot to a cycle")
    plot.add_argument("cycle_id", type=int)
    plot.add_argument("--plot-code", required=True)
    plot.add_argument("--row-count", required=True, type=int)
    plot.add_argument("--plants", type=int, default=0)
    harvest = sub.add_parser("harvest", help="harvest into a fresh lot")
    harvest.add_argument("cycle_id", type=int)
    harvest.add_argument("--harvested-seeds", required=True, type=int)
    harvest.add_argument("--new-lot-code", required=True)
    harvest.add_argument("--chamber-id", type=int)
    harvest.add_argument("--waiver-reason", default="")
    close = sub.add_parser("close", help="cancel a plan or fail a cycle")
    close.add_argument("cycle_id", type=int)
    close.add_argument("status", choices=("cancelled", "failed"))
    close.add_argument("--reason", required=True)
    due = sub.add_parser("due", help="accessions needing regeneration (exit 1 if any)")
    due.add_argument("--low-stock-threshold", type=int, default=1500)


def handle_regeneration(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.regeneration_command
    if command == "plan":
        cycle = regeneration.plan_cycle(
            store,
            code=args.code,
            accession_id=args.accession_id,
            source_lot_id=args.source_lot_id,
            reason=args.reason,
            site=args.site,
            isolation_method=args.isolation_method,
            isolation_distance_m=args.isolation_distance_m,
            expected_harvest_date=args.expected_harvest_date,
        )
        return cycle.as_dict(), 0
    if command == "list":
        rows = regeneration.list_cycles(
            store,
            status=args.status,
            accession_id=args.accession_id,
            limit=args.limit,
            offset=args.offset,
        )
        return listing_payload(rows)
    if command == "show":
        return regeneration.cycle_summary(store, args.cycle_id), 0
    if command == "sow":
        cycle = regeneration.sow_cycle(
            store, args.cycle_id, seeds_sown=args.seeds_sown, sowing_date=args.sowing_date
        )
        return cycle.as_dict(), 0
    if command == "establish":
        cycle = regeneration.record_establishment(
            store, args.cycle_id, plants_established=args.plants_established
        )
        return cycle.as_dict(), 0
    if command == "add-plot":
        plot = regeneration.add_plot(
            store,
            args.cycle_id,
            plot_code=args.plot_code,
            row_count=args.row_count,
            plants=args.plants,
        )
        return plot.as_dict(), 0
    if command == "harvest":
        cycle = regeneration.harvest_cycle(
            store,
            args.cycle_id,
            harvested_seeds=args.harvested_seeds,
            new_lot_code=args.new_lot_code,
            chamber_id=args.chamber_id,
            waiver_reason=args.waiver_reason,
        )
        return regeneration.cycle_summary(store, cycle.id), 0
    if command == "close":
        cycle = regeneration.close_cycle(store, args.cycle_id, args.status, reason=args.reason)
        return cycle.as_dict(), 0
    candidates = reports.regeneration_candidates(
        store, low_stock_threshold=args.low_stock_threshold
    )
    return candidates, 1 if candidates else 0
