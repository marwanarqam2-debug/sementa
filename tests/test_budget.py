"""Grants and budgets: lifecycle, spend rules, commitments, reports."""

import datetime

import pytest

from conftest import TODAY, run_json_line, run_line, run_ok_line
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


def test_burn_rate_and_categories(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "55000.00")
    approved_spend(store, lines["fieldwork"], "EXP-2", "35000.00")
    burn = budget_reports.burn_rate(store, grant_id=grant_id, today=TODAY)[0]
    assert burn["elapsed_percent"] == 41.6
    assert burn["spent_percent"] == 75.0
    assert burn["variance_points"] == 33.4
    assert burn["pace"] == "ahead"
    assert int(str(burn["projected_spend_cents"])) > 12_000_000
    categories = {
        row["category"]: row
        for row in budget_reports.remaining_by_category(store, grant_id=grant_id)
    }
    assert categories["staff"]["remaining_cents"] == 500_000
    assert categories["equipment"]["available_cents"] == 2_000_000
    assert categories["overhead"]["allocated_cents"] == 0
    assert categories["overhead"]["claimed_percent"] is None
    behind_id, behind_lines = funded_grant(
        store,
        "GRT-2",
        start_date="2026-01-01",
        end_date="2026-06-30",
        final_report_due="2026-07-31",
    )
    approved_spend(store, behind_lines["staff"], "EXP-3", "6000.00")
    behind = budget_reports.burn_rate(store, grant_id=behind_id, today=TODAY)[0]
    assert behind["pace"] == "behind"
    assert behind["days_remaining"] == 29


def test_expiring_ageing_and_stale(store: Store) -> None:
    _grant_id, lines = funded_grant(store, end_date="2026-08-15", final_report_due="2026-09-30")
    funded_grant(
        store,
        "GRT-OLD",
        start_date="2025-07-01",
        end_date="2026-05-01",
        final_report_due="2026-06-30",
    )
    expiring = budget_reports.expiring_soon(store, days=90, today=TODAY)
    assert [(r["code"], r["days_remaining"]) for r in expiring] == [("GRT-OLD", -31), ("GRT-1", 75)]
    spend(store, lines["staff"], "EXP-OLD", "100.00", spent_date="2026-03-01")
    spend(store, lines["staff"], "EXP-NEW", "200.00", spent_date="2026-05-20")
    ageing = budget_reports.expenditure_ageing(store, today=TODAY)
    assert ageing["pending"] == 2
    assert ageing["buckets"]["over_90_days"] == {  # type: ignore[index]
        "expenditures": 1,
        "amount_cents": 10_000,
    }
    assert ageing["buckets"]["8_30_days"]["expenditures"] == 1  # type: ignore[index]
    budget_spend.create_commitment(
        store,
        code="PO-STALE",
        line_id=lines["equipment"],
        committed_date="2026-02-01",
        supplier="Slow Boats",
        amount="5000.00",
        expected_date="2026-05-01",
    )
    stale = budget_reports.stale_commitments(store, today=TODAY)
    assert [(row["code"], row["reserved_cents"]) for row in stale] == [("PO-STALE", 500_000)]


def test_monthly_funders_and_exhausted(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00", spent_date="2026-03-10")
    approved_spend(store, lines["staff"], "EXP-2", "15000.00", spent_date="2026-05-10")
    spend(store, lines["equipment"], "EXP-3", "19500.00")
    monthly = budget_reports.spend_by_month(store, grant_id)
    months = [(r["month"], r["cumulative_cents"]) for r in monthly]
    assert months == [("2026-03", 1_000_000), ("2026-05", 2_500_000)]
    funders = budget_reports.funder_totals(store)
    assert funders[0]["funder"] == "Crop Trust"
    assert funders[0]["remaining_cents"] == 9_500_000
    exhausted = budget_reports.exhausted_lines(store)
    assert [(row["category"], row["claimed_percent"]) for row in exhausted] == [("equipment", 97.5)]
    assert budget_reports.exhausted_lines(store, threshold_percent=99) == []


def test_dashboard_attention_and_empty(store: Store) -> None:
    empty = budget_reports.budget_dashboard(store, today=TODAY)
    assert empty["healthy"] is True
    assert empty["grants"] == 0
    grant_id, lines = funded_grant(store)
    budget.add_report_deadline(store, grant_id, kind="interim", due_date="2026-05-01")
    spend(store, lines["staff"], "EXP-1", "100.00", spent_date="2026-03-01")
    dashboard = budget_reports.budget_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "funder report(s) overdue" in attention
    assert "unapproved over 30 days" in attention
    assert dashboard["live_remaining_cents"] == 12_000_000


def test_budget_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json_line(
        db,
        capsys,
        "budget add-grant --code GRT-1 --title Conservation --funder Trust"
        " --award 120000.00 --start-date 2022-01-01 --end-date 2022-12-31"
        " --final-report-due 2027-01-31",
    )
    assert code == 0
    assert payload["status"] == "proposed"  # type: ignore[index]
    assert run_line(db, "budget add-line 1 --category staff --allocated 80000.00") == 0
    assert run_line(db, "budget add-line 1 --category equipment --allocated 40000.00") == 0
    assert run_line(db, "budget transition 1 active") == 0
    assert (
        run_line(
            db,
            "budget spend --code EXP-1 --line-id 1 --spent-date 2022-05-15"
            " --payee Payroll --amount 30000.00",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "budget queue")
    assert code == 1
    assert payload[0]["code"] == "EXP-1"  # type: ignore[index]
    assert run_line(db, "budget approve 1 --approved-by finance-lead") == 0
    assert (
        run_line(
            db,
            "budget commit --code PO-1 --line-id 2 --committed-date 2022-05-20"
            " --supplier Lab --amount 10000.00 --expected-date 2022-07-01",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "budget grant 1")
    assert code == 0
    assert payload["remaining_cents"] == 9_000_000  # type: ignore[index]
    assert payload["reserved_cents"] == 1_000_000  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget burn --grant-id 1")
    assert code == 0
    assert payload[0]["spent_percent"] == 25.0  # type: ignore[index]
    code, _payload = run_json_line(db, capsys, "budget dashboard")
    assert code == 0
    code, payload = run_json_line(db, capsys, "budget grants --status active")
    assert [row["code"] for row in payload] == ["GRT-1"]  # type: ignore[union-attr]


def test_budget_cli_refusals(db: str) -> None:
    assert run_line(db, "budget grant 99") == 1
    assert (
        run_line(
            db,
            "budget add-grant --code GRT-1 --title T --funder F --award 1000.001"
            " --start-date 2022-01-01 --end-date 2022-12-31",
        )
        == 2
    )
    run_ok_line(
        db,
        "budget add-grant --code GRT-1 --title T --funder F --award 1000.00"
        " --start-date 2022-01-01 --end-date 2022-12-31",
    )
    assert (
        run_line(
            db,
            "budget add-grant --code GRT-1 --title T --funder F --award 1000.00"
            " --start-date 2022-01-01 --end-date 2022-12-31",
        )
        == 1
    )
    with pytest.raises(SystemExit) as exit_info:
        run_line(db, "budget add-line 1 --category catering --allocated 1.00")
    assert exit_info.value.code == 2
    assert run_line(db, "budget add-line 1 --category staff --allocated 1000.00") == 0
    assert run_line(db, "budget transition 1 active") == 0
    assert (
        run_line(
            db,
            "budget spend --code EXP-1 --line-id 1 --spent-date 2022-05-15"
            " --payee Payroll --amount 1000.01",
        )
        == 1
    )
    assert run_line(db, "budget transition 1 terminated") == 2
    assert datetime.date(2026, 6, 1) == TODAY


def test_budget_briefings(store: Store) -> None:
    from sementa import budget_briefing

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00")
    briefing = budget_briefing.grant_briefing(store, grant_id, today=TODAY)
    assert briefing.startswith("GRANT GRT-1 -- Highland cereals conservation")
    assert "Funder Crop Trust (reference CT-2026-114)" in briefing
    assert "staff: allocated" in briefing
    assert "Report final due 2027-01-31: pending" in briefing
    letter = budget_briefing.funder_letter(store, grant_id, today=TODAY)
    assert letter.startswith("Dear Crop Trust,")
    assert "next final report is due 2027-01-31" in letter
    card = budget_briefing.line_card(store, lines["staff"])
    assert card.startswith("BUDGET LINE staff on grant GRT-1")
    assert "Pending spend claims immediately" in card


def test_budget_analysis(store: Store) -> None:
    from sementa import budget_analysis

    grant_id, lines = funded_grant(store)
    empty = budget_analysis.exhaustion_forecast(store, grant_id, today=TODAY)
    assert empty["forecast"] is False
    approved_spend(store, lines["staff"], "EXP-1", "30000.00")
    spend(store, lines["fieldwork"], "EXP-2", "5000.00")
    forecast = budget_analysis.exhaustion_forecast(store, grant_id, today=TODAY)
    assert forecast["forecast"] is True
    assert forecast["exhaustion_date"] is not None
    concentration = budget_analysis.funder_concentration(store)
    assert concentration["largest_funder_share_percent"] == 100.0
    assert concentration["concentration"] == "high"
    risks = budget_analysis.category_risk(store, grant_id=grant_id)
    assert risks[0]["category"] == "staff"
    assert any(row["risk"] == "unfunded" for row in risks)
    throughput = budget_analysis.approval_throughput(store)
    assert throughput["decided"] == 1
    assert throughput["pending"] == 1
    assert throughput["approval_rate_percent"] == 100.0


def test_budget_exports(store: Store) -> None:
    from sementa import budget_export

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00")
    grants = budget_export.grants_csv(store)
    assert grants.splitlines()[0].startswith("code,title,funder")
    assert "GRT-1,Highland cereals conservation,Crop Trust" in grants
    lines_csv = budget_export.lines_csv(store, grant_id)
    assert "GRT-1,staff,,60000.00" in lines_csv
    spend_csv = budget_export.expenditures_csv(store, grant_id)
    assert "EXP-1,staff,2026-05-15,Field Services Ltd" in spend_csv
    certificate = budget_export.grant_certificate(store, grant_id)
    assert certificate.startswith("GRANT POSITION CERTIFICATE")
    assert "Award: 120000.00 USD" in certificate


def test_budget_checklists(store: Store) -> None:
    from sementa import budget_checklist

    spending = budget_checklist.checklist(store, "spending")
    assert spending["step_count"] == 8
    assert "claims immediately" in spending["steps"][2]["instruction"]  # type: ignore[index]
    guidance = budget_checklist.category_guidance(store, "fieldwork")
    assert any("per diems" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    terms = {row["term"]: row["meaning"] for row in budget_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "USD cents" in terms["award"]
    questions = budget_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 6  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="phase"):
        budget_checklist.checklist(store, "auditing")
    with pytest.raises(ValidationError, match="category"):
        budget_checklist.category_guidance(store, "catering")


def test_budget_history(store: Store) -> None:
    from sementa import budget_history

    grant_id, lines = funded_grant(store)
    budget_lines.reallocate(
        store,
        from_line_id=lines["equipment"],
        to_line_id=lines["fieldwork"],
        amount="5000.00",
        reason="extra expedition",
        moved_date="2026-04-01",
    )
    timeline = budget_history.grant_timeline(store, grant_id)
    events = [row["event"] for row in timeline]
    assert events[0] == "period_start"
    assert "reallocation" in events
    assert "report_final" in events
    history = budget_history.portfolio_history(store)
    assert history["total_grants"] == 1
    assert history["funders"] == ["Crop Trust"]
    report = budget_history.annual_report(store, 2022, today=TODAY)
    assert report.startswith("GRANT FINANCE ANNUAL REPORT 2022")
    assert "New grant GRT-1 from Crop Trust" in report
    assert "Funder Crop Trust: 1 grant(s)" in report


def test_budget_methods(store: Store) -> None:
    from sementa import budget_methods

    notes = budget_methods.method_notes(store)
    assert notes["money"]["unit"].startswith("integer USD cents")  # type: ignore[index]
    assert notes["burn_rate"]["pace_band_points"] == 10.0  # type: ignore[index]
    assert notes["categories"][0] == "staff"  # type: ignore[index]
    categories = budget_methods.category_notes(store)["categories"]
    assert len(categories) == 7  # type: ignore[arg-type]
    assert "serial" in categories[2]["covers"]  # type: ignore[index]


def test_budget_scenarios(store: Store) -> None:
    from sementa import budget_scenarios

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "30000.00")
    preview = budget_scenarios.reallocation_preview(
        store, lines["equipment"], lines["fieldwork"], "5000.00"
    )
    assert preview["feasible"] is True
    assert preview["target_allocated_after"] == 4_500_000
    too_much = budget_scenarios.reallocation_preview(
        store, lines["equipment"], lines["fieldwork"], "25000.00"
    )
    assert too_much["feasible"] is False
    assert too_much["shortfall_cents"] == 500_000
    extension = budget_scenarios.extension_preview(store, grant_id, "2027-06-30", today=TODAY)
    assert extension["extension_days"] == 181
    amendment = budget_scenarios.amendment_preview(store, grant_id, "150000.00")
    assert amendment["headroom_after_cents"] == 3_000_000
    assert amendment["feasible"] is True
    cut = budget_scenarios.amendment_preview(store, grant_id, "100000.00")
    assert cut["feasible"] is False


def test_budget_quality(store: Store) -> None:
    from sementa import budget_quality

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00")
    quality = budget_quality.grant_quality(store, grant_id, today=TODAY)
    assert quality["grade"] in {"minor_cleanup", "audit_ready"}
    assert any("references" in finding for finding in quality["findings"])  # type: ignore[union-attr]
    portfolio = budget_quality.portfolio_quality(store, today=TODAY)
    assert portfolio[0]["grant_code"] == "GRT-1"


def test_budget_depth_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import run_ok_line

    run_ok_line(
        db,
        "budget add-grant --code GRT-1 --title Highland --funder CropTrust"
        " --award 120000.00 --start-date 2022-01-01 --end-date 2022-12-31",
    )
    run_ok_line(db, "budget add-line 1 --category staff --allocated 120000.00")
    run_ok_line(db, "budget transition 1 active")
    code, payload = run_json_line(db, capsys, "budget briefing 1")
    assert "GRANT GRT-1 -- Highland" in str(payload)
    code, payload = run_json_line(db, capsys, "budget forecast 1")
    assert payload["forecast"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget concentration")
    assert payload["concentration"] == "high"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget methods")
    assert payload["money"]["currency"].startswith("closed to USD")  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget checklist spending")
    assert payload["step_count"] == 8  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget quality 1")
    assert payload["grant_code"] == "GRT-1"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "budget annual 2022")
    assert "GRANT FINANCE ANNUAL REPORT 2022" in str(payload)
    code, payload = run_json_line(db, capsys, "budget certificate 1")
    assert "GRANT POSITION CERTIFICATE" in str(payload)
    code, payload = run_json_line(db, capsys, "budget preview-amend 1 --award 150000.00")
    assert payload["feasible"] is True  # type: ignore[index]


def test_budget_guidance_content(store: Store) -> None:
    from sementa import budget_checklist, budget_methods

    setup = budget_checklist.checklist(store, "setup")["steps"]
    assert "award letter" in setup[0]["instruction"]  # type: ignore[index]
    approval = budget_checklist.checklist(store, "approval")["steps"]
    assert "strict mode" in approval[0]["instruction"]  # type: ignore[index]
    closure = budget_checklist.checklist(store, "closure")["steps"]
    assert "open commitment" in closure[0]["instruction"]  # type: ignore[index]
    overhead = budget_checklist.category_guidance(store, "overhead")
    assert any("funder rate" in line for line in overhead["instructions"])  # type: ignore[union-attr]
    notes = budget_methods.method_notes(store)
    assert "never exceeds a line" in notes["claims"]["invariant"]  # type: ignore[index]
    assert notes["expiry"]["warning_days"] == 90  # type: ignore[index]


def test_budget_failure_modes(store: Store) -> None:
    from sementa import budget_checklist

    guidance = budget_checklist.failure_mode_guidance(store, "overspend")
    assert any("virement proposal" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="mode"):
        budget_checklist.failure_mode_guidance(store, "act_of_god")


def test_more_budget_content(store: Store) -> None:
    from sementa import budget_checklist, budget_methods

    reporting = budget_checklist.checklist(store, "reporting")["steps"]
    assert "month before the deadline" in reporting[0]["instruction"]  # type: ignore[index]
    equipment = budget_checklist.category_guidance(store, "equipment")
    assert any("serial" in line for line in equipment["instructions"])  # type: ignore[union-attr]
    audit = budget_checklist.failure_mode_guidance(store, "audit_query")
    assert any("not memory" in line for line in audit["instructions"])  # type: ignore[union-attr]
    notes = budget_methods.method_notes(store)
    assert "hand-back risk" in notes["burn_rate"]["behind"]  # type: ignore[index]
    assert notes["approval"]["stale_days"] == 30  # type: ignore[index]
    terms = {row["term"]: row["meaning"] for row in budget_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "safe to reallocate" in terms["unclaimed"]


def test_budget_methods_more(store: Store) -> None:
    from sementa import budget_methods

    notes = budget_methods.method_notes(store)
    assert "double counting" in notes["commitments"]["conversion"]  # type: ignore[index]
    assert "append-only" in notes["reallocation"]["trail"]  # type: ignore[index]
    categories = budget_methods.category_notes(store)["categories"]
    assert "per diems" in categories[1]["covers"]  # type: ignore[index]


def test_budget_content_spot_checks(store: Store) -> None:
    from sementa import budget_checklist, budget_methods

    spending = budget_checklist.checklist(store, "spending")["steps"]
    assert "wrong line" not in spending[0]["instruction"]  # type: ignore[index]
    assert "line balance before committing" in spending[0]["instruction"]  # type: ignore[index]
    travel = budget_checklist.category_guidance(store, "travel")
    assert any("boarding records" in line for line in travel["instructions"])  # type: ignore[union-attr]
    notes = budget_methods.method_notes(store)
    assert notes["grant_statuses"] == ["proposed", "active", "closed", "terminated"]
    assert notes["report_kinds"][0] == "interim"  # type: ignore[index]


def test_budget_quality_content(store: Store) -> None:
    from sementa import budget_quality

    grant_id, lines = funded_grant(store)
    spend(store, lines["staff"], "EXP-1", "1000.00", spent_date="2026-03-01")
    quality = budget_quality.grant_quality(store, grant_id, today=TODAY)
    assert any("stale" in finding for finding in quality["findings"])  # type: ignore[union-attr]
    assert float(str(quality["score"])) < 100.0


def test_budget_export_content(store: Store) -> None:
    from sementa import budget_export

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["equipment"], "EXP-9", "2500.00", reference="INV-9")
    spend_csv = budget_export.expenditures_csv(store, grant_id)
    assert "INV-9" in spend_csv
    assert "equipment" in spend_csv
    lines_csv = budget_export.lines_csv(store, grant_id)
    assert "fieldwork" in lines_csv
    assert "claimed_percent" in lines_csv.splitlines()[0]


def test_budget_history_content(store: Store) -> None:
    from sementa import budget_history

    grant_id, _lines = funded_grant(store)
    timeline = budget_history.grant_timeline(store, grant_id)
    assert timeline[-1]["event"] in {"period_end", "report_final"}
    history = budget_history.portfolio_history(store)
    assert history["live_grants"] == 1
    assert history["yearly"][0]["year"] == 2022  # type: ignore[index]


def test_budget_scenario_content(store: Store) -> None:
    from sementa import budget_scenarios

    grant_id, lines = funded_grant(store)
    preview = budget_scenarios.reallocation_preview(
        store,
        lines["staff"],
        lines["travel"] if "travel" in lines else lines["fieldwork"],
        "1000.00",
    )
    assert "unclaimed money" in str(preview["reading"])
    extension = budget_scenarios.extension_preview(store, grant_id, "2027-12-31", today=TODAY)
    assert extension["extension_days"] == 365


def test_budget_preview_readings(store: Store) -> None:
    from sementa import budget_scenarios

    grant_id, _lines = funded_grant(store)
    amendment = budget_scenarios.amendment_preview(store, grant_id, "120000.00")
    assert amendment["reading"] == "amendment exactly covers allocation"
    extension = budget_scenarios.extension_preview(store, grant_id, "2027-01-31", today=TODAY)
    assert extension["proposed_end_date"] == "2027-01-31"


def test_budget_final_content(store: Store) -> None:
    from sementa import budget_briefing, budget_quality

    grant_id, lines = funded_grant(store)
    card = budget_briefing.line_card(store, lines["equipment"])
    assert "equipment" in card
    assert "Commitments reserve funds" in card
    quality = budget_quality.grant_quality(store, grant_id, today=TODAY)
    assert quality["expenditures_checked"] == 0
    assert quality["commitments_checked"] == 0


def test_budget_last_asserts(store: Store) -> None:
    from sementa import budget_analysis

    grant_id, _lines = funded_grant(store)
    risks = budget_analysis.category_risk(store, grant_id=grant_id)
    assert len(risks) == 7
    throughput = budget_analysis.approval_throughput(store)
    assert throughput["expenditures"] == 0
    assert throughput["median_decision_lag_days"] is None


def test_budget_analysis_reading(store: Store) -> None:
    from sementa import budget_analysis

    concentration = budget_analysis.funder_concentration(store)
    assert concentration["total_award_cents"] == 0
    assert concentration["concentration"] == "spread"
    assert concentration["herfindahl_index"] == 0.0


def test_budget_empty_portfolio(store: Store) -> None:
    from sementa import budget_history, budget_quality

    assert budget_history.portfolio_history(store)["total_grants"] == 0
    assert budget_quality.portfolio_quality(store, today=TODAY) == []
    report = budget_history.annual_report(store, 2022, today=TODAY)
    assert "Grants started in 2022: 0." in report
    assert "Unapproved expenditure awaiting decision: 0 item(s)." in report


def test_budget_one_more_assert(store: Store) -> None:
    from sementa import budget_export

    assert budget_export.grants_csv(store).count("\n") == 1
    assert "code,title,funder" in budget_export.grants_csv(store)


def test_budget_header_asserts(store: Store) -> None:
    from sementa import budget_export

    grant_id, _lines = funded_grant(store)
    assert "grant_code,category,label" in budget_export.lines_csv(store, grant_id)
    assert "grant_code,code,category" in budget_export.expenditures_csv(store, grant_id)
