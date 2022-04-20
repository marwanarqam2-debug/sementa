import datetime
import pathlib

import pytest

from conftest import TODAY, make_taxon, merged
from sementa.cli import main
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.mission_planning import (
    itinerary_conflicts,
    mission_readiness,
    site_yield_summary,
)
from sementa.mission_sites import (
    add_participant,
    add_site,
    list_participants,
    list_sites,
    remove_participant,
    skip_site,
    visit_site,
)
from sementa.missions import create_mission, transition_mission
from sementa.permits import create_permit
from sementa.store import Store
from test_missions import make_mission

DURING = datetime.date(2026, 3, 10)


def make_site(store: Store, mission_id: int, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": "S1",
        "name": "North ridge",
        "planned_date": "2026-03-05",
        "latitude": 9.03,
        "longitude": 38.74,
        "habitat": "montane grassland",
    }
    return add_site(store, mission_id, **merged(fields, overrides)).id  # type: ignore[arg-type]


def make_roster(store: Store, mission_id: int) -> None:
    add_participant(store, mission_id, name="A. Collector", role="lead")
    add_participant(
        store,
        mission_id,
        name="B. Driver",
        role="driver",
        organisation="Field unit",
        contact_email="driver@example.org",
    )


def ready_mission(store: Store, **overrides: str) -> int:
    mission_id = make_mission(store, **overrides)
    make_site(store, mission_id)
    make_roster(store, mission_id)
    return mission_id


def audit_actions(store: Store, mission_id: int) -> list[str]:
    rows = store.fetch_all(
        "SELECT action FROM audit_log WHERE entity = 'mission' AND entity_id = ? ORDER BY id",
        (mission_id,),
    )
    return [str(row["action"]) for row in rows]


def test_add_and_list_sites_in_itinerary_order(store: Store) -> None:
    mission_id = make_mission(store)
    make_site(store, mission_id, code="S2", planned_date="2026-03-09")
    first = make_site(store, mission_id)
    undated = make_site(store, mission_id, code="S3", planned_date=None)
    sites = list_sites(store, mission_id)
    # Undated sites sort first so the gap is visible, then by date.
    assert [site.code for site in sites] == ["S3", "S1", "S2"]
    assert sites[1].id == first and sites[0].id == undated
    assert sites[1].status == "planned" and sites[1].collections_made == 0
    assert sites[1].as_dict()["planned_date"] == "2026-03-05"
    with pytest.raises(NotFoundError):
        list_sites(store, 999)


def test_site_code_unique_per_mission_not_globally(store: Store) -> None:
    mission_id = make_mission(store)
    other_id = make_mission(store, code="MSN-2026-02")
    make_site(store, mission_id)
    make_site(store, other_id)  # same code S1, different mission: fine
    with pytest.raises(ConflictError, match="already exists on mission"):
        make_site(store, mission_id, name="Duplicate")


def test_site_validation_window_coordinates_and_taxon(store: Store) -> None:
    mission_id = make_mission(store)
    with pytest.raises(ValidationError, match="outside mission .* window"):
        make_site(store, mission_id, planned_date="2026-04-01")
    with pytest.raises(ValidationError, match="given together"):
        make_site(store, mission_id, longitude=None)
    with pytest.raises(ValidationError, match="latitude"):
        make_site(store, mission_id, latitude=91.0)
    with pytest.raises(NotFoundError, match="taxon not found"):
        make_site(store, mission_id, target_taxon_id=999)
    taxon_id = make_taxon(store)
    site_id = make_site(store, mission_id, target_taxon_id=taxon_id)
    assert list_sites(store, mission_id)[0].target_taxon_id == taxon_id
    assert site_id > 0


def test_sites_frozen_once_mission_terminal(store: Store) -> None:
    mission_id = make_mission(store)
    transition_mission(store, mission_id, "cancelled")
    with pytest.raises(RuleRefusedError, match="cancelled; sites are frozen"):
        make_site(store, mission_id)


def test_visit_site_rules_and_yield_recording(store: Store) -> None:
    mission_id = ready_mission(store)
    site_id = list_sites(store, mission_id)[0].id
    with pytest.raises(RuleRefusedError, match="only while it is active"):
        visit_site(store, site_id, visited_date="2026-03-05", today=DURING)
    transition_mission(store, mission_id, "active", today=DURING)
    with pytest.raises(ValidationError, match="in the future"):
        visit_site(store, site_id, visited_date="2026-03-20", today=DURING)
    with pytest.raises(ValidationError, match="outside mission .* window"):
        visit_site(store, site_id, visited_date="2026-02-20", today=DURING)
    with pytest.raises(ValidationError, match="collections_made must be at least 0"):
        visit_site(store, site_id, visited_date="2026-03-05", collections_made=-1, today=DURING)
    visited = visit_site(
        store,
        site_id,
        visited_date="2026-03-05",
        collections_made=14,
        notes="good stand",
        today=DURING,
    )
    assert visited.status == "visited" and visited.collections_made == 14
    assert visited.visited_date == datetime.date(2026, 3, 5)
    with pytest.raises(RuleRefusedError, match="already visited"):
        visit_site(store, site_id, visited_date="2026-03-06", today=DURING)
    with pytest.raises(RuleRefusedError, match="already visited"):
        skip_site(store, site_id, reason="too late")


def test_visit_after_completion_transcribes_field_notebook(store: Store) -> None:
    mission_id = ready_mission(store)
    site_id = list_sites(store, mission_id)[0].id
    transition_mission(store, mission_id, "active", today=DURING)
    transition_mission(store, mission_id, "completed", today=datetime.date(2026, 3, 22))
    visited = visit_site(store, site_id, visited_date="2026-03-05", collections_made=3, today=TODAY)
    assert visited.status == "visited"


def test_skip_site_needs_reason_and_is_terminal(store: Store) -> None:
    mission_id = make_mission(store)
    site_id = make_site(store, mission_id)
    with pytest.raises(ValidationError, match="reason must not be blank"):
        skip_site(store, site_id, reason="  ")
    skipped = skip_site(store, site_id, reason="road washed out")
    assert skipped.status == "skipped" and skipped.skip_reason == "road washed out"
    assert skipped.collections_made == 0 and skipped.visited_date is None
    transition_mission(store, mission_id, "active", today=DURING)
    with pytest.raises(RuleRefusedError, match="already skipped"):
        visit_site(store, site_id, visited_date="2026-03-05", today=DURING)


def test_participant_roster_rules(store: Store) -> None:
    mission_id = make_mission(store)
    make_roster(store, mission_id)
    assert [person.name for person in list_participants(store, mission_id)] == [
        "A. Collector",
        "B. Driver",
    ]
    with pytest.raises(ConflictError, match="already on mission"):
        add_participant(store, mission_id, name="a. collector", role="collector")
    with pytest.raises(ConflictError, match="already has a lead"):
        add_participant(store, mission_id, name="C. Other", role="lead")
    with pytest.raises(ValidationError, match="role must be one of"):
        add_participant(store, mission_id, name="C. Other", role="cook")
    with pytest.raises(ValidationError, match="not an email address"):
        add_participant(store, mission_id, name="C. Other", role="collector", contact_email="nope")


def test_remove_participant_only_while_planned(store: Store) -> None:
    mission_id = make_mission(store)
    make_roster(store, mission_id)
    driver = list_participants(store, mission_id)[1]
    remove_participant(store, driver.id)
    assert [person.role for person in list_participants(store, mission_id)] == ["lead"]
    transition_mission(store, mission_id, "active", today=DURING)
    lead = list_participants(store, mission_id)[0]
    with pytest.raises(RuleRefusedError, match="only while it is planned"):
        remove_participant(store, lead.id)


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
    add_participant(store, mission_id, name="Someone Else", role="lead")
    report = mission_readiness(store, mission_id, today=DURING)
    assert report["ready"] is False  # permit and lead mismatch remain
    remove_participant(store, list_participants(store, mission_id)[0].id)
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
    add_participant(store, mission_id, name="a.  collector", role="lead")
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
    skip_site(store, list_sites(store, mission_id)[0].id, reason="inaccessible")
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
    add_participant(store, overlapping, name="B. Driver", role="driver")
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
    sites = {site.code: site.id for site in list_sites(store, mission_id)}
    visit_site(store, sites["S1"], visited_date="2026-03-05", collections_made=14, today=DURING)
    visit_site(store, sites["S2"], visited_date="2026-03-09", collections_made=6, today=DURING)
    skip_site(store, sites["S3"], reason="snow")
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
    site_id = list_sites(store, mission_id)[0].id
    visit_site(store, site_id, visited_date="2026-03-05", collections_made=2, today=DURING)
    assert audit_actions(store, mission_id) == [
        "mission.create",
        "mission.site_add",
        "mission.participant_add",
        "mission.participant_add",
        "mission.transition",
        "mission.site_visit",
    ]


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    return str(tmp_path / "collection.db")


def run(db: str, *args: str) -> int:
    return main(["--db", db, "--actor", "curator", *args])


def test_mission_itinerary_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    # A window safely in the past: the CLI has no injectable clock,
    # and site-visit refuses future dates.
    assert (
        run(
            db,
            "mission",
            "add",
            "--code",
            "MSN-CLI",
            "--title",
            "Survey",
            "--lead-collector",
            "A. Collector",
            "--start-date",
            "2020-03-01",
            "--end-date",
            "2020-03-21",
            "--permit-reference",
            "P-1",
        )
        == 0
    )
    assert run(db, "mission", "readiness", "1") == 1  # no sites or roster yet
    assert (
        run(
            db,
            "mission",
            "site-add",
            "1",
            "--code",
            "S1",
            "--name",
            "North ridge",
            "--planned-date",
            "2020-03-05",
            "--latitude",
            "9.03",
            "--longitude",
            "38.74",
        )
        == 0
    )
    assert (
        run(db, "mission", "participant-add", "1", "--name", "A. Collector", "--role", "lead") == 0
    )
    assert run(db, "mission", "readiness", "1") == 0
    assert run(db, "mission", "conflicts", "1") == 0
    assert run(db, "mission", "transition", "1", "active") == 0
    assert (
        run(
            db,
            "mission",
            "site-visit",
            "1",
            "--visited-date",
            "2020-03-05",
            "--collections-made",
            "14",
        )
        == 0
    )
    assert run(db, "mission", "sites", "1") == 0
    assert "visited" in capsys.readouterr().out
    assert run(db, "mission", "participants", "1") == 0
    assert run(db, "mission", "site-yield", "1") == 0
    assert "total_collections" in capsys.readouterr().out
    assert run(db, "mission", "site-skip", "1", "--reason", "done") == 1
