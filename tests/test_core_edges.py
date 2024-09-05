"""Core edge branches: soil, fleet, substrate, pest reports, documents.

The happy walks live in the domain test modules; these tests stop at
the gates those walks pass -- predating dates, wrong-status moves,
blocker lists naming every refusal at once, and report readings for
the trouble states. Makers are reused from the existing test modules
through module aliases; today is frozen at 2022-06-01 by conftest.
Direct row updates (``poke``) seed only states the public operations
refuse to create, committed at once so a later refusal's rollback
cannot quietly undo the seeding; each is commented at the call site.
"""

import datetime

import pytest

import test_documents as doc_tests
import test_fleet as fleet_tests
import test_pest as pest_tests
import test_soil as soil_tests
import test_substrate as substrate_tests
from conftest import make_chamber, make_mission
from sementa import documents, documents_depth, fleet, pest_reports, soil, substrate
from sementa.chambers import set_chamber_status
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def poke(store: Store, sql: str, *params: object) -> None:
    """Seed one trouble-state row directly, committed at once."""
    store.execute(sql, params)
    store.connection.commit()


def verified_panel(store: Store, field_id: int, suffix: str, analysis: str) -> int:
    """One more verified panel for a field, at a stated analysis date."""
    sample_id = soil_tests.make_received_sample(store, field_id, code=f"SMP-{suffix}")
    batch_id = soil_tests.make_batch(store, code=f"BAT-{suffix}")
    soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    panel_id = soil_tests.make_panel(
        store, sample_id, batch_id, code=f"PNL-{suffix}", analysis_date=analysis
    )
    soil.complete_batch(store, batch_id, completed_date=max(analysis, "2026-05-11"))
    soil.verify_panel(store, panel_id, verified_by="pat", verified_date=max(analysis, "2026-05-12"))
    return panel_id


def test_soil_latest_panels_and_plan_approval_blockers(store: Store) -> None:
    field_id, _sample, _batch, panel_id = soil_tests.make_verified_panel(store)
    # A second panel analysed the same day: list order is by code, so
    # PNL-0 is read first and PNL-1 (lower id, same date) never
    # displaces it -- the tiebreak is the row id, not list position.
    tied_id = verified_panel(store, field_id, "0", "2026-05-10")
    latest = soil.latest_verified_panels(store)
    assert latest[field_id].id == tied_id and latest[field_id].id != panel_id
    plan_id = soil_tests.make_plan(store, panel_id)
    soil_tests.make_line(store, plan_id)
    soil.supersede_panel(store, panel_id, reason="rerun ordered")
    soil.cancel_plan(store, plan_id, reason="evidence superseded")
    rested = soil.rest_field(store, field_id)  # no note: nothing appended
    assert rested.status == "resting" and "resting:" not in rested.notes
    soil.retire_field(store, field_id, reason="sold for housing")
    blockers = soil.plan_approval_blockers(store, plan_id)
    assert any("only a draft approves" in item for item in blockers)
    assert any("only a verified panel" in item for item in blockers)
    assert any("no plan approves on it" in item for item in blockers)


def test_soil_sample_and_batch_date_and_status_gates(store: Store) -> None:
    field_id = soil_tests.make_field(store)
    sample_id = soil_tests.make_sample(store, field_id)
    with pytest.raises(ValidationError, match="predates sample"):
        soil.receive_sample(store, sample_id, received_date="2026-04-30")
    soil.receive_sample(store, sample_id, received_date="2026-05-03")
    batch_id = soil_tests.make_batch(store)
    row_id = soil.add_sample_to_batch(store, batch_id, sample_id=sample_id).id
    with pytest.raises(RuleRefusedError, match="already in batch"):
        soil.add_sample_to_batch(store, batch_id, sample_id=sample_id)
    collected_id = soil_tests.make_sample(store, field_id, code="SMP-2")
    with pytest.raises(RuleRefusedError, match="only a received sample"):
        soil.add_sample_to_batch(store, batch_id, sample_id=collected_id)
    with pytest.raises(ValidationError, match="predates batch"):
        soil.start_batch(store, batch_id, started_date="2026-05-04")
    soil.start_batch(store, batch_id, started_date="2026-05-06")
    other_id = soil_tests.make_received_sample(store, field_id, code="SMP-3")
    with pytest.raises(RuleRefusedError, match="samples join only a planned"):
        soil.add_sample_to_batch(store, batch_id, sample_id=other_id)
    with pytest.raises(RuleRefusedError, match="assignments change only while planned"):
        soil.remove_sample_from_batch(store, row_id, reason="wrong suite")
    with pytest.raises(ValidationError, match="predates sample"):
        soil_tests.make_panel(store, sample_id, batch_id, analysis_date="2026-04-30")
    soil_tests.make_panel(store, sample_id, batch_id)
    with pytest.raises(ValidationError, match="predates batch"):
        soil.complete_batch(store, batch_id, completed_date="2026-05-05")
    assert soil.complete_batch(store, batch_id, completed_date="2026-05-11").status == "completed"
    spare_id = soil_tests.make_batch(store, code="BAT-SPARE")
    cancelled = soil.cancel_batch(store, spare_id, reason="lab closed for audit")
    assert cancelled.status == "cancelled" and cancelled.closed_reason == "lab closed for audit"


def test_soil_failed_batch_releases_and_rejected_sample_is_skipped(store: Store) -> None:
    field_id = soil_tests.make_field(store)
    sample_id = soil_tests.make_received_sample(store, field_id)
    first_id = soil_tests.make_batch(store)
    soil.add_sample_to_batch(store, first_id, sample_id=sample_id)
    soil.start_batch(store, first_id, started_date="2026-05-06")
    soil.fail_batch(store, first_id, reason="extractor fault")
    assert soil.get_sample(store, sample_id).status == "received"
    # The failed assignment still stands in the sample's history; it is
    # closed, so it does not hold the sample out of a fresh batch.
    second_id = soil_tests.make_batch(store, code="BAT-2")
    soil.add_sample_to_batch(store, second_id, sample_id=sample_id)
    doomed_id = soil_tests.make_received_sample(store, field_id, code="SMP-DOOMED")
    soil.add_sample_to_batch(store, second_id, sample_id=doomed_id)
    soil.reject_sample(store, doomed_id, reason="bag split in transit")
    soil.start_batch(store, second_id, started_date="2026-05-06")
    assert soil.get_sample(store, sample_id).status == "in_analysis"
    assert soil.get_sample(store, doomed_id).status == "rejected"  # never moved
    soil.fail_batch(store, second_id, reason="second extractor fault")
    assert soil.get_sample(store, sample_id).status == "received"
    assert soil.get_sample(store, doomed_id).status == "rejected"


def test_soil_plan_lines_application_and_verification_gates(store: Store) -> None:
    field_id, _sample, _batch, panel_id = soil_tests.make_verified_panel(store)
    plan_id = soil_tests.make_plan(store, panel_id)
    line_id = soil_tests.make_line(store, plan_id)
    assert soil.remove_line(store, line_id).id == plan_id
    assert soil.plan_lines(store, plan_id) == []
    soil_tests.make_line(store, plan_id)
    with pytest.raises(RuleRefusedError, match="only an applied plan verifies"):
        soil.verify_plan(store, plan_id, verification_panel_id=panel_id)
    soil.approve_plan(store, plan_id)
    with pytest.raises(RuleRefusedError, match="lines change only in draft"):
        soil_tests.make_line(store, plan_id, amendment_kind="compost", target_analyte="structure")
    with pytest.raises(ValidationError, match="predates plan"):
        soil.apply_plan(store, plan_id, actual_cost_cents=90000, applied_date="2026-05-14")
    applied = soil.apply_plan(
        store, plan_id, actual_cost_cents=90000, applied_date="2026-05-16", notes="spread at dawn"
    )
    assert "applied: spread at dawn" in applied.notes
    neighbour_id = soil_tests.make_field(store, code="FLD-2", name="South field")
    neighbour_panel = verified_panel(store, neighbour_id, "NB", "2026-05-20")
    with pytest.raises(RuleRefusedError, match="describes field FLD-2"):
        soil.verify_plan(store, plan_id, verification_panel_id=neighbour_panel)
    with pytest.raises(RuleRefusedError, match="does not describe field"):
        soil_tests.make_schedule(store, field_id, basis_panel_id=neighbour_panel)


def test_soil_schedule_completion_gates_and_cancel(store: Store) -> None:
    field_id = soil_tests.make_field(store)
    schedule_id = soil_tests.make_schedule(store, field_id)
    neighbour_id = soil_tests.make_field(store, code="FLD-2", name="South field")
    stranger_id = soil_tests.make_sample(store, neighbour_id, code="SMP-NB")
    with pytest.raises(RuleRefusedError, match="from another field"):
        soil.complete_schedule(store, schedule_id, sample_id=stranger_id)
    rejected_id = soil_tests.make_sample(store, field_id, code="SMP-REJ")
    soil.reject_sample(store, rejected_id, reason="unlabelled bag")
    with pytest.raises(RuleRefusedError, match="discharges nothing"):
        soil.complete_schedule(store, schedule_id, sample_id=rejected_id)
    fresh_id = soil_tests.make_sample(store, field_id, code="SMP-FRESH", sampled_date="2026-05-20")
    with pytest.raises(ValidationError, match=r"completion .* predates sample"):
        soil.complete_schedule(
            store, schedule_id, sample_id=fresh_id, today=datetime.date(2026, 5, 19)
        )
    cancelled = soil.cancel_schedule(store, schedule_id, reason="field rested a year")
    assert cancelled.status == "cancelled" and cancelled.closed_reason == "field rested a year"


def test_fleet_derived_figures_and_blocker_lists(store: Store) -> None:
    vehicle_id, driver_id = fleet_tests.make_ready(store)
    trip_id = fleet_tests.make_trip(store, vehicle_id, driver_id)
    trip = fleet.get_trip(store, trip_id)
    assert trip.covers(datetime.date(2026, 6, 1)) and trip.covers(datetime.date(2026, 6, 3))
    assert not trip.covers(datetime.date(2026, 6, 4))
    fuel_id = fleet_tests.make_fuel(store, vehicle_id, total_cost="0.00")
    assert fleet.get_fuel_log(store, fuel_id).cost_per_litre_cents is None
    job_id = fleet_tests.make_job(store, vehicle_id)
    assert fleet.get_job(store, job_id).priority_rank >= 0
    started = fleet.start_job(store, job_id)  # no workshop named yet
    assert started.status == "in_progress" and started.workshop == ""
    with pytest.raises(ValueError, match="needs a vehicle_id or a driver_id"):
        fleet.overlapping_trips(store, start_date=TODAY, end_date=TODAY)
    with pytest.raises(ValueError, match="unknown trip stage"):
        fleet.trip_blockers(store, vehicle_id, driver_id, TODAY, TODAY, stage="teleport")
    retired_id = fleet_tests.make_vehicle(store, code="VEH-OLD")
    fleet.retire_vehicle(store, retired_id, reason="frame cracked")
    blockers = fleet.trip_blockers(store, retired_id, driver_id, TODAY, TODAY)
    assert any("retired vehicles take no trips" in item for item in blockers)
    completion = fleet.completion_blockers(store, trip_id, None, None)
    assert any("only an in-progress trip" in item for item in completion)
    assert len(completion) == 2  # the unstated figures are named too
    fuel = fleet.fuel_blockers(store, retired_id, TODAY, 50000, 0.0)
    assert any("retired vehicles take no fuel" in item for item in fuel)
    assert len(fuel) == 2  # invalid litres stops the sequence check
    backdated = fleet.fuel_blockers(store, vehicle_id, datetime.date(2026, 5, 10), 50100, 10.0)
    assert any("above later fuel log FUEL-1" in item for item in backdated)


def test_fleet_consumption_part_fill_first_and_zero_distance(store: Store) -> None:
    vehicle_id, _driver_id = fleet_tests.make_ready(store)
    # A part fill before any full tank opens no segment; two full tanks
    # at one odometer reading measure no distance and are skipped.
    fleet_tests.make_fuel(
        store, vehicle_id, code="FUEL-P", fuel_date="2026-05-10", litres=10.0, full_tank=0
    )
    fleet_tests.make_fuel(store, vehicle_id, code="FUEL-A", fuel_date="2026-05-12")
    fleet_tests.make_fuel(store, vehicle_id, code="FUEL-B", fuel_date="2026-05-14", litres=5.0)
    fleet_tests.make_fuel(
        store, vehicle_id, code="FUEL-C", fuel_date="2026-05-20", odometer_km=50500, litres=50.0
    )
    segments = fleet.consumption_segments(store, vehicle_id)
    assert len(segments) == 1
    assert segments[0]["from_code"] == "FUEL-B" and segments[0]["distance_km"] == 500


def test_fleet_vehicle_trip_job_and_inspection_refusals(store: Store) -> None:
    with pytest.raises(ValidationError, match="predates last_service_date"):
        fleet_tests.make_vehicle(store, code="VEH-X", next_service_due_date="2025-12-31")
    vehicle_id, driver_id = fleet_tests.make_ready(store)
    mission_id = make_mission(store)
    trip_id = fleet_tests.make_trip(store, vehicle_id, driver_id, mission_id=mission_id)
    assert fleet.get_trip(store, trip_id).mission_id == mission_id
    fleet.approve_trip(store, trip_id, approved_by="coordinator")
    fleet.start_trip(store, trip_id, start_odometer_km=50000)
    with pytest.raises(RuleRefusedError, match="out on trip TRIP-1"):
        fleet.vehicle_maintenance(store, vehicle_id, reason="awaiting clutch")
    with pytest.raises(ValidationError, match="predates trip"):
        fleet.complete_trip(
            store,
            trip_id,
            end_odometer_km=50100,
            actual_driving_hours=5.0,
            completed_date="2026-05-31",
        )
    retired_id = fleet_tests.make_vehicle(store, code="VEH-OLD")
    fleet.retire_vehicle(store, retired_id, reason="frame cracked")
    with pytest.raises(RuleRefusedError, match="retired vehicles take no work"):
        fleet_tests.make_job(store, retired_id, code="JOB-OLD")
    with pytest.raises(ValidationError, match=r"due_date .* predates reported_date"):
        fleet_tests.make_job(store, vehicle_id, code="JOB-LATE", due_date="2026-05-01")
    job_id = fleet_tests.make_job(store, vehicle_id)
    with pytest.raises(RuleRefusedError, match="below job JOB-1 reported"):
        fleet.complete_job(store, job_id, completed_odometer_km=49999)
    with pytest.raises(ValidationError, match="predates job"):
        fleet.complete_job(store, job_id, completed_odometer_km=50100, completed_date="2026-05-27")
    done = fleet.complete_job(
        store, job_id, completed_odometer_km=50100, notes="pads and discs both done"
    )
    assert "pads and discs" in done.notes
    with pytest.raises(RuleRefusedError, match="retired vehicles are not inspected"):
        fleet_tests.make_inspection(store, retired_id, code="INSP-OLD")
    with pytest.raises(ValidationError, match="must fall after inspection_date"):
        fleet_tests.make_inspection(store, vehicle_id, code="INSP-X", expiry_date="2026-05-01")
    held_id = fleet_tests.make_vehicle(store, code="VEH-HELD")
    fleet.vehicle_maintenance(store, held_id, reason="awaiting clutch")
    fleet_tests.make_inspection(
        store, held_id, code="INSP-FAIL", result="fail", defects="brake line corroded"
    )
    held = fleet.get_vehicle(store, held_id)
    # Already held: the failed inspection does not restate the reason.
    assert held.status == "maintenance" and held.status_reason == "awaiting clutch"


def test_substrate_volume_blockers_and_lot_gates(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = substrate_tests.make_ready_batch(store)
    recipe_id = substrate.get_batch(store, batch_id).recipe_id
    mixing = substrate.mixing_blockers(store, recipe_id, 0.0, datetime.date(2026, 5, 20))
    assert len(mixing) == 1 and "volume_litres" in mixing[0]
    allocation = substrate.allocation_blockers(store, batch_id, 0.0, datetime.date(2026, 5, 19))
    assert any("predates batch" in item for item in allocation)
    assert any("volume_litres" in item for item in allocation)
    component = substrate.recipe_components(store, recipe_id)[0]
    with pytest.raises(RuleRefusedError, match="components change only in draft"):
        substrate.remove_component(store, component.id)
    lot_id = substrate_tests.make_lot(store, code="LOT-HELD", ingredient_kind="bark")
    substrate.quarantine_lot(store, lot_id, reason="bale soaked through")
    with pytest.raises(RuleRefusedError, match="only available or depleted"):
        substrate.record_lot_remaining(store, lot_id, remaining_volume_litres=10.0)
    # A quarantined lot counted empty underneath the hold: release
    # would promise air, so it refuses even though the hold is over.
    poke(
        store,
        "UPDATE substrate_ingredient_lots SET remaining_volume_litres = 0 WHERE id = ?",
        lot_id,
    )
    with pytest.raises(RuleRefusedError, match="holds nothing"):
        substrate.release_lot(store, lot_id)
    spare_id = substrate_tests.make_lot(store, code="LOT-SPARE", ingredient_kind="sand")
    retired = substrate.retire_lot(store, spare_id, reason="supplier recalled the grade")
    assert retired.status == "retired" and retired.status_reason == "supplier recalled the grade"


def test_substrate_mix_skips_sub_centilitre_remainder(store: Store) -> None:
    recipe_id, coir_id, _perlite_id = substrate_tests.make_stocked(store)
    substrate_tests.make_lot(store, code="LOT-COIR-2", volume_litres=1000.0)
    # A stock count leaves a remainder too small to draw at the
    # two-decimal precision batches record; mixing skips it and draws
    # the whole share from the next lot instead of booking 0.0 litres.
    poke(
        store,
        "UPDATE substrate_ingredient_lots SET remaining_volume_litres = 0.004 WHERE id = ?",
        coir_id,
    )
    batch_id = substrate_tests.make_batch(store, recipe_id)
    draws = substrate.batch_ingredients(store, batch_id)
    assert {row.ingredient_lot_id for row in draws} != {coir_id}
    assert sum(row.volume_litres for row in draws) == 500.0


def test_substrate_treatment_quality_and_allocation_date_gates(store: Store) -> None:
    _recipe, _coir, _perlite, batch_id = substrate_tests.make_ready_batch(store)
    with pytest.raises(ValidationError, match="predates batch"):
        substrate_tests.make_treatment(store, batch_id, code="TRT-EARLY", planned_date="2026-05-19")
    second_id = substrate_tests.make_treatment(store, batch_id, code="TRT-2")
    third_id = substrate_tests.make_treatment(store, batch_id, code="TRT-3")
    with pytest.raises(ValidationError, match="predates batch"):
        substrate.complete_treatment(
            store,
            second_id,
            temperature_c=75.0,
            duration_minutes=45,
            completed_date="2026-05-19",
        )
    substrate.complete_treatment(
        store, second_id, temperature_c=75.0, duration_minutes=45, notes="second pass for gnats"
    )
    assert substrate.get_batch(store, batch_id).status == "treated"
    run = substrate.get_treatment(store, second_id)
    assert "second pass for gnats" in run.notes
    # Completing again on an already-treated batch leaves it treated.
    substrate.complete_treatment(store, third_id, temperature_c=75.0, duration_minutes=45)
    assert substrate.get_batch(store, batch_id).status == "treated"
    with pytest.raises(ValidationError, match="predates batch"):
        substrate_tests.make_test(store, batch_id, code="QC-EARLY", test_date="2026-05-19")
    substrate_tests.make_test(store, batch_id, code="QC-2")
    assert substrate.get_batch(store, batch_id).status == "ready"
    # A passing retest on a ready batch confirms it; it does not move.
    substrate_tests.make_test(store, batch_id, code="QC-3", test_date="2026-05-24")
    assert substrate.get_batch(store, batch_id).status == "ready"
    allocation_id = substrate_tests.make_allocation(store, batch_id)
    with pytest.raises(ValidationError, match="predates allocation"):
        substrate.mark_allocation_used(store, allocation_id, used_date="2026-05-22")
    with pytest.raises(RuleRefusedError, match=r"expired .* use on .* is too late"):
        substrate.mark_allocation_used(
            store,
            allocation_id,
            used_date="2026-08-19",
            today=datetime.date(2026, 9, 1),
        )
    returned_id = substrate_tests.make_allocation(store, batch_id, code="ALC-2", volume_litres=50.0)
    with pytest.raises(ValidationError, match="predates allocation"):
        substrate.return_allocation(
            store, returned_id, reason="bench freed", returned_date="2026-05-22"
        )
    substrate.return_allocation(store, returned_id, reason="bench freed")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        substrate.mark_allocation_used(store, returned_id)
    cancelled_id = substrate_tests.make_allocation(
        store, batch_id, code="ALC-3", volume_litres=50.0
    )
    with pytest.raises(ValidationError, match="predates allocation"):
        substrate.cancel_allocation(
            store, cancelled_id, reason="trial dropped", cancelled_date="2026-05-22"
        )


def test_substrate_disposed_batch_takes_no_treatment(store: Store) -> None:
    recipe_id, _coir, _perlite = substrate_tests.make_stocked(store)
    batch_id = substrate_tests.make_batch(store, recipe_id, volume_litres=100.0)
    treatment_id = substrate_tests.make_treatment(store, batch_id)
    substrate.dispose_batch(store, batch_id, reason="mould throughout")
    with pytest.raises(RuleRefusedError, match="only a live batch"):
        substrate_tests.make_treatment(store, batch_id, code="TRT-LATE")
    with pytest.raises(RuleRefusedError, match="fail or cancel the run"):
        substrate.complete_treatment(store, treatment_id, temperature_c=75.0, duration_minutes=45)


def test_pest_reports_watch_low_unmonitored_and_age_bands(store: Store) -> None:
    watch_chamber = make_chamber(store, code="WATCH-1")
    watch_trap = pest_tests.make_trap(
        store,
        watch_chamber,
        code="TRAP-WATCH",
        installed_date="2026-04-01",
        lure_expires_date="2026-05-15",
    )
    pest_tests.check(
        store, watch_trap, catch_count=6, checked_date="2026-04-20", species_identified="Sitophilus"
    )
    low_chamber = make_chamber(store, code="LOW-1", chamber_type="active", temperature_c=5.0)
    low_trap = pest_tests.make_trap(
        store, low_chamber, code="TRAP-LOW", installed_date="2025-06-02"
    )
    pest_tests.check(
        store, low_trap, catch_count=2, checked_date="2026-05-27", species_identified="Sitophilus"
    )
    pest_tests.make_trap(
        store, low_chamber, code="TRAP-MID", installed_date="2024-06-01", lure_expires_date=None
    )
    blind_chamber = make_chamber(store, code="BLIND-1", chamber_type="active", temperature_c=5.0)
    pest_tests.make_trap(
        store,
        blind_chamber,
        code="TRAP-OLD",
        trap_type="sticky",
        lure_expires_date=None,
        installed_date="2022-01-01",
    )
    dead_chamber = make_chamber(store, code="DEAD-1")
    set_chamber_status(store, dead_chamber, "decommissioned")
    queue = pest_reports.lure_expiry_queue(store)
    assert [row["trap_code"] for row in queue] == ["TRAP-WATCH"]  # lureless traps skipped
    ranking = {row["chamber_code"]: row for row in pest_reports.chamber_risk_ranking(store)}
    assert "DEAD-1" not in ranking
    watch = ranking["WATCH-1"]
    assert watch["level"] == "watch" and watch["risk_score"] == 35
    findings = " ".join(str(item) for item in watch["findings"])  # type: ignore[union-attr]
    assert "watch band" in findings and "overdue checks" in findings
    assert "expired lures" in findings
    assert ranking["LOW-1"]["level"] == "low"
    blind = ranking["BLIND-1"]
    assert blind["level"] == "unmonitored"
    assert "never read" in " ".join(str(item) for item in blind["findings"])  # type: ignore[union-attr]
    coverage = pest_reports.coverage_by_chamber_type(store)
    assert sum(int(str(row["chambers"])) for row in coverage) == 3  # decommissioned excluded
    bands = pest_reports.trap_age_profile(store)["bands"]
    assert isinstance(bands, dict)
    assert bands["under_90_days"]["traps"] == 1
    assert bands["90_to_365_days"]["traps"] == 1
    assert bands["one_to_three_years"]["traps"] == 1
    assert bands["over_three_years"]["traps"] == 1
    tally = pest_reports.species_tally(store)
    assert [row["species"] for row in tally] == ["Sitophilus"]  # no unidentified catch


def test_documents_briefing_readings_and_document_states(store: Store) -> None:
    live_id = doc_tests.make_live(store, review_due_date="2026-06-20")
    reading = str(documents_depth.briefing(store)["reading"])
    assert "no signatures" in reading
    ack_id = doc_tests.sign(store, live_id, training_required=True)
    reading = str(documents_depth.briefing(store)["reading"])
    assert "still owe training" in reading
    documents.complete_training(store, ack_id, training_completed_date="2026-05-20")
    reading = str(documents_depth.briefing(store)["reading"])
    assert "fall due soon" in reading
    review_id = doc_tests.make_document(
        store, code="SOP-SAF-001", title="Chemical handling", area="safety"
    )
    documents.submit_document(store, review_id)
    briefing = documents_depth.document_briefing(store, review_id)
    assert str(briefing["reading"]).startswith("in review; blockers")
    successor_id = doc_tests.make_document(
        store, code="SOP-STO-002", version_label="4.0", supersedes_id=live_id
    )
    documents.submit_document(store, successor_id)
    documents.make_effective(
        store, successor_id, effective_date="2026-05-20", review_due_date="2027-05-20"
    )
    briefing = documents_depth.document_briefing(store, live_id)
    assert "superseded by SOP-STO-002" in str(briefing["reading"])
    withdrawn_id = doc_tests.make_document(
        store, code="FRM-001", title="Old packing form", doc_type="form"
    )
    documents.withdraw_document(store, withdrawn_id, reason="replaced by the packing screen")
    briefing = documents_depth.document_briefing(store, withdrawn_id)
    assert str(briefing["reading"]).startswith("withdrawn;")
