"""Collecting-mission depth: itinerary sites and the travelling team.

A mission (missions.py) is the expedition; this module is what the
expedition actually does. Sites are the planned stops -- each with a
code unique within its mission, an optional target taxon and planned
date inside the mission window, and a terminal outcome: visited
(with the date and how many collections were made) or skipped (with
the reason recorded). Participants are the roster, one row per
person, with exactly one lead whose name must match the mission's
lead_collector for the mission to count as ready.

Readiness is advisory, deliberately: missions already in the field
were activated on a permit reference alone, so transition_mission
keeps its existing gate and mission_readiness reports every blocker
instead of retroactively refusing transitions that existing records
(and tests) rely on. Tightening activation later is then a policy
change in one place, not a data migration.

This module imports missions.py, never the reverse, so there is no
import cycle; the collecting-permit lookup it shares with mission
activation lives in missions.valid_collecting_permit.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.missions import Mission, get_mission
from sementa.records import TimestampedRecord
from sementa.store import Store, make_child_lister, make_getter
from sementa.taxa import get_taxon


@dataclasses.dataclass(frozen=True)
class MissionSite(TimestampedRecord):
    mission_id: int
    code: str
    name: str
    latitude: float | None
    longitude: float | None
    habitat: str
    target_taxon_id: int | None
    planned_date: datetime.date | None
    status: str
    visited_date: datetime.date | None
    collections_made: int
    skip_reason: str
    notes: str


@dataclasses.dataclass(frozen=True)
class MissionParticipant(TimestampedRecord):
    mission_id: int
    name: str
    role: str
    organisation: str
    contact_email: str


def same_person(first: str, second: str) -> bool:
    """Name identity for roster purposes: case/space-insensitive."""
    return " ".join(first.split()).casefold() == " ".join(second.split()).casefold()


def _require_not_terminal(mission: Mission, what: str) -> None:
    if mission.status in ("completed", "cancelled"):
        raise RuleRefusedError(f"mission {mission.code} is {mission.status}; {what} are frozen")


def _require_within_window(mission: Mission, field: str, day: datetime.date) -> None:
    if not mission.start_date <= day <= mission.end_date:
        raise ValidationError(
            f"{field} {day} is outside mission {mission.code} window"
            f" {mission.start_date} to {mission.end_date}"
        )


def _site_and_mission(store: Store, site_id: int) -> tuple[MissionSite, Mission]:
    site = get_site(store, site_id)
    return site, get_mission(store, site.mission_id)


def _require_planned_site(site: MissionSite) -> None:
    if site.status != "planned":
        raise RuleRefusedError(f"site {site.code} is already {site.status}")


def add_site(
    store: Store,
    mission_id: int,
    *,
    code: str,
    name: str,
    planned_date: str | None = None,
    latitude: float | None = None,
    longitude: float | None = None,
    habitat: str = "",
    target_taxon_id: int | None = None,
    notes: str = "",
) -> MissionSite:
    """Plan one itinerary stop; the date, if set, sits in the window.

    Sites may be added while the mission is planned or active (field
    plans change), never once it is completed or cancelled. The code
    is unique within the mission, not globally: two expeditions may
    both have a site S1, so this cannot use create_coded_record.
    """
    clean_code = validation.require_code("code", code)
    planned = validation.optional_date("planned_date", planned_date)
    clean_latitude, clean_longitude = validation.require_coordinates(latitude, longitude)
    values = {
        "mission_id": mission_id,
        "code": clean_code,
        "name": validation.require_text("name", name, max_length=200),
        "latitude": clean_latitude,
        "longitude": clean_longitude,
        "habitat": validation.optional_text("habitat", habitat, max_length=200),
        "target_taxon_id": (
            validation.require_int("target_taxon_id", target_taxon_id, minimum=1)
            if target_taxon_id is not None
            else None
        ),
        "planned_date": planned.isoformat() if planned is not None else None,
        "status": "planned",
        "visited_date": None,
        "collections_made": 0,
        "skip_reason": "",
        "notes": validation.optional_text("notes", notes, max_length=500),
    }
    with store.transaction():
        mission = get_mission(store, mission_id)
        _require_not_terminal(mission, "sites")
        if planned is not None:
            _require_within_window(mission, "planned_date", planned)
        if target_taxon_id is not None:
            get_taxon(store, target_taxon_id)
        duplicate = store.fetch_one(
            "SELECT id FROM mission_sites WHERE mission_id = ? AND code = ?",
            (mission_id, clean_code),
        )
        if duplicate is not None:
            raise ConflictError(f"site {clean_code} already exists on mission {mission.code}")
        site_id = store.insert("mission_sites", values)
        store.audit(
            "mission.site_add", "mission", mission.id, f"site={clean_code} name={values['name']}"
        )
    return get_site(store, site_id)


get_site = make_getter("mission_sites", "mission site", MissionSite)


list_sites = make_child_lister(
    "mission_sites",
    MissionSite,
    "missions",
    "mission",
    "mission_id",
    # Itinerary order; undated sites sort first (SQLite NULLs first),
    # which surfaces the stops still needing a date.
    "planned_date, code, id",
)


def visit_site(
    store: Store,
    site_id: int,
    *,
    visited_date: str,
    collections_made: int = 0,
    notes: str = "",
    today: datetime.date | None = None,
) -> MissionSite:
    """Record that a planned site was visited and what it yielded.

    Only an active mission can be visiting sites today; a completed
    mission may still have its field notebook transcribed, so visits
    are accepted there too. The date must already have happened, lie
    inside the mission window, and collections_made is recorded here
    and nowhere else -- a planned or skipped site carries zero, which
    the schema also checks.
    """
    visited = validation.parse_past_date("visited_date", visited_date, today)
    collections = validation.require_int("collections_made", collections_made, minimum=0)
    field_notes = validation.optional_text("notes", notes, max_length=500)
    with store.transaction():
        site, mission = _site_and_mission(store, site_id)
        _require_planned_site(site)
        if mission.status not in ("active", "completed"):
            raise RuleRefusedError(
                f"mission {mission.code} is {mission.status}; sites are visited"
                " only while it is active or after it completes"
            )
        _require_within_window(mission, "visited_date", visited)
        merged_notes = "; ".join(part for part in (site.notes, field_notes) if part)
        store.execute(
            "UPDATE mission_sites SET status = 'visited', visited_date = ?,"
            " collections_made = ?, notes = ? WHERE id = ?",
            (visited.isoformat(), collections, merged_notes, site_id),
        )
        store.audit(
            "mission.site_visit",
            "mission",
            mission.id,
            f"site={site.code} visited={visited} collections={collections}",
        )
    return get_site(store, site_id)


def skip_site(store: Store, site_id: int, *, reason: str) -> MissionSite:
    """Drop a planned site, with the reason on the record.

    The reason has its own column rather than overloading notes:
    notes are field observations, skip_reason is the accountable
    decision, and the schema refuses a skipped site without one.
    """
    clean_reason = validation.require_reason(reason)
    with store.transaction():
        site, mission = _site_and_mission(store, site_id)
        _require_planned_site(site)
        _require_not_terminal(mission, "sites")
        store.execute(
            "UPDATE mission_sites SET status = 'skipped', skip_reason = ? WHERE id = ?",
            (clean_reason, site_id),
        )
        store.audit("mission.site_skip", "mission", mission.id, f"site={site.code} {clean_reason}")
    return get_site(store, site_id)


def add_participant(
    store: Store,
    mission_id: int,
    *,
    name: str,
    role: str,
    organisation: str = "",
    contact_email: str = "",
) -> MissionParticipant:
    """Add one person to the roster; names are unique per mission.

    Exactly one participant may hold the lead role (a partial unique
    index backs this up). Whether that lead is the mission's
    lead_collector is a readiness question, not an insert-time one:
    rosters are drafted before they are final.
    """
    clean_name = validation.require_text("name", name, max_length=120)
    clean_role = validation.require_choice("role", role, declarations.MISSION_PARTICIPANT_ROLES)
    values = {
        "mission_id": mission_id,
        "name": clean_name,
        "role": clean_role,
        "organisation": validation.optional_text("organisation", organisation, max_length=200),
        "contact_email": validation.optional_email("contact_email", contact_email),
    }
    with store.transaction():
        mission = get_mission(store, mission_id)
        _require_not_terminal(mission, "participants")
        roster = list_participants(store, mission_id)
        if any(same_person(person.name, clean_name) for person in roster):
            raise ConflictError(f"{clean_name} is already on mission {mission.code}")
        if clean_role == "lead" and any(person.role == "lead" for person in roster):
            raise ConflictError(f"mission {mission.code} already has a lead participant")
        participant_id = store.insert("mission_participants", values)
        store.audit(
            "mission.participant_add",
            "mission",
            mission.id,
            f"participant={clean_name} role={clean_role}",
        )
    return get_participant(store, participant_id)


get_participant = make_getter("mission_participants", "mission participant", MissionParticipant)


list_participants = make_child_lister(
    "mission_participants",
    MissionParticipant,
    "missions",
    "mission",
    "mission_id",
    "name, id",
)


def remove_participant(store: Store, participant_id: int) -> None:
    """Take a person off a still-planned mission's roster.

    Once the mission is active the roster is history -- who travelled
    is part of the collecting record -- so removal is refused and
    the audit trail keeps the addition either way.
    """
    with store.transaction():
        participant = get_participant(store, participant_id)
        mission = get_mission(store, participant.mission_id)
        if mission.status != "planned":
            raise RuleRefusedError(
                f"mission {mission.code} is {mission.status};"
                " participants change only while it is planned"
            )
        store.execute("DELETE FROM mission_participants WHERE id = ?", (participant_id,))
        store.audit(
            "mission.participant_remove",
            "mission",
            mission.id,
            f"participant={participant.name} role={participant.role}",
        )
