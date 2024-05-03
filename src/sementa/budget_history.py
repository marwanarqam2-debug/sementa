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

from sementa import budget, budget_reports, guidance, validation
from sementa.store import Store


def grant_timeline(store: Store, grant_id: int) -> list[dict[str, object]]:
    """Every dated event on one grant, chronological."""
    grant = budget.get_grant(store, grant_id)
    events = [
        guidance.timeline_event(
            grant.start_date,
            "period_start",
            f"award {validation.format_money(grant.award_cents)} from {grant.funder}",
        ),
        guidance.timeline_event(grant.end_date, "period_end", f"status {grant.status}"),
    ]
    for deadline in budget.list_deadlines(store, grant_id):
        submitted = (
            f", submitted {deadline.submitted_date.isoformat()}" if deadline.submitted_date else ""
        )
        events.append(
            guidance.timeline_event(
                deadline.due_date, f"report_{deadline.kind}", deadline.status + submitted
            )
        )
    for move in budget.list_reallocations(store, grant_id):
        events.append(
            guidance.timeline_event(
                move.moved_date,
                "reallocation",
                f"{validation.format_money(move.amount_cents)} moved: {move.reason}",
            )
        )
    if grant.closed_date is not None:
        events.append(
            guidance.timeline_event(
                grant.closed_date,
                grant.status,
                grant.termination_reason or "books settled",
            )
        )
    return guidance.chronological(events, stamp_key="grant_code", stamp=grant.code)


def portfolio_history(store: Store) -> dict[str, object]:
    """Grant portfolio by year: awards, closures, and live exposure."""
    grants = budget.list_grants(store, limit=10000)
    yearly = guidance.yearly_counts(
        ("grants_started", [grant.start_date.year for grant in grants]),
        (
            "grants_closed",
            [grant.closed_date.year for grant in grants if grant.closed_date is not None],
        ),
    )
    awards: dict[int, int] = {}
    for grant in grants:
        awards[grant.start_date.year] = awards.get(grant.start_date.year, 0) + grant.award_cents
    for row in yearly:
        row["award_cents"] = awards.get(int(str(row["year"])), 0)
    live = [grant for grant in grants if grant.is_live]
    return {
        "total_grants": len(grants),
        "live_grants": len(live),
        "live_award_cents": sum(grant.award_cents for grant in live),
        "funders": sorted({grant.funder for grant in grants}),
        "yearly": yearly,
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
