"""CAPA depth: briefings, audit quality, and previews before recording.

The reports count; this module judges. A briefing translates the
backlog into sentences a manager can repeat in a meeting, with
the next action named. Audit quality grades how well an audit's
own house is kept -- findings verified on time, outcomes the
evidence supports, plans that started when promised -- because an
audit programme that cannot keep its own dates will not persuade
anyone else to keep theirs. Previews rehearse the two gated
moves, completing an audit and verifying a finding, naming every
blocker before the curator commits to the attempt.

Quality grading in practice:

- Grade audits that still demand action: planned, under way, or
  completed with unverified findings. A completed audit whose
  findings all verified is history, and grading history teaches
  nothing.
- Unverified criticals cost most, then majors, because those are
  the severities outcomes are gated on.
- Overdue and stale findings cost separately: a young finding
  can be overdue against a tight date, and an old finding can be
  stale against a generous one. The phone calls differ.
- A planned audit past its scheduled date costs heavily. The
  programme's first promise is its own calendar.
- Previews share blocker logic with the operations they
  rehearse, so a preview that says ready and an operation that
  refuses is a bug in one of them, never a difference of opinion.
"""

import datetime

from sementa import capa, capa_guidance, capa_reports, declarations, guidance, validation
from sementa.store import Store

# Guidance words live in capa_guidance; accessors re-exported here
# because the CLI asks the depth module, as other domains arrange.
checklist = capa_guidance.checklist
glossary = capa_guidance.glossary
frequently_asked = capa_guidance.frequently_asked


def _backlog_reading(unverified: int, overdue: int, critical: int, slipped: int) -> str:
    """The one-sentence version of the corrective-action position."""
    if unverified == 0 and slipped == 0:
        return "no corrective actions outstanding and no audit slipped; the " "programme is current"
    if critical:
        return (
            f"{critical} critical finding(s) stand unverified; escalate those owners"
            " and verifiers before any new audit scope is agreed"
        )
    if overdue:
        return (
            f"{overdue} finding(s) are past due unverified; chase verifications"
            " first, they are the cheapest closures available"
        )
    if slipped:
        return (
            f"{slipped} planned audit(s) slipped unstarted; re-date them openly"
            " or cancel them with reasons, but do not leave them drifting"
        )
    return f"{unverified} finding(s) outstanding, none late; keep verification booked ahead"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The corrective-action backlog as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    outstanding = capa.outstanding_findings(store)
    overdue = capa_reports.overdue_findings(store, today=as_of)
    slipped = [
        audit
        for audit in capa.list_audits(store, status="planned", limit=10000)
        if audit.scheduled_date < as_of
    ]
    critical = sum(1 for finding in outstanding if finding.severity == "critical")
    return {
        "as_of": as_of.isoformat(),
        "reading": _backlog_reading(len(outstanding), len(overdue), critical, len(slipped)),
        "unverified_findings": len(outstanding),
        "overdue_findings": len(overdue),
        "unverified_critical": critical,
        "awaiting_verification": sum(1 for finding in outstanding if finding.awaiting_verification),
        "slipped_audits": [audit.code for audit in slipped],
        "repeat_areas": [row["area"] for row in capa_reports.repeat_areas(store)],
        "heaviest_owners": capa_reports.owner_workload(store, today=as_of)[:5],
        "outcomes_by_type": capa_reports.outcomes_by_type(store),
    }


def audit_briefing(
    store: Store, audit_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One audit's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = capa_reports.audit_summary(store, audit_id, today=as_of)
    audit = capa.get_audit(store, audit_id)
    unverified = int(str(summary["unverified"]))
    overdue = int(str(summary["overdue"]))
    if audit.status == "planned":
        reading = f"planned for {audit.scheduled_date} and not started" + (
            "; the date has passed" if audit.scheduled_date < as_of else ""
        )
    elif audit.status == "cancelled":
        reading = f"cancelled; {unverified} finding(s) still owed corrective action"
    elif audit.status == "in_progress":
        outcomes = summary["recordable_outcomes"]
        listed = ", ".join(outcomes) if isinstance(outcomes, list) else "none"
        reading = (
            f"under way since {audit.conducted_date}; {unverified} unverified"
            f" finding(s), outcomes recordable today: {listed}"
        )
    else:
        reading = (
            f"completed as {audit.outcome}; {unverified} finding(s) still"
            f" unverified, {overdue} of them overdue"
        )
    return {**summary, "reading": reading}


def audit_quality(
    store: Store, audit_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one audit that still demands action."""
    as_of = validation.resolve_today(today)
    audit = capa.get_audit(store, audit_id)
    unverified = capa.unverified_findings(store, audit_id)
    grade = guidance.Deductions()
    late = (as_of - audit.scheduled_date).days
    running = (as_of - audit.conducted_date).days if audit.conducted_date else 0
    overdue = [finding for finding in unverified if finding.due_date < as_of]
    anchor = audit.conducted_date or audit.scheduled_date
    awaiting = [finding for finding in unverified if finding.awaiting_verification]
    severity_rows = tuple(
        (
            cost * sum(1 for f in unverified if f.severity == severity),
            f"{sum(1 for f in unverified if f.severity == severity)} unverified"
            f" {severity} finding(s) outstanding",
            any(f.severity == severity for f in unverified),
        )
        for severity, cost in (("critical", 25.0), ("major", 12.0))
    )
    grade.deduct_all(
        (
            (
                30.0,
                f"planned audit slipped {late} day(s) past its scheduled date",
                audit.status == "planned" and audit.scheduled_date < as_of,
            ),
            (
                15.0,
                f"fieldwork open {running} days without an outcome",
                audit.status == "in_progress" and running > declarations.AUDIT_FINDING_STALE_DAYS,
            ),
            *severity_rows,
            (
                8.0 * len(overdue),
                f"{len(overdue)} finding(s) overdue awaiting a verified fix",
                bool(overdue),
            ),
            (
                10.0,
                f"findings unverified {(as_of - anchor).days} days after the audit;"
                " stale corrective actions escalate or evaporate",
                bool(unverified) and (as_of - anchor).days > declarations.AUDIT_FINDING_STALE_DAYS,
            ),
            (
                4.0 * len(awaiting),
                f"{len(awaiting)} resolved finding(s) waiting on a verifier",
                bool(awaiting),
            ),
            (5.0, "no notes; scope reasoning and closing context unrecorded", not audit.notes),
        )
    )
    return grade.payload(
        "audit_code",
        audit.code,
        status=audit.status,
        outcome=audit.outcome,
        unverified_findings=len(unverified),
        overdue_findings=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every audit still demanding action, worst first: the call list."""
    demanding = [
        audit
        for audit in capa.list_audits(store, limit=10000)
        if audit.awaiting_outcome or capa.unverified_findings(store, audit.id)
    ]
    return guidance.portfolio(store, demanding, audit_quality, today=today)


def complete_preview(store: Store, audit_id: int, *, outcome: str) -> dict[str, object]:
    """Whether an outcome would record, and what stands in its way."""
    audit = capa.get_audit(store, audit_id)
    judged = validation.require_choice("outcome", outcome, declarations.AUDIT_OUTCOMES)
    blockers = capa.outcome_blockers(store, audit_id, judged)
    if audit.status != "in_progress":
        blockers = [
            f"audit is {audit.status}; only an audit under way can be completed",
            *blockers,
        ]
    return {
        "audit_code": audit.code,
        "status": audit.status,
        "outcome": judged,
        "ready": not blockers,
        "blockers": blockers,
        "recordable_outcomes": capa.recordable_outcomes(store, audit_id)
        if audit.status == "in_progress"
        else [],
        "unverified_by_severity": {
            severity: sum(
                1
                for finding in capa.unverified_findings(store, audit_id)
                if finding.severity == severity
            )
            for severity in declarations.AUDIT_FINDING_SEVERITIES
        },
    }


def verify_preview(
    store: Store,
    finding_id: int,
    *,
    verified_by: str = "",
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether verification would land, segregation checked in advance."""
    as_of = validation.resolve_today(today)
    finding = capa.get_finding(store, finding_id)
    blockers: list[str] = []
    if finding.status != "resolved":
        blockers.append(f"finding is {finding.status}; only a resolved finding can be verified")
    verifier = verified_by.strip()
    if verifier and verifier.casefold() == finding.owner.strip().casefold():
        blockers.append(f"{verifier} owns this finding; verification needs another person")
    return {
        "finding_code": finding.code,
        "status": finding.status,
        "owner": finding.owner,
        "verified_by": verifier or None,
        "ready": not blockers,
        "blockers": blockers,
        "days_since_resolved": (as_of - finding.resolved_date).days
        if finding.resolved_date is not None
        else None,
        "days_overdue": max(0, (as_of - finding.due_date).days) if finding.unverified else 0,
        "corrective_action": finding.corrective_action,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the CAPA reports."""
    return {
        "finding_stale_days": declarations.AUDIT_FINDING_STALE_DAYS,
        "due_warning_days": declarations.AUDIT_DUE_WARNING_DAYS,
        "repeat_area_min_audits": declarations.AUDIT_REPEAT_AREA_MIN_AUDITS,
        "thresholds": {
            "overdue": "unverified past due date, resolved claims included",
            "ageing": "days since the audit was conducted, not since typing",
            "outcome_gates": "pass refuses unverified major/critical;"
            " conditional refuses unverified critical; fail always records",
            "queue_order": "severity worst first, then earliest due date",
            "repeat_area": "findings in one area across distinct audits",
        },
        "notes": [
            "Resolution is the owner's claim; verification is closure.",
            "The verifier is never the owner, however the name is spelt.",
            "Verified findings never reopen; recurrence is a new finding.",
            "Cancelling an audit leaves its findings owed and counted.",
            "Early starts need no waiver; future conducted dates refuse.",
            "A pass beside an unverified major is a contradiction, refused.",
            "Fail is always recordable; hiding failure is the worst finding.",
            "Due dates anchor to the conducted date, never before it.",
            "Ageing counts from proof, not from data entry.",
            "Heatmaps map unverified exposure; verified totals ride along.",
            "Outcome rates state cancellations beside completions.",
            "Repeat areas indict systems, not the latest auditor.",
            "Owner workload splits hands, verifiers, and managers.",
            "Severity is consequence to seed, data, or trust.",
            "Observations block nothing and still verify like the rest.",
            "Previews name blockers with the operations' own logic.",
            "Planned audits past their date are slipped, not invisible.",
            "Corrective actions are written for the verifier's check.",
            "Finding rates are read with denominators -- defects per cases "
            "sampled by stratum -- because raw counts reward whichever area "
            "was audited least.",
            "Recurrence is counted when a verified defect reappears in the "
            "same process, whatever area code the new finding carries; "
            "relabelling must not reset the history.",
            "The containment clock runs from discovery, not from the audit "
            "report date; exposure between fieldwork and paperwork is still "
            "exposure.",
            "Lookbacks anchor to the last known-good evidence, such as a "
            "passed calibration or clean census, never to a convenient "
            "round date.",
            "Severity calibration is audited by comparing internal gradings "
            "with external and partner findings on similar defects each "
            "year.",
            "Effectiveness thresholds are fixed before implementation and "
            "changed only through a recorded decision, never after results "
            "disappoint.",
            "Ageing percentiles accompany every average in management "
            "reporting, so a few ancient findings cannot hide inside a "
            "healthy mean.",
            "Cause-category coding is mandatory at closure; findings closed "
            "without a cause cannot feed preventive action or training "
            "plans.",
            "Audit coverage is judged against where failures actually "
            "originate -- complaints, incidents, excursions -- not only "
            "against the calendar plan.",
            "Verification samples are drawn independently of the owner and "
            "exclude cases the owner offers as examples of the fix working.",
            "Sample-expansion rules agreed before fieldwork stop a bad "
            "first sample being argued down to the original size.",
            "Interviewing only managers audits the organogram; the bench, "
            "the night shift, and seasonal hands hold the process as lived.",
            "A control that only produces paperwork is itself a finding "
            "waiting for management review to simplify it.",
            "Near-miss reports are free audit evidence; a bank that "
            "punishes them stops receiving them.",
            "Management's own deferred decisions age in the same queue as "
            "finding owners' actions, or the queue is theatre.",
            "Verification under quiet conditions cannot clear a defect that "
            "only appears under seasonal load.",
            "Obsolete forms within arm's reach of the bench are a "
            "corrective action that has not finished landing.",
            "Supplier failures get supplier corrective action with "
            "deadlines, not only internal workarounds that hide them.",
            "Severity disputes are settled on exposure evidence by the "
            "quality lead, recorded, and never at the bench.",
            "A refused budget converts a finding into dated risk "
            "acceptance, never into silent closure.",
        ],
    }


__all__ = [
    "audit_briefing",
    "audit_quality",
    "briefing",
    "checklist",
    "complete_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "verify_preview",
]
