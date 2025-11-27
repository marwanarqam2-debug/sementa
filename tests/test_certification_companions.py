"""Certification companions: analysis, planning, export, history, scenarios."""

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
    make_inspection,
    make_lab_test,
    make_submitted_application,
)


def _application(
    store: Store, scheme_id: int, code: str, submitted: str = "2026-05-10", **overrides: object
) -> int:
    application_id = make_application(store, scheme_id, code=code, **overrides)
    certification.submit_application(store, application_id, submitted_date=submitted)
    return application_id


def _evidence(
    store: Store,
    application_id: int,
    suffix: str,
    *,
    verify: bool = True,
    isolation_distance_m: float = 120.0,
    germination_percent: float = 88.0,
) -> tuple[int, int]:
    inspection_id = make_inspection(
        store,
        application_id,
        code=f"INS-{suffix}",
        isolation_distance_m=isolation_distance_m,
    )
    lab_test_id = make_lab_test(
        store,
        application_id,
        code=f"LAB-{suffix}",
        germination_percent=germination_percent,
    )
    if verify:
        certification.verify_inspection(
            store, inspection_id, verified_by="pat", verified_date="2026-04-12"
        )
        certification.verify_lab_test(
            store, lab_test_id, verified_by="pat", verified_date="2026-05-12"
        )
    return inspection_id, lab_test_id


def _decision(
    store: Store, application_id: int, code: str, decision: str, **overrides: object
) -> int:
    fields: dict[str, object] = {
        "code": code,
        "application_id": application_id,
        "decision": decision,
        "decided_by": "ada",
        "checked_by": "ben",
        "rationale": f"{decision} on the verified evidence",
        "decision_date": "2026-05-20",
    }
    if decision != "reject":
        fields["certificate_number"] = f"CERT-{code}"
    fields.update(overrides)
    return certification.record_decision(store, **fields).id  # type: ignore[arg-type]


def _portfolio(store: Store) -> dict[str, int]:
    """Seven applications: certified, downgraded+appealed, rejected, open x4."""
    scheme_id = make_active_scheme(store)
    ids: dict[str, int] = {"scheme": scheme_id}
    app1 = _application(store, scheme_id, "APP-1")
    _evidence(store, app1, "1")
    dec1 = _decision(store, app1, "DEC-1", "certify")
    batch1 = certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=dec1,
        issued_by="ada",
        serial_start=1001,
        issued_count=100,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    certification.void_labels(store, batch1.id, count=10, reason="print spoiled")
    certification.use_labels(store, batch1.id, count=30)
    app2 = _application(store, scheme_id, "APP-2")
    ins2, lab2 = _evidence(store, app2, "2", isolation_distance_m=80.0, germination_percent=82.0)
    dec2 = _decision(store, app2, "DEC-2", "downgrade", awarded_class="certified")
    batch2 = certification.issue_labels(
        store,
        code="LBL-2",
        decision_id=dec2,
        issued_by="ada",
        serial_start=2001,
        issued_count=40,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    appeal2 = certification.lodge_appeal(
        store,
        code="APL-2",
        decision_id=dec2,
        appellant="Delta Seed Co",
        grounds="isolation measured from the wrong boundary",
        lodged_date="2026-05-25",
    )
    app3 = _application(store, scheme_id, "APP-3")
    _evidence(store, app3, "3", germination_percent=50.0)
    dec3 = _decision(store, app3, "DEC-3", "reject")
    app4 = _application(store, scheme_id, "APP-4", submitted="2026-05-01")
    app5 = _application(
        store,
        scheme_id,
        "APP-5",
        submitted="2026-05-20",
        requested_class="certified",
        parent_class="basic",
    )
    ins5 = make_inspection(store, app5, code="INS-5")
    lab5 = make_lab_test(store, app5, code="LAB-5")
    certification.verify_lab_test(store, lab5, verified_by="pat", verified_date="2026-05-12")
    app6 = _application(store, scheme_id, "APP-6")
    _evidence(store, app6, "6")
    make_lab_test(store, app6, code="LAB-6B", sample_code="SMP-6B")
    app7 = _application(store, scheme_id, "APP-7")
    _evidence(store, app7, "7", isolation_distance_m=80.0, germination_percent=82.0)
    ids.update(
        app1=app1,
        dec1=dec1,
        batch1=batch1.id,
        app2=app2,
        ins2=ins2,
        lab2=lab2,
        dec2=dec2,
        batch2=batch2.id,
        appeal2=appeal2.id,
        app3=app3,
        dec3=dec3,
        app4=app4,
        app5=app5,
        ins5=ins5,
        app6=app6,
        app7=app7,
    )
    return ids


def test_empty_register_answers_zeros(store: Store) -> None:
    classes = certification_analysis.class_pass_rates(store)
    assert [row["requested_class"] for row in classes] == [
        "pre_basic",
        "basic",
        "certified",
    ]
    assert all(row["applications"] == 0 for row in classes)
    assert all(row["inspection_pass_percent"] is None for row in classes)
    mix = certification_analysis.failure_reason_mix(store)
    assert len(mix) == 9 and all(row["failures"] == 0 for row in mix)
    assert certification_analysis.inspector_profile(store) == []
    assert certification_analysis.downgrade_reasons(store) == []
    horizon = certification_analysis.evidence_age_horizon(store)
    assert sum(int(str(row["applications"])) for row in horizon) == 0
    walk = certification_planning.inspection_walk_plan(store)
    assert walk["fields_to_walk"] == 0 and "0 of 0" in str(walk["reading"])
    assert certification_planning.decision_docket_plan(store)["files_on_docket"] == 0
    assert certification_planning.appeal_review_plan(store)["open_appeals"] == 0
    summary = certification_export.export_summary(store)
    assert summary["applications"] == 0 and summary["schemes"] == 0
    header = certification_export.applications_csv(store).splitlines()[0]
    assert header.startswith("application_id,application_code,scheme_code")
    readiness = certification_scenarios.seasonal_readiness(store)
    assert readiness["ceiling_applications"] == 0
    assert readiness["window_start"] == "2026-07-01"
    assert readiness["window_end"] == "2026-07-31"


def test_analysis_class_crop_and_scheme(store: Store) -> None:
    _portfolio(store)
    classes = {
        row["requested_class"]: row for row in certification_analysis.class_pass_rates(store)
    }
    basic = classes["basic"]
    assert basic["applications"] == 6 and basic["open_applications"] == 3
    assert basic["verified_inspections"] == 5
    assert basic["inspection_pass_percent"] == 60.0
    assert basic["verified_lab_tests"] == 5 and basic["lab_pass_percent"] == 40.0
    assert basic["standing_decisions"] == 3
    assert (basic["certify"], basic["downgrade"], basic["reject"]) == (1, 1, 1)
    assert basic["favourable_percent_of_standing"] == 66.7
    assert classes["certified"]["applications"] == 1
    assert classes["certified"]["lab_pass_percent"] == 100.0
    assert classes["pre_basic"]["applications"] == 0
    crops = {row["crop_group"]: row for row in certification_analysis.crop_group_profile(store)}
    assert crops["cereals"]["applications"] == 7
    assert crops["cereals"]["decided"] == 3 and crops["cereals"]["open"] == 4
    assert crops["pulses"]["applications"] == 0
    schemes = certification_analysis.scheme_profile(store)
    assert len(schemes) == 1
    scheme = schemes[0]
    assert scheme["applications"] == 7 and scheme["open_applications"] == 4
    assert scheme["application_fees_snapshotted_cents"] == 175000
    assert scheme["labels_issued"] == 140 and scheme["label_fees_cents"] == 4900
    assert scheme["label_fee_cents_per_label"] == 35


def test_analysis_people_bench_and_failure_mix(store: Store) -> None:
    _portfolio(store)
    inspectors = certification_analysis.inspector_profile(store)
    assert len(inspectors) == 1
    sam = inspectors[0]
    assert sam["inspector"] == "sam" and sam["inspections"] == 6
    assert sam["verified"] == 5 and sam["recorded"] == 1
    assert sam["pass_percent_of_verified"] == 60.0
    assert sam["mean_plants_examined"] == 10000.0
    assert sam["mean_verification_lag_days"] == 2.0
    labs = certification_analysis.lab_profile(store)
    assert len(labs) == 1 and labs[0]["lab_name"] == "Central seed lab"
    assert labs[0]["lab_tests"] == 7 and labs[0]["verified"] == 6
    assert labs[0]["pass_percent_of_verified"] == 50.0
    assert labs[0]["mean_germination_percent_verified"] == 79.7
    analysts = certification_analysis.analyst_profile(store)
    assert analysts[0]["analyst"] == "lee" and analysts[0]["lab_tests"] == 7
    assert analysts[0]["mean_closure_percent"] == 99.75
    mix = {
        (row["evidence_kind"], row["criterion"]): row
        for row in certification_analysis.failure_reason_mix(store)
    }
    isolation = mix[("field_inspection", "isolation")]
    assert isolation["failures"] == 2 and isolation["verified_denominator"] == 5
    assert isolation["share_of_verified_percent"] == 40.0
    assert isolation["mean_missed_by"] == 20.0
    germination = mix[("lab_test", "germination")]
    assert germination["failures"] == 3 and germination["verified_denominator"] == 6
    assert germination["mean_missed_by"] == 13.67
    assert mix[("lab_test", "moisture")]["failures"] == 0


def test_analysis_turnaround_downgrade_labels_appeals_age(store: Store) -> None:
    _portfolio(store)
    turnaround = {row["decision"]: row for row in certification_analysis.decision_turnaround(store)}
    for kind in ("certify", "downgrade", "reject"):
        assert turnaround[kind]["mean_submitted_to_decision_days"] == 10.0
        assert turnaround[kind]["on_time_percent"] == 100.0
    downgrades = certification_analysis.downgrade_reasons(store)
    assert len(downgrades) == 1
    assert downgrades[0]["requested_class"] == "basic"
    assert downgrades[0]["awarded_class"] == "certified"
    assert downgrades[0]["criteria_missed_at_requested"] == {
        "isolation": 1,
        "germination": 1,
    }
    assert downgrades[0]["generations_dropped"] == 1
    labels = {
        (row["seed_class"], row["label_kind"]): row
        for row in certification_analysis.label_issuance_profile(store)
    }
    basic = labels[("basic", "official")]
    assert (basic["issued"], basic["voided"], basic["used"], basic["remaining"]) == (
        100,
        10,
        30,
        60,
    )
    assert basic["labelled_kg"] == 2250.0
    assert basic["declared_kg_behind_standing_favourable"] == 5000.0
    assert labels[("certified", "official")]["remaining"] == 40
    assert labels[("pre_basic", "supplier")]["batches"] == 0
    appeals = {
        row["challenged_decision"]: row for row in certification_analysis.appeal_outcomes(store)
    }
    downgrade_appeals = appeals["downgrade"]
    assert downgrade_appeals["appeals"] == 1 and downgrade_appeals["lodged"] == 1
    assert downgrade_appeals["overturned_percent_of_resolved"] is None
    assert downgrade_appeals["mean_lodged_after_decision_days"] == 5.0
    assert downgrade_appeals["labels_frozen_behind_open_appeals"] == 40
    assert downgrade_appeals["kg_frozen_behind_open_appeals"] == 1000.0
    horizon = {row["bucket"]: row for row in certification_analysis.evidence_age_horizon(store)}
    assert horizon["no_verified_evidence"]["applications"] == 2
    assert horizon["31_90_days"]["applications"] == 2
    assert horizon["31_90_days"]["evidenced_applications_denominator"] == 2


def test_planning_walk_lab_and_verification(store: Store) -> None:
    _portfolio(store)
    walk = certification_planning.inspection_walk_plan(store)
    rows = walk["walk_list"]
    assert isinstance(rows, list) and len(rows) == 2
    assert rows[0]["application_code"] == "APP-4"
    assert rows[0]["reason"] == "decision_overdue_without_inspection"
    assert rows[0]["days_to_decision_due"] == -1
    assert rows[1]["application_code"] == "APP-5"
    assert rows[1]["unverified_inspection_codes"] == ["INS-5"]
    assert "verify recorded" in str(rows[1]["next_step"])
    lab = certification_planning.lab_capacity_plan(store, tests_per_run=20)
    assert lab["candidate_count"] == 1 and lab["runs_needed"] == 1
    assert lab["spare_places_in_last_run"] == 19
    assert lab["lab_fees_cents_if_all_tested"] == 9000
    queue = certification_planning.verification_queue_plan(store)
    assert queue["queue_length"] == 2
    assert queue["completing_evidence_pairs"] == 2
    queue_rows = queue["queue"]
    assert isinstance(queue_rows, list)
    assert [row["code"] for row in queue_rows] == ["INS-5", "LAB-6B"]
    assert queue_rows[0]["must_not_verify"] == "sam"
    assert queue_rows[1]["must_not_verify"] == "lee"


def test_planning_lab_awaiting_verification_branch(store: Store) -> None:
    _scheme_id, application_id = make_submitted_application(store)
    make_lab_test(store, application_id)
    lab = certification_planning.lab_capacity_plan(store)
    assert lab["candidate_count"] == 0
    assert lab["awaiting_verification_instead"] == ["APP-1"]
    walk = certification_planning.inspection_walk_plan(store)
    assert walk["fields_to_walk"] == 1


def test_planning_docket_print_renewal_appeal(store: Store) -> None:
    _portfolio(store)
    docket = certification_planning.decision_docket_plan(store)
    rows = docket["docket"]
    assert isinstance(rows, list) and len(rows) == 2
    by_code = {row["application_code"]: row for row in rows}
    assert by_code["APP-6"]["honest_outcome"] == "certify"
    assert by_code["APP-6"]["awarded_class_if_taken"] == "basic"
    assert by_code["APP-7"]["honest_outcome"] == "downgrade"
    assert by_code["APP-7"]["awarded_class_if_taken"] == "certified"
    denominators = docket["denominators"]
    assert isinstance(denominators, dict)
    assert denominators["open_still_owing_evidence"] == 2
    print_plan = certification_planning.label_print_plan(store, package_size_kg=25.0)
    assert print_plan["certificates_printable"] == 1
    assert print_plan["whole_labels_possible"] == 110
    assert print_plan["label_fees_cents_if_all_printed"] == 3850
    frozen = print_plan["frozen_under_appeal"]
    assert isinstance(frozen, list) and len(frozen) == 1
    assert frozen[0]["decision_code"] == "DEC-2"
    renewal = certification_planning.certificate_renewal_plan(store, horizon_days=400)
    assert renewal["certificates_lapsing"] == 2
    assert renewal["already_expired"] == 0
    assert renewal["labels_stranded_at_expiry"] == 100
    assert renewal["unlabelled_declared_kg_at_risk"] == 6750.0
    appeal_plan = certification_planning.appeal_review_plan(store)
    assert appeal_plan["open_appeals"] == 1 and appeal_plan["unassigned"] == 1
    assert appeal_plan["labels_frozen_total"] == 40
    review_rows = appeal_plan["review_list"]
    assert isinstance(review_rows, list)
    assert review_rows[0]["must_not_review"] == ["ada", "ben"]
    assert review_rows[0]["age_days"] == 7


def test_export_registers_columns_and_summary(store: Store) -> None:
    _portfolio(store)
    registers = [
        (certification_export.scheme_register, certification_export.schemes_csv),
        (certification_export.standard_register, certification_export.standards_csv),
        (certification_export.application_register, certification_export.applications_csv),
        (certification_export.inspection_register, certification_export.inspections_csv),
        (certification_export.lab_test_register, certification_export.lab_tests_csv),
        (certification_export.decision_register, certification_export.decisions_csv),
        (certification_export.label_register, certification_export.labels_csv),
        (certification_export.appeal_register, certification_export.appeals_csv),
    ]
    for register, render in registers:
        rows = register(store)
        assert rows, register.__name__
        header = render(store).splitlines()[0].split(",")
        assert header == list(rows[0].keys()), register.__name__
        assert all(list(row.keys()) == header for row in rows)
    applications = {
        row["application_code"]: row for row in certification_export.application_register(store)
    }
    assert applications["APP-1"]["standing_decision"] == "certify"
    assert applications["APP-1"]["labels_remaining"] == 60
    assert applications["APP-4"]["latest_verified_inspection_code"] == ""
    assert applications["APP-4"]["seed_lot_id"] == ""
    decisions = {row["decision_code"]: row for row in certification_export.decision_register(store)}
    assert decisions["DEC-1"]["validity_days"] == 365
    assert decisions["DEC-3"]["validity_days"] == ""
    assert decisions["DEC-2"]["open_appeal_codes"] == "APL-2"
    labels = {row["label_batch_code"]: row for row in certification_export.label_register(store)}
    assert labels["LBL-1"]["serial_end"] == 1100
    assert labels["LBL-1"]["remaining_kg"] == 1500.0
    summary = certification_export.export_summary(store)
    assert summary["schemes"] == 1 and summary["standards"] == 3
    assert summary["applications"] == 7 and summary["inspections"] == 6
    assert summary["lab_tests"] == 7 and summary["decisions"] == 3
    assert summary["labels_issued_total"] == 140
    assert summary["labels_remaining_total"] == 100
    assert summary["appeals"] == 1


def test_history_scheme_and_application(store: Store) -> None:
    ids = _portfolio(store)
    scheme = certification_history.scheme_trace(store, ids["scheme"])
    standards = scheme["standards"]
    assert isinstance(standards, list) and len(standards) == 3
    assert scheme["certified"] == 1 and scheme["downgraded"] == 1
    assert scheme["rejected"] == 1 and scheme["labels_remaining"] == 100
    assert scheme["application_fees_cents"] == 175000
    application = certification_history.application_trace(store, ids["app1"])
    timeline = application["timeline"]
    assert isinstance(timeline, list) and len(timeline) == 8
    assert timeline[0]["event"] == "crop_sown"
    assert timeline[-1]["event"] == "labels_issued"
    assert "60 label(s) remaining" in str(application["reading"])
    appealed = certification_history.application_trace(store, ids["app2"])
    assert "frozen under open appeal APL-2" in str(appealed["reading"])
    open_file = certification_history.application_trace(store, ids["app4"])
    assert "owing verified field inspection and verified lab test" in str(open_file["reading"])


def test_history_evidence_decision_label_appeal(store: Store) -> None:
    ids = _portfolio(store)
    inspection = certification_history.inspection_trace(store, ids["ins2"])
    assert inspection["is_latest_verified"] is True
    assert "fail" in str(inspection["reading"])
    lab_test = certification_history.lab_test_trace(store, ids["lab2"])
    assert lab_test["is_latest_verified"] is True
    assert "germination 82%" in str(lab_test["reading"])
    decision = certification_history.decision_trace(store, ids["dec2"])
    requested = decision["current_evidence_failures_at_requested"]
    assert isinstance(requested, list) and len(requested) == 2
    assert decision["current_evidence_failures_at_awarded"] == []
    assert decision["appeal_deadline"] == "2026-06-19"
    batch = certification_history.label_batch_trace(store, ids["batch1"])
    assert "white serials 1001-1100" in str(batch["reading"])
    assert batch["labelled_kg_all_batches"] == 2250.0
    appeal = certification_history.appeal_trace(store, ids["appeal2"])
    assert appeal["lodged_after_decision_days"] == 5
    assert appeal["lodged_inside_window"] is True
    assert appeal["frozen_days"] == 7
    assert "and counting" in str(appeal["reading"])
    with pytest.raises(NotFoundError):
        certification_history.decision_trace(store, 9999)


def test_scenarios_ten_distinct_judgements(store: Store) -> None:
    result = certification_scenarios.worked_scenarios(store)
    scenarios = result["scenarios"]
    assert isinstance(scenarios, list) and len(scenarios) == 10
    assert result["scenario_count"] == 10
    titles = [str(row["title"]) for row in scenarios]
    assert len(set(titles)) == 10
    verdicts = {str(row["title"]): row["verdict"] for row in scenarios}
    assert verdicts["Standard endpoints pass"] == "allowed"
    assert verdicts["Downgrade must fail above and pass below"] == "recorded"
    assert verdicts["No downgrade by habit"] == "refused"
    assert verdicts["Labels cannot outrun the seed"] == "refused"
    previews = {row["preview"] for row in scenarios}
    assert previews <= {
        "preview-standards",
        "preview-decision",
        "preview-labels",
        "preview-appeal",
        "unverified-evidence",
        None,
    }


def test_seasonal_readiness_and_certificate_briefing(store: Store) -> None:
    ids = _portfolio(store)
    readiness = certification_scenarios.seasonal_readiness(store)
    ceilings = readiness["ceilings"]
    assert isinstance(ceilings, dict)
    assert ceilings["decidable_through_window"] == 2
    assert ceilings["applications_owing_evidence"] == 2
    assert ceilings["decision_throughput_proxy"] == 3
    assert readiness["pipeline_applications"] == 2
    assert readiness["ceiling_applications"] == 4
    assert readiness["certificates_valid_through_window"] == 2
    assert readiness["decidable_application_codes"] == ["APP-6", "APP-7"]
    briefing = certification_scenarios.certificate_briefing(store, ids["dec1"])
    assert briefing["label_counts"] == {
        "issued": 100,
        "voided": 10,
        "used": 30,
        "remaining": 60,
    }
    assert briefing["unlabelled_declared_kg"] == 2750.0
    assert "60 label(s) remaining" in str(briefing["reading"])
    frozen = certification_scenarios.certificate_briefing(store, ids["dec2"])
    assert "frozen under open appeal APL-2" in str(frozen["reading"])
    rejected = certification_scenarios.certificate_briefing(store, ids["dec3"])
    assert "no labels follow a rejection" in str(rejected["reading"])


def test_overturned_appeal_traces_as_history(store: Store) -> None:
    application_id, decision_id, _again = make_certified(store)
    batch = certification.issue_labels(
        store,
        code="LBL-1",
        decision_id=decision_id,
        issued_by="ada",
        serial_start=1,
        issued_count=10,
        package_size_kg=25.0,
        issued_date="2026-05-21",
    )
    appeal = certification.lodge_appeal(
        store,
        code="APL-1",
        decision_id=decision_id,
        appellant="Delta Seed Co",
        grounds="wrong field walked",
        lodged_date="2026-05-25",
    )
    certification.review_appeal(store, appeal.id, reviewer="kim")
    certification.resolve_appeal(
        store,
        appeal.id,
        outcome="overturned",
        resolution="inspection walked the neighbouring field",
        resolved_date="2026-05-28",
    )
    assert certification.get_application(store, application_id).status == "in_progress"
    assert certification.get_label_batch(store, batch.id).remaining_count == 0
    trace = certification_history.appeal_trace(store, appeal.id)
    assert trace["frozen_days"] == 3
    assert "overturned" in str(trace["reading"])
    briefing = certification_scenarios.certificate_briefing(store, decision_id)
    assert "superseded" in str(briefing["reading"])
    outcomes = {
        row["challenged_decision"]: row
        for row in certification_analysis.appeal_outcomes(store, today=datetime.date(2026, 6, 1))
    }
    assert outcomes["certify"]["overturned_percent_of_resolved"] == 100.0
    assert outcomes["certify"]["mean_lodged_to_resolved_days"] == 3.0
