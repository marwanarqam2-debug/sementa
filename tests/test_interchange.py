"""Passport-data interchange: packages, validation, verdicts, matching."""

import datetime

import pytest

from conftest import TODAY, make_accession, make_taxon, run_json_line, run_line, seed_cli_accession
from sementa import interchange
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

CHECKSUM = "a" * 64
GOOD: dict[str, object] = dict(
    institute_code="ETH001",
    taxon_name="Triticum aestivum",
    country_of_origin="ET",
    biological_status="landrace",
    acquisition_date="2024-03-01",
    collecting_number="COLL-17",
)


def make_package(store: Store, code: str = "PKG-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code, partner_name="Partner Genebank", record_count=1, contact="Curator"
    )
    return interchange.create_package(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def add_good(store: Store, package_id: int, number: str = "ACC-0001", **overrides: object) -> int:
    fields = {**GOOD, **overrides}
    return interchange.add_record(store, package_id, accession_number=number, **fields).id  # type: ignore[arg-type]


def validated_package(store: Store, code: str = "PKG-1", **overrides: object) -> int:
    package_id = make_package(store, code, **overrides)
    add_good(store, package_id)
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is True
    return package_id


def test_create_list_and_identity_rules(store: Store) -> None:
    package_id = make_package(store, direction="inbound", standard="EURISCO")
    package = interchange.get_package(store, package_id)
    assert package.status == "draft" and package.outbound is False
    assert interchange.get_package_by_code(store, "PKG-1").id == package_id
    assert [row.code for row in interchange.list_packages(store, direction="inbound")] == ["PKG-1"]
    assert interchange.list_packages(store, standard="Genesys") == []
    with pytest.raises(ConflictError, match="already exists"):
        make_package(store)
    with pytest.raises(ValidationError, match="direction"):
        make_package(store, "PKG-2", direction="sideways")
    with pytest.raises(ValidationError, match="standard"):
        make_package(store, "PKG-2", standard="MCPD_v9")
    with pytest.raises(ValidationError, match="sha256"):
        make_package(store, "PKG-2", checksum="not-a-digest")
    with pytest.raises(ValidationError, match="record_count"):
        make_package(store, "PKG-2", record_count=-1)
    with pytest.raises(NotFoundError):
        interchange.get_package(store, 9999)


def test_revise_package_draft_only(store: Store) -> None:
    package_id = make_package(store, checksum=CHECKSUM)
    revised = interchange.revise_package(store, package_id, record_count=4, contact="New Lead")
    assert revised.record_count == 4 and revised.contact == "New Lead"
    cleared = interchange.revise_package(store, package_id, clear_checksum=True)
    assert cleared.checksum == ""
    with pytest.raises(ValidationError, match="not both"):
        interchange.revise_package(store, package_id, checksum=CHECKSUM, clear_checksum=True)
    with pytest.raises(ValidationError, match="nothing to revise"):
        interchange.revise_package(store, package_id)
    interchange.revise_package(store, package_id, record_count=1)
    add_good(store, package_id)
    interchange.validate_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        interchange.revise_package(store, package_id, contact="Too Late")


def test_add_and_remove_records(store: Store) -> None:
    package_id = make_package(store, record_count=2)
    record_id = add_good(store, package_id)
    with pytest.raises(ConflictError, match="already has a record"):
        add_good(store, package_id)
    messy = interchange.add_record(
        store, package_id, accession_number="PGR-9", country_of_origin="Ethiopia"
    )
    assert messy.validation_status == "unchecked" and messy.completeness_score == 0
    interchange.validate_package(store, package_id)
    assert interchange.list_issues(store, package_id)
    package = interchange.remove_record(store, messy.id)
    assert package.code == "PKG-1"
    assert [row.id for row in interchange.list_records(store, package_id)] == [record_id]
    assert all(issue.record_id != messy.id for issue in interchange.list_issues(store, package_id))
    with pytest.raises(NotFoundError):
        interchange.get_record(store, messy.id)


@pytest.mark.parametrize(
    ("overrides", "score", "status"),
    [
        ({}, 100.0, "valid"),
        ({"collecting_number": ""}, 85.7, "warning"),
        ({"biological_status": "unknown"}, 100.0, "warning"),
        ({"taxon_name": "Triticum"}, 100.0, "warning"),
        ({"country_of_origin": ""}, 85.7, "error"),
        ({"country_of_origin": "et"}, 85.7, "error"),
        ({"country_of_origin": "", "collecting_number": ""}, 71.4, "error"),
        ({"taxon_name": "triticum aestivum"}, 85.7, "error"),
        ({"biological_status": "cultivated"}, 85.7, "error"),
        ({"acquisition_date": "2027-01-01"}, 85.7, "error"),
        ({"acquisition_date": "March 2024"}, 85.7, "error"),
        ({"institute_code": "eth 001"}, 85.7, "error"),
    ],
)
def test_assess_record_scoring(
    store: Store,
    overrides: dict[str, object],
    score: float,
    status: str,
) -> None:
    package_id = make_package(store)
    record_id = add_good(store, package_id, **overrides)
    assessed = interchange.assess_record(interchange.get_record(store, record_id), today=TODAY)
    assert assessed["completeness_score"] == score
    assert assessed["validation_status"] == status
    findings = assessed["findings"]
    assert isinstance(findings, list)
    assert bool(findings) is (status != "valid")


def test_validate_passes_with_warnings_and_stamps_date(store: Store) -> None:
    package_id = make_package(store)
    add_good(store, package_id, collecting_number="")
    result = interchange.validate_package(store, package_id)
    assert result == {
        "package_code": "PKG-1",
        "status": "validated",
        "passed": True,
        "records": 1,
        "declared_record_count": 1,
        "count_matches": True,
        "valid": 0,
        "warning": 1,
        "error": 0,
        "open_errors": 0,
        "open_warnings": 1,
        "mean_completeness": 85.7,
    }
    package = interchange.get_package(store, package_id)
    assert package.status == "validated" and package.validated_date == TODAY
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        interchange.validate_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        add_good(store, package_id, "ACC-0002")


@pytest.mark.parametrize(
    ("record_count", "records", "fragment"),
    [(0, 1, "undeclared"), (3, 1, "does not match"), (1, 0, "no records")],
)
def test_validate_held_by_count_rules(
    store: Store,
    record_count: int,
    records: int,
    fragment: str,
) -> None:
    package_id = make_package(store, record_count=record_count)
    for index in range(records):
        add_good(store, package_id, f"ACC-000{index + 1}")
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is False and result["status"] == "draft"
    assert result["count_matches"] is False and result["open_errors"] == 1
    issues = interchange.list_issues(store, package_id)
    assert len(issues) == 1 and issues[0].record_id is None
    assert issues[0].field_name == "record_count" and fragment in issues[0].message


def test_validate_materialises_and_regenerates_issues(store: Store) -> None:
    package_id = make_package(store)
    record_id = add_good(store, package_id, country_of_origin="", taxon_name="")
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is False and result["error"] == 1
    assert result["mean_completeness"] == 71.4
    issues = interchange.list_issues(store, package_id)
    assert {(issue.field_name, issue.severity, issue.origin) for issue in issues} == {
        ("country_of_origin", "error", "auto"),
        ("taxon_name", "error", "auto"),
    }
    assert all(issue.detected_date == TODAY and issue.open for issue in issues)
    record = interchange.get_record(store, record_id)
    assert record.validation_status == "error" and "country_of_origin" in record.issue_text
    # Re-validation regenerates rather than duplicates open auto issues.
    interchange.validate_package(store, package_id)
    assert len(interchange.list_issues(store, package_id)) == 2
    # Fix by remove-and-reload, then the package passes clean.
    interchange.remove_record(store, record_id)
    add_good(store, package_id)
    assert interchange.validate_package(store, package_id)["passed"] is True
    assert interchange.list_issues(store, package_id) == []


def test_manual_issue_blocks_and_waiver_suppresses(store: Store) -> None:
    package_id = make_package(store)
    record_id = add_good(store, package_id, country_of_origin="")
    interchange.validate_package(store, package_id)
    (error_issue,) = interchange.list_issues(store, package_id)
    with pytest.raises(ValidationError, match="reason"):
        interchange.close_issue(store, error_issue.id, status="waived", reason=" ")
    waived = interchange.close_issue(
        store, error_issue.id, status="waived", reason="origin genuinely unknown pre-1960"
    )
    assert waived.status == "waived" and waived.resolved_date == TODAY
    with pytest.raises(RuleRefusedError, match="already waived"):
        interchange.close_issue(store, error_issue.id, status="resolved")
    # The waived finding is not re-raised; the package passes with the
    # record still carrying its error verdict and completeness score.
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is True and result["error"] == 1 and result["open_errors"] == 0
    assert interchange.get_record(store, record_id).completeness_score == 85.7


def test_resolved_auto_issue_reraises_if_unfixed(store: Store) -> None:
    package_id = make_package(store)
    add_good(store, package_id, country_of_origin="")
    interchange.validate_package(store, package_id)
    (issue,) = interchange.list_issues(store, package_id)
    interchange.close_issue(store, issue.id, status="resolved", reason="thought fixed")
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is False and result["open_errors"] == 1
    open_issues = [row for row in interchange.list_issues(store, package_id) if row.open]
    assert len(open_issues) == 1 and open_issues[0].id != issue.id


def test_manual_issue_lifecycle_and_scope(store: Store) -> None:
    package_id = validated_package(store)
    other_id = make_package(store, "PKG-2")
    record_id = interchange.list_records(store, package_id)[0].id
    with pytest.raises(ValidationError, match="does not belong"):
        interchange.add_issue(
            store, other_id, field_name="taxon_name", message="wrong package", record_id=record_id
        )
    issue = interchange.add_issue(
        store,
        package_id,
        severity="error",
        field_name="checksum",
        message="partner disputes digest",
    )
    assert issue.origin == "manual" and issue.open
    with pytest.raises(RuleRefusedError, match="open error"):
        interchange.dispatch_package(store, package_id, checksum=CHECKSUM)
    interchange.close_issue(store, issue.id, status="resolved", reason="digest confirmed")
    dispatched = interchange.dispatch_package(store, package_id, checksum=CHECKSUM)
    assert dispatched.status == "sent"
    interchange.decide_package(store, package_id, outcome="accepted")
    with pytest.raises(RuleRefusedError, match="issue list is closed"):
        interchange.add_issue(store, package_id, field_name="notes", message="too late")


def test_dispatch_direction_aware_and_checksum_gate(store: Store) -> None:
    outbound = validated_package(store, "PKG-OUT")
    with pytest.raises(RuleRefusedError, match="no checksum"):
        interchange.dispatch_package(store, outbound)
    with pytest.raises(ValidationError, match="sha256"):
        interchange.dispatch_package(store, outbound, checksum="XYZ")
    with pytest.raises(ValidationError, match="future"):
        interchange.dispatch_package(store, outbound, checksum=CHECKSUM, event_date="2026-06-02")
    sent = interchange.dispatch_package(store, outbound, checksum=CHECKSUM)
    assert sent.status == "sent" and sent.sent_date == TODAY and sent.received_date is None
    assert sent.checksum == CHECKSUM
    inbound = validated_package(store, "PKG-IN", direction="inbound", checksum=CHECKSUM)
    received = interchange.dispatch_package(store, inbound, event_date="2026-06-01")
    assert received.status == "received" and received.received_date == TODAY
    draft = make_package(store, "PKG-DRAFT", checksum=CHECKSUM)
    with pytest.raises(RuleRefusedError, match="cannot move from draft to sent"):
        interchange.dispatch_package(store, draft)


def test_dispatch_event_cannot_predate_validation(store: Store) -> None:
    package_id = make_package(store, checksum=CHECKSUM)
    add_good(store, package_id)
    interchange.validate_package(store, package_id, today=TODAY)
    with pytest.raises(ValidationError, match="predates validation"):
        interchange.dispatch_package(store, package_id, event_date="2026-05-01")


def test_decide_accept_and_reject_gates(store: Store) -> None:
    accepted_id = validated_package(store, "PKG-A", checksum=CHECKSUM)
    with pytest.raises(RuleRefusedError, match="cannot move from validated to accepted"):
        interchange.decide_package(store, accepted_id, outcome="accepted")
    interchange.dispatch_package(store, accepted_id)
    accepted = interchange.decide_package(
        store, accepted_id, outcome="accepted", reason="partner confirmed receipt"
    )
    assert accepted.status == "accepted" and accepted.decided_date == TODAY
    assert accepted.decision_reason == "partner confirmed receipt"

    rejected_id = validated_package(store, "PKG-R", direction="inbound", checksum=CHECKSUM)
    interchange.dispatch_package(store, rejected_id)
    interchange.add_issue(
        store,
        rejected_id,
        severity="error",
        field_name="taxon_name",
        message="names do not resolve",
    )
    with pytest.raises(RuleRefusedError, match="open error"):
        interchange.decide_package(store, rejected_id, outcome="accepted")
    with pytest.raises(ValidationError, match="reason"):
        interchange.decide_package(store, rejected_id, outcome="rejected", reason="")
    rejected = interchange.decide_package(
        store, rejected_id, outcome="rejected", reason="taxon names do not resolve"
    )
    assert rejected.status == "rejected" and rejected.decided_date == TODAY
    with pytest.raises(ValidationError, match="outcome"):
        interchange.decide_package(store, rejected_id, outcome="shrugged")


def test_return_and_archive_transitions(store: Store) -> None:
    package_id = validated_package(store, checksum=CHECKSUM)
    returned = interchange.transition_package(store, package_id, "draft", reason="rework")
    assert returned.status == "draft" and returned.validated_date is None
    interchange.validate_package(store, package_id)
    interchange.dispatch_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="cannot move from sent to archived"):
        interchange.transition_package(store, package_id, "archived")
    interchange.decide_package(store, package_id, outcome="accepted")
    archived = interchange.transition_package(store, package_id, "archived")
    assert archived.status == "archived"
    abandoned = make_package(store, "PKG-OLD")
    assert interchange.transition_package(store, abandoned, "archived").status == "archived"
    with pytest.raises(ValidationError, match="target"):
        interchange.transition_package(store, abandoned, "sent")


def _local_accession(store: Store, taxon_id: int, number: str = "ACC-0001") -> int:
    return make_accession(
        store,
        taxon_id,
        None,
        number=number,
        acquisition_source="exchange",
        origin_country="ET",
        biological_status="landrace",
    )


def test_match_report_matched_unmatched_discrepancies(store: Store) -> None:
    taxon_id = make_taxon(store)
    _local_accession(store, taxon_id)
    package_id = make_package(store, direction="inbound", record_count=3, checksum=CHECKSUM)
    add_good(store, package_id, "ACC-0001")
    add_good(store, package_id, "ACC-0002", taxon_name="Hordeum vulgare")
    # Second local accession would match ACC-0002; instead make the
    # discrepancy case a third record reusing a local number shape.
    add_good(store, package_id, "ACC-0003", country_of_origin="KE", biological_status="cultivar")
    _local_accession(store, taxon_id, "ACC-0003")
    provisional = interchange.match_report(store, package_id)
    assert provisional["provisional"] is True
    assert provisional["matched"] == 2 and provisional["unmatched"] == 1
    assert provisional["matched_percent"] == 66.7
    assert provisional["with_discrepancies"] == 1
    matched = provisional["matched_records"]
    assert isinstance(matched, list)
    discrepancy_row = next(row for row in matched if row["accession_number"] == "ACC-0003")
    assert len(discrepancy_row["discrepancies"]) == 2
    interchange.validate_package(store, package_id)
    interchange.dispatch_package(store, package_id)
    interchange.decide_package(store, package_id, outcome="accepted")
    final = interchange.match_report(store, package_id)
    assert final["provisional"] is False and final["package_status"] == "accepted"


def test_match_report_refuses_outbound(store: Store) -> None:
    package_id = make_package(store)
    add_good(store, package_id)
    with pytest.raises(RuleRefusedError, match="outbound"):
        interchange.match_report(store, package_id)


def test_interchange_cli_outbound_round_trip(
    db: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, payload = run_json_line(
        db,
        capsys,
        "interchange create --code PKG-CLI --partner-name Partner --record-count 1"
        " --contact Curator",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "draft"
    code, payload = run_json_line(
        db,
        capsys,
        "interchange add-record 1 --accession-number ACC-0001 --institute-code ETH001"
        " --taxon-name 'Triticum aestivum' --country-of-origin ET"
        " --biological-status landrace --acquisition-date 2024-03-01"
        " --collecting-number COLL-17",
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["validation_status"] == "unchecked"
    code, payload = run_json_line(db, capsys, "interchange validate 1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["passed"] is True and payload["mean_completeness"] == 100.0
    # Dispatch without a checksum is a rule refusal: exit 1.
    assert run_line(db, "interchange dispatch 1") == 1
    code, payload = run_json_line(db, capsys, f"interchange dispatch 1 --checksum {CHECKSUM}")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "sent"
    code, payload = run_json_line(db, capsys, "interchange accept 1 --reason confirmed")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "accepted"
    code, payload = run_json_line(db, capsys, "interchange archive 1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "archived"
    code, payload = run_json_line(db, capsys, "interchange dashboard")
    assert code == 0 and isinstance(payload, dict) and payload["healthy"] is True


def test_interchange_cli_inbound_match_and_refusals(
    db: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    seed_cli_accession(db)
    code, _ = run_json_line(
        db,
        capsys,
        "interchange create --code PKG-IN --partner-name Partner --direction inbound"
        f" --record-count 2 --checksum {CHECKSUM}",
    )
    assert code == 0
    for number in ("ACC-0001", "ACC-9999"):
        code, _ = run_json_line(
            db,
            capsys,
            f"interchange add-record 1 --accession-number {number} --institute-code ETH001"
            " --taxon-name 'Triticum aestivum' --country-of-origin ET"
            " --biological-status landrace --acquisition-date 2024-03-01"
            " --collecting-number COLL-17",
        )
        assert code == 0
    # Duplicate accession number in one package: conflict, exit 1.
    assert run_line(db, "interchange add-record 1 --accession-number ACC-0001") == 1
    code, payload = run_json_line(db, capsys, "interchange validate 1")
    assert code == 0 and isinstance(payload, dict) and payload["passed"] is True
    code, payload = run_json_line(db, capsys, "interchange dispatch 1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "received"
    code, payload = run_json_line(db, capsys, "interchange match 1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["matched"] == 1 and payload["unmatched"] == 1
    assert payload["matched_percent"] == 50.0 and payload["provisional"] is True
    # Rejecting without a reason is unusable input: argparse exit 2.
    with pytest.raises(SystemExit) as exit_info:
        run_line(db, "interchange reject 1")
    assert exit_info.value.code == 2
    code, payload = run_json_line(db, capsys, "interchange reject 1 --reason 'half unknown'")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "rejected"
    # Unknown package id: not found, exit 1.
    assert run_line(db, "interchange show 9999") == 1


def test_validation_dates_use_injected_today(store: Store) -> None:
    package_id = make_package(store, checksum=CHECKSUM)
    add_good(store, package_id, acquisition_date="2026-05-15")
    early = interchange.validate_package(store, package_id, today=datetime.date(2026, 5, 1))
    assert early["passed"] is False  # acquisition still in the future then
    later = interchange.validate_package(store, package_id, today=TODAY)
    assert later["passed"] is True


def test_checksum_bytes_matches_sha256() -> None:
    digest = interchange.checksum_bytes(b"passport package bytes")
    assert len(digest) == 64 and digest == digest.lower()
    assert interchange.checksum_bytes(b"passport package bytes") == digest
    assert interchange.checksum_bytes(b"other bytes") != digest
