"""Budget spend-rule suites split from grants."""

import datetime

import pytest

from conftest import TODAY
from sementa import budget, budget_lines, budget_spend
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_budget import approved_spend, funded_grant, make_grant, spend


def test_overspend_and_period_rules(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    with pytest.raises(RuleRefusedError, match=r"exceeds the 20000.00 unclaimed"):
        spend(store, lines["equipment"], amount="20000.01")
    spend(store, lines["equipment"], amount="20000.00")
    with pytest.raises(RuleRefusedError, match=r"exceeds the 0.00 unclaimed"):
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
    with pytest.raises(RuleRefusedError, match=r"exceeds the 5000.00 unclaimed"):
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
    with pytest.raises(RuleRefusedError, match=r"only 5000.00 is unclaimed"):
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
    with pytest.raises(RuleRefusedError, match=r"below the 120000.00 allocated"):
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
