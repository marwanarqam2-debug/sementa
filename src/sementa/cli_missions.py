"""CLI handlers for collecting missions and their itinerary depth.

Handlers parse, call, and format only; every rule lives in
missions.py and mission_sites.py. Readiness and conflicts follow
the house negative-answer convention: exit 1 when the answer is
"not ready" / "yes, double-booked", like monitoring alerts.
"""

from __future__ import annotations

import argparse

from sementa import mission_planning, mission_sites, missions
from sementa.cli_support import (
    Handler,
    HandlerResult,
    Subparsers,
    add_group,
    cmd,
    dispatch,
    flagged,
    listing_payload,
    pick,
    record_result,
)
from sementa.store import Store

_COMMANDS = (
    cmd(
        "add",
        "plan a collecting mission",
        "--code! --title! --lead-collector! --start-date! --end-date!"
        " --region= --country= --permit-reference=",
    ),
    cmd("list", "list missions", "--status@MISSION_STATUSES ...page"),
    cmd("show", "show a mission with its accession count", "mission_id:int"),
    cmd("transition", "move a mission's status", "mission_id:int status@MISSION_STATUSES"),
    cmd(
        "site-add",
        "plan a collecting site on a mission",
        "mission_id:int --code! --name! --planned-date --latitude:float --longitude:float"
        " --habitat= --target-taxon-id:int ...notes",
    ),
    cmd("sites", "list a mission's sites in itinerary order", "mission_id:int"),
    cmd(
        "site-visit",
        "record a site visit and its yield",
        "site_id:int --visited-date! --collections-made=0:int ...notes",
    ),
    cmd("site-skip", "skip a planned site, with reason", "site_id:int --reason!"),
    cmd(
        "participant-add",
        "add a person to a mission's roster",
        "mission_id:int --name! --role!@MISSION_PARTICIPANT_ROLES --organisation= --contact-email=",
    ),
    cmd("participants", "list a mission's roster", "mission_id:int"),
    cmd(
        "participant-remove",
        "remove a person from a planned mission's roster",
        "participant_id:int",
    ),
    cmd("readiness", "check permit, sites, and roster (exit 1 if not ready)", "mission_id:int"),
    cmd("conflicts", "overlapping missions claiming the team (exit 1 if any)", "mission_id:int"),
    cmd("site-yield", "collections made per site against accessions registered", "mission_id:int"),
)


def add_mission_commands(subparsers: Subparsers) -> None:
    add_group(subparsers, "mission", "manage collecting missions", "mission_command", _COMMANDS)


def _show(store: Store, args: argparse.Namespace) -> HandlerResult:
    mission = missions.get_mission(store, args.mission_id)
    payload = mission.as_dict()
    payload["accession_count"] = missions.mission_accession_count(store, mission.id)
    return payload, 0


def _remove_participant(store: Store, args: argparse.Namespace) -> HandlerResult:
    mission_sites.remove_participant(store, args.participant_id)
    return {"removed_participant_id": args.participant_id}, 0


def _readiness(store: Store, args: argparse.Namespace) -> HandlerResult:
    readiness = mission_planning.mission_readiness(store, args.mission_id)
    return flagged(readiness, when=not readiness["ready"])


_HANDLERS: dict[str, Handler] = {
    "add": lambda s, a: record_result(
        missions.create_mission(
            s,
            **pick(
                a, "code title lead_collector start_date end_date region country permit_reference"
            ),
        )
    ),
    "show": _show,
    "list": lambda s, a: listing_payload(
        missions.list_missions(s, **pick(a, "status limit offset"))
    ),
    "transition": lambda s, a: record_result(
        missions.transition_mission(s, a.mission_id, a.status)
    ),
    "site-add": lambda s, a: record_result(
        mission_sites.add_site(
            s,
            a.mission_id,
            **pick(a, "code name planned_date latitude longitude habitat target_taxon_id notes"),
        )
    ),
    "sites": lambda s, a: listing_payload(mission_sites.list_sites(s, a.mission_id)),
    "site-visit": lambda s, a: record_result(
        mission_sites.visit_site(s, a.site_id, **pick(a, "visited_date collections_made notes"))
    ),
    "site-skip": lambda s, a: record_result(mission_sites.skip_site(s, a.site_id, reason=a.reason)),
    "participant-add": lambda s, a: record_result(
        mission_sites.add_participant(
            s, a.mission_id, **pick(a, "name role organisation contact_email")
        )
    ),
    "participants": lambda s, a: listing_payload(mission_sites.list_participants(s, a.mission_id)),
    "participant-remove": _remove_participant,
    "readiness": _readiness,
    "conflicts": lambda s, a: flagged(mission_planning.itinerary_conflicts(s, a.mission_id)),
    "site-yield": lambda s, a: (mission_planning.site_yield_summary(s, a.mission_id), 0),
}


def handle_mission(store: Store, args: argparse.Namespace) -> HandlerResult:
    return dispatch(args.mission_command, _HANDLERS, store, args)
