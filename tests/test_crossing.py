"""Controlled crossing: isolation states, flowering, seed set."""

import datetime

import pytest

from conftest import (
    make_accession,
    make_taxon,
    merged,
    run_json_line,
    run_line,
    run_ok_line,
    seed_cli_accession,
)
from sementa.accessions import set_accession_status
from sementa.crossing import (
    add_parent,
    begin_pollination,
    cancel_block,
    close_block,
    create_block,
    flowering_overlap_days,
    get_block,
    harvest_block,
    isolate_block,
    list_blocks,
    list_events,
    list_parents,
    remove_parent,
    set_flowering,
)
from sementa.crossing_events import record_event, seed_set_totals
from sementa.crossing_reports import (
    attention_list,
    block_summary,
    crossing_dashboard,
    flowering_synchrony,
    overlap_pairs,
    parent_adequacy,
    season_workload,
    seed_set_by_combination,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.regeneration import close_cycle, plan_cycle
from sementa.store import Store

WINDOW = {"flowering_start": "2026-05-01", "flowering_end": "2026-05-31"}


def make_block(store: Store, accession_id: int, code: str = "X-1", **overrides: object) -> int:
    defaults: dict[str, object] = dict(
        code=code,
        accession_id=accession_id,
        season="2026-spring",
        planned_parents=40,
        isolation_method="cage",
        pollinator="Apis mellifera",
    )
    return create_block(store, **merged(defaults, overrides)).id  # type: ignore[arg-type]


def add_pair(store: Store, block_id: int, plants: int = 20) -> tuple[int, int]:
    mother = add_parent(store, block_id, label="M1", role="mother", plant_count=plants, **WINDOW)
    father = add_parent(store, block_id, label="F1", role="father", plant_count=plants, **WINDOW)
    return mother.id, father.id


def pollinating_block(store: Store, accession_id: int, code: str = "X-1") -> int:
    block_id = make_block(store, accession_id, code)
    add_pair(store, block_id)
    isolate_block(store, block_id, isolated_date="2026-04-20")
    begin_pollination(store, block_id)
    return block_id


def event(store: Store, block_id: int, kind: str, day: str, **overrides: object) -> object:
    """One bench event, M1 x F1 and 10 flowers unless overridden."""
    fields: dict[str, object] = dict(
        kind=kind, event_date=day, mother_label="M1", father_label="F1", flowers_treated=10
    )
    return record_event(store, block_id, **merged(fields, overrides))  # type: ignore[arg-type]


def cli_pair(db: str) -> None:
    """Add the standard M1/F1 parent pair to CLI block 1."""
    for label, role in (("M1", "mother"), ("F1", "father")):
        run_ok_line(
            db,
            f"crossing add-parent 1 --label {label} --role {role} --plant-count 20"
            " --flowering-start 2022-05-01 --flowering-end 2022-05-31",
        )


def test_full_crossing_season(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = pollinating_block(store, seeded_ids["accession"])
    block = get_block(store, block_id)
    assert block.status == "pollinating"
    assert block.isolated_date == datetime.date(2026, 4, 20)
    pollinated = event(
        store,
        block_id,
        "pollination",
        "2026-05-10",
        flowers_treated=100,
        operator="curator",
    )
    assert pollinated.seed_set_count is None  # type: ignore[union-attr]
    assert pollinated.seed_set_percent is None  # type: ignore[union-attr]
    counted = event(
        store,
        block_id,
        "seed_set",
        "2026-05-25",
        flowers_treated=80,
        seed_set_count=60,
    )
    assert counted.seed_set_percent == 75.0  # type: ignore[union-attr]
    totals = seed_set_totals(store, block_id)
    assert totals == {
        "flowers_pollinated": 100,
        "flowers_assessed": 80,
        "flowers_set": 60,
        "seed_set_percent": 75.0,
        "assessed_percent": 80.0,
    }
    harvested = harvest_block(store, block_id, harvested_date="2026-05-30")
    assert harvested.status == "harvested"
    closed = close_block(store, block_id)
    assert closed.status == "closed" and closed.terminal
    summary = block_summary(store, block_id)
    assert summary["mating_system"] == "unknown"
    assert summary["minimum_parents"] == 30
    assert summary["active_parent_plants"] == 40
    assert summary["parent_shortfall"] == 0
    assert summary["best_overlap_days"] == 31
    assert summary["events_by_kind"] == {"pollination": 1, "seed_set": 1}
    assert [b.code for b in list_blocks(store, status="closed")] == ["X-1"]
    assert [b.code for b in list_blocks(store, season="2026-spring")] == ["X-1"]


def test_create_guards_and_cycle_link(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="planned_parents"):
        make_block(store, seeded_ids["accession"], planned_parents=1)
    with pytest.raises(ValidationError, match="isolation_method"):
        make_block(store, seeded_ids["accession"], isolation_method="none")
    make_block(store, seeded_ids["accession"])
    with pytest.raises(ConflictError, match="already exists"):
        make_block(store, seeded_ids["accession"])
    cycle = plan_cycle(
        store,
        code="REG-1",
        accession_id=seeded_ids["accession"],
        source_lot_id=seeded_ids["lot"],
        reason="low_stock",
        site="North field",
        isolation_method="cage",
    )
    linked = make_block(store, seeded_ids["accession"], "X-REG", regeneration_cycle_id=cycle.id)
    assert get_block(store, linked).regeneration_cycle_id == cycle.id
    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-9")
    with pytest.raises(ValidationError, match="grows accession"):
        make_block(store, other, "X-BAD", regeneration_cycle_id=cycle.id)
    close_cycle(store, cycle.id, "cancelled", reason="site flooded")
    with pytest.raises(RuleRefusedError, match="still in the ground"):
        make_block(store, seeded_ids["accession"], "X-LATE", regeneration_cycle_id=cycle.id)
    set_accession_status(store, other, "quarantine")
    with pytest.raises(RuleRefusedError, match="quarantine"):
        make_block(store, other, "X-Q")


def test_parent_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    mother_id, _father_id = add_pair(store, block_id)
    with pytest.raises(ConflictError, match="already stands"):
        add_parent(store, block_id, label="M1", role="both")
    with pytest.raises(ValidationError, match="come together"):
        add_parent(store, block_id, label="M2", flowering_start="2026-05-01")
    with pytest.raises(ValidationError, match="predates"):
        add_parent(
            store,
            block_id,
            label="M2",
            flowering_start="2026-05-10",
            flowering_end="2026-05-01",
        )
    with pytest.raises(ValidationError, match="role"):
        add_parent(store, block_id, label="M2", role="aunt")
    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-2")
    wide = add_parent(store, block_id, label="W1", role="father", accession_id=other)
    assert wide.accession_id == other  # a cross may name another accession
    set_accession_status(store, other, "quarantine")
    with pytest.raises(RuleRefusedError, match="cannot stand as a parent"):
        add_parent(store, block_id, label="W2", accession_id=other)
    moved = set_flowering(
        store, mother_id, flowering_start="2026-05-05", flowering_end="2026-05-20"
    )
    assert moved.flowering_on(datetime.date(2026, 5, 20))
    assert not moved.flowering_on(datetime.date(2026, 5, 21))
    removed = remove_parent(store, wide.id, reason="off-type, rogued")
    assert removed.removed
    with pytest.raises(ConflictError, match="already removed"):
        remove_parent(store, wide.id, reason="again")
    assert [p.label for p in list_parents(store, block_id)] == ["F1", "M1", "W1"]


def test_isolate_and_begin_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"], pollinator="")
    with pytest.raises(RuleRefusedError, match="mother- and father-capable"):
        isolate_block(store, block_id, isolated_date="2026-04-20")
    add_parent(store, block_id, label="M1", role="mother", plant_count=20, **WINDOW)
    with pytest.raises(RuleRefusedError, match="mother- and father-capable"):
        isolate_block(store, block_id, isolated_date="2026-04-20")
    add_parent(store, block_id, label="F1", role="father", plant_count=20, **WINDOW)
    isolate_block(store, block_id, isolated_date="2026-04-20")
    with pytest.raises(RuleRefusedError, match="no pollinator named"):
        begin_pollination(store, block_id)  # cage without insects named
    with pytest.raises(RuleRefusedError, match="cannot move from isolated to isolated"):
        isolate_block(store, block_id)


def test_parent_floor_and_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    taxon_id = make_taxon(
        store, genus="Zea", species="mays", family="Poaceae", mating_system="outcrossing"
    )
    accession_id = make_accession(store, taxon_id, seeded_ids["donor"], number="ACC-MAIZE")
    block_id = make_block(store, accession_id, planned_parents=60)
    add_pair(store, block_id, plants=20)  # 40 plants, floor is 50
    isolate_block(store, block_id, isolated_date="2026-04-20")
    with pytest.raises(RuleRefusedError, match="at least 50"):
        begin_pollination(store, block_id)
    begun = begin_pollination(store, block_id, waiver_reason="only surviving seed")
    assert begun.status == "pollinating"
    assert begun.waiver_reason == "only surviving seed"
    adequacy = parent_adequacy(store, block_id)
    assert adequacy["shortfall_vs_minimum"] == 10
    assert adequacy["percent_of_minimum"] == 80.0
    assert adequacy["adequate"] is False


def test_begin_requires_shared_flowering(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    add_parent(
        store,
        block_id,
        label="M1",
        role="mother",
        plant_count=20,
        flowering_start="2026-04-01",
        flowering_end="2026-04-20",
    )
    add_parent(
        store,
        block_id,
        label="F1",
        role="father",
        plant_count=20,
        flowering_start="2026-05-01",
        flowering_end="2026-05-20",
    )
    isolate_block(store, block_id, isolated_date="2026-03-25")
    with pytest.raises(RuleRefusedError, match="shares a flowering day"):
        begin_pollination(store, block_id)


def test_overlap_maths(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    early = add_parent(
        store,
        block_id,
        label="A1",
        role="both",
        plant_count=15,
        flowering_start="2026-05-01",
        flowering_end="2026-05-10",
    )
    late = add_parent(
        store,
        block_id,
        label="B1",
        role="both",
        plant_count=15,
        flowering_start="2026-05-08",
        flowering_end="2026-05-20",
    )
    windowless = add_parent(store, block_id, label="C1", role="both", plant_count=15)
    assert flowering_overlap_days(early, late) == 3  # 8, 9, 10 May inclusive
    assert flowering_overlap_days(early, early) == 10
    assert flowering_overlap_days(early, windowless) == 0
    pairs = overlap_pairs(store, block_id)
    by_pair = {(p["mother_label"], p["father_label"]): p for p in pairs}
    assert by_pair[("A1", "B1")]["overlap_days"] == 3
    assert by_pair[("A1", "B1")]["synchrony_percent"] == 30.0
    assert by_pair[("B1", "B1")]["self_pair"] is True
    synchrony = flowering_synchrony(store, block_id)
    assert synchrony["parents_without_window"] == ["C1"]
    assert synchrony["best_overlap_days"] == 13
    assert "C1 x A1" in synchrony["zero_overlap_pairs"]  # type: ignore[operator]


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


def test_reports_combinations_season_attention(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = pollinating_block(store, seeded_ids["accession"])
    event(store, block_id, "pollination", "2026-05-10", flowers_treated=100)
    event(store, block_id, "seed_set", "2026-05-25", flowers_treated=100, seed_set_count=10)
    rows = seed_set_by_combination(store, block_id)
    assert len(rows) == 1
    assert rows[0]["seed_set_percent"] == 10.0
    assert rows[0]["low_seed_set"] is True
    assert rows[0]["pollination_events"] == 1
    seasons = season_workload(store)
    assert len(seasons) == 1
    assert seasons[0]["season"] == "2026-spring"
    assert seasons[0]["open_blocks"] == 1
    assert seasons[0]["active_parent_plants"] == 40
    assert seasons[0]["seed_set_percent"] == 10.0
    assert season_workload(store, "1999-spring") == []
    # Frozen clock is 2022-06-01: last event 2022-05-25, still fresh.
    assert attention_list(store) == []
    stale = attention_list(store, today=datetime.date(2026, 6, 20))
    assert [row["check"] for row in stale] == ["pollination_quiet"]
    dashboard = crossing_dashboard(store, today=datetime.date(2026, 6, 20))
    assert dashboard["healthy"] is False
    assert dashboard["blocks"] == 1
    assert dashboard["seed_set_percent"] == 10.0
    assert dashboard["low_seed_set_combinations"] == 1


def test_attention_shortfall_and_unassessed(store: Store, seeded_ids: dict[str, int]) -> None:
    thin_id = make_block(store, seeded_ids["accession"], "X-THIN")
    add_pair(store, thin_id, plants=5)
    checks = {(row["block_code"], row["check"]) for row in attention_list(store)}
    assert ("X-THIN", "parent_shortfall") in checks
    block_id = pollinating_block(store, seeded_ids["accession"], "X-UNCOUNTED")
    event(store, block_id, "pollination", "2026-05-10")
    harvest_block(store, block_id, harvested_date="2026-05-30")
    checks = {(row["block_code"], row["check"]) for row in attention_list(store)}
    assert ("X-UNCOUNTED", "seed_set_unassessed") in checks


def test_crossing_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "crossing create --code X-1 --accession-id 1 --season 2022-spring"
        " --planned-parents 40 --pollinator bees",
    )
    assert code == 0 and payload["status"] == "planned"  # type: ignore[index]
    cli_pair(db)
    assert run_line(db, "crossing isolate 1 --isolated-date 2022-04-20") == 0
    assert run_line(db, "crossing begin-pollination 1") == 0
    run_ok_line(
        db,
        "crossing record-event 1 --kind pollination --event-date 2022-05-10"
        " --mother-label M1 --father-label F1 --flowers-treated 100",
    )
    run_ok_line(
        db,
        "crossing record-event 1 --kind seed_set --event-date 2022-05-25"
        " --mother-label M1 --father-label F1 --flowers-treated 80"
        " --seed-set-count 60",
    )
    assert run_line(db, "crossing harvest 1 --harvested-date 2022-05-30") == 0
    assert run_line(db, "crossing close 1") == 0
    code, payload = run_json_line(db, capsys, "crossing show 1")
    assert code == 0
    assert payload["seed_set"]["seed_set_percent"] == 75.0  # type: ignore[index]
    assert payload["best_overlap_days"] == 31  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "crossing seed-set --block-id 1")
    assert code == 0 and payload[0]["flowers_set"] == 60  # type: ignore[index]
    assert run_line(db, "crossing dashboard") == 0
    assert run_line(db, "crossing attention") == 0


def test_crossing_cli_refusals(db: str) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "crossing create --code X-1 --accession-id 1 --season 2022-spring" " --planned-parents 40",
    )
    assert run_line(db, "crossing add-parent 1 --label M1 --role mother") == 0
    assert run_line(db, "crossing add-parent 1 --label F1 --role father") == 0
    # Pollination before isolation is a rule refusal, exit 1.
    assert (
        run_line(
            db,
            "crossing record-event 1 --kind pollination --event-date 2022-05-10"
            " --mother-label M1 --father-label F1 --flowers-treated 10",
        )
        == 1
    )
    assert run_line(db, "crossing show 9999") == 1
    assert (
        run_line(
            db,
            "crossing create --code X-2 --accession-id 1 --season 2022-spring"
            " --planned-parents 1",
        )
        == 2
    )  # validation error
    assert run_line(db, "crossing cancel 1 --reason drought") == 0
    assert run_line(db, "crossing close 1") == 1  # already cancelled
