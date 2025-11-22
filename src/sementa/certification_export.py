"""Certification exports: flat registers a spreadsheet can audit.

Reports queue what demands action today; exports state the whole
register -- every scheme, class standard, application, field
inspection, lab test, decision, label batch, and appeal as one flat
row each -- for authority returns, label-stock reconciliation, and
tracing a bag of certified seed back to the field walk, bench test,
decider, and checker behind its label. Each register carries its
derived figures beside the stored ones: an application's latest
verified verdicts and label counts, an inspection's off-types per
10,000 beside the standard it was judged against, a decision's
labels and appeals, a batch's remaining count and covered kilograms.

Export discipline:

- Rows are flat and total: no nested payloads, dates in ISO form,
  blanks where a figure does not exist yet (an unsubmitted
  application, an unawarded class), never the word None in a cell.
  Lists join with semicolons so the cell stays one cell.
- Nothing is judged against today. An export taken twice from the
  same register is byte-identical; overdue queues live in reports,
  and certificate age is the reader's subtraction.
- Retired schemes, withdrawn applications, superseded evidence and
  decisions, voided labels, and withdrawn appeals stay in the
  register. Filtering to live work is the reader's pivot, not a
  deletion.
- Codes travel with every child row (scheme, application, decision),
  so a merged printout stays attributable without joining tables.
- Column tuples match row key order exactly, register by register,
  so the CSV header and the JSON row can never argue.
- CSV renders through guidance.render_csv, headers even when a
  register is empty, so partners can template against the shape.
"""

from sementa import certification, declarations, guidance, validation
from sementa.store import Store

_SCHEME_COLUMNS = (
    "scheme_id",
    "scheme_code",
    "name",
    "authority",
    "crop_group",
    "status",
    "status_reason",
    "accepting",
    "application_fee_cents",
    "inspection_fee_cents",
    "lab_fee_cents",
    "label_fee_cents",
    "standard_count",
    "application_count",
    "open_application_count",
    "notes",
)
_STANDARD_COLUMNS = (
    "standard_id",
    "scheme_code",
    "seed_class",
    "label_colour",
    "min_isolation_m",
    "max_off_types_per_10000",
    "max_weeds_per_m2",
    "max_disease_percent",
    "min_purity_percent",
    "min_germination_percent",
    "max_moisture_percent",
    "max_other_seed_percent",
    "max_weed_seeds_per_kg",
    "notes",
)
_APPLICATION_COLUMNS = (
    "application_id",
    "application_code",
    "scheme_code",
    "seed_lot_id",
    "crop_name",
    "variety_name",
    "crop_group",
    "requested_class",
    "parent_class",
    "applicant",
    "field_location",
    "area_hectares",
    "declared_quantity_kg",
    "sowing_date",
    "submitted_date",
    "decision_due_date",
    "fee_cents",
    "status",
    "status_reason",
    "open",
    "inspection_count",
    "lab_test_count",
    "latest_verified_inspection_code",
    "latest_verified_inspection_verdict",
    "latest_verified_lab_test_code",
    "latest_verified_lab_test_verdict",
    "standing_decision_code",
    "standing_decision",
    "awarded_class",
    "certificate_number",
    "labels_issued",
    "labels_voided",
    "labels_used",
    "labels_remaining",
    "labelled_kg",
    "notes",
)
_INSPECTION_COLUMNS = (
    "inspection_id",
    "inspection_code",
    "application_code",
    "requested_class",
    "inspection_kind",
    "inspector",
    "inspection_date",
    "isolation_distance_m",
    "min_isolation_m",
    "plants_examined",
    "off_type_count",
    "off_types_per_10000",
    "max_off_types_per_10000",
    "weeds_per_m2",
    "max_weeds_per_m2",
    "disease_percent",
    "max_disease_percent",
    "verdict",
    "passed",
    "failure_reasons",
    "verified_by",
    "verified_date",
    "verification_lag_days",
    "status",
    "status_reason",
    "notes",
)
_LAB_TEST_COLUMNS = (
    "lab_test_id",
    "lab_test_code",
    "application_code",
    "requested_class",
    "sample_code",
    "lab_name",
    "analyst",
    "test_date",
    "purity_percent",
    "min_purity_percent",
    "germination_percent",
    "min_germination_percent",
    "moisture_percent",
    "max_moisture_percent",
    "other_seed_percent",
    "max_other_seed_percent",
    "inert_percent",
    "closure_percent",
    "weed_seeds_per_kg",
    "max_weed_seeds_per_kg",
    "verdict",
    "passed",
    "failure_reasons",
    "verified_by",
    "verified_date",
    "verification_lag_days",
    "status",
    "status_reason",
    "notes",
)
_DECISION_COLUMNS = (
    "decision_id",
    "decision_code",
    "application_code",
    "requested_class",
    "decision",
    "awarded_class",
    "favourable",
    "decided_by",
    "checked_by",
    "decision_date",
    "expiry_date",
    "validity_days",
    "certificate_number",
    "rationale",
    "status",
    "status_reason",
    "label_batch_count",
    "labels_issued",
    "labels_voided",
    "labels_used",
    "labels_remaining",
    "appeal_count",
    "open_appeal_codes",
    "notes",
)
_LABEL_COLUMNS = (
    "label_batch_id",
    "label_batch_code",
    "decision_code",
    "application_code",
    "certificate_number",
    "label_kind",
    "seed_class",
    "label_colour",
    "serial_start",
    "serial_end",
    "issued_count",
    "voided_count",
    "used_count",
    "remaining_count",
    "package_size_kg",
    "labelled_kg",
    "remaining_kg",
    "fee_cents",
    "issued_by",
    "issued_date",
    "status",
    "status_reason",
    "notes",
)
_APPEAL_COLUMNS = (
    "appeal_id",
    "appeal_code",
    "decision_code",
    "challenged_decision",
    "application_code",
    "appellant",
    "grounds",
    "lodged_date",
    "lodged_after_decision_days",
    "reviewer",
    "resolution",
    "resolved_date",
    "lodged_to_resolved_days",
    "status",
    "status_reason",
    "open",
    "notes",
)


def _join(values: list[str]) -> str:
    """One flat cell from a list, semicolon-joined, blank if empty."""
    return ";".join(values)


def scheme_register(store: Store) -> list[dict[str, object]]:
    """Every scheme, fee schedule and child counts stated."""
    rows: list[dict[str, object]] = []
    for scheme in certification.list_schemes(store, limit=10000):
        applications = certification.scheme_applications(store, scheme.id)
        rows.append(
            {
                "scheme_id": scheme.id,
                "scheme_code": scheme.code,
                "name": scheme.name,
                "authority": scheme.authority,
                "crop_group": scheme.crop_group,
                "status": scheme.status,
                "status_reason": scheme.status_reason,
                "accepting": scheme.accepting,
                "application_fee_cents": scheme.application_fee_cents,
                "inspection_fee_cents": scheme.inspection_fee_cents,
                "lab_fee_cents": scheme.lab_fee_cents,
                "label_fee_cents": scheme.label_fee_cents,
                "standard_count": len(certification.scheme_standards(store, scheme.id)),
                "application_count": len(applications),
                "open_application_count": sum(1 for row in applications if row.open),
                "notes": scheme.notes,
            }
        )
    return rows


def standard_register(store: Store) -> list[dict[str, object]]:
    """Every class standard flat, field and laboratory bars together."""
    schemes = {row.id: row for row in certification.list_schemes(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for standard in certification.list_standards(store, limit=10000):
        rows.append(
            {
                "standard_id": standard.id,
                "scheme_code": schemes[standard.scheme_id].code,
                "seed_class": standard.seed_class,
                "label_colour": standard.label_colour,
                "min_isolation_m": standard.min_isolation_m,
                "max_off_types_per_10000": standard.max_off_types_per_10000,
                "max_weeds_per_m2": standard.max_weeds_per_m2,
                "max_disease_percent": standard.max_disease_percent,
                "min_purity_percent": standard.min_purity_percent,
                "min_germination_percent": standard.min_germination_percent,
                "max_moisture_percent": standard.max_moisture_percent,
                "max_other_seed_percent": standard.max_other_seed_percent,
                "max_weed_seeds_per_kg": standard.max_weed_seeds_per_kg,
                "notes": standard.notes,
            }
        )
    return rows


def application_register(store: Store) -> list[dict[str, object]]:
    """Every application, evidence and decision standing stated.

    Latest verified verdicts and the standing decision travel with
    the row so the register reads as the file's present truth;
    recorded and superseded evidence stays in its own register,
    where the rerun history belongs.
    """
    schemes = {row.id: row for row in certification.list_schemes(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for application in certification.list_applications(store, limit=10000):
        inspection = certification.latest_verified_inspection(store, application.id)
        lab_test = certification.latest_verified_lab_test(store, application.id)
        decision = certification.standing_decision(store, application.id)
        counts = certification.label_counts(store, application.id)
        rows.append(
            {
                "application_id": application.id,
                "application_code": application.code,
                "scheme_code": schemes[application.scheme_id].code,
                "seed_lot_id": (
                    application.seed_lot_id if application.seed_lot_id is not None else ""
                ),
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "crop_group": application.crop_group,
                "requested_class": application.requested_class,
                "parent_class": application.parent_class,
                "applicant": application.applicant,
                "field_location": application.field_location,
                "area_hectares": application.area_hectares,
                "declared_quantity_kg": application.declared_quantity_kg,
                "sowing_date": (
                    application.sowing_date.isoformat() if application.sowing_date else ""
                ),
                "submitted_date": (
                    application.submitted_date.isoformat() if application.submitted_date else ""
                ),
                "decision_due_date": (
                    application.decision_due_date.isoformat()
                    if application.decision_due_date
                    else ""
                ),
                "fee_cents": application.fee_cents,
                "status": application.status,
                "status_reason": application.status_reason,
                "open": application.open,
                "inspection_count": len(
                    certification.application_inspections(store, application.id)
                ),
                "lab_test_count": len(certification.application_lab_tests(store, application.id)),
                "latest_verified_inspection_code": inspection.code if inspection else "",
                "latest_verified_inspection_verdict": (inspection.verdict if inspection else ""),
                "latest_verified_lab_test_code": lab_test.code if lab_test else "",
                "latest_verified_lab_test_verdict": lab_test.verdict if lab_test else "",
                "standing_decision_code": decision.code if decision else "",
                "standing_decision": decision.decision if decision else "",
                "awarded_class": (
                    decision.awarded_class if decision and decision.awarded_class else ""
                ),
                "certificate_number": decision.certificate_number if decision else "",
                "labels_issued": counts["issued"],
                "labels_voided": counts["voided"],
                "labels_used": counts["used"],
                "labels_remaining": counts["remaining"],
                "labelled_kg": certification.labelled_kg(store, application.id),
                "notes": application.notes,
            }
        )
    return rows


def inspection_register(store: Store) -> list[dict[str, object]]:
    """Every field inspection flat: figures beside their snapshot.

    The snapshotted standard travels in the row so a later scheme
    revision never makes the export argue with itself, and
    verification lag is the row's own arithmetic, blank until a
    second person verifies.
    """
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for inspection in certification.list_inspections(store, limit=10000):
        application = applications[inspection.application_id]
        rows.append(
            {
                "inspection_id": inspection.id,
                "inspection_code": inspection.code,
                "application_code": application.code,
                "requested_class": application.requested_class,
                "inspection_kind": inspection.inspection_kind,
                "inspector": inspection.inspector,
                "inspection_date": inspection.inspection_date.isoformat(),
                "isolation_distance_m": inspection.isolation_distance_m,
                "min_isolation_m": inspection.min_isolation_m,
                "plants_examined": inspection.plants_examined,
                "off_type_count": inspection.off_type_count,
                "off_types_per_10000": inspection.off_types_per_10000,
                "max_off_types_per_10000": inspection.max_off_types_per_10000,
                "weeds_per_m2": inspection.weeds_per_m2,
                "max_weeds_per_m2": inspection.max_weeds_per_m2,
                "disease_percent": inspection.disease_percent,
                "max_disease_percent": inspection.max_disease_percent,
                "verdict": inspection.verdict,
                "passed": inspection.passed,
                "failure_reasons": inspection.failure_reasons,
                "verified_by": inspection.verified_by,
                "verified_date": (
                    inspection.verified_date.isoformat() if inspection.verified_date else ""
                ),
                "verification_lag_days": (
                    (inspection.verified_date - inspection.inspection_date).days
                    if inspection.verified_date
                    else ""
                ),
                "status": inspection.status,
                "status_reason": inspection.status_reason,
                "notes": inspection.notes,
            }
        )
    return rows


def lab_test_register(store: Store) -> list[dict[str, object]]:
    """Every laboratory test flat: triad, closure, and snapshot.

    Closure -- purity plus other seed plus inert -- travels beside
    its parts so a reader can see the analysis add up without
    re-adding it, and the snapshotted floors and ceilings keep the
    verdict checkable after any standard revision.
    """
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for lab_test in certification.list_lab_tests(store, limit=10000):
        application = applications[lab_test.application_id]
        rows.append(
            {
                "lab_test_id": lab_test.id,
                "lab_test_code": lab_test.code,
                "application_code": application.code,
                "requested_class": application.requested_class,
                "sample_code": lab_test.sample_code,
                "lab_name": lab_test.lab_name,
                "analyst": lab_test.analyst,
                "test_date": lab_test.test_date.isoformat(),
                "purity_percent": lab_test.purity_percent,
                "min_purity_percent": lab_test.min_purity_percent,
                "germination_percent": lab_test.germination_percent,
                "min_germination_percent": lab_test.min_germination_percent,
                "moisture_percent": lab_test.moisture_percent,
                "max_moisture_percent": lab_test.max_moisture_percent,
                "other_seed_percent": lab_test.other_seed_percent,
                "max_other_seed_percent": lab_test.max_other_seed_percent,
                "inert_percent": lab_test.inert_percent,
                "closure_percent": round(
                    lab_test.purity_percent + lab_test.other_seed_percent + lab_test.inert_percent,
                    2,
                ),
                "weed_seeds_per_kg": lab_test.weed_seeds_per_kg,
                "max_weed_seeds_per_kg": lab_test.max_weed_seeds_per_kg,
                "verdict": lab_test.verdict,
                "passed": lab_test.passed,
                "failure_reasons": lab_test.failure_reasons,
                "verified_by": lab_test.verified_by,
                "verified_date": (
                    lab_test.verified_date.isoformat() if lab_test.verified_date else ""
                ),
                "verification_lag_days": (
                    (lab_test.verified_date - lab_test.test_date).days
                    if lab_test.verified_date
                    else ""
                ),
                "status": lab_test.status,
                "status_reason": lab_test.status_reason,
                "notes": lab_test.notes,
            }
        )
    return rows


def decision_register(store: Store) -> list[dict[str, object]]:
    """Every decision flat, labels and appeals counted beside it.

    Superseded decisions stay: an overturned certificate is part
    of the register's truth, and its voided labels reconcile only
    if the decision they were issued against is still listed.
    Validity days is expiry minus decision date, blank for a
    rejection, which certifies nothing and expires never.
    """
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for decision in certification.list_decisions(store, limit=10000):
        application = applications[decision.application_id]
        batches = certification.decision_labels(store, decision.id)
        appeals = certification.decision_appeals(store, decision.id)
        rows.append(
            {
                "decision_id": decision.id,
                "decision_code": decision.code,
                "application_code": application.code,
                "requested_class": application.requested_class,
                "decision": decision.decision,
                "awarded_class": decision.awarded_class or "",
                "favourable": decision.favourable,
                "decided_by": decision.decided_by,
                "checked_by": decision.checked_by,
                "decision_date": decision.decision_date.isoformat(),
                "expiry_date": (decision.expiry_date.isoformat() if decision.expiry_date else ""),
                "validity_days": (
                    (decision.expiry_date - decision.decision_date).days
                    if decision.expiry_date
                    else ""
                ),
                "certificate_number": decision.certificate_number,
                "rationale": decision.rationale,
                "status": decision.status,
                "status_reason": decision.status_reason,
                "label_batch_count": len(batches),
                "labels_issued": sum(row.issued_count for row in batches),
                "labels_voided": sum(row.voided_count for row in batches),
                "labels_used": sum(row.used_count for row in batches),
                "labels_remaining": sum(row.remaining_count for row in batches),
                "appeal_count": len(appeals),
                "open_appeal_codes": _join([row.code for row in appeals if row.open]),
                "notes": decision.notes,
            }
        )
    return rows


def label_register(store: Store) -> list[dict[str, object]]:
    """Every label batch flat: serial range, counts, covered seed.

    Remaining kilograms -- remaining labels times package size --
    sits beside labelled kilograms, which counts surviving labels
    including used ones: the first is stock in the drawer, the
    second is seed the certificate has covered. Serial ranges are
    stated whole so a label found in the field traces to its batch
    by number alone.
    """
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    decisions = {row.id: row for row in certification.list_decisions(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for batch in certification.list_label_batches(store, limit=10000):
        decision = decisions[batch.decision_id]
        rows.append(
            {
                "label_batch_id": batch.id,
                "label_batch_code": batch.code,
                "decision_code": decision.code,
                "application_code": applications[batch.application_id].code,
                "certificate_number": decision.certificate_number,
                "label_kind": batch.label_kind,
                "seed_class": batch.seed_class,
                "label_colour": batch.label_colour,
                "serial_start": batch.serial_start,
                "serial_end": batch.serial_end,
                "issued_count": batch.issued_count,
                "voided_count": batch.voided_count,
                "used_count": batch.used_count,
                "remaining_count": batch.remaining_count,
                "package_size_kg": batch.package_size_kg,
                "labelled_kg": batch.labelled_kg,
                "remaining_kg": round(batch.remaining_count * batch.package_size_kg, 2),
                "fee_cents": batch.fee_cents,
                "issued_by": batch.issued_by,
                "issued_date": batch.issued_date.isoformat(),
                "status": batch.status,
                "status_reason": batch.status_reason,
                "notes": batch.notes,
            }
        )
    return rows


def appeal_register(store: Store) -> list[dict[str, object]]:
    """Every appeal flat: window arithmetic beside the grounds.

    Lodged-after-decision days checks the appeal window from the
    row alone, and lodged-to-resolved days states how long labels
    stayed frozen, blank while the appeal is still open.
    """
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    decisions = {row.id: row for row in certification.list_decisions(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for appeal in certification.list_appeals(store, limit=10000):
        decision = decisions[appeal.decision_id]
        rows.append(
            {
                "appeal_id": appeal.id,
                "appeal_code": appeal.code,
                "decision_code": decision.code,
                "challenged_decision": decision.decision,
                "application_code": applications[appeal.application_id].code,
                "appellant": appeal.appellant,
                "grounds": appeal.grounds,
                "lodged_date": appeal.lodged_date.isoformat(),
                "lodged_after_decision_days": (appeal.lodged_date - decision.decision_date).days,
                "reviewer": appeal.reviewer,
                "resolution": appeal.resolution,
                "resolved_date": (appeal.resolved_date.isoformat() if appeal.resolved_date else ""),
                "lodged_to_resolved_days": (
                    (appeal.resolved_date - appeal.lodged_date).days if appeal.resolved_date else ""
                ),
                "status": appeal.status,
                "status_reason": appeal.status_reason,
                "open": appeal.open,
                "notes": appeal.notes,
            }
        )
    return rows


def export_summary(store: Store) -> dict[str, object]:
    """Register sizes and status counts, every status named.

    The cover sheet for an export bundle: how many rows each
    register holds, where they stand, and the hectares, kilograms,
    labels, and cents the registers add up to, so a truncated file
    is caught by its own summary before anyone pivots it.
    """
    schemes = certification.list_schemes(store, limit=10000)
    standards = certification.list_standards(store, limit=10000)
    applications = certification.list_applications(store, limit=10000)
    inspections = certification.list_inspections(store, limit=10000)
    lab_tests = certification.list_lab_tests(store, limit=10000)
    decisions = certification.list_decisions(store, limit=10000)
    labels = certification.list_label_batches(store, limit=10000)
    appeals = certification.list_appeals(store, limit=10000)
    return {
        "schemes": len(schemes),
        "schemes_by_status": validation.status_counts(declarations.CERT_SCHEME_STATUSES, schemes),
        "standards": len(standards),
        "applications": len(applications),
        "applications_by_status": validation.status_counts(
            declarations.CERT_APPLICATION_STATUSES, applications
        ),
        "applications_by_requested_class": {
            seed_class: sum(1 for row in applications if row.requested_class == seed_class)
            for seed_class in declarations.CERT_SEED_CLASSES
        },
        "open_area_hectares": round(sum(row.area_hectares for row in applications if row.open), 2),
        "declared_quantity_kg_total": round(
            sum(row.declared_quantity_kg for row in applications), 2
        ),
        "application_fee_cents_total": sum(row.fee_cents for row in applications),
        "inspections": len(inspections),
        "inspections_by_status": validation.status_counts(
            declarations.CERT_EVIDENCE_STATUSES, inspections
        ),
        "inspections_by_verdict": {
            verdict: sum(1 for row in inspections if row.verdict == verdict)
            for verdict in declarations.CERT_VERDICTS
        },
        "lab_tests": len(lab_tests),
        "lab_tests_by_status": validation.status_counts(
            declarations.CERT_EVIDENCE_STATUSES, lab_tests
        ),
        "lab_tests_by_verdict": {
            verdict: sum(1 for row in lab_tests if row.verdict == verdict)
            for verdict in declarations.CERT_VERDICTS
        },
        "decisions": len(decisions),
        "decisions_by_status": validation.status_counts(
            declarations.CERT_DECISION_STATUSES, decisions
        ),
        "decisions_by_kind": {
            kind: sum(1 for row in decisions if row.decision == kind)
            for kind in declarations.CERT_DECISION_KINDS
        },
        "label_batches": len(labels),
        "label_batches_by_status": validation.status_counts(
            declarations.CERT_LABEL_STATUSES, labels
        ),
        "labels_issued_total": sum(row.issued_count for row in labels),
        "labels_remaining_total": sum(row.remaining_count for row in labels),
        "label_fee_cents_total": sum(row.fee_cents for row in labels),
        "appeals": len(appeals),
        "appeals_by_status": validation.status_counts(declarations.CERT_APPEAL_STATUSES, appeals),
    }


def schemes_csv(store: Store) -> str:
    """The scheme register as CSV, headers even when empty."""
    return guidance.render_csv(list(_SCHEME_COLUMNS), scheme_register(store))


def standards_csv(store: Store) -> str:
    """The class standard register as CSV."""
    return guidance.render_csv(list(_STANDARD_COLUMNS), standard_register(store))


def applications_csv(store: Store) -> str:
    """The application register as CSV."""
    return guidance.render_csv(list(_APPLICATION_COLUMNS), application_register(store))


def inspections_csv(store: Store) -> str:
    """The field inspection register as CSV."""
    return guidance.render_csv(list(_INSPECTION_COLUMNS), inspection_register(store))


def lab_tests_csv(store: Store) -> str:
    """The laboratory test register as CSV."""
    return guidance.render_csv(list(_LAB_TEST_COLUMNS), lab_test_register(store))


def decisions_csv(store: Store) -> str:
    """The decision register as CSV."""
    return guidance.render_csv(list(_DECISION_COLUMNS), decision_register(store))


def labels_csv(store: Store) -> str:
    """The label batch register as CSV."""
    return guidance.render_csv(list(_LABEL_COLUMNS), label_register(store))


def appeals_csv(store: Store) -> str:
    """The appeal register as CSV."""
    return guidance.render_csv(list(_APPEAL_COLUMNS), appeal_register(store))


__all__ = [
    "appeal_register",
    "appeals_csv",
    "application_register",
    "applications_csv",
    "decision_register",
    "decisions_csv",
    "export_summary",
    "inspection_register",
    "inspections_csv",
    "lab_test_register",
    "lab_tests_csv",
    "label_register",
    "labels_csv",
    "scheme_register",
    "schemes_csv",
    "standard_register",
    "standards_csv",
]
