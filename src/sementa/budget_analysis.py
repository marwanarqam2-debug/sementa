"""Budget analysis: forecasts, concentration, and approval flow.

Burn rate says where a grant stands; analysis says where it is
heading -- when unclaimed money runs out at the current pace,
whether the portfolio depends on one funder, which categories
carry the risk, and whether approvals move fast enough to keep
fieldwork funded. Every forecast states its basis so a straight
line is never mistaken for a promise.

Reading the analysis:

- Exhaustion forecasts assume pace continues; seasonal fieldwork
  makes straight lines optimistic in quiet months.
- Concentration above sixty percent in one funder is a strategy
  question, not a finance error.
- Category risk ranks pressure, not importance; staff pressure
  and consumables pressure need different responses.
- Approval throughput below the stale threshold keeps fieldwork
  funded; above it, pending spend becomes a hidden overdraft.
- Re-run analysis after reallocations, because category risk
  moves with the money.
"""

import datetime
import statistics

from sementa import budget, budget_reports, declarations, validation
from sementa.store import Store


def exhaustion_forecast(
    store: Store, grant_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """When unclaimed money runs out at the approved-spend pace."""
    grant = budget.get_grant(store, grant_id)
    summary = budget_reports.grant_summary(store, grant_id)
    as_of = validation.resolve_today(today)
    approved = int(str(summary["approved_cents"]))
    unclaimed = int(str(summary["unclaimed_cents"]))
    elapsed_days = max((as_of - grant.start_date).days + 1, 0)
    if approved <= 0 or elapsed_days <= 0:
        return {
            "grant_code": grant.code,
            "forecast": False,
            "reason": "no approved spend yet; no pace to extend",
            "unclaimed_cents": unclaimed,
        }
    daily_pace = approved / elapsed_days
    days_to_exhaustion = unclaimed / daily_pace if daily_pace else None
    exhaustion_date = (
        as_of + datetime.timedelta(days=int(days_to_exhaustion))
        if days_to_exhaustion is not None
        else None
    )
    return {
        "grant_code": grant.code,
        "forecast": True,
        "daily_approved_pace_cents": round(daily_pace, 2),
        "unclaimed_cents": unclaimed,
        "days_to_exhaustion": round(days_to_exhaustion, 1) if days_to_exhaustion else None,
        "exhaustion_date": exhaustion_date.isoformat() if exhaustion_date else None,
        "grant_end_date": grant.end_date.isoformat(),
        "exhausts_before_end": bool(exhaustion_date and exhaustion_date < grant.end_date),
        "basis": "approved spend pace since grant start, straight-line",
    }


def funder_concentration(store: Store) -> dict[str, object]:
    """How exposed the collection is to any single funder."""
    totals = budget_reports.funder_totals(store)
    awards = [int(str(row["award_cents"])) for row in totals]
    total_award = sum(awards)
    shares = sorted(
        (
            {
                "funder": row["funder"],
                "award_cents": row["award_cents"],
                "share_percent": validation.percent(int(str(row["award_cents"])), total_award),
                "grants": row["grants"],
            }
            for row in totals
        ),
        key=lambda row: -int(str(row["award_cents"])),
    )
    largest_share = float(str(shares[0]["share_percent"] or 0.0)) if shares else 0.0
    herfindahl = round(
        sum((award / total_award) ** 2 for award in awards) if total_award else 0.0, 4
    )
    return {
        "funders": shares,
        "total_award_cents": total_award,
        "largest_funder_share_percent": largest_share,
        "herfindahl_index": herfindahl,
        "concentration": (
            "high" if largest_share >= 60.0 else "moderate" if largest_share >= 35.0 else "spread"
        ),
    }


def category_risk(store: Store, *, grant_id: int | None = None) -> list[dict[str, object]]:
    """Budget categories ranked by claim pressure and pending load."""
    rows = budget_reports.remaining_by_category(store, grant_id=grant_id)
    risks: list[dict[str, object]] = []
    for row in rows:
        allocated = int(str(row["allocated_cents"]))
        claimed = allocated - int(str(row["available_cents"]))
        claimed_percent = validation.percent(claimed, allocated)
        pending = int(str(row["pending_cents"]))
        risks.append(
            {
                "category": row["category"],
                "allocated_cents": allocated,
                "claimed_percent": claimed_percent,
                "pending_cents": pending,
                "available_cents": row["available_cents"],
                "risk": (
                    "exhausted"
                    if allocated and claimed_percent is not None and claimed_percent >= 90.0
                    else "pressured"
                    if claimed_percent is not None and claimed_percent >= 70.0
                    else "comfortable"
                    if allocated
                    else "unfunded"
                ),
            }
        )
    risks.sort(key=lambda row: -(float(str(row["claimed_percent"] or 0.0))))
    return risks


def approval_throughput(store: Store) -> dict[str, object]:
    """How fast pending expenditure gets decided, and by whom."""
    rows = store.query_dicts(
        "SELECT status, decided_by, spent_date, decided_date, amount_cents"
        " FROM expenditures ORDER BY spent_date, id"
    )
    decided = [row for row in rows if row["status"] in {"approved", "rejected"}]
    pending = [row for row in rows if row["status"] == "pending"]
    lags = [
        (
            datetime.date.fromisoformat(str(row["decided_date"]))
            - datetime.date.fromisoformat(str(row["spent_date"]))
        ).days
        for row in decided
        if row["decided_date"]
    ]
    approvers: dict[str, int] = {}
    for row in decided:
        approvers[str(row["decided_by"])] = approvers.get(str(row["decided_by"]), 0) + 1
    return {
        "expenditures": len(rows),
        "decided": len(decided),
        "pending": len(pending),
        "approval_rate_percent": validation.percent(
            sum(1 for row in decided if row["status"] == "approved"), len(decided)
        ),
        "median_decision_lag_days": statistics.median(lags) if lags else None,
        "slowest_decision_lag_days": max(lags) if lags else None,
        "decisions_by_approver": approvers,
        "stale_threshold_days": declarations.EXPENDITURE_STALE_DAYS,
    }
