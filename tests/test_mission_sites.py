import datetime
import pathlib

import pytest

from conftest import make_mission, make_taxon, maker
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.mission_sites import (
    add_participant,
    add_site,
    list_participants,
    list_sites,
    remove_participant,
    skip_site,
    visit_site,
)
from sementa.missions import transition_mission
from sementa.store import Store

DURING = datetime.date(2026, 3, 10)


make_site = maker(
    add_site,
    "mission_id",
    positional=1,
    code="S1",
    name="North ridge",
    planned_date="2026-03-05",
    latitude=9.03,
    longitude=38.74,
    habitat="montane grassland",
)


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
    with pytest.raises(ValidationError, match=r"outside mission .* window"):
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
    with pytest.raises(ValidationError, match=r"outside mission .* window"):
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
    visited = visit_site(store, site_id, visited_date="2026-03-05", collections_made=3)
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


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    return str(tmp_path / "collection.db")
