"""Grants and budgets: the money that keeps the collection alive.

A grant is a funder's award for a fixed period, divided into budget
lines by category. Expenditures claim against a line from entry
(pending) through approval; a commitment (purchase order, booked
field trip) reserves funds before an invoice arrives, and spend
raised against it converts reservation into expenditure without
double counting (budget_spend.py). The invariant: approved +
pending + reserved never exceeds a line, allocations never the
award. Money is integer USD cents, not distribution invoicing.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class Grant(TimestampedRecord):
    code: str
    title: str
    funder: str
    funder_reference: str
    award_cents: int
    currency: str
    start_date: datetime.date
    end_date: datetime.date
    status: str
    closed_date: datetime.date | None
    termination_reason: str
    notes: str

    @property
    def period_days(self) -> int:
        return (self.end_date - self.start_date).days + 1

    @property
    def is_live(self) -> bool:
        return self.status in ("proposed", "active")

    DERIVED = ("period_days", "is_live")


class GrantReportDeadline(TimestampedRecord):
    grant_id: int
    kind: str
    due_date: datetime.date
    status: str
    submitted_date: datetime.date | None
    notes: str


class BudgetLine(TimestampedRecord):
    grant_id: int
    category: str
    label: str
    allocated_cents: int
    notes: str


class BudgetReallocation(TimestampedRecord):
    grant_id: int
    from_line_id: int
    to_line_id: int
    amount_cents: int
    moved_date: datetime.date
    reason: str


get_grant = make_getter("grants", "grant", Grant)
get_grant_by_code = make_code_getter("grants", "grant", Grant)
list_grants = make_lister(
    "grants",
    Grant,
    "end_date, code",
    {"status": declarations.GRANT_STATUSES, "funder": None},
)
get_line = make_getter("budget_lines", "budget line", BudgetLine)
list_lines = make_lister(
    "budget_lines",
    BudgetLine,
    "grant_id, category, label, id",
    {"grant_id": None, "category": declarations.BUDGET_CATEGORIES},
)
list_deadlines = make_child_lister(
    "grant_report_deadlines",
    GrantReportDeadline,
    "grants",
    "grant",
    "grant_id",
    "due_date, id",
)
list_reallocations = make_child_lister(
    "budget_reallocations",
    BudgetReallocation,
    "grants",
    "grant",
    "grant_id",
    "moved_date, id",
)


def positive_cents(field: str, cents: int) -> int:
    if cents <= 0:
        raise ValidationError(f"{field} must be positive")
    return cents


def resolve_when(field: str, given: str | None, today: datetime.date | None) -> datetime.date:
    """An optional past date, defaulting to the injectable clock."""
    if given is not None:
        return validation.parse_past_date(field, given, today)
    return validation.resolve_today(today)


def claims_cents(store: Store, line_id: int) -> tuple[int, int, int]:
    """(approved, pending, reserved) cents claimed against a line.

    Reserved is what open commitments hold back after pending and
    approved spend raised against them, so converting a commitment
    into expenditure never double counts the same money.
    """
    row = store.fetch_one(
        "SELECT COALESCE((SELECT SUM(amount_cents) FROM expenditures"
        " WHERE line_id = ? AND status = 'approved'), 0) AS approved,"
        " COALESCE((SELECT SUM(amount_cents) FROM expenditures"
        " WHERE line_id = ? AND status = 'pending'), 0) AS pending,"
        " COALESCE((SELECT SUM(c.amount_cents - COALESCE("
        "  (SELECT SUM(e.amount_cents) FROM expenditures AS e"
        "   WHERE e.commitment_id = c.id"
        "   AND e.status IN ('pending', 'approved')), 0))"
        " FROM commitments AS c WHERE c.line_id = ? AND c.status = 'open'), 0)"
        " AS reserved",
        (line_id, line_id, line_id),
    )
    if row is None:  # pragma: no cover - an aggregate always returns a row
        return 0, 0, 0
    return int(row["approved"]), int(row["pending"]), int(row["reserved"])


def line_balance(store: Store, line_id: int) -> dict[str, object]:
    """One line's allocation against everything claimed on it."""
    line = get_line(store, line_id)
    approved, pending, reserved = claims_cents(store, line_id)
    available = line.allocated_cents - approved - pending - reserved
    return {
        **line.as_dict(),
        "grant_code": get_grant(store, line.grant_id).code,
        "approved_cents": approved,
        "pending_cents": pending,
        "reserved_cents": reserved,
        "available_cents": available,
        "available_usd": validation.format_money(available),
        "claimed_percent": (
            round(100.0 * (line.allocated_cents - available) / line.allocated_cents, 1)
            if line.allocated_cents
            else None
        ),
    }


def _require_live(grant: Grant, action: str) -> None:
    if not grant.is_live:
        raise RuleRefusedError(f"grant {grant.code} is {grant.status}; cannot {action}")


def require_spendable(grant: Grant, on: datetime.date, verb: str) -> None:
    if grant.status != "active":
        raise RuleRefusedError(f"grant {grant.code} is {grant.status}; no {verb} allowed")
    if on < grant.start_date or on > grant.end_date:
        raise RuleRefusedError(
            f"{verb} date {on} is outside grant {grant.code} period"
            f" {grant.start_date} to {grant.end_date}"
        )


def _allocated_total(store: Store, grant_id: int) -> int:
    row = store.fetch_one(
        "SELECT COALESCE(SUM(allocated_cents), 0) AS total" " FROM budget_lines WHERE grant_id = ?",
        (grant_id,),
    )
    return int(row["total"]) if row is not None else 0


def refuse_over_line(grant: Grant, line: BudgetLine, cents: int, claimed: int, noun: str) -> None:
    if claimed + cents > line.allocated_cents:
        raise RuleRefusedError(
            f"{noun} {validation.format_money(cents)} exceeds the"
            f" {validation.format_money(line.allocated_cents - claimed)} unclaimed"
            f" on the {line.category} line of {grant.code}"
        )


@transactional
def create_grant(
    store: Store,
    *,
    code: str,
    title: str,
    funder: str,
    award: str,
    start_date: str,
    end_date: str,
    funder_reference: str = "",
    currency: str = "USD",
    final_report_due: str | None = None,
    notes: str = "",
) -> Grant:
    """Record a proposed grant; it spends nothing until activated.

    Amounts are USD cents, so the currency is stated and closed:
    a foreign award is converted before entry, never mixed in.
    """
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    values = {
        **validation.field_values(
            "title:text200 funder:text160 funder_reference:opt80"
            " award_cents:money currency@GRANT_CURRENCIES notes:opt",
            title=title,
            funder=funder,
            funder_reference=funder_reference,
            award_cents=award,
            currency=currency,
            notes=notes,
        ),
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "status": "proposed",
    }
    positive_cents("award", int(str(values["award_cents"])))
    grant_id = store.create_coded_record("grants", code, values, "grant", "budget.grant")
    if final_report_due is not None:
        add_report_deadline(store, grant_id, kind="final", due_date=final_report_due)
    return get_grant(store, grant_id)


@transactional
def transition_grant(
    store: Store,
    grant_id: int,
    target: str,
    *,
    reason: str = "",
    on_date: str | None = None,
    today: datetime.date | None = None,
) -> Grant:
    """Move a grant proposed -> active -> closed, or to terminated.

    Activation needs a funded budget; closure needs settled books
    (nothing pending, no open commitment), though a final report
    may still be outstanding. Termination rejects pending spend
    and cancels open commitments in the same transaction.
    """
    checked = validation.require_choice("target", target, declarations.GRANT_STATUSES)
    grant = get_grant(store, grant_id)
    when = resolve_when("on_date", on_date, today)
    extra: dict[str, object] = {}
    detail = f"{grant.status} -> {checked}"
    if checked == "active" and _allocated_total(store, grant_id) <= 0:
        raise RuleRefusedError(f"grant {grant.code} has no funded lines; cannot activate")
    if checked == "closed":
        # Literal WHERE fragments only: the store contract is that no
        # caller assembles SQL from parts, even constant ones.
        pending = store.count(
            "expenditures",
            "status = 'pending' AND line_id IN" " (SELECT id FROM budget_lines WHERE grant_id = ?)",
            (grant_id,),
        )
        open_held = store.count(
            "commitments",
            "status = 'open' AND line_id IN" " (SELECT id FROM budget_lines WHERE grant_id = ?)",
            (grant_id,),
        )
        if pending or open_held:
            raise RuleRefusedError(
                f"grant {grant.code} has {pending} unapproved expenditure(s) and"
                f" {open_held} open commitment(s); settle before closing"
            )
        extra["closed_date"] = when.isoformat()
    if checked == "terminated":
        detail = validation.require_reason(reason)
        store.require_privileged("terminate a grant")
        extra = {"closed_date": when.isoformat(), "termination_reason": detail}
    store.transition_record(
        "grants",
        grant,
        checked,
        declarations.GRANT_TRANSITIONS,
        label="grant",
        action=f"budget.{checked}",
        entity="grant",
        detail=detail,
        extra=extra,
    )
    if checked == "terminated":
        store.execute(
            "UPDATE expenditures SET status = 'rejected', decided_by = ?,"
            " decided_date = ?, decision_reason = ?"
            " WHERE status = 'pending' AND line_id IN"
            " (SELECT id FROM budget_lines WHERE grant_id = ?)",
            (store.actor, when.isoformat(), f"grant terminated: {detail}", grant_id),
        )
        store.execute(
            "UPDATE commitments SET status = 'cancelled', cancellation_reason = ?"
            " WHERE status = 'open' AND line_id IN"
            " (SELECT id FROM budget_lines WHERE grant_id = ?)",
            (f"grant terminated: {detail}", grant_id),
        )
    return get_grant(store, grant_id)


@transactional
def amend_award(store: Store, grant_id: int, *, new_award: str, reason: str) -> Grant:
    """A funder supplement or cut; never below what lines allocate."""
    note = validation.require_reason(reason)
    store.require_privileged("amend a grant award")
    grant = get_grant(store, grant_id)
    _require_live(grant, "amend the award")
    cents = positive_cents("new_award", validation.parse_money_cents("new_award", new_award))
    allocated = _allocated_total(store, grant_id)
    if cents < allocated:
        raise RuleRefusedError(
            f"award {validation.format_money(cents)} is below the"
            f" {validation.format_money(allocated)} allocated on {grant.code}"
        )
    store.audited_update(
        "grants",
        "award_cents",
        cents,
        grant_id,
        "budget.amend",
        "grant",
        f"{validation.format_money(grant.award_cents)} ->"
        f" {validation.format_money(cents)}: {note}",
    )
    return get_grant(store, grant_id)


@transactional
def extend_grant(store: Store, grant_id: int, *, new_end_date: str, reason: str) -> Grant:
    """A no-cost extension: the end date moves later, never earlier."""
    note = validation.require_reason(reason)
    store.require_privileged("extend a grant")
    grant = get_grant(store, grant_id)
    _require_live(grant, "extend the period")
    end = validation.parse_date("new_end_date", new_end_date)
    if end <= grant.end_date:
        raise RuleRefusedError(
            f"new end {end} does not extend grant {grant.code} past {grant.end_date}"
        )
    store.audited_update(
        "grants",
        "end_date",
        end.isoformat(),
        grant_id,
        "budget.extend",
        "grant",
        f"{grant.end_date} -> {end}: {note}",
    )
    return get_grant(store, grant_id)


@transactional
def add_report_deadline(
    store: Store, grant_id: int, *, kind: str, due_date: str, notes: str = ""
) -> GrantReportDeadline:
    """A reporting obligation, tracked until submitted or waived.

    Deadlines may fall after the period and be added after closure
    (the final report usually is both); one due before it ends is not.
    """
    grant = get_grant(store, grant_id)
    due = validation.parse_date("due_date", due_date)
    if due < grant.start_date:
        raise ValidationError(f"due_date {due} predates grant start {grant.start_date}")
    if kind == "final" and due < grant.end_date:
        raise ValidationError(f"final report due {due} before grant end {grant.end_date}")
    values = {
        **validation.field_values("kind@GRANT_REPORT_KINDS notes:opt300", kind=kind, notes=notes),
        "grant_id": grant_id,
        "due_date": due.isoformat(),
        "status": "pending",
    }
    deadline_id = store.create_record(
        "grant_report_deadlines",
        values,
        "budget.deadline",
        "grant",
        f"{kind} report due {due} on {grant.code}",
    )
    row = store.require_row("report deadline", "grant_report_deadlines", deadline_id)
    return record_from_row(GrantReportDeadline, row)


@transactional
def settle_report_deadline(
    store: Store,
    deadline_id: int,
    *,
    outcome: str,
    submitted_date: str | None = None,
    reason: str = "",
    today: datetime.date | None = None,
) -> GrantReportDeadline:
    """Mark a report submitted, or waived by the funder with a reason."""
    checked = validation.require_choice("outcome", outcome, ("submitted", "waived"))
    row = store.require_row("report deadline", "grant_report_deadlines", deadline_id)
    deadline = record_from_row(GrantReportDeadline, row)
    if deadline.status != "pending":
        raise RuleRefusedError(f"report deadline {deadline_id} is already {deadline.status}")
    if checked == "waived":
        note = validation.require_reason(reason)
        store.require_privileged("waive a grant report")
        store.execute(
            "UPDATE grant_report_deadlines SET status = 'waived', notes = ? WHERE id = ?",
            (note, deadline_id),
        )
        detail = f"{deadline.kind} report waived: {note}"
    else:
        sent = resolve_when("submitted_date", submitted_date, today)
        store.execute(
            "UPDATE grant_report_deadlines SET status = 'submitted',"
            " submitted_date = ? WHERE id = ?",
            (sent.isoformat(), deadline_id),
        )
        detail = f"{deadline.kind} report submitted {sent}"
    store.audit("budget.report", "grant", deadline.grant_id, detail)
    row = store.require_row("report deadline", "grant_report_deadlines", deadline_id)
    return record_from_row(GrantReportDeadline, row)
