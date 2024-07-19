"""Mission readiness and itinerary: blockers, conflicts, yield, CLI.

Split from test_mission_sites so site/roster rules and planning
readings each fit in one file; shared makers stay imported.
"""

import pytest

from conftest import make_mission, run, run_line
from sementa import mission_sites
from sementa.mission_planning import itinerary_conflicts, mission_readiness, site_yield_summary
from sementa.missions import create_mission, transition_mission
from sementa.permits import create_permit
from sementa.store import Store
from test_mission_sites import DURING, audit_actions, make_roster, make_site, ready_mission


def test_readiness_blockers_then_ready(store: Store) -> None:
    mission_id = make_mission(store, permit_reference="")
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is False
    blockers = {
        str(entry["check"])  # type: ignore[union-attr]
        for entry in report["checks"]  # type: ignore[union-attr]
        if entry["result"] == "blocker"  # type: ignore[index]
    }
    assert blockers == {"permit", "sites", "participants"}
    make_site(store, mission_id)
    mission_sites.add_participant(store, mission_id, name="Someone Else", role="lead")
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is False  # permit and lead mismatch remain
    mission_sites.remove_participant(
        store, mission_sites.list_participants(store, mission_id)[0].id
    )
    make_roster(store, mission_id)
    create_permit(
        store,
        code="CP-1",
        permit_type="collecting",
        issuing_authority="Authority",
        country="ET",
        issued_date="2026-02-01",
        expiry_date="2026-12-31",
        mission_id=mission_id,
        today=DURING,
    )
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is True
    assert report["sites"] == {"planned": 1, "visited": 0, "skipped": 0}
    assert report["participants"] == 2


def test_readiness_warnings_do_not_block(store: Store) -> None:
    mission_id = make_mission(store, permit_reference="")
    make_site(store, mission_id, planned_date=None, latitude=None, longitude=None)
    mission_sites.add_participant(store, mission_id, name="a.  collector", role="lead")
    create_permit(
        store,
        code="CP-2",
        permit_type="collecting",
        issuing_authority="Authority",
        country="ET",
        issued_date="2026-02-01",
        expiry_date="2026-03-15",  # expires before the mission ends
        mission_id=mission_id,
        today=DURING,
    )
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is True
    warnings = {
        str(entry["check"])  # type: ignore[union-attr]
        for entry in report["checks"]  # type: ignore[union-attr]
        if entry["result"] == "warning"  # type: ignore[index]
    }
    assert warnings == {"permit", "site_dates", "site_coordinates", "participants"}


def test_readiness_all_sites_skipped_and_terminal_mission(store: Store) -> None:
    mission_id = ready_mission(store)
    mission_sites.skip_site(
        store, mission_sites.list_sites(store, mission_id)[0].id, reason="inaccessible"
    )
    assert mission_readiness(store, mission_id, today=DURING)["ready"] is False
    transition_mission(store, mission_id, "cancelled")
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is False and report["status"] == "cancelled"


def test_itinerary_conflicts_lead_and_shared_participant(store: Store) -> None:
    mission_id = ready_mission(store)
    overlapping = create_mission(
        store,
        code="MSN-2026-02",
        title="Overlap",
        lead_collector="D. Lead",
        start_date="2026-03-15",
        end_date="2026-04-01",
        permit_reference="P-2",
    ).id
    assert itinerary_conflicts(store, mission_id) == []
    mission_sites.add_participant(store, overlapping, name="B. Driver", role="driver")
    conflicts = itinerary_conflicts(store, mission_id)
    assert len(conflicts) == 1
    assert conflicts[0]["code"] == "MSN-2026-02"
    assert conflicts[0]["shared_people"] == "B. Driver"
    assert conflicts[0]["overlap_days"] == 7
    same_lead = make_mission(
        store, code="MSN-2026-03", start_date="2026-03-21", end_date="2026-03-25"
    )
    codes = [conflict["code"] for conflict in itinerary_conflicts(store, mission_id)]
    assert codes == ["MSN-2026-02", "MSN-2026-03"]
    transition_mission(store, same_lead, "cancelled")
    codes = [conflict["code"] for conflict in itinerary_conflicts(store, mission_id)]
    assert codes == ["MSN-2026-02"]
    transition_mission(store, mission_id, "cancelled")
    assert itinerary_conflicts(store, mission_id) == []


def test_site_yield_summary(store: Store) -> None:
    mission_id = ready_mission(store)
    make_site(store, mission_id, code="S2", planned_date="2026-03-09")
    make_site(store, mission_id, code="S3", planned_date="2026-03-12")
    transition_mission(store, mission_id, "active", today=DURING)
    sites = {site.code: site.id for site in mission_sites.list_sites(store, mission_id)}
    mission_sites.visit_site(
        store, sites["S1"], visited_date="2026-03-05", collections_made=14, today=DURING
    )
    mission_sites.visit_site(
        store, sites["S2"], visited_date="2026-03-09", collections_made=6, today=DURING
    )
    mission_sites.skip_site(store, sites["S3"], reason="snow")
    summary = site_yield_summary(store, mission_id)
    assert summary["sites_visited"] == 2 and summary["sites_skipped"] == 1
    assert summary["total_collections"] == 20
    assert summary["collections_per_visited_site"] == 10.0
    assert summary["best_site_code"] == "S1" and summary["best_site_collections"] == 14
    assert summary["accession_count"] == 0
    assert summary["unregistered_collections"] == 20


def test_mission_audit_trail_covers_itinerary(store: Store) -> None:
    mission_id = ready_mission(store)
    transition_mission(store, mission_id, "active", today=DURING)
    site_id = mission_sites.list_sites(store, mission_id)[0].id
    mission_sites.visit_site(
        store, site_id, visited_date="2026-03-05", collections_made=2, today=DURING
    )
    assert audit_actions(store, mission_id) == [
        "mission.create",
        "mission.site_add",
        "mission.participant_add",
        "mission.participant_add",
        "mission.transition",
        "mission.site_visit",
    ]


def test_mission_itinerary_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    # A window safely in the past: the CLI has no injectable clock,
    # and site-visit refuses future dates.
    assert (
        run_line(
            db,
            "mission"
            " add --code MSN-CLI --title Survey --lead-collector 'A. Collector' --start-date"
            " 2020-03-01 --end-date 2020-03-21 --permit-reference P-1",
        )
        == 0
    )
    assert run(db, "mission", "readiness", "1") == 1  # no sites or roster yet
    assert (
        run_line(
            db,
            "mission"
            " site-add 1 --code S1 --name 'North ridge' --planned-date"
            " 2020-03-05 --latitude 9.03 --longitude 38.74",
        )
        == 0
    )
    assert (
        run(db, "mission", "participant-add", "1", "--name", "A. Collector", "--role", "lead") == 0
    )
    assert run(db, "mission", "readiness", "1") == 0
    assert run(db, "mission", "conflicts", "1") == 0
    assert run(db, "mission", "transition", "1", "active") == 0
    assert run_line(db, "mission site-visit 1 --visited-date 2020-03-05 --collections-made 14") == 0
    assert run(db, "mission", "sites", "1") == 0
    assert "visited" in capsys.readouterr().out
    assert run(db, "mission", "participants", "1") == 0
    assert run(db, "mission", "site-yield", "1") == 0
    assert "total_collections" in capsys.readouterr().out
    assert run(db, "mission", "site-skip", "1", "--reason", "done") == 1
