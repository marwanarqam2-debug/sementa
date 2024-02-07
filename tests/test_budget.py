"""Grants and budgets: lifecycle, spend rules, commitments, reports."""

import datetime

import pytest

from conftest import TODAY
from sementa import budget, budget_lines, budget_reports, budget_spend
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_grant(store: Store, code: str = "GRT-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        title="Highland cereals conservation",
        funder="Crop Trust",
        funder_reference="CT-2026-114",
        award="120000.00",
        start_date="2026-01-01",
        end_date="2026-12-31",
        final_report_due="2027-01-31",
    )
    return budget.create_grant(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def funded_grant(
    store: Store, code: str = "GRT-1", **overrides: object
) -> tuple[int, dict[str, int]]:
    """An active grant: staff 60k, fieldwork 40k, equipment 20k of 120k."""
    grant_id = make_grant(store, code, **overrides)
    plan = (("staff", "60000.00"), ("fieldwork", "40000.00"), ("equipment", "20000.00"))
    lines = {
        cat: budget_lines.add_budget_line(store, grant_id, category=cat, allocated=amt).id
        for cat, amt in plan
    }
    budget.transition_grant(store, grant_id, "active")
    return grant_id, lines


def spend(
    store: Store,
    line_id: int,
    code: str = "EXP-1",
    amount: str = "10000.00",
    **overrides: object,
) -> int:
    fields: dict[str, object] = dict(
        code=code,
        line_id=line_id,
        spent_date="2026-05-15",
        payee="Field Services Ltd",
        amount=amount,
    )
    merged = {**fields, **overrides}
    return budget_spend.record_expenditure(store, **merged).id  # type: ignore[arg-type]


def commit(store: Store, line_id: int, code: str = "PO-1", amount: str = "2000.00") -> int:
    return budget_spend.create_commitment(
        store,
        code=code,
        line_id=line_id,
        committed_date="2026-05-01",
        supplier="Lab Supplies",
        amount=amount,
    ).id


def approved_spend(store: Store, line_id: int, code: str, amount: str, **kw: object) -> int:
    expenditure_id = spend(store, line_id, code, amount, **kw)
    budget_spend.approve_expenditure(store, expenditure_id)
    return expenditure_id


def test_create_lines_and_activate(store: Store) -> None:
    grant_id = make_grant(store)
    grant = budget.get_grant(store, grant_id)
    assert grant.status == "proposed"
    assert grant.period_days == 365
    assert grant.is_live is True
    assert budget.get_grant_by_code(store, "GRT-1").id == grant_id
    with pytest.raises(RuleRefusedError, match="no funded lines"):
        budget.transition_grant(store, grant_id, "active")
    budget_lines.add_budget_line(store, grant_id, category="staff", allocated="60000.00")
    with pytest.raises(ConflictError, match="already has a staff line"):
        budget_lines.add_budget_line(store, grant_id, category="staff", allocated="1.00")
    labelled = budget_lines.add_budget_line(
        store, grant_id, category="staff", allocated="5000.00", label="technician post"
    )
    assert labelled.label == "technician post"
    with pytest.raises(RuleRefusedError, match="above the 120000.00 award"):
        budget_lines.add_budget_line(store, grant_id, category="travel", allocated="60000.00")
    with pytest.raises(ValidationError, match="category"):
        budget_lines.add_budget_line(store, grant_id, category="catering", allocated="1.00")
    active = budget.transition_grant(store, grant_id, "active")
    assert active.status == "active"
    with pytest.raises(RuleRefusedError, match="cannot move from active to active"):
        budget.transition_grant(store, grant_id, "active")
    summary = budget_reports.grant_summary(store, grant_id)
    assert summary["allocated_cents"] == 6_500_000
    assert summary["unallocated_cents"] == 5_500_000
    assert summary["deadlines"][0]["kind"] == "final"  # type: ignore[index]
    assert [row.code for row in budget.list_grants(store, status="active")] == ["GRT-1"]
    assert budget.list_grants(store, funder="Elsewhere") == []


def test_create_grant_refusals(store: Store) -> None:
    make_grant(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_grant(store)
    with pytest.raises(ValidationError, match="predates"):
        make_grant(store, "GRT-2", end_date="2025-12-31")
    with pytest.raises(ValidationError, match="must be positive"):
        make_grant(store, "GRT-3", award="0.00")
    with pytest.raises(ValidationError, match="fractional cents"):
        make_grant(store, "GRT-4", award="100.001")
    with pytest.raises(ValidationError, match="currency"):
        make_grant(store, "GRT-5", currency="EUR")
    with pytest.raises(ValidationError, match="final report due"):
        make_grant(store, "GRT-6", final_report_due="2026-06-30")
    with pytest.raises(NotFoundError):
        budget.get_grant(store, 9999)


def test_spend_approve_and_reject(store: Store) -> None:
    _grant_id, lines = funded_grant(store)
    expenditure_id = spend(store, lines["staff"], amount="30000.00")
    balance = budget.line_balance(store, lines["staff"])
    assert balance["pending_cents"] == 3_000_000
    assert balance["available_cents"] == 3_000_000
    queue = budget_reports.unapproved_queue(store, today=TODAY)
    assert [(row["code"], row["days_waiting"]) for row in queue] == [("EXP-1", 17)]
    approved = budget_spend.approve_expenditure(store, expenditure_id, approved_by="finance-lead")
    assert approved.status == "approved"
    assert approved.decided_by == "finance-lead"
    assert approved.decided_date == TODAY
    with pytest.raises(RuleRefusedError, match="already decided"):
        budget_spend.approve_expenditure(store, expenditure_id)
    second = spend(store, lines["staff"], "EXP-2", "5000.00")
    with pytest.raises(ValidationError, match="reason"):
        budget_spend.reject_expenditure(store, second, reason="  ")
    rejected = budget_spend.reject_expenditure(store, second, reason="duplicate of EXP-1")
    assert rejected.decision_reason == "duplicate of EXP-1"
    balance = budget.line_balance(store, lines["staff"])
    assert balance["approved_cents"] == 3_000_000
    assert balance["available_cents"] == 3_000_000
    assert balance["claimed_percent"] == 50.0
    listed = budget_spend.list_expenditures(store, line_id=lines["staff"], status="approved")
    assert [row.code for row in listed] == ["EXP-1"]


def test_overspend_and_period_rules(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    with pytest.raises(RuleRefusedError, match="exceeds the 20000.00 unclaimed"):
        spend(store, lines["equipment"], amount="20000.01")
    spend(store, lines["equipment"], amount="20000.00")
    with pytest.raises(RuleRefusedError, match="exceeds the 0.00 unclaimed"):
        spend(store, lines["equipment"], "EXP-2", "0.01")
    with pytest.raises(RuleRefusedError, match="outside grant GRT-1 period"):
        spend(store, lines["staff"], "EXP-3", spent_date="2025-12-15")
    with pytest.raises(RuleRefusedError, match="outside grant GRT-1 period"):
        spend(
            store, lines["staff"], "EXP-4", spent_date="2027-01-05", today=datetime.date(2027, 2, 1)
        )
    with pytest.raises(ValidationError, match="in the future"):
        spend(store, lines["staff"], "EXP-5", spent_date="2026-06-02")
    with pytest.raises(ValidationError, match="must be positive"):
        spend(store, lines["staff"], "EXP-6", "0.00")
    proposed_id = make_grant(store, "GRT-2")
    line_id = budget_lines.add_budget_line(
        store, proposed_id, category="staff", allocated="1000.00"
    ).id
    with pytest.raises(RuleRefusedError, match="is proposed"):
        spend(store, line_id, "EXP-7", "10.00")
    assert budget.get_grant(store, grant_id).status == "active"


def test_commitment_reserves_then_settles(store: Store) -> None:
    _grant_id, lines = funded_grant(store)
    commitment = budget_spend.create_commitment(
        store,
        code="PO-1",
        line_id=lines["equipment"],
        committed_date="2026-04-01",
        supplier="Lab Supplies",
        amount="15000.00",
        expected_date="2026-07-01",
        description="germinator cabinet",
    )
    assert budget.line_balance(store, lines["equipment"])["reserved_cents"] == 1_500_000
    with pytest.raises(RuleRefusedError, match="exceeds the 5000.00 unclaimed"):
        spend(store, lines["equipment"], "EXP-1", "6000.00")
    with pytest.raises(RuleRefusedError, match="left on commitment PO-1"):
        spend(store, lines["equipment"], "EXP-2", "15000.01", commitment_id=commitment.id)
    first = spend(store, lines["equipment"], "EXP-3", "9000.00", commitment_id=commitment.id)
    balance = budget.line_balance(store, lines["equipment"])
    assert (balance["pending_cents"], balance["reserved_cents"]) == (900_000, 600_000)
    budget_spend.approve_expenditure(store, first)
    assert budget_spend.get_commitment(store, commitment.id).status == "open"
    second = spend(store, lines["equipment"], "EXP-4", "6000.00", commitment_id=commitment.id)
    budget_spend.approve_expenditure(store, second)
    settled = budget_spend.get_commitment(store, commitment.id)
    assert settled.status == "settled"
    assert settled.settled_date == TODAY
    balance = budget.line_balance(store, lines["equipment"])
    assert balance["approved_cents"] == 1_500_000
    assert balance["available_cents"] == 500_000
    with pytest.raises(RuleRefusedError, match="is settled"):
        budget_spend.cancel_commitment(store, commitment.id, reason="too late")
    with pytest.raises(RuleRefusedError, match="after grant end"):
        budget_spend.create_commitment(
            store,
            code="PO-2",
            line_id=lines["staff"],
            committed_date="2026-05-01",
            supplier="Slow Boats",
            amount="100.00",
            expected_date="2027-02-01",
        )


def test_commitment_cancel_frees_reservation(store: Store) -> None:
    _grant_id, lines = funded_grant(store)
    commitment = budget_spend.create_commitment(
        store,
        code="PO-1",
        line_id=lines["fieldwork"],
        committed_date="2026-03-01",
        supplier="Vehicle Hire",
        amount="40000.00",
    )
    linked = spend(store, lines["fieldwork"], "EXP-1", "10000.00", commitment_id=commitment.id)
    budget_spend.reject_expenditure(store, linked, reason="wrong vehicle class")
    assert budget.line_balance(store, lines["fieldwork"])["reserved_cents"] == 4_000_000
    with pytest.raises(ValidationError, match="reason"):
        budget_spend.cancel_commitment(store, commitment.id, reason="")
    cancelled = budget_spend.cancel_commitment(store, commitment.id, reason="expedition postponed")
    assert cancelled.cancellation_reason == "expedition postponed"
    assert budget.line_balance(store, lines["fieldwork"])["available_cents"] == 4_000_000
    spend(store, lines["fieldwork"], "EXP-2", "40000.00")


def test_reallocation_moves_only_unclaimed(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["fieldwork"], "EXP-1", "35000.00")
    with pytest.raises(RuleRefusedError, match="only 5000.00 is unclaimed"):
        budget_lines.reallocate(
            store,
            from_line_id=lines["fieldwork"],
            to_line_id=lines["equipment"],
            amount="5000.01",
            reason="cabinet price rose",
        )
    move = budget_lines.reallocate(
        store,
        from_line_id=lines["fieldwork"],
        to_line_id=lines["equipment"],
        amount="5000.00",
        reason="cabinet price rose",
    )
    assert move.amount_cents == 500_000
    assert budget.get_line(store, lines["equipment"]).allocated_cents == 2_500_000
    history = budget.list_reallocations(store, grant_id)
    assert [(r.amount_cents, r.reason) for r in history] == [(500_000, "cabinet price rose")]
    with pytest.raises(ValidationError, match="must differ"):
        budget_lines.reallocate(
            store,
            from_line_id=lines["staff"],
            to_line_id=lines["staff"],
            amount="1.00",
            reason="nowhere",
        )
    other_id, other_lines = funded_grant(store, "GRT-2")
    with pytest.raises(RuleRefusedError, match="within one grant"):
        budget_lines.reallocate(
            store,
            from_line_id=lines["staff"],
            to_line_id=other_lines["staff"],
            amount="1.00",
            reason="borrow across grants",
        )
    assert budget.get_grant(store, other_id).code == "GRT-2"


def test_amend_and_extend(store: Store) -> None:
    grant_id, _lines = funded_grant(store)
    with pytest.raises(RuleRefusedError, match="below the 120000.00 allocated"):
        budget.amend_award(store, grant_id, new_award="119999.99", reason="funder cut")
    amended = budget.amend_award(
        store, grant_id, new_award="135000.00", reason="supplement for a second season"
    )
    assert amended.award_cents == 13_500_000
    budget_lines.add_budget_line(store, grant_id, category="travel", allocated="15000.00")
    with pytest.raises(RuleRefusedError, match="does not extend"):
        budget.extend_grant(store, grant_id, new_end_date="2026-12-31", reason="same")
    extended = budget.extend_grant(
        store, grant_id, new_end_date="2027-06-30", reason="no-cost extension agreed"
    )
    assert extended.end_date == datetime.date(2027, 6, 30)
    spend(store, _lines["staff"], "EXP-1", "100.00", spent_date="2026-05-20")


def test_reporting_deadlines(store: Store) -> None:
    grant_id, _lines = funded_grant(store)
    interim = budget.add_report_deadline(store, grant_id, kind="interim", due_date="2026-05-01")
    due = budget_reports.reporting_due(store, days=30, today=TODAY)
    assert [(row["kind"], row["overdue"]) for row in due] == [("interim", True)]
    submitted = budget.settle_report_deadline(
        store, interim.id, outcome="submitted", submitted_date="2026-05-28"
    )
    assert submitted.status == "submitted"
    with pytest.raises(RuleRefusedError, match="already submitted"):
        budget.settle_report_deadline(store, interim.id, outcome="submitted")
    financial = budget.add_report_deadline(store, grant_id, kind="financial", due_date="2026-07-15")
    with pytest.raises(ValidationError, match="reason"):
        budget.settle_report_deadline(store, financial.id, outcome="waived")
    waived = budget.settle_report_deadline(
        store, financial.id, outcome="waived", reason="funder moved to annual cycle"
    )
    assert waived.status == "waived"
    assert budget_reports.reporting_due(store, days=365, today=TODAY)[0]["kind"] == "final"


def test_close_blocked_then_unspent(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00")
    pending = spend(store, lines["staff"], "EXP-2", "1000.00")
    with pytest.raises(RuleRefusedError, match="1 unapproved expenditure"):
        budget.transition_grant(store, grant_id, "closed")
    budget_spend.reject_expenditure(store, pending, reason="not eligible")
    commitment_id = commit(store, lines["equipment"])
    with pytest.raises(RuleRefusedError, match="1 open commitment"):
        budget.transition_grant(store, grant_id, "closed")
    budget_spend.cancel_commitment(store, commitment_id, reason="order withdrawn")
    closed = budget.transition_grant(store, grant_id, "closed")
    assert closed.closed_date == TODAY
    assert closed.is_live is False
    with pytest.raises(RuleRefusedError, match="is closed"):
        spend(store, lines["staff"], "EXP-3", "10.00")
    with pytest.raises(RuleRefusedError, match="cannot move from closed to active"):
        budget.transition_grant(store, grant_id, "active")
    unspent = budget_reports.unspent_balances(store)
    assert unspent[0]["code"] == "GRT-1"
    assert unspent[0]["unspent_cents"] == 11_000_000
    assert unspent[0]["unspent_percent"] == 91.7


def test_terminate_settles_books(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    spend(store, lines["staff"], "EXP-1", "1000.00")
    commit(store, lines["equipment"])
    with pytest.raises(ValidationError, match="reason"):
        budget.transition_grant(store, grant_id, "terminated")
    terminated = budget.transition_grant(
        store, grant_id, "terminated", reason="funder withdrew the award"
    )
    assert terminated.termination_reason == "funder withdrew the award"
    assert budget_reports.unapproved_queue(store, today=TODAY) == []
    commitments = budget_spend.list_commitments(store, status="cancelled")
    assert [row.code for row in commitments] == ["PO-1"]
    expenditure = budget_spend.list_expenditures(store, status="rejected")[0]
    assert "grant terminated" in expenditure.decision_reason
    with pytest.raises(RuleRefusedError, match="is terminated"):
        budget_lines.add_budget_line(store, grant_id, category="travel", allocated="1.00")
