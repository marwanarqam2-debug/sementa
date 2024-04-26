"""Orchard reporting and CLI suites split from test_orchard.

Summary, capacity, health, yield, isolation, ageing, attention,
dashboard, and CLI suites read the blocks the lifecycle suite
plants and harvests; helpers live in test_orchard.
"""

import pytest

from conftest import (
    TODAY,
    run_json_line,
    run_line,
    run_ok_line,
    seed_cli_accession,
)
from sementa import orchard, orchard_reports
from sementa.errors import NotFoundError
from sementa.store import Store
from test_orchard import add_accession, banked_harvest, bearing_block, make_block, plant


def test_block_summary_numbers(store: Store, seeded_ids: dict[str, int]) -> None:
    other = add_accession(store, "ACC-OAK-2")
    block_id = make_block(store)
    plant(store, block_id, seeded_ids["accession"], 1, 1, clone_code="CL-1")
    plant(store, block_id, other, 1, 2, clone_code="CL-2", health_status="diseased")
    plant(store, block_id, other, 1, 3, health_status="dead")
    orchard.transition_block(store, block_id, "planted")
    orchard.transition_block(store, block_id, "bearing", first_bearing_year=2023)
    banked_harvest(store, block_id, 2025, 10.0, 2000)
    summary = orchard_reports.block_summary(store, block_id, today=TODAY)
    assert summary["capacity"] == 6 and summary["living_trees"] == 3
    assert summary["productive_trees"] == 2 and summary["vacant_positions"] == 3
    assert summary["occupancy_percent"] == 50.0 and summary["area_ha"] == 0.0032
    assert summary["age_years"] == 6 and summary["accessions_represented"] == 2
    assert summary["clones_represented"] == 2
    assert summary["health_counts"] == {"healthy": 1, "diseased": 1, "dead": 1}
    assert summary["banked_kg"] == 10.0 and summary["banked_seeds"] == 2000
    assert summary["last_harvest_season"] == 2025 and summary["pending_harvests"] == 0
    assert len(summary["trees"]) == 3 and len(summary["harvests"]) == 1  # type: ignore[arg-type]


def test_capacity_and_health_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    full = bearing_block(store, accession_id, "ORC-FULL", trees=6)
    thin = make_block(store, "ORC-THIN", row_count=4, trees_per_row=5)
    plant(store, thin, accession_id, 1, 1, health_status="diseased")
    plant(store, thin, accession_id, 1, 2, health_status="dead")
    plant(store, thin, accession_id, 1, 3)
    orchard.transition_block(store, thin, "planted")
    capacity = orchard_reports.capacity_report(store)
    rows = {row["code"]: row for row in capacity["blocks"]}  # type: ignore[union-attr]
    assert rows["ORC-FULL"]["occupancy_percent"] == 100.0
    assert rows["ORC-THIN"]["capacity"] == 20 and rows["ORC-THIN"]["vacant_positions"] == 17
    assert capacity["totals"]["capacity"] == 26  # type: ignore[index]
    assert capacity["totals"]["living_trees"] == 9  # type: ignore[index]
    census = orchard_reports.health_census(store)
    assert census["standing_trees"] == 9 and census["diseased_trees"] == 1
    assert census["dead_or_missing_trees"] == 1
    assert census["blocks"][0]["code"] == "ORC-THIN"  # type: ignore[index]
    assert census["blocks"][0]["unwell_percent"] == 66.7  # type: ignore[index]
    assert orchard.get_block(store, full).status == "bearing"


def test_harvest_yield_by_season(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"])
    banked_harvest(store, block_id, 2024, 10.0, 1000, germination=90.0)
    banked_harvest(store, block_id, 2025, 30.0, 3000, germination=94.0)
    spoiled = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-11-20", quantity_kg=10.0
    )
    orchard.transition_harvest(store, spoiled.id, "rejected", reason="mould")
    report = orchard_reports.harvest_yield(store, block_id)
    seasons = {row["season_year"]: row for row in report["seasons"]}  # type: ignore[union-attr]
    assert seasons[2025]["picked_kg"] == 40.0 and seasons[2025]["banked_kg"] == 30.0
    assert seasons[2025]["rejected"] == 1 and seasons[2025]["mean_germination_percent"] == 94.0
    assert report["totals"]["picked_kg"] == 50.0  # type: ignore[index]
    assert report["totals"]["banked_share_percent"] == 80.0  # type: ignore[index]
    assert orchard_reports.harvest_yield(store)["totals"]["harvests"] == 3  # type: ignore[index]
    with pytest.raises(NotFoundError):
        orchard_reports.harvest_yield(store, 9999)


def test_isolation_audit_and_ageing(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    bearing_block(store, accession_id, "ORC-OK", isolation_distance_m=250.0)
    bearing_block(store, accession_id, "ORC-SHORT", isolation_distance_m=120.0)
    bearing_block(store, accession_id, "ORC-UNKNOWN", isolation_distance_m=None)
    make_block(store, "ORC-PLANNED", isolation_distance_m=10.0)
    audit = orchard_reports.isolation_audit(store)
    assert [row["code"] for row in audit] == ["ORC-UNKNOWN", "ORC-SHORT"]
    assert audit[0]["missing"] is True and audit[0]["shortfall_m"] is None
    assert audit[1]["shortfall_m"] == 80.0
    assert orchard_reports.isolation_audit(store, floor_m=100.0)[0]["code"] == "ORC-UNKNOWN"
    old = bearing_block(store, accession_id, "ORC-OLD", planting_year=1990)
    ageing = orchard_reports.ageing_blocks(store, today=TODAY)
    assert [row["code"] for row in ageing] == ["ORC-OLD"]
    assert ageing[0]["age_years"] == 36 and ageing[0]["years_bearing"] == 3
    assert orchard.get_block(store, old).planting_year == 1990


def test_attention_list_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    assert orchard_reports.orchard_dashboard(store, today=TODAY)["healthy"] is True
    accession_id = seeded_ids["accession"]
    block_id = bearing_block(store, accession_id, trees=2, isolation_distance_m=50.0, manager="")
    tree = orchard.list_trees(store, block_id)[0]
    orchard.update_tree_health(store, tree.id, health_status="diseased")
    orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-10-01", quantity_kg=4.0
    )
    make_block(store, "ORC-LATE", planting_year=2024)
    items = orchard_reports.attention_list(store, today=TODAY)
    kinds = [item["kind"] for item in items]
    assert kinds[0] in ("diseased_trees", "isolation_shortfall", "untested_harvest")
    assert set(kinds) == {
        "diseased_trees",
        "isolation_shortfall",
        "untested_harvest",
        "low_occupancy",
        "overdue_planting",
    }
    severities = [item["severity"] for item in items]
    assert severities == sorted(severities, key={"high": 0, "medium": 1, "low": 2}.get)
    dashboard = orchard_reports.orchard_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["by_status"] == {"bearing": 1, "planned": 1}
    assert dashboard["standing_trees"] == 2
    assert len(dashboard["attention_items"]) == len(items)  # type: ignore[arg-type]
    assert any("diseased" in str(line) for line in dashboard["attention"])  # type: ignore[union-attr]


def test_orchard_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "orchard create --code ORC-1 --name 'North orchard' --site 'Hill station'"
        " --planting-year 2020 --row-count 1 --trees-per-row 2 --spacing-m 4"
        " --isolation-distance-m 300 --manager Curator",
    )
    assert code == 0 and payload["status"] == "planned" and payload["capacity"] == 2  # type: ignore[index]
    assert (
        run_line(
            db,
            "orchard record-harvest 1 --season-year 2025"
            " --harvest-date 2025-10-01 --quantity-kg 5",
        )
        == 1
    )
    for spot in (1, 2):
        run_ok_line(
            db,
            f"orchard plant-tree 1 --accession-id 1 --row-number 1"
            f" --position {spot} --planted-date 2020-03-01 --clone-code CL-1",
        )
    assert (
        run_line(
            db,
            "orchard plant-tree 1 --accession-id 1 --row-number 1"
            " --position 1 --planted-date 2020-03-01",
        )
        == 1
    )
    assert run_line(db, "orchard transition 1 planted") == 0
    assert run_line(db, "orchard transition 1 bearing --first-bearing-year 2023") == 0
    run_ok_line(
        db,
        "orchard record-harvest 1 --season-year 2025"
        " --harvest-date 2025-10-01 --quantity-kg 12.5"
        " --seeds-collected 2500",
    )
    assert run_line(db, "orchard harvest-transition 1 banked --destination-lot-code LOT-1") == 1
    assert run_line(db, "orchard harvest-transition 1 tested --germination-percent 91") == 0
    assert run_line(db, "orchard harvest-transition 1 banked --destination-lot-code LOT-1") == 0
    code, payload = run_json_line(db, capsys, "orchard show 1")
    assert code == 0 and payload["occupancy_percent"] == 100.0  # type: ignore[index]
    assert payload["banked_kg"] == 12.5 and payload["banked_seeds"] == 2500  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "orchard list --status bearing")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    assert run_line(db, "orchard trees 1") == 0
    assert run_line(db, "orchard harvests 1") == 0
    assert run_line(db, "orchard capacity") == 0
    assert run_line(db, "orchard health") == 0
    assert run_line(db, "orchard yield --block-id 1") == 0
    assert run_line(db, "orchard isolation") == 0
    assert run_line(db, "orchard ageing") == 0
    assert run_line(db, "orchard attention") == 0
    assert run_line(db, "orchard dashboard") == 0
    assert run_line(db, "orchard transition 1 retired --reason 'yield collapsed'") == 0
    assert run_line(db, "orchard show 9999") == 1


def test_orchard_cli_flagged_reports_exit_one(db: str) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "orchard create --code ORC-1 --name N --site S --planting-year 2020"
        " --row-count 2 --trees-per-row 3 --spacing-m 4 --isolation-distance-m 40",
    )
    run_ok_line(
        db,
        "orchard plant-tree 1 --accession-id 1 --row-number 1"
        " --position 1 --planted-date 2020-03-01",
    )
    assert run_line(db, "orchard transition 1 planted") == 0
    assert run_line(db, "orchard isolation") == 1
    assert run_line(db, "orchard attention") == 1
    assert run_line(db, "orchard dashboard") == 1
    assert (
        run_line(
            db,
            "orchard create --code ORC-1 --name N --site S"
            " --planting-year 2020 --row-count 1 --trees-per-row 1"
            " --spacing-m 4",
        )
        == 1
    )
