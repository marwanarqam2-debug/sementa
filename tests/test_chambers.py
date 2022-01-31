import pytest

from sementa.chambers import (
    chamber_occupancy,
    create_chamber,
    get_chamber_by_code,
    list_chambers,
    set_chamber_status,
)
from sementa.errors import ConflictError, ValidationError
from sementa.store import Store


def make_base(store: Store) -> int:
    return create_chamber(
        store,
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=1000,
    ).id


def test_create_and_occupancy(store: Store) -> None:
    chamber_id = make_base(store)
    chamber = get_chamber_by_code(store, "BASE-1")
    assert chamber.temperature_c == -18.0
    assert chamber_occupancy(store, chamber_id) == (0, 1000)
    assert [c.code for c in list_chambers(store, status="operational")] == ["BASE-1"]


def test_condition_envelope_catches_unit_errors(store: Store) -> None:
    with pytest.raises(ValidationError, match="temperature_c"):
        create_chamber(
            store,
            code="BASE-2",
            name="Warm base",
            chamber_type="base",
            temperature_c=18.0,
            relative_humidity=15.0,
            capacity_lots=10,
        )
    with pytest.raises(ValidationError, match="relative_humidity"):
        create_chamber(
            store,
            code="DRY-1",
            name="Wet dryer",
            chamber_type="drying",
            temperature_c=20.0,
            relative_humidity=80.0,
            capacity_lots=10,
        )
    assert list_chambers(store) == []


def test_duplicate_code_and_status_rules(store: Store) -> None:
    chamber_id = make_base(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_base(store)
    maintenance = set_chamber_status(store, chamber_id, "maintenance")
    assert maintenance.status == "maintenance"
    with pytest.raises(ConflictError, match="already maintenance"):
        set_chamber_status(store, chamber_id, "maintenance")
    # Empty chamber may be decommissioned.
    gone = set_chamber_status(store, chamber_id, "decommissioned")
    assert gone.status == "decommissioned"
