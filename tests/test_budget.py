"""Grants and budgets: lifecycle, spend rules, commitments, reports."""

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
