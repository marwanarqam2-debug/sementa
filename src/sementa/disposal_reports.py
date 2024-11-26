"""Disposal reports: who is waiting, what is late, what is unproven.

The core module records orders; these reports read them as queues
with owners. Three waits dominate. A request waiting for approval
keeps condemned seed in the vault beside live stock. An approved
order past its scheduled date means the incinerator slot, the
autoclave run, or the burial crew never happened. An executed order
without a certificate is destruction the bank believes in but cannot
yet prove to an auditor, a funder, or a quarantine officer.

Reading the numbers honestly:

- Ageing for approvals counts from the day the request entered the
  register (its creation stamp), not from the scheduled date: a
  request can be stale long before its destruction date arrives.
- Seeds destroyed counts executed and certified orders alike. The
  seed is gone either way; certification changes the proof, not
  the physical fact, and excluding uncertified seed would flatter
  the totals precisely where the paperwork is weakest.
- Method and reason breakdowns name every vocabulary value even at
  zero, so a method falling out of use -- or a reason suddenly
  dominating -- is visible against a stable shape.
- Shares divide by seeds actually destroyed, never by seeds merely
  requested; a share of intentions is not a share of outcomes.
"""

import datetime

from sementa import declarations, disposal, validation
from sementa.store import Store


def _item_rows(store: Store) -> list[dict[str, object]]:
    """Every manifest line with its order and lot identity joined in."""
    return store.query_dicts(
        "SELECT i.id AS item_id, i.code AS code, i.order_id AS order_id,"
        " o.code AS order_code, o.status AS order_status,"
        " o.reason AS reason, o.method AS method,"
        " o.executed_date AS executed_date, i.lot_id AS lot_id,"
        " l.code AS lot_code, l.status AS lot_status,"
        " l.quantity_seeds AS lot_quantity_seeds,"
        " i.quantity_seeds AS quantity_seeds, i.notes AS notes"
        " FROM destruction_items AS i"
        " JOIN destruction_orders AS o ON o.id = i.order_id"
        " JOIN seed_lots AS l ON l.id = i.lot_id",
        (),
    )


def _order_row(
    store: Store, order: disposal.DestructionOrder, as_of: datetime.date
) -> dict[str, object]:
    """One order with manifest totals and the wait it is in, dated."""
    items = disposal.order_items(store, order.id)
    row = order.as_dict()
    row["item_count"] = len(items)
    row["total_seeds"] = sum(item.quantity_seeds for item in items)
    row["requested_on"] = disposal.requested_on(order).isoformat()
    row["age_days"] = max(0, (as_of - disposal.requested_on(order)).days)
    row["days_overdue"] = (
        max(0, (as_of - order.scheduled_date).days)
        if order.status == "approved" and order.scheduled_date is not None
        else 0
    )
    row["days_since_execution"] = (
        (as_of - order.executed_date).days if order.executed_date is not None else None
    )
    return row


def pending_approvals(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Requests awaiting a second person's judgement, oldest first.

    Condemned seed sitting unapproved is the quiet risk in this
    domain: it occupies vault space, resembles stock, and waits on
    a diary rather than a decision. Age and staleness ride along so
    the queue can be worked from the top.
    """
    as_of = validation.resolve_today(today)
    rows = [
        _order_row(store, order, as_of)
        for order in disposal.list_orders(store, status="requested", limit=10000)
    ]
    for row in rows:
        row["stale"] = int(str(row["age_days"])) > declarations.DISPOSAL_APPROVAL_STALE_DAYS
        row["has_scheduled_date"] = row["scheduled_date"] is not None
    rows.sort(key=lambda row: (-int(str(row["age_days"])), str(row["code"])))
    return rows


def overdue_executions(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Approved orders past their scheduled date, most overdue first.

    Approval without execution leaves the worst of both worlds: the
    decision is made, so nobody revisits it, and the seed is still
    there. Empty manifests are named here too -- they cannot execute
    at all until a line is added.
    """
    as_of = validation.resolve_today(today)
    rows = [
        _order_row(store, order, as_of)
        for order in disposal.list_orders(store, status="approved", limit=10000)
        if order.scheduled_date is not None and order.scheduled_date < as_of
    ]
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["code"])))
    return rows


def executions_due_soon(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.DISPOSAL_EXECUTION_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Approved orders due inside the warning window, not yet late.

    This is when the contractor, the autoclave, or the crew can
    still be booked without the destruction slipping a month.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = []
    for order in disposal.list_orders(store, status="approved", limit=10000):
        if order.scheduled_date is None:
            continue
        days = (order.scheduled_date - as_of).days
        if 0 <= days <= window:
            row = _order_row(store, order, as_of)
            row["days_until_due"] = days
            rows.append(row)
    rows.sort(key=lambda row: (int(str(row["days_until_due"])), str(row["code"])))
    return rows


def uncertified_executions(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Destroyed seed still awaiting its certificate, longest first.

    These are the cheapest closures in the domain: the physical act
    is done and only a reference stands between the bank and proof.
    A growing queue here is a filing problem ageing into an audit
    finding.
    """
    as_of = validation.resolve_today(today)
    rows = [
        _order_row(store, order, as_of)
        for order in disposal.list_orders(store, status="executed", limit=10000)
    ]
    for row in rows:
        waited = row["days_since_execution"]
        row["stale"] = (
            waited is not None and int(str(waited)) > declarations.DISPOSAL_CERTIFICATE_STALE_DAYS
        )
    rows.sort(key=lambda row: (-int(str(row["days_since_execution"])), str(row["code"])))
    return rows


def _breakdown(store: Store, field: str, vocabulary: tuple[str, ...]) -> list[dict[str, object]]:
    """Orders and seed counted by one vocabulary, every value named."""
    orders = disposal.list_orders(store, limit=10000)
    items = _item_rows(store)
    destroyed_total = sum(
        int(str(row["quantity_seeds"]))
        for row in items
        if row["order_status"] in declarations.DESTRUCTION_DESTROYED_STATUSES
    )
    rows: list[dict[str, object]] = []
    for value in vocabulary:
        mine = [order for order in orders if getattr(order, field) == value]
        lines = [row for row in items if row[field] == value]
        destroyed = sum(
            int(str(row["quantity_seeds"]))
            for row in lines
            if row["order_status"] in declarations.DESTRUCTION_DESTROYED_STATUSES
        )
        rows.append(
            {
                field: value,
                "orders": len(mine),
                "requested": sum(1 for order in mine if order.status == "requested"),
                "approved": sum(1 for order in mine if order.status == "approved"),
                "executed": sum(1 for order in mine if order.status == "executed"),
                "certified": sum(1 for order in mine if order.status == "certified"),
                "rejected": sum(1 for order in mine if order.status == "rejected"),
                "cancelled": sum(1 for order in mine if order.status == "cancelled"),
                "items": len(lines),
                "seeds_on_manifests": sum(int(str(row["quantity_seeds"])) for row in lines),
                "seeds_destroyed": destroyed,
                "share_of_destroyed_percent": validation.percent(destroyed, destroyed_total),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["seeds_destroyed"])), str(row[field])))
    return rows


def method_breakdown(store: Store) -> list[dict[str, object]]:
    """Destruction by method: how the bank actually ends seed."""
    return _breakdown(store, "method", declarations.DESTRUCTION_METHODS)


def reason_breakdown(store: Store) -> list[dict[str, object]]:
    """Destruction by reason: why seed is leaving the collection.

    A rising contaminated share is a seed-health story; a rising
    duplicate_excess share is a collecting-discipline story. The
    same totals, read by reason, point at different remedies.
    """
    return _breakdown(store, "reason", declarations.DESTRUCTION_REASONS)


def seeds_destroyed_by_year(store: Store) -> list[dict[str, object]]:
    """Seeds destroyed per calendar year, split by method.

    Counted by executed date, the day the seed ceased to exist, and
    including uncertified executions for the reasons stated above.
    Years with no destruction are absent; a gap year reads from its
    absence rather than a row of zeroes.
    """
    by_year: dict[int, dict[str, object]] = {}
    for row in _item_rows(store):
        if row["order_status"] not in declarations.DESTRUCTION_DESTROYED_STATUSES:
            continue
        year = int(str(row["executed_date"])[:4])
        entry = by_year.setdefault(
            year,
            {
                "year": year,
                "orders": set(),
                "items": 0,
                "seeds_destroyed": 0,
                "by_method": dict.fromkeys(declarations.DESTRUCTION_METHODS, 0),
            },
        )
        order_codes = entry["orders"]
        if isinstance(order_codes, set):
            order_codes.add(str(row["order_code"]))
        validation.bump(entry, "items")
        validation.bump(entry, "seeds_destroyed", int(str(row["quantity_seeds"])))
        by_method = entry["by_method"]
        if isinstance(by_method, dict):
            method = str(row["method"])
            by_method[method] = int(str(by_method[method])) + int(str(row["quantity_seeds"]))
    rows = []
    for year in sorted(by_year):
        entry = by_year[year]
        codes = entry["orders"]
        rows.append(
            {
                **{key: value for key, value in entry.items() if key != "orders"},
                "orders": len(codes) if isinstance(codes, set) else 0,
            }
        )
    return rows


def order_summary(
    store: Store, order_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One order whole: manifest, totals, and the next step it owes."""
    as_of = validation.resolve_today(today)
    order = disposal.get_order(store, order_id)
    lines = [row for row in _item_rows(store) if row["order_id"] == order_id]
    lines.sort(key=lambda row: str(row["code"]))
    next_step = {
        "requested": "awaiting approval by someone other than the requester",
        "approved": "awaiting witnessed execution on the scheduled date",
        "executed": "awaiting the certificate reference",
        "certified": "closed; certificate on file",
        "rejected": "closed; request refused, seed remains in stock",
        "cancelled": "closed; destruction called off, seed remains in stock",
    }[order.status]
    return {
        "order": _order_row(store, order, as_of),
        "items": lines,
        "item_count": len(lines),
        "total_seeds": sum(int(str(row["quantity_seeds"])) for row in lines),
        "next_step": next_step,
    }


def disposal_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: stale waits and unproven destruction.

    Fresh queues are workload, stated in the sections; health turns
    only on waits that have aged past their thresholds, approved
    dates already missed, and approved orders with empty manifests
    that could not execute even if the crew arrived.
    """
    as_of = validation.resolve_today(today)
    pending = pending_approvals(store, today=as_of)
    overdue = overdue_executions(store, today=as_of)
    due_soon = executions_due_soon(store, today=as_of)
    uncertified = uncertified_executions(store, today=as_of)
    stale_pending = [row for row in pending if row["stale"]]
    stale_uncertified = [row for row in uncertified if row["stale"]]
    empty_approved = [
        order.code
        for order in disposal.list_orders(store, status="approved", limit=10000)
        if not disposal.order_items(store, order.id)
    ]
    return validation.checked_dashboard(
        (len(overdue), "{n} approved destruction(s) past their scheduled date"),
        (
            len(stale_pending),
            "{n} destruction request(s) awaiting approval beyond"
            f" {declarations.DISPOSAL_APPROVAL_STALE_DAYS} days",
        ),
        (
            len(stale_uncertified),
            "{n} executed destruction(s) uncertified beyond"
            f" {declarations.DISPOSAL_CERTIFICATE_STALE_DAYS} days",
        ),
        (len(empty_approved), "{n} approved destruction(s) with an empty manifest"),
        (
            len(due_soon),
            "{n} approved destruction(s) due within"
            f" {declarations.DISPOSAL_EXECUTION_WARNING_DAYS} days",
        ),
        as_of=as_of.isoformat(),
        orders_by_status=store.grouped_counts("destruction_orders", "status"),
        pending_approvals=pending,
        overdue_executions=overdue,
        executions_due_soon=due_soon,
        uncertified_executions=uncertified,
        empty_approved_orders=empty_approved,
        method_breakdown=method_breakdown(store),
        reason_breakdown=reason_breakdown(store),
        seeds_destroyed_by_year=seeds_destroyed_by_year(store),
    )


__all__ = [
    "disposal_dashboard",
    "executions_due_soon",
    "method_breakdown",
    "order_summary",
    "overdue_executions",
    "pending_approvals",
    "reason_breakdown",
    "seeds_destroyed_by_year",
    "uncertified_executions",
]
