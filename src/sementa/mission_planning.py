"""Mission planning: readiness, double-booking, and site yield.

Sites and participants are recorded in :mod:`sementa.mission_sites`;
this module interprets that itinerary. Readiness is advisory --
missions already in the field were activated on a permit reference
alone, so activation keeps its existing gate and readiness reports
every blocker instead of retroactively refusing transitions.
"""

from __future__ import annotations

import datetime

from sementa import validation
from sementa.mission_sites import list_participants, list_sites, same_person
from sementa.missions import (
    Mission,
    get_mission,
    mission_accession_count,
    valid_collecting_permit,
)
from sementa.records import records_from_rows
from sementa.store import Store


def _people(store: Store, mission: Mission) -> dict[str, str]:
    """Everyone committed to a mission, keyed for name comparison.

    The lead_collector counts whether or not they are on the roster
    yet; participants add the rest of the team.
    """
    people = {" ".join(mission.lead_collector.split()).casefold(): mission.lead_collector}
    for person in list_participants(store, mission.id):
        people.setdefault(" ".join(person.name.split()).casefold(), person.name)
    return people


def itinerary_conflicts(store: Store, mission_id: int) -> list[dict[str, object]]:
    """Other live missions claiming the same people on overlapping dates.

    A person is double-booked if they lead or travel on two planned
    or active missions whose windows intersect. Terminal missions
    neither cause nor suffer conflicts: the overlap is history.
    """
    mission = get_mission(store, mission_id)
    if mission.status in ("completed", "cancelled"):
        return []
    rows = store.fetch_all(
        "SELECT * FROM missions WHERE id != ? AND status IN ('planned', 'active')"
        " AND start_date <= ? AND end_date >= ? ORDER BY start_date, code, id",
        (mission_id, mission.end_date.isoformat(), mission.start_date.isoformat()),
    )
    mine = _people(store, mission)
    conflicts: list[dict[str, object]] = []
    for other in records_from_rows(Mission, rows):
        shared = sorted(mine[key] for key in mine.keys() & _people(store, other).keys())
        if not shared:
            continue
        overlap_start = max(mission.start_date, other.start_date)
        overlap_end = min(mission.end_date, other.end_date)
        conflicts.append(
            {
                "mission_id": other.id,
                "code": other.code,
                "title": other.title,
                "status": other.status,
                "start_date": other.start_date.isoformat(),
                "end_date": other.end_date.isoformat(),
                "shared_people": ", ".join(shared),
                "overlap_days": (overlap_end - overlap_start).days + 1,
            }
        )
    return conflicts


def mission_readiness(
    store: Store, mission_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether a mission could responsibly start, check by check.

    Blockers stop a start; warnings (undated sites, a permit expiring
    mid-mission, a double-booked team member) deserve a look but do
    not. ``ready`` is simply "no blockers", so the CLI can exit 1 on
    a not-ready mission the way other negative answers do.
    """
    mission = get_mission(store, mission_id)
    effective_today = validation.resolve_today(today)
    sites = list_sites(store, mission_id)
    roster = list_participants(store, mission_id)
    checks: list[dict[str, object]] = []

    def check(name: str, result: str, detail: str) -> None:
        checks.append({"check": name, "result": result, "detail": detail})

    if mission.status in ("completed", "cancelled"):
        check("status", "blocker", f"mission is {mission.status}")
    else:
        check("status", "ok", f"mission is {mission.status}")

    if mission.permit_reference:
        check("permit", "ok", f"permit reference {mission.permit_reference} recorded")
    else:
        permit_day = max(effective_today, mission.start_date)
        permit = valid_collecting_permit(store, mission_id, permit_day)
        if permit is None:
            check(
                "permit",
                "blocker",
                "no permit reference or collecting permit valid on" f" {permit_day.isoformat()}",
            )
        elif permit[1] < mission.end_date:
            check(
                "permit",
                "warning",
                f"collecting permit {permit[0]} expires {permit[1].isoformat()}"
                f" before the mission ends {mission.end_date.isoformat()}",
            )
        else:
            check(
                "permit",
                "ok",
                f"collecting permit {permit[0]} valid to {permit[1].isoformat()}",
            )

    live_sites = [site for site in sites if site.status != "skipped"]
    if not sites:
        check("sites", "blocker", "no collecting sites planned")
    elif not live_sites:
        check("sites", "blocker", "every planned site has been skipped")
    else:
        check("sites", "ok", f"{len(live_sites)} site(s) to visit")
        undated = [site.code for site in live_sites if site.planned_date is None]
        if undated:
            check("site_dates", "warning", f"undated site(s): {', '.join(undated)}")
        unlocated = [site.code for site in live_sites if site.latitude is None]
        if unlocated:
            check("site_coordinates", "warning", f"no coordinates for: {', '.join(unlocated)}")

    leads = [person for person in roster if person.role == "lead"]
    if not roster:
        check("participants", "blocker", "no participants on the roster")
    elif not leads:
        check("lead", "blocker", "no participant holds the lead role")
    elif not same_person(leads[0].name, mission.lead_collector):
        check(
            "lead",
            "blocker",
            f"lead participant {leads[0].name} is not the lead_collector"
            f" {mission.lead_collector}",
        )
    else:
        check("lead", "ok", f"{leads[0].name} leads a team of {len(roster)}")
        if len(roster) == 1:
            check("participants", "warning", "the lead travels alone")

    conflicts = itinerary_conflicts(store, mission_id)
    if conflicts:
        codes = ", ".join(str(conflict["code"]) for conflict in conflicts)
        check("itinerary", "warning", f"team also committed to: {codes}")
    else:
        check("itinerary", "ok", "no overlapping mission claims the team")

    return {
        "mission_id": mission.id,
        "mission_code": mission.code,
        "status": mission.status,
        "ready": not any(entry["result"] == "blocker" for entry in checks),
        "checks": checks,
        "sites": {
            "planned": sum(1 for site in sites if site.status == "planned"),
            "visited": sum(1 for site in sites if site.status == "visited"),
            "skipped": sum(1 for site in sites if site.status == "skipped"),
        },
        "participants": len(roster),
    }


def site_yield_summary(store: Store, mission_id: int) -> dict[str, object]:
    """What the itinerary produced, against accessions registered.

    collections_made is the field count; accessions are what reached
    the register. A positive unregistered_collections is material
    still in bags, not yet in the collection -- the gap a curator
    chases after the team returns.
    """
    mission = get_mission(store, mission_id)
    sites = list_sites(store, mission_id)
    visited = [site for site in sites if site.status == "visited"]
    total_collections = sum(site.collections_made for site in visited)
    best = max(visited, key=lambda site: (site.collections_made, site.code), default=None)
    accession_count = mission_accession_count(store, mission_id)
    return {
        "mission_id": mission.id,
        "mission_code": mission.code,
        "status": mission.status,
        "sites_planned": sum(1 for site in sites if site.status == "planned"),
        "sites_visited": len(visited),
        "sites_skipped": sum(1 for site in sites if site.status == "skipped"),
        "total_collections": total_collections,
        "collections_per_visited_site": (
            round(total_collections / len(visited), 2) if visited else None
        ),
        "best_site_code": best.code if best is not None else None,
        "best_site_collections": best.collections_made if best is not None else 0,
        "target_taxa": len(
            {site.target_taxon_id for site in sites if site.target_taxon_id is not None}
        ),
        "accession_count": accession_count,
        "unregistered_collections": max(total_collections - accession_count, 0),
    }
