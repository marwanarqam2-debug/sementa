"""Certification edge states: briefings, readiness, registers, traces."""

import datetime

import pytest

from sementa import (
    certification,
    certification_analysis,
    certification_export,
    certification_history,
    certification_planning,
    certification_scenarios,
)
from sementa.errors import NotFoundError
from sementa.store import Store
from test_certification import (
    make_active_scheme,
    make_application,
    make_certified,
    make_decision,
    make_labels,
    make_submitted_application,
    make_verified_evidence,
)


def test_briefing_no_labels_yet(store: Store) -> None:
    _application_id, decision_id, _again = make_certified(store)
    briefing = certification_scenarios.certificate_briefing(store, decision_id)
    assert "no labels in the drawer" in str(briefing["reading"])
    assert briefing["appeal_window_open"] is True
    assert briefing["days_to_expiry"] is not None


def test_briefing_expired_certificate(store: Store) -> None:
    _application_id, decision_id, _again = make_certified(store)
    briefing = certification_scenarios.certificate_briefing(
        store, decision_id, today=datetime.date(2027, 6, 1)
    )
    assert "expired" in str(briefing["reading"])
    assert briefing["appeal_window_open"] is False


def test_briefing_fully_labelled(store: Store) -> None:
    application_id, decision_id, _again = make_certified(store)
    declared = certification.get_application(store, application_id).declared_quantity_kg
    count = int(declared // 25)
    make_labels(store, decision_id, issued_count=count)
    briefing = certification_scenarios.certificate_briefing(store, decision_id)
    assert "label(s) remaining" in str(briefing["reading"]) or "fully labelled" in str(
        briefing["reading"]
    )


def test_briefing_unknown_decision(store: Store) -> None:
    with pytest.raises(NotFoundError):
        certification_scenarios.certificate_briefing(store, 999)


def test_readiness_empty_store(store: Store) -> None:
    readiness = certification_scenarios.seasonal_readiness(store)
    assert readiness["ceiling_applications"] == 0
    assert "reading" in readiness


def test_readiness_with_scheme_only(store: Store) -> None:
    make_active_scheme(store)
    readiness = certification_scenarios.seasonal_readiness(store)
    assert readiness["denominators"]["open_applications"] == 0  # type: ignore[index]
    assert readiness["certificates_valid_through_window"] == 0


def test_analysis_empty_store(store: Store) -> None:
    assert certification_analysis.scheme_profile(store) == []
    rates = certification_analysis.class_pass_rates(store)
    assert len(rates) == 3 and all(row["applications"] == 0 for row in rates)
    mix = certification_analysis.failure_reason_mix(store)
    assert mix and all(row["failures"] == 0 for row in mix)


def test_planning_empty_store(store: Store) -> None:
    assert certification_planning.inspection_walk_plan(store)["walk_list"] == []
    assert certification_planning.verification_queue_plan(store)["queue"] == []
    assert certification_planning.appeal_review_plan(store)["review_list"] == []


def test_export_empty_store(store: Store) -> None:
    summary = certification_export.export_summary(store)
    assert summary["schemes"] == 0
    assert summary["applications"] == 0
    assert certification_export.scheme_register(store) == []
    assert certification_export.appeal_register(store) == []


def test_history_unknown_ids(store: Store) -> None:
    with pytest.raises(NotFoundError):
        certification_history.scheme_trace(store, 999)
    with pytest.raises(NotFoundError):
        certification_history.application_trace(store, 999)


def test_rejected_briefing_and_trace(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id, germination_percent=40.0)
    decision = make_decision(
        store,
        application_id,
        decision="reject",
        rationale="germination far below every class",
        certificate_number="",
    )
    briefing = certification_scenarios.certificate_briefing(store, decision.id)
    assert "no labels follow a rejection" in str(briefing["reading"])
    trace = certification_history.decision_trace(store, decision.id)
    assert trace["decision"]["decision"] == "reject"


def test_draft_application_waits(store: Store) -> None:
    scheme_id = make_active_scheme(store)
    application_id = make_application(store, scheme_id)
    row = certification.application_row(store, certification.get_application(store, application_id))
    assert row["status"] == "draft"
    assert row["decision_code"] is None
    assert row["labels_issued"] == 0
