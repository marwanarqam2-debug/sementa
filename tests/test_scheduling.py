"""Work queue: generation dedupe, lifecycle, workload, CLI."""

import datetime

import pytest

from conftest import TODAY, make_viability_test, run, run_json, run_ok_line
from sementa import agreements, scheduling
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def test_generate_from_due_lists_and_dedupe(store: Store, seeded_ids: dict[str, int]) -> None:
    # Untested lot (viability retest, high) and low stock (regeneration).
    result = scheduling.generate_tasks(store)
    kinds = {task["kind"] for task in result["created"]}
    assert "viability_retest" in kinds
    assert result["created_count"] == len(result["created"]) >= 1
    again = scheduling.generate_tasks(store)
    assert again["created_count"] == 0
    assert again["skipped_existing"] == result["created_count"]
    tasks = scheduling.list_tasks(store, status="open")
    assert all(task.source == "generated" and task.dedupe_key for task in tasks)
    viability = next(task for task in tasks if task.kind == "viability_retest")
    assert viability.priority == "high" and viability.entity_id == seeded_ids["lot"]


def test_generate_agreement_renewal_within_horizon(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    agreements.create_agreement(
        store,
        code="AGR-1",
        party_kind="donor",
        party_id=seeded_ids["donor"],
        kind="material_transfer",
        status="signed",
        signed_date="2026-01-01",
        expiry_date="2026-07-15",
    )
    result = scheduling.generate_tasks(store, horizon_days=90)
    renewal = [t for t in result["created"] if t["kind"] == "agreement_renewal"]
    assert len(renewal) == 1 and renewal[0]["due_date"] == "2026-07-15"
    assert renewal[0]["priority"] == "low"


def test_manual_task_lifecycle(store: Store) -> None:
    task = scheduling.create_task(store, title="Order foil pouches", due_date="2026-06-10")
    assert task.code == "TASK-0001" and task.priority == "low" and task.status == "open"
    assigned = scheduling.assign_task(store, task.id, assignee="curator")
    assert assigned.assignee == "curator"
    assert scheduling.start_task(store, task.id).status == "in_progress"
    assert scheduling.reopen_task(store, task.id).status == "open"
    snoozed = scheduling.snooze_task(store, task.id, due_date="2026-06-20", reason="supplier delay")
    assert snoozed.due_date == datetime.date(2026, 6, 20)
    assert "supplier delay" in snoozed.notes
    done = scheduling.complete_task(store, task.id)
    assert done.status == "done" and done.completed_date == TODAY
    with pytest.raises(RuleRefusedError):
        scheduling.assign_task(store, task.id, assignee="curator")
    with pytest.raises(RuleRefusedError):
        scheduling.snooze_task(store, task.id, due_date="2026-07-01", reason="later")
    with pytest.raises(RuleRefusedError):
        scheduling.cancel_task(store, task.id, reason="done already")


def test_task_validation_and_cancel(store: Store) -> None:
    with pytest.raises(ValidationError):
        scheduling.create_task(store, title="x", due_date="2026-06-10", entity_kind="seed_lot")
    with pytest.raises(ValidationError):
        scheduling.create_task(store, title="x", due_date="not-a-date")
    task = scheduling.create_task(store, title="Clean dryer", due_date="2026-05-01")
    assert task.priority == "high"  # 31 days overdue at TODAY
    with pytest.raises(ValidationError):
        scheduling.snooze_task(store, task.id, due_date="2026-05-01", reason="same day")
    cancelled = scheduling.cancel_task(store, task.id, reason="dryer retired")
    assert cancelled.status == "cancelled"
    assert scheduling.priority_for(datetime.date(2026, 1, 1), TODAY) == "critical"
    assert scheduling.priority_for(TODAY, TODAY) == "normal"


def test_overdue_workload_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    scheduling.create_task(store, title="Old job", due_date="2026-05-01")
    scheduling.create_task(store, title="Future job", due_date="2026-08-01", assignee="tech")
    overdue = scheduling.overdue_tasks(store)
    assert [row["title"] for row in overdue] == ["Old job"]
    assert overdue[0]["days_overdue"] == 31
    load = scheduling.workload(store)
    assert load["open_total"] == 2 and load["unassigned"] == 1
    assert load["by_assignee"] == {"": 1, "tech": 1}
    assert load["due_by_month"] == {"2026-05": 1, "2026-08": 1}
    dashboard = scheduling.schedule_dashboard(store)
    assert dashboard["healthy"] is False and len(dashboard["attention"]) == 2
    assert scheduling.list_tasks(store, assignee="tech")[0].title == "Future job"


def test_schedule_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok_line(db, "schedule add --title 'Order pouches' --due-date 2020-01-01")
    code, payload = run_json(db, capsys, "schedule", "list")
    assert code == 0 and payload[0]["code"] == "TASK-0001"
    assert run(db, "schedule", "overdue") == 1
    assert run(db, "schedule", "dashboard") == 1
    run_ok_line(db, "schedule assign 1 --assignee curator")
    run_ok_line(db, "schedule start 1")
    run_ok_line(db, "schedule complete 1")
    assert run(db, "schedule", "overdue") == 0
    code, payload = run_json(db, capsys, "schedule", "generate")
    assert code == 0 and payload["created_count"] == 0
    code, payload = run_json(db, capsys, "schedule", "workload")
    assert code == 0 and payload["open_total"] == 0


def test_generated_task_completion_not_resurrected(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    make_viability_test(store, seeded_ids["lot"], normal_seedlings=100)  # 50%: due soon
    result = scheduling.generate_tasks(store)
    assert result["created_count"] >= 1
    for task in scheduling.list_tasks(store, status="open"):
        scheduling.complete_task(store, task.id)
    again = scheduling.generate_tasks(store)
    assert again["created_count"] == 0


def test_task_history_and_capacity_plan(store: Store) -> None:
    task = scheduling.create_task(store, title="Weekly count", due_date="2026-06-03")
    scheduling.assign_task(store, task.id, assignee="tech")
    scheduling.start_task(store, task.id)
    history = scheduling.task_history(store, task.id)
    assert [row["action"] for row in history] == ["task.create", "task.assign", "task.start"]
    for index in range(3):
        scheduling.create_task(store, title=f"Job {index}", due_date="2026-06-04")
    scheduling.create_task(store, title="Far job", due_date="2027-01-01")
    plan = scheduling.capacity_plan(store, weeks=2, weekly_capacity=2)
    assert plan["weeks"][0]["tasks_due"] == 4
    assert plan["weeks"][0]["overloaded"] is True
    assert plan["weeks"][1]["tasks_due"] == 0
    assert plan["beyond_horizon"] == 1 and plan["overloaded_weeks"] == 1
    with pytest.raises(ValidationError):
        scheduling.capacity_plan(store, weeks=0)


def test_generate_includes_overdue_processing(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import processing

    processing.plan_batch(
        store,
        code="PRC-1",
        accession_id=seeded_ids["accession"],
        step="drying",
        planned_date="2026-05-01",
        input_seeds=5000,
        moisture_before=14.0,
    )
    result = scheduling.generate_tasks(store)
    titles = [task["title"] for task in result["created"]]
    assert any("Process batch PRC-1 (drying)" in title for title in titles)
    again = scheduling.generate_tasks(store)
    assert again["created_count"] == 0


def test_generate_includes_calibration_due(store: Store) -> None:
    from sementa import equipment

    equipment.register_equipment(store, code="BAL-1", name="Balance", kind="balance")
    result = scheduling.generate_tasks(store)
    titles = [task["title"] for task in result["created"]]
    assert any("Calibrate equipment BAL-1 (balance)" in title for title in titles)
    again = scheduling.generate_tasks(store)
    assert again["created_count"] == 0


def test_generate_includes_risk_reviews(store: Store) -> None:
    from sementa import risk

    risk.register_risk(
        store,
        code="RISK-1",
        title="Freezer failure",
        category="equipment_failure",
        likelihood=3,
        impact=5,
        review_date="2026-05-01",
    )
    result = scheduling.generate_tasks(store)
    titles = [task["title"] for task in result["created"]]
    assert any("Review risk RISK-1 (high, score 15)" in title for title in titles)


def test_generated_codes_are_unique_and_sequential(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    manual = scheduling.create_task(store, title="Count packets", due_date="2026-06-10")
    result = scheduling.generate_tasks(store)
    codes = [manual.code] + [str(task["code"]) for task in result["created"]]
    assert len(codes) == len(set(codes))
    numbers = sorted(int(code.removeprefix("TASK-")) for code in codes)
    assert numbers == list(range(numbers[0], numbers[0] + len(numbers)))
