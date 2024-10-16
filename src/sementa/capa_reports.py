"""CAPA reports: what is overdue, whose desk it sits on, where it repeats.

The core module records audits and findings; these reports read
them back as management evidence. Three questions dominate. What
is late, and how badly -- overdue and due-soon queues ordered by
severity before date, because a critical finding a week late
outranks an observation a month late. Where does the bank keep
failing -- the severity-by-area heatmap and the repeat-area list,
which separate one bad audit from a system that produces the same
defect under different auditors. And who carries the corrective
load -- owner workload, so a manager can see the one curator
holding nine findings before assigning a tenth.

Reading the numbers honestly:

- Overdue means unverified past the due date, resolved findings
  included. The owner claiming a fix does not stop the clock;
  verification does. Anything else rewards fast claims.
- Ageing counts from the audit's conducted date, when the defect
  was proved, not from when somebody got around to typing the
  finding in. A late report does not make a finding young.
- Outcome rates divide by completed audits only, with planned,
  in-progress, and cancelled counts stated beside them. A pass
  rate that quietly drops cancellations flatters the programme.
- The heatmap counts unverified findings, because it maps
  current exposure. Verified totals ride along so closure work
  is visible without diluting the warning colours.
- Repeat areas need findings across distinct audits. Ten
  findings from one thorough auditor is thoroughness; the same
  area failing under two auditors is a system asking for redesign
  rather than another corrective action.
"""

import datetime

from sementa import capa, declarations, validation
from sementa.store import Store

# Age bands for unverified findings, aligned to the stale
# threshold so the band edge and the stale list agree.
_AGE_BANDS = ("0_30_days", "31_60_days", "61_90_days", "over_90_days")


def _finding_rows(store: Store) -> list[dict[str, object]]:
    """Every finding with its audit's identity joined in, unsorted."""
    return store.query_dicts(
        "SELECT f.id AS finding_id, f.code AS code, f.audit_id AS audit_id,"
        " a.code AS audit_code, a.audit_type AS audit_type,"
        " a.conducted_date AS conducted_date, a.scheduled_date AS scheduled_date,"
        " f.severity AS severity, f.area AS area, f.description AS description,"
        " f.owner AS owner, f.due_date AS due_date, f.status AS status,"
        " f.resolved_date AS resolved_date"
        " FROM audit_findings AS f JOIN quality_audits AS a ON a.id = f.audit_id",
        (),
    )


def _decorate(row: dict[str, object], as_of: datetime.date) -> dict[str, object]:
    """Date arithmetic every finding row carries, computed once here."""
    due = datetime.date.fromisoformat(str(row["due_date"]))
    anchor = datetime.date.fromisoformat(str(row["conducted_date"] or row["scheduled_date"]))
    row["days_to_due"] = (due - as_of).days
    row["days_overdue"] = max(0, (as_of - due).days)
    row["age_days"] = (as_of - anchor).days
    row["unverified"] = row["status"] in declarations.AUDIT_UNVERIFIED_FINDING_STATUSES
    return row


def _outstanding_rows(store: Store, as_of: datetime.date) -> list[dict[str, object]]:
    """Unverified findings, worst severity then earliest due first."""
    rows = [
        _decorate(row, as_of)
        for row in _finding_rows(store)
        if row["status"] in declarations.AUDIT_UNVERIFIED_FINDING_STATUSES
    ]
    rows.sort(
        key=lambda row: (
            declarations.AUDIT_SEVERITY_RANK[str(row["severity"])],
            str(row["due_date"]),
            str(row["code"]),
        )
    )
    return rows


def overdue_findings(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Unverified findings past their due date, worst first.

    Resolved-but-unverified findings appear here on purpose: the
    promise was a verified fix by the due date, and a claim
    sitting unchecked past that date is still a broken promise,
    merely one whose next action belongs to the verifier.
    """
    as_of = validation.resolve_today(today)
    return [row for row in _outstanding_rows(store, as_of) if int(str(row["days_to_due"])) < 0]


def due_soon_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.AUDIT_DUE_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Unverified findings due inside the warning window, not yet late.

    This is the last cheap moment: finish the action, book the
    verifier, or renegotiate the date with the auditor while
    renegotiation is still a conversation rather than an apology.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    return [
        row
        for row in _outstanding_rows(store, as_of)
        if 0 <= int(str(row["days_to_due"])) <= window
    ]


def severity_area_heatmap(store: Store) -> dict[str, object]:
    """Unverified findings as an area-by-severity grid of exposure.

    Every area and severity is named even at zero, so the grid's
    shape never changes between meetings and a new critical in
    facilities cannot hide inside a reshaped table.
    """
    grid: dict[str, dict[str, int]] = {
        area: dict.fromkeys(declarations.AUDIT_FINDING_SEVERITIES, 0)
        for area in declarations.AUDIT_SCOPE_AREAS
    }
    verified = dict.fromkeys(declarations.AUDIT_SCOPE_AREAS, 0)
    for row in _finding_rows(store):
        if row["status"] == "verified":
            verified[str(row["area"])] += 1
        else:
            grid[str(row["area"])][str(row["severity"])] += 1
    areas = [
        {
            "area": area,
            **grid[area],
            "unverified_total": sum(grid[area].values()),
            "verified_total": verified[area],
        }
        for area in declarations.AUDIT_SCOPE_AREAS
    ]
    areas.sort(key=lambda row: (-int(str(row["unverified_total"])), str(row["area"])))
    return {
        "areas": areas,
        "unverified_by_severity": {
            severity: sum(grid[area][severity] for area in grid)
            for severity in declarations.AUDIT_FINDING_SEVERITIES
        },
    }


def owner_workload(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Corrective load per owner, heaviest and latest first.

    Counts split three ways because the remedies differ: open and
    in-progress findings need the owner's hands, resolved ones
    need a verifier's diary, and overdue ones need a manager.
    """
    as_of = validation.resolve_today(today)
    owners: dict[str, dict[str, object]] = {}
    for row in _outstanding_rows(store, as_of):
        entry = owners.setdefault(
            str(row["owner"]),
            {
                "owner": row["owner"],
                "unverified": 0,
                "overdue": 0,
                "critical_or_major": 0,
                "awaiting_verification": 0,
                "next_due": None,
            },
        )
        entry["unverified"] = int(str(entry["unverified"])) + 1
        if int(str(row["days_to_due"])) < 0:
            entry["overdue"] = int(str(entry["overdue"])) + 1
        if row["severity"] in ("critical", "major"):
            entry["critical_or_major"] = int(str(entry["critical_or_major"])) + 1
        if row["status"] == "resolved":
            entry["awaiting_verification"] = int(str(entry["awaiting_verification"])) + 1
        next_due = entry["next_due"]
        if next_due is None or str(row["due_date"]) < str(next_due):
            entry["next_due"] = row["due_date"]
    rows = list(owners.values())
    rows.sort(
        key=lambda row: (
            -int(str(row["overdue"])),
            -int(str(row["critical_or_major"])),
            -int(str(row["unverified"])),
            str(row["owner"]),
        )
    )
    return rows


def outcomes_by_type(store: Store) -> list[dict[str, object]]:
    """Audit outcomes per type, cancellations stated, never hidden."""
    rows: list[dict[str, object]] = []
    for audit_type in declarations.AUDIT_TYPES:
        audits = capa.list_audits(store, audit_type=audit_type, limit=10000)
        completed = [audit for audit in audits if audit.status == "completed"]
        outcomes = dict.fromkeys(declarations.AUDIT_OUTCOMES, 0)
        for audit in completed:
            outcomes[str(audit.outcome)] += 1
        rows.append(
            {
                "audit_type": audit_type,
                "planned": sum(1 for audit in audits if audit.status == "planned"),
                "in_progress": sum(1 for audit in audits if audit.status == "in_progress"),
                "completed": len(completed),
                "cancelled": sum(1 for audit in audits if audit.status == "cancelled"),
                **outcomes,
                "pass_rate_percent": validation.percent(outcomes["pass"], len(completed)),
            }
        )
    return rows


def repeat_areas(store: Store) -> list[dict[str, object]]:
    """Areas failing across distinct audits: systems, not incidents.

    A repeat area is the strongest argument this domain makes.
    One audit finding storage defects is a corrective action; the
    next auditor finding storage defects again means the action
    treated a symptom, and the remedy belongs in procedure,
    staffing, or equipment rather than another dated promise.
    """
    by_area: dict[str, dict[str, object]] = {}
    for row in _finding_rows(store):
        entry = by_area.setdefault(
            str(row["area"]),
            {
                "area": row["area"],
                "findings": 0,
                "unverified": 0,
                "verified": 0,
                "audit_codes": set(),
                "latest_conducted": None,
            },
        )
        entry["findings"] = int(str(entry["findings"])) + 1
        if row["status"] == "verified":
            entry["verified"] = int(str(entry["verified"])) + 1
        else:
            entry["unverified"] = int(str(entry["unverified"])) + 1
        codes = entry["audit_codes"]
        if isinstance(codes, set):
            codes.add(str(row["audit_code"]))
        conducted = row["conducted_date"]
        latest = entry["latest_conducted"]
        if conducted and (latest is None or str(conducted) > str(latest)):
            entry["latest_conducted"] = conducted
    rows = []
    for entry in by_area.values():
        codes = entry["audit_codes"]
        audit_count = len(codes) if isinstance(codes, set) else 0
        if audit_count < declarations.AUDIT_REPEAT_AREA_MIN_AUDITS:
            continue
        rows.append(
            {
                **{key: value for key, value in entry.items() if key != "audit_codes"},
                "audits_affected": audit_count,
                "audit_codes": sorted(codes) if isinstance(codes, set) else [],
            }
        )
    rows.sort(
        key=lambda row: (
            -int(str(row["audits_affected"])),
            -int(str(row["unverified"])),
            str(row["area"]),
        )
    )
    return rows


def ageing_report(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Unverified findings by age band, stale ones named individually."""
    as_of = validation.resolve_today(today)
    bands = dict.fromkeys(_AGE_BANDS, 0)
    stale: list[dict[str, object]] = []
    for row in _outstanding_rows(store, as_of):
        age = int(str(row["age_days"]))
        band = (
            "0_30_days"
            if age <= 30
            else "31_60_days"
            if age <= declarations.AUDIT_FINDING_STALE_DAYS
            else "61_90_days"
            if age <= 90
            else "over_90_days"
        )
        bands[band] += 1
        if age > declarations.AUDIT_FINDING_STALE_DAYS:
            stale.append(row)
    return {"as_of": as_of.isoformat(), "unverified_by_age_band": bands, "stale_findings": stale}


def audit_summary(
    store: Store, audit_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One audit whole: judgement, findings, and what still blocks it."""
    as_of = validation.resolve_today(today)
    audit = capa.get_audit(store, audit_id)
    findings = capa.audit_findings(store, audit_id)
    unverified = [finding for finding in findings if finding.unverified]
    return {
        "audit": audit.as_dict(),
        "findings": [finding.as_dict() for finding in findings],
        "findings_by_status": capa.findings_by_status(store, audit_id),
        "findings_by_severity": {
            severity: sum(1 for finding in findings if finding.severity == severity)
            for severity in declarations.AUDIT_FINDING_SEVERITIES
        },
        "unverified": len(unverified),
        "overdue": sum(1 for finding in unverified if finding.due_date < as_of),
        "recordable_outcomes": capa.recordable_outcomes(store, audit_id)
        if audit.status == "in_progress"
        else [],
    }


def verification_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Resolved findings awaiting a verifier, longest-waiting first.

    These are the cheapest closures in the programme: the work is
    claimed done and only a check stands between the bank and a
    verified fix. A long queue here is never a workload problem;
    it is a diary problem, and it ages findings into staleness
    while their owners believe them finished.
    """
    as_of = validation.resolve_today(today)
    rows = [_decorate(row, as_of) for row in _finding_rows(store) if row["status"] == "resolved"]
    for row in rows:
        resolved = datetime.date.fromisoformat(str(row["resolved_date"]))
        row["days_awaiting_verification"] = (as_of - resolved).days
    rows.sort(key=lambda row: (-int(str(row["days_awaiting_verification"])), str(row["code"])))
    return rows


def capa_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: late fixes, stale defects, slipped audits.

    Health is unforgiving about unverified criticals past due and
    planned audits whose date passed unstarted, because both are
    promises the register knows are broken. Ordinary backlog is
    workload, stated in the sections without crying wolf.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_findings(store, today=as_of)
    due_soon = due_soon_queue(store, today=as_of)
    ageing = ageing_report(store, today=as_of)
    slipped = [
        audit.as_dict()
        for audit in capa.list_audits(store, status="planned", limit=10000)
        if audit.scheduled_date < as_of
    ]
    critical_overdue = [row for row in overdue if row["severity"] == "critical"]
    awaiting = verification_queue(store, today=as_of)
    return validation.checked_dashboard(
        (len(critical_overdue), "{n} critical finding(s) unverified past their due date"),
        (len(overdue), "{n} finding(s) overdue awaiting a verified fix"),
        (
            len(due_soon),
            "{n} finding(s) due within" f" {declarations.AUDIT_DUE_WARNING_DAYS} days",
        ),
        (
            len(ageing["stale_findings"]),  # type: ignore[arg-type]
            "{n} finding(s) stale and still unverified",
        ),
        (len(slipped), "{n} planned audit(s) past their scheduled date unstarted"),
        (len(awaiting), "{n} resolved finding(s) awaiting a verifier"),
        as_of=as_of.isoformat(),
        audits_by_status=store.grouped_counts("quality_audits", "status"),
        findings_by_status=store.grouped_counts("audit_findings", "status"),
        heatmap=severity_area_heatmap(store),
        overdue_findings=overdue,
        due_soon=due_soon,
        slipped_audits=slipped,
        repeat_areas=repeat_areas(store),
        verification_queue=awaiting,
    )


__all__ = [
    "ageing_report",
    "audit_summary",
    "capa_dashboard",
    "due_soon_queue",
    "outcomes_by_type",
    "overdue_findings",
    "owner_workload",
    "repeat_areas",
    "severity_area_heatmap",
    "verification_queue",
]
