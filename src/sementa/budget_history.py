"""Budget history: how grant money moved, in order.

Registers answer what exists; history answers how the position
accumulated -- when each grant opened, where reallocations
clustered, which years carried the spend, and what the annual
report should say. Curators inherit grants whose past is usually
oral tradition; this renders it from the register.

Reading the history:

- Timelines explain a grant to a new manager in one screen.
- Portfolio years show whether funding is growing or thinning.
- Annual reports quote history figures, not memory.
- Reallocation clusters often mark field season surprises.
- Closed grants remain in history; live exposure excludes them.
"""

import datetime
from collections import defaultdict

from sementa import budget, budget_reports, validation
from sementa.store import Store


def grant_timeline(store: Store, grant_id: int) -> list[dict[str, object]]:
    """Every dated event on one grant, chronological."""
    grant = budget.get_grant(store, grant_id)
    events: list[dict[str, object]] = [
        {
            "date": grant.start_date.isoformat(),
            "event": "period_start",
            "detail": f"award {validation.format_money(grant.award_cents)} from {grant.funder}",
        },
        {
            "date": grant.end_date.isoformat(),
            "event": "period_end",
            "detail": f"status {grant.status}",
        },
    ]
    for deadline in budget.list_deadlines(store, grant_id):
        events.append(
            {
                "date": deadline.due_date.isoformat(),
                "event": f"report_{deadline.kind}",
                "detail": deadline.status
                + (
                    f", submitted {deadline.submitted_date.isoformat()}"
                    if deadline.submitted_date
                    else ""
                ),
            }
        )
    for move in budget.list_reallocations(store, grant_id):
        events.append(
            {
                "date": move.moved_date.isoformat(),
                "event": "reallocation",
                "detail": f"{validation.format_money(move.amount_cents)} moved: {move.reason}",
            }
        )
    if grant.closed_date is not None:
        events.append(
            {
                "date": grant.closed_date.isoformat(),
                "event": grant.status,
                "detail": grant.termination_reason or "books settled",
            }
        )
    events.sort(key=lambda row: (str(row["date"]), str(row["event"])))
    for event in events:
        event["grant_code"] = grant.code
    return events


def portfolio_history(store: Store) -> dict[str, object]:
    """Grant portfolio by year: awards, closures, and live exposure."""
    grants = budget.list_grants(store, limit=10000)
    by_year: dict[int, dict[str, int]] = defaultdict(
        lambda: {"grants_started": 0, "award_cents": 0, "grants_closed": 0}
    )
    for grant in grants:
        by_year[grant.start_date.year]["grants_started"] += 1
        by_year[grant.start_date.year]["award_cents"] += grant.award_cents
        if grant.closed_date is not None:
            by_year[grant.closed_date.year]["grants_closed"] += 1
    live = [grant for grant in grants if grant.is_live]
    return {
        "total_grants": len(grants),
        "live_grants": len(live),
        "live_award_cents": sum(grant.award_cents for grant in live),
        "funders": sorted({grant.funder for grant in grants}),
        "yearly": [{"year": year, **counts} for year, counts in sorted(by_year.items())],
    }


def annual_report(store: Store, year: int, *, today: datetime.date | None = None) -> str:
    """Prose annual report for one calendar year of grant finance."""
    checked_year = validation.require_int("year", year, minimum=1900, maximum=2200)
    as_of = validation.resolve_today(today)
    grants = budget.list_grants(store, limit=10000)
    started = [grant for grant in grants if grant.start_date.year == checked_year]
    closed = [
        grant
        for grant in grants
        if grant.closed_date is not None and grant.closed_date.year == checked_year
    ]
    lines = [
        f"GRANT FINANCE ANNUAL REPORT {checked_year}",
        f"Prepared {as_of.isoformat()} from the budget register.",
        f"Grants started in {checked_year}: {len(started)}.",
        f"Grants closed or terminated in {checked_year}: {len(closed)}.",
    ]
    for grant in started:
        lines.append(
            f"New grant {grant.code} from {grant.funder}:"
            f" {validation.format_money(grant.award_cents)} to"
            f" {grant.end_date.isoformat()}."
        )
    for grant in closed:
        summary = budget_reports.grant_summary(store, grant.id)
        lines.append(
            f"Closed grant {grant.code}: remaining"
            f" {validation.format_money(int(str(summary['remaining_cents'])))}"
            f" of {validation.format_money(grant.award_cents)} award."
        )
    for row in budget_reports.funder_totals(store):
        lines.append(
            f"Funder {row['funder']}: {row['grants']} grant(s),"
            f" award {validation.format_money(int(str(row['award_cents'])))}."
        )
    queue = budget_reports.unapproved_queue(store, today=as_of)
    lines.append(f"Unapproved expenditure awaiting decision: {len(queue)} item(s).")
    expiring = budget_reports.expiring_soon(store, today=as_of)
    for row in expiring:
        lines.append(f"Expiring soon: {row['code']} ends {row['end_date']}.")
    lines.append("Pending spend claims from entry; commitments reserve until converted.")
    return "\n".join(lines)
