"""Interchange quality, previews, method notes, and reports CLI."""

import pytest

from conftest import run_json_line
from sementa import declarations, interchange, interchange_depth
from sementa.store import Store
from test_interchange import CHECKSUM, add_good, make_package, validated_package
from test_interchange_depth import decided_package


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
    assert code == 0 and isinstance(payload, dict) and payload["step_count"] == 15
