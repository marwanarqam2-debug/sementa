"""Certification appeals, reports, depth, guidance, and CLI."""

import datetime

import pytest

from conftest import run, run_json
from sementa import certification, certification_depth, certification_reports
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_certification import (
    make_certified,
    make_inspection,
    make_lab_test,
    make_submitted_application,
    make_verified_evidence,
)


def test_appeal_upheld_unfreezes_labels(store: Store) -> None:
    _application_id, decision_id, _again = make_certified(store)
    appeal = certification.lodge_appeal(
        store,
        code="APL-1",
        decision_id=decision_id,
        appellant="Delta Seed Co",
        grounds="germination sample was not from this lot",
        lodged_date="2026-05-25",
    )
    assert certification.get_decision(store, decision_id).status == "appealed"
    with pytest.raises(RuleRefusedError, match="labels issue only"):
        certification.issue_labels(
            store,
            code="LBL-1",
            decision_id=decision_id,
            issued_by="ada",
            serial_start=1,
            issued_count=10,
        )
    with pytest.raises(RuleRefusedError, match="fresh person"):
        certification.review_appeal(store, appeal.id, reviewer="ada")
    certification.review_appeal(store, appeal.id, reviewer="cyd")
    resolved = certification.resolve_appeal(
        store,
        appeal.id,
        outcome="upheld",
        resolution="sample chain verified; figures stand",
        resolved_date="2026-06-01",
    )
    assert resolved.status == "upheld"
    assert certification.get_decision(store, decision_id).status == "issued"
    batch = certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=decision_id,
        issued_by="ada",
        serial_start=1,
        issued_count=10,
        package_size_kg=25.0,
    )
    assert batch.remaining_count == 10


def test_appeal_overturned_voids_labels_and_reopens(store: Store) -> None:
    application_id, decision_id, _again = make_certified(store)
    batch = certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=decision_id,
        issued_by="ada",
        serial_start=1,
        issued_count=40,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    certification.use_labels(store, batch.id, count=10)
    appeal = certification.lodge_appeal(
        store,
        code="APL-1",
        decision_id=decision_id,
        appellant="Rival Growers",
        grounds="isolation measured to the wrong field",
        lodged_date="2026-05-25",
    )
    certification.review_appeal(store, appeal.id, reviewer="cyd")
    certification.resolve_appeal(
        store,
        appeal.id,
        outcome="overturned",
        resolution="isolation was 60 m, below the basic minimum",
        resolved_date="2026-06-01",
    )
    decision = certification.get_decision(store, decision_id)
    assert decision.status == "superseded" and decision.status_reason
    labels = certification.get_label_batch(store, batch.id)
    assert labels.voided_count == 30 and labels.used_count == 10
    assert labels.remaining_count == 0
    assert certification.get_application(store, application_id).status == "in_progress"
    assert certification.standing_decision(store, application_id) is None


def test_appeal_window_and_withdraw(store: Store) -> None:
    _application_id, decision_id, _again = make_certified(store)
    with pytest.raises(RuleRefusedError, match="window"):
        certification.lodge_appeal(
            store,
            code="APL-X",
            decision_id=decision_id,
            appellant="Delta Seed Co",
            grounds="too late",
            lodged_date="2026-07-01",
            today=datetime.date(2026, 7, 1),
        )
    appeal = certification.lodge_appeal(
        store,
        code="APL-1",
        decision_id=decision_id,
        appellant="Delta Seed Co",
        grounds="certificate number misprinted",
        lodged_date="2026-05-25",
    )
    withdrawn = certification.withdraw_appeal(store, appeal.id, reason="reprint agreed instead")
    assert withdrawn.status == "withdrawn"
    assert certification.get_decision(store, decision_id).status == "issued"


def test_census_grid_shape_stable(store: Store) -> None:
    census = certification_reports.certification_census(store)
    rows = census["requested_classes"]
    assert isinstance(rows, list) and len(rows) == 3
    assert all(row["total"] == 0 for row in rows if isinstance(row, dict))
    _scheme_id, _application_id = make_submitted_application(store)
    census = certification_reports.certification_census(store)
    by_status = census["applications_by_status"]
    assert isinstance(by_status, dict) and by_status["submitted"] == 1


def test_queues_name_the_stuck_work(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    assert len(certification_reports.awaiting_inspection(store)) == 1
    assert len(certification_reports.awaiting_lab_test(store)) == 1
    assert certification_reports.awaiting_decision(store) == []
    make_inspection(store, application_id)
    unverified = certification_reports.unverified_evidence(store)
    assert len(unverified) == 1 and unverified[0]["kind"] == "field_inspection"
    certification.verify_inspection(store, 1, verified_by="pat")
    make_lab_test(store, application_id, germination_percent=50.0)
    certification.verify_lab_test(store, 1, verified_by="pat")
    assert len(certification_reports.awaiting_decision(store)) == 1
    failed = certification_reports.failed_lab_tests(store)
    assert len(failed) == 1 and "germination" in str(failed[0]["failure_reasons"])
    overdue = certification_reports.overdue_decisions(store, today=datetime.date(2026, 6, 20))
    assert len(overdue) == 1


def test_outcomes_labels_fees_and_summaries(store: Store) -> None:
    application_id, decision_id, _again = make_certified(store)
    certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=decision_id,
        issued_by="ada",
        serial_start=1,
        issued_count=20,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    outcomes = certification_reports.decision_outcomes(store)
    certify_row = next(row for row in outcomes if row["decision"] == "certify")
    assert certify_row["total"] == 1 and certify_row["basic"] == 1
    labels = certification_reports.label_summary(store)
    assert labels["issued"] == 20 and labels["fee_cents"] == 700
    fees = certification_reports.fee_summary(store)
    assert fees["application_fee_cents"] == 25000
    assert fees["inspection_fee_cents"] == 12000
    assert fees["lab_fee_cents"] == 9000
    summary = certification_reports.application_summary(store, application_id)
    assert summary["decision"] == "certify"
    assert summary["labels_remaining"] == 20
    scheme_id = certification.get_application(store, application_id).scheme_id
    scheme_summary = certification_reports.scheme_summary(store, scheme_id)
    assert scheme_summary["applications"] == 1
    expiring = certification_reports.expiring_certificates(store, today=datetime.date(2027, 5, 1))
    assert len(expiring) == 1 and expiring[0]["labels_remaining"] == 20


def test_dashboard_attention_and_healthy(store: Store) -> None:
    dashboard = certification_reports.certification_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id, germination_percent=50.0)
    dashboard = certification_reports.certification_dashboard(
        store, today=datetime.date(2026, 6, 20)
    )
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list) and len(attention) >= 2


def test_briefings_and_quality(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    briefing = certification_depth.briefing(store)
    assert "await" in str(briefing["reading"])
    application_briefing = certification_depth.application_briefing(store, application_id)
    assert "no verified evidence" in str(application_briefing["reading"])
    quality = certification_depth.application_quality(store, application_id)
    assert float(str(quality["score"])) < 60.0
    portfolio = certification_depth.portfolio_quality(store)
    assert len(portfolio) == 1
    make_verified_evidence(store, application_id)
    quality = certification_depth.application_quality(store, application_id)
    assert float(str(quality["score"])) >= 90.0
    application_briefing = certification_depth.application_briefing(store, application_id)
    assert "awaits only its decision" in str(application_briefing["reading"])


def test_previews_share_gates(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    preview = certification_depth.decision_preview(store, application_id)
    assert preview["ready"] is False and preview["blockers"]
    make_verified_evidence(
        store, application_id, isolation_distance_m=80.0, germination_percent=82.0
    )
    preview = certification_depth.decision_preview(
        store, application_id, decision="downgrade", awarded_class="certified"
    )
    assert preview["ready"] is True
    decision = certification.record_decision(
        store,
        code="DEC-1",
        application_id=application_id,
        decision="downgrade",
        awarded_class="certified",
        decided_by="ada",
        checked_by="ben",
        rationale="passes certified",
        certificate_number="CERT-9",
        decision_date="2026-05-20",
    )
    label_preview = certification_depth.label_preview(
        store, decision.id, issued_count=300, package_size_kg=25.0
    )
    assert label_preview["ready"] is False
    appeal_preview = certification_depth.appeal_preview(store, decision.id)
    assert appeal_preview["ready"] is True
    scheme_id = certification.get_application(store, application_id).scheme_id
    standards = certification_depth.standards_preview(
        store,
        scheme_id=scheme_id,
        seed_class="certified",
        isolation_distance_m=80.0,
        off_types_per_10000=5.0,
        weeds_per_m2=0.5,
        disease_percent=0.2,
        purity_percent=99.2,
        germination_percent=82.0,
        moisture_percent=12.0,
        other_seed_percent=0.05,
        weed_seeds_per_kg=2,
    )
    assert standards["verdict"] == "pass" and standards["ready"] is True


def test_guidance_counts_and_accessors(store: Store) -> None:
    for phase in (
        "scheme_standards",
        "applications",
        "field_inspection",
        "laboratory_testing",
        "decisions_labels",
        "appeals_records",
    ):
        payload = certification_depth.checklist(store, phase)
        assert payload["step_count"] == 40
    with pytest.raises(ValidationError, match="phase must be one of"):
        certification_depth.checklist(store, "harvest_party")
    glossary = certification_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 120
    faq = certification_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 48
    notes = certification_depth.method_notes(store)
    note_rows = notes["notes"]
    assert isinstance(note_rows, list) and len(note_rows) == 80


def test_cli_certification_end_to_end(tmp_path: object, capsys: pytest.CaptureFixture[str]) -> None:
    db = str(tmp_path) + "/collection.db"  # type: ignore[operator]
    assert run(db, "certification", "dashboard") == 0
    code, payload = run_json(
        db,
        capsys,
        "certification",
        "scheme-add",
        "--code",
        "SCH-1",
        "--name",
        "National cereals scheme",
        "--authority",
        "Seed Authority",
        "--crop-group",
        "cereals",
        "--application-fee-cents",
        "25000",
        "--label-fee-cents",
        "35",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "draft"
    assert run(db, "certification", "scheme-activate", "1") == 0
    code, payload = run_json(
        db,
        capsys,
        "certification",
        "application-add",
        "--code",
        "APP-1",
        "--scheme-id",
        "1",
        "--crop-name",
        "wheat",
        "--variety-name",
        "Sakha 95",
        "--applicant",
        "Delta Seed Co",
        "--requested-class",
        "basic",
        "--parent-class",
        "pre_basic",
        "--declared-quantity-kg",
        "5000",
        "--field-location",
        "Block A",
        "--notes",
        "parent PB-77",
    )
    assert code == 0 and isinstance(payload, dict)
    assert (
        run(db, "certification", "application-submit", "1", "--submitted-date", "2026-05-10") == 0
    )
    # Flagged queue: awaiting inspection exits 1 while work is stuck.
    assert run(db, "certification", "awaiting-inspection") == 1
    assert (
        run(
            db,
            "certification",
            "inspection-record",
            "--code",
            "INS-1",
            "--application-id",
            "1",
            "--inspector",
            "sam",
            "--isolation-distance-m",
            "120",
            "--plants-examined",
            "10000",
            "--off-type-count",
            "5",
            "--weeds-per-m2",
            "0.5",
            "--disease-percent",
            "0.2",
            "--inspection-date",
            "2026-04-10",
        )
        == 0
    )
    assert run(db, "certification", "unverified-evidence") == 1
    assert run(db, "certification", "inspection-verify", "1", "--verified-by", "pat") == 0
    assert (
        run(
            db,
            "certification",
            "lab-test-record",
            "--code",
            "LAB-1",
            "--application-id",
            "1",
            "--sample-code",
            "SMP-1",
            "--analyst",
            "lee",
            "--purity-percent",
            "99.2",
            "--germination-percent",
            "88",
            "--moisture-percent",
            "12",
            "--test-date",
            "2026-05-10",
        )
        == 0
    )
    assert run(db, "certification", "lab-test-verify", "1", "--verified-by", "pat") == 0
    code, payload = run_json(
        db,
        capsys,
        "certification",
        "preview-decision",
        "1",
        "--decision",
        "certify",
    )
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    assert (
        run(
            db,
            "certification",
            "decision-record",
            "--code",
            "DEC-1",
            "--application-id",
            "1",
            "--decision",
            "certify",
            "--decided-by",
            "ada",
            "--checked-by",
            "ben",
            "--rationale",
            "evidence passes basic",
            "--certificate-number",
            "CERT-2026-001",
            "--decision-date",
            "2026-05-20",
        )
        == 0
    )
    code, payload = run_json(
        db,
        capsys,
        "certification",
        "labels-issue",
        "--code",
        "LBL-1",
        "--decision-id",
        "1",
        "--issued-by",
        "ada",
        "--serial-start",
        "1001",
        "--issued-count",
        "100",
        "--package-size-kg",
        "25",
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["remaining_count"] == 100 and payload["fee_cents"] == 3500
    assert run(db, "certification", "dashboard") == 0
    code, payload = run_json(db, capsys, "certification", "glossary")
    assert code == 0 and isinstance(payload, dict)
    terms = payload["terms"]
    assert isinstance(terms, list) and len(terms) == 120
