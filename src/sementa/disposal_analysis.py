"""Disposal analysis: destruction pace, adherence, and backlog risk.

Reports name the orders waiting today; analysis reads the pattern
across years and requesters so condemned material does not quietly
accumulate. Seeds destroyed counts executed and certified alike --
the seed is gone either way -- while certification share states
how much of that destruction is proven on paper.
"""

import datetime

from sementa import declarations, disposal, validation
from sementa.store import Store


def _seed_totals(store: Store) -> dict[int, int]:
    totals: dict[int, int] = {}
    for item in disposal.list_items(store, limit=10000):
        totals[item.order_id] = totals.get(item.order_id, 0) + item.quantity_seeds
    return totals


def destruction_trend(store: Store) -> list[dict[str, object]]:
    """Executed destruction by calendar year, certification beside it."""
    totals = _seed_totals(store)
    years: dict[int, dict[str, object]] = {}
    for order in disposal.list_orders(store, limit=10000):
        if order.status not in declarations.DESTRUCTION_DESTROYED_STATUSES:
            continue
        if order.executed_date is None:
            continue
        entry = years.setdefault(
            order.executed_date.year,
            {"year": order.executed_date.year, "orders": 0, "certified": 0, "seeds": 0},
        )
        validation.bump(entry, "orders")
        validation.bump(entry, "seeds", totals.get(order.id, 0))
        if order.status == "certified":
            validation.bump(entry, "certified")
    rows = [years[year] for year in sorted(years)]
    for row in rows:
        row["certified_percent"] = validation.percent(
            int(str(row["certified"])), int(str(row["orders"]))
        )
    return rows


def requester_summary(store: Store) -> list[dict[str, object]]:
    """Who asks for destruction, and how their requests end."""
    totals = _seed_totals(store)
    people: dict[str, dict[str, object]] = {}
    for order in disposal.list_orders(store, limit=10000):
        entry = people.setdefault(
            order.requested_by,
            {
                "requested_by": order.requested_by,
                "orders": 0,
                "destroyed": 0,
                "rejected": 0,
                "cancelled": 0,
                "open": 0,
                "seeds_destroyed": 0,
            },
        )
        validation.bump(entry, "orders")
        if order.status in declarations.DESTRUCTION_DESTROYED_STATUSES:
            validation.bump(entry, "destroyed")
            validation.bump(entry, "seeds_destroyed", totals.get(order.id, 0))
        elif order.status in ("rejected", "cancelled"):
            validation.bump(entry, order.status)
        else:
            validation.bump(entry, "open")
    rows = list(people.values())
    rows.sort(key=lambda row: (-int(str(row["seeds_destroyed"])), str(row["requested_by"])))
    return rows


def schedule_adherence(store: Store) -> dict[str, object]:
    """How executions land against their scheduled dates."""
    variances = [
        order.schedule_variance_days
        for order in disposal.list_orders(store, limit=10000)
        if order.schedule_variance_days is not None
        and order.status in declarations.DESTRUCTION_DESTROYED_STATUSES
    ]
    if not variances:
        return {"executed_orders": 0, "on_time_percent": None, "mean_variance_days": None}
    on_time = sum(1 for days in variances if days <= 0)
    return {
        "executed_orders": len(variances),
        "early": sum(1 for days in variances if days < 0),
        "on_the_day": sum(1 for days in variances if days == 0),
        "late": sum(1 for days in variances if days > 0),
        "on_time_percent": validation.percent(on_time, len(variances)),
        "mean_variance_days": round(sum(variances) / len(variances), 1),
        "worst_lateness_days": max(variances),
    }


def backlog_forecast(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open orders by the wait they are in, longest-stuck first."""
    as_of = validation.resolve_today(today)
    totals = _seed_totals(store)
    rows: list[dict[str, object]] = []
    for order in disposal.open_orders(store):
        if order.status == "requested":
            anchor, wait = disposal.requested_on(order), "approval"
        elif order.status == "approved":
            anchor, wait = order.scheduled_date or as_of, "execution"
        else:
            anchor, wait = order.executed_date or as_of, "certificate"
        rows.append(
            {
                "code": order.code,
                "status": order.status,
                "waiting_for": wait,
                "days_waiting": max(0, (as_of - anchor).days),
                "seeds": totals.get(order.id, 0),
                "reason": order.reason,
                "method": order.method,
            }
        )
    rows.sort(key=lambda row: (-int(str(row["days_waiting"])), str(row["code"])))
    return rows


__all__ = [
    "backlog_forecast",
    "destruction_trend",
    "requester_summary",
    "schedule_adherence",
]
