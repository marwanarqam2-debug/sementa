"""Scheduling: one work queue over every due list in the collection.

Retests, regeneration candidates, health retests, safety
verifications, agreement and permit renewals, and overdue counts
each had their own report; nobody could answer "what work is due,
who owns it, and what is slipping?" in one place. ``generate_tasks``
materialises those due lists as tasks with a dedupe key per
(kind, entity, due date), so regenerating is idempotent and a
completed task is not resurrected for the same due date. Manual
tasks sit in the same queue with the same lifecycle. Overdue
processing batches join generation as manual-kind tasks deduped by
batch code, since the task-kind vocabulary predates processing and
the batch itself remains the record of the work.
"""

import dataclasses
import datetime

from sementa import (
    agreements,
    declarations,
    equipment,
    health_reports,
    inventory_variance,
    permits,
    processing,
    reports,
    risk,
    safety,
    validation,
    viability_stats,
)
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional


class WorkTask(TimestampedRecord):
    code: str
    kind: str
    title: str
    entity_kind: str
    entity_id: int | None
    due_date: datetime.date
    priority: str
    status: str
    assignee: str
    source: str
    dedupe_key: str | None
    notes: str
    completed_date: datetime.date | None


def priority_for(due_date: datetime.date, today: datetime.date) -> str:
    """Priority from lateness: the longer overdue, the louder."""
    overdue = (today - due_date).days
    if overdue > 90:
        return "critical"
    if overdue > 30:
        return "high"
    if overdue >= 0:
        return "normal"
    return "low"


def _next_code(store: Store) -> str:
    row = store.fetch_one("SELECT COALESCE(MAX(id), 0) AS n FROM work_tasks")
    return f"TASK-{int(row['n']) + 1:04d}" if row is not None else "TASK-0001"


def create_task(
    store: Store,
    *,
    title: str,
    due_date: str | datetime.date,
    kind: str = "manual",
    code: str = "",
    entity_kind: str = "none",
    entity_id: int | None = None,
    priority: str = "",
    assignee: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> WorkTask:
    due = validation.parse_date("due_date", due_date)
    if (entity_kind == "none") != (entity_id is None):
        raise ValidationError("entity_kind and entity_id must be given together")
    values = {
        **validation.field_values(
            "title:text240 kind@TASK_KINDS entity_kind@TASK_ENTITY_KINDS"
            " entity_id:opt-int1 assignee:opt120 notes:opt",
            title=title,
            kind=kind,
            entity_kind=entity_kind,
            entity_id=entity_id,
            assignee=assignee,
            notes=notes,
        ),
        "due_date": due.isoformat(),
        "priority": (
            validation.require_choice("priority", priority, declarations.TASK_PRIORITIES)
            if priority
            else priority_for(due, validation.resolve_today(today))
        ),
        "status": "open",
        "source": "manual",
        "dedupe_key": None,
        "completed_date": None,
    }
    task_id = store.create_coded_record(
        "work_tasks", code or _next_code(store), values, "work task", "task.create", "work_task"
    )
    return get_task(store, task_id)


get_task = make_getter("work_tasks", "work task", WorkTask)

list_tasks = make_lister(
    "work_tasks",
    WorkTask,
    "due_date, priority, code, id",
    {
        "status": declarations.TASK_STATUSES,
        "kind": declarations.TASK_KINDS,
        "priority": declarations.TASK_PRIORITIES,
        "assignee": None,
    },
)


@dataclasses.dataclass(frozen=True)
class _Candidate:
    kind: str
    title: str
    entity_kind: str
    entity_id: int | None
    due_date: datetime.date
    priority: str = ""
    dedupe_suffix: str = ""

    @property
    def dedupe_key(self) -> str:
        base = f"{self.kind}:{self.entity_id}:{self.due_date.isoformat()}"
        return f"{base}:{self.dedupe_suffix}" if self.dedupe_suffix else base


def _candidates(store: Store, today: datetime.date, horizon_days: int) -> list[_Candidate]:
    rows: list[tuple[str, str, str, int, datetime.date, str]] = []
    for entry in viability_stats.lots_due_for_retest(store, today=today):
        rows.append(
            (
                "viability_retest",
                f"Viability retest {entry.lot_code} ({entry.accession_number})",
                "seed_lot",
                entry.lot_id,
                entry.due_date or today,
                "high" if entry.due_date is None else "",
            )
        )
    for row in reports.regeneration_candidates(store):
        rows.append(
            (
                "regeneration",
                f"Regenerate {row['accession_number']} ({', '.join(row['reasons'])})",  # type: ignore[arg-type]
                "accession",
                int(str(row["accession_id"])),
                today,
                "",
            )
        )
    for row in health_reports.retest_queue(store, today=today):
        tested = datetime.date.fromisoformat(str(row["test_date"]))
        rows.append(
            (
                "health_retest",
                f"Health retest {row['lot_code']} for {row['organism']}",
                "seed_lot",
                int(str(row["lot_id"])),
                tested + datetime.timedelta(days=30),
                "",
            )
        )
    for row in safety.overdue_verifications(store, today=today):
        rows.append(
            (
                "safety_verification",
                f"Verify safety deposit {row['code']} at {row['site_code']}",
                "safety_deposit",
                int(str(row["deposit_id"])),
                today,
                "",
            )
        )
    for row in agreements.expiring_agreements(store, within_days=horizon_days, today=today):
        rows.append(
            (
                "agreement_renewal",
                f"Renew agreement {row['code']} ({row['kind']})",
                "partner_agreement",
                int(str(row["agreement_id"])),
                datetime.date.fromisoformat(str(row["expiry_date"])),
                "",
            )
        )
    for row in permits.expiring_permits(store, within_days=horizon_days, today=today):
        rows.append(
            (
                "permit_renewal",
                f"Renew permit {row['code']} ({row['permit_type']})",
                "permit",
                int(str(row["permit_id"])),
                datetime.date.fromisoformat(str(row["expiry_date"])),
                "",
            )
        )
    for row in inventory_variance.overdue_audits(store, today=today):
        rows.append(
            (
                "inventory_count",
                f"Complete inventory count {row['audit_code']}",
                "inventory_audit",
                int(str(row["audit_id"])),
                datetime.date.fromisoformat(str(row["planned_date"])),
                "",
            )
        )
    candidates = [_Candidate(*row) for row in rows]
    for row in equipment.calibration_due(store, within_days=horizon_days, today=today):
        due = row["next_due_date"]
        candidates.append(
            _Candidate(
                "manual",
                f"Calibrate equipment {row['code']} ({row['kind']})",
                "none",
                None,
                datetime.date.fromisoformat(str(due)) if due else today,
                dedupe_suffix=f"calibration:{row['code']}",
            )
        )
    for row in risk.overdue_reviews(store, today=today):
        review = row["review_date"]
        candidates.append(
            _Candidate(
                "manual",
                f"Review risk {row['code']} ({row['band']}, score {row['score']})",
                "none",
                None,
                datetime.date.fromisoformat(str(review)) if review else today,
                dedupe_suffix=f"risk-review:{row['code']}",
            )
        )
    for row in processing.processing_queue(store, today=today):
        if row["overdue"]:
            candidates.append(
                _Candidate(
                    "manual",
                    f"Process batch {row['code']} ({row['step']})"
                    f" for {row['accession_number']}",
                    "accession",
                    int(str(row["accession_id"])),
                    datetime.date.fromisoformat(str(row["planned_date"])),
                    dedupe_suffix=f"processing:{row['code']}",
                )
            )
    return candidates


def generate_tasks(
    store: Store, *, horizon_days: int = 90, today: datetime.date | None = None
) -> dict[str, object]:
    """Materialise due work as tasks; idempotent per dedupe key."""
    horizon = validation.require_int("horizon_days", horizon_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    created: list[WorkTask] = []
    skipped = 0
    for candidate in _candidates(store, as_of, horizon):
        dedupe = candidate.dedupe_key
        existing = store.fetch_one("SELECT id FROM work_tasks WHERE dedupe_key = ?", (dedupe,))
        if existing is not None:
            skipped += 1
            continue
        values = {
            "kind": candidate.kind,
            "title": candidate.title,
            "entity_kind": candidate.entity_kind,
            "entity_id": candidate.entity_id,
            "due_date": candidate.due_date.isoformat(),
            "priority": candidate.priority or priority_for(candidate.due_date, as_of),
            "status": "open",
            "assignee": "",
            "source": "generated",
            "dedupe_key": dedupe,
            "notes": "",
            "completed_date": None,
        }
        task_id = store.create_coded_record(
            "work_tasks", _next_code(store), values, "work task", "task.generate", "work_task"
        )
        created.append(get_task(store, task_id))
    return {
        "created": [task.as_dict() for task in created],
        "created_count": len(created),
        "skipped_existing": skipped,
    }


def _transition(
    store: Store,
    task_id: int,
    target: str,
    *,
    action: str,
    detail: str = "",
    extra: dict[str, object] | None = None,
) -> WorkTask:
    task = get_task(store, task_id)
    store.transition_record(
        "work_tasks",
        task,
        target,
        declarations.TASK_TRANSITIONS,
        label="task",
        action=action,
        entity="work_task",
        detail=detail,
        extra=extra,
    )
    return get_task(store, task_id)


def start_task(store: Store, task_id: int) -> WorkTask:
    return _transition(store, task_id, "in_progress", action="task.start")


def complete_task(
    store: Store,
    task_id: int,
    *,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> WorkTask:
    done = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    return _transition(
        store,
        task_id,
        "done",
        action="task.complete",
        detail=f"completed {done.isoformat()}",
        extra={"completed_date": done.isoformat()},
    )


def cancel_task(store: Store, task_id: int, *, reason: str) -> WorkTask:
    return _transition(
        store, task_id, "cancelled", action="task.cancel", detail=validation.require_reason(reason)
    )


def reopen_task(store: Store, task_id: int) -> WorkTask:
    return _transition(store, task_id, "open", action="task.reopen")


@transactional
def assign_task(store: Store, task_id: int, *, assignee: str) -> WorkTask:
    who = validation.require_text("assignee", assignee, max_length=120)
    task = get_task(store, task_id)
    if task.status in ("done", "cancelled"):
        raise RuleRefusedError(f"task {task.code} is {task.status} and cannot be assigned")
    operator = store.fetch_one("SELECT status FROM operators WHERE code = ?", (who,))
    if operator is not None and operator["status"] != "active":
        raise RuleRefusedError(f"operator {who} is suspended and cannot take tasks")
    store.audited_update(
        "work_tasks", "assignee", who, task_id, "task.assign", "work_task", f"assignee={who}"
    )
    return get_task(store, task_id)


@transactional
def snooze_task(
    store: Store, task_id: int, *, due_date: str | datetime.date, reason: str
) -> WorkTask:
    """Push the due date out, with the reason kept on the task."""
    new_due = validation.parse_date("due_date", due_date)
    note = validation.require_reason(reason)
    task = get_task(store, task_id)
    if task.status in ("done", "cancelled"):
        raise RuleRefusedError(f"task {task.code} is {task.status} and cannot snooze")
    if new_due <= task.due_date:
        raise ValidationError(
            f"snooze due_date {new_due} must fall after current due_date {task.due_date}"
        )
    notes = f"{task.notes}\nsnoozed to {new_due}: {note}".strip()
    store.execute(
        "UPDATE work_tasks SET due_date = ?, notes = ? WHERE id = ?",
        (new_due.isoformat(), notes, task_id),
    )
    store.audit("task.snooze", "work_task", task_id, f"{task.due_date} -> {new_due}: {note}")
    return get_task(store, task_id)


def overdue_tasks(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    as_of = validation.resolve_today(today)
    return store.query_dicts(
        "SELECT code, kind, title, due_date, priority, assignee, status,"
        " CAST(julianday(?) - julianday(due_date) AS INTEGER) AS days_overdue"
        " FROM work_tasks WHERE status IN ('open','in_progress') AND due_date < ?"
        " ORDER BY due_date, code",
        (as_of.isoformat(), as_of.isoformat()),
    )


def workload(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Open work by assignee, kind, priority, and due month."""
    as_of = validation.resolve_today(today)

    months = {
        str(row["bucket"]): int(str(row["n"]))
        for row in store.query_dicts(
            "SELECT strftime('%Y-%m', due_date) AS bucket, COUNT(*) AS n FROM work_tasks"
            " WHERE status IN ('open','in_progress') GROUP BY bucket ORDER BY bucket"
        )
    }
    overdue = overdue_tasks(store, today=as_of)
    open_where = "status IN ('open','in_progress')"
    by_assignee = store.grouped_counts("work_tasks", "assignee", open_where)
    by_kind = store.grouped_counts("work_tasks", "kind", open_where)
    return {
        "as_of": as_of.isoformat(),
        "open_total": sum(by_kind.values()),
        "by_assignee": by_assignee,
        "by_kind": by_kind,
        "by_priority": store.grouped_counts("work_tasks", "priority", open_where),
        "due_by_month": months,
        "overdue_count": len(overdue),
        "unassigned": by_assignee.get("", 0),
    }


def schedule_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    load = workload(store, today=today)
    overdue = overdue_tasks(store, today=today)
    attention = validation.attention_lines(
        (len(overdue), "{n} task(s) overdue"),
        (int(str(load["unassigned"])), "{n} open task(s) unassigned"),
    )
    return {"workload": load, "overdue": overdue, "attention": attention, "healthy": not attention}


def task_history(store: Store, task_id: int) -> list[dict[str, object]]:
    """Audit trail for one task, oldest first."""
    task = get_task(store, task_id)
    return store.query_dicts(
        "SELECT actor, action, detail, created_at FROM audit_log"
        " WHERE entity = 'work_task' AND entity_id = ? ORDER BY id",
        (task.id,),
    )


def capacity_plan(
    store: Store, *, weeks: int = 8, weekly_capacity: int = 20, today: datetime.date | None = None
) -> dict[str, object]:
    """Open tasks bucketed by due week against a weekly capacity.

    Overdue work lands in the first bucket (it is due now, whatever
    its date says); each bucket flags whether the queue exceeds the
    team's stated weekly throughput, which is the number a curator
    needs before generating another round of tasks.
    """
    horizon = validation.require_int("weeks", weeks, minimum=1, maximum=52)
    capacity = validation.require_int("weekly_capacity", weekly_capacity, minimum=1, maximum=10000)
    as_of = validation.resolve_today(today)
    buckets: list[dict[str, object]] = []
    for index in range(horizon):
        start = as_of + datetime.timedelta(days=7 * index)
        end = start + datetime.timedelta(days=7)
        # The first bucket also absorbs everything already overdue.
        lower = "0001-01-01" if index == 0 else start.isoformat()
        rows = store.query_dicts(
            "SELECT kind, COUNT(*) AS n FROM work_tasks"
            " WHERE status IN ('open','in_progress')"
            " AND due_date >= ? AND due_date < ? GROUP BY kind",
            (lower, end.isoformat()),
        )
        by_kind = {str(row["kind"]): int(str(row["n"])) for row in rows}
        total = sum(by_kind.values())
        buckets.append(
            {
                "week_start": start.isoformat(),
                "tasks_due": total,
                "by_kind": by_kind,
                "capacity": capacity,
                "overloaded": total > capacity,
            }
        )
    later = store.fetch_one(
        "SELECT COUNT(*) AS n FROM work_tasks WHERE status IN ('open','in_progress')"
        " AND due_date >= ?",
        ((as_of + datetime.timedelta(days=7 * horizon)).isoformat(),),
    )
    return {
        "as_of": as_of.isoformat(),
        "weeks": buckets,
        "beyond_horizon": int(later["n"]) if later is not None else 0,
        "overloaded_weeks": sum(1 for bucket in buckets if bucket["overloaded"]),
    }
