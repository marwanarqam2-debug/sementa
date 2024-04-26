"""Seed orchard blocks: lifecycle, planting positions, harvest banking."""

import datetime

import pytest

from conftest import (
    make_accession,
    make_taxon,
)
from sementa import orchard, orchard_reports
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_block(store: Store, code: str = "ORC-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        name="North seed orchard",
        site="Hill station",
        planting_year=2020,
        row_count=2,
        trees_per_row=3,
        spacing_m=4.0,
        isolation_distance_m=300.0,
        manager="A. Manager",
    )
    return orchard.create_block(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def add_accession(store: Store, number: str) -> int:
    taxon_id = make_taxon(
        store, genus="Quercus", species="robur", family="Fagaceae", storage_behaviour="recalcitrant"
    )
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")


def plant(
    store: Store, block_id: int, accession_id: int, row: int, spot: int, **overrides: object
) -> int:
    fields: dict[str, object] = dict(
        accession_id=accession_id, row_number=row, position=spot, planted_date="2020-03-01"
    )
    return orchard.plant_tree(store, block_id, **{**fields, **overrides}).id  # type: ignore[arg-type]


def bearing_block(
    store: Store, accession_id: int, code: str = "ORC-1", trees: int = 4, **overrides: object
) -> int:
    block_id = make_block(store, code, **overrides)
    for index in range(trees):
        plant(store, block_id, accession_id, index // 3 + 1, index % 3 + 1)
    orchard.transition_block(store, block_id, "planted")
    orchard.transition_block(store, block_id, "bearing", first_bearing_year=2023)
    return block_id


def banked_harvest(
    store: Store, block_id: int, season: int, kg: float, seeds: int, germination: float = 92.0
) -> int:
    crop = orchard.record_harvest(
        store,
        block_id,
        season_year=season,
        harvest_date=f"{season}-10-15",
        quantity_kg=kg,
        seeds_collected=seeds,
    )
    orchard.transition_harvest(store, crop.id, "tested", germination_percent=germination)
    orchard.transition_harvest(store, crop.id, "banked", destination_lot_code=f"LOT-{season}")
    return crop.id


def test_create_block_defaults_capacity_and_listing(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    block_id = make_block(store, focus_accession_id=seeded_ids["accession"])
    block = orchard.get_block(store, block_id)
    assert block.status == "planned" and block.capacity == 6 and block.standing
    assert block.row_spacing_m == 4.0 and block.purpose == "seed_production"
    assert block.first_bearing_year is None
    make_block(store, "ORC-2", purpose="field_genebank", site="River station")
    assert [row.code for row in orchard.list_blocks(store, purpose="field_genebank")] == ["ORC-2"]
    assert [row.code for row in orchard.list_blocks(store, site="Hill station")] == ["ORC-1"]
    assert [row.code for row in orchard.list_blocks(store, status="planned")] == ["ORC-1", "ORC-2"]
    with pytest.raises(ConflictError, match="already exists"):
        make_block(store)
    with pytest.raises(ValidationError, match="purpose must be one of"):
        make_block(store, "ORC-3", purpose="car_park")
    with pytest.raises(ValidationError, match="row_count must be at least 1"):
        make_block(store, "ORC-3", row_count=0)
    with pytest.raises(ValidationError, match="spacing_m must be between"):
        make_block(store, "ORC-3", spacing_m=0.1)
    with pytest.raises(NotFoundError):
        make_block(store, "ORC-3", focus_accession_id=9999)
    with pytest.raises(NotFoundError):
        orchard.get_block(store, 9999)


def test_focus_accession_must_not_be_deaccessioned(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    set_accession_status(store, seeded_ids["accession"], "deaccessioned", reason="duplicated")
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        make_block(store, focus_accession_id=seeded_ids["accession"])


def test_block_lifecycle_refusals_and_first_bearing(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    block_id = make_block(store)
    with pytest.raises(RuleRefusedError, match="cannot move from planned to bearing"):
        orchard.transition_block(store, block_id, "bearing")
    with pytest.raises(RuleRefusedError, match="no standing trees"):
        orchard.transition_block(store, block_id, "planted")
    tree_id = plant(store, block_id, seeded_ids["accession"], 1, 1, health_status="dead")
    with pytest.raises(RuleRefusedError, match="before its planting year"):
        orchard.transition_block(store, block_id, "planted", today=datetime.date(2019, 6, 1))
    orchard.transition_block(store, block_id, "planted")
    with pytest.raises(RuleRefusedError, match="no productive trees"):
        orchard.transition_block(store, block_id, "bearing", first_bearing_year=2023)
    orchard.update_tree_health(store, tree_id, health_status="stressed")
    with pytest.raises(ValidationError, match="first_bearing_year must be at least 2020"):
        orchard.transition_block(store, block_id, "bearing", first_bearing_year=2019)
    with pytest.raises(ValidationError, match="first_bearing_year must be at most 2022"):
        orchard.transition_block(store, block_id, "bearing", first_bearing_year=2027)
    bearing = orchard.transition_block(store, block_id, "bearing", first_bearing_year=2023)
    assert bearing.status == "bearing" and bearing.first_bearing_year == 2023
    with pytest.raises(RuleRefusedError, match="cannot move from bearing to planted"):
        orchard.transition_block(store, block_id, "planted")
    with pytest.raises(ValidationError, match="status must be one of"):
        orchard.transition_block(store, block_id, "flowering")


def test_retire_and_remove_block_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    empty = make_block(store, "ORC-EMPTY")
    with pytest.raises(ValidationError, match="reason must not be blank"):
        orchard.transition_block(store, empty, "removed")
    removed = orchard.transition_block(store, empty, "removed", reason="site sold")
    assert removed.status == "removed" and removed.status_reason == "site sold"
    with pytest.raises(RuleRefusedError, match="cannot move from removed"):
        orchard.transition_block(store, empty, "planted")

    block_id = bearing_block(store, seeded_ids["accession"])
    crop = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-10-15", quantity_kg=12.0
    )
    with pytest.raises(RuleRefusedError, match="neither banked nor rejected"):
        orchard.transition_block(store, block_id, "retired", reason="yield collapsed")
    orchard.transition_harvest(store, crop.id, "rejected", reason="mould through the sacks")
    with pytest.raises(RuleRefusedError, match="still has standing trees"):
        orchard.transition_block(store, block_id, "removed", reason="grub up")
    retired = orchard.transition_block(store, block_id, "retired", reason="yield collapsed")
    assert retired.status == "retired" and retired.first_bearing_year == 2023
    with pytest.raises(RuleRefusedError, match="nothing is planted into it"):
        plant(store, block_id, seeded_ids["accession"], 2, 3)
    with pytest.raises(RuleRefusedError, match="only a bearing block is harvested"):
        orchard.record_harvest(
            store, block_id, season_year=2026, harvest_date="2026-05-01", quantity_kg=1.0
        )
    for tree in orchard.list_trees(store, block_id):
        orchard.remove_tree(store, tree.id, reason="grubbing up")
    gone = orchard.transition_block(store, block_id, "removed", reason="ground released")
    assert gone.status == "removed" and gone.status_reason == "ground released"


def test_planting_positions_capacity_and_replacement(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    accession_id = seeded_ids["accession"]
    block_id = make_block(store, row_count=1, trees_per_row=2)
    first = plant(store, block_id, accession_id, 1, 1, clone_code="CL-7", rootstock="MM106")
    tree = orchard.get_tree(store, first)
    assert tree.clone_code == "CL-7" and tree.rootstock == "MM106" and tree.productive
    with pytest.raises(ConflictError, match="already holds tree"):
        plant(store, block_id, accession_id, 1, 1)
    with pytest.raises(ValidationError, match="row_number must be at most 1"):
        plant(store, block_id, accession_id, 2, 1)
    with pytest.raises(ValidationError, match="position must be at most 2"):
        plant(store, block_id, accession_id, 1, 3)
    with pytest.raises(ValidationError, match="predates block ORC-1 planting year"):
        plant(store, block_id, accession_id, 1, 2, planted_date="2019-03-01")
    plant(store, block_id, accession_id, 1, 2)
    summary = orchard_reports.block_summary(store, block_id)
    assert summary["capacity"] == 2 and summary["vacant_positions"] == 0
    assert summary["occupancy_percent"] == 100.0
    with pytest.raises(ValidationError, match="reason must not be blank"):
        orchard.remove_tree(store, first, reason=" ")
    with pytest.raises(ValidationError, match="predates planted_date"):
        orchard.remove_tree(store, first, reason="windthrow", removed_date="2019-01-01")
    removed = orchard.remove_tree(store, first, reason="windthrow", removed_date="2026-05-01")
    assert removed.removed_date == datetime.date(2026, 5, 1) and not removed.standing
    with pytest.raises(ConflictError, match="already removed"):
        orchard.remove_tree(store, first, reason="again")
    with pytest.raises(RuleRefusedError, match="health record is closed"):
        orchard.update_tree_health(store, first, health_status="healthy")
    replacement = plant(store, block_id, accession_id, 1, 1, planted_date="2026-05-20")
    assert replacement != first
    assert len(orchard.list_trees(store, block_id)) == 3  # history row retained
    assert orchard.stand_counts(store, block_id) == (2, 2)


def test_planting_refuses_non_active_accession(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store)
    set_accession_status(store, seeded_ids["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="only active material"):
        plant(store, block_id, seeded_ids["accession"], 1, 1)
    with pytest.raises(NotFoundError):
        plant(store, block_id, 9999, 1, 1)


def test_tree_health_updates(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store)
    tree_id = plant(store, block_id, seeded_ids["accession"], 1, 1)
    with pytest.raises(ConflictError, match="already healthy"):
        orchard.update_tree_health(store, tree_id, health_status="healthy")
    with pytest.raises(ValidationError, match="health_status must be one of"):
        orchard.update_tree_health(store, tree_id, health_status="wilting")
    diseased = orchard.update_tree_health(store, tree_id, health_status="diseased")
    assert diseased.health_status == "diseased" and diseased.productive
    dead = orchard.update_tree_health(store, tree_id, health_status="dead")
    assert dead.standing and not dead.productive
    assert orchard.stand_counts(store, block_id) == (1, 0)


def test_harvest_recording_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"])
    with pytest.raises(ValidationError, match="does not fit harvest_date"):
        orchard.record_harvest(
            store, block_id, season_year=2024, harvest_date="2026-01-10", quantity_kg=5.0
        )
    january = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2026-01-10", quantity_kg=5.0
    )
    assert january.season_year == 2025 and january.status == "recorded"
    with pytest.raises(ValidationError, match="predates block ORC-1 first bearing year 2023"):
        orchard.record_harvest(
            store, block_id, season_year=2022, harvest_date="2022-10-01", quantity_kg=5.0
        )
    with pytest.raises(ValidationError, match="quantity_kg must be between"):
        orchard.record_harvest(
            store, block_id, season_year=2025, harvest_date="2025-10-01", quantity_kg=0.0
        )
    with pytest.raises(ValidationError, match="in the future"):
        orchard.record_harvest(
            store, block_id, season_year=2026, harvest_date="2026-12-01", quantity_kg=5.0
        )
    second_pick = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-11-01", quantity_kg=3.0
    )
    assert second_pick.id != january.id
    assert len(orchard.list_harvests(store, block_id)) == 2


def test_harvest_test_bank_reject_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"])
    crop = orchard.record_harvest(
        store,
        block_id,
        season_year=2025,
        harvest_date="2025-10-15",
        quantity_kg=20.0,
        seeds_collected=4000,
    )
    with pytest.raises(RuleRefusedError, match="cannot move from recorded to banked"):
        orchard.transition_harvest(store, crop.id, "banked", destination_lot_code="LOT-1")
    with pytest.raises(ValidationError, match="germination_percent is required"):
        orchard.transition_harvest(store, crop.id, "tested")
    tested = orchard.transition_harvest(store, crop.id, "tested", germination_percent=84.9)
    assert tested.germination_percent == 84.9
    with pytest.raises(RuleRefusedError, match="banking needs at least 85"):
        orchard.transition_harvest(store, crop.id, "banked", destination_lot_code="LOT-1")
    rejected = orchard.transition_harvest(store, crop.id, "rejected", reason="below floor")
    assert rejected.rejection_reason == "below floor"
    with pytest.raises(RuleRefusedError, match="cannot move from rejected"):
        orchard.transition_harvest(store, crop.id, "tested", germination_percent=99.0)

    exact = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-11-01", quantity_kg=8.0
    )
    orchard.transition_harvest(store, exact.id, "tested", germination_percent=85.0)
    with pytest.raises(RuleRefusedError, match="names no destination lot"):
        orchard.transition_harvest(store, exact.id, "banked")
    with pytest.raises(ValidationError, match="destination_lot_code must be uppercase"):
        orchard.transition_harvest(store, exact.id, "banked", destination_lot_code="lot 1")
    banked = orchard.transition_harvest(store, exact.id, "banked", destination_lot_code="LOT-9")
    assert banked.status == "banked" and banked.destination_lot_code == "LOT-9"
