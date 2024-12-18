"""Seed orchard blocks: lifecycle, planting positions, harvest banking."""

from conftest import (
    make_accession,
    make_taxon,
)
from sementa import orchard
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
