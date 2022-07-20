"""Equipment registry: calibration clock, failure, due list, CLI."""

import datetime
import pathlib

import pytest

from conftest import run, run_json, run_ok_line, seed_cli_accession
from sementa import equipment, processing
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def _register(store: Store, **overrides: object) -> int:
    fields = dict(code="DRY-1", name="Dryer one", kind="dryer", calibration_interval_days=180)
    fields.update(overrides)
    return equipment.register_equipment(store, **fields).id  # type: ignore[arg-type]


def test_register_and_calibration_clock(store: Store) -> None:
    equipment_id = _register(store)
    status = equipment.calibration_status(store, equipment_id)
    assert status["state"] == "never_calibrated"
    calibration = equipment.record_calibration(
        store, equipment_id, calibrated_date="2026-01-01", performed_by="metrology"
    )
    assert calibration.next_due_date == datetime.date(2026, 6, 30)
    status = equipment.calibration_status(store, equipment_id)
    assert status["state"] == "due_soon" and status["days_until_due"] == 29
    due = equipment.calibration_due(store, within_days=90)
    assert [row["code"] for row in due] == ["DRY-1"]
    assert equipment.calibration_due(store, within_days=10) == []
    with pytest.raises(ValidationError):
        equipment.record_calibration(store, equipment_id, calibrated_date="2025-12-01")
    with pytest.raises(ValidationError):
        _register(store, code="DRY-2", kind="oven")


def test_failed_calibration_forces_maintenance(store: Store) -> None:
    equipment_id = _register(store)
    equipment.record_calibration(store, equipment_id, calibrated_date="2026-05-01", result="fail")
    assert equipment.get_equipment(store, equipment_id).status == "maintenance"
    equipment.set_equipment_status(store, equipment_id, "active", reason="repaired")
    assert equipment.get_equipment(store, equipment_id).status == "active"
    with pytest.raises(ValidationError):
        equipment.set_equipment_status(store, equipment_id, "retired")
    equipment.set_equipment_status(store, equipment_id, "retired", reason="scrapped")
    with pytest.raises(RuleRefusedError):
        equipment.record_calibration(store, equipment_id, calibrated_date="2026-05-02")
    assert equipment.calibration_due(store) == []


def test_dashboard_and_processing_match(store: Store, seeded_ids: dict[str, int]) -> None:
    equipment_id = _register(store)
    equipment.record_calibration(store, equipment_id, calibrated_date="2025-01-01")
    dashboard = equipment.equipment_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["by_kind"] == {"dryer": 1}
    assert "past calibration" in dashboard["attention"][0]
    processing.plan_batch(
        store,
        code="PRC-1",
        accession_id=seeded_ids["accession"],
        step="drying",
        planned_date="2026-05-20",
        input_seeds=1000,
        moisture_before=14.0,
        equipment="dryer one",
    )
    processing.plan_batch(
        store,
        code="PRC-2",
        accession_id=seeded_ids["accession"],
        step="cleaning",
        planned_date="2026-05-20",
        input_seeds=1000,
        purity_before=80.0,
        equipment="mystery-cleaner",
    )
    match = {row["recorded_name"]: row for row in equipment.processing_equipment_match(store)}
    assert match["dryer one"]["equipment_code"] == "DRY-1"
    assert match["mystery-cleaner"]["equipment_code"] is None
    history = equipment.equipment_history(store, equipment_id)[0]
    assert len(history["calibrations"]) == 1 and history["audit"]


def test_retired_equipment_refused_on_processing(store: Store, seeded_ids: dict[str, int]) -> None:
    equipment_id = _register(store)
    equipment.set_equipment_status(store, equipment_id, "retired", reason="scrapped")
    with pytest.raises(RuleRefusedError, match="retired"):
        processing.plan_batch(
            store,
            code="PRC-1",
            accession_id=seeded_ids["accession"],
            step="drying",
            planned_date="2026-05-20",
            input_seeds=1000,
            moisture_before=14.0,
            equipment="DRY-1",
        )
    batch = processing.plan_batch(
        store,
        code="PRC-2",
        accession_id=seeded_ids["accession"],
        step="drying",
        planned_date="2026-05-20",
        input_seeds=1000,
        moisture_before=14.0,
        equipment="unregistered-dryer",
    )
    assert batch.code == "PRC-2"


def test_equipment_cli_round_trip(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(tmp_path / "collection.db")
    seed_cli_accession(db)
    run_ok_line(
        db,
        "equipment register --code DRY-1 --name 'Dryer one' --kind dryer"
        " --calibration-interval-days 180",
    )
    assert run(db, "equipment", "due") == 1
    assert run(db, "equipment", "dashboard") == 1
    run_ok_line(
        db, "equipment calibrate 1 --calibrated-date 2022-05-01" " --performed-by metrology"
    )
    code, payload = run_json(db, capsys, "equipment", "calibration-status", "1")
    assert code == 0 and payload["next_due_date"] == "2026-10-28"
    assert run(db, "equipment", "dashboard") == 0
    code, payload = run_json(db, capsys, "equipment", "list")
    assert code == 0 and payload[0]["code"] == "DRY-1"
    code, payload = run_json(db, capsys, "equipment", "history", "1")
    assert code == 0 and len(payload[0]["calibrations"]) == 1


def test_sensor_coverage_and_forecast(store: Store, seeded_ids: dict[str, int]) -> None:
    coverage = equipment.chamber_sensor_coverage(store)
    assert coverage[0]["chamber_code"] == "BASE-1"
    assert coverage[0]["sensor_state"] == "no_sensor"
    sensor_id = _register(
        store,
        code="SEN-1",
        name="Base sensor",
        kind="chamber_sensor",
        chamber_id=seeded_ids["chamber"],
    )
    coverage = equipment.chamber_sensor_coverage(store)
    assert coverage[0]["sensor_state"] == "never_calibrated"
    equipment.record_calibration(store, sensor_id, calibrated_date="2026-01-01")
    coverage = equipment.chamber_sensor_coverage(store)
    assert coverage[0]["sensor_state"] == "current"
    assert coverage[0]["active_sensors"] == 1
    forecast = equipment.calibration_forecast(store, months=12)
    assert forecast[0]["kind"] == "chamber_sensor" and forecast[0]["items"] == 1


def test_maintenance_certificates_and_locations(store: Store) -> None:
    equipment_id = _register(store, location="processing room")
    equipment.record_calibration(
        store,
        equipment_id,
        calibrated_date="2026-05-01",
        result="fail",
        certificate_reference="CERT-2026-114",
    )
    maintenance = equipment.maintenance_items(store)
    assert maintenance[0]["code"] == "DRY-1" and maintenance[0]["last_result"] == "fail"
    certificates = equipment.calibration_certificates(store)
    assert certificates[0]["certificate_reference"] == "CERT-2026-114"
    assert certificates[0]["equipment_code"] == "DRY-1"
    locations = equipment.equipment_by_location(store)
    assert locations == [{"location": "processing room", "status": "maintenance", "items": 1}]


def test_outcomes_and_replacement_candidates(store: Store) -> None:
    equipment_id = _register(store, acquired_date="2014-03-01")
    for index, result in enumerate(("fail", "fail", "adjusted")):
        if index:
            equipment.set_equipment_status(store, equipment_id, "active", reason="retry")
        equipment.record_calibration(
            store, equipment_id, calibrated_date=f"2026-0{index + 1}-01", result=result
        )
    outcomes = {
        (row["kind"], row["result"]): row["calibrations"]
        for row in equipment.calibration_outcomes(store)
    }
    assert outcomes == {("dryer", "adjusted"): 1, ("dryer", "fail"): 2}
    candidates = equipment.replacement_candidates(store)
    assert candidates[0]["code"] == "DRY-1"
    assert "years old" in candidates[0]["reasons"]
    assert "2 failed calibrations" in candidates[0]["reasons"]
