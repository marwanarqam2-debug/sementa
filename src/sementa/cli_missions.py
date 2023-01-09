"""CLI handlers for collecting missions and their itinerary depth.

Handlers parse, call, and format only; every rule lives in
missions.py and mission_sites.py. Readiness and conflicts follow
the house negative-answer convention: exit 1 when the answer is
"not ready" / "yes, double-booked", like monitoring alerts.
"""

import argparse

from sementa import cli_support as cli
from sementa import mission_planning, mission_sites, missions
from sementa.store import Store

_MISSION_COMMANDS = (
    (
        "add",
        "plan a collecting mission",
        "--code! --title! --lead-collector! --start-date! --end-date! --region= --country="
        " --permit-reference=",
    ),
    ("list", "list missions", "--status@MISSION_STATUSES ...page"),
    ("show", "show a mission with its accession count", "mission_id:int"),
    ("transition", "move a mission's status", "mission_id:int status@MISSION_STATUSES"),
    (
        "site-add",
        "plan a collecting site on a mission",
        "mission_id:int --code! --name! --planned-date --latitude:float --longitude:float"
        " --habitat= --target-taxon-id:int ...notes",
    ),
    ("sites", "list a mission's sites in itinerary order", "mission_id:int"),
    (
        "site-visit",
        "record a site visit and its yield",
        "site_id:int --visited-date! --collections-made=0:int ...notes",
    ),
    ("site-skip", "skip a planned site, with reason", "site_id:int --reason!"),
    (
        "participant-add",
        "add a person to a mission's roster",
        "mission_id:int --name! --role!@MISSION_PARTICIPANT_ROLES --organisation= --contact-email=",
    ),
    ("participants", "list a mission's roster", "mission_id:int"),
    ("participant-remove", "remove a person from a planned mission's roster", "participant_id:int"),
    ("readiness", "check permit, sites, and roster (exit 1 if not ready)", "mission_id:int"),
    ("conflicts", "overlapping missions claiming the team (exit 1 if any)", "mission_id:int"),
    ("site-yield", "collections made per site against accessions registered", "mission_id:int"),
)


def _show(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    mission = missions.get_mission(store, args.mission_id)
    payload = mission.as_dict()
    payload["accession_count"] = missions.mission_accession_count(store, mission.id)
    return payload, 0


def _remove_participant(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    mission_sites.remove_participant(store, args.participant_id)
    return {"removed_participant_id": args.participant_id}, 0


def _readiness(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    readiness = mission_planning.mission_readiness(store, args.mission_id)
    return cli.flagged(readiness, when=not readiness["ready"])


_MISSION_HANDLERS: dict[str, cli.Handler] = {
    "add": cli.record(
        missions.create_mission,
        "code title lead_collector start_date end_date region country permit_reference",
    ),
    "show": _show,
    "list": cli.listing(missions.list_missions, "status limit offset"),
    "transition": cli.record(missions.transition_mission, by="mission_id", pos="status"),
    "site-add": cli.record(
        mission_sites.add_site,
        "code name planned_date latitude longitude habitat target_taxon_id notes",
        by="mission_id",
    ),
    "sites": cli.listing(mission_sites.list_sites, by="mission_id"),
    "site-visit": cli.record(
        mission_sites.visit_site, "visited_date collections_made notes", by="site_id"
    ),
    "site-skip": cli.record(mission_sites.skip_site, "reason", by="site_id"),
    "participant-add": cli.record(
        mission_sites.add_participant, "name role organisation contact_email", by="mission_id"
    ),
    "participants": cli.listing(mission_sites.list_participants, by="mission_id"),
    "participant-remove": _remove_participant,
    "readiness": _readiness,
    "conflicts": cli.flagged_answer(mission_planning.itinerary_conflicts, by="mission_id"),
    "site-yield": cli.answer(mission_planning.site_yield_summary, by="mission_id"),
}


GROUP = cli.Group("mission", "manage collecting missions", _MISSION_COMMANDS, _MISSION_HANDLERS)
