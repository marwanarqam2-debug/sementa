"""Interchange matching and verdict suites split from packages."""

import datetime

import pytest

from conftest import TODAY
from sementa import interchange
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_interchange import CHECKSUM, add_good, make_package, validated_package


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
