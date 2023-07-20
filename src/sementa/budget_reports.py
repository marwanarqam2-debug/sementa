"""Budget reports: burn rate, balances, deadlines, approval queues.

The grant register answers what was awarded; these reports answer
whether the money is keeping pace with the calendar -- spend ahead
of elapsed period is a grant that runs dry early, spend far behind
is one that hands money back, and both are visible here while
there is still time to reallocate. All amounts are integer cents,
with a formatted USD twin only where a human reads one number.
"""

import datetime

from sementa import budget, declarations, validation
from sementa.store import Store

# Per-grant aggregates as correlated subqueries: joining lines,
# expenditures, and commitments in one FROM would fan out and
# multiply every sum, so each total is computed on its own.
_GRANT_TOTALS = (
    "SELECT g.id AS grant_id, g.code AS code, g.title AS title,"
    " g.funder AS funder, g.status AS status,"
    " g.start_date AS start_date, g.end_date AS end_date,"
    " g.closed_date AS closed_date, g.award_cents AS award_cents,"
    " COALESCE((SELECT SUM(allocated_cents) FROM budget_lines"
    "  WHERE grant_id = g.id), 0) AS allocated_cents,"
    " COALESCE((SELECT SUM(e.amount_cents) FROM expenditures AS e"
    "  JOIN budget_lines AS l ON l.id = e.line_id"
    "  WHERE l.grant_id = g.id AND e.status = 'approved'), 0)"
    "  AS approved_cents,"
    " COALESCE((SELECT SUM(e.amount_cents) FROM expenditures AS e"
    "  JOIN budget_lines AS l ON l.id = e.line_id"
    "  WHERE l.grant_id = g.id AND e.status = 'pending'), 0)"
    "  AS pending_cents,"
    " COALESCE((SELECT SUM(c.amount_cents - COALESCE("
    "   (SELECT SUM(e.amount_cents) FROM expenditures AS e"
    "    WHERE e.commitment_id = c.id"
    "    AND e.status IN ('pending', 'approved')), 0))"
    "  FROM commitments AS c JOIN budget_lines AS l ON l.id = c.line_id"
    "  WHERE l.grant_id = g.id AND c.status = 'open'), 0) AS reserved_cents"
    " FROM grants AS g"
)


def _grant_rows(
    store: Store, where: str, parameters: tuple[object, ...] = ()
) -> list[dict[str, object]]:
    """Grant totals for a fixed WHERE clause written in this module."""
    rows = store.query_dicts(_GRANT_TOTALS + where + " ORDER BY g.end_date, g.code", parameters)
    for row in rows:
        award = int(str(row["award_cents"]))
        approved = int(str(row["approved_cents"]))
        claimed = approved + int(str(row["pending_cents"])) + int(str(row["reserved_cents"]))
        row["unallocated_cents"] = award - int(str(row["allocated_cents"]))
        row["remaining_cents"] = award - approved
        row["unclaimed_cents"] = int(str(row["allocated_cents"])) - claimed
        row["spent_percent"] = round(100.0 * approved / award, 1) if award else None
    return rows


def grant_summary(store: Store, grant_id: int) -> dict[str, object]:
    """One grant: award, lines with balances, deadlines, virements."""
    grant = budget.get_grant(store, grant_id)
    lines = [
        budget.line_balance(store, line.id) for line in budget.list_lines(store, grant_id=grant_id)
    ]
    totals = _grant_rows(store, " WHERE g.id = ?", (grant_id,))[0]
    return {
        "grant": grant.as_dict(),
        "award_usd": validation.format_money(grant.award_cents),
        "remaining_usd": validation.format_money(int(str(totals["remaining_cents"]))),
        **{
            key: totals[key]
            for key in (
                "allocated_cents",
                "unallocated_cents",
                "approved_cents",
                "pending_cents",
                "reserved_cents",
                "remaining_cents",
                "unclaimed_cents",
                "spent_percent",
            )
        },
        "lines": lines,
        "deadlines": [row.as_dict() for row in budget.list_deadlines(store, grant_id)],
        "reallocations": [row.as_dict() for row in budget.list_reallocations(store, grant_id)],
    }


def burn_rate(
    store: Store, *, grant_id: int | None = None, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Approved spend against elapsed period, live grants by default.

    ``variance_points`` is spent minus elapsed percent: positive
    beyond the declarations band is burning too fast, negative
    beyond it is underspending toward a hand-back. The projection
    extends today's pace to the period end; before the start (or
    with nothing spent) there is no pace to extend.
    """
    as_of = validation.resolve_today(today)
    if grant_id is not None:
        budget.get_grant(store, grant_id)
        rows = _grant_rows(store, " WHERE g.id = ?", (grant_id,))
    else:
        rows = _grant_rows(store, " WHERE g.status IN ('proposed', 'active')")
    band = declarations.BURN_VARIANCE_POINTS
    for row in rows:
        start = datetime.date.fromisoformat(str(row["start_date"]))
        end = datetime.date.fromisoformat(str(row["end_date"]))
        period = (end - start).days + 1
        elapsed = min(max((as_of - start).days + 1, 0), period)
        elapsed_percent = round(100.0 * elapsed / period, 1)
        spent_percent = float(str(row["spent_percent"] or 0.0))
        variance = round(spent_percent - elapsed_percent, 1)
        approved = int(str(row["approved_cents"]))
        row["elapsed_percent"] = elapsed_percent
        row["variance_points"] = variance
        row["pace"] = "ahead" if variance > band else "behind" if variance < -band else "on_track"
        row["projected_spend_cents"] = (
            round(approved * period / elapsed) if elapsed and approved else None
        )
        row["days_remaining"] = (end - as_of).days
    return rows


def remaining_by_category(store: Store, *, grant_id: int | None = None) -> list[dict[str, object]]:
    """Allocated, claimed, and available cents per budget category.

    Every category appears even at zero, so a missing equipment
    line reads as a decision, not an omission. Without a grant,
    live grants only: closed money is history, in unspent balances.
    Computed from line balances, so the reserve arithmetic lives
    in exactly one place (budget.claims_cents).
    """
    if grant_id is not None:
        budget.get_grant(store, grant_id)
        lines = budget.list_lines(store, grant_id=grant_id, limit=10000)
    else:
        lines = [
            line
            for line in budget.list_lines(store, limit=10000)
            if budget.get_grant(store, line.grant_id).is_live
        ]
    totals = {
        category: {
            "category": category,
            "allocated_cents": 0,
            "approved_cents": 0,
            "pending_cents": 0,
            "reserved_cents": 0,
        }
        for category in declarations.BUDGET_CATEGORIES
    }
    for line in lines:
        balance = budget.line_balance(store, line.id)
        entry = totals[line.category]
        for key in ("allocated_cents", "approved_cents", "pending_cents", "reserved_cents"):
            entry[key] = int(str(entry[key])) + int(str(balance[key]))
    result: list[dict[str, object]] = []
    for category in declarations.BUDGET_CATEGORIES:
        entry = totals[category]
        allocated = int(str(entry["allocated_cents"]))
        claimed = sum(
            int(str(entry[key])) for key in ("approved_cents", "pending_cents", "reserved_cents")
        )
        result.append(
            {
                **entry,
                "available_cents": allocated - claimed,
                "remaining_cents": allocated - int(str(entry["approved_cents"])),
                "claimed_percent": (round(100.0 * claimed / allocated, 1) if allocated else None),
            }
        )
    return result


def expiring_soon(
    store: Store,
    *,
    days: int = declarations.GRANT_EXPIRY_WARNING_DAYS,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Active grants ending within the window, overdue ends included.

    A grant still active past its end date is the worst row here,
    not an excluded one: its spend window has shut under it.
    """
    window = validation.require_int("days", days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon = (as_of + datetime.timedelta(days=window)).isoformat()
    rows = _grant_rows(store, " WHERE g.status = 'active' AND g.end_date <= ?", (horizon,))
    for row in rows:
        row["days_remaining"] = (datetime.date.fromisoformat(str(row["end_date"])) - as_of).days
    return rows


def reporting_due(
    store: Store, *, days: int = 30, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Pending funder reports due within the window, overdue first."""
    window = validation.require_int("days", days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon = (as_of + datetime.timedelta(days=window)).isoformat()
    rows = store.query_dicts(
        "SELECT d.id AS deadline_id, g.code AS grant_code, g.funder AS funder,"
        " d.kind AS kind, d.due_date AS due_date, g.status AS grant_status"
        " FROM grant_report_deadlines AS d JOIN grants AS g ON g.id = d.grant_id"
        " WHERE d.status = 'pending' AND d.due_date <= ?"
        " ORDER BY d.due_date, g.code",
        (horizon,),
    )
    for row in rows:
        due = datetime.date.fromisoformat(str(row["due_date"]))
        row["days_until_due"] = (due - as_of).days
        row["overdue"] = due < as_of
    return rows


def unspent_balances(store: Store) -> list[dict[str, object]]:
    """What closed and terminated grants handed back, worst first."""
    rows = _grant_rows(store, " WHERE g.status IN ('closed', 'terminated')")
    for row in rows:
        row["unspent_cents"] = row["remaining_cents"]
        row["unspent_percent"] = (
            round(100.0 * int(str(row["remaining_cents"])) / int(str(row["award_cents"])), 1)
            if int(str(row["award_cents"]))
            else None
        )
    rows.sort(key=lambda row: -int(str(row["unspent_cents"])))
    return rows


def _pending_rows(store: Store, as_of: datetime.date) -> list[dict[str, object]]:
    rows = store.query_dicts(
        "SELECT e.id AS expenditure_id, e.code AS code, g.code AS grant_code,"
        " l.category AS category, e.payee AS payee, e.spent_date AS spent_date,"
        " e.amount_cents AS amount_cents"
        " FROM expenditures AS e JOIN budget_lines AS l ON l.id = e.line_id"
        " JOIN grants AS g ON g.id = l.grant_id"
        " WHERE e.status = 'pending' ORDER BY e.spent_date, e.code"
    )
    for row in rows:
        spent = datetime.date.fromisoformat(str(row["spent_date"]))
        row["days_waiting"] = (as_of - spent).days
    return rows


def unapproved_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Pending expenditure oldest first, aged from its spend date."""
    return _pending_rows(store, validation.resolve_today(today))


def expenditure_ageing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The unapproved queue bucketed by age, count and cents each."""
    as_of = validation.resolve_today(today)
    buckets = {
        name: {"expenditures": 0, "amount_cents": 0}
        for name in ("0_7_days", "8_30_days", "31_90_days", "over_90_days")
    }
    for row in _pending_rows(store, as_of):
        waiting = int(str(row["days_waiting"]))
        name = (
            "0_7_days"
            if waiting <= 7
            else "8_30_days"
            if waiting <= 30
            else "31_90_days"
            if waiting <= 90
            else "over_90_days"
        )
        buckets[name]["expenditures"] += 1
        buckets[name]["amount_cents"] += int(str(row["amount_cents"]))
    return {
        "as_of": as_of.isoformat(),
        "pending": sum(bucket["expenditures"] for bucket in buckets.values()),
        "pending_cents": sum(bucket["amount_cents"] for bucket in buckets.values()),
        "buckets": buckets,
    }


def stale_commitments(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open reservations past their expected date or long unsettled.

    A commitment that never liquidates is budget frozen against a
    purchase that is not coming; cancelling it frees the line.
    """
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT c.id AS commitment_id, c.code AS code, g.code AS grant_code,"
        " l.category AS category, c.supplier AS supplier,"
        " c.committed_date AS committed_date, c.expected_date AS expected_date,"
        " c.amount_cents - COALESCE((SELECT SUM(e.amount_cents)"
        "  FROM expenditures AS e WHERE e.commitment_id = c.id"
        "  AND e.status IN ('pending', 'approved')), 0) AS reserved_cents"
        " FROM commitments AS c JOIN budget_lines AS l ON l.id = c.line_id"
        " JOIN grants AS g ON g.id = l.grant_id"
        " WHERE c.status = 'open' AND (c.expected_date < ?"
        "  OR c.committed_date <= date(?, '-90 days'))"
        " ORDER BY c.committed_date, c.code",
        (as_of.isoformat(), as_of.isoformat()),
    )
    for row in rows:
        committed = datetime.date.fromisoformat(str(row["committed_date"]))
        row["days_open"] = (as_of - committed).days
    return rows


def spend_by_month(store: Store, grant_id: int) -> list[dict[str, object]]:
    """Approved spend per calendar month for one grant, cumulative."""
    budget.get_grant(store, grant_id)
    rows = store.query_dicts(
        "SELECT strftime('%Y-%m', e.spent_date) AS month,"
        " SUM(e.amount_cents) AS approved_cents, COUNT(*) AS expenditures"
        " FROM expenditures AS e JOIN budget_lines AS l ON l.id = e.line_id"
        " WHERE l.grant_id = ? AND e.status = 'approved'"
        " GROUP BY month ORDER BY month",
        (grant_id,),
    )
    running = 0
    for row in rows:
        running += int(str(row["approved_cents"]))
        row["cumulative_cents"] = running
    return rows


def funder_totals(store: Store) -> list[dict[str, object]]:
    """Award, approved, and remaining cents grouped by funder."""
    rows = _grant_rows(store, "")
    funders: dict[str, dict[str, object]] = {}
    for row in rows:
        entry = funders.setdefault(
            str(row["funder"]),
            {
                "funder": row["funder"],
                "grants": 0,
                "live_grants": 0,
                "award_cents": 0,
                "approved_cents": 0,
                "remaining_cents": 0,
            },
        )
        entry["grants"] = int(str(entry["grants"])) + 1
        if row["status"] in ("proposed", "active"):
            entry["live_grants"] = int(str(entry["live_grants"])) + 1
        for key in ("award_cents", "approved_cents", "remaining_cents"):
            entry[key] = int(str(entry[key])) + int(str(row[key]))
    return [funders[name] for name in sorted(funders)]


def exhausted_lines(store: Store, *, threshold_percent: int = 90) -> list[dict[str, object]]:
    """Live lines at or past a claimed share of their allocation."""
    threshold = validation.require_int(
        "threshold_percent", threshold_percent, minimum=1, maximum=100
    )
    rows: list[dict[str, object]] = []
    for line in budget.list_lines(store, limit=10000):
        grant = budget.get_grant(store, line.grant_id)
        if grant.status != "active" or not line.allocated_cents:
            continue
        balance = budget.line_balance(store, line.id)
        if float(str(balance["claimed_percent"] or 0.0)) >= threshold:
            rows.append(balance)
    rows.sort(key=lambda row: -float(str(row["claimed_percent"] or 0.0)))
    return rows


def budget_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    as_of = validation.resolve_today(today)
    overdue_reports = [row for row in reporting_due(store, days=0, today=as_of) if row["overdue"]]
    expiring = expiring_soon(store, today=as_of)
    ageing = expenditure_ageing(store, today=as_of)
    stale_approvals = sum(
        1
        for row in unapproved_queue(store, today=as_of)
        if int(str(row["days_waiting"])) > declarations.EXPENDITURE_STALE_DAYS
    )
    past_end = [row for row in expiring if int(str(row["days_remaining"])) < 0]
    exhausted = exhausted_lines(store)
    live = _grant_rows(store, " WHERE g.status IN ('proposed', 'active')")
    return validation.checked_dashboard(
        (len(overdue_reports), "{n} funder report(s) overdue"),
        (len(past_end), "{n} grant(s) still active past their end date"),
        (int(str(stale_approvals)), "{n} expenditure(s) unapproved over 30 days"),
        (len(exhausted), "{n} budget line(s) at least 90% claimed"),
        grants=store.count("grants"),
        by_status=store.grouped_counts("grants", "status"),
        live_award_cents=sum(int(str(row["award_cents"])) for row in live),
        live_approved_cents=sum(int(str(row["approved_cents"])) for row in live),
        live_remaining_cents=sum(int(str(row["remaining_cents"])) for row in live),
        burn_rate=burn_rate(store, today=as_of),
        remaining_by_category=remaining_by_category(store),
        expiring_soon=expiring,
        overdue_reports=overdue_reports,
        expenditure_ageing=ageing,
        stale_commitments=stale_commitments(store, today=as_of),
        exhausted_lines=exhausted,
    )
