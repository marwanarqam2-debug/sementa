"""Certification history: traceability from scheme to label and back.

Reports say what stands now; history answers the question asked
after something goes wrong. A buyer finds blue labels on seed that
germinates at sixty percent -- which decision awarded that class,
on which field walk and bench test, checked by whom, and was it
appealed? Or the other way round: an inspector is found to have
walked the wrong fields all season -- which applications, decisions,
certificates, and label ranges rest on their inspections, and which
of those labels already went out the door?

Seven traces walk the same chain from seven starting points: scheme,
application, inspection, lab test, decision, label batch, and
appeal. Every trace is read-only and built from the recorded
evidence, decisions, labels, and appeals, never from current
standing arithmetic alone, so a retired scheme, superseded
inspection, overturned decision, or voided label batch still traces.

Reading the traces honestly:

- Evidence verdicts are read off their snapshotted standards, as
  recorded; a trace never re-judges last season's crop against
  today's scheme table.
- Money is integer cents and label kilograms multiply counts by the
  batch's recorded package size, so a decision trace reconciles
  with its label summary.
- Timelines order dated facts as recorded; an event with no date
  yet (an unsubmitted application, an unresolved appeal) is absent
  from the timeline and present in its register rows, never dated
  by invention.
- Unknown ids raise through the core getters, like every other
  certification lookup.
"""

import datetime

from sementa import certification, declarations, validation
from sementa.store import Store


def _scheme_row(scheme: certification.CertScheme) -> dict[str, object]:
    """One scheme compactly: identity, fees, and standing."""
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


def _standard_row(standard: certification.ClassStandard) -> dict[str, object]:
    """One class standard whole, both bars stated."""
    return {
        "standard_id": standard.id,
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


def _application_row(store: Store, application: certification.CertApplication) -> dict[str, object]:
    """One application with scheme, evidence, and decision standing."""
    return {
        **certification.application_row(store, application),
        "area_hectares": application.area_hectares,
        "field_location": application.field_location,
        "status_reason": application.status_reason,
    }


def _inspection_row(inspection: certification.FieldInspection) -> dict[str, object]:
    """One inspection flat, figures beside their snapshotted bar."""
    return {
        "inspection_id": inspection.id,
        "inspection_code": inspection.code,
        "application_id": inspection.application_id,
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
        "failure_reasons": inspection.failure_reasons,
        "verified_by": inspection.verified_by or None,
        "verified_date": (
            inspection.verified_date.isoformat() if inspection.verified_date else None
        ),
        "status": inspection.status,
        "status_reason": inspection.status_reason,
    }


def _lab_test_row(lab_test: certification.LabTest) -> dict[str, object]:
    """One lab test flat, triad beside its snapshotted bar."""
    return {
        "lab_test_id": lab_test.id,
        "lab_test_code": lab_test.code,
        "application_id": lab_test.application_id,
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
        "weed_seeds_per_kg": lab_test.weed_seeds_per_kg,
        "max_weed_seeds_per_kg": lab_test.max_weed_seeds_per_kg,
        "verdict": lab_test.verdict,
        "failure_reasons": lab_test.failure_reasons,
        "verified_by": lab_test.verified_by or None,
        "verified_date": (lab_test.verified_date.isoformat() if lab_test.verified_date else None),
        "status": lab_test.status,
        "status_reason": lab_test.status_reason,
    }


def _decision_row(store: Store, decision: certification.CertDecision) -> dict[str, object]:
    """One decision with its labels and appeals counted."""
    batches = certification.decision_labels(store, decision.id)
    appeals = certification.decision_appeals(store, decision.id)
    return {
        "decision_id": decision.id,
        "decision_code": decision.code,
        "application_id": decision.application_id,
        "decision": decision.decision,
        "awarded_class": decision.awarded_class,
        "favourable": decision.favourable,
        "decided_by": decision.decided_by,
        "checked_by": decision.checked_by,
        "decision_date": decision.decision_date.isoformat(),
        "expiry_date": decision.expiry_date.isoformat() if decision.expiry_date else None,
        "certificate_number": decision.certificate_number,
        "rationale": decision.rationale,
        "status": decision.status,
        "status_reason": decision.status_reason,
        "label_batches": len(batches),
        "labels_issued": sum(row.issued_count for row in batches),
        "labels_remaining": sum(row.remaining_count for row in batches),
        "appeals": len(appeals),
        "open_appeals": sum(1 for row in appeals if row.open),
    }


def _label_row(batch: certification.LabelBatch) -> dict[str, object]:
    """One label batch whole: range, counts, covered kilograms."""
    return {
        "label_batch_id": batch.id,
        "label_batch_code": batch.code,
        "decision_id": batch.decision_id,
        "application_id": batch.application_id,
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


def _appeal_row(appeal: certification.CertAppeal) -> dict[str, object]:
    """One appeal whole: grounds, reviewer, resolution."""
    return {
        "appeal_id": appeal.id,
        "appeal_code": appeal.code,
        "decision_id": appeal.decision_id,
        "application_id": appeal.application_id,
        "appellant": appeal.appellant,
        "grounds": appeal.grounds,
        "lodged_date": appeal.lodged_date.isoformat(),
        "reviewer": appeal.reviewer or None,
        "resolution": appeal.resolution or None,
        "resolved_date": appeal.resolved_date.isoformat() if appeal.resolved_date else None,
        "status": appeal.status,
        "status_reason": appeal.status_reason,
        "open": appeal.open,
    }


def _event(
    events: list[tuple[datetime.date, int, dict[str, object]]],
    when: datetime.date | None,
    kind: str,
    code: str,
    detail: str,
) -> None:
    """Append one dated fact; undated facts stay out of timelines."""
    if when is None:
        return
    events.append(
        (
            when,
            len(events),
            {"date": when.isoformat(), "event": kind, "code": code, "detail": detail},
        )
    )


def _application_events(
    store: Store,
    events: list[tuple[datetime.date, int, dict[str, object]]],
    application: certification.CertApplication,
) -> None:
    """Sown, submitted, evidenced, decided, labelled, appealed."""
    _event(events, application.sowing_date, "crop_sown", application.code, application.crop_name)
    _event(
        events,
        application.submitted_date,
        "application_submitted",
        application.code,
        f"requested {application.requested_class}",
    )
    for inspection in certification.application_inspections(store, application.id):
        _event(
            events,
            inspection.inspection_date,
            "field_inspected",
            inspection.code,
            f"{inspection.verdict} by {inspection.inspector}",
        )
        _event(
            events,
            inspection.verified_date,
            "inspection_verified",
            inspection.code,
            f"verified by {inspection.verified_by}",
        )
    for lab_test in certification.application_lab_tests(store, application.id):
        _event(
            events,
            lab_test.test_date,
            "lab_tested",
            lab_test.code,
            f"{lab_test.verdict} germination {lab_test.germination_percent:g}%",
        )
        _event(
            events,
            lab_test.verified_date,
            "lab_test_verified",
            lab_test.code,
            f"verified by {lab_test.verified_by}",
        )
    for decision in certification.application_decisions(store, application.id):
        _event(
            events,
            decision.decision_date,
            "decision_taken",
            decision.code,
            decision.decision + (f" {decision.awarded_class}" if decision.awarded_class else ""),
        )
    for batch in certification.application_labels(store, application.id):
        _event(
            events,
            batch.issued_date,
            "labels_issued",
            batch.code,
            f"{batch.issued_count} {batch.label_colour} labels"
            f" serials {batch.serial_start}-{batch.serial_end}",
        )
    for appeal in certification.application_appeals(store, application.id):
        _event(
            events,
            appeal.lodged_date,
            "appeal_lodged",
            appeal.code,
            f"by {appeal.appellant}",
        )
        _event(
            events,
            appeal.resolved_date,
            "appeal_resolved",
            appeal.code,
            appeal.status,
        )


def _timeline(
    events: list[tuple[datetime.date, int, dict[str, object]]],
) -> list[dict[str, object]]:
    """Dated facts oldest first, recording order breaking ties."""
    return [event for _when, _seq, event in sorted(events, key=lambda item: (item[0], item[1]))]


def scheme_trace(
    store: Store, scheme_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One scheme whole: standards, applications, outcomes, labels.

    The authority-audit question in one answer -- what bar each
    class set, which applications were judged under it, what they
    were awarded, and what label stock and fees followed. Outcome
    counts divide by standing decisions under the scheme, stated
    beside them; superseded decisions are counted separately as
    history. A suspended or retired scheme traces exactly like an
    active one.
    """
    as_of = validation.resolve_today(today)
    scheme = certification.get_scheme(store, scheme_id)
    standards = certification.scheme_standards(store, scheme_id)
    applications = certification.scheme_applications(store, scheme_id)
    application_ids = {row.id for row in applications}
    decisions = [
        row
        for row in certification.list_decisions(store, limit=10000)
        if row.application_id in application_ids
    ]
    standing = [row for row in decisions if row.status in ("issued", "appealed")]
    labels = [
        row
        for row in certification.list_label_batches(store, limit=10000)
        if row.application_id in application_ids
    ]
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    for application in applications:
        _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "scheme": _scheme_row(scheme),
        "standards": [_standard_row(row) for row in standards],
        "applications": [_application_row(store, row) for row in applications],
        "decisions": [_decision_row(store, row) for row in decisions],
        "label_batches": [_label_row(row) for row in labels],
        "denominators": {
            "applications": len(applications),
            "standing_decisions": len(standing),
            "superseded_decisions": len(decisions) - len(standing),
        },
        "certified": sum(1 for row in standing if row.decision == "certify"),
        "downgraded": sum(1 for row in standing if row.decision == "downgrade"),
        "rejected": sum(1 for row in standing if row.decision == "reject"),
        "application_fees_cents": sum(row.fee_cents for row in applications),
        "label_fees_cents": sum(row.fee_cents for row in labels),
        "labels_remaining": sum(row.remaining_count for row in labels),
        "timeline": _timeline(events),
    }


def application_trace(
    store: Store, application_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One application whole: evidence to decision to labels to appeal.

    The file a buyer, applicant, or auditor asks for: the scheme
    and standard it was judged under, every inspection and lab
    test including superseded reruns with their reasons, every
    decision including an overturned one, every label batch with
    its serial range, and every appeal. The reading names where
    the file stands today in one sentence, priority stated: open
    appeal first, then standing decision, then missing evidence,
    then the clock.
    """
    as_of = validation.resolve_today(today)
    application = certification.get_application(store, application_id)
    scheme = certification.get_scheme(store, application.scheme_id)
    standard = certification.standard_for(store, application.scheme_id, application.requested_class)
    inspections = certification.application_inspections(store, application_id)
    lab_tests = certification.application_lab_tests(store, application_id)
    decisions = certification.application_decisions(store, application_id)
    labels = certification.application_labels(store, application_id)
    appeals = certification.application_appeals(store, application_id)
    standing = certification.standing_decision(store, application_id)
    open_appeals = [row for row in appeals if row.open]
    verified_inspection = certification.latest_verified_inspection(store, application_id)
    verified_lab = certification.latest_verified_lab_test(store, application_id)
    if open_appeals:
        reading = (
            f"decision {standing.code if standing else ''} frozen under open"
            f" appeal {open_appeals[-1].code}; no labels issue until it resolves"
        )
    elif standing is not None and standing.favourable:
        counts = certification.label_counts(store, application_id)
        reading = (
            f"{standing.decision} as {standing.awarded_class} on certificate"
            f" {standing.certificate_number}; {counts['remaining']} label(s)"
            f" remaining, expiry {standing.expiry_date}"
        )
    elif standing is not None:
        reading = f"rejected by decision {standing.code}: {standing.rationale}"
    elif application.status in ("withdrawn", "expired"):
        reading = f"{application.status}: {application.status_reason}"
    elif verified_inspection is None or verified_lab is None:
        missing = []
        if verified_inspection is None:
            missing.append("verified field inspection")
        if verified_lab is None:
            missing.append("verified lab test")
        reading = (
            f"open, owing {' and '.join(missing)};" f" decision due {application.decision_due_date}"
        )
    else:
        reading = (
            "evidence complete and verified; a decider and a second-person"
            f" checker are owed by {application.decision_due_date}"
        )
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "application": _application_row(store, application),
        "scheme": _scheme_row(scheme),
        "requested_standard": _standard_row(standard),
        "inspections": [_inspection_row(row) for row in inspections],
        "lab_tests": [_lab_test_row(row) for row in lab_tests],
        "decisions": [_decision_row(store, row) for row in decisions],
        "label_batches": [_label_row(row) for row in labels],
        "appeals": [_appeal_row(row) for row in appeals],
        "label_counts": certification.label_counts(store, application_id),
        "labelled_kg": certification.labelled_kg(store, application_id),
        "timeline": _timeline(events),
        "reading": reading,
    }


def inspection_trace(
    store: Store, inspection_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One field walk and everything that rests on it.

    The recall question for a single inspection: the application
    and crop it judged, the standard snapshot it was judged
    against, whether it is the verified evidence of record or a
    superseded rerun, and the decisions and label batches on the
    same file that a wrong walk would put in doubt. Sibling
    inspections are listed so a rerun's replacement is one glance
    away.
    """
    as_of = validation.resolve_today(today)
    inspection = certification.get_inspection(store, inspection_id)
    application = certification.get_application(store, inspection.application_id)
    latest = certification.latest_verified_inspection(store, application.id)
    decisions = certification.application_decisions(store, application.id)
    labels = certification.application_labels(store, application.id)
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "inspection": _inspection_row(inspection),
        "application": _application_row(store, application),
        "is_latest_verified": latest is not None and latest.id == inspection.id,
        "sibling_inspections": [
            _inspection_row(row)
            for row in certification.application_inspections(store, application.id)
            if row.id != inspection.id
        ],
        "decisions_on_file": [_decision_row(store, row) for row in decisions],
        "label_batches_on_file": [_label_row(row) for row in labels],
        "labels_remaining_on_file": sum(row.remaining_count for row in labels),
        "labels_used_on_file": sum(row.used_count for row in labels),
        "timeline": _timeline(events),
        "reading": (
            f"inspection {inspection.code} {inspection.verdict} for"
            f" {application.code} ({inspection.status})"
            + (
                "; it is the verified field evidence of record"
                if latest is not None and latest.id == inspection.id
                else "; it is not the current verified evidence"
            )
        ),
    }


def lab_test_trace(
    store: Store, lab_test_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One bench test and everything that rests on it.

    The sample-mislabel question: which application the sample
    claimed to describe, the analyst and laboratory behind the
    figures, the snapshotted floors they were judged against,
    whether this test is the verified evidence of record, and the
    decisions and labels a wrong sample would put in doubt.
    Sibling tests show the rerun that replaced it, if any.
    """
    as_of = validation.resolve_today(today)
    lab_test = certification.get_lab_test(store, lab_test_id)
    application = certification.get_application(store, lab_test.application_id)
    latest = certification.latest_verified_lab_test(store, application.id)
    decisions = certification.application_decisions(store, application.id)
    labels = certification.application_labels(store, application.id)
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "lab_test": _lab_test_row(lab_test),
        "application": _application_row(store, application),
        "is_latest_verified": latest is not None and latest.id == lab_test.id,
        "sibling_lab_tests": [
            _lab_test_row(row)
            for row in certification.application_lab_tests(store, application.id)
            if row.id != lab_test.id
        ],
        "decisions_on_file": [_decision_row(store, row) for row in decisions],
        "label_batches_on_file": [_label_row(row) for row in labels],
        "labels_remaining_on_file": sum(row.remaining_count for row in labels),
        "labels_used_on_file": sum(row.used_count for row in labels),
        "timeline": _timeline(events),
        "reading": (
            f"lab test {lab_test.code} {lab_test.verdict} for"
            f" {application.code} ({lab_test.status}), germination"
            f" {lab_test.germination_percent:g}% against a"
            f" {lab_test.min_germination_percent:g}% floor"
        ),
    }


def decision_trace(
    store: Store, decision_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One decision whole: evidence, checker, labels, appeals.

    The certificate question: what was asked, what the latest
    verified evidence said against both the requested and awarded
    standards, who decided and who checked, which serial ranges
    issued against it and how many labels survive, and whether an
    appeal froze, upheld, or overturned it. Re-judging uses the
    gate's own evaluate_against_class on current verified
    evidence, named as current, so a later rerun is visible rather
    than silently rewriting the decision's basis.
    """
    as_of = validation.resolve_today(today)
    decision = certification.get_decision(store, decision_id)
    application = certification.get_application(store, decision.application_id)
    inspection = certification.latest_verified_inspection(store, application.id)
    lab_test = certification.latest_verified_lab_test(store, application.id)
    requested_failures: list[str] | None = None
    awarded_failures: list[str] | None = None
    if inspection is not None and lab_test is not None:
        requested_failures = certification.evaluate_against_class(
            store, application, application.requested_class, inspection, lab_test
        )
        if decision.awarded_class is not None:
            awarded_failures = certification.evaluate_against_class(
                store, application, decision.awarded_class, inspection, lab_test
            )
    labels = certification.decision_labels(store, decision_id)
    appeals = certification.decision_appeals(store, decision_id)
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "decision": _decision_row(store, decision),
        "application": _application_row(store, application),
        "latest_verified_inspection": (_inspection_row(inspection) if inspection else None),
        "latest_verified_lab_test": _lab_test_row(lab_test) if lab_test else None,
        "current_evidence_failures_at_requested": requested_failures,
        "current_evidence_failures_at_awarded": awarded_failures,
        "label_batches": [_label_row(row) for row in labels],
        "appeals": [_appeal_row(row) for row in appeals],
        "appeal_window_days": declarations.CERT_APPEAL_WINDOW_DAYS,
        "appeal_deadline": (
            decision.decision_date + datetime.timedelta(days=declarations.CERT_APPEAL_WINDOW_DAYS)
        ).isoformat(),
        "timeline": _timeline(events),
        "reading": (
            f"decision {decision.code}: {decision.decision}"
            + (f" {decision.awarded_class}" if decision.awarded_class else "")
            + f" by {decision.decided_by}, checked by {decision.checked_by},"
            f" standing {decision.status};"
            f" {sum(row.remaining_count for row in labels)} label(s) remaining"
        ),
    }


def label_batch_trace(
    store: Store, label_batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One serial range whole: certificate, seed, and counts.

    The label found in the field, traced home: which decision and
    certificate the range issued against, which application and
    declared quantity stand behind it, how much of the range was
    voided or used and how much seed the surviving labels cover,
    and whether an appeal ever froze or voided the batch. Sibling
    batches on the same decision show the full print history.
    """
    as_of = validation.resolve_today(today)
    batch = certification.get_label_batch(store, label_batch_id)
    decision = certification.get_decision(store, batch.decision_id)
    application = certification.get_application(store, batch.application_id)
    appeals = certification.decision_appeals(store, decision.id)
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "label_batch": _label_row(batch),
        "decision": _decision_row(store, decision),
        "application": _application_row(store, application),
        "sibling_batches": [
            _label_row(row)
            for row in certification.decision_labels(store, decision.id)
            if row.id != batch.id
        ],
        "appeals_on_decision": [_appeal_row(row) for row in appeals],
        "declared_quantity_kg": application.declared_quantity_kg,
        "labelled_kg_all_batches": certification.labelled_kg(store, application.id),
        "timeline": _timeline(events),
        "reading": (
            f"{batch.label_colour} serials {batch.serial_start}-{batch.serial_end}"
            f" ({batch.seed_class}) against certificate"
            f" {decision.certificate_number}: {batch.remaining_count} of"
            f" {batch.issued_count} label(s) remaining, batch {batch.status}"
        ),
    }


def appeal_trace(
    store: Store, appeal_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One appeal whole: challenged decision, freeze, consequence.

    The grievance file: who challenged which decision on what
    grounds, whether the lodged date sat inside the appeal window,
    who reviewed it (never the decider or checker), how long
    labels stayed frozen, and what resolution did -- upheld and
    the decision stands, overturned and the decision is superseded
    with remaining labels voided and the application reopened, or
    withdrawn and the freeze simply lifts.
    """
    as_of = validation.resolve_today(today)
    appeal = certification.get_appeal(store, appeal_id)
    decision = certification.get_decision(store, appeal.decision_id)
    application = certification.get_application(store, appeal.application_id)
    labels = certification.decision_labels(store, decision.id)
    lodged_after = (appeal.lodged_date - decision.decision_date).days
    frozen_days = (
        (appeal.resolved_date - appeal.lodged_date).days
        if appeal.resolved_date is not None
        else (as_of - appeal.lodged_date).days
    )
    events: list[tuple[datetime.date, int, dict[str, object]]] = []
    _application_events(store, events, application)
    return {
        "as_of": as_of.isoformat(),
        "appeal": _appeal_row(appeal),
        "decision": _decision_row(store, decision),
        "application": _application_row(store, application),
        "label_batches_on_decision": [_label_row(row) for row in labels],
        "lodged_after_decision_days": lodged_after,
        "appeal_window_days": declarations.CERT_APPEAL_WINDOW_DAYS,
        "lodged_inside_window": lodged_after <= declarations.CERT_APPEAL_WINDOW_DAYS,
        "labels_frozen_or_voided": sum(row.remaining_count + row.voided_count for row in labels),
        "frozen_days": frozen_days,
        "review_window_days": declarations.CERT_APPEAL_REVIEW_DAYS,
        "timeline": _timeline(events),
        "reading": (
            f"appeal {appeal.code} by {appeal.appellant} against decision"
            f" {decision.code}: {appeal.status}, lodged {lodged_after} day(s)"
            f" after the decision, labels frozen {frozen_days} day(s)"
            + (" and counting" if appeal.open else "")
        ),
    }


__all__ = [
    "appeal_trace",
    "application_trace",
    "decision_trace",
    "inspection_trace",
    "lab_test_trace",
    "label_batch_trace",
    "scheme_trace",
]
