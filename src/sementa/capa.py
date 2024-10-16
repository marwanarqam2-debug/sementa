"""Quality audits and corrective actions: defects proved, fixes verified.

Compliance asks whether the collection meets the FAO bar, accession
by accession, and the risk register imagines losses before they
happen. This module records something else: an auditor walked the
vault, sampled the register, watched a distribution being packed,
and wrote down what was actually wrong. Each such event is a
quality audit with a type, a scope, and eventually an outcome;
each defect it proves is a finding with a severity, an owner, and
a due date, closed only when somebody other than the owner
verifies the corrective action landed. That last clause is the
domain: a finding the owner marks done is a claim, and claims are
what audits exist to test.

- A scheduled date may sit in the past (planned and slipped,
  itself evidence) or the future; slipped plans are named.
- Starting stamps the conducted date, which may precede the
  scheduled date by any amount -- auditors arrive early -- but
  never sits in the future; the plan stays for variance.
- Findings attach only to audits under way or completed: a
  planned audit has proved nothing, a cancelled one never will,
  and late findings from the report belong to the completed one.
- Completion requires an outcome the findings permit: no pass
  beside an unverified major or critical, no conditional beside
  an unverified critical, fail always recordable. Blocking
  severities live in declarations so the gate is stated once.
- A finding walks open, in_progress, resolved, verified.
  Resolution needs the corrective action in words and a date on
  or after conduction; verification needs a verifier who is not
  the owner, dated on or after resolution. Verified is terminal:
  recurrence is a new finding, shown by the repeat-area report.
- Due dates anchor to conduction; one already past at raising
  is allowed and instantly overdue, honestly.
- Cancelling an audit does not cancel its findings; the reason
  appends to notes so the record reads as one narrative.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class QualityAudit(TimestampedRecord):
    """One examination of the bank's work, planned through judged."""

    code: str
    audit_type: str
    scope_area: str
    auditor: str
    scheduled_date: datetime.date
    conducted_date: datetime.date | None
    status: str
    outcome: str | None
    notes: str

    @property
    def awaiting_outcome(self) -> bool:
        """Planned or under way: the judgement is still owed."""
        return self.status in ("planned", "in_progress")

    @property
    def schedule_variance_days(self) -> int | None:
        """Conducted minus scheduled; negative means it started early."""
        if self.conducted_date is None:
            return None
        return (self.conducted_date - self.scheduled_date).days

    DERIVED = ("awaiting_outcome", "schedule_variance_days")


class AuditFinding(TimestampedRecord):
    """One proved defect, owned and dated, awaiting a verified fix."""

    code: str
    audit_id: int
    severity: str
    area: str
    description: str
    owner: str
    due_date: datetime.date
    status: str
    corrective_action: str
    resolved_date: datetime.date | None
    verified_by: str
    verified_date: datetime.date | None
    notes: str

    @property
    def unverified(self) -> bool:
        """Still owes work, a claim, or a check -- not yet closed."""
        return self.status in declarations.AUDIT_UNVERIFIED_FINDING_STATUSES

    @property
    def awaiting_verification(self) -> bool:
        """Owner claims the fix; somebody else must now check it."""
        return self.status == "resolved"

    @property
    def severity_rank(self) -> int:
        """Worst-first rank from declarations, for queue ordering."""
        return declarations.AUDIT_SEVERITY_RANK[self.severity]

    DERIVED = ("unverified", "awaiting_verification", "severity_rank")


get_audit = make_getter("quality_audits", "quality audit", QualityAudit)
get_audit_by_code = make_code_getter("quality_audits", "quality audit", QualityAudit)
list_audits = make_lister(
    "quality_audits",
    QualityAudit,
    "scheduled_date, code, id",
    "status@AUDIT_STATUSES audit_type@AUDIT_TYPES scope_area@AUDIT_SCOPE_AREAS"
    " outcome@AUDIT_OUTCOMES auditor",
)
get_finding = make_getter("audit_findings", "audit finding", AuditFinding)
get_finding_by_code = make_code_getter("audit_findings", "audit finding", AuditFinding)
list_findings = make_lister(
    "audit_findings",
    AuditFinding,
    "due_date, code, id",
    "status@AUDIT_FINDING_STATUSES severity@AUDIT_FINDING_SEVERITIES"
    " area@AUDIT_SCOPE_AREAS audit_id owner",
)
audit_findings = make_child_lister(
    "audit_findings", AuditFinding, "quality_audits", "quality audit", "audit_id", "due_date, id"
)

_move_audit = make_transition(
    "quality_audits",
    declarations.AUDIT_TRANSITIONS,
    "quality audit",
    "quality_audit",
    get_audit,
)
_move_finding = make_transition(
    "audit_findings",
    declarations.AUDIT_FINDING_TRANSITIONS,
    "audit finding",
    "audit_finding",
    get_finding,
)


def _append_note(existing: str, addition: str) -> str:
    """Notes accumulate as narrative; earlier words are never replaced."""
    return f"{existing}\n{addition}" if existing else addition


def findings_by_status(store: Store, audit_id: int) -> dict[str, int]:
    """One audit's finding counts, every status named even at zero."""
    counts = dict.fromkeys(declarations.AUDIT_FINDING_STATUSES, 0)
    for finding in audit_findings(store, audit_id):
        counts[finding.status] += 1
    return counts


def unverified_findings(store: Store, audit_id: int) -> list[AuditFinding]:
    """One audit's outstanding findings, worst severity first."""
    rows = [finding for finding in audit_findings(store, audit_id) if finding.unverified]
    rows.sort(key=lambda finding: (finding.severity_rank, finding.due_date, finding.code))
    return rows


def outstanding_findings(
    store: Store, *, owner: str | None = None, severity: str | None = None
) -> list[AuditFinding]:
    """Every unverified finding bank-wide, worst and soonest first.

    Resolved findings awaiting verification are included: until a
    second pair of eyes has checked, the bank still owes the check.
    """
    listed = list_findings(store, owner=owner, severity=severity, limit=10000)
    rows = [finding for finding in listed if finding.unverified]
    rows.sort(key=lambda finding: (finding.severity_rank, finding.due_date, finding.code))
    return rows


def outcome_blockers(store: Store, audit_id: int, outcome: str) -> list[str]:
    """Why ``outcome`` cannot be recorded for this audit yet, if so.

    Shared by completion and its preview so rehearsal and refusal
    can never disagree; empty means findings permit the outcome.
    """
    judged = validation.require_choice("outcome", outcome, declarations.AUDIT_OUTCOMES)
    blocking = declarations.AUDIT_BLOCKING_SEVERITIES[judged]
    return [
        f"finding {finding.code} is an unverified {finding.severity}"
        f" ({finding.status}, owner {finding.owner}, due {finding.due_date})"
        for finding in unverified_findings(store, audit_id)
        if finding.severity in blocking
    ]


def recordable_outcomes(store: Store, audit_id: int) -> list[str]:
    """Outcomes this audit could honestly carry today, best first."""
    return [o for o in declarations.AUDIT_OUTCOMES if not outcome_blockers(store, audit_id, o)]


@transactional
def plan_audit(
    store: Store,
    *,
    code: str,
    audit_type: str,
    scope_area: str,
    auditor: str,
    scheduled_date: str | datetime.date,
    notes: str = "",
) -> QualityAudit:
    """Put an audit on the calendar, whoever is asking and whenever."""
    values = validation.field_values(
        "audit_type@AUDIT_TYPES scope_area@AUDIT_SCOPE_AREAS auditor:text120"
        " scheduled_date:date notes:opt",
        locals(),
    )
    audit_id = store.create_coded_record(
        "quality_audits",
        code,
        {**values, "conducted_date": None, "status": "planned", "outcome": None},
        "quality audit",
        "capa.audit_planned",
        "quality_audit",
    )
    return get_audit(store, audit_id)


@transactional
def start_audit(
    store: Store,
    audit_id: int,
    *,
    conducted_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> QualityAudit:
    """Begin fieldwork, stamping when the audit was actually conducted.

    Early starts need no waiver; a future conducted date is refused.
    """
    audit = get_audit(store, audit_id)
    conducted = (
        validation.parse_past_date("conducted_date", conducted_date, today)
        if conducted_date is not None
        else validation.resolve_today(today)
    )
    return _move_audit(
        store,
        audit,
        "in_progress",
        action="capa.audit_started",
        detail=f"conducted={conducted} scheduled={audit.scheduled_date}",
        extra={"conducted_date": conducted.isoformat()},
    )


@transactional
def complete_audit(store: Store, audit_id: int, *, outcome: str, notes: str = "") -> QualityAudit:
    """Record the judgement, if the findings let it stand.

    Only from in_progress: an unstarted audit has no conducted
    date for findings to anchor to. Notes append, never replace.
    """
    audit = get_audit(store, audit_id)
    judged = validation.require_choice("outcome", outcome, declarations.AUDIT_OUTCOMES)
    if audit.status != "in_progress":
        raise RuleRefusedError(
            f"quality audit {audit.code} is {audit.status};"
            " only an audit under way can be completed"
        )
    blockers = outcome_blockers(store, audit_id, judged)
    if blockers:
        raise RuleRefusedError(
            f"quality audit {audit.code} cannot be recorded as {judged}: " + "; ".join(blockers)
        )
    extra: dict[str, object] = {"outcome": judged}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = _append_note(audit.notes, addition)
    return _move_audit(
        store,
        audit,
        "completed",
        action="capa.audit_completed",
        detail=f"outcome={judged}",
        extra=extra,
    )


@transactional
def cancel_audit(store: Store, audit_id: int, *, reason: str) -> QualityAudit:
    """Call an audit off with the reason on record; findings survive.

    The reason appends to notes, prefixed so the narrative shows
    where planning ended. Unverified findings keep owners and due
    dates: corrective actions are owed even when the examination
    that proved them was cut short.
    """
    audit = get_audit(store, audit_id)
    recorded = validation.require_reason(reason)
    outstanding = len(unverified_findings(store, audit_id))
    return _move_audit(
        store,
        audit,
        "cancelled",
        action="capa.audit_cancelled",
        detail=f"{recorded} unverified_findings={outstanding}",
        extra={"notes": _append_note(audit.notes, f"cancelled: {recorded}")},
    )


@transactional
def raise_finding(
    store: Store,
    *,
    code: str,
    audit_id: int,
    severity: str,
    area: str,
    description: str,
    owner: str,
    due_date: str | datetime.date,
    notes: str = "",
) -> AuditFinding:
    """Record one proved defect against an audit under way or done.

    The due date cannot predate conduction. It may already be
    past -- a late report's honest deadline can have gone -- in
    which case the finding is overdue from birth.
    """
    audit = get_audit(store, audit_id)
    if audit.status not in ("in_progress", "completed"):
        raise RuleRefusedError(
            f"quality audit {audit.code} is {audit.status};"
            " findings attach only to audits under way or completed"
        )
    anchor = audit.conducted_date or audit.scheduled_date
    due = validation.parse_date("due_date", due_date)
    if due < anchor:
        raise ValidationError(
            f"due_date {due} predates quality audit {audit.code} conducted {anchor}"
        )
    values = validation.field_values(
        "severity@AUDIT_FINDING_SEVERITIES area@AUDIT_SCOPE_AREAS"
        " description:text500 owner:text120 notes:opt",
        locals(),
    )
    finding_id = store.create_coded_record(
        "audit_findings",
        code,
        {
            **values,
            "audit_id": audit_id,
            "due_date": due.isoformat(),
            "status": "open",
            "corrective_action": "",
            "resolved_date": None,
            "verified_by": "",
            "verified_date": None,
        },
        "audit finding",
        "capa.finding_raised",
        "audit_finding",
    )
    return get_finding(store, finding_id)


@transactional
def start_finding(store: Store, finding_id: int) -> AuditFinding:
    """The owner picks the finding up: open becomes in_progress."""
    finding = get_finding(store, finding_id)
    return _move_finding(
        store,
        finding,
        "in_progress",
        action="capa.finding_started",
        detail=f"owner={finding.owner} due={finding.due_date}",
    )


@transactional
def resolve_finding(
    store: Store,
    finding_id: int,
    *,
    corrective_action: str,
    resolved_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> AuditFinding:
    """The owner claims the fix, in words, with the date it landed.

    Resolution is a claim, not closure: still unverified, still
    able to be overdue. The action text is required because
    "done" teaches the next auditor nothing.
    """
    finding = get_finding(store, finding_id)
    audit = get_audit(store, finding.audit_id)
    action = validation.require_text("corrective_action", corrective_action, max_length=500)
    resolved = (
        validation.parse_past_date("resolved_date", resolved_date, today)
        if resolved_date is not None
        else validation.resolve_today(today)
    )
    anchor = audit.conducted_date or audit.scheduled_date
    if resolved < anchor:
        raise ValidationError(
            f"resolved_date {resolved} predates quality audit {audit.code}"
            f" conducted {anchor}; a fix cannot precede the defect"
        )
    return _move_finding(
        store,
        finding,
        "resolved",
        action="capa.finding_resolved",
        detail=f"resolved={resolved} due={finding.due_date}",
        extra={"corrective_action": action, "resolved_date": resolved.isoformat()},
    )


@transactional
def verify_finding(
    store: Store,
    finding_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> AuditFinding:
    """A second pair of eyes closes the finding, or it stays open.

    The verifier cannot be the owner, compared case-insensitively
    so "A. Curator" cannot verify "a. curator", and verification
    cannot predate the resolution it checks.
    """
    finding = get_finding(store, finding_id)
    verifier = validation.require_text("verified_by", verified_by, max_length=120)
    if verifier.casefold() == finding.owner.strip().casefold():
        raise RuleRefusedError(
            f"finding {finding.code} owner {finding.owner} cannot verify"
            " their own corrective action; verification needs another person"
        )
    verified = (
        validation.parse_past_date("verified_date", verified_date, today)
        if verified_date is not None
        else validation.resolve_today(today)
    )
    if finding.resolved_date is not None and verified < finding.resolved_date:
        raise ValidationError(
            f"verified_date {verified} predates resolved_date {finding.resolved_date}"
        )
    return _move_finding(
        store,
        finding,
        "verified",
        action="capa.finding_verified",
        detail=f"verified_by={verifier} verified={verified}",
        extra={"verified_by": verifier, "verified_date": verified.isoformat()},
    )


__all__ = [
    "AuditFinding",
    "QualityAudit",
    "audit_findings",
    "cancel_audit",
    "complete_audit",
    "findings_by_status",
    "get_audit",
    "get_audit_by_code",
    "get_finding",
    "get_finding_by_code",
    "list_audits",
    "list_findings",
    "outcome_blockers",
    "outstanding_findings",
    "plan_audit",
    "raise_finding",
    "recordable_outcomes",
    "resolve_finding",
    "start_audit",
    "start_finding",
    "unverified_findings",
    "verify_finding",
]
