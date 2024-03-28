"""Crossing depth: briefing, guidance, quality, previews, CLI."""

import pytest

from conftest import run_json_line, run_line, run_ok_line, seed_cli_accession
from sementa.crossing import (
    add_parent,
    begin_pollination,
    harvest_block,
    isolate_block,
)
from sementa.crossing_depth import (
    block_briefing,
    block_quality,
    cancel_preview,
    checklist,
    frequently_asked,
    glossary,
    method_guidance,
    method_notes,
    parent_shortfall_preview,
    portfolio_quality,
)
from sementa.crossing_events import record_event
from sementa.crossing_reports import (
    attention_list,
    crossing_dashboard,
    seed_set_by_combination,
)
from sementa.errors import ValidationError
from sementa.store import Store
from test_crossing import WINDOW, add_pair, cli_pair, event, make_block, pollinating_block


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


def test_guidance_payloads(store: Store) -> None:
    steps = checklist(store, "pollination")
    assert steps["phase"] == "pollination"
    assert steps["step_count"] == len(steps["steps"])  # type: ignore[arg-type]
    assert steps["steps"][0]["step"] == 1  # type: ignore[index]
    with pytest.raises(ValidationError, match="phase must be one of"):
        checklist(store, "winter")
    hand = method_guidance(store, "hand")
    assert hand["method"] == "hand"
    assert any("Emasculate" in line for line in hand["instructions"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="method must be one of"):
        method_guidance(store, "netting")
    terms = glossary(store)["terms"]
    assert [row["term"] for row in terms][:2] == [  # type: ignore[index,union-attr]
        "crossing block",
        "parent line",
    ]
    questions = frequently_asked(store)["questions"]
    assert len(questions) == 20  # type: ignore[arg-type]
    assert all(row["answer"] for row in questions)  # type: ignore[union-attr]


def test_quality_grading(store: Store, seeded_ids: dict[str, int]) -> None:
    good_id = finished_block(store, seeded_ids["accession"])
    quality = block_quality(store, good_id)
    assert quality["score"] == 100.0
    assert quality["grade"] == "audit_ready"
    thin_id = make_block(store, seeded_ids["accession"], "X-THIN", pollinator="")
    add_parent(store, thin_id, label="M1", role="mother", plant_count=5)
    add_parent(store, thin_id, label="F1", role="father", plant_count=5)
    poor = block_quality(store, thin_id)
    # 20 shortfall (floor 30, standing 10): -25; two windowless
    # parents: -10; cage pollinator unnamed: -10.
    assert poor["score"] == 55.0
    assert poor["grade"] == "needs_work"
    assert len(poor["findings"]) == 3  # type: ignore[arg-type]
    portfolio = portfolio_quality(store)
    assert [row["block_code"] for row in portfolio] == ["X-THIN", "X-1"]


def test_cancel_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    add_pair(store, block_id)
    isolate_block(store, block_id, isolated_date="2026-04-20")
    begin_pollination(store, block_id)
    event(store, block_id, "pollination", "2026-05-10", flowers_treated=40)
    preview = cancel_preview(store, block_id)
    assert preview["cancellable"] is True
    assert preview["flowers_pollinated"] == 40
    assert preview["parent_plants_standing"] == 40
    assert preview["events_recorded"] == 1
    done_id = finished_block(store, seeded_ids["accession"], "X-DONE")
    done = cancel_preview(store, done_id)
    assert done["cancellable"] is False
    assert "close the block instead" in str(done["consequence"])
    assert done["flowers_set"] == 60


def test_parent_shortfall_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"], planned_parents=60)
    add_pair(store, block_id, plants=10)  # 20 standing, floor 30
    bare = parent_shortfall_preview(store, block_id)
    assert bare["standing_plants"] == 20
    assert bare["plants_still_needed_for_minimum"] == 10
    assert bare["plants_still_needed_for_plan"] == 40
    assert bare["would_be_adequate"] is False
    assert bare["waiver_would_be_needed"] is True
    topped = parent_shortfall_preview(store, block_id, additional_plants=15)
    assert topped["projected_plants"] == 35
    assert topped["plants_still_needed_for_minimum"] == 0
    assert topped["plants_still_needed_for_plan"] == 25
    assert topped["would_be_adequate"] is True
    with pytest.raises(ValidationError, match="additional_plants"):
        parent_shortfall_preview(store, block_id, additional_plants=-1)


def test_method_notes_carry_the_constants(store: Store) -> None:
    notes = method_notes(store)
    assert notes["isolation_methods"] == ["cage", "bagging", "distance", "hand"]
    floor = notes["parent_floor"]
    assert floor["by_mating_system"]["outcrossing"] == 50  # type: ignore[index]
    assert floor["by_mating_system"]["selfing"] == 10  # type: ignore[index]
    assert notes["seed_set"]["low_percent"] == 20.0  # type: ignore[index]
    assert notes["lifecycle"]["transitions"]["harvested"] == ["closed"]  # type: ignore[index]
    assert notes["stale_event_days"] == 14
    assert len(notes["readings"]) == 40  # type: ignore[arg-type]


def test_depth_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "crossing create --code X-1 --accession-id 1 --season 2022-spring"
        " --planned-parents 40 --pollinator bees",
    )
    cli_pair(db)
    for line in (
        "crossing briefing 1",
        "crossing checklist pollination",
        "crossing method-guidance hand",
        "crossing glossary",
        "crossing faq",
        "crossing methods",
        "crossing quality 1",
        "crossing portfolio-quality",
        "crossing preview-cancel 1",
        "crossing adequacy 1",
        "crossing synchrony 1",
        "crossing overlap 1",
        "crossing season",
        "crossing parents 1",
        "crossing parent 1",
        "crossing events 1",
        "crossing list --status planned",
    ):
        assert run_line(db, line) == 0, line
    code, payload = run_json_line(db, capsys, "crossing preview-shortfall 1 --additional-plants 5")
    assert code == 0
    assert payload["projected_plants"] == 45  # type: ignore[index]
    assert payload["would_be_adequate"] is True  # type: ignore[index]
    assert run_line(db, "crossing checklist winter") == 2


def test_quality_unassessed_harvest_and_waiver_briefing(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    block_id = make_block(store, seeded_ids["accession"], planned_parents=60)
    add_pair(store, block_id, plants=10)  # 20 standing, floor 30
    isolate_block(store, block_id, isolated_date="2026-04-20")
    begin_pollination(store, block_id, waiver_reason="only surviving seed")
    event(store, block_id, "pollination", "2026-05-10", flowers_treated=30)
    briefing = block_briefing(store, block_id)
    assert "Population waiver: only surviving seed" in briefing
    assert "30 flowers pollinated, none assessed" in briefing
    harvest_block(store, block_id, harvested_date="2026-05-30")
    quality = block_quality(store, block_id)
    # Waiver covers the shortfall; unassessed harvest costs 20.
    assert quality["score"] == 80.0
    assert quality["grade"] == "minor_cleanup"
    assert any("seed-set" in finding for finding in quality["findings"])  # type: ignore[union-attr]


def test_shortfall_preview_missing_role(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = make_block(store, seeded_ids["accession"])
    add_parent(store, block_id, label="M1", role="mother", plant_count=40, **WINDOW)
    preview = parent_shortfall_preview(store, block_id, additional_plants=50)
    assert preview["standing_plants"] == 40
    assert preview["roles_present"] is False
    # Plants alone cannot fix a missing father role.
    assert preview["would_be_adequate"] is False
    assert preview["plants_still_needed_for_minimum"] == 0


def test_all_checklist_phases_and_methods(store: Store) -> None:
    for phase in (
        "planning",
        "parent_selection",
        "establishment",
        "isolation",
        "flowering_watch",
        "emasculation",
        "bagging",
        "pollination",
        "cage_management",
        "distance_isolation",
        "seed_set",
        "harvest",
        "cancellation",
        "waivers",
        "record_keeping",
        "training",
        "safety",
        "season_planning",
    ):
        payload = checklist(store, phase)
        assert payload["step_count"] == 8  # type: ignore[operator]
        steps = payload["steps"]
        assert [row["step"] for row in steps] == list(  # type: ignore[index,union-attr]
            range(1, len(steps) + 1)  # type: ignore[arg-type]
        )
    for method in ("cage", "bagging", "distance", "hand"):
        payload = method_guidance(store, method)
        assert len(payload["instructions"]) == 6  # type: ignore[arg-type]


def test_attention_flowering_ending(store: Store, seeded_ids: dict[str, int]) -> None:
    assert crossing_dashboard(store)["healthy"] is True
    block_id = make_block(store, seeded_ids["accession"])
    add_pair(store, block_id)
    isolate_block(store, block_id, isolated_date="2026-04-20")
    # Frozen clock 2022-06-01: windows ended 2022-05-31, still isolated.
    rows = attention_list(store)
    assert [(row["block_code"], row["check"]) for row in rows] == [("X-1", "flowering_ending")]
    assert rows[0]["severity"] == "high"
    dashboard = crossing_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["by_status"] == {"isolated": 1}


def test_unassessed_combination_rate_is_null(store: Store, seeded_ids: dict[str, int]) -> None:
    block_id = finished_block(store, seeded_ids["accession"])
    rows = seed_set_by_combination(store)
    assert len(rows) == 1 and rows[0]["seed_set_percent"] == 75.0
    second_id = make_block(store, seeded_ids["accession"], "X-2")
    add_pair(store, second_id)
    isolate_block(store, second_id, isolated_date="2026-04-20")
    begin_pollination(store, second_id)
    record_event(
        store,
        second_id,
        kind="pollination",
        event_date="2026-05-12",
        mother_label="M1",
        father_label="F1",
        flowers_treated=25,
    )
    rows = seed_set_by_combination(store)
    assert [row["block_code"] for row in rows] == ["X-1", "X-2"]
    assert rows[1]["seed_set_percent"] is None
    assert rows[1]["low_seed_set"] is False
    assert block_id != second_id
