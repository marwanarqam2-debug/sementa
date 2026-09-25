"""Certification depth: briefings, application quality, previews.

The reports count; this module judges. A briefing translates the
certification position into sentences a manager can repeat in a
meeting, with the next action named. Application quality grades
how well an open claim stands -- evidence verified, passing,
fresh, decision in date -- because seed certified on stale or
unchecked evidence is a quality decision made by neglect.
Previews rehearse the gated moves: taking a decision, issuing
labels, lodging an appeal, judging stated figures against a
class standard, naming every blocker before the curator commits
to the attempt.

Quality grading in practice:

- Grade open applications: submitted and in progress. A decided
  application is history, and grading history teaches nothing --
  though application_quality still answers for one, noting its
  standing.
- Missing verified evidence costs most, because a decision
  without it is borrowed confidence.
- Failed field and laboratory evidence cost separately: one
  wants roguing or isolation, the other cleaning or drying, and
  merging them hides which remedy the lot is waiting for.
- A preview rehearses with the operation's own blockers: ready
  in preview and refused in earnest is a bug, not an opinion.
"""

import datetime

from sementa import (
    certification,
    certification_guidance,
    certification_reports,
    declarations,
    guidance,
    validation,
)
from sementa.certification_notes import method_notes
from sementa.store import Store

# Guidance words live in certification_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = certification_guidance.checklist
glossary = certification_guidance.glossary
frequently_asked = certification_guidance.frequently_asked


def _certification_reading(
    overdue: int, appeals_overdue: int, unverified: int, failed: int, awaiting: int
) -> str:
    """The one-sentence version of the certification position."""
    if not (overdue or appeals_overdue or unverified or failed or awaiting):
        return (
            "no decision overdue, no appeal waiting, no evidence"
            " unverified or failed; certification is current"
        )
    if overdue:
        return (
            f"{overdue} application(s) are past their decision due"
            " date; decide them before the sowing season decides"
            " for you"
        )
    if appeals_overdue:
        return (
            f"{appeals_overdue} appeal(s) are past the review"
            " window with labels frozen; review them before the"
            " seed misses its market"
        )
    if unverified:
        return (
            f"{unverified} evidence record(s) await verification;"
            " no decision can lean on them until a second person"
            " checks the figures"
        )
    if failed:
        return (
            f"{failed} verified evidence record(s) failed their"
            " standard; downgrade, clean, rogue, or reject -- but"
            " decide on the evidence as it stands"
        )
    return (
        f"{awaiting} application(s) await field or laboratory"
        " evidence; walk the fields and chase the bench while"
        " the crop still shows its off-types"
    )


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The certification position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue = certification_reports.overdue_decisions(store, today=as_of)
    appeals_overdue = certification_reports.overdue_appeals(store, today=as_of)
    unverified = certification_reports.unverified_evidence(store, today=as_of)
    failed = certification_reports.failed_inspections(
        store
    ) + certification_reports.failed_lab_tests(store)
    awaiting = certification_reports.awaiting_inspection(
        store, today=as_of
    ) + certification_reports.awaiting_lab_test(store, today=as_of)
    dashboard = certification_reports.certification_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _certification_reading(
            len(overdue), len(appeals_overdue), len(unverified), len(failed), len(awaiting)
        ),
        "overdue_decisions": overdue,
        "overdue_appeals": appeals_overdue,
        "unverified_evidence": len(unverified),
        "failed_evidence": len(failed),
        "awaiting_evidence": len(awaiting),
        "census": dashboard["census"],
        "decision_outcomes": dashboard["decision_outcomes"],
        "label_summary": dashboard["label_summary"],
        "fee_summary": dashboard["fee_summary"],
    }


def application_briefing(
    store: Store, application_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One application's standing, with a plain-language reading."""
    as_of = validation.resolve_today(today)
    summary = certification_reports.application_summary(store, application_id, today=as_of)
    application = certification.get_application(store, application_id)
    inspection = certification.latest_verified_inspection(store, application_id)
    lab_test = certification.latest_verified_lab_test(store, application_id)
    decision = certification.standing_decision(store, application_id)
    if decision is not None and decision.status == "appealed":
        reading = (
            f"decision {decision.code} ({decision.decision}) is under"
            " appeal; labels are frozen until review resolves it"
        )
    elif decision is not None and decision.favourable:
        counts = certification.label_counts(store, application_id)
        reading = (
            f"certified {decision.awarded_class} under certificate"
            f" {decision.certificate_number} to {decision.expiry_date};"
            f" {counts['remaining']} label(s) remain of {counts['issued']} issued"
        )
    elif decision is not None:
        reading = f"rejected by decision {decision.code}: {decision.rationale}"
    elif inspection is None and lab_test is None:
        reading = (
            f"no verified evidence yet for {application.crop_name}"
            f" {application.variety_name}; walk the field and sample"
            " the lot before the crop stops showing its faults"
        )
    elif inspection is None:
        reading = "laboratory evidence stands; the field inspection is still owed"
    elif lab_test is None:
        reading = "field evidence stands; the laboratory test is still owed"
    elif inspection.passed and lab_test.passed:
        reading = (
            f"evidence passes the {application.requested_class} standard;"
            " the application awaits only its decision and checker"
        )
    else:
        failures = "; ".join(
            item for item in (inspection.failure_reasons, lab_test.failure_reasons) if item
        )
        reading = (
            f"evidence fails the {application.requested_class} standard:"
            f" {failures}; downgrade if a lower class passes, else reject"
        )
    return {**summary, "reading": reading}


def application_quality(
    store: Store, application_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one application still owed an ending."""
    as_of = validation.resolve_today(today)
    application = certification.get_application(store, application_id)
    inspection = certification.latest_verified_inspection(store, application_id)
    lab_test = certification.latest_verified_lab_test(store, application_id)
    unverified = [
        row
        for row in certification.application_inspections(store, application_id)
        if row.status == "recorded"
    ] + [
        row
        for row in certification.application_lab_tests(store, application_id)
        if row.status == "recorded"
    ]
    grade = guidance.Deductions()
    grade.note(
        f"application is {application.status}; grading is for the record",
        when=not application.open,
    )
    grade.deduct_all(
        (
            (
                25.0,
                "no verified field inspection; the crop's purity is asserted, not seen",
                application.open and inspection is None,
            ),
            (
                25.0,
                "no verified laboratory test; purity and germination are asserted, not measured",
                application.open and lab_test is None,
            ),
            (
                15.0,
                f"field inspection failed: {inspection.failure_reasons if inspection else ''}",
                inspection is not None and not inspection.passed,
            ),
            (
                15.0,
                f"laboratory test failed: {lab_test.failure_reasons if lab_test else ''}",
                lab_test is not None and not lab_test.passed,
            ),
        )
    )
    stale_days = declarations.CERT_EVIDENCE_STALE_DAYS
    grade.deduct_all(
        (
            (
                10.0,
                f"verified inspection older than {stale_days} days; last season's"
                " field does not certify this season's lot",
                inspection is not None and (as_of - inspection.inspection_date).days > stale_days,
            ),
            (
                10.0,
                f"verified lab test older than {stale_days} days; germination"
                " moves in store, retest before deciding",
                lab_test is not None and (as_of - lab_test.test_date).days > stale_days,
            ),
            (
                15.0,
                f"decision overdue since {application.decision_due_date};"
                " a late yes costs a sowing season like a no",
                application.open
                and application.decision_due_date is not None
                and application.decision_due_date < as_of,
            ),
            (
                5.0,
                f"{len(unverified)} evidence record(s) awaiting verification",
                bool(unverified),
            ),
            (
                5.0,
                "no field location recorded; an inspector cannot walk a field" " nobody can find",
                application.open and not application.field_location,
            ),
            (
                5.0,
                "no declared quantity; labels cannot be capped against seed"
                " that was never weighed",
                application.open and application.declared_quantity_kg <= 0,
            ),
            (
                5.0,
                "no notes; parent seed source and field history unrecorded",
                not application.notes,
            ),
        )
    )
    return grade.payload(
        "application_code",
        application.code,
        status=application.status,
        requested_class=application.requested_class,
        crop_name=application.crop_name,
        variety_name=application.variety_name,
        latest_inspection_verdict=inspection.verdict if inspection else None,
        latest_lab_test_verdict=lab_test.verdict if lab_test else None,
        decision_due_date=(
            application.decision_due_date.isoformat() if application.decision_due_date else None
        ),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every open application graded, worst first: the call list."""
    open_applications = [
        row
        for row in certification.list_applications(store, limit=10000)
        if row.status in ("submitted", "in_progress")
    ]
    return guidance.portfolio(store, open_applications, application_quality, today=today)


def decision_preview(
    store: Store,
    application_id: int,
    *,
    decision: str = "certify",
    awarded_class: str | None = None,
) -> dict[str, object]:
    """Whether a decision would stand, every gate rehearsed."""
    application = certification.get_application(store, application_id)
    blockers = certification.decision_blockers(
        store, application_id, decision=decision, awarded_class=awarded_class
    )
    inspection = certification.latest_verified_inspection(store, application_id)
    lab_test = certification.latest_verified_lab_test(store, application_id)
    return {
        "application_code": application.code,
        "application_status": application.status,
        "requested_class": application.requested_class,
        "decision": decision,
        "awarded_class": awarded_class,
        "latest_inspection_code": inspection.code if inspection else None,
        "latest_inspection_verdict": inspection.verdict if inspection else None,
        "latest_lab_test_code": lab_test.code if lab_test else None,
        "latest_lab_test_verdict": lab_test.verdict if lab_test else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def label_preview(
    store: Store,
    decision_id: int,
    *,
    issued_count: int = 0,
    package_size_kg: float = 0.0,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether labels would issue, quantity and expiry judged."""
    as_of = validation.resolve_today(today)
    decision = certification.get_decision(store, decision_id)
    application = certification.get_application(store, decision.application_id)
    blockers: list[str] = []
    if not decision.favourable:
        blockers.append(f"decision {decision.code} is a rejection; no labels follow")
    if decision.status != "issued":
        blockers.append(f"decision {decision.code} is {decision.status}; labels are frozen")
    if decision.expiry_date is not None and as_of > decision.expiry_date:
        blockers.append(f"certificate {decision.certificate_number} expired {decision.expiry_date}")
    already = certification.labelled_kg(store, application.id)
    proposed = already + round(issued_count * package_size_kg, 2)
    if package_size_kg > 0 and proposed > application.declared_quantity_kg:
        blockers.append(
            f"labels would cover {proposed:g} kg against"
            f" {application.declared_quantity_kg:g} kg declared"
        )
    scheme = certification.get_scheme(store, application.scheme_id)
    return {
        "decision_code": decision.code,
        "application_code": application.code,
        "awarded_class": decision.awarded_class,
        "certificate_number": decision.certificate_number,
        "expiry_date": decision.expiry_date.isoformat() if decision.expiry_date else None,
        "declared_quantity_kg": application.declared_quantity_kg,
        "already_labelled_kg": already,
        "proposed_labelled_kg": proposed,
        "fee_cents": issued_count * scheme.label_fee_cents,
        "ready": not blockers,
        "blockers": blockers,
    }


def appeal_preview(
    store: Store, decision_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether an appeal would lodge inside its window."""
    as_of = validation.resolve_today(today)
    decision = certification.get_decision(store, decision_id)
    deadline = decision.decision_date + datetime.timedelta(
        days=declarations.CERT_APPEAL_WINDOW_DAYS
    )
    blockers: list[str] = []
    if decision.status != "issued":
        blockers.append(
            f"decision {decision.code} is {decision.status};"
            " only a standing decision can be appealed"
        )
    if as_of > deadline:
        blockers.append(f"appeal window closed {deadline}; the decision is final")
    return {
        "decision_code": decision.code,
        "decision": decision.decision,
        "decision_date": decision.decision_date.isoformat(),
        "appeal_deadline": deadline.isoformat(),
        "days_to_deadline": (deadline - as_of).days,
        "ready": not blockers,
        "blockers": blockers,
    }


def standards_preview(
    store: Store,
    *,
    scheme_id: int,
    seed_class: str = "certified",
    isolation_distance_m: float | None = None,
    off_types_per_10000: float | None = None,
    weeds_per_m2: float | None = None,
    disease_percent: float | None = None,
    purity_percent: float | None = None,
    germination_percent: float | None = None,
    moisture_percent: float | None = None,
    other_seed_percent: float | None = None,
    weed_seeds_per_kg: int | None = None,
) -> dict[str, object]:
    """Stated figures judged against one class standard, unrecorded.

    Shares the failure logic with inspection and lab recording,
    so a preview that says pass and a record that fails is a bug
    in one of them, never an opinion. Unstated figures are named
    as unmeasured, never judged as zero.
    """
    standard = certification.standard_for(store, scheme_id, seed_class)
    field_values: dict[str, float | None] = {
        "isolation_distance_m": isolation_distance_m,
        "off_types_per_10000": off_types_per_10000,
        "weeds_per_m2": weeds_per_m2,
        "disease_percent": disease_percent,
    }
    lab_values: dict[str, float | int | None] = {
        "purity_percent": purity_percent,
        "germination_percent": germination_percent,
        "moisture_percent": moisture_percent,
        "other_seed_percent": other_seed_percent,
        "weed_seeds_per_kg": weed_seeds_per_kg,
    }
    unmeasured = [name for name, value in {**field_values, **lab_values}.items() if value is None]
    failures: list[str] = []
    if all(value is not None for value in field_values.values()):
        failures += certification.inspection_failures(
            isolation_distance_m=float(isolation_distance_m or 0.0),
            off_types_per_10000=float(off_types_per_10000 or 0.0),
            weeds_per_m2=float(weeds_per_m2 or 0.0),
            disease_percent=float(disease_percent or 0.0),
            min_isolation_m=standard.min_isolation_m,
            max_off_types_per_10000=standard.max_off_types_per_10000,
            max_weeds_per_m2=standard.max_weeds_per_m2,
            max_disease_percent=standard.max_disease_percent,
        )
    if all(value is not None for value in lab_values.values()):
        failures += certification.lab_failures(
            purity_percent=float(purity_percent or 0.0),
            germination_percent=float(germination_percent or 0.0),
            moisture_percent=float(moisture_percent or 0.0),
            other_seed_percent=float(other_seed_percent or 0.0),
            weed_seeds_per_kg=int(weed_seeds_per_kg or 0),
            **certification.standard_lab_bar(standard),
        )
    return {
        "scheme_code": certification.get_scheme(store, scheme_id).code,
        "seed_class": seed_class,
        "label_colour": standard.label_colour,
        "unmeasured": unmeasured,
        "failures": failures,
        "verdict": "incomplete" if unmeasured else "fail" if failures else "pass",
        "ready": not unmeasured and not failures,
        "blockers": failures,
    }


__all__ = [
    "appeal_preview",
    "application_briefing",
    "application_quality",
    "briefing",
    "checklist",
    "decision_preview",
    "frequently_asked",
    "glossary",
    "label_preview",
    "method_notes",
    "portfolio_quality",
    "standards_preview",
]
