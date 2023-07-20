"""Expenditures and commitments: spending a grant, on approval.

Split from budget.py at the plan/spend seam: that module owns the
grant, its lines, and its reporting obligations; this one owns the
money leaving. An expenditure claims against its line while pending
and stays claimed once approved; a commitment reserves funds ahead
of the invoice, and spend raised against it converts reservation
into expenditure. Approval is privileged and, in strict mode,
segregated from whoever recorded the spend.
"""

import datetime

from sementa import budget, declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional


class Expenditure(TimestampedRecord):
    code: str
    line_id: int
    commitment_id: int | None
    spent_date: datetime.date
    payee: str
    description: str
    reference: str
    amount_cents: int
    status: str
    decided_by: str
    decided_date: datetime.date | None
    decision_reason: str
    notes: str


class Commitment(TimestampedRecord):
    code: str
    line_id: int
    committed_date: datetime.date
    expected_date: datetime.date | None
    supplier: str
    description: str
    amount_cents: int
    status: str
    settled_date: datetime.date | None
    cancellation_reason: str
    notes: str


get_expenditure = make_getter("expenditures", "expenditure", Expenditure)
list_expenditures = make_lister(
    "expenditures",
    Expenditure,
    "spent_date, code",
    {"line_id": None, "status": declarations.EXPENDITURE_STATUSES},
)
get_commitment = make_getter("commitments", "commitment", Commitment)
list_commitments = make_lister(
    "commitments",
    Commitment,
    "committed_date, code",
    {"line_id": None, "status": declarations.COMMITMENT_STATUSES},
)


@transactional
def create_commitment(
    store: Store,
    *,
    code: str,
    line_id: int,
    committed_date: str,
    supplier: str,
    amount: str,
    expected_date: str | None = None,
    description: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> Commitment:
    """Reserve line funds for a purchase not yet invoiced.

    The reservation claims exactly like spend, so two commitments
    cannot promise the same money, and it must liquidate inside
    the period: an expected date past the grant end is refused.
    """
    line = budget.get_line(store, line_id)
    grant = budget.get_grant(store, line.grant_id)
    committed = validation.parse_past_date("committed_date", committed_date, today)
    budget.require_spendable(grant, committed, "commitment")
    expected = validation.optional_date("expected_date", expected_date)
    if expected is not None:
        validation.require_date_order("committed_date", committed, "expected_date", expected)
        if expected > grant.end_date:
            raise RuleRefusedError(f"expected_date {expected} after grant end {grant.end_date}")
    values = {
        **validation.field_values(
            "supplier:text160 description:opt300 amount_cents:money notes:opt",
            supplier=supplier,
            description=description,
            amount_cents=amount,
            notes=notes,
        ),
        "line_id": line_id,
        "committed_date": committed.isoformat(),
        "expected_date": expected.isoformat() if expected else None,
        "status": "open",
    }
    cents = budget.positive_cents("amount", int(str(values["amount_cents"])))
    claimed = sum(budget.claims_cents(store, line_id))
    budget.refuse_over_line(grant, line, cents, claimed, "commitment")
    commitment_id = store.create_coded_record(
        "commitments", code, values, "commitment", "budget.commit"
    )
    return get_commitment(store, commitment_id)


@transactional
def cancel_commitment(store: Store, commitment_id: int, *, reason: str) -> Commitment:
    """Release a reservation; spend already raised against it stands."""
    note = validation.require_reason(reason)
    commitment = get_commitment(store, commitment_id)
    if commitment.status != "open":
        raise RuleRefusedError(f"commitment {commitment.code} is {commitment.status}")
    store.execute(
        "UPDATE commitments SET status = 'cancelled', cancellation_reason = ? WHERE id = ?",
        (note, commitment_id),
    )
    store.audit("budget.cancel_commitment", "commitment", commitment_id, note)
    return get_commitment(store, commitment_id)


@transactional
def record_expenditure(
    store: Store,
    *,
    code: str,
    line_id: int,
    spent_date: str,
    payee: str,
    amount: str,
    commitment_id: int | None = None,
    description: str = "",
    reference: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> Expenditure:
    """Enter spend against a line; it claims funds while pending.

    Against a commitment the amount converts reservation into
    pending spend and cannot exceed what the commitment holds;
    a larger invoice's excess is a separate unlinked expenditure,
    so a purchase order is never silently overrun.
    """
    line = budget.get_line(store, line_id)
    grant = budget.get_grant(store, line.grant_id)
    spent = validation.parse_past_date("spent_date", spent_date, today)
    budget.require_spendable(grant, spent, "expenditure")
    values = {
        **validation.field_values(
            "payee:text160 description:opt300 reference:opt120" " amount_cents:money notes:opt",
            payee=payee,
            description=description,
            reference=reference,
            amount_cents=amount,
            notes=notes,
        ),
        "line_id": line_id,
        "commitment_id": commitment_id,
        "spent_date": spent.isoformat(),
        "status": "pending",
    }
    cents = budget.positive_cents("amount", int(str(values["amount_cents"])))
    if commitment_id is None:
        claimed = sum(budget.claims_cents(store, line_id))
        budget.refuse_over_line(grant, line, cents, claimed, "expenditure")
    else:
        commitment = get_commitment(store, commitment_id)
        if commitment.line_id != line_id or commitment.status != "open":
            raise RuleRefusedError(
                f"commitment {commitment.code} is {commitment.status}" " or on another budget line"
            )
        held = store.fetch_one(
            "SELECT COALESCE(SUM(amount_cents), 0) AS used FROM expenditures"
            " WHERE commitment_id = ? AND status IN ('pending', 'approved')",
            (commitment_id,),
        )
        remaining = commitment.amount_cents - (int(held["used"]) if held else 0)
        if cents > remaining:
            raise RuleRefusedError(
                f"expenditure {validation.format_money(cents)} exceeds the"
                f" {validation.format_money(remaining)} left on commitment"
                f" {commitment.code}; record the excess unlinked"
            )
    expenditure_id = store.create_coded_record(
        "expenditures", code, values, "expenditure", "budget.spend"
    )
    return get_expenditure(store, expenditure_id)


def _decide(
    store: Store,
    expenditure_id: int,
    outcome: str,
    *,
    decided_by: str,
    reason: str,
    on_date: str | None,
    today: datetime.date | None,
) -> Expenditure:
    expenditure = get_expenditure(store, expenditure_id)
    if expenditure.status != "pending":
        raise RuleRefusedError(
            f"expenditure {expenditure.code} is {expenditure.status}; already decided"
        )
    line = budget.get_line(store, expenditure.line_id)
    grant = budget.get_grant(store, line.grant_id)
    if grant.status in ("closed", "terminated"):
        raise RuleRefusedError(f"grant {grant.code} is {grant.status}; books are shut")
    when = budget.resolve_when("on_date", on_date, today)
    if when < expenditure.spent_date:
        raise ValidationError(f"decision date {when} predates spend {expenditure.spent_date}")
    who = validation.optional_text("decided_by", decided_by, max_length=120) or store.actor
    store.execute(
        "UPDATE expenditures SET status = ?, decided_by = ?, decided_date = ?,"
        " decision_reason = ? WHERE id = ?",
        (outcome, who, when.isoformat(), reason, expenditure_id),
    )
    store.audit(
        f"budget.{outcome}",
        "expenditure",
        expenditure_id,
        f"{validation.format_money(expenditure.amount_cents)} to {expenditure.payee}",
    )
    if outcome == "approved" and expenditure.commitment_id is not None:
        commitment = get_commitment(store, expenditure.commitment_id)
        row = store.fetch_one(
            "SELECT COALESCE(SUM(amount_cents), 0) AS used FROM expenditures"
            " WHERE commitment_id = ? AND status = 'approved'",
            (commitment.id,),
        )
        if row is not None and int(row["used"]) >= commitment.amount_cents:
            store.execute(
                "UPDATE commitments SET status = 'settled', settled_date = ? WHERE id = ?",
                (when.isoformat(), commitment.id),
            )
            store.audit("budget.settled", "commitment", commitment.id, commitment.code)
    return get_expenditure(store, expenditure_id)


@transactional
def approve_expenditure(
    store: Store,
    expenditure_id: int,
    *,
    approved_by: str = "",
    on_date: str | None = None,
    today: datetime.date | None = None,
) -> Expenditure:
    """Approve pending spend; the approver is not its recorder.

    Approval may fall after the period ends (late invoices are
    close-out work) but not after closure, which closure itself
    prevents by refusing to shut over pending spend.
    """
    store.require_privileged("approve an expenditure")
    store.require_segregated("approve", expenditure_id, "budget.spend")
    return _decide(
        store,
        expenditure_id,
        "approved",
        decided_by=approved_by,
        reason="",
        on_date=on_date,
        today=today,
    )


@transactional
def reject_expenditure(
    store: Store,
    expenditure_id: int,
    *,
    reason: str,
    on_date: str | None = None,
    today: datetime.date | None = None,
) -> Expenditure:
    """Reject pending spend with a reason, freeing its claim."""
    note = validation.require_reason(reason)
    store.require_privileged("reject an expenditure")
    return _decide(
        store, expenditure_id, "rejected", decided_by="", reason=note, on_date=on_date, today=today
    )
