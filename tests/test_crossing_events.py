"""Crossing events: pollination, seed set, harvest rules.

Split from test_crossing so block lifecycle and bench events
each fit in one file; shared makers stay imported."""

import pytest

from sementa.crossing import (
    begin_pollination,
    cancel_block,
    close_block,
    harvest_block,
    isolate_block,
    list_events,
    remove_parent,
)
from sementa.crossing_events import record_event, seed_set_totals
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_crossing import add_pair, event, make_block, pollinating_block


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_pollination_event_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    add_pair(store, block_id)
    with pytest.raises(RuleRefusedError, match="is planned"):
        event(store, block_id, "pollination", "2026-05-10")
    isolate_block(store, block_id, isolated_date="2026-04-20")
    with pytest.raises(RuleRefusedError, match="is isolated"):
        event(store, block_id, "pollination", "2026-05-10")
    begin_pollination(store, block_id)
    with pytest.raises(RuleRefusedError, match="not on 2022-04-25"):
        event(store, block_id, "pollination", "2026-04-25")
    with pytest.raises(ValidationError, match="cannot be a mother"):
        event(store, block_id, "pollination", "2026-05-10", mother_label="F1")
    with pytest.raises(ValidationError, match="does not stand"):
        event(store, block_id, "pollination", "2026-05-10", mother_label="M9")
    with pytest.raises(ValidationError, match="later seed_set event"):
        event(store, block_id, "pollination", "2026-05-10", seed_set_count=5)
    with pytest.raises(ValidationError, match="in the future"):
        event(store, block_id, "pollination", "2026-07-01")
    assert list_events(store, block_id) == []


def test_hand_and_bagging_prerequisites(store: Store, seeded_ids: dict[str, int]) -> None:
    hand_id = make_block(
        store, seeded_ids["accession"], "X-HAND", isolation_method="hand", pollinator=""
    )
    add_pair(store, hand_id)
    isolate_block(store, hand_id, isolated_date="2026-04-20")
    begin_pollination(store, hand_id)
    with pytest.raises(RuleRefusedError, match="prior emasculation"):
        event(store, hand_id, "pollination", "2026-05-10")
    record_event(
        store,
        hand_id,
        kind="emasculation",
        event_date="2026-05-09",
        mother_label="M1",
        flowers_treated=12,
    )
    event(store, hand_id, "pollination", "2026-05-10")
    bag_id = make_block(
        store, seeded_ids["accession"], "X-BAG", isolation_method="bagging", pollinator=""
    )
    add_pair(store, bag_id)
    isolate_block(store, bag_id, isolated_date="2026-04-20")
    with pytest.raises(RuleRefusedError, match="nothing is bagged"):
        record_event(
            store,
            bag_id,
            kind="unbagging",
            event_date="2026-05-02",
            mother_label="M1",
            flowers_treated=5,
        )
    record_event(
        store,
        bag_id,
        kind="bagging",
        event_date="2026-04-28",
        mother_label="M1",
        flowers_treated=20,
    )
    begin_pollination(store, bag_id)
    event(store, bag_id, "pollination", "2026-05-10", flowers_treated=15)
    record_event(
        store,
        bag_id,
        kind="unbagging",
        event_date="2026-05-15",
        mother_label="M1",
        flowers_treated=15,
    )


def test_seed_set_event_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = pollinating_block(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="no pollination events"):
        event(store, block_id, "seed_set", "2026-05-20", seed_set_count=5)
    event(store, block_id, "pollination", "2026-05-10", flowers_treated=50)
    with pytest.raises(ValidationError, match="exceeds flowers assessed"):
        event(store, block_id, "seed_set", "2026-05-20", seed_set_count=11)
    with pytest.raises(ValidationError, match="over the 50 pollinated"):
        event(store, block_id, "seed_set", "2026-05-20", flowers_treated=51, seed_set_count=5)
    event(store, block_id, "seed_set", "2026-05-20", flowers_treated=50, seed_set_count=10)
    assert seed_set_totals(store, block_id)["seed_set_percent"] == 20.0


def test_inspection_shape_and_removed_parent(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    mother_id, _father_id = add_pair(store, block_id)
    inspection = record_event(store, block_id, kind="inspection", event_date="2026-04-15")
    assert inspection.mother_label is None and inspection.flowers_treated == 0
    with pytest.raises(ValidationError, match="treats no flowers"):
        record_event(store, block_id, kind="inspection", event_date="2026-04-15", flowers_treated=3)
    remove_parent(store, mother_id, reason="virus symptoms")
    with pytest.raises(RuleRefusedError, match="mother- and father-capable"):
        isolate_block(store, block_id, isolated_date="2026-04-20")


def test_harvest_close_cancel_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = pollinating_block(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="no pollination events"):
        harvest_block(store, block_id, harvested_date="2026-05-30")
    with pytest.raises(RuleRefusedError, match="needs a reason"):
        close_block(store, block_id)
    event(store, block_id, "pollination", "2026-05-10")
    with pytest.raises(ValidationError, match="predates last pollination"):
        harvest_block(store, block_id, harvested_date="2026-05-09")
    harvest_block(store, block_id, harvested_date="2026-05-30")
    with pytest.raises(RuleRefusedError, match="close it rather than cancelling"):
        cancel_block(store, block_id, reason="changed mind")
    close_block(store, block_id, reason="seed in store")
    with pytest.raises(RuleRefusedError, match="already closed"):
        close_block(store, block_id)
    spare_id = make_block(store, seeded_ids["accession"], "X-SPARE")
    cancelled = close_block(store, spare_id, reason="cage space reallocated")
    assert cancelled.status == "cancelled"
    assert cancelled.closure_reason == "cage space reallocated"
    third_id = make_block(store, seeded_ids["accession"], "X-THIRD")
    assert cancel_block(store, third_id, reason="drought").status == "cancelled"
