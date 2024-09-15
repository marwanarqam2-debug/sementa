"""Budget closure: deadlines, closing, and termination."""

import pytest

from conftest import TODAY
from sementa import budget, budget_lines, budget_reports, budget_spend
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_budget import approved_spend, commit, funded_grant, spend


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
