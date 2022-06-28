"""CLI handlers for the work queue: spec, dispatch, format.

Overdue and dashboard exit 1 while work is slipping or unassigned,
so the queue can gate a weekly operations check.
"""

import argparse

from sementa import cli_support as cli
from sementa import scheduling
from sementa.store import Store

_COMMANDS = (
    ("generate", "materialise due work as tasks", "--horizon-days=90:int"),
    (
        "add",
        "add a manual task",
        "--title! --due-date! --kind=manual@TASK_KINDS --code= --priority@TASK_PRIORITIES"
        " --assignee= ...notes",
    ),
    (
        "list",
        "list tasks",
        "--status@TASK_STATUSES --kind@TASK_KINDS --priority@TASK_PRIORITIES --assignee ...page",
    ),
    ("show", "show one task", "task_id:int"),
    ("assign", "assign a task", "task_id:int --assignee!"),
    ("start", "start a task", "task_id:int"),
    ("complete", "complete a task", "task_id:int --completed-date"),
    ("cancel", "cancel a task with reason", "task_id:int --reason!"),
    ("reopen", "reopen an in-progress task", "task_id:int"),
    ("snooze", "push a task's due date out", "task_id:int --due-date! --reason!"),
    ("overdue", "open tasks past due (exit 1 if any)"),
    ("workload", "open work by assignee, kind, priority, month"),
    ("dashboard", "queue health (exit 1 if attention)"),
    ("history", "audit trail for one task", "task_id:int"),
    ("capacity", "open tasks by due week vs capacity", "--weeks=8:int --weekly-capacity=20:int"),
)


def _generate(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return scheduling.generate_tasks(store, horizon_days=args.horizon_days), 0


def _dashboard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    dashboard = scheduling.schedule_dashboard(store)
    return cli.flagged(dashboard, when=not dashboard["healthy"])


_HANDLERS: dict[str, cli.Handler] = {
    "generate": _generate,
    "add": cli.record(scheduling.create_task, "title due_date kind code priority assignee notes"),
    "list": cli.listing(scheduling.list_tasks, "status kind priority assignee limit offset"),
    "show": cli.record(scheduling.get_task, by="task_id"),
    "assign": cli.record(scheduling.assign_task, "assignee", by="task_id"),
    "start": cli.record(scheduling.start_task, by="task_id"),
    "complete": cli.record(scheduling.complete_task, "completed_date", by="task_id"),
    "cancel": cli.record(scheduling.cancel_task, "reason", by="task_id"),
    "reopen": cli.record(scheduling.reopen_task, by="task_id"),
    "snooze": cli.record(scheduling.snooze_task, "due_date reason", by="task_id"),
    "overdue": cli.flagged_answer(scheduling.overdue_tasks),
    "workload": cli.answer(scheduling.workload),
    "dashboard": _dashboard,
    "history": cli.answer(scheduling.task_history, by="task_id"),
    "capacity": cli.answer(scheduling.capacity_plan, "weeks weekly_capacity"),
}

GROUP = cli.Group("schedule", "work queue and scheduling", _COMMANDS, _HANDLERS)
