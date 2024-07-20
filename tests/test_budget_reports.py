"""Budget reports, CLI, and depth suites split from test_budget.

Helpers (funded grants, spend, commitments) live in test_budget so
the lifecycle suite and this reporting suite build identical books;
only the questions asked of those books differ between the files.
"""

import datetime

import pytest

from conftest import TODAY, run_json_line, run_line, run_ok_line
from sementa import budget, budget_lines, budget_reports, budget_spend
from sementa.errors import ValidationError
from sementa.store import Store
from test_budget import approved_spend, funded_grant, spend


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
    assert spending["step_count"] == 11
    assert "claims immediately" in spending["steps"][2]["instruction"]  # type: ignore[index]
    guidance = budget_checklist.category_guidance(store, "fieldwork")
    assert any("per diems" in line for line in guidance["instructions"])  # type: ignore[union-attr]
    terms = {row["term"]: row["meaning"] for row in budget_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "USD cents" in terms["award"]
    questions = budget_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 12  # type: ignore[arg-type]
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
