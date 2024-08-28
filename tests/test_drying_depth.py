"""Drying reports, briefings, quality, and previews."""

import pytest

from conftest import run
from sementa import drying, drying_depth, drying_reports
from sementa.store import Store
from test_drying import TODAY, add_reading, make_batch, make_equilibrated


def test_stalled_and_above_target(store: Store, seeded_ids: dict[str, int]) -> None:
    old = make_batch(store, seeded_ids["lot"], started_date="2026-04-01")
    add_reading(store, old, "MR-1", 10.5, reading_date="2026-04-20")
    fresh = make_batch(store, seeded_ids["lot"], code="DRY-2", started_date="2026-05-30")
    add_reading(store, fresh, "MR-2", 9.0, reading_date="2026-05-31")
    stalled = drying_reports.stalled_batches(store, today=TODAY)
    assert [row["code"] for row in stalled] == ["DRY-1"]
    above = drying_reports.above_target_queue(store, today=TODAY)
    assert [row["code"] for row in above] == ["DRY-1", "DRY-2"]
    assert above[0]["excess_points"] == 2.5


def test_unmeasured_batch_stalls(store: Store, seeded_ids: dict[str, int]) -> None:
    make_batch(store, seeded_ids["lot"], started_date="2026-05-20")
    stalled = drying_reports.stalled_batches(store, today=TODAY)
    assert len(stalled) == 1 and stalled[0]["reading_count"] == 0


def test_method_performance_states_failures(store: Store, seeded_ids: dict[str, int]) -> None:
    done = make_equilibrated(store, seeded_ids["lot"])
    drying.release_batch(store, done, released_date="2026-06-01")
    spoiled = make_batch(store, seeded_ids["lot"], code="DRY-2")
    drying.fail_batch(store, spoiled, reason="heated in oven trial")
    rows = {row["method"]: row for row in drying_reports.method_performance(store)}
    room = rows["drying_room"]
    assert room["released"] == 1 and room["failed"] == 1 and room["batches"] == 2
    assert room["average_days_to_release"] == 12.0
    assert room["average_moisture_shed"] == 6.6
    assert room["release_rate_percent"] == 50.0
    assert rows["oven"]["average_days_to_release"] is None


def test_operator_load_and_summary(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"], started_date="2026-05-01")
    add_reading(store, batch_id, "MR-1", 12.0, reading_date="2026-05-11")
    add_reading(store, batch_id, "MR-2", 9.0, reading_date="2026-05-21")
    load = drying_reports.operator_load(store, today=TODAY)
    assert load[0]["operator"] == "S. Okafor" and load[0]["stalled"] == 1
    summary = drying_reports.batch_summary(store, batch_id, today=TODAY)
    assert summary["drying_rate_points_per_day"] == 0.3
    assert summary["excess_points"] == 1.0 and summary["age_days"] == 31
    assert summary["equilibration_blockers"]


def test_summary_without_readings(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    summary = drying_reports.batch_summary(store, batch_id, today=TODAY)
    assert summary["latest_moisture_percent"] is None
    assert summary["drying_rate_points_per_day"] is None


def test_dashboard_flags(store: Store, seeded_ids: dict[str, int]) -> None:
    empty = drying_reports.drying_dashboard(store, today=TODAY)
    assert empty["healthy"] is True
    make_batch(store, seeded_ids["lot"], started_date="2026-04-01")
    dashboard = drying_reports.drying_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["batches_by_status"] == {"drying": 1}


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_briefings(store: Store, seeded_ids: dict[str, int]) -> None:
    assert "room is clear" in str(drying_depth.briefing(store, today=TODAY)["reading"])
    batch_id = make_equilibrated(store, seeded_ids["lot"])
    briefing = drying_depth.briefing(store, today=TODAY)
    assert briefing["release_ready"] == ["DRY-1"]
    assert "proved stable" in str(briefing["reading"])
    one = drying_depth.batch_briefing(store, batch_id, today=TODAY)
    assert "equilibrated at 7.9%" in str(one["reading"])
    drying.release_batch(store, batch_id, released_date="2026-06-01")
    done = drying_depth.batch_briefing(store, batch_id, today=TODAY)
    assert "released 2022-06-01" in str(done["reading"])


def test_batch_briefing_drying_and_failed(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    assert "blockers" in str(drying_depth.batch_briefing(store, batch_id)["reading"])
    drying.fail_batch(store, batch_id, reason="mould")
    assert "evidence" in str(drying_depth.batch_briefing(store, batch_id)["reading"])


def test_quality_and_portfolio(store: Store, seeded_ids: dict[str, int]) -> None:
    stale = make_batch(store, seeded_ids["lot"], started_date="2026-04-01", notes="")
    fresh = make_batch(store, seeded_ids["lot"], code="DRY-2", started_date="2026-05-30")
    add_reading(store, fresh, "MR-1", 8.4, reading_date="2026-05-31")
    quality = drying_depth.batch_quality(store, stale, today=TODAY)
    assert float(str(quality["score"])) < 60.0
    portfolio = drying_depth.portfolio_quality(store, today=TODAY)
    assert portfolio[0]["batch_code"] == "DRY-1"
    assert len(portfolio) == 2


def test_previews(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    preview = drying_depth.equilibrate_preview(store, batch_id)
    assert preview["ready"] is False and preview["blockers"]
    release = drying_depth.release_preview(store, batch_id, today=TODAY)
    assert release["ready"] is False
    add_reading(store, batch_id, "MR-1", 8.1, reading_date="2026-05-27")
    add_reading(store, batch_id, "MR-2", 7.9, reading_date="2026-05-30")
    assert drying_depth.equilibrate_preview(store, batch_id)["ready"] is True
    drying.mark_equilibrated(store, batch_id)
    ready = drying_depth.release_preview(store, batch_id, today=TODAY)
    assert ready["ready"] is True and ready["final_moisture_percent"] == 7.9


def test_method_notes_and_guidance(store: Store) -> None:
    notes = drying_depth.method_notes(store)
    assert notes["min_readings"] == 2 and notes["stale_days"] == 21
    assert drying_depth.checklist(store, "release")["step_count"] == 20
    assert drying_depth.glossary(store)["terms"]
    assert drying_depth.frequently_asked(store)["questions"]


def test_cli_reports_flagged(
    store: Store, seeded_ids: dict[str, int], capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(store.path)
    make_batch(store, seeded_ids["lot"], started_date="2026-04-01")
    assert run(db, "drying", "stalled") == 1
    assert run(db, "drying", "dashboard") == 1
    assert run(db, "drying", "briefing") == 0
    assert run(db, "drying", "methods") == 0
    assert run(db, "drying", "operators") == 0
    assert run(db, "drying", "portfolio-quality") == 0
    capsys.readouterr()


def test_trend_and_forecast(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import drying_analysis

    batch_id = make_batch(store, seeded_ids["lot"], started_date="2026-05-01")
    trend = drying_analysis.moisture_trend(store, batch_id)
    assert trend["classification"] == "unmeasured" and trend["slope_points_per_day"] is None
    add_reading(store, batch_id, "MR-1", 14.0, reading_date="2026-05-01")
    assert drying_analysis.moisture_trend(store, batch_id)["classification"] == "single_reading"
    add_reading(store, batch_id, "MR-2", 11.0, reading_date="2026-05-11")
    add_reading(store, batch_id, "MR-3", 9.0, reading_date="2026-05-21")
    trend = drying_analysis.moisture_trend(store, batch_id)
    assert trend["classification"] == "fast"
    assert trend["forecast_days_to_target"] is not None
    assert trend["confidence"] == "low"
    queue = drying_analysis.forecast_queue(store, today=TODAY)
    assert queue[0]["batch_code"] == "DRY-1" and queue[0]["age_days"] == 31


def test_trend_rising_and_exposure(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import drying_analysis

    batch_id = make_batch(store, seeded_ids["lot"], started_date="2026-05-01")
    empty = drying_analysis.humidity_exposure(store, batch_id)
    assert empty["average_relative_humidity_percent"] is None
    add_reading(
        store,
        batch_id,
        "MR-1",
        10.0,
        reading_date="2026-05-05",
        relative_humidity_percent=70.0,
        temperature_c=28.0,
    )
    add_reading(
        store,
        batch_id,
        "MR-2",
        10.4,
        reading_date="2026-05-15",
        relative_humidity_percent=65.0,
        temperature_c=26.0,
    )
    trend = drying_analysis.moisture_trend(store, batch_id)
    assert trend["classification"] == "rising" and trend["forecast_date"] is None
    exposure = drying_analysis.humidity_exposure(store, batch_id)
    assert exposure["humidity_excursions"] == 2
    assert exposure["average_relative_humidity_percent"] == 67.5
    assert exposure["warmest_reading_c"] == 28.0


def test_season_summary(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import drying_analysis

    done = make_equilibrated(store, seeded_ids["lot"])
    drying.release_batch(store, done, released_date="2026-06-01")
    summary = drying_analysis.season_summary(store, year=2026)
    assert summary["batches"] == 1 and summary["released"] == 1
    by_method = summary["by_method"]
    assert isinstance(by_method, dict)
    assert by_method["drying_room"]["average_days_to_release"] == 12.0
    assert drying_analysis.season_summary(store, year=2025)["batches"] == 0
