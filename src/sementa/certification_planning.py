"""Certification planning: walks, bench runs, dockets, and print ahead.

Reports queue what demands action today and analysis reads the shape
of what already happened; planning argues from the same records
about what to do next -- which fields to walk before their decision
clock runs out, how applications owing a laboratory test batch up,
which recorded evidence to verify first, which complete files a
decider can honestly take and at what class, what labels a standing
certificate can still carry, which certificates lapse inside a
horizon with seed still unlabelled, and which appeals unfreeze the
most seed soonest. Nothing here writes: a plan is a proposal the
gated operations still judge when staff act on it, so a walk list
can name an overdue field and a print plan can name an unlabelled
remainder without refusing anything.

Reading the numbers honestly:

- A file's evidence is its latest *verified* inspection and lab
  test, as everywhere else. A docket built on recorded figures
  would decide on unchecked numbers, so plans say plainly which
  piece is missing instead of borrowing the recorded one.
- Every rate states its denominator. A share divides by the open
  applications, certificates, or cents named beside it; where that
  base is zero the figure is None, never an invented infinity.
- Planning dates may sit in the future -- that is the point of a
  plan -- so due and expiry dates are judged against the stated
  horizon's end, not only against today. Money stays in integer
  cents; kilograms round to two places, as label summaries state
  them.
- People are never invented. A verification plan names who must
  *not* verify (the recorder), a docket names the evidence
  recorders a checker should differ from, and an appeal plan names
  the decider and checker a reviewer must not be; choosing the
  actual person is the manager's, stated in the reading.
"""

import datetime
import math

from sementa import certification, declarations, validation
from sementa.store import Store


def _open_applications(store: Store) -> list[certification.CertApplication]:
    """Submitted or in progress: files still owed an ending."""
    return [
        row
        for row in certification.list_applications(store, limit=10000)
        if row.status in ("submitted", "in_progress")
    ]


def _evidence(
    store: Store, application_id: int
) -> tuple[certification.FieldInspection | None, certification.LabTest | None]:
    return (
        certification.latest_verified_inspection(store, application_id),
        certification.latest_verified_lab_test(store, application_id),
    )


def inspection_walk_plan(
    store: Store,
    *,
    horizon_days: int = 30,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Fields to walk inside the horizon, most overdue first.

    An open application joins the walk list when it has no verified
    field inspection and its decision falls due on or before the
    horizon's last day, or when its latest verified inspection is
    already stale -- last season's walk does not judge this
    season's crop however fresh the lab test is. A recorded but
    unverified inspection is named rather than re-walked: that
    field owes a second person, not another visit. Proposed date
    is the decision due date where one stands, else today; the
    plan does not pretend an overdue file can wait for a tidier
    week. Denominators state open applications and how many
    already carry a verified inspection.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    stale_days = declarations.CERT_EVIDENCE_STALE_DAYS
    rows: list[dict[str, object]] = []
    with_verified = 0
    open_rows = _open_applications(store)
    for application in open_rows:
        inspection, _lab_test = _evidence(store, application.id)
        recorded = [
            row
            for row in certification.application_inspections(store, application.id)
            if row.status == "recorded"
        ]
        if inspection is not None:
            with_verified += 1
            age = (as_of - inspection.inspection_date).days
            if age <= stale_days:
                continue
            reason = "stale_verified_inspection"
            proposed = as_of
        else:
            due = application.decision_due_date
            if due is not None and due > horizon_end:
                continue
            reason = (
                "decision_overdue_without_inspection"
                if due is not None and due < as_of
                else "no_verified_inspection"
            )
            proposed = due if due is not None else as_of
        rows.append(
            {
                "application_id": application.id,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "requested_class": application.requested_class,
                "applicant": application.applicant,
                "field_location": application.field_location,
                "area_hectares": application.area_hectares,
                "reason": reason,
                "proposed_walk_date": proposed.isoformat(),
                "days_to_decision_due": (
                    (application.decision_due_date - as_of).days
                    if application.decision_due_date is not None
                    else None
                ),
                "latest_verified_inspection_code": inspection.code if inspection else None,
                "latest_verified_inspection_age_days": (
                    (as_of - inspection.inspection_date).days if inspection else None
                ),
                "unverified_inspection_codes": [row.code for row in recorded],
                "next_step": (
                    "verify recorded inspection by a second person"
                    if recorded and inspection is None
                    else "walk the field and record an inspection"
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            int(str(row["days_to_decision_due"]))
            if row["days_to_decision_due"] is not None
            else 99999,
            str(row["application_code"]),
        )
    )
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "walk_list": rows,
        "fields_to_walk": len(rows),
        "area_hectares_to_walk": round(sum(float(str(row["area_hectares"])) for row in rows), 2),
        "denominators": {
            "open_applications": len(open_rows),
            "open_with_verified_inspection": with_verified,
            "stale_window_days": stale_days,
        },
        "reading": (
            f"{len(rows)} of {len(open_rows)} open application(s) owe a field"
            f" walk or a verification by {horizon_end};"
            f" {sum(1 for row in rows if str(row['reason']).startswith('decision_overdue'))}"
            " already past their decision date"
        ),
    }


def lab_capacity_plan(
    store: Store,
    *,
    tests_per_run: int = 20,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Applications owing a lab test, batched into bench runs.

    Candidates are open applications with no verified lab test,
    oldest submission first, because a harvested sample in a warm
    store loses germination while it waits. A recorded but
    unverified test is counted separately -- that file owes a
    checker, not bench space -- and leaves the candidate list.
    Runs are arithmetic, not promises: candidates split by the
    stated run size, the last run's spare places stated, and the
    scheme lab fees the candidates would carry summed in cents
    from each application's own scheme. Denominators state open
    applications and how many already carry a verified test.
    """
    capacity = validation.require_int("tests_per_run", tests_per_run, minimum=1, maximum=10000)
    as_of = validation.resolve_today(today)
    schemes = {row.id: row for row in certification.list_schemes(store, limit=10000)}
    candidates: list[dict[str, object]] = []
    awaiting_verification: list[str] = []
    with_verified = 0
    open_rows = _open_applications(store)
    for application in open_rows:
        _inspection, lab_test = _evidence(store, application.id)
        if lab_test is not None:
            with_verified += 1
            continue
        recorded = [
            row
            for row in certification.application_lab_tests(store, application.id)
            if row.status == "recorded"
        ]
        if recorded:
            awaiting_verification.append(application.code)
            continue
        candidates.append(
            {
                "application_id": application.id,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "crop_group": application.crop_group,
                "requested_class": application.requested_class,
                "applicant": application.applicant,
                "submitted_date": (
                    application.submitted_date.isoformat() if application.submitted_date else None
                ),
                "waiting_days": (
                    (as_of - application.submitted_date).days
                    if application.submitted_date
                    else None
                ),
                "days_to_decision_due": (
                    (application.decision_due_date - as_of).days
                    if application.decision_due_date is not None
                    else None
                ),
                "lab_fee_cents": schemes[application.scheme_id].lab_fee_cents,
            }
        )
    candidates.sort(
        key=lambda row: (str(row["submitted_date"] or "9999"), str(row["application_code"]))
    )
    runs = math.ceil(len(candidates) / capacity) if candidates else 0
    by_class: dict[str, int] = {}
    for row in candidates:
        by_class[str(row["requested_class"])] = by_class.get(str(row["requested_class"]), 0) + 1
    return {
        "as_of": as_of.isoformat(),
        "tests_per_run": capacity,
        "candidates": candidates,
        "candidate_count": len(candidates),
        "candidates_by_requested_class": by_class,
        "runs_needed": runs,
        "spare_places_in_last_run": runs * capacity - len(candidates) if runs else 0,
        "lab_fees_cents_if_all_tested": sum(int(str(row["lab_fee_cents"])) for row in candidates),
        "awaiting_verification_instead": sorted(awaiting_verification),
        "denominators": {
            "open_applications": len(open_rows),
            "open_with_verified_lab_test": with_verified,
        },
        "reading": (
            f"{len(candidates)} application(s) owe a laboratory test:"
            f" {runs} run(s) of {capacity} clear them, oldest submission"
            f" first; {len(awaiting_verification)} owe a verifier instead"
            " of bench space"
        ),
    }


def verification_queue_plan(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Recorded evidence in verification order, oldest first.

    Only verified evidence carries a decision, so this queue is
    the cheapest unblocking in the building: no field walk, no
    bench run, one second person per row. Rows sort by recorded
    date, name the recorder who must not verify their own work,
    and flag whether the file's other evidence piece already
    stands verified -- verifying that row completes a file and
    puts it on the decider's docket. Age buckets and the recorder
    counts show whether the queue is a backlog or one person's
    unchecked week.
    """
    as_of = validation.resolve_today(today)
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for inspection in certification.list_inspections(store, status="recorded", limit=10000):
        application = applications[inspection.application_id]
        _verified_inspection, lab_test = _evidence(store, application.id)
        rows.append(
            {
                "kind": "field_inspection",
                "code": inspection.code,
                "application_code": application.code,
                "requested_class": application.requested_class,
                "recorded_by": inspection.inspector,
                "must_not_verify": inspection.inspector,
                "recorded_date": inspection.inspection_date.isoformat(),
                "age_days": (as_of - inspection.inspection_date).days,
                "verdict": inspection.verdict,
                "failure_reasons": inspection.failure_reasons,
                "completes_evidence_pair": lab_test is not None,
                "days_to_decision_due": (
                    (application.decision_due_date - as_of).days
                    if application.decision_due_date is not None
                    else None
                ),
            }
        )
    for lab_test in certification.list_lab_tests(store, status="recorded", limit=10000):
        application = applications[lab_test.application_id]
        verified_inspection, _verified_lab = _evidence(store, application.id)
        rows.append(
            {
                "kind": "lab_test",
                "code": lab_test.code,
                "application_code": application.code,
                "requested_class": application.requested_class,
                "recorded_by": lab_test.analyst,
                "must_not_verify": lab_test.analyst,
                "recorded_date": lab_test.test_date.isoformat(),
                "age_days": (as_of - lab_test.test_date).days,
                "verdict": lab_test.verdict,
                "failure_reasons": lab_test.failure_reasons,
                "completes_evidence_pair": verified_inspection is not None,
                "days_to_decision_due": (
                    (application.decision_due_date - as_of).days
                    if application.decision_due_date is not None
                    else None
                ),
            }
        )
    rows.sort(key=lambda row: (str(row["recorded_date"]), str(row["code"])))
    recorders: dict[str, int] = {}
    for row in rows:
        recorders[str(row["recorded_by"])] = recorders.get(str(row["recorded_by"]), 0) + 1
    ages = [int(str(row["age_days"])) for row in rows]
    return {
        "as_of": as_of.isoformat(),
        "queue": rows,
        "queue_length": len(rows),
        "completing_evidence_pairs": sum(1 for row in rows if row["completes_evidence_pair"]),
        "by_recorder": recorders,
        "age_buckets": {
            "0_7_days": sum(1 for age in ages if age <= 7),
            "8_30_days": sum(1 for age in ages if 8 <= age <= 30),
            "over_30_days": sum(1 for age in ages if age > 30),
        },
        "denominators": {
            "recorded_inspections": sum(1 for row in rows if row["kind"] == "field_inspection"),
            "recorded_lab_tests": sum(1 for row in rows if row["kind"] == "lab_test"),
        },
        "reading": (
            f"{len(rows)} recorded evidence row(s) await a second person;"
            f" {sum(1 for row in rows if row['completes_evidence_pair'])}"
            " verification(s) would complete a file for the docket,"
            f" oldest waiting {max(ages) if ages else 0} day(s)"
        ),
    }


def decision_docket_plan(
    store: Store,
    *,
    horizon_days: int = 30,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Complete files a decider can take, honest class stated.

    Open applications with both evidence pieces verified, decision
    due inside the horizon or already past it, most overdue first.
    Each row is rehearsed through the decision gate's own blockers:
    certify-ready where the evidence meets the requested class,
    downgrade-ready naming the highest lower class it honestly
    meets, or reject-only where it meets no class. The evidence
    recorders are named so the checker can be a genuinely second
    pair of eyes. Files still owing evidence are counted in the
    denominators, not silently dropped.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    rows: list[dict[str, object]] = []
    incomplete = 0
    open_rows = _open_applications(store)
    for application in open_rows:
        inspection, lab_test = _evidence(store, application.id)
        if inspection is None or lab_test is None:
            incomplete += 1
            continue
        due = application.decision_due_date
        if due is not None and due > horizon_end:
            continue
        certify_blockers = certification.decision_blockers(
            store, application.id, decision="certify"
        )
        if not certify_blockers:
            outcome = "certify"
            awarded: str | None = application.requested_class
            blockers: list[str] = []
        else:
            outcome = "reject_only"
            awarded = None
            blockers = certify_blockers
            rank = declarations.CERT_SEED_CLASS_RANK[application.requested_class]
            for lower in declarations.CERT_SEED_CLASSES[rank + 1 :]:
                if not certification.decision_blockers(
                    store, application.id, decision="downgrade", awarded_class=lower
                ):
                    outcome = "downgrade"
                    awarded = lower
                    blockers = []
                    break
        rows.append(
            {
                "application_id": application.id,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "requested_class": application.requested_class,
                "applicant": application.applicant,
                "declared_quantity_kg": application.declared_quantity_kg,
                "decision_due_date": due.isoformat() if due else None,
                "days_to_decision_due": (due - as_of).days if due else None,
                "honest_outcome": outcome,
                "awarded_class_if_taken": awarded,
                "certify_blockers": blockers,
                "inspection_code": inspection.code,
                "inspector": inspection.inspector,
                "lab_test_code": lab_test.code,
                "analyst": lab_test.analyst,
            }
        )
    rows.sort(
        key=lambda row: (
            int(str(row["days_to_decision_due"]))
            if row["days_to_decision_due"] is not None
            else 99999,
            str(row["application_code"]),
        )
    )
    outcomes: dict[str, int] = {}
    for row in rows:
        outcomes[str(row["honest_outcome"])] = outcomes.get(str(row["honest_outcome"]), 0) + 1
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "docket": rows,
        "files_on_docket": len(rows),
        "by_honest_outcome": outcomes,
        "denominators": {
            "open_applications": len(open_rows),
            "open_still_owing_evidence": incomplete,
        },
        "reading": (
            f"{len(rows)} complete file(s) can be decided by {horizon_end}:"
            f" {outcomes.get('certify', 0)} certify at the class asked,"
            f" {outcomes.get('downgrade', 0)} downgrade honestly,"
            f" {outcomes.get('reject_only', 0)} meet no class"
        ),
    }


def label_print_plan(
    store: Store,
    *,
    package_size_kg: float = 25.0,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """What standing certificates can still carry in labels.

    Standing favourable decisions whose certificate has not
    expired, each with declared kilograms minus kilograms surviving
    labels already cover: the remainder is the most seed a new
    serial range may honestly label, split at the stated package
    size into whole labels, a part-package remainder, and the fee
    in cents at the scheme's label rate. Decisions frozen under
    appeal are listed separately with the labels they cannot yet
    issue -- printing those early is how voided ranges happen.
    Soonest expiry first, because a certificate's last month is
    when print decisions stop being postponable.
    """
    size = validation.require_number(
        "package_size_kg", package_size_kg, minimum=0.01, maximum=100000.0
    )
    as_of = validation.resolve_today(today)
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    schemes = {row.id: row for row in certification.list_schemes(store, limit=10000)}
    rows: list[dict[str, object]] = []
    frozen: list[dict[str, object]] = []
    expired = 0
    for decision in certification.list_decisions(store, limit=10000):
        if not decision.favourable or decision.status == "superseded":
            continue
        application = applications[decision.application_id]
        labelled = certification.labelled_kg(store, application.id)
        remainder = round(application.declared_quantity_kg - labelled, 2)
        whole = int(remainder // size) if remainder > 0 else 0
        entry: dict[str, object] = {
            "decision_id": decision.id,
            "decision_code": decision.code,
            "certificate_number": decision.certificate_number,
            "application_code": application.code,
            "awarded_class": decision.awarded_class,
            "label_colour": declarations.CERT_LABEL_COLOURS[
                decision.awarded_class or application.requested_class
            ],
            "expiry_date": decision.expiry_date.isoformat() if decision.expiry_date else None,
            "days_to_expiry": (
                (decision.expiry_date - as_of).days if decision.expiry_date else None
            ),
            "declared_quantity_kg": application.declared_quantity_kg,
            "labelled_kg": labelled,
            "unlabelled_kg": remainder,
            "whole_labels_at_package_size": whole,
            "part_package_remainder_kg": round(remainder - whole * size, 2),
            "label_fee_cents_if_printed": whole * schemes[application.scheme_id].label_fee_cents,
        }
        if decision.status == "appealed":
            frozen.append(entry)
        elif decision.expiry_date is not None and decision.expiry_date < as_of:
            expired += 1
        else:
            rows.append(entry)
    rows.sort(
        key=lambda row: (
            int(str(row["days_to_expiry"])) if row["days_to_expiry"] is not None else 99999,
            str(row["decision_code"]),
        )
    )
    return {
        "as_of": as_of.isoformat(),
        "package_size_kg": size,
        "print_list": rows,
        "certificates_printable": len(rows),
        "whole_labels_possible": sum(int(str(row["whole_labels_at_package_size"])) for row in rows),
        "label_fees_cents_if_all_printed": sum(
            int(str(row["label_fee_cents_if_printed"])) for row in rows
        ),
        "frozen_under_appeal": frozen,
        "denominators": {
            "standing_favourable_decisions": len(rows) + len(frozen) + expired,
            "expired_unprintable": expired,
        },
        "reading": (
            f"{len(rows)} certificate(s) can still take labels:"
            f" {sum(int(str(row['whole_labels_at_package_size'])) for row in rows)}"
            f" whole {size:g} kg label(s) inside declared quantities;"
            f" {len(frozen)} frozen under appeal, {expired} expired"
        ),
    }


def certificate_renewal_plan(
    store: Store,
    *,
    horizon_days: int = 90,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Certificates lapsing inside the horizon, seed at risk stated.

    Standing favourable decisions expiring on or before the
    horizon's last day, already-expired ones included and flagged,
    soonest first. Remaining labels and unlabelled declared
    kilograms state what expiry strands: labels in the drawer
    cannot issue after expiry, and seed never labelled needs a
    fresh decision, not a quiet extension. Whether the appeal
    window is still open travels with each row, because renewing
    paperwork on a decision still challengeable is its own risk.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    standing_favourable = 0
    for decision in certification.list_decisions(store, limit=10000):
        if not decision.favourable or decision.status == "superseded":
            continue
        standing_favourable += 1
        if decision.expiry_date is None or decision.expiry_date > horizon_end:
            continue
        application = applications[decision.application_id]
        counts = certification.label_counts(store, application.id)
        labelled = certification.labelled_kg(store, application.id)
        appeal_deadline = decision.decision_date + datetime.timedelta(
            days=declarations.CERT_APPEAL_WINDOW_DAYS
        )
        rows.append(
            {
                "decision_id": decision.id,
                "decision_code": decision.code,
                "certificate_number": decision.certificate_number,
                "application_code": application.code,
                "crop_name": application.crop_name,
                "variety_name": application.variety_name,
                "awarded_class": decision.awarded_class,
                "status": decision.status,
                "expiry_date": decision.expiry_date.isoformat(),
                "days_to_expiry": (decision.expiry_date - as_of).days,
                "already_expired": decision.expiry_date < as_of,
                "labels_remaining": counts["remaining"],
                "labelled_kg": labelled,
                "unlabelled_declared_kg": round(application.declared_quantity_kg - labelled, 2),
                "appeal_window_open_until": appeal_deadline.isoformat(),
                "appeal_window_still_open": as_of <= appeal_deadline,
            }
        )
    rows.sort(key=lambda row: (int(str(row["days_to_expiry"])), str(row["decision_code"])))
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "renewal_list": rows,
        "certificates_lapsing": len(rows),
        "already_expired": sum(1 for row in rows if row["already_expired"]),
        "labels_stranded_at_expiry": sum(int(str(row["labels_remaining"])) for row in rows),
        "unlabelled_declared_kg_at_risk": round(
            sum(float(str(row["unlabelled_declared_kg"])) for row in rows), 2
        ),
        "denominators": {"standing_favourable_decisions": standing_favourable},
        "reading": (
            f"{len(rows)} of {standing_favourable} standing certificate(s)"
            f" lapse by {horizon_end},"
            f" {sum(1 for row in rows if row['already_expired'])} already"
            " expired; a fresh decision, not an extension, renews them"
        ),
    }


def appeal_review_plan(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Open appeals in review order, frozen seed stated per file.

    Longest-waiting first, because labels stay frozen while an
    appeal waits and delay is a commercial harm measured in the
    remaining labels and kilograms each row carries. The decider
    and checker a reviewer must not be are named; an appeal still
    lodged with no reviewer is flagged as unassigned rather than
    quietly ageing. Days past the review window are judged by
    date against today whatever the status still says.
    """
    as_of = validation.resolve_today(today)
    decisions = {row.id: row for row in certification.list_decisions(store, limit=10000)}
    applications = {row.id: row for row in certification.list_applications(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for appeal in certification.list_appeals(store, limit=10000):
        if not appeal.open:
            continue
        decision = decisions[appeal.decision_id]
        application = applications[appeal.application_id]
        batches = certification.decision_labels(store, decision.id)
        frozen_labels = sum(row.remaining_count for row in batches)
        frozen_kg = round(sum(row.remaining_count * row.package_size_kg for row in batches), 2)
        age = (as_of - appeal.lodged_date).days
        rows.append(
            {
                "appeal_id": appeal.id,
                "appeal_code": appeal.code,
                "decision_code": decision.code,
                "challenged_decision": decision.decision,
                "application_code": application.code,
                "appellant": appeal.appellant,
                "status": appeal.status,
                "reviewer": appeal.reviewer or None,
                "unassigned": appeal.status == "lodged",
                "lodged_date": appeal.lodged_date.isoformat(),
                "age_days": age,
                "days_past_review_window": age - declarations.CERT_APPEAL_REVIEW_DAYS,
                "overdue_for_review": age > declarations.CERT_APPEAL_REVIEW_DAYS,
                "must_not_review": [decision.decided_by, decision.checked_by],
                "labels_frozen": frozen_labels,
                "kg_frozen": frozen_kg,
            }
        )
    rows.sort(key=lambda row: (-int(str(row["age_days"])), str(row["appeal_code"])))
    return {
        "as_of": as_of.isoformat(),
        "review_list": rows,
        "open_appeals": len(rows),
        "unassigned": sum(1 for row in rows if row["unassigned"]),
        "overdue_for_review": sum(1 for row in rows if row["overdue_for_review"]),
        "labels_frozen_total": sum(int(str(row["labels_frozen"])) for row in rows),
        "kg_frozen_total": round(sum(float(str(row["kg_frozen"])) for row in rows), 2),
        "denominators": {"review_window_days": declarations.CERT_APPEAL_REVIEW_DAYS},
        "reading": (
            f"{len(rows)} open appeal(s) freeze"
            f" {sum(int(str(row['labels_frozen'])) for row in rows)} label(s);"
            f" {sum(1 for row in rows if row['unassigned'])} still unassigned,"
            f" {sum(1 for row in rows if row['overdue_for_review'])} past"
            f" the {declarations.CERT_APPEAL_REVIEW_DAYS}-day review window"
        ),
    }


__all__ = [
    "appeal_review_plan",
    "certificate_renewal_plan",
    "decision_docket_plan",
    "inspection_walk_plan",
    "lab_capacity_plan",
    "label_print_plan",
    "verification_queue_plan",
]
