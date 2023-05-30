"""Budget lines: dividing an award and moving money between lines.

Split from budget at the grant/line seam: budget owns the grant
lifecycle and claim arithmetic; this module owns allocation --
creating lines within the award ceiling and reallocating only
unclaimed money, on the record.
"""

import datetime

from sementa import validation
from sementa.budget import (
    BudgetLine,
    BudgetReallocation,
    _allocated_total,
    _require_live,
    claims_cents,
    get_grant,
    get_line,
    positive_cents,
    resolve_when,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import record_from_row
from sementa.store import Store, transactional


@transactional
def add_budget_line(
    store: Store,
    grant_id: int,
    *,
    category: str,
    allocated: str,
    label: str = "",
    notes: str = "",
) -> BudgetLine:
    """Allocate part of the award to a category line.

    A category may carry several labelled lines (two field seasons,
    two posts); same category and label twice is a conflict. A zero
    line is a placeholder to reallocate into later.
    """
    grant = get_grant(store, grant_id)
    _require_live(grant, "add budget lines")
    values = {
        **validation.field_values(
            "category@BUDGET_CATEGORIES label:opt120 allocated_cents:money notes:opt",
            category=category,
            label=label,
            allocated_cents=allocated,
            notes=notes,
        ),
        "grant_id": grant_id,
    }
    duplicate = store.fetch_one(
        "SELECT id FROM budget_lines WHERE grant_id = ? AND category = ? AND label = ?",
        (grant_id, values["category"], values["label"]),
    )
    if duplicate is not None:
        raise ConflictError(f"grant {grant.code} already has a {category} line {label!r}")
    total = _allocated_total(store, grant_id) + int(str(values["allocated_cents"]))
    if total > grant.award_cents:
        raise RuleRefusedError(
            f"allocations would reach {validation.format_money(total)}, above the"
            f" {validation.format_money(grant.award_cents)} award on {grant.code}"
        )
    line_id = store.create_record(
        "budget_lines",
        values,
        "budget.line",
        "grant",
        f"{category} {validation.format_money(int(str(values['allocated_cents'])))}"
        f" on {grant.code}",
    )
    return get_line(store, line_id)


@transactional
def reallocate(
    store: Store,
    *,
    from_line_id: int,
    to_line_id: int,
    amount: str,
    reason: str,
    moved_date: str | None = None,
    today: datetime.date | None = None,
) -> BudgetReallocation:
    """Move allocation between lines of one grant, on the record.

    Only unclaimed money moves, so a virement cannot manufacture an
    overspend; the move is an append-only row as well as an audit
    entry, because funders ask for the virement history itself.
    """
    note = validation.require_reason(reason)
    cents = positive_cents("amount", validation.parse_money_cents("amount", amount))
    if from_line_id == to_line_id:
        raise ValidationError("from_line_id and to_line_id must differ")
    source, target = get_line(store, from_line_id), get_line(store, to_line_id)
    if source.grant_id != target.grant_id:
        raise RuleRefusedError("reallocation stays within one grant")
    grant = get_grant(store, source.grant_id)
    _require_live(grant, "reallocate")
    moved = resolve_when("moved_date", moved_date, today)
    if grant.status == "active" and moved > grant.end_date:
        raise RuleRefusedError(f"moved_date {moved} is after grant end {grant.end_date}")
    available = source.allocated_cents - sum(claims_cents(store, from_line_id))
    if cents > available:
        raise RuleRefusedError(
            f"only {validation.format_money(available)} is unclaimed on the"
            f" {source.category} line of {grant.code}"
        )
    store.update_field(
        "budget_lines", "allocated_cents", source.allocated_cents - cents, from_line_id
    )
    store.update_field(
        "budget_lines", "allocated_cents", target.allocated_cents + cents, to_line_id
    )
    move_id = store.create_record(
        "budget_reallocations",
        {
            "grant_id": grant.id,
            "from_line_id": from_line_id,
            "to_line_id": to_line_id,
            "amount_cents": cents,
            "moved_date": moved.isoformat(),
            "reason": note,
        },
        "budget.reallocate",
        "grant",
        f"{validation.format_money(cents)} {source.category} -> {target.category}: {note}",
    )
    return record_from_row(
        BudgetReallocation, store.require_row("reallocation", "budget_reallocations", move_id)
    )
