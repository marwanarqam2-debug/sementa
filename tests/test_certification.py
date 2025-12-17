"""Certification schemes, applications, evidence, decisions, labels."""

import datetime

import pytest

from conftest import maker
from sementa import certification
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_scheme = maker(
    certification.create_scheme,
    code="SCH-1",
    name="National cereals scheme",
    authority="Seed Authority",
    crop_group="cereals",
    application_fee_cents=25000,
    inspection_fee_cents=12000,
    lab_fee_cents=9000,
    label_fee_cents=35,
    notes="published table 2022",
)

make_application = maker(
    certification.create_application,
    "scheme_id",
    code="APP-1",
    crop_name="wheat",
    variety_name="Sakha 95",
    applicant="Delta Seed Co",
    crop_group="cereals",
    requested_class="basic",
    parent_class="pre_basic",
    field_location="Block A north",
    area_hectares=12.5,
    declared_quantity_kg=5000.0,
    sowing_date="2025-11-15",
    notes="parent certificate PB-77",
)

make_inspection = maker(
    certification.record_inspection,
    "application_id",
    code="INS-1",
    inspector="sam",
    isolation_distance_m=120.0,
    plants_examined=10000,
    off_type_count=5,
    weeds_per_m2=0.5,
    disease_percent=0.2,
    inspection_kind="flowering",
    inspection_date="2026-04-10",
)

make_lab_test = maker(
    certification.record_lab_test,
    "application_id",
    code="LAB-1",
    sample_code="SMP-1",
    lab_name="Central seed lab",
    analyst="lee",
    purity_percent=99.2,
    germination_percent=88.0,
    moisture_percent=12.0,
    other_seed_percent=0.05,
    inert_percent=0.5,
    weed_seeds_per_kg=2,
    test_date="2026-05-10",
)

make_decision = maker(
    certification.record_decision,
    "application_id",
    code="DEC-1",
    decision="certify",
    decided_by="ada",
    checked_by="ben",
    rationale="field and laboratory evidence pass the basic standard",
    certificate_number="CERT-2026-001",
    decision_date="2026-05-20",
)

make_labels = maker(
    certification.issue_labels,
    "decision_id",
    code="LBL-1",
    issued_by="ada",
    serial_start=1,
    issued_count=10,
    package_size_kg=25.0,
    issued_date="2026-05-21",
)


def make_active_scheme(store: Store, **overrides: object) -> int:
    scheme_id = make_scheme(store, **overrides)
    certification.activate_scheme(store, scheme_id)
    return scheme_id


def make_submitted_application(store: Store, **overrides: object) -> tuple[int, int]:
    scheme_id = make_active_scheme(store)
    application_id = make_application(store, scheme_id, **overrides)
    certification.submit_application(store, application_id, submitted_date="2026-05-10")
    return scheme_id, application_id


def make_verified_evidence(
    store: Store, application_id: int, **overrides: object
) -> tuple[int, int]:
    inspection_overrides = {
        key: overrides.pop(key)
        for key in list(overrides)
        if key in ("isolation_distance_m", "off_type_count", "weeds_per_m2", "disease_percent")
    }
    inspection_id = make_inspection(store, application_id, **inspection_overrides)
    certification.verify_inspection(
        store, inspection_id, verified_by="pat", verified_date="2026-04-12"
    )
    lab_test_id = make_lab_test(store, application_id, **overrides)
    certification.verify_lab_test(store, lab_test_id, verified_by="pat", verified_date="2026-05-12")
    return inspection_id, lab_test_id


def make_certified(store: Store, **overrides: object) -> tuple[int, int, int]:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id, **overrides)
    decision = make_decision(store, application_id)
    return application_id, decision.id, decision.id


def test_scheme_lifecycle_and_standards(store: Store) -> None:
    scheme_id = make_scheme(store)
    scheme = certification.get_scheme_by_code(store, "SCH-1")
    assert scheme.id == scheme_id and scheme.status == "draft" and not scheme.accepting
    standards = certification.scheme_standards(store, scheme_id)
    assert {row.seed_class for row in standards} == {"pre_basic", "basic", "certified"}
    basic = certification.standard_for(store, scheme_id, "basic")
    assert basic.min_isolation_m == 100.0 and basic.label_colour == "white"
    updated = certification.update_standard(store, basic.id, min_isolation_m=120.0)
    assert updated.min_isolation_m == 120.0
    assert certification.activate_scheme(store, scheme_id).accepting
    with pytest.raises(RuleRefusedError, match="only in draft"):
        certification.update_standard(store, basic.id, min_isolation_m=90.0)
    suspended = certification.suspend_scheme(store, scheme_id, reason="audit of inspectors")
    assert suspended.status_reason == "audit of inspectors"
    assert certification.reinstate_scheme(store, scheme_id).status == "active"
    with pytest.raises(ConflictError, match="already exists"):
        make_scheme(store)
    with pytest.raises(NotFoundError):
        certification.get_scheme(store, 9999)


def test_scheme_retire_blocked_by_open_application(store: Store) -> None:
    scheme_id, _application_id = make_submitted_application(store)
    with pytest.raises(RuleRefusedError, match="open"):
        certification.retire_scheme(store, scheme_id, reason="superseded scheme")
    certification.withdraw_application(store, _application_id, reason="crop sold as grain")
    retired = certification.retire_scheme(store, scheme_id, reason="superseded scheme")
    assert retired.status == "retired"


def test_application_gates_and_clock(store: Store) -> None:
    scheme_id = make_scheme(store)
    with pytest.raises(RuleRefusedError, match="active scheme"):
        make_application(store, scheme_id)
    certification.activate_scheme(store, scheme_id)
    with pytest.raises(RuleRefusedError, match="cannot produce"):
        make_application(
            store, scheme_id, code="APP-X", requested_class="pre_basic", parent_class="basic"
        )
    application_id = make_application(store, scheme_id)
    application = certification.get_application(store, application_id)
    assert application.fee_cents == 25000 and application.open
    submitted = certification.submit_application(store, application_id, submitted_date="2026-05-10")
    assert submitted.decision_due_date == datetime.date(2026, 6, 9)
    assert submitted.status == "submitted"
    with pytest.raises(RuleRefusedError, match="not past"):
        certification.expire_application(store, application_id, reason="season over")
    expired = certification.expire_application(
        store, application_id, reason="season over", today=datetime.date(2026, 6, 10)
    )
    assert expired.status == "expired" and expired.status_reason == "season over"


def test_application_withdraw_and_validation(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    withdrawn = certification.withdraw_application(store, application_id, reason="field flooded")
    assert withdrawn.status == "withdrawn" and not withdrawn.open
    with pytest.raises(RuleRefusedError, match="submitted or in-progress"):
        make_inspection(store, application_id)
    scheme_id = make_active_scheme(store, code="SCH-2")
    with pytest.raises(ValidationError, match="requested_class"):
        make_application(store, scheme_id, code="APP-2", requested_class="royal")


def test_inspection_verdict_snapshot_and_verification(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    inspection_id = make_inspection(
        store, application_id, isolation_distance_m=80.0, off_type_count=30
    )
    inspection = certification.get_inspection(store, inspection_id)
    assert inspection.verdict == "fail" and not inspection.passed
    assert inspection.off_types_per_10000 == 30.0
    assert "isolation" in inspection.failure_reasons
    assert "off-types" in inspection.failure_reasons
    assert inspection.min_isolation_m == 100.0
    application = certification.get_application(store, application_id)
    assert application.status == "in_progress"
    with pytest.raises(RuleRefusedError, match="second person"):
        certification.verify_inspection(store, inspection_id, verified_by="sam")
    verified = certification.verify_inspection(
        store, inspection_id, verified_by="pat", verified_date="2026-04-12"
    )
    assert verified.status == "verified"
    superseded = certification.supersede_inspection(
        store, inspection_id, reason="wrong field walked"
    )
    assert superseded.status == "superseded"
    assert certification.latest_verified_inspection(store, application_id) is None


def test_inspection_endpoint_passes(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    inspection_id = make_inspection(
        store,
        application_id,
        isolation_distance_m=100.0,
        off_type_count=10,
        weeds_per_m2=1.0,
        disease_percent=0.5,
    )
    assert certification.get_inspection(store, inspection_id).verdict == "pass"
    with pytest.raises(ValidationError, match="exceeds plants_examined"):
        make_inspection(store, application_id, code="INS-2", off_type_count=10001)


def test_lab_test_verdict_and_closure(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    lab_test_id = make_lab_test(store, application_id, germination_percent=82.0)
    lab_test = certification.get_lab_test(store, lab_test_id)
    assert lab_test.verdict == "fail"
    assert "germination" in lab_test.failure_reasons
    assert lab_test.min_germination_percent == 85.0
    with pytest.raises(RuleRefusedError, match="second person"):
        certification.verify_lab_test(store, lab_test_id, verified_by="lee")
    with pytest.raises(ValidationError, match="does not close"):
        make_lab_test(store, application_id, code="LAB-2", purity_percent=99.9, inert_percent=2.0)
    certification.verify_lab_test(store, lab_test_id, verified_by="pat")
    assert certification.latest_verified_lab_test(store, application_id) is not None
    certification.supersede_lab_test(store, lab_test_id, reason="sample mislabelled")
    assert certification.latest_verified_lab_test(store, application_id) is None


def test_certify_decision_and_second_person(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id)
    with pytest.raises(RuleRefusedError, match="second person"):
        certification.record_decision(
            store,
            code="DEC-X",
            application_id=application_id,
            decision="certify",
            decided_by="ada",
            checked_by="ada",
            rationale="passes",
            certificate_number="CERT-X",
        )
    decision = certification.record_decision(
        store,
        code="DEC-1",
        application_id=application_id,
        decision="certify",
        decided_by="ada",
        checked_by="ben",
        rationale="evidence passes basic",
        certificate_number="CERT-2026-001",
        decision_date="2026-05-20",
    )
    assert decision.awarded_class == "basic" and decision.favourable
    assert decision.expiry_date == datetime.date(2027, 5, 20)
    assert certification.get_application(store, application_id).status == "decided"
    assert certification.standing_decision(store, application_id) is not None


def test_decision_blockers_without_evidence(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    blockers = certification.decision_blockers(store, application_id, decision="certify")
    assert any("inspection" in item for item in blockers)
    assert any("laboratory" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="no verified"):
        certification.record_decision(
            store,
            code="DEC-1",
            application_id=application_id,
            decision="certify",
            decided_by="ada",
            checked_by="ben",
            rationale="looks fine",
            certificate_number="CERT-1",
        )
    reject_blockers = certification.decision_blockers(store, application_id, decision="reject")
    assert any("unevidenced" in item for item in reject_blockers)


def test_downgrade_honest_both_ways(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(
        store, application_id, isolation_distance_m=80.0, germination_percent=82.0
    )
    with pytest.raises(RuleRefusedError, match="standard missed"):
        certification.record_decision(
            store,
            code="DEC-X",
            application_id=application_id,
            decision="certify",
            decided_by="ada",
            checked_by="ben",
            rationale="close enough",
            certificate_number="CERT-X",
        )
    decision = certification.record_decision(
        store,
        code="DEC-1",
        application_id=application_id,
        decision="downgrade",
        awarded_class="certified",
        decided_by="ada",
        checked_by="ben",
        rationale="fails basic isolation and germination, passes certified",
        certificate_number="CERT-2026-002",
        decision_date="2026-05-20",
    )
    assert decision.awarded_class == "certified"


def test_downgrade_refused_when_evidence_passes_requested(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id)
    blockers = certification.decision_blockers(
        store, application_id, decision="downgrade", awarded_class="certified"
    )
    assert any("certify it instead" in item for item in blockers)
    promotion = certification.decision_blockers(
        store, application_id, decision="downgrade", awarded_class="pre_basic"
    )
    assert any("not below" in item for item in promotion)


def test_reject_decision(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_verified_evidence(store, application_id, germination_percent=50.0)
    decision = certification.record_decision(
        store,
        code="DEC-1",
        application_id=application_id,
        decision="reject",
        decided_by="ada",
        checked_by="ben",
        rationale="germination 50% fails every class",
        decision_date="2026-05-20",
    )
    assert decision.awarded_class is None and not decision.favourable
    assert decision.certificate_number == "" and decision.expiry_date is None
    with pytest.raises(RuleRefusedError, match="no labels follow"):
        certification.issue_labels(
            store,
            code="LBL-1",
            decision_id=decision.id,
            issued_by="ada",
            serial_start=1,
            issued_count=10,
        )


def test_labels_issue_void_use_counts(store: Store) -> None:
    application_id, decision_id, _again = make_certified(store)
    batch = certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=decision_id,
        issued_by="ada",
        serial_start=1001,
        issued_count=100,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    assert batch.serial_end == 1100 and batch.label_colour == "white"
    assert batch.fee_cents == 3500 and batch.remaining_count == 100
    assert batch.labelled_kg == 2500.0
    voided = certification.void_labels(store, batch.id, count=10, reason="print spoiled")
    assert voided.status == "partially_voided" and voided.remaining_count == 90
    voided_again = certification.void_labels(store, batch.id, count=5, reason="torn")
    assert voided_again.voided_count == 15 and voided_again.status == "partially_voided"
    used = certification.use_labels(store, batch.id, count=85)
    assert used.status == "exhausted" and used.remaining_count == 0
    counts = certification.label_counts(store, application_id)
    assert counts == {"issued": 100, "voided": 15, "used": 85, "remaining": 0}
    with pytest.raises(RuleRefusedError, match="cannot void"):
        certification.void_labels(store, batch.id, count=1, reason="too late")


def test_labels_cannot_outrun_seed_or_expiry(store: Store) -> None:
    _application_id, decision_id, _again = make_certified(store)
    with pytest.raises(RuleRefusedError, match="outrun the seed"):
        certification.issue_labels(
            store,
            code="LBL-X",
            decision_id=decision_id,
            issued_by="ada",
            serial_start=1,
            issued_count=201,
            package_size_kg=25.0,
        )
    with pytest.raises(RuleRefusedError, match="expired"):
        certification.issue_labels(
            store,
            code="LBL-Y",
            decision_id=decision_id,
            issued_by="ada",
            serial_start=1,
            issued_count=1,
            issued_date="2027-06-01",
            today=datetime.date(2027, 6, 1),
        )
