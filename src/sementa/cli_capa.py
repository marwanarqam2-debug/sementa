"""CLI handlers for quality audits, findings, and corrective actions.

The group is "capa" because the obvious names are taken: the
top-level "audit" command reads the audit log, and "quality"
reads data quality. Command names follow the work instead --
plan, start, complete, raise, resolve, verify -- so typing a
step reminds the curator of its gates: completion demands an
outcome the findings permit, verification demands a person who
is not the owner. Reports that demand action exit nonzero:
overdue findings, findings due inside the warning window, and
an unhealthy dashboard fail loudly in cron while there is still
time to book a verifier. Guidance commands answer without any
audit on record, keeping training material available on a fresh
checkout. Preview commands sit beside the gated operations they
rehearse, so whoever finds complete also finds preview-complete.
"""

from sementa import capa, capa_depth, capa_reports
from sementa import cli_support as cli

_CAPA_COMMANDS = (
    (
        "plan",
        "put a quality audit on the calendar",
        "--code! --audit-type!@AUDIT_TYPES --scope-area!@AUDIT_SCOPE_AREAS"
        " --auditor! --scheduled-date! ...notes",
    ),
    (
        "audit-list",
        "list quality audits",
        "--status@AUDIT_STATUSES --audit-type@AUDIT_TYPES"
        " --scope-area@AUDIT_SCOPE_AREAS --outcome@AUDIT_OUTCOMES --auditor ...page",
    ),
    ("audit-show", "one quality audit by id", "audit_id:int"),
    ("start", "begin fieldwork, stamping the conducted date", "audit_id:int --conducted-date"),
    (
        "complete",
        "record the outcome the findings permit",
        "audit_id:int --outcome!@AUDIT_OUTCOMES ...notes",
    ),
    ("cancel", "call an audit off, reason on record", "audit_id:int --reason!"),
    (
        "raise",
        "record one proved defect against an audit",
        "--code! --audit-id!:int --severity!@AUDIT_FINDING_SEVERITIES"
        " --area!@AUDIT_SCOPE_AREAS --description! --owner! --due-date! ...notes",
    ),
    (
        "finding-list",
        "list audit findings",
        "--status@AUDIT_FINDING_STATUSES --severity@AUDIT_FINDING_SEVERITIES"
        " --area@AUDIT_SCOPE_AREAS --audit-id:int --owner ...page",
    ),
    ("finding-show", "one audit finding by id", "finding_id:int"),
    ("finding-start", "the owner picks a finding up", "finding_id:int"),
    (
        "resolve",
        "claim the corrective action landed",
        "finding_id:int --corrective-action! --resolved-date",
    ),
    (
        "verify",
        "close a finding, verifier never the owner",
        "finding_id:int --verified-by! --verified-date",
    ),
    ("overdue", "unverified findings past due (exit 1 if any)"),
    ("due-soon", "findings due inside the warning window (exit 1 if any)", "--within-days=14:int"),
    ("verify-queue", "resolved findings awaiting a verifier, longest first"),
    ("heatmap", "unverified exposure by area and severity"),
    ("owners", "corrective load per owner, heaviest first"),
    ("outcomes", "audit outcomes by type, cancellations stated"),
    ("repeats", "areas failing across distinct audits"),
    ("ageing", "unverified findings by age band, stale named"),
    ("dashboard", "corrective-action health (exit 1 if attention)"),
    ("briefing", "the backlog as managers read it"),
    ("audit-briefing", "one audit's standing and reading", "audit_id:int"),
    ("checklist", "ordered steps for one audit phase", "phase"),
    ("glossary", "audit and corrective-action terms in teaching order"),
    ("faq", "questions finding owners ask first"),
    ("quality", "housekeeping grade for one audit", "audit_id:int"),
    ("portfolio-quality", "every demanding audit graded, worst first"),
    (
        "preview-complete",
        "whether an outcome would record, writing nothing",
        "audit_id:int --outcome!@AUDIT_OUTCOMES",
    ),
    (
        "preview-verify",
        "whether verification would land, segregation checked",
        "finding_id:int --verified-by=",
    ),
    ("methods", "corrective-action definitions and thresholds"),
)

_CAPA_HANDLERS: dict[str, cli.Handler] = {
    "plan": cli.record(
        capa.plan_audit,
    ),
    "audit-list": cli.listing(
        capa.list_audits,
    ),
    "audit-show": cli.record(capa.get_audit, by="audit_id"),
    "start": cli.record(capa.start_audit, by="audit_id"),
    "complete": cli.record(capa.complete_audit, by="audit_id"),
    "cancel": cli.record(capa.cancel_audit, by="audit_id"),
    "raise": cli.record(
        capa.raise_finding,
    ),
    "finding-list": cli.listing(
        capa.list_findings,
    ),
    "finding-show": cli.record(capa.get_finding, by="finding_id"),
    "finding-start": cli.record(capa.start_finding, by="finding_id"),
    "resolve": cli.record(capa.resolve_finding, by="finding_id"),
    "verify": cli.record(capa.verify_finding, by="finding_id"),
    "overdue": cli.flagged_answer(capa_reports.overdue_findings),
    "due-soon": cli.flagged_answer(
        capa_reports.due_soon_queue,
    ),
    "verify-queue": cli.answer(capa_reports.verification_queue),
    "heatmap": cli.answer(capa_reports.severity_area_heatmap),
    "owners": cli.answer(capa_reports.owner_workload),
    "outcomes": cli.answer(capa_reports.outcomes_by_type),
    "repeats": cli.answer(capa_reports.repeat_areas),
    "ageing": cli.answer(capa_reports.ageing_report),
    "dashboard": cli.dashboard(capa_reports.capa_dashboard),
    "briefing": cli.answer(capa_depth.briefing),
    "audit-briefing": cli.answer(capa_depth.audit_briefing, by="audit_id"),
    "checklist": cli.answer(
        capa_depth.checklist,
    ),
    "glossary": cli.answer(capa_depth.glossary),
    "faq": cli.answer(capa_depth.frequently_asked),
    "quality": cli.answer(capa_depth.audit_quality, by="audit_id"),
    "portfolio-quality": cli.answer(capa_depth.portfolio_quality),
    "preview-complete": cli.answer(capa_depth.complete_preview, by="audit_id"),
    "preview-verify": cli.answer(capa_depth.verify_preview, by="finding_id"),
    "methods": cli.answer(capa_depth.method_notes),
}

GROUP = cli.Group(
    "capa",
    "quality audits, findings, and corrective actions",
    _CAPA_COMMANDS,
    _CAPA_HANDLERS,
)
