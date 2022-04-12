"""CLI handlers for collecting missions and their itinerary depth.

Extracted from cli_registry.py, which keeps taxa, donors, accessions,
and chambers; the mission parser and handler move here unchanged
(add/list/show/transition, same flags, same dest) and gain the site,
participant, readiness, conflict, and yield subcommands. Handlers
parse, call, and format only; every rule lives in missions.py and
mission_sites.py. Readiness and conflicts follow the house negative-
answer convention: exit 1 when the answer is "not ready" / "yes,
double-booked", like monitoring alerts and expiring permits.
"""

from __future__ import annotations

import argparse

from sementa import declarations, mission_planning, mission_sites, missions
from sementa.cli_support import HandlerResult, listing_payload, page_arguments, record_result
from sementa.store import Store


def add_mission_commands(
    subparsers: argparse._SubParsersAction[argparse.ArgumentParser],
) -> None:
    mission = subparsers.add_parser("mission", help="manage collecting missions")
    mission_sub = mission.add_subparsers(dest="mission_command", required=True)
    mission_add = mission_sub.add_parser("add", help="plan a collecting mission")
    mission_add.add_argument("--code", required=True)
    mission_add.add_argument("--title", required=True)
    mission_add.add_argument("--lead-collector", required=True)
    mission_add.add_argument("--start-date", required=True)
    mission_add.add_argument("--end-date", required=True)
    mission_add.add_argument("--region", default="")
    mission_add.add_argument("--country", default="")
    mission_add.add_argument("--permit-reference", default="")
    missions_parser = mission_sub.add_parser("list", help="list missions")
    missions_parser.add_argument("--status", choices=declarations.MISSION_STATUSES)
    page_arguments(missions_parser)
    mission_show = mission_sub.add_parser("show", help="show a mission with its accession count")
    mission_show.add_argument("mission_id", type=int)
    transition = mission_sub.add_parser("transition", help="move a mission's status")
    transition.add_argument("mission_id", type=int)
    transition.add_argument("status", choices=declarations.MISSION_STATUSES)

    site_add = mission_sub.add_parser("site-add", help="plan a collecting site on a mission")
    site_add.add_argument("mission_id", type=int)
    site_add.add_argument("--code", required=True)
    site_add.add_argument("--name", required=True)
    site_add.add_argument("--planned-date")
    site_add.add_argument("--latitude", type=float)
    site_add.add_argument("--longitude", type=float)
    site_add.add_argument("--habitat", default="")
    site_add.add_argument("--target-taxon-id", type=int)
    site_add.add_argument("--notes", default="")
    sites = mission_sub.add_parser("sites", help="list a mission's sites in itinerary order")
    sites.add_argument("mission_id", type=int)
    site_visit = mission_sub.add_parser("site-visit", help="record a site visit and its yield")
    site_visit.add_argument("site_id", type=int)
    site_visit.add_argument("--visited-date", required=True)
    site_visit.add_argument("--collections-made", type=int, default=0)
    site_visit.add_argument("--notes", default="")
    site_skip = mission_sub.add_parser("site-skip", help="skip a planned site, with reason")
    site_skip.add_argument("site_id", type=int)
    site_skip.add_argument("--reason", required=True)

    participant_add = mission_sub.add_parser(
        "participant-add", help="add a person to a mission's roster"
    )
    participant_add.add_argument("mission_id", type=int)
    participant_add.add_argument("--name", required=True)
    participant_add.add_argument(
        "--role", required=True, choices=declarations.MISSION_PARTICIPANT_ROLES
    )
    participant_add.add_argument("--organisation", default="")
    participant_add.add_argument("--contact-email", default="")
    participants = mission_sub.add_parser("participants", help="list a mission's roster")
    participants.add_argument("mission_id", type=int)
    participant_remove = mission_sub.add_parser(
        "participant-remove", help="remove a person from a planned mission's roster"
    )
    participant_remove.add_argument("participant_id", type=int)

    readiness = mission_sub.add_parser(
        "readiness", help="check permit, sites, and roster (exit 1 if not ready)"
    )
    readiness.add_argument("mission_id", type=int)
    conflicts = mission_sub.add_parser(
        "conflicts", help="overlapping missions claiming the team (exit 1 if any)"
    )
    conflicts.add_argument("mission_id", type=int)
    site_yield = mission_sub.add_parser(
        "site-yield", help="collections made per site against accessions registered"
    )
    site_yield.add_argument("mission_id", type=int)


def handle_mission(store: Store, args: argparse.Namespace) -> HandlerResult:
    command = args.mission_command
    if command == "add":
        mission = missions.create_mission(
            store,
            code=args.code,
            title=args.title,
            lead_collector=args.lead_collector,
            start_date=args.start_date,
            end_date=args.end_date,
            region=args.region,
            country=args.country,
            permit_reference=args.permit_reference,
        )
        return record_result(mission)
    if command == "show":
        mission = missions.get_mission(store, args.mission_id)
        payload = mission.as_dict()
        payload["accession_count"] = missions.mission_accession_count(store, mission.id)
        return payload, 0
    if command == "list":
        missions_rows = missions.list_missions(
            store, status=args.status, limit=args.limit, offset=args.offset
        )
        return listing_payload(missions_rows)
    if command == "transition":
        return record_result(missions.transition_mission(store, args.mission_id, args.status))
    if command == "site-add":
        return record_result(
            mission_sites.add_site(
                store,
                args.mission_id,
                code=args.code,
                name=args.name,
                planned_date=args.planned_date,
                latitude=args.latitude,
                longitude=args.longitude,
                habitat=args.habitat,
                target_taxon_id=args.target_taxon_id,
                notes=args.notes,
            )
        )
    if command == "sites":
        return listing_payload(mission_sites.list_sites(store, args.mission_id))
    if command == "site-visit":
        return record_result(
            mission_sites.visit_site(
                store,
                args.site_id,
                visited_date=args.visited_date,
                collections_made=args.collections_made,
                notes=args.notes,
            )
        )
    if command == "site-skip":
        return record_result(mission_sites.skip_site(store, args.site_id, reason=args.reason))
    if command == "participant-add":
        return record_result(
            mission_sites.add_participant(
                store,
                args.mission_id,
                name=args.name,
                role=args.role,
                organisation=args.organisation,
                contact_email=args.contact_email,
            )
        )
    if command == "participants":
        return listing_payload(mission_sites.list_participants(store, args.mission_id))
    if command == "participant-remove":
        mission_sites.remove_participant(store, args.participant_id)
        return {"removed_participant_id": args.participant_id}, 0
    if command == "readiness":
        readiness = mission_planning.mission_readiness(store, args.mission_id)
        return readiness, 0 if readiness["ready"] else 1
    if command == "conflicts":
        conflicts = mission_planning.itinerary_conflicts(store, args.mission_id)
        return conflicts, 1 if conflicts else 0
    return mission_planning.site_yield_summary(store, args.mission_id), 0
