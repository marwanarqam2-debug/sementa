"""Processing reports and CLI: timeline, analytics, moisture risk.

Split from test_processing so lifecycle rules and reporting
surfaces each fit in one reading; shared helpers stay imported
from the lifecycle file.
"""

import pytest

from conftest import run, run_json, run_ok_line, seed_cli_accession
from sementa import processing, processing_reports
from sementa.store import Store
from test_processing import _plan


def complete_drying_cli(db: str, plan_line: str) -> None:
    """Plan, start, and complete one drying batch through the CLI."""
    run_ok_line(db, plan_line)
    run_ok_line(db, "processing start 1 --started-date 2022-05-21")
    run_ok_line(
        db,
        "processing complete 1 --output-seeds 4900 --moisture-after 6.5"
        " --completed-date 2022-05-25",
    )


def test_queue_dashboard_and_moisture_risk(store: Store, seeded_ids: dict[str, int]) -> None:
    _plan(store, seeded_ids, planned_date="2026-05-01")
    queue = processing.processing_queue(store)
    assert queue[0]["overdue"] is True and queue[0]["days_waiting"] == 31
    dashboard = processing_reports.processing_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["overdue_count"] == 1
    assert len(dashboard["moisture_risks"]) == 1
    assert dashboard["moisture_risks"][0]["lot_code"] == "LOT-1"
    assert len(dashboard["attention"]) == 2


def test_processing_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "processing plan --code PRC-1 --accession-id 1 --step drying"
        " --planned-date 2020-01-01 --input-seeds 5000 --moisture-before 14",
    )
    assert run(db, "processing", "queue") == 1
    run_ok_line(db, "processing start 1 --started-date 2022-05-21")
    run_ok_line(
        db,
        "processing complete 1 --output-seeds 4900"
        " --moisture-after 6.5 --completed-date 2022-05-25",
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
    timeline = processing_reports.accession_timeline(store, seeded_ids["accession"])
    assert timeline["steps_completed"] == ["drying"]
    assert "cleaning" in timeline["steps_missing"]
    assert timeline["seed_in"] == 5000 and timeline["seed_out"] == 4900
    assert timeline["drying_target_met"] is True and timeline["latest_moisture"] == 6.5
    throughput = processing_reports.operator_throughput(store)
    assert throughput[0]["operator"] == "tech" and throughput[0]["yield_percent"] == 98.0
    durations = processing_reports.step_durations(store)
    assert durations[0]["avg_days_planned_to_done"] == 5.0
    assert durations[0]["avg_days_in_process"] == 4.0
    history = processing_reports.batch_history(store, batch_id)
    assert [row["action"] for row in history] == [
        "processing.plan",
        "processing.start",
        "processing.complete",
    ]


def test_processing_cli_reports(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "processing plan --code PRC-9 --accession-id 1 --step cleaning"
        " --planned-date 2022-05-20 --input-seeds 8000 --purity-before 80"
        " --operator tech",
    )
    run_ok_line(db, "processing start 1 --started-date 2022-05-21")
    run_ok_line(
        db,
        "processing complete 1 --output-seeds 7000 --purity-after 98"
        " --completed-date 2022-05-22",
    )
    code, payload = run_json(db, capsys, "processing", "timeline", "1")
    assert code == 0 and payload["steps_completed"] == ["cleaning"]
    code, payload = run_json(db, capsys, "processing", "throughput")
    assert code == 0 and payload[0]["seed_out"] == 7000
    code, payload = run_json(db, capsys, "processing", "durations")
    assert code == 0 and payload[0]["avg_days_in_process"] == 1.0
    code, payload = run_json(db, capsys, "processing", "history", "1")
    assert code == 0 and len(payload) == 3
    assert run(db, "processing", "moisture-risks") == 0


def test_family_moisture_and_failure_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids)
    processing.start_batch(store, batch_id, started_date="2026-05-21")
    processing.complete_batch(
        store, batch_id, output_seeds=4900, moisture_after=6.5, completed_date="2026-05-25"
    )
    failed_id = _plan(
        store, seeded_ids, code="PRC-2", step="cleaning", moisture_before=None, purity_before=80.0
    )
    processing.fail_batch(store, failed_id, reason="screen torn")
    families = processing_reports.family_processing(store)
    assert families[0]["family"] == "Poaceae" and families[0]["yield_percent"] == 98.0
    trend = processing_reports.moisture_trend(store)
    assert trend[0]["month"] == "2026-05" and trend[0]["at_target"] == 1
    failures = processing_reports.failure_summary(store)
    assert failures["failed_total"] == 1 and failures["by_step"] == {"cleaning": 1}
    assert failures["failures"][0]["failure_reason"] == "screen torn"


def test_equipment_and_step_matrix(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, equipment="dryer-1")
    processing.start_batch(store, batch_id)
    processing.complete_batch(store, batch_id, output_seeds=4900, moisture_after=6.5)
    equipment = processing_reports.equipment_utilization(store)
    assert equipment[0]["equipment"] == "dryer-1" and equipment[0]["completed"] == 1
    matrix = processing_reports.step_matrix(store)
    assert matrix["accessions_by_step"]["drying"] == 1
    assert matrix["accessions_by_step"]["cleaning"] == 0
    assert matrix["live_accessions"] == 1
    assert matrix["with_completed_processing"] == 1


def test_processing_cli_analytics(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    complete_drying_cli(
        db,
        "processing plan --code PRC-7 --accession-id 1 --step drying"
        " --planned-date 2022-05-20 --input-seeds 5000 --moisture-before 14"
        " --equipment dryer-1 --operator tech",
    )
    for command, key in (
        ("families", "family"),
        ("equipment", "equipment"),
        ("moisture-trend", "month"),
        ("matrix", "live_accessions"),
    ):
        code, payload = run_json(db, capsys, "processing", command)
        assert code == 0, command
        row = payload[0] if isinstance(payload, list) else payload
        assert key in row, command
    code, payload = run_json(db, capsys, "processing", "next-step", "1")
    assert code == 0 and payload["step"] == "cleaning"
    code, payload = run_json(db, capsys, "processing", "failures")
    assert code == 0 and payload["failed_total"] == 0


def test_search_and_overdue_by_operator(store: Store, seeded_ids: dict[str, int]) -> None:
    _plan(store, seeded_ids, equipment="dryer-1", operator="tech", planned_date="2026-05-01")
    _plan(
        store,
        seeded_ids,
        code="PRC-2",
        step="cleaning",
        moisture_before=None,
        purity_before=80.0,
        equipment="cleaner-2",
        operator="tech",
        planned_date="2026-05-10",
    )
    assert [row["code"] for row in processing.search_batches(store, text="dryer")] == ["PRC-1"]
    assert len(processing.search_batches(store, text="ACC-0001")) == 2
    assert processing.search_batches(store, text="no-such-thing") == []
    overdue = processing.overdue_by_operator(store)
    assert overdue[0]["operator"] == "tech" and overdue[0]["overdue_batches"] == 2
    assert overdue[0]["max_days_waiting"] == 31
