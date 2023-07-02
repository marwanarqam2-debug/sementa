"""Budget scenarios: what-if modelling before money moves.

Reallocation, extension, and award amendment are decisions with
consequences that are easier to see before they are recorded.
These models run the arithmetic without writing anything: what a
virement does to both lines, whether an extension rescues burn
pace, and how much headroom an amendment actually buys.

Using previews well:

- Preview every virement above a trivial amount before recording.
- Show the source line after-state to the line owner, not just
  the target line that gains money.
- Treat shortfall figures as negotiation starting points with
  the funder, not as rounding errors to absorb silently.
- Preview extensions against pace, not hope: if days needed
  exceed the extension, plan spend acceleration or hand-back.
- Preview amendments against allocation, because headroom is
  only real once lines can absorb it within the period.
- Record the decision after previewing; previews write nothing,
  so the audit trail begins at the recorded action.
- Re-preview after any spend decision that changes unclaimed
  balances, because yesterday's feasible virement may not be.
- Attach preview figures to funder correspondence when asking
  for virement or extension approval.
"""

import datetime

from sementa import budget, budget_reports, validation
from sementa.errors import RuleRefusedError
from sementa.store import Store


def reallocation_preview(
    store: Store, from_line_id: int, to_line_id: int, amount: str
) -> dict[str, object]:
    """What a proposed virement does to source and target lines."""
    cents = budget.positive_cents("amount", validation.parse_money_cents("amount", amount))
    source = budget.get_line(store, from_line_id)
    target = budget.get_line(store, to_line_id)
    if source.grant_id != target.grant_id:
        raise RuleRefusedError("reallocation stays within one grant")
    source_balance = budget.line_balance(store, from_line_id)
    available = int(str(source_balance["available_cents"]))
    return {
        "grant_code": source_balance["grant_code"],
        "amount_cents": cents,
        "feasible": cents <= available,
        "source_category": source.category,
        "source_available_before": available,
        "source_available_after": available - cents,
        "target_category": target.category,
        "target_allocated_before": target.allocated_cents,
        "target_allocated_after": target.allocated_cents + cents,
        "shortfall_cents": max(0, cents - available),
        "reading": (
            "feasible from unclaimed money"
            if cents <= available
            else "exceeds unclaimed money; claimed funds cannot move"
        ),
    }


def extension_preview(
    store: Store,
    grant_id: int,
    new_end_date: str,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a no-cost extension rescues burn pace."""
    grant = budget.get_grant(store, grant_id)
    proposed_end = validation.parse_date("new_end_date", new_end_date)
    as_of = validation.resolve_today(today)
    summary = budget_reports.grant_summary(store, grant_id)
    approved = int(str(summary["approved_cents"]))
    unclaimed = int(str(summary["unclaimed_cents"]))
    elapsed = max((as_of - grant.start_date).days + 1, 0)
    daily_pace = approved / elapsed if elapsed and approved else 0.0
    days_needed = unclaimed / daily_pace if daily_pace else None
    extension_days = (proposed_end - grant.end_date).days
    return {
        "grant_code": grant.code,
        "current_end_date": grant.end_date.isoformat(),
        "proposed_end_date": proposed_end.isoformat(),
        "extension_days": extension_days,
        "unclaimed_cents": unclaimed,
        "days_to_spend_unclaimed_at_pace": (
            round(days_needed, 1) if days_needed is not None else None
        ),
        "rescues_pace": bool(
            days_needed is not None
            and as_of + datetime.timedelta(days=int(days_needed)) <= proposed_end
        ),
        "reading": (
            "extension covers the remaining spend at current pace"
            if days_needed is not None
            and as_of + datetime.timedelta(days=int(days_needed)) <= proposed_end
            else "extension alone does not fix pace; spend or hand back"
        ),
    }


def amendment_preview(store: Store, grant_id: int, new_award: str) -> dict[str, object]:
    """Headroom an award amendment buys, against current allocation."""
    grant = budget.get_grant(store, grant_id)
    cents = budget.positive_cents("new_award", validation.parse_money_cents("new_award", new_award))
    summary = budget_reports.grant_summary(store, grant_id)
    allocated = int(str(summary["allocated_cents"]))
    return {
        "grant_code": grant.code,
        "current_award_cents": grant.award_cents,
        "proposed_award_cents": cents,
        "change_cents": cents - grant.award_cents,
        "allocated_cents": allocated,
        "headroom_after_cents": cents - allocated,
        "feasible": cents >= allocated,
        "reading": (
            "amendment leaves allocatable headroom"
            if cents > allocated
            else "amendment exactly covers allocation"
            if cents == allocated
            else "amendment below allocation; lines must shrink first"
        ),
    }
