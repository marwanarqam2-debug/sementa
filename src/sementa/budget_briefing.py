"""Budget briefings: grant pages for managers and funders.

Reports return rows; briefings return pages -- the one-page grant
summary a manager reads before a funder call, the letter that
accompanies a report deadline, and the line card pinned to a
project wall. Money is rendered in USD from integer cents, with
claimed, reserved, and unclaimed kept visibly separate because
conflating them is how overspend surprises happen.
"""

import datetime
from typing import cast

from sementa import budget, budget_reports, validation
from sementa.store import Store


def _rows(summary: dict[str, object], key: str) -> list[dict[str, object]]:
    return cast("list[dict[str, object]]", summary[key])


def _usd(cents: object) -> str:
    return validation.format_money(int(str(cents)))


def grant_briefing(store: Store, grant_id: int, *, today: datetime.date | None = None) -> str:
    """One grant on one page: award, lines, deadlines, pace."""
    grant = budget.get_grant(store, grant_id)
    summary = budget_reports.grant_summary(store, grant_id)
    burn = budget_reports.burn_rate(store, grant_id=grant_id, today=today)[0]
    lines = [
        f"GRANT {grant.code} -- {grant.title}",
        f"Funder {grant.funder}"
        + (f" (reference {grant.funder_reference})" if grant.funder_reference else ""),
        f"Award {_usd(grant.award_cents)} {grant.currency},"
        f" {grant.start_date.isoformat()} to {grant.end_date.isoformat()}"
        f" ({grant.period_days} days), status {grant.status}",
        f"Allocated {_usd(summary['allocated_cents'])};"
        f" unallocated {_usd(summary['unallocated_cents'])}",
        f"Approved {_usd(summary['approved_cents'])};"
        f" pending {_usd(summary['pending_cents'])};"
        f" reserved {_usd(summary['reserved_cents'])}",
        f"Remaining {_usd(summary['remaining_cents'])};"
        f" unclaimed {_usd(summary['unclaimed_cents'])}"
        f" ({summary['spent_percent']} percent spent)",
        f"Burn pace {burn['pace']}: {burn['spent_percent']} percent spent"
        f" against {burn['elapsed_percent']} percent of period elapsed",
    ]
    for line in _rows(summary, "lines"):  # type: ignore[union-attr]
        lines.append(
            f"  {line['category']}"
            + (f" ({line['label']})" if line["label"] else "")
            + f": allocated {_usd(line['allocated_cents'])},"
            f" available {_usd(line['available_cents'])}"
        )
    for deadline in _rows(summary, "deadlines"):  # type: ignore[union-attr]
        lines.append(f"Report {deadline['kind']} due {deadline['due_date']}: {deadline['status']}")
    for move in _rows(summary, "reallocations"):  # type: ignore[union-attr]
        lines.append(
            f"Reallocated {_usd(move['amount_cents'])} on {move['moved_date']}:"
            f" {move['reason']}"
        )
    if grant.status == "terminated":
        lines.append(f"Terminated: {grant.termination_reason}")
    if grant.notes:
        lines.append(f"Notes: {grant.notes}")
    return "\n".join(lines)


def funder_letter(store: Store, grant_id: int, *, today: datetime.date | None = None) -> str:
    """Draft covering letter for the next funder report."""
    grant = budget.get_grant(store, grant_id)
    summary = budget_reports.grant_summary(store, grant_id)
    as_of = validation.resolve_today(today)
    pending_deadlines = [
        row
        for row in _rows(summary, "deadlines")
        if row["status"] == "pending"  # type: ignore[union-attr]
    ]
    lines = [
        f"Dear {grant.funder},",
        f"Re: {grant.title} ({grant.code}"
        + (f", your reference {grant.funder_reference}" if grant.funder_reference else "")
        + ")",
        f"As of {as_of.isoformat()}, {_usd(summary['approved_cents'])} of the"
        f" {_usd(grant.award_cents)} award has been spent and approved,",
        f"with {_usd(summary['pending_cents'])} awaiting approval and"
        f" {_usd(summary['reserved_cents'])} committed to planned purchases.",
        f"Unclaimed balance stands at {_usd(summary['unclaimed_cents'])}"
        f" for the period ending {grant.end_date.isoformat()}.",
    ]
    if pending_deadlines:
        next_deadline = pending_deadlines[0]
        lines.append(
            f"Our next {next_deadline['kind']} report is due"
            f" {next_deadline['due_date']} and is in preparation."
        )
    else:
        lines.append("No funder report is currently outstanding.")
    lines.append("Detailed line balances are available in the accompanying export.")
    lines.append("Yours faithfully,")
    lines.append("The collection manager")
    return "\n".join(lines)


def line_card(store: Store, line_id: int) -> str:
    """Wall card for one budget line: allocation and claim state."""
    line = budget.get_line(store, line_id)
    grant = budget.get_grant(store, line.grant_id)
    balance = budget.line_balance(store, line_id)
    return "\n".join(
        [
            f"BUDGET LINE {line.category}"
            + (f" -- {line.label}" if line.label else "")
            + f" on grant {grant.code}",
            f"Allocated {_usd(balance['allocated_cents'])} of"
            f" {_usd(grant.award_cents)} award from {grant.funder}",
            f"Approved {_usd(balance['approved_cents'])};"
            f" pending {_usd(balance['pending_cents'])};"
            f" reserved {_usd(balance['reserved_cents'])}",
            f"Available {_usd(balance['available_cents'])}"
            f" ({balance['claimed_percent']} percent claimed)",
            "Pending spend claims immediately; approval cannot discover overspend.",
            "Commitments reserve funds until spend converts them.",
        ]
    )
