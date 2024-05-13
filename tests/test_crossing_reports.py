"""Crossing reporting and CLI suites split from test_crossing.

Combination, season, attention, dashboard, and CLI suites read
the blocks the lifecycle suite isolates and pollinates; helpers
live in test_crossing.
"""

import datetime

import pytest

from conftest import run_json_line, run_line, run_ok_line, seed_cli_accession
from sementa.crossing import harvest_block
from sementa.crossing_reports import (
    attention_list,
    crossing_dashboard,
    season_workload,
    seed_set_by_combination,
)
from sementa.store import Store
from test_crossing import add_pair, cli_pair, event, make_block, pollinating_block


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
