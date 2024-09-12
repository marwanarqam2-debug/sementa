"""Pest reports: queues, hotspots, risk ranking, and coverage."""

from conftest import make_chamber
from sementa import pest, pest_reports
from sementa.store import Store
from test_pest import check, make_trap, make_treatment


def test_overdue_and_lure_queues(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    stale = make_trap(
        store, chamber_id, installed_date="2026-04-01", lure_expires_date="2026-05-20"
    )
    fresh = make_trap(
        store,
        chamber_id,
        code="TRAP-2",
        installed_date="2026-05-25",
        lure_expires_date="2026-06-10",
    )
    check(store, fresh, checked_date="2026-05-28")
    overdue = pest_reports.overdue_checks(store)
    assert [row["trap_code"] for row in overdue] == ["TRAP-1"]
    assert overdue[0]["never_checked"] is True and overdue[0]["days_overdue"] == 31
    lures = pest_reports.lure_expiry_queue(store)
    assert [row["trap_code"] for row in lures] == ["TRAP-1", "TRAP-2"]
    assert lures[0]["already_expired"] is True and lures[1]["days_to_expiry"] == 9
    assert pest_reports.lure_expiry_queue(store, within_days=0)[0]["trap_code"] == "TRAP-1"
    pest.retire_trap(store, stale, reason="replaced")
    assert pest_reports.overdue_checks(store) == []


def test_hotspots_trend_and_species(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    trap_id = make_trap(store, chamber_id, installed_date="2026-04-01")
    other_chamber = make_chamber(
        store, code="ACT-1", chamber_type="active", temperature_c=5.0, relative_humidity=30.0
    )
    other_trap = make_trap(store, other_chamber, code="TRAP-9")
    check(
        store,
        trap_id,
        catch_count=12,
        checked_date="2026-04-15",
        species_identified="Sitophilus oryzae",
    )
    check(
        store,
        trap_id,
        catch_count=4,
        checked_date="2026-05-20",
        species_identified="Sitophilus oryzae",
    )
    check(store, other_trap, catch_count=6, checked_date="2026-05-22")
    hotspots = pest_reports.catch_hotspots(store)
    assert hotspots[0]["chamber_code"] == "BASE-1"
    assert hotspots[0]["total_catch"] == 16
    assert hotspots[0]["mean_catch_per_check"] == 8.0
    assert hotspots[0]["escalated_checks"] == 1
    trend = pest_reports.catch_trend(store)
    assert [(row["month"], row["total_catch"]) for row in trend] == [
        ("2026-04", 12),
        ("2026-05", 10),
    ]
    tally = pest_reports.species_tally(store)
    assert tally[0]["species"] == "Sitophilus oryzae"
    assert tally[0]["attributed_catch"] == 16 and tally[0]["chambers"] == 1
    assert tally[-1]["species"] == "(unidentified)"


def test_risk_ranking_counts_blindness(store: Store, seeded_ids: dict[str, int]) -> None:
    watched = seeded_ids["chamber"]
    trap_id = make_trap(store, watched)
    check(store, trap_id, catch_count=0, checked_date="2026-05-28")
    blind = make_chamber(
        store, code="ACT-1", chamber_type="active", temperature_c=5.0, relative_humidity=30.0
    )
    ranking = pest_reports.chamber_risk_ranking(store)
    assert ranking[0]["chamber_id"] == blind
    assert "no active trap" in str(ranking[0]["findings"])
    assert ranking[-1]["chamber_code"] == "BASE-1"
    assert ranking[-1]["risk_score"] == 0
    check(store, trap_id, catch_count=15, checked_date="2026-05-30")
    assert pest_reports.chamber_risk_ranking(store)[0]["chamber_code"] == "BASE-1"


def test_dashboard_names_occupied_chamber(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    trap_id = make_trap(store, chamber_id)
    check(store, trap_id, catch_count=0, checked_date="2026-05-28")
    assert pest_reports.pest_dashboard(store)["healthy"] is True
    treatment_id = make_treatment(store, chamber_id, planned_date="2026-05-25")
    pest.start_treatment(store, treatment_id, started_date="2026-05-26")
    dashboard = pest_reports.pest_dashboard(store)
    assert dashboard["healthy"] is False
    occupied = dashboard["chambers_under_treatment"]
    assert occupied[0]["chamber_code"] == "BASE-1"  # type: ignore[index]
    assert occupied[0]["treatment_code"] == "TRT-1"  # type: ignore[index]
    lines = dashboard["attention"]
    assert any("under treatment" in line for line in lines)  # type: ignore[union-attr]


def test_dashboard_flags_late_plan(store: Store, seeded_ids: dict[str, int]) -> None:
    make_treatment(store, seeded_ids["chamber"], planned_date="2026-05-20")
    dashboard = pest_reports.pest_dashboard(store)
    assert dashboard["healthy"] is False
    lines = dashboard["attention"]
    assert any("past their planned date" in line for line in lines)  # type: ignore[union-attr]
    assert dashboard["treatments_by_status"] == {"planned": 1}


def test_coverage_by_chamber_type(store: Store, seeded_ids: dict[str, int]) -> None:
    """Monitored means read inside the interval, grouped by type."""
    base_id = seeded_ids["chamber"]
    trap_id = make_trap(store, base_id)
    check(store, trap_id, catch_count=1, checked_date="2026-05-28")
    drying_id = make_chamber(
        store, code="DRY-1", chamber_type="drying", temperature_c=20.0, relative_humidity=20.0
    )
    make_trap(store, drying_id, code="TRAP-2", trap_type="sticky", lure_expires_date=None)
    rows = pest_reports.coverage_by_chamber_type(store)
    by_type = {str(row["chamber_type"]): row for row in rows}
    assert by_type["base"]["monitored_chambers"] == 1
    assert by_type["base"]["monitored_share_percent"] == 100.0
    assert by_type["base"]["traps_per_chamber"] == 1.0
    assert by_type["base"]["unmonitored_codes"] == []
    # Installed but never read: furniture, not surveillance.
    assert by_type["drying"]["monitored_chambers"] == 0
    assert by_type["drying"]["unmonitored_codes"] == ["DRY-1"]
    assert rows[0]["chamber_type"] == "drying"  # thinnest coverage first


def test_trap_age_profile_bands(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"], installed_date="2025-01-01")
    check(store, trap_id, catch_count=12, checked_date="2026-05-30")
    make_trap(store, seeded_ids["chamber"], code="TRAP-2", installed_date="2026-05-20")
    payload = pest_reports.trap_age_profile(store)
    assert payload["active_traps"] == 2
    bands = payload["bands"]  # type: ignore[assignment]
    assert bands["one_to_three_years"]["escalated_latest"] == 1
    assert bands["under_90_days"]["never_read"] == 1
    assert bands["under_90_days"]["never_read_share_percent"] == 100.0
