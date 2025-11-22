"""Certification scenarios, seasonal readiness, and a certificate briefing.

Depth additions beside certification_depth: worked scenarios that
teach the gates, a next-month readiness ceiling, and a briefing for
one decision (application_briefing already lives in
certification_depth). The reports count; these judge.

Design notes:

- Worked scenarios state their facts and judge them through the
  same primitives the previews and operations share --
  certification.inspection_failures and lab_failures against the
  declared default standards, the label quantity and expiry
  arithmetic the gates state, and the parent-class, second-person,
  and appeal-window rules as the operations word them -- so a
  scenario answer and an operation refusal cannot drift apart in
  substance. They take ``store`` for CLI parity with
  soil_scenarios.worked_scenarios but read nothing from it: training
  must answer on an empty register, and previews proper need a
  recorded application or decision. Each scenario names the preview
  or report command that rehearses its gate against live records,
  where one exists.
- Seasonal readiness is a ceiling in applications, not an average.
  Files whose evidence already stands verified are decidable
  through next month; pipeline files are the smaller of files
  owing evidence and what demonstrated decision throughput could
  clear. Certificates valid through the window are counted beside
  the ceiling, because seed already certified needs labels, not
  decisions. Denominators are stated beside every figure, because
  each input is a proxy with a named weakness.
- The certificate briefing follows application_briefing: the record
  plus a one-sentence reading whose priority order is stated, so
  the sentence a manager repeats names the next action.
"""

import datetime

from sementa import certification, declarations, guidance, validation
from sementa.store import Store

# A basic-class file that passes every default standard, stated
# once so each scenario can move exactly one figure across its bar.
_FIELD_PASS: dict[str, float] = {
    "isolation_distance_m": 120.0,
    "off_types_per_10000": 5.0,
    "weeds_per_m2": 0.5,
    "disease_percent": 0.2,
}
_LAB_PASS: dict[str, float] = {
    "purity_percent": 99.2,
    "germination_percent": 88.0,
    "moisture_percent": 12.0,
    "other_seed_percent": 0.05,
}
_WEED_SEEDS_PASS = 2


def _field_failures(seed_class: str, **overrides: float) -> list[str]:
    """Judge stated field figures against a default class standard."""
    standard = declarations.CERT_DEFAULT_STANDARDS[seed_class]
    values = {**_FIELD_PASS, **overrides}
    return certification.inspection_failures(
        isolation_distance_m=values["isolation_distance_m"],
        off_types_per_10000=values["off_types_per_10000"],
        weeds_per_m2=values["weeds_per_m2"],
        disease_percent=values["disease_percent"],
        min_isolation_m=standard["min_isolation_m"],
        max_off_types_per_10000=standard["max_off_types_per_10000"],
        max_weeds_per_m2=standard["max_weeds_per_m2"],
        max_disease_percent=standard["max_disease_percent"],
    )


def _lab_failures(
    seed_class: str, *, weed_seeds_per_kg: int = _WEED_SEEDS_PASS, **overrides: float
) -> list[str]:
    """Judge stated laboratory figures against a default standard."""
    standard = declarations.CERT_DEFAULT_STANDARDS[seed_class]
    values = {**_LAB_PASS, **overrides}
    return certification.lab_failures(
        purity_percent=values["purity_percent"],
        germination_percent=values["germination_percent"],
        moisture_percent=values["moisture_percent"],
        other_seed_percent=values["other_seed_percent"],
        weed_seeds_per_kg=weed_seeds_per_kg,
        min_purity_percent=standard["min_purity_percent"],
        min_germination_percent=standard["min_germination_percent"],
        max_moisture_percent=standard["max_moisture_percent"],
        max_other_seed_percent=standard["max_other_seed_percent"],
        max_weed_seeds_per_kg=int(standard["max_weed_seeds_per_kg"]),
    )


def worked_scenarios(store: Store) -> dict[str, object]:
    """Worked certification judgements, numbers attached, for training.

    Each scenario states the facts, the gate that decides, and the
    answer the system gives, so a new certification keeper can test
    their intuition before a real file depends on it. The scenarios
    are deliberately the ones that surprise people: endpoints that
    pass, a downgrade that must fail above before it may pass
    below, labels that cannot outrun declared seed by one bag, and
    an appeal lodged on day thirty-one. Verdicts are precise about
    the operation: failing evidence is recorded, while parent,
    second-person, label, and appeal refusals write nothing.
    """
    _ = store
    endpoints = _field_failures(
        "basic",
        isolation_distance_m=100.0,
        off_types_per_10000=10.0,
        weeds_per_m2=1.0,
        disease_percent=0.5,
    ) + _lab_failures(
        "basic",
        purity_percent=99.0,
        germination_percent=85.0,
        moisture_percent=13.0,
        other_seed_percent=0.1,
        weed_seeds_per_kg=3,
    )
    downgrade_field = _field_failures("basic", isolation_distance_m=80.0)
    downgrade_lab = _lab_failures("basic", germination_percent=82.0)
    downgrade_below = _field_failures("certified", isolation_distance_m=80.0) + _lab_failures(
        "certified", germination_percent=82.0
    )
    kind_downgrade = _field_failures("basic") + _lab_failures("basic")
    no_class = _lab_failures("certified", germination_percent=50.0)
    moisture = _lab_failures("basic", moisture_percent=13.4)
    parent_rank = declarations.CERT_SEED_CLASS_RANK
    parent_blockers = (
        [
            "basic parent seed cannot produce pre_basic seed; no paperwork"
            " promotes seed a generation"
        ]
        if parent_rank["basic"] > parent_rank["pre_basic"]
        else []
    )
    declared_kg = 5000.0
    already_labelled_kg = 2500.0
    proposed_kg = already_labelled_kg + 101 * 25.0
    label_blockers = (
        [
            f"labels would cover {proposed_kg:g} kg against"
            f" {declared_kg:g} kg declared; labels cannot outrun the seed"
        ]
        if proposed_kg > declared_kg
        else []
    )
    decision_date = datetime.date(2026, 5, 20)
    expiry_date = decision_date + datetime.timedelta(
        days=declarations.CERT_CERTIFICATE_VALIDITY_DAYS
    )
    late_issue = expiry_date + datetime.timedelta(days=1)
    expiry_blockers = (
        [
            f"certificate expired {expiry_date}; labels may not be"
            f" issued on {late_issue} after expiry"
        ]
        if late_issue > expiry_date
        else []
    )
    appeal_deadline = decision_date + datetime.timedelta(days=declarations.CERT_APPEAL_WINDOW_DAYS)
    late_appeal = appeal_deadline + datetime.timedelta(days=1)
    appeal_blockers = (
        [
            f"appeal lodged {late_appeal} is past the"
            f" {declarations.CERT_APPEAL_WINDOW_DAYS}-day window from"
            f" the decision on {decision_date}"
        ]
        if late_appeal > appeal_deadline
        else []
    )
    second_person = [
        "inspection INS-1 was recorded by sam; verification is a" " second person, not a signature"
    ]
    checker = [
        "decision decided and checked by ada; a decision is checked"
        " by a second person, never its decider"
    ]
    scenarios = [
        guidance.worked_scenario(
            "Standard endpoints pass",
            "Basic file at exactly 100 m isolation, 10 off-types per"
            " 10,000, 1.0 weeds/m2, 0.5% disease, 99.0% purity, 85%"
            " germination, 13% moisture, 0.1% other seed, 3 weed"
            " seeds/kg.",
            "field and laboratory standards include their endpoints",
            "allowed" if not endpoints else "refused",
            "Pass on every criterion. The standard is where seed"
            " quality is made, and its edges are inside it; failing"
            " endpoints would reject seed the published table calls"
            " basic.",
            endpoints,
            "preview-standards",
        ),
        guidance.worked_scenario(
            "Downgrade must fail above and pass below",
            "Basic requested; isolation 80 m and germination 82%,"
            " everything else passing basic.",
            "downgrade re-judges raw figures against the awarded class",
            "recorded" if downgrade_field and downgrade_lab and not downgrade_below else "refused",
            "Certify as basic is refused -- isolation and germination"
            " miss basic -- but downgrade to certified stands: 80 m"
            " clears the 50 m certified bar and 82% clears its 80%"
            " germination floor. Blue labels, honestly earned.",
            [],
            "preview-decision",
        ),
        guidance.worked_scenario(
            "No downgrade by habit",
            "Basic requested and every figure passes basic; the"
            " decider proposes certified anyway to be safe.",
            "downgrade requires honestly failing the requested class",
            "refused" if not kind_downgrade else "allowed",
            "Refused. Evidence that meets the requested standard is"
            " certified at that class; downgrading by habit quietly"
            " strips a generation of value the crop actually earned.",
            [
                "evidence meets the requested basic standard; certify it"
                " instead of downgrading by habit"
            ],
            "preview-decision",
        ),
        guidance.worked_scenario(
            "Germination below every class rejects",
            "Certified requested; germination 50%, field evidence" " clean.",
            "rejection needs verified evidence failing every class",
            "recorded" if no_class else "allowed",
            "Reject, with the verified lab test named in the"
            " rationale. Fifty percent germination is not a lower"
            " class of seed; it is grain. No labels follow a"
            " rejection, however clean the field walk was.",
            [],
            "preview-decision",
        ),
        guidance.worked_scenario(
            "Wet seed fails on moisture alone",
            "Basic requested; purity and germination pass, moisture"
            " 13.4% against a 13% ceiling.",
            "moisture is judged beside purity and germination",
            "recorded" if moisture else "allowed",
            "Fail, moisture named. Wet seed heats and moulds in the"
            " bag however pure and alive it tested today; dry it and"
            " retest, superseding this test with the reason kept,"
            " rather than arguing the ceiling.",
            [],
            "preview-standards",
        ),
        guidance.worked_scenario(
            "Basic parent cannot produce pre-basic",
            "Application asks pre-basic from basic parent seed, field" " and fees in order.",
            "parent class gates the requested class at application",
            "refused" if parent_blockers else "allowed",
            "Refused before any evidence exists. Seed generations"
            " run downhill -- pre-basic produces basic produces"
            " certified -- and no inspection result promotes a crop"
            " back up the ladder.",
            parent_blockers,
            None,
        ),
        guidance.worked_scenario(
            "The inspector cannot verify their own walk",
            "Inspection INS-1 recorded by sam; sam offers to verify" " it the same afternoon.",
            "verification is a second person, never the recorder",
            "refused",
            "Refused. Only verified evidence carries a decision,"
            " because certifying on unchecked figures is how a typo"
            " becomes a certified lot with labels on it.",
            second_person,
            "unverified-evidence",
        ),
        guidance.worked_scenario(
            "The decider cannot check their own decision",
            "Complete verified evidence; ada decides certify and"
            " offers to check it too, the office being busy.",
            "a decision is checked by a second person",
            "refused",
            "Refused, nothing written. The checker is the last pair"
            " of eyes between a file and a certificate number; busy"
            " is exactly when that pair matters.",
            checker,
            "preview-decision",
        ),
        guidance.worked_scenario(
            "Labels cannot outrun the seed",
            "Declared 5,000 kg, surviving labels already cover"
            " 2,500 kg; 101 more 25 kg labels are proposed.",
            "issued minus voided, times package size, caps at declared",
            "refused" if label_blockers else "allowed",
            "Refused: the range would cover 5,025 kg against 5,000"
            " kg declared. One bag past the declared quantity is a"
            " label without seed behind it, which is the fraud"
            " certification exists to prevent; 100 labels fit.",
            label_blockers,
            "preview-labels",
        ),
        guidance.worked_scenario(
            "Expiry and the appeal window are dates, not moods",
            f"Decision {decision_date}, certificate expiring"
            f" {expiry_date}, appeal window closing {appeal_deadline};"
            f" labels proposed {late_issue} and an appeal lodged"
            f" {late_appeal}.",
            "labels stop at expiry; appeals stop at the window",
            "refused" if expiry_blockers and appeal_blockers else "allowed",
            "Both refused. Labels may not issue after the certificate"
            " expires without a fresh decision, and an appeal on day"
            " thirty-one is final however unhappy the applicant,"
            " because seed moves on a season, not a grievance.",
            expiry_blockers + appeal_blockers,
            "preview-appeal",
        ),
    ]
    return {
        "scenarios": scenarios,
        "scenario_count": len(scenarios),
        "denominators": {
            "standards_judged": "declared default class standards",
            "appeal_window_days": declarations.CERT_APPEAL_WINDOW_DAYS,
            "certificate_validity_days": declarations.CERT_CERTIFICATE_VALIDITY_DAYS,
            "decision_due_days": declarations.CERT_DECISION_DUE_DAYS,
        },
        "reading": (
            f"{len(scenarios)} worked judgement(s): endpoints pass,"
            " downgrade is honest both ways, and the parent,"
            " second-person, label-quantity, expiry, and appeal-window"
            " gates refuse without writing"
        ),
    }


def seasonal_readiness(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Applications that could be decided through next month.

    The ceiling adds two unlike things honestly instead of taking a
    false minimum of them. Decidable files -- open applications
    whose latest verified inspection and lab test both stand and
    stay inside the stale window through the whole of next calendar
    month -- need only a decider and a checker. Pipeline files
    still owe evidence, so they are the smaller of:

    - Open applications owing a verified inspection or lab test
      whose decision falls due on or before the window's end. A
      file due mid-window counts in full even though evidence
      gathered late leaves its decision after the window -- the
      ceiling is stated as a ceiling.
    - Demonstrated decision throughput: decisions taken in the
      trailing 30 days, scaled to the window's length. It measures
      what the office actually decided, not its staffing, and reads
      zero on a register with no recent decision yet, which says
      nothing about the deciders.

    Certificates already standing and valid through the window are
    counted beside the ceiling: that seed needs labels, not
    decisions, and conflating the two flatters both. An empty
    register answers zeros, not errors.
    """
    as_of = validation.resolve_today(today)
    window_start, window_end, window_days = validation.next_month_window(as_of)
    stale_days = declarations.CERT_EVIDENCE_STALE_DAYS
    open_rows = [
        row
        for row in certification.list_applications(store, limit=10000)
        if row.status in ("submitted", "in_progress")
    ]
    decidable_codes: list[str] = []
    lapsing_codes: list[str] = []
    owing: set[int] = set()
    for application in open_rows:
        inspection = certification.latest_verified_inspection(store, application.id)
        lab_test = certification.latest_verified_lab_test(store, application.id)
        if inspection is not None and lab_test is not None:
            oldest = min(inspection.inspection_date, lab_test.test_date)
            if (window_end - oldest).days <= stale_days:
                decidable_codes.append(application.code)
            elif (as_of - oldest).days <= stale_days:
                lapsing_codes.append(application.code)
        else:
            due = application.decision_due_date
            if due is None or due <= window_end:
                owing.add(application.id)
    trailing_start = as_of - datetime.timedelta(days=29)
    trailing_decisions = [
        row
        for row in certification.list_decisions(store, limit=10000)
        if trailing_start <= row.decision_date <= as_of
    ]
    throughput = round(len(trailing_decisions) * window_days / 30)
    pipeline = min(len(owing), throughput)
    limiting = (
        "applications_owing_evidence" if len(owing) <= throughput else "decision_throughput_proxy"
    )
    limiting_words = (
        "applications owing evidence"
        if limiting == "applications_owing_evidence"
        else "demonstrated decision throughput"
    )
    ceiling = len(decidable_codes) + pipeline
    certificates_valid = sum(
        1
        for row in certification.list_decisions(store, limit=10000)
        if row.favourable
        and row.status in ("issued", "appealed")
        and row.expiry_date is not None
        and row.expiry_date >= window_end
    )
    unverified = len(certification.list_inspections(store, status="recorded", limit=10000)) + len(
        certification.list_lab_tests(store, status="recorded", limit=10000)
    )
    return {
        **validation.window_header(as_of, window_start, window_end, window_days),
        "ceilings": {
            "decidable_through_window": len(decidable_codes),
            "applications_owing_evidence": len(owing),
            "decision_throughput_proxy": throughput,
        },
        "pipeline_applications": pipeline,
        "ceiling_applications": ceiling,
        "limiting_ceiling": limiting,
        "decidable_application_codes": sorted(decidable_codes),
        "evidence_lapsing_application_codes": sorted(lapsing_codes),
        "certificates_valid_through_window": certificates_valid,
        "denominators": {
            "open_applications": len(open_rows),
            "stale_window_days": stale_days,
            "decisions_trailing_30_days": len(trailing_decisions),
            "trailing_days": 30,
            "unverified_evidence_rows": unverified,
        },
        "reading": (
            f"{ceiling} application(s) could be decided through"
            f" {window_start.strftime('%B %Y')}: {len(decidable_codes)}"
            f" already evidenced through the window plus {pipeline}"
            f" pipeline, where {limiting_words} binds first;"
            f" {certificates_valid} certificate(s) already stand valid"
            " through the window"
        ),
    }


def certificate_briefing(
    store: Store, decision_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One decision's standing, with a plain-language reading of it.

    The reading follows the order a label decision meets the facts:
    superseded history first, then an open appeal freezing print,
    then rejection, then expiry, then labels remaining against
    unlabelled declared seed. Age and expiry are judged against
    today; the appeal deadline is the decision's own arithmetic.
    """
    as_of = validation.resolve_today(today)
    decision = certification.get_decision(store, decision_id)
    application = certification.get_application(store, decision.application_id)
    batches = certification.decision_labels(store, decision_id)
    appeals = certification.decision_appeals(store, decision_id)
    open_appeals = [row for row in appeals if row.open]
    counts = certification.label_counts(store, application.id)
    labelled = certification.labelled_kg(store, application.id)
    unlabelled = round(application.declared_quantity_kg - labelled, 2)
    appeal_deadline = decision.decision_date + datetime.timedelta(
        days=declarations.CERT_APPEAL_WINDOW_DAYS
    )
    if decision.status == "superseded":
        reading = (
            f"superseded ({decision.status_reason}); this certificate"
            " is history and its remaining labels were voided"
        )
    elif open_appeals:
        reading = (
            f"frozen under open appeal {open_appeals[-1].code} by"
            f" {open_appeals[-1].appellant}; no labels issue until"
            " the appeal resolves"
        )
    elif not decision.favourable:
        reading = (
            f"rejected on {decision.decision_date}: {decision.rationale};"
            " no labels follow a rejection"
        )
    elif decision.expiry_date is not None and decision.expiry_date < as_of:
        reading = (
            f"certificate {decision.certificate_number} expired"
            f" {decision.expiry_date}; labels may not issue without"
            " a fresh decision"
        )
    elif counts["remaining"] > 0:
        reading = (
            f"{decision.awarded_class} certificate"
            f" {decision.certificate_number} stands until"
            f" {decision.expiry_date}; {counts['remaining']} label(s)"
            f" remaining and {unlabelled:g} declared kg unlabelled"
        )
    elif unlabelled > 0:
        reading = (
            f"{decision.awarded_class} certificate"
            f" {decision.certificate_number} stands until"
            f" {decision.expiry_date} with no labels in the drawer;"
            f" {unlabelled:g} declared kg could still be labelled"
        )
    else:
        reading = (
            f"{decision.awarded_class} certificate"
            f" {decision.certificate_number} fully labelled against"
            f" {application.declared_quantity_kg:g} declared kg;"
            f" expiry {decision.expiry_date}"
        )
    return {
        "as_of": as_of.isoformat(),
        "decision": decision.as_dict(),
        "decision_code": decision.code,
        "application_code": application.code,
        "crop_name": application.crop_name,
        "variety_name": application.variety_name,
        "requested_class": application.requested_class,
        "awarded_class": decision.awarded_class,
        "certificate_number": decision.certificate_number,
        "status": decision.status,
        "decision_age_days": (as_of - decision.decision_date).days,
        "days_to_expiry": ((decision.expiry_date - as_of).days if decision.expiry_date else None),
        "appeal_deadline": appeal_deadline.isoformat(),
        "appeal_window_open": as_of <= appeal_deadline and decision.status == "issued",
        "label_batches": [row.code for row in batches],
        "label_counts": counts,
        "labelled_kg": labelled,
        "unlabelled_declared_kg": unlabelled,
        "open_appeal_codes": [row.code for row in open_appeals],
        "reading": reading,
    }


__all__ = [
    "certificate_briefing",
    "seasonal_readiness",
    "worked_scenarios",
]
