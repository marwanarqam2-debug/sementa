"""Budget depth: briefing, analysis, guidance, quality, scenarios."""

import pytest

from conftest import TODAY, run_json_line
from sementa.errors import ValidationError
from sementa.store import Store
from test_budget import approved_spend, funded_grant, spend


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
    assert payload["step_count"] == 11  # type: ignore[index]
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
