"""Orchard depth: briefings, guidance, quality grades, and previews."""

import pytest

from conftest import TODAY, run_json_line, run_line, run_ok_line, seed_cli_accession
from sementa import orchard, orchard_depth, orchard_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_orchard import add_accession, banked_harvest, bearing_block, make_block, plant


def action_codes(briefing: dict[str, object]) -> list[str]:
    return [str(item["action"]) for item in briefing["next_actions"]]  # type: ignore[union-attr]


def test_briefing_planned_then_planted(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, planting_year=2024)
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert briefing["status"] == "planned" and briefing["capacity"] == 6
    assert briefing["living_trees"] == 0 and briefing["age_years"] == 2
    assert action_codes(briefing) == ["plant_stand", "overdue"]
    plant(store, block_id, seeded_ids["accession"], 1, 1, planted_date="2024-03-01")
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert action_codes(briefing) == ["mark_planted", "overdue"]
    orchard.transition_block(store, block_id, "planted")
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert "beat_up_gaps" in action_codes(briefing)
    assert "assess_bearing" in action_codes(briefing)
    assert briefing["occupancy_percent"] == 16.7


def test_briefing_bearing_block_jobs(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=6, isolation_distance_m=80.0)
    tree = orchard.list_trees(store, block_id)[0]
    orchard.update_tree_health(store, tree.id, health_status="diseased")
    orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-10-01", quantity_kg=9.0
    )
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert briefing["occupancy_percent"] == 100.0
    assert action_codes(briefing) == ["rogue_diseased", "settle_harvests", "review_isolation"]
    assert briefing["health_counts"] == {"healthy": 5, "diseased": 1}
    settled = banked_harvest(store, block_id, 2025, 20.0, 4000)
    assert orchard.get_harvest(store, settled).status == "banked"
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert "explain_missing_crop" not in action_codes(briefing)
    assert briefing["banked_kg"] == 20.0 and briefing["last_harvest_season"] == 2025


def test_briefing_closed_block(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"])
    orchard.transition_block(store, block_id, "retired", reason="senescent")
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert action_codes(briefing) == ["closed"]


def test_guidance_payloads(store: Store) -> None:
    phases = (
        "site_selection",
        "establishment",
        "planting",
        "tending",
        "health_inspection",
        "roguing",
        "flowering",
        "isolation",
        "harvest",
        "seed_handling",
        "banking",
        "beating_up",
        "renewal",
        "retirement",
        "record_keeping",
        "training",
        "safety",
        "season_planning",
    )
    for phase in phases:
        payload = orchard_depth.checklist(store, phase)
        assert payload["phase"] == phase and payload["step_count"] == 16
        steps = payload["steps"]
        assert [step["step"] for step in steps] == list(range(1, 12))  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="phase must be one of"):
        orchard_depth.checklist(store, "pruning")
    glossary = orchard_depth.glossary(store)
    terms = [row["term"] for row in glossary["terms"]]  # type: ignore[union-attr]
    assert terms[0] == "block" and "isolation" in terms and len(terms) == 106
    faq = orchard_depth.frequently_asked(store)
    assert len(faq["questions"]) == 30  # type: ignore[arg-type]


def test_block_quality_clean_and_poor(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    clean = bearing_block(store, accession_id, "ORC-CLEAN", trees=5)
    banked_harvest(store, clean, 2025, 15.0, 3000)
    quality = orchard_depth.block_quality(store, clean, today=TODAY)
    assert quality["score"] == 100.0 and quality["grade"] == "audit_ready"
    assert quality["findings"] == ["no audit hygiene findings"]

    poor = make_block(store, "ORC-POOR", isolation_distance_m=None, manager="")
    plant(store, poor, accession_id, 1, 1, health_status="diseased")
    orchard.transition_block(store, poor, "planted")
    quality = orchard_depth.block_quality(store, poor, today=TODAY)
    # isolation planted -10, occupancy 16.7% -20, unwell 100% -15, manager -5
    assert quality["score"] == 50.0 and quality["grade"] == "audit_risk"
    assert len(quality["findings"]) == 4  # type: ignore[arg-type]


def test_block_quality_stale_crop_and_no_banked_yield(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=6)
    orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-09-01", quantity_kg=6.0
    )
    quality = orchard_depth.block_quality(store, block_id, today=TODAY)
    # stale untested -10, bearing since 2023 with nothing banked -10
    assert quality["score"] == 80.0 and quality["grade"] == "minor_cleanup"
    assert len(quality["findings"]) == 2  # type: ignore[arg-type]


def test_portfolio_quality_worst_first(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    bearing_block(store, accession_id, "ORC-GOOD", trees=6)
    make_block(store, "ORC-BARE", planting_year=2024, manager="")
    rows = orchard_depth.portfolio_quality(store, today=TODAY)
    assert [row["block_code"] for row in rows] == ["ORC-BARE", "ORC-GOOD"]
    assert float(str(rows[0]["score"])) < float(str(rows[1]["score"]))


def test_retire_preview_stranded_accessions(store: Store, seeded_ids: dict[str, int]) -> None:
    shared = seeded_ids["accession"]
    only_here = add_accession(store, "ACC-ONLY")
    block_id = make_block(store)
    plant(store, block_id, shared, 1, 1, clone_code="CL-S")
    plant(store, block_id, only_here, 1, 2, clone_code="CL-O")
    plant(store, block_id, only_here, 1, 3)
    neighbour = make_block(store, "ORC-NEIGHBOUR")
    plant(store, neighbour, shared, 1, 1)
    orchard.transition_block(store, block_id, "planted")
    orchard.transition_block(store, block_id, "bearing", first_bearing_year=2023)
    preview = orchard_depth.retire_preview(store, block_id, today=TODAY)
    assert preview["can_retire"] is True and preview["blockers"] == []
    assert preview["living_trees"] == 3 and preview["trees_to_remove_for_removal"] == 3
    stranded = preview["accessions_only_here"]
    assert [row["accession_number"] for row in stranded] == ["ACC-ONLY"]  # type: ignore[union-attr]
    assert stranded[0]["trees_here"] == 2  # type: ignore[index]
    assert preview["clones_present"] == ["CL-O", "CL-S"]
    crop = orchard.record_harvest(
        store, block_id, season_year=2025, harvest_date="2025-10-01", quantity_kg=3.0
    )
    preview = orchard_depth.retire_preview(store, block_id, today=TODAY)
    assert preview["can_retire"] is False and preview["blockers"] == ["pending_harvests"]
    assert orchard.get_harvest(store, crop.id).status == "recorded"
    planned = make_block(store, "ORC-PLANNED")
    preview = orchard_depth.retire_preview(store, planned, today=TODAY)
    assert preview["can_retire"] is False and preview["blockers"] == ["status_planned"]


def test_harvest_forecast_from_recent_seasons(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=4)
    forecast = orchard_depth.harvest_forecast(store, block_id, today=TODAY)
    assert forecast["forecast_kg"] is None and forecast["confidence"] == "none"
    assert forecast["eligible"] is True and forecast["seasons_observed"] == 0
    banked_harvest(store, block_id, 2023, 10.0, 1000)
    forecast = orchard_depth.harvest_forecast(store, block_id, today=TODAY)
    assert forecast["forecast_kg"] == 10.0 and forecast["confidence"] == "low"
    banked_harvest(store, block_id, 2024, 20.0, 2000)
    banked_harvest(store, block_id, 2025, 30.0, 3000)
    forecast = orchard_depth.harvest_forecast(store, block_id, season_year=2026, today=TODAY)
    assert forecast["based_on_seasons"] == [2023, 2024, 2025]
    assert forecast["forecast_kg"] == 20.0 and forecast["forecast_range_kg"] == [10.0, 30.0]
    assert forecast["forecast_seeds"] == 2000 and forecast["confidence"] == "high"
    assert forecast["productive_trees"] == 4
    assert forecast["kg_per_productive_tree"] == 5.0
    planted = make_block(store, "ORC-YOUNG")
    plant(store, planted, seeded_ids["accession"], 1, 1)
    orchard.transition_block(store, planted, "planted")
    forecast = orchard_depth.harvest_forecast(store, planted, today=TODAY)
    assert forecast["eligible"] is False and forecast["forecast_kg"] is None


def test_method_notes_thresholds(store: Store) -> None:
    notes = orchard_depth.method_notes(store)
    assert notes["banking_germination_floor_percent"] == 85.0
    assert notes["isolation_floor_m"] == 200.0
    assert notes["low_occupancy_percent"] == 50.0
    assert notes["ageing_review_years"] == 30
    assert notes["untested_harvest_days"] == 90
    assert notes["block_lifecycle"]["bearing"] == ["retired", "removed"]  # type: ignore[index]
    assert notes["harvest_lifecycle"]["tested"] == ["banked", "rejected"]  # type: ignore[index]


def test_orchard_depth_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "orchard create --code ORC-1 --name N --site S --planting-year 2020"
        " --row-count 1 --trees-per-row 2 --spacing-m 4"
        " --isolation-distance-m 300 --manager Curator",
    )
    for spot in (1, 2):
        run_ok_line(
            db,
            f"orchard plant-tree 1 --accession-id 1 --row-number 1"
            f" --position {spot} --planted-date 2020-03-01",
        )
    assert run_line(db, "orchard transition 1 planted") == 0
    assert run_line(db, "orchard transition 1 bearing --first-bearing-year 2023") == 0
    code, payload = run_json_line(db, capsys, "orchard briefing 1")
    assert code == 0 and payload["occupancy_percent"] == 100.0  # type: ignore[index]
    assert run_line(db, "orchard checklist harvest") == 0
    assert run_line(db, "orchard checklist pruning") == 2
    assert run_line(db, "orchard glossary") == 0
    assert run_line(db, "orchard faq") == 0
    code, payload = run_json_line(db, capsys, "orchard quality 1")
    # bearing since 2023, nothing banked yet: -10
    assert code == 0 and payload["score"] == 90.0  # type: ignore[index]
    assert run_line(db, "orchard portfolio-quality") == 0
    code, payload = run_json_line(db, capsys, "orchard preview-retire 1")
    assert code == 0 and payload["can_retire"] is True  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "orchard forecast 1")
    assert code == 0 and payload["forecast_kg"] is None  # type: ignore[index]
    assert run_line(db, "orchard methods") == 0


def test_briefing_bearing_without_crop(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=6)
    briefing = orchard_depth.block_briefing(store, block_id, today=TODAY)
    assert action_codes(briefing) == ["explain_missing_crop"]
    assert briefing["last_harvest_season"] is None


def test_quality_thinning_occupancy(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=4)
    banked_harvest(store, block_id, 2025, 12.0, 2400)
    quality = orchard_depth.block_quality(store, block_id, today=TODAY)
    # occupancy 66.7% is thinning (-10) but above the low floor
    assert quality["score"] == 90.0 and quality["grade"] == "audit_ready"
    assert len(quality["findings"]) == 1  # type: ignore[arg-type]


def test_attention_ageing_and_dead_trees(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=6, planting_year=1990)
    tree = orchard.list_trees(store, block_id)[0]
    orchard.update_tree_health(store, tree.id, health_status="missing")
    items = orchard_reports.attention_list(store, today=TODAY)
    kinds = {item["kind"]: item for item in items}
    assert kinds["ageing_block"]["severity"] == "low"
    assert kinds["ageing_block"]["age_years"] == 36
    assert kinds["dead_or_missing_trees"]["count"] == 1
    dashboard = orchard_reports.orchard_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False


def test_forecast_two_seasons_medium_confidence(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = bearing_block(store, seeded_ids["accession"], trees=2)
    banked_harvest(store, block_id, 2024, 8.0, 800)
    banked_harvest(store, block_id, 2025, 12.0, 1200)
    forecast = orchard_depth.harvest_forecast(store, block_id, today=TODAY)
    assert forecast["confidence"] == "medium"
    assert forecast["forecast_kg"] == 10.0 and forecast["forecast_seeds"] == 1000
    assert forecast["kg_per_productive_tree"] == 5.0
