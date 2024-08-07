"""Pest management: traps, checks, treatments, and their reports."""

import datetime

import pytest

from conftest import make_chamber
from sementa import pest, pest_reports
from sementa.chambers import set_chamber_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_trap(store: Store, chamber_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="TRAP-1",
        chamber_id=chamber_id,
        trap_type="pheromone",
        target_pest="Sitophilus oryzae",
        position_label="door left, floor level",
        installed_date="2026-05-01",
        lure_expires_date="2026-08-01",
        notes="beside the intake door",
    )
    return pest.install_trap(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_treatment(store: Store, chamber_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="TRT-1",
        chamber_id=chamber_id,
        treatment_type="freezing",
        target_pest="Sitophilus oryzae",
        planned_date="2026-06-05",
        reason="escalated catch at the door trap",
    )
    return pest.plan_treatment(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def check(store: Store, trap_id: int, **kw: object) -> pest.TrapCheck:
    fields: dict[str, object] = dict(
        checker="storekeeper", catch_count=0, checked_date="2026-05-20"
    )
    return pest.record_check(store, trap_id, **{**fields, **kw})  # type: ignore[arg-type]


def test_install_trap_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    trap = pest.get_trap_by_code(store, "TRAP-1")
    assert trap.id == trap_id and trap.is_active and trap.uses_lure
    assert trap.as_dict()["installed_date"] == "2026-05-01"
    with pytest.raises(ValidationError, match="lure_expires_date"):
        make_trap(store, seeded_ids["chamber"], code="TRAP-2", lure_expires_date="2026-05-01")
    with pytest.raises(ValidationError, match="trap_type"):
        make_trap(store, seeded_ids["chamber"], code="TRAP-2", trap_type="bucket")
    with pytest.raises(ValidationError, match="in the future"):
        make_trap(store, seeded_ids["chamber"], code="TRAP-2", installed_date="2026-07-01")
    with pytest.raises(ValidationError, match="position_label"):
        make_trap(store, seeded_ids["chamber"], code="TRAP-2", position_label="  ")
    sticky = make_trap(
        store,
        seeded_ids["chamber"],
        code="TRAP-3",
        trap_type="sticky",
        lure_expires_date=None,
    )
    assert not pest.get_trap(store, sticky).uses_lure


def test_trap_refuses_decommissioned_chamber(store: Store) -> None:
    chamber_id = make_chamber(store, code="OLD-1")
    set_chamber_status(store, chamber_id, "decommissioned")
    with pytest.raises(RuleRefusedError, match="decommissioned"):
        make_trap(store, chamber_id)
    with pytest.raises(RuleRefusedError, match="decommissioned"):
        make_treatment(store, chamber_id)


def test_trap_accepts_maintenance_chamber(store: Store, seeded_ids: dict[str, int]) -> None:
    set_chamber_status(store, seeded_ids["chamber"], "maintenance")
    assert pest.get_trap(store, make_trap(store, seeded_ids["chamber"])).is_active
    assert pest.get_treatment(store, make_treatment(store, seeded_ids["chamber"])).is_open


def test_retire_and_lose_need_reasons(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    with pytest.raises(ValidationError, match="reason"):
        pest.retire_trap(store, trap_id, reason="")
    retired = pest.retire_trap(store, trap_id, reason="card water-damaged")
    assert retired.status == "retired" and retired.closed_reason == "card water-damaged"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pest.lose_trap(store, trap_id, reason="also gone")
    other = make_trap(store, seeded_ids["chamber"], code="TRAP-2")
    lost = pest.lose_trap(store, other, reason="empty hook at door left")
    assert lost.status == "lost" and not lost.is_active


def test_check_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    reading = check(store, trap_id, catch_count=3, species_identified="Sitophilus oryzae")
    assert reading.catch_count == 3 and not reading.blank and not reading.escalates
    with pytest.raises(ValidationError, match="predates"):
        check(store, trap_id, checked_date="2026-04-30")
    with pytest.raises(ValidationError, match="in the future"):
        check(store, trap_id, checked_date="2026-06-02")
    with pytest.raises(ValidationError, match="catch_count"):
        check(store, trap_id, catch_count=-1)
    with pytest.raises(ValidationError, match="checker"):
        check(store, trap_id, checker=" ")
    with pytest.raises(ValidationError, match="action"):
        check(store, trap_id, action="ignore")
    pest.retire_trap(store, trap_id, reason="replaced")
    with pytest.raises(RuleRefusedError, match="only active traps"):
        check(store, trap_id)


def test_escalation_catch_is_recorded_not_refused(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    reading = check(store, trap_id, catch_count=14, action="escalate")
    assert reading.escalates and reading.action == "escalate"
    assert [row["trap_code"] for row in pest_reports.escalated_traps(store)] == ["TRAP-1"]
    check(store, trap_id, catch_count=1, checked_date="2026-05-27")
    assert pest_reports.escalated_traps(store) == []


def test_replace_lure_rides_on_check(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    with pytest.raises(ValidationError, match="needs lure_expires_date"):
        check(store, trap_id, action="replace_lure")
    with pytest.raises(ValidationError, match="only applies"):
        check(store, trap_id, lure_expires_date="2026-11-01")
    with pytest.raises(ValidationError, match="must fall after checked_date"):
        check(store, trap_id, action="replace_lure", lure_expires_date="2026-05-20")
    check(store, trap_id, action="replace_lure", lure_expires_date="2026-11-01")
    trap = pest.get_trap(store, trap_id)
    assert trap.lure_expires_date == datetime.date(2026, 11, 1) and trap.is_active


def test_retire_trap_action_closes_with_reason(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    with pytest.raises(ValidationError, match="reason"):
        check(store, trap_id, action="retire_trap")
    check(store, trap_id, action="retire_trap", notes="glue card ruined by leak")
    trap = pest.get_trap(store, trap_id)
    assert trap.status == "retired" and trap.closed_reason == "glue card ruined by leak"
    other = make_trap(store, seeded_ids["chamber"], code="TRAP-2")
    with pytest.raises(ValidationError, match="only applies"):
        check(store, other, reason="stray reason")


def test_latest_check_and_listing(store: Store, seeded_ids: dict[str, int]) -> None:
    trap_id = make_trap(store, seeded_ids["chamber"])
    assert pest.latest_check(store, trap_id) is None
    check(store, trap_id, catch_count=2)
    check(store, trap_id, catch_count=6, checked_date="2026-05-27")
    latest = pest.latest_check(store, trap_id)
    assert latest is not None and latest.catch_count == 6
    assert [row.catch_count for row in pest.list_checks(store, trap_id)] == [6, 2]
    assert [row.code for row in pest.list_traps(store, status="active")] == ["TRAP-1"]
    with pytest.raises(ValidationError, match="status"):
        pest.list_traps(store, status="sleeping")


def test_infestation_levels(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    assert pest.chamber_infestation_level(store, chamber_id)["level"] == "unmonitored"
    trap_id = make_trap(store, chamber_id)
    assert pest.chamber_infestation_level(store, chamber_id)["level"] == "unmonitored"
    check(store, trap_id, catch_count=0)
    assert pest.chamber_infestation_level(store, chamber_id)["level"] == "clear"
    check(store, trap_id, catch_count=2, checked_date="2026-05-24")
    assert pest.chamber_infestation_level(store, chamber_id)["level"] == "low"
    check(store, trap_id, catch_count=7, checked_date="2026-05-27")
    level = pest.chamber_infestation_level(store, chamber_id)
    assert level["level"] == "watch" and level["worst_latest_catch"] == 7
    check(store, trap_id, catch_count=11, checked_date="2026-05-30")
    assert pest.chamber_infestation_level(store, chamber_id)["level"] == "escalated"


def test_plan_treatment_rules(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    treatment = pest.get_treatment(store, make_treatment(store, chamber_id))
    assert treatment.status == "planned" and treatment.operator == ""
    with pytest.raises(ValidationError, match="named operator"):
        make_treatment(store, chamber_id, code="TRT-2", treatment_type="fumigation")
    with pytest.raises(ValidationError, match="named operator"):
        make_treatment(store, chamber_id, code="TRT-2", treatment_type="anoxia")
    gassed = make_treatment(
        store, chamber_id, code="TRT-2", treatment_type="fumigation", operator="licensed firm"
    )
    assert pest.get_treatment_by_code(store, "TRT-2").id == gassed
    with pytest.raises(ValidationError, match="reason"):
        make_treatment(store, chamber_id, code="TRT-3", reason="")
    with pytest.raises(ValidationError, match="treatment_type"):
        make_treatment(store, chamber_id, code="TRT-3", treatment_type="fire")


def test_treatment_lifecycle_and_clearance(store: Store, seeded_ids: dict[str, int]) -> None:
    treatment_id = make_treatment(store, seeded_ids["chamber"], planned_date="2026-05-25")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pest.complete_treatment(store, treatment_id, clearance_date="2026-06-10")
    with pytest.raises(ValidationError, match="predates"):
        pest.start_treatment(store, treatment_id, started_date="2026-05-24")
    running = pest.start_treatment(store, treatment_id, started_date="2026-05-26")
    assert running.is_running and running.started_date == datetime.date(2026, 5, 26)
    with pytest.raises(ValidationError, match="predates"):
        pest.complete_treatment(
            store, treatment_id, completed_date="2026-05-25", clearance_date="2026-06-01"
        )
    with pytest.raises(ValidationError, match="predates"):
        pest.complete_treatment(
            store, treatment_id, completed_date="2026-05-30", clearance_date="2026-05-29"
        )
    done = pest.complete_treatment(
        store, treatment_id, completed_date="2026-05-30", clearance_date="2026-06-03"
    )
    assert done.status == "completed" and done.airing_days == 4 and not done.is_open
    history = pest_reports.treatment_history(store, seeded_ids["chamber"])
    assert history["seed_may_return"] is False
    assert history["clearance_pending_until"] == "2026-06-03"
    later = pest_reports.treatment_history(
        store, seeded_ids["chamber"], today=datetime.date(2026, 6, 3)
    )
    assert later["seed_may_return"] is True


def test_one_running_treatment_per_chamber(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    first = make_treatment(store, chamber_id, planned_date="2026-05-25")
    second = make_treatment(
        store, chamber_id, code="TRT-2", treatment_type="cleaning", planned_date="2026-05-25"
    )
    pest.start_treatment(store, first, started_date="2026-05-26")
    assert pest.running_treatment(store, chamber_id).code == "TRT-1"  # type: ignore[union-attr]
    with pytest.raises(ConflictError, match="one chamber, one treatment"):
        pest.start_treatment(store, second, started_date="2026-05-27")
    other_chamber = make_chamber(
        store, code="ACT-1", chamber_type="active", temperature_c=5.0, relative_humidity=30.0
    )
    elsewhere = make_treatment(store, other_chamber, code="TRT-3", planned_date="2026-05-25")
    assert pest.start_treatment(store, elsewhere, started_date="2026-05-27").is_running


def test_cancel_treatment(store: Store, seeded_ids: dict[str, int]) -> None:
    treatment_id = make_treatment(store, seeded_ids["chamber"])
    with pytest.raises(ValidationError, match="reason"):
        pest.cancel_treatment(store, treatment_id, reason=" ")
    cancelled = pest.cancel_treatment(store, treatment_id, reason="catch subsided")
    assert cancelled.status == "cancelled" and cancelled.closed_reason == "catch subsided"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        pest.start_treatment(store, treatment_id)
    running_id = make_treatment(
        store, seeded_ids["chamber"], code="TRT-2", planned_date="2026-05-25"
    )
    pest.start_treatment(store, running_id, started_date="2026-05-26")
    stopped = pest.cancel_treatment(store, running_id, reason="freezer fault")
    assert stopped.status == "cancelled" and stopped.started_date is not None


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
