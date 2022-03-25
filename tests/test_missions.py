import datetime

import pytest

from conftest import merged
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.missions import (
    create_mission,
    get_mission_by_code,
    list_missions,
    mission_accession_count,
    transition_mission,
)
from sementa.store import Store


def make_mission(store: Store, **overrides: str) -> int:
    fields = {
        "code": "MSN-2026-01",
        "title": "Highland cereals survey",
        "lead_collector": "A. Collector",
        "start_date": "2026-03-01",
        "end_date": "2026-03-21",
        "country": "ET",
        "permit_reference": "PERMIT-9",
    }
    return create_mission(store, **merged(fields, overrides)).id


def test_create_mission_duration_and_lookup(store: Store) -> None:
    mission_id = make_mission(store)
    mission = get_mission_by_code(store, "MSN-2026-01")
    assert mission.id == mission_id
    assert mission.duration_days == 21
    assert mission.status == "planned"
    assert mission.as_dict()["start_date"] == "2026-03-01"
    assert mission_accession_count(store, mission_id) == 0


def test_mission_date_window_and_duplicate_code(store: Store) -> None:
    make_mission(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_mission(store)
    with pytest.raises(ValidationError, match="before start_date"):
        make_mission(store, code="MSN-2", start_date="2026-04-10", end_date="2026-04-01")


def test_mission_state_machine(store: Store) -> None:
    mission_id = make_mission(store)
    with pytest.raises(RuleRefusedError, match="cannot move from planned to completed"):
        transition_mission(store, mission_id, "completed")
    active = transition_mission(store, mission_id, "active")
    assert active.status == "active"
    done = transition_mission(store, mission_id, "completed", today=datetime.date(2026, 3, 22))
    assert done.status == "completed"
    with pytest.raises(RuleRefusedError, match="cannot move from completed"):
        transition_mission(store, mission_id, "cancelled")
    assert [m.code for m in list_missions(store, status="completed")] == ["MSN-2026-01"]


def test_mission_cannot_start_without_permit(store: Store) -> None:
    mission_id = make_mission(store, permit_reference="")
    with pytest.raises(RuleRefusedError, match="no permit reference"):
        transition_mission(store, mission_id, "active")
    cancelled = transition_mission(store, mission_id, "cancelled")
    assert cancelled.status == "cancelled"
