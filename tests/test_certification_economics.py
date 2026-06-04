"""Certification economics over a seeded fee and appeal history."""

import datetime

import pytest
import test_certification as cert_makers

from sementa import certification
from sementa.certification_economics import (
    CostRates,
    appeal_overturn_economics,
    cost_per_decision,
    economics_overview,
    fee_income_by_class,
    fee_income_by_scheme,
    inspector_workload_balancing,
    label_utilisation,
    scheme_margin,
    workload_balance_summary,
)
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def _decided(
    store: Store,
    scheme_id: int,
    suffix: str,
    *,
    evidence: dict[str, object] | None = None,
    decision: dict[str, object] | None = None,
) -> tuple[int, object]:
    """One submitted application with verified evidence and a decision."""
    application_id = cert_makers.make_application(store, scheme_id, code=f"APP-{suffix}")
    certification.submit_application(store, application_id, submitted_date="2026-05-10")
    walk = cert_makers.make_inspection(
        store,
        application_id,
        code=f"INS-{suffix}",
        **{k: v for k, v in (evidence or {}).items() if k == "isolation_distance_m"},
    )
    certification.verify_inspection(store, walk, verified_by="pat", verified_date="2026-04-12")
    bench = cert_makers.make_lab_test(
        store,
        application_id,
        code=f"LAB-{suffix}",
        **{k: v for k, v in (evidence or {}).items() if k == "germination_percent"},
    )
    certification.verify_lab_test(store, bench, verified_by="pat", verified_date="2026-05-12")
    return application_id, cert_makers.make_decision(
        store, application_id, code=f"DEC-{suffix}", **(decision or {})
    )


def _seed(store: Store) -> dict[str, int]:
    """Certified, downgraded-then-overturned, rejected, and open files."""
    _scheme_id, application_id = cert_makers.make_submitted_application(store)
    scheme_id = certification.get_application(store, application_id).scheme_id
    cert_makers.make_verified_evidence(store, application_id)
    decision = cert_makers.make_decision(store, application_id)
    batch = cert_makers.make_labels(store, decision.id, serial_start=1001, issued_count=100)
    certification.void_labels(store, batch.id, count=15, reason="print spoiled")
    certification.use_labels(store, batch.id, count=85)

    downgrade_app, downgrade = _decided(
        store,
        scheme_id,
        "2",
        evidence={"isolation_distance_m": 80.0, "germination_percent": 82.0},
        decision={
            "decision": "downgrade",
            "awarded_class": "certified",
            "rationale": "fails basic, passes certified",
            "certificate_number": "CERT-2026-002",
        },
    )
    downgrade_labels = cert_makers.make_labels(
        store, downgrade.id, code="LBL-2", serial_start=2001, issued_count=40
    )
    appeal = certification.lodge_appeal(
        store,
        code="APL-1",
        decision_id=downgrade.id,
        appellant="Delta Seed Co",
        grounds="isolation measured from the wrong boundary",
        lodged_date="2026-05-25",
    )
    certification.review_appeal(store, appeal.id, reviewer="carol")
    certification.resolve_appeal(
        store,
        appeal.id,
        outcome="overturned",
        resolution="boundary error confirmed",
        resolved_date="2026-05-28",
    )
    replacement = cert_makers.make_decision(
        store,
        downgrade_app,
        code="DEC-4",
        decision="downgrade",
        awarded_class="certified",
        rationale="fresh decision on the same evidence",
        certificate_number="CERT-2026-004",
        decision_date="2026-05-30",
    )

    _decided(
        store,
        scheme_id,
        "3",
        evidence={"germination_percent": 50.0},
        decision={
            "decision": "reject",
            "rationale": "germination fails every class",
            "certificate_number": "",
        },
    )

    other_scheme = cert_makers.make_active_scheme(
        store,
        code="SCH-2",
        crop_group="vegetables",
        application_fee_cents=10000,
        inspection_fee_cents=6000,
        lab_fee_cents=4000,
        label_fee_cents=20,
    )
    open_app = cert_makers.make_application(
        store, other_scheme, code="APP-4", crop_group="vegetables", area_hectares=2.0
    )
    certification.submit_application(store, open_app, submitted_date="2026-05-15")
    cert_makers.make_inspection(store, open_app, code="INS-4", inspector="kim")
    cert_makers.make_application(store, scheme_id, code="APP-DRAFT")
    return {
        "scheme": scheme_id,
        "other_scheme": other_scheme,
        "certified_app": application_id,
        "downgrade_app": downgrade_app,
        "replacement_decision": replacement.id,
        "downgrade_labels": downgrade_labels.id,
    }


def test_fee_income_by_scheme_splits_components(store: Store) -> None:
    _seed(store)
    ledgers = {row.scheme_code: row for row in fee_income_by_scheme(store)}
    main = ledgers["SCH-1"]
    # Three billed applications (draft excluded), three walks, three
    # bench runs, labels 100 + 40 at 35 cents.
    assert main.billed_applications == 3
    assert main.application_fee_cents == 3 * 25000
    assert main.inspection_fee_cents == 3 * 12000
    assert main.lab_fee_cents == 3 * 9000
    assert main.label_fee_cents == 140 * 35
    assert main.total_fee_cents == 75000 + 36000 + 27000 + 4900
    assert main.fee_per_billed_application_cents == round(main.total_fee_cents / 3)
    assert main.area_hectares == 37.5
    other = ledgers["SCH-2"]
    assert other.total_fee_cents == 10000 + 6000
    assert other.share_of_all_fees_percent == pytest.approx(
        round(100 * 16000 / (main.total_fee_cents + 16000), 1)
    )
    assert fee_income_by_scheme(store)[0].scheme_code == "SCH-1"


def test_fee_income_by_class_tracks_downgrade_labels(store: Store) -> None:
    _seed(store)
    by_class = {row.seed_class: row for row in fee_income_by_class(store)}
    basic = by_class["basic"]
    assert basic.applications_requested == 4  # three SCH-1 billed + SCH-2 file
    assert basic.label_fee_cents == 3500  # only the certified batch
    certified = by_class["certified"]
    assert certified.applications_requested == 0
    assert certified.label_fee_cents == 40 * 35
    assert certified.downgrades_into_class == 2  # overturned + replacement
    assert certified.downgrade_label_fee_cents == 40 * 35
    assert certified.decisions_awarding_class == 1  # replacement stands
    assert by_class["pre_basic"].total_fee_cents == 0
    assert by_class["pre_basic"].fee_per_awarding_decision_cents is None


def test_cost_per_decision_splits_evidence_across_decisions(store: Store) -> None:
    _seed(store)
    rows = {(row.scheme_code, row.decision): row for row in cost_per_decision(store)}
    certify = rows[("SCH-1", "certify")]
    assert certify.decisions == 1 and certify.standing_decisions == 1
    assert certify.inspection_cost_cents == 9500
    assert certify.lab_cost_cents == 7200
    assert certify.review_cost_cents == 4800
    assert certify.cost_per_decision_cents == 21500
    assert certify.median_days_submitted_to_decision == 10.0
    downgrade = rows[("SCH-1", "downgrade")]
    assert downgrade.decisions == 2 and downgrade.superseded_decisions == 1
    # One walk and one bench run split over two decisions: not doubled.
    assert downgrade.inspection_cost_cents == 9500
    assert downgrade.lab_cost_cents == 7200
    assert downgrade.review_cost_cents == 2 * 4800
    assert downgrade.cost_per_standing_decision_cents == downgrade.total_cost_cents
    reject = rows[("SCH-1", "reject")]
    assert reject.fee_income_cents == 25000 + 12000 + 9000


def test_scheme_margin_and_custom_rates(store: Store) -> None:
    _seed(store)
    margins = {row.scheme_code: row for row in scheme_margin(store)}
    main = margins["SCH-1"]
    expected_cost = 3 * 9500 + 3 * 7200 + 4 * 4800 + 1 * 15000 + 140 * 12
    assert main.total_cost_cents == expected_cost
    assert main.margin_cents == main.fee_income_cents - expected_cost
    assert main.decisions == 4
    free = scheme_margin(store, CostRates(0, 0, 0, 0, 0))
    assert all(row.margin_cents == row.fee_income_cents for row in free)
    with pytest.raises(ValueError, match="must not be negative"):
        CostRates(inspector_visit_cents=-1)


def test_appeal_overturn_economics_prices_risk(store: Store) -> None:
    _seed(store)
    rows = {row.scheme_code: row for row in appeal_overturn_economics(store, today=TODAY)}
    main = rows["SCH-1"]
    assert main.appeals_lodged == 1 and main.appeals_overturned == 1
    assert main.overturn_percent_of_resolved == 100.0
    assert main.label_fee_on_overturned_cents == 40 * 35
    assert main.labels_voided_by_overturn == 40
    assert main.application_fee_on_overturned_cents == 25000
    assert main.fee_at_risk_cents == 25000 + 1400
    assert main.cost_per_overturn_cents == 15000
    assert main.median_resolution_days == 3.0
    assert rows["SCH-2"].appeals_lodged == 0
    assert rows["SCH-2"].overturn_percent_of_resolved is None


def test_label_utilisation_follows_counts(store: Store) -> None:
    _seed(store)
    rows = {(row.seed_class, row.label_kind): row for row in label_utilisation(store)}
    basic = rows[("basic", "official")]
    assert (basic.issued, basic.used, basic.voided, basic.remaining) == (100, 85, 15, 0)
    assert basic.used_percent_of_issued == 85.0
    assert basic.voided_fee_cents == round(3500 * 15 / 100)
    assert basic.used_kg == 85 * 25.0
    assert basic.batches_exhausted == 1
    certified = rows[("certified", "official")]
    assert certified.voided == 40 and certified.used == 0
    assert certified.fee_per_used_label_cents is None
    assert certified.batches_fully_voided == 1


def test_inspector_workload_balancing_and_spread(store: Store) -> None:
    _seed(store)
    loads = {row.inspector: row for row in inspector_workload_balancing(store)}
    assert loads["sam"].inspections == 3
    assert loads["kim"].inspections == 1
    assert loads["sam"].share_of_inspections_percent == 75.0
    assert loads["sam"].deviation_from_mean_inspections == 1.0
    assert loads["kim"].rebalance_delta_inspections == 1
    assert loads["sam"].area_hectares_visited == 37.5
    balance = workload_balance_summary(store)
    assert balance.inspectors == 2 and balance.inspections == 4
    assert balance.max_to_min_ratio == 3.0
    assert balance.gini_coefficient == 0.25
    assert balance.inspections_to_move_for_balance == 1
    assert balance.busiest_inspector == "sam"


def test_overview_totals_and_empty_store(store: Store) -> None:
    empty = economics_overview(store, today=TODAY)
    assert empty.total_fee_cents == 0 and empty.workload.inspectors == 0
    assert empty.largest_scheme_by_fees is None
    _seed(store)
    overview = economics_overview(store, today=TODAY)
    assert overview.billed_applications == 4
    assert overview.decisions == 4 and overview.standing_decisions == 3
    assert overview.total_fee_cents == 142900 + 16000
    assert overview.margin_cents == overview.total_fee_cents - overview.imputed_cost_cents
    assert overview.overturn_percent_of_resolved_appeals == 100.0
    assert overview.label_used_percent == pytest.approx(round(100 * 85 / 140, 1))
    assert overview.largest_scheme_by_fees == "SCH-1"
    assert overview.largest_applicant_by_fees == "Delta Seed Co"


def test_make_certified_helper_still_prices(store: Store) -> None:
    application_id, decision_id, _again = cert_makers.make_certified(store)
    assert certification.get_application(store, application_id).status == "decided"
    batch = cert_makers.make_labels(store, decision_id, issued_count=10)
    assert batch.fee_cents == 350
    ledger = fee_income_by_scheme(store)[0]
    assert ledger.total_fee_cents == 25000 + 12000 + 9000 + 350
    scheme_id = cert_makers.make_scheme(store, code="SCH-EMPTY")
    assert scheme_id > 0
    empty = {row.scheme_code: row for row in fee_income_by_scheme(store)}["SCH-EMPTY"]
    assert empty.total_fee_cents == 0 and empty.fee_per_hectare_cents is None
