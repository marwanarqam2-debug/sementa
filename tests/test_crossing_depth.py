"""Crossing depth: briefing, guidance, quality, previews, CLI."""

from sementa.crossing import (
    harvest_block,
)
from sementa.crossing_depth import (
    block_briefing,
)
from sementa.store import Store
from test_crossing import add_pair, event, make_block, pollinating_block


def finished_block(store: Store, accession_id: int, code: str = "X-1") -> int:
    block_id = pollinating_block(store, accession_id, code)
    event(store, block_id, "pollination", "2026-05-10", flowers_treated=100)
    event(store, block_id, "seed_set", "2026-05-25", flowers_treated=80, seed_set_count=60)
    harvest_block(store, block_id, harvested_date="2026-05-30")
    return block_id


def test_briefing_states_the_numbers(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = finished_block(store, seeded_ids["accession"])
    briefing = block_briefing(store, block_id)
    assert "X-1" in briefing and "harvested" in briefing
    assert "40 plants standing" in briefing
    assert "floor of 30" in briefing
    assert "Seed set 75.0%" in briefing
    assert "60 of 80 assessed" in briefing
    thin_id = make_block(store, seeded_ids["accession"], "X-THIN")
    add_pair(store, thin_id, plants=5)
    thin = block_briefing(store, thin_id)
    assert "ATTENTION" in thin and "parent_shortfall" in thin
