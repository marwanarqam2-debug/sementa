"""Seed processing: step-aware completion, queue, moisture risks, CLI."""

import pathlib

import pytest

from conftest import run, run_json, run_ok_line
from sementa import processing
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def _plan(store: Store, seeded_ids: dict[str, int], **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code="PRC-1",
        accession_id=seeded_ids["accession"],
        step="drying",
        planned_date="2026-05-20",
        input_seeds=5000,
        moisture_before=14.0,
    )
    fields.update(overrides)
    return processing.plan_batch(store, **fields).id  # type: ignore[arg-type]


def test_drying_lifecycle_and_target(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, lot_id=seeded_ids["lot"])
    batch = processing.get_batch(store, batch_id)
    assert batch.status == "planned" and batch.yield_percent is None
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, moisture_after=7.0)
    processing.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id)
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, moisture_after=15.0)
    done = processing.complete_batch(
        store, batch_id, output_seeds=4900, moisture_after=6.5, completed_date="2026-05-25"
    )
    assert done.status == "completed" and done.yield_percent == 98.0
    assert done.moisture_change == -7.5 and done.meets_drying_target is True
    assert processing.moisture_risks(store) == []


def test_cleaning_requires_output_and_purity_gain(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, step="cleaning", moisture_before=None, purity_before=82.0)
    processing.start_batch(store, batch_id)
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id, purity_after=97.0)
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id, output_seeds=6000, purity_after=97.0)
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, output_seeds=4200, purity_after=80.0)
    done = processing.complete_batch(store, batch_id, output_seeds=4200, purity_after=97.5)
    assert done.purity_gain == 15.5 and done.meets_drying_target is None
    yields = processing.step_yields(store)
    assert yields[0]["step"] == "cleaning" and yields[0]["yield_percent"] == 84.0


def test_plan_validation_and_failure(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, step="polishing")
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, input_seeds=0)
    batch_id = _plan(store, seeded_ids)
    failed = processing.fail_batch(store, batch_id, reason="dryer fault")
    assert failed.status == "failed" and failed.failure_reason == "dryer fault"
    assert failed.started_date is not None
    with pytest.raises(RuleRefusedError):
        processing.start_batch(store, batch_id)
    assert [b.code for b in processing.list_batches(store, status="failed")] == ["PRC-1"]


def test_queue_dashboard_and_moisture_risk(store: Store, seeded_ids: dict[str, int]) -> None:
    _plan(store, seeded_ids, planned_date="2026-05-01")
    queue = processing.processing_queue(store)
    assert queue[0]["overdue"] is True and queue[0]["days_waiting"] == 31
    dashboard = processing.processing_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["overdue_count"] == 1
    assert len(dashboard["moisture_risks"]) == 1
    assert dashboard["moisture_risks"][0]["lot_code"] == "LOT-1"
    assert len(dashboard["attention"]) == 2


def test_processing_cli_round_trip(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(tmp_path / "collection.db")
    run_ok_line(
        db,
        "taxon add --genus Triticum --species aestivum --family Poaceae"
        " --storage-behaviour orthodox",
    )
    run_ok_line(
        db,
        "donor add --code DNR-1 --name Institute --type institution" " --agreement-status signed",
    )
    run_ok_line(
        db,
        "accession add --number ACC-0001 --taxon-id 1 --donor-id 1"
        " --acquisition-date 2022-01-15",
    )
    run_ok_line(
        db,
        "processing plan --code PRC-1 --accession-id 1 --step drying"
        " --planned-date 2020-01-01 --input-seeds 5000 --moisture-before 14",
    )
    assert run(db, "processing", "queue") == 1
    run_ok_line(db, "processing start 1 --started-date 2022-05-21")
    run_ok_line(
        db,
        "processing complete 1 --output-seeds 4900 --moisture-after 6.5"
        " --completed-date 2022-05-25",
    )
    code, payload = run_json(db, capsys, "processing", "show", "1")
    assert code == 0 and payload["yield_percent"] == 98.0
    assert payload["meets_drying_target"] is True
    assert run(db, "processing", "dashboard") == 0
    code, payload = run_json(db, capsys, "processing", "yields")
    assert code == 0 and payload[0]["step"] == "drying"


def test_timeline_throughput_durations_and_history(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    batch_id = _plan(store, seeded_ids, operator="tech")
    processing.start_batch(store, batch_id, started_date="2026-05-21")
    processing.complete_batch(
        store, batch_id, output_seeds=4900, moisture_after=6.5, completed_date="2026-05-25"
    )
    timeline = processing.accession_timeline(store, seeded_ids["accession"])
    assert timeline["steps_completed"] == ["drying"]
    assert "cleaning" in timeline["steps_missing"]
    assert timeline["seed_in"] == 5000 and timeline["seed_out"] == 4900
    assert timeline["drying_target_met"] is True and timeline["latest_moisture"] == 6.5
    throughput = processing.operator_throughput(store)
    assert throughput[0]["operator"] == "tech" and throughput[0]["yield_percent"] == 98.0
    durations = processing.step_durations(store)
    assert durations[0]["avg_days_planned_to_done"] == 5.0
    assert durations[0]["avg_days_in_process"] == 4.0
    history = processing.batch_history(store, batch_id)
    assert [row["action"] for row in history] == [
        "processing.plan",
        "processing.start",
        "processing.complete",
    ]
