"""Certification reports: what is stuck, what failed, what is due.

The core module records schemes, applications, evidence,
decisions, labels, and appeals; these reports read them back as
certification management. Four questions dominate the morning.
What is stuck -- applications awaiting inspection, awaiting lab
results, evidence recorded but unverified, decisions owed past
their due date. What the evidence says -- inspections and lab
tests that failed, with the standard each missed named. What the
labels say -- issued, voided, used, and remaining counts, and
certificates expiring with labels still in the drawer. And what
time is doing -- appeals open past their review window while
labels stay frozen.

Reading the numbers honestly:

- An application's standing is its latest *verified* evidence.
  Recorded and superseded rows are work in progress or replaced
  work; neither certifies anything.
- Outcome counts read standing decisions only; a superseded
  decision overturned on appeal is history, not a second vote.
- Overdue is judged by date against today for decisions and
  appeals alike; status alone never hides a missed season.
- Fees are integer cents throughout, stated per stream so
  application, inspection, laboratory, and label money never
  blur into one reassuring total.
- The census names every class and status even at zero, so the
  grid's shape never changes between meetings.
"""

import datetime

from sementa import certification, declarations, validation
from sementa.store import Store


def certification_census(store: Store) -> dict[str, object]:
    """Applications by class and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        seed_class: dict.fromkeys(declarations.CERT_APPLICATION_STATUSES, 0)
        for seed_class in declarations.CERT_SEED_CLASSES
    }
    for application in certification.list_applications(store, limit=10000):
        grid[application.requested_class][application.status] += 1
    class_rows = [
        {"requested_class": seed_class, **grid[seed_class], "total": sum(grid[seed_class].values())}
        for seed_class in declarations.CERT_SEED_CLASSES
    ]
    return {
        "requested_classes": class_rows,
        "applications_by_status": {
            status: sum(grid[seed_class][status] for seed_class in grid)
            for status in declarations.CERT_APPLICATION_STATUSES
        },
        "schemes_by_status": store.grouped_counts("cert_schemes", "status"),
        "inspections_by_status": store.grouped_counts("cert_field_inspections", "status"),
        "inspections_by_verdict": store.grouped_counts("cert_field_inspections", "verdict"),
        "lab_tests_by_status": store.grouped_counts("cert_lab_tests", "status"),
        "lab_tests_by_verdict": store.grouped_counts("cert_lab_tests", "verdict"),
        "decisions_by_kind": store.grouped_counts("cert_decisions", "decision"),
        "decisions_by_status": store.grouped_counts("cert_decisions", "status"),
        "label_batches_by_status": store.grouped_counts("cert_labels", "status"),
        "appeals_by_status": store.grouped_counts("cert_appeals", "status"),
    }


def _application_queue(
    store: Store, applications: list[certification.CertApplication], as_of: datetime.date
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for application in applications:
        row = certification.application_row(store, application)
        due = application.decision_due_date
        row["days_to_decision_due"] = (due - as_of).days if due else None
        row["age_days"] = (
            (as_of - application.submitted_date).days if application.submitted_date else None
        )
        rows.append(row)
    rows.sort(
        key=lambda row: (str(row["decision_due_date"] or "9999"), str(row["application_code"]))
    )
    return rows


def _open_applications(store: Store) -> list[certification.CertApplication]:
    return [
        row
        for row in certification.list_applications(store, limit=10000)
        if row.status in ("submitted", "in_progress")
    ]


def awaiting_inspection(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open applications with no verified field inspection yet."""
    as_of = validation.resolve_today(today)
    waiting = [
        row
        for row in _open_applications(store)
        if certification.latest_verified_inspection(store, row.id) is None
    ]
    return _application_queue(store, waiting, as_of)


def awaiting_lab_test(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open applications with no verified laboratory test yet."""
    as_of = validation.resolve_today(today)
    waiting = [
        row
        for row in _open_applications(store)
        if certification.latest_verified_lab_test(store, row.id) is None
    ]
    return _application_queue(store, waiting, as_of)


def awaiting_decision(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Evidence complete, decision still owed: the decider's queue."""
    as_of = validation.resolve_today(today)
    ready = [
        row
        for row in _open_applications(store)
        if certification.latest_verified_inspection(store, row.id) is not None
        and certification.latest_verified_lab_test(store, row.id) is not None
    ]
    return _application_queue(store, ready, as_of)


def overdue_decisions(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open applications past their decision due date, longest first."""
    as_of = validation.resolve_today(today)
    overdue = [
        row
        for row in _open_applications(store)
        if row.decision_due_date is not None and row.decision_due_date < as_of
    ]
    rows = _application_queue(store, overdue, as_of)
    rows.sort(key=lambda row: int(str(row["days_to_decision_due"] or 0)))
    return rows


def unverified_evidence(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Recorded inspections and lab tests awaiting a second person."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for inspection in certification.list_inspections(store, status="recorded", limit=10000):
        application = certification.get_application(store, inspection.application_id)
        rows.append(
            {
                "kind": "field_inspection",
                "code": inspection.code,
                "application_code": application.code,
                "recorded_by": inspection.inspector,
                "recorded_date": inspection.inspection_date.isoformat(),
                "age_days": (as_of - inspection.inspection_date).days,
                "verdict": inspection.verdict,
                "failure_reasons": inspection.failure_reasons,
            }
        )
    for lab_test in certification.list_lab_tests(store, status="recorded", limit=10000):
        application = certification.get_application(store, lab_test.application_id)
        rows.append(
            {
                "kind": "lab_test",
                "code": lab_test.code,
                "application_code": application.code,
                "recorded_by": lab_test.analyst,
                "recorded_date": lab_test.test_date.isoformat(),
                "age_days": (as_of - lab_test.test_date).days,
                "verdict": lab_test.verdict,
                "failure_reasons": lab_test.failure_reasons,
            }
        )
    rows.sort(key=lambda row: (str(row["recorded_date"]), str(row["code"])))
    return rows


def failed_inspections(store: Store) -> list[dict[str, object]]:
    """Verified inspections that failed, standards missed named."""
    rows: list[dict[str, object]] = []
    for inspection in certification.list_inspections(
        store, status="verified", verdict="fail", limit=10000
    ):
        application = certification.get_application(store, inspection.application_id)
        rows.append(
            {
                "inspection_code": inspection.code,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "requested_class": application.requested_class,
                "inspection_kind": inspection.inspection_kind,
                "inspector": inspection.inspector,
                "inspection_date": inspection.inspection_date.isoformat(),
                "isolation_distance_m": inspection.isolation_distance_m,
                "off_types_per_10000": inspection.off_types_per_10000,
                "weeds_per_m2": inspection.weeds_per_m2,
                "disease_percent": inspection.disease_percent,
                "failure_reasons": inspection.failure_reasons,
            }
        )
    return rows


def failed_lab_tests(store: Store) -> list[dict[str, object]]:
    """Verified lab tests that failed, standards missed named."""
    rows: list[dict[str, object]] = []
    for lab_test in certification.list_lab_tests(
        store, status="verified", verdict="fail", limit=10000
    ):
        application = certification.get_application(store, lab_test.application_id)
        rows.append(
            {
                "lab_test_code": lab_test.code,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "requested_class": application.requested_class,
                "sample_code": lab_test.sample_code,
                "analyst": lab_test.analyst,
                "test_date": lab_test.test_date.isoformat(),
                "purity_percent": lab_test.purity_percent,
                "germination_percent": lab_test.germination_percent,
                "moisture_percent": lab_test.moisture_percent,
                "other_seed_percent": lab_test.other_seed_percent,
                "weed_seeds_per_kg": lab_test.weed_seeds_per_kg,
                "failure_reasons": lab_test.failure_reasons,
            }
        )
    return rows


def decision_outcomes(store: Store) -> list[dict[str, object]]:
    """Standing decisions by kind and awarded class, zeros named."""
    rows: list[dict[str, object]] = []
    standing = [
        row
        for row in certification.list_decisions(store, limit=10000)
        if row.status in ("issued", "appealed")
    ]
    for kind in declarations.CERT_DECISION_KINDS:
        subset = [row for row in standing if row.decision == kind]
        rows.append(
            {
                "decision": kind,
                "total": len(subset),
                "pre_basic": sum(1 for row in subset if row.awarded_class == "pre_basic"),
                "basic": sum(1 for row in subset if row.awarded_class == "basic"),
                "certified": sum(1 for row in subset if row.awarded_class == "certified"),
                "appealed": sum(1 for row in subset if row.status == "appealed"),
            }
        )
    return rows


def label_summary(store: Store) -> dict[str, object]:
    """Label counts and money across every batch, by class."""
    batches = certification.list_label_batches(store, limit=10000)
    by_class = []
    for seed_class in declarations.CERT_SEED_CLASSES:
        subset = [row for row in batches if row.seed_class == seed_class]
        by_class.append(
            {
                "seed_class": seed_class,
                "batches": len(subset),
                "issued": sum(row.issued_count for row in subset),
                "voided": sum(row.voided_count for row in subset),
                "used": sum(row.used_count for row in subset),
                "remaining": sum(row.remaining_count for row in subset),
                "labelled_kg": round(sum(row.labelled_kg for row in subset), 2),
                "fee_cents": sum(row.fee_cents for row in subset),
            }
        )
    return {
        "by_class": by_class,
        "issued": sum(row.issued_count for row in batches),
        "voided": sum(row.voided_count for row in batches),
        "used": sum(row.used_count for row in batches),
        "remaining": sum(row.remaining_count for row in batches),
        "fee_cents": sum(row.fee_cents for row in batches),
    }


def expiring_certificates(
    store: Store, *, today: datetime.date | None = None, within_days: int = 30
) -> list[dict[str, object]]:
    """Standing favourable decisions expiring inside the window."""
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=within_days)
    rows: list[dict[str, object]] = []
    for decision in certification.list_decisions(store, limit=10000):
        if decision.status not in ("issued", "appealed") or not decision.favourable:
            continue
        if decision.expiry_date is None or decision.expiry_date > horizon:
            continue
        application = certification.get_application(store, decision.application_id)
        counts = certification.label_counts(store, application.id)
        rows.append(
            {
                "decision_code": decision.code,
                "application_code": application.code,
                "certificate_number": decision.certificate_number,
                "awarded_class": decision.awarded_class,
                "expiry_date": decision.expiry_date.isoformat(),
                "days_to_expiry": (decision.expiry_date - as_of).days,
                "labels_remaining": counts["remaining"],
            }
        )
    rows.sort(key=lambda row: str(row["expiry_date"]))
    return rows


def open_appeals(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Appeals lodged or under review, oldest first, age stated."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for appeal in certification.list_appeals(store, limit=10000):
        if not appeal.open:
            continue
        decision = certification.get_decision(store, appeal.decision_id)
        application = certification.get_application(store, appeal.application_id)
        age = (as_of - appeal.lodged_date).days
        rows.append(
            {
                "appeal_code": appeal.code,
                "decision_code": decision.code,
                "application_code": application.code,
                "decision": decision.decision,
                "appellant": appeal.appellant,
                "reviewer": appeal.reviewer,
                "status": appeal.status,
                "lodged_date": appeal.lodged_date.isoformat(),
                "age_days": age,
                "overdue": age > declarations.CERT_APPEAL_REVIEW_DAYS,
            }
        )
    rows.sort(key=lambda row: str(row["lodged_date"]))
    return rows


def overdue_appeals(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Open appeals past the review window, labels frozen meanwhile."""
    return [row for row in open_appeals(store, today=today) if row["overdue"]]


def fee_summary(store: Store) -> dict[str, object]:
    """Certification money in cents, stream by stream.

    Application fees are the snapshots actually charged;
    inspection and laboratory fees are the scheme rates times the
    verified evidence count, stated as such so nobody mistakes an
    estimate for an invoice. Label fees are batch fees as issued.
    """
    applications = certification.list_applications(store, limit=10000)
    inspections = [
        row
        for row in certification.list_inspections(store, limit=10000)
        if row.status == "verified"
    ]
    lab_tests = [
        row for row in certification.list_lab_tests(store, limit=10000) if row.status == "verified"
    ]

    def scheme_fee(application_id: int, field: str) -> int:
        application = certification.get_application(store, application_id)
        scheme = certification.get_scheme(store, application.scheme_id)
        return int(getattr(scheme, field))

    return {
        "application_fee_cents": sum(row.fee_cents for row in applications),
        "applications_charged": len(applications),
        "inspection_fee_cents": sum(
            scheme_fee(row.application_id, "inspection_fee_cents") for row in inspections
        ),
        "verified_inspections": len(inspections),
        "lab_fee_cents": sum(scheme_fee(row.application_id, "lab_fee_cents") for row in lab_tests),
        "verified_lab_tests": len(lab_tests),
        "label_fee_cents": sum(
            row.fee_cents for row in certification.list_label_batches(store, limit=10000)
        ),
    }


def scheme_summary(store: Store, scheme_id: int) -> dict[str, object]:
    """One scheme whole: standards, applications, outcomes, fees."""
    scheme = certification.get_scheme(store, scheme_id)
    applications = certification.scheme_applications(store, scheme_id)
    return {
        "scheme": scheme.as_dict(),
        "standards": [row.as_dict() for row in certification.scheme_standards(store, scheme_id)],
        "applications": len(applications),
        "open_applications": sum(1 for row in applications if row.open),
        "applications_by_status": {
            status: sum(1 for row in applications if row.status == status)
            for status in declarations.CERT_APPLICATION_STATUSES
        },
        "application_fee_cents": sum(row.fee_cents for row in applications),
    }


def application_summary(
    store: Store, application_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One application whole: evidence, decisions, labels, appeals."""
    as_of = validation.resolve_today(today)
    application = certification.get_application(store, application_id)
    row = certification.application_row(store, application)
    due = application.decision_due_date
    return {
        **row,
        "as_of": as_of.isoformat(),
        "days_to_decision_due": (due - as_of).days if due else None,
        "inspections": [
            item.as_dict() for item in certification.application_inspections(store, application_id)
        ],
        "lab_tests": [
            item.as_dict() for item in certification.application_lab_tests(store, application_id)
        ],
        "decisions": [
            item.as_dict() for item in certification.application_decisions(store, application_id)
        ],
        "label_batches": [
            item.as_dict() for item in certification.application_labels(store, application_id)
        ],
        "appeals": [
            item.as_dict() for item in certification.application_appeals(store, application_id)
        ],
        "labelled_kg": certification.labelled_kg(store, application_id),
    }


def certification_dashboard(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """The certification position, attention named, healthy stated."""
    as_of = validation.resolve_today(today)
    overdue = overdue_decisions(store, today=as_of)
    unverified = unverified_evidence(store, today=as_of)
    failed_field = failed_inspections(store)
    failed_lab = failed_lab_tests(store)
    appeals_overdue = overdue_appeals(store, today=as_of)
    expiring = [
        row
        for row in expiring_certificates(store, today=as_of)
        if int(str(row["days_to_expiry"])) < 0
    ]
    attention = validation.attention_lines(
        (len(overdue), "{n} application(s) past their decision due date"),
        (len(unverified), "{n} evidence record(s) awaiting verification"),
        (len(failed_field), "{n} verified field inspection(s) failed"),
        (len(failed_lab), "{n} verified laboratory test(s) failed"),
        (len(appeals_overdue), "{n} appeal(s) past the review window"),
        (len(expiring), "{n} certificate(s) expired with a decision still standing"),
    )
    return validation.dashboard(
        attention,
        as_of=as_of.isoformat(),
        census=certification_census(store),
        awaiting_inspection=len(awaiting_inspection(store, today=as_of)),
        awaiting_lab_test=len(awaiting_lab_test(store, today=as_of)),
        awaiting_decision=len(awaiting_decision(store, today=as_of)),
        overdue_decisions=overdue,
        unverified_evidence=len(unverified),
        decision_outcomes=decision_outcomes(store),
        label_summary=label_summary(store),
        open_appeals=open_appeals(store, today=as_of),
        fee_summary=fee_summary(store),
    )


__all__ = [
    "application_summary",
    "awaiting_decision",
    "awaiting_inspection",
    "awaiting_lab_test",
    "certification_census",
    "certification_dashboard",
    "decision_outcomes",
    "expiring_certificates",
    "failed_inspections",
    "failed_lab_tests",
    "fee_summary",
    "label_summary",
    "open_appeals",
    "overdue_appeals",
    "overdue_decisions",
    "scheme_summary",
    "unverified_evidence",
]
