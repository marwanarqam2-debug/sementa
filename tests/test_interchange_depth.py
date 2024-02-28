"""Interchange reports and depth: distributions, ageing, grading, previews."""

import datetime

import pytest

from conftest import TODAY, run_json_line
from sementa import declarations, interchange, interchange_depth, interchange_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_interchange import CHECKSUM, add_good, make_package, validated_package


def decided_package(
    store: Store,
    code: str,
    outcome: str,
    *,
    partner: str = "Partner Genebank",
    direction: str = "outbound",
    standard: str = "MCPD_v2_1",
) -> int:
    package_id = validated_package(
        store, code, partner_name=partner, direction=direction, standard=standard, checksum=CHECKSUM
    )
    interchange.dispatch_package(store, package_id)
    interchange.decide_package(
        store,
        package_id,
        outcome=outcome,
        reason="verdict recorded" if outcome == "rejected" else "",
    )
    return package_id


def test_package_summary_counts(store: Store) -> None:
    package_id = make_package(store, record_count=2)
    add_good(store, package_id, "ACC-0001")
    add_good(store, package_id, "ACC-0002", collecting_number="")
    summary = interchange_reports.package_summary(store, package_id)
    assert summary["records"] == 2 and summary["count_matches"] is True
    assert summary["checksum_present"] is False
    assert summary["records_by_status"] == {"unchecked": 2, "valid": 0, "warning": 0, "error": 0}
    assert summary["mean_completeness"] == 0.0
    interchange.validate_package(store, package_id)
    summary = interchange_reports.package_summary(store, package_id)
    assert summary["records_by_status"]["valid"] == 1
    assert summary["records_by_status"]["warning"] == 1
    assert summary["mean_completeness"] == 92.8
    assert summary["open_issues"] == {"error": 0, "warning": 1, "info": 0}


def test_completeness_distribution_bands_and_fields(store: Store) -> None:
    package_id = make_package(store, record_count=4)
    add_good(store, package_id, "ACC-0001")  # 100 complete
    add_good(store, package_id, "ACC-0002", collecting_number="")  # 85.7 good
    add_good(
        store, package_id, "ACC-0003", country_of_origin="", collecting_number=""
    )  # 71.4 partial
    add_good(
        store, package_id, "ACC-0004", country_of_origin="", taxon_name="", collecting_number=""
    )  # 57.1 poor
    unchecked_id = make_package(store, "PKG-NEW", record_count=1)
    add_good(store, unchecked_id, "ACC-0009")
    interchange.validate_package(store, package_id)
    distribution = interchange_reports.completeness_distribution(store)
    assert distribution["records"] == 5 and distribution["checked"] == 4
    assert distribution["unchecked"] == 1
    assert distribution["bands"] == {"complete": 1, "good": 1, "partial": 1, "poor": 1}
    assert distribution["band_percent"]["complete"] == 25.0
    assert distribution["mean_completeness"] == 78.5
    assert distribution["median_completeness"] == 78.6
    by_field = {
        (row["field_name"], row["severity"]): row["n"]
        for row in distribution["open_findings_by_field"]
    }  # type: ignore[union-attr]
    assert by_field[("country_of_origin", "error")] == 2
    assert by_field[("collecting_number", "warning")] == 3
    scoped = interchange_reports.completeness_distribution(store, unchecked_id)
    assert scoped["records"] == 1 and scoped["checked"] == 0
    assert scoped["mean_completeness"] is None


def test_partner_history_rates(store: Store) -> None:
    decided_package(store, "PKG-1", "accepted")
    decided_package(store, "PKG-2", "rejected")
    decided_package(store, "PKG-3", "accepted", partner="Other Bank", direction="inbound")
    make_package(store, "PKG-4", partner_name="Other Bank")
    history = interchange_reports.partner_history(store)
    assert [row["partner_name"] for row in history] == ["Other Bank", "Partner Genebank"]
    partner = history[1]
    assert partner["packages"] == 2 and partner["outbound"] == 2
    assert partner["accepted"] == 1 and partner["rejected"] == 1
    assert partner["decided"] == 2 and partner["acceptance_percent"] == 50.0
    assert partner["records"] == 2 and partner["mean_completeness"] == 100.0
    assert partner["last_activity"] == TODAY.isoformat()
    other = history[0]
    assert other["inbound"] == 1 and other["in_flight"] == 1
    assert other["acceptance_percent"] == 100.0


def test_issue_ageing_buckets_and_closure(store: Store) -> None:
    old_id = make_package(store, "PKG-OLD")
    add_good(store, old_id, country_of_origin="")
    interchange.validate_package(store, old_id, today=TODAY - datetime.timedelta(days=100))
    new_id = make_package(store, "PKG-NEW")
    add_good(store, new_id, collecting_number="")
    interchange.validate_package(store, new_id, today=TODAY - datetime.timedelta(days=5))
    manual = interchange.add_issue(
        store,
        new_id,
        severity="info",
        field_name="notes",
        message="partner asked about format",
        today=TODAY,
    )
    interchange.close_issue(store, manual.id, status="resolved", reason="answered")
    ageing = interchange_reports.issue_ageing(store, today=TODAY)
    assert ageing["open"] == 2
    assert ageing["by_severity"] == {"error": 1, "warning": 1, "info": 0}
    assert ageing["by_bucket"] == {"not_due": 0, "1_30_days": 1, "31_90_days": 0, "over_90_days": 1}
    assert ageing["stale"] == 1 and ageing["oldest_age_days"] == 100
    assert ageing["resolved"] == 1 and ageing["waived"] == 0
    assert ageing["closure_percent"] == 33.3
    issues = ageing["issues"]
    assert isinstance(issues, list)
    assert issues[0]["package_code"] == "PKG-OLD" and issues[0]["age_days"] == 100


def test_standard_coverage_includes_zero_rows(store: Store) -> None:
    decided_package(store, "PKG-1", "accepted")
    decided_package(store, "PKG-2", "rejected", standard="Genesys", direction="inbound")
    coverage = interchange_reports.standard_coverage(store)
    assert [row["standard"] for row in coverage] == [
        "MCPD_v2_1",
        "Genesys",
        "EURISCO",
        "DarwinCore",
    ]
    mcpd, genesys, eurisco, _ = coverage
    assert mcpd["packages"] == 1 and mcpd["acceptance_percent"] == 100.0
    assert mcpd["mean_completeness"] == 100.0 and mcpd["records"] == 1
    assert genesys["inbound"] == 1 and genesys["acceptance_percent"] == 0.0
    assert eurisco["packages"] == 0 and eurisco["acceptance_percent"] is None
    assert eurisco["mean_completeness"] is None


def test_attention_list_queues(store: Store) -> None:
    draft_id = make_package(store, "PKG-DRAFT")
    add_good(store, draft_id, country_of_origin="")
    interchange.validate_package(store, draft_id)
    stale_id = make_package(store, "PKG-STALE", checksum=CHECKSUM)
    add_good(store, stale_id)
    interchange.validate_package(store, stale_id, today=TODAY - datetime.timedelta(days=20))
    no_checksum_id = validated_package(store, "PKG-NOSUM")
    verdict_id = make_package(store, "PKG-WAIT", checksum=CHECKSUM)
    add_good(store, verdict_id)
    interchange.validate_package(store, verdict_id, today=TODAY - datetime.timedelta(days=45))
    interchange.dispatch_package(store, verdict_id, today=TODAY - datetime.timedelta(days=40))
    fresh_id = validated_package(store, "PKG-FRESH", checksum=CHECKSUM)
    attention = interchange_reports.attention_list(store, today=TODAY)
    codes = [row["code"] for row in attention]
    assert codes[0] == "PKG-DRAFT"
    assert set(codes) == {"PKG-DRAFT", "PKG-STALE", "PKG-NOSUM", "PKG-WAIT"}
    assert "PKG-FRESH" not in codes and fresh_id != stale_id
    by_code = {row["code"]: row for row in attention}
    assert by_code["PKG-DRAFT"]["open_errors"] == 1
    assert by_code["PKG-STALE"]["days_waiting"] == 20
    assert "no checksum" in str(by_code["PKG-NOSUM"]["reason"])
    assert by_code["PKG-WAIT"]["days_waiting"] == 40
    assert no_checksum_id != verdict_id


def test_dashboard_health_and_sections(store: Store) -> None:
    empty = interchange_reports.interchange_dashboard(store, today=TODAY)
    assert empty["healthy"] is True and empty["packages"] == 0
    package_id = make_package(store)
    add_good(store, package_id, country_of_origin="")
    interchange.validate_package(store, package_id)
    dashboard = interchange_reports.interchange_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["packages"] == 1 and dashboard["records"] == 1
    assert dashboard["by_status"] == {"draft": 1}
    assert dashboard["records_by_status"] == {"error": 1}
    assert dashboard["mean_completeness"] == 85.7
    queue = dashboard["attention_queue"]
    assert isinstance(queue, list) and len(queue) == 1
    lines = dashboard["attention"]
    assert isinstance(lines, list) and lines
    assert dashboard["open_issues_by_severity"] == {"error": 1, "warning": 0, "info": 0}


def test_briefing_states_the_package(store: Store) -> None:
    package_id = validated_package(store, direction="inbound", checksum=CHECKSUM)
    briefing = interchange_depth.package_briefing(store, package_id, today=TODAY)
    assert "PKG-1" in briefing and "inbound" in briefing
    assert "1 loaded, 1 declared (matching)" in briefing
    assert "mean completeness 100.0%" in briefing
    assert "Checksum recorded" in briefing
    assert "Matching: 0 of 1" in briefing


def test_guidance_payloads(store: Store) -> None:
    phases = (
        "agreeing",
        "preparing",
        "validating",
        "correcting",
        "waiving",
        "dispatching",
        "receiving",
        "matching",
        "deciding",
        "archiving",
        "partner_relations",
        "standards",
        "data_quality",
        "security",
        "record_keeping",
        "training",
        "auditing",
        "season_planning",
    )
    for phase in phases:
        payload = interchange_depth.checklist(store, phase)
        assert payload["phase"] == phase and payload["step_count"] == 8
        steps = payload["steps"]
        assert isinstance(steps, list) and steps[0]["step"] == 1
    with pytest.raises(ValidationError, match="phase"):
        interchange_depth.checklist(store, "celebrating")
    glossary = interchange_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 70
    assert terms[0]["term"] == "package"
    faq = interchange_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 20


def test_package_quality_grading(store: Store) -> None:
    clean_id = validated_package(store, "PKG-CLEAN", checksum=CHECKSUM)
    clean = interchange_depth.package_quality(store, clean_id)
    assert clean["score"] == 100.0 and clean["grade"] == "audit_ready"
    thin_id = make_package(store, "PKG-THIN", record_count=2, contact="")
    add_good(store, thin_id, "ACC-0001", country_of_origin="", collecting_number="")
    interchange.validate_package(store, thin_id)
    thin = interchange_depth.package_quality(store, thin_id)
    # 71.4 mean - 20 two open errors - 2 warning - 15 count - 5 contact.
    assert thin["score"] == 29.4 and thin["grade"] == "audit_risk"
    assert len(thin["findings"]) >= 4  # type: ignore[arg-type]
    portfolio = interchange_depth.portfolio_quality(store)
    assert [row["package_code"] for row in portfolio] == ["PKG-THIN", "PKG-CLEAN"]


def test_accept_and_reject_previews(store: Store) -> None:
    package_id = validated_package(store, direction="inbound", checksum=CHECKSUM)
    early = interchange_depth.accept_preview(store, package_id)
    assert early["ready"] is False
    blockers = early["blockers"]
    assert isinstance(blockers, list) and any("validated" in str(b) for b in blockers)
    interchange.dispatch_package(store, package_id)
    ready = interchange_depth.accept_preview(store, package_id)
    assert ready["ready"] is True and ready["blockers"] == []
    matching = ready["matching"]
    assert isinstance(matching, dict)
    assert matching["matched"] == 0 and matching["unmatched_numbers"] == ["ACC-0001"]
    interchange.add_issue(
        store, package_id, severity="error", field_name="taxon_name", message="name unresolved"
    )
    blocked = interchange_depth.accept_preview(store, package_id)
    assert blocked["ready"] is False
    rejection = interchange_depth.reject_preview(store, package_id)
    assert rejection["ready"] is True and rejection["records_stranded"] == 1
    assert rejection["matched_records_forgone"] == 0
    assert rejection["partner_prior_rejections"] == 0
    assert rejection["reason_required"] is True
    decided_package(store, "PKG-OLD", "rejected")
    again = interchange_depth.reject_preview(store, package_id)
    assert again["partner_prior_rejections"] == 1
    assert again["partner_acceptance_percent"] == 0.0


def test_method_notes_state_the_method(store: Store) -> None:
    notes = interchange_depth.method_notes(store)
    fields = notes["mcpd_fields"]
    assert isinstance(fields, list) and len(fields) == 7
    assert [field["descriptor"] for field in fields] == [
        "INSTCODE",
        "ACCENUMB",
        "GENUS + SPECIES",
        "ORIGCTY",
        "SAMPSTAT",
        "ACQDATE",
        "COLLNUMB",
    ]
    assert fields[-1]["requirement"] == "recommended"
    scoring = notes["scoring"]
    assert isinstance(scoring, dict)
    assert scoring["required_fields"] == list(declarations.INTERCHANGE_REQUIRED_FIELDS)
    thresholds = notes["thresholds"]
    assert isinstance(thresholds, dict) and thresholds["stale_days"] == 14
    lifecycle = notes["lifecycle"]
    assert isinstance(lifecycle, dict)
    transitions = lifecycle["transitions"]
    assert isinstance(transitions, dict)
    assert transitions["validated"] == ["draft", "sent", "received", "archived"]


def test_reports_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, _ = run_json_line(
        db, capsys, "interchange create --code PKG-CLI --partner-name Partner --record-count 1"
    )
    assert code == 0
    code, _ = run_json_line(
        db, capsys, "interchange add-record 1 --accession-number ACC-0001 --country-of-origin XX"
    )
    assert code == 0
    code, payload = run_json_line(db, capsys, "interchange validate 1")
    assert code == 0 and isinstance(payload, dict) and payload["passed"] is False
    # Dashboard and attention flag the held package with exit 1.
    code, payload = run_json_line(db, capsys, "interchange dashboard")
    assert code == 1 and isinstance(payload, dict) and payload["healthy"] is False
    code, payload = run_json_line(db, capsys, "interchange attention")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json_line(db, capsys, "interchange ageing")
    assert code == 0 and isinstance(payload, dict) and payload["open"] >= 1
    code, payload = run_json_line(db, capsys, "interchange standards")
    assert code == 0 and isinstance(payload, list) and len(payload) == 4
    code, payload = run_json_line(db, capsys, "interchange quality 1")
    assert code == 0 and isinstance(payload, dict) and payload["grade"] == "audit_risk"
    code, payload = run_json_line(db, capsys, "interchange methods")
    assert code == 0 and isinstance(payload, dict) and len(payload["mcpd_fields"]) == 7
    code, payload = run_json_line(db, capsys, "interchange checklist validating")
    assert code == 0 and isinstance(payload, dict) and payload["step_count"] == 8
