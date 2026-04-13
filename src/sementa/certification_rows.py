"""Certification row shapes: identity, figures, and evidence tails.

Flat dictionaries shared by the export registers, history traces,
and planning queues, kept apart from the certification gates so
each reader spreads the same identity and figure blocks instead
of restating them. Pure functions of one record (plus stated
context codes); nothing here reads the store.
"""

from __future__ import annotations

import datetime
import typing

if typing.TYPE_CHECKING:
    from sementa.certification import (
        CertAppeal,
        CertApplication,
        CertDecision,
        CertScheme,
        ClassStandard,
        FieldInspection,
        LabelBatch,
        LabTest,
    )


def scheme_identity(scheme: CertScheme) -> dict[str, object]:
    """Scheme identity, fees, and standing shared by registers."""
    return {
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
    }


def standard_identity(standard: ClassStandard, scheme_code: str | None = None) -> dict[str, object]:
    """Class standard whole, both bars stated, scheme when known."""
    row: dict[str, object] = {"standard_id": standard.id}
    if scheme_code is not None:
        row["scheme_code"] = scheme_code
    row.update(
        {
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
        }
    )
    return row


def inspection_figures(inspection: FieldInspection) -> dict[str, object]:
    """Inspection figures beside their snapshotted field bar."""
    return {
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
    }


def lab_figures(lab_test: LabTest) -> dict[str, object]:
    """Lab figures beside their snapshotted bench bar."""
    return {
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
    }


def evidence_tail_row(
    verdict: str,
    passed: bool | None,
    failure_reasons: str,
    verified_by: str,
    verified_date: datetime.date | None,
    evidence_date: datetime.date,
    status: str,
    status_reason: str,
    *,
    blank: bool,
) -> dict[str, object]:
    """Verdict and verification tail; blank cells for CSV, None else."""
    empty: object = "" if blank else None
    row: dict[str, object] = {"verdict": verdict}
    if passed is not None:
        row["passed"] = passed
    row["failure_reasons"] = failure_reasons
    row["verified_by"] = verified_by or empty
    row["verified_date"] = verified_date.isoformat() if verified_date else empty
    if blank:
        row["verification_lag_days"] = (verified_date - evidence_date).days if verified_date else ""
    row["status"] = status
    row["status_reason"] = status_reason
    return row


def inspection_tail(inspection: FieldInspection, *, blank: bool) -> dict[str, object]:
    """Inspection verdict tail in register or trace spelling."""
    return evidence_tail_row(
        inspection.verdict,
        inspection.passed if blank else None,
        inspection.failure_reasons,
        inspection.verified_by,
        inspection.verified_date,
        inspection.inspection_date,
        inspection.status,
        inspection.status_reason,
        blank=blank,
    )


def lab_tail(lab_test: LabTest, *, blank: bool) -> dict[str, object]:
    """Lab verdict tail in register or trace spelling."""
    return evidence_tail_row(
        lab_test.verdict,
        lab_test.passed if blank else None,
        lab_test.failure_reasons,
        lab_test.verified_by,
        lab_test.verified_date,
        lab_test.test_date,
        lab_test.status,
        lab_test.status_reason,
        blank=blank,
    )


def label_figures(batch: LabelBatch) -> dict[str, object]:
    """Label range, counts, and covered kilograms shared by rows."""
    return {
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
    }


def appeal_identity(
    appeal: CertAppeal, decision: CertDecision, application_code: str
) -> dict[str, object]:
    """Appeal identity with challenged decision, shared by rows."""
    return {
        "appeal_id": appeal.id,
        "appeal_code": appeal.code,
        "decision_code": decision.code,
        "challenged_decision": decision.decision,
        "application_code": application_code,
        "appellant": appeal.appellant,
    }


def application_identity(application: CertApplication) -> dict[str, object]:
    """Application identity shared by planning and register rows."""
    return {
        "application_id": application.id,
        "application_code": application.code,
        "crop_name": application.crop_name,
        "variety_name": application.variety_name,
        "requested_class": application.requested_class,
        "applicant": application.applicant,
    }


def crop_identity(application: CertApplication) -> dict[str, object]:
    """Crop, class, and applicant block shared by application rows."""
    return {
        "crop_name": application.crop_name,
        "variety_name": application.variety_name,
        "crop_group": application.crop_group,
        "requested_class": application.requested_class,
        "parent_class": application.parent_class,
        "applicant": application.applicant,
    }


__all__ = [
    "appeal_identity",
    "application_identity",
    "crop_identity",
    "evidence_tail_row",
    "inspection_figures",
    "inspection_tail",
    "lab_figures",
    "lab_tail",
    "label_figures",
    "scheme_identity",
    "standard_identity",
]
