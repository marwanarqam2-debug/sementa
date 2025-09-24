"""Energy reports, depth, guidance, and the energy CLI end to end."""

import pytest

from sementa import energy, energy_depth, energy_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_energy import make_generator, make_grid, make_solar, make_ups


def seed_store(store: Store) -> dict[str, int]:
    """Generator low on fuel and test-overdue; grid outage open; UPS due."""
    generator = make_generator(
        store,
        fuel_level_litres=200.0,  # below the 250 low level
        last_test_date="2026-04-20",  # due 2022-05-20, twelve days over
    )
    energy.record_load_reading(store, code="LOAD-G1", source_id=generator, load_kw=92.0)
    grid = make_grid(store)
    outage = energy.open_outage(
        store,
        code="OUT-G1",
        source_id=grid,
        event_date="2026-05-29",
        event_time="22:10",
        notes="feeder fault",
    )
    ups = make_ups(store)  # battery due 2022-07-01, inside window
    solar = make_solar(store)
    return {"generator": generator, "grid": grid, "outage": outage.id, "ups": ups, "solar": solar}


def test_outage_queue(store: Store) -> None:
    seed_store(store)
    queue = energy_reports.outage_queue(store)
    assert [row["code"] for row in queue] == ["OUT-G1"]
    assert queue[0]["age_days"] == 3 and queue[0]["stale"] is True
    assert queue[0]["source_code"] == "GRID-1"


def test_fuel_low_and_test_overdue(store: Store) -> None:
    seed_store(store)
    low = energy_reports.fuel_low_sources(store)
    assert [row["source_code"] for row in low] == ["GEN-1"]
    assert low[0]["cover_percent"] == 80.0 and low[0]["shortfall_litres"] == 50.0
    tests = energy_reports.test_overdue_queue(store)
    assert [row["source_code"] for row in tests] == ["GEN-1"]
    assert tests[0]["days_overdue"] == 12 and tests[0]["overdue"] is True
    assert tests[0]["never_tested"] is False
    with pytest.raises(ValidationError, match="within_days"):
        energy_reports.test_overdue_queue(store, within_days=-1)


def test_battery_due_queue(store: Store) -> None:
    ids = seed_store(store)
    queue = energy_reports.battery_due_queue(store)
    assert [row["source_code"] for row in queue] == ["UPS-1"]
    assert queue[0]["days_to_due"] == 30 and queue[0]["overdue"] is False
    assert energy_reports.battery_due_queue(store, within_days=7) == []
    energy.record_battery_replacement(store, code="BATT-1", source_id=ids["ups"])
    assert energy_reports.battery_due_queue(store) == []


def test_inventory_and_fuel_summary(store: Store) -> None:
    ids = seed_store(store)
    energy.record_fuel_delivery(
        store, code="FUEL-D1", source_id=ids["generator"], quantity_litres=300.0
    )
    inventory = energy_reports.resilience_inventory(store)
    zones = {row["served_zone"]: row for row in inventory["zones"]}
    assert zones["base_vault"]["generator"] == 1
    assert zones["base_vault"]["ups"] == 1
    assert zones["drying_room"]["live_sources"] == 0  # grid shape stable
    assert inventory["live_by_kind"]["grid"] == 1
    summary = energy_reports.fuel_summary(store)
    assert summary[0]["source_code"] == "GEN-1"
    assert summary[0]["delivered_litres"] == 300.0
    assert summary[0]["fuel_level_litres"] == 500.0
    assert summary[0]["fuel_low"] is False


def test_latest_loads(store: Store) -> None:
    seed_store(store)
    loads = {row["source_code"]: row for row in energy_reports.latest_load_readings(store)}
    assert loads["GEN-1"]["load_percent"] == 92.0
    assert loads["GEN-1"]["headroom_warning"] is True
    assert loads["GEN-1"]["overloaded"] is False
    # Never-read sources are named, not omitted.
    assert loads["SOL-1"]["latest_load_kw"] is None


def test_source_summary_and_dashboard(store: Store) -> None:
    ids = seed_store(store)
    summary = energy_reports.source_summary(store, ids["generator"])
    assert summary["fuel_low"] is True and summary["test_overdue_days"] == 12
    assert summary["latest_load_percent"] == 92.0
    dashboard = energy_reports.energy_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "outage" in attention and "fuel low" in attention
    assert "overdue" in attention and "battery" in attention
    assert dashboard["sources_by_kind"] == {"generator": 1, "grid": 1, "solar": 1, "ups": 1}


def test_dashboard_healthy_when_current(store: Store) -> None:
    generator = make_generator(store)
    energy.record_load_reading(store, code="LOAD-1", source_id=generator, load_kw=50.0)
    dashboard = energy_reports.energy_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store) -> None:
    ids = seed_store(store)
    briefing = energy_depth.briefing(store)
    assert briefing["open_outages"] == 1
    assert "outage" in str(briefing["reading"])
    generator_reading = energy_depth.source_briefing(store, ids["generator"])
    assert "fuel" in str(generator_reading["reading"])
    grid_reading = energy_depth.source_briefing(store, ids["grid"])
    assert "outage" in str(grid_reading["reading"])
    solar_reading = energy_depth.source_briefing(store, ids["solar"])
    assert "clocks current" in str(solar_reading["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_store(store)
    quality = energy_depth.source_quality(store, ids["generator"])
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "overdue" in findings and "fuel" in findings
    assert float(str(quality["score"])) < 75.0
    portfolio = energy_depth.portfolio_quality(store)
    assert portfolio[0]["score"] == min(float(str(r["score"])) for r in portfolio)
    assert {row["source_code"] for row in portfolio} == {"GEN-1", "GRID-1", "UPS-1", "SOL-1"}


def test_previews_share_blockers(store: Store) -> None:
    ids = seed_store(store)
    delivery = energy_depth.fuel_delivery_preview(store, ids["generator"], quantity_litres=900.0)
    assert delivery["ready"] is False and delivery["level_after_litres"] is None
    assert "headroom" in " ".join(delivery["blockers"])  # type: ignore[arg-type]
    ok = energy_depth.fuel_delivery_preview(store, ids["generator"], quantity_litres=100.0)
    assert ok["ready"] is True and ok["level_after_litres"] == 300.0
    draw = energy_depth.fuel_use_preview(store, ids["generator"], quantity_litres=200.0)
    assert draw["ready"] is True and draw["would_empty"] is True
    close = energy_depth.outage_close_preview(store, ids["outage"])
    assert close["ready"] is False
    blockers = " ".join(close["blockers"])  # type: ignore[arg-type]
    assert "cause is required" in blockers and "restored_time" in blockers
    ready = energy_depth.outage_close_preview(
        store, ids["outage"], cause="grid_failure", restored_time="06:00"
    )
    assert ready["ready"] is True and ready["restored_date"] == "2026-06-01"


def test_guidance_and_methods(store: Store) -> None:
    checklist = energy_depth.checklist(store, "generator_testing")
    assert checklist["step_count"] == 40
    with pytest.raises(ValidationError, match="phase"):
        energy_depth.checklist(store, "napping")
    glossary = energy_depth.glossary(store)
    assert len(glossary["terms"]) == 120  # type: ignore[arg-type]
    faq = energy_depth.frequently_asked(store)
    assert len(faq["questions"]) == 48  # type: ignore[arg-type]
    methods = energy_depth.method_notes(store)
    assert methods["test_interval_days"] == 30
    assert methods["battery_warning_days"] == 90
