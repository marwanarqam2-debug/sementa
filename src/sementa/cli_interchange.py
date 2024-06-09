"""CLI handlers for passport-data interchange packages and issues."""

import argparse

from sementa import cli_support as cli
from sementa import interchange, interchange_depth, interchange_reports
from sementa.store import Store

_INTERCHANGE_COMMANDS = (
    (
        "create",
        "register a draft exchange package",
        "--code! --partner-name! --direction=outbound@INTERCHANGE_DIRECTIONS"
        " --standard=MCPD_v2_1@INTERCHANGE_STANDARDS --record-count=0:int"
        " --checksum= --contact= ...notes",
    ),
    (
        "list",
        "list exchange packages",
        "--status@INTERCHANGE_PACKAGE_STATUSES --direction@INTERCHANGE_DIRECTIONS"
        " --standard@INTERCHANGE_STANDARDS ...page",
    ),
    ("show", "one package with verdicts and open issues", "package_id:int"),
    (
        "revise",
        "revise draft package metadata",
        "package_id:int --partner-name --standard@INTERCHANGE_STANDARDS"
        " --record-count:int --checksum --clear-checksum+ --contact --notes",
    ),
    (
        "add-record",
        "load one passport record into a draft package",
        "package_id:int --accession-number! --institute-code= --taxon-name="
        " --country-of-origin= --biological-status= --acquisition-date="
        " --collecting-number=",
    ),
    ("records", "every passport record in one package", "package_id:int"),
    ("remove-record", "drop a mistaken record from a draft package", "record_id:int"),
    ("validate", "score records and pass or hold a draft package", "package_id:int"),
    ("return", "return a validated package to draft", "package_id:int ...reason"),
    (
        "dispatch",
        "send an outbound or receive an inbound validated package",
        "package_id:int --checksum= --event-date",
    ),
    ("accept", "record acceptance of a dispatched package", "package_id:int --reason="),
    ("reject", "record rejection, reason on record", "package_id:int --reason!"),
    ("archive", "file a decided or abandoned package", "package_id:int ...reason"),
    ("issues", "every issue standing against one package", "package_id:int"),
    (
        "add-issue",
        "raise a curator finding against a package or record",
        "package_id:int --severity=warning@INTERCHANGE_ISSUE_SEVERITIES"
        " --field-name! --message! --record-id:int",
    ),
    ("resolve-issue", "mark an issue fixed", "issue_id:int --reason="),
    ("waive-issue", "accept a finding as-is, reason on record", "issue_id:int --reason!"),
    ("match", "inbound records matched to local accessions", "package_id:int"),
    ("dashboard", "interchange ledger health (exit 1 if attention)"),
    ("distribution", "completeness bands across the ledger"),
    ("package-distribution", "completeness bands in one package", "package_id:int"),
    ("partners", "exchange history per partner"),
    ("ageing", "open issues by severity and age"),
    ("standards", "volume and quality per claimed standard"),
    ("attention", "packages awaiting action (exit 1 if any)"),
    ("briefing", "one package as a curator reads it", "package_id:int"),
    ("checklist", "ordered steps for one interchange phase", "phase"),
    ("glossary", "interchange terms in teaching order"),
    ("faq", "questions new interchange curators ask first"),
    ("quality", "audit-readiness grade for one package", "package_id:int"),
    ("portfolio-quality", "every package graded, worst first"),
    ("preview-accept", "what acceptance would require and reconcile", "package_id:int"),
    ("preview-reject", "what rejection would strand", "package_id:int"),
    ("methods", "MCPD field definitions, scoring, and gates"),
)


def _return(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    package = interchange.transition_package(store, args.package_id, "draft", reason=args.reason)
    return package.as_dict(), 0


def _archive(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    package = interchange.transition_package(store, args.package_id, "archived", reason=args.reason)
    return package.as_dict(), 0


def _accept(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    package = interchange.decide_package(
        store, args.package_id, outcome="accepted", reason=args.reason
    )
    return package.as_dict(), 0


def _reject(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    package = interchange.decide_package(
        store, args.package_id, outcome="rejected", reason=args.reason
    )
    return package.as_dict(), 0


def _resolve_issue(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    issue = interchange.close_issue(store, args.issue_id, status="resolved", reason=args.reason)
    return issue.as_dict(), 0


def _waive_issue(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    issue = interchange.close_issue(store, args.issue_id, status="waived", reason=args.reason)
    return issue.as_dict(), 0


_INTERCHANGE_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        interchange.create_package,
        "code partner_name direction standard record_count checksum contact notes",
    ),
    "list": cli.listing(interchange.list_packages, "status direction standard limit offset"),
    "show": cli.answer(interchange_reports.package_summary, by="package_id"),
    "revise": cli.record(
        interchange.revise_package,
        "partner_name standard record_count checksum clear_checksum contact notes",
        by="package_id",
    ),
    "add-record": cli.record(
        interchange.add_record,
        "accession_number institute_code taxon_name country_of_origin"
        " biological_status acquisition_date collecting_number",
        by="package_id",
    ),
    "records": cli.listing(interchange.list_records, by="package_id"),
    "remove-record": cli.record(interchange.remove_record, by="record_id"),
    "validate": cli.answer(interchange.validate_package, by="package_id"),
    "return": _return,
    "dispatch": cli.record(interchange.dispatch_package, "checksum event_date", by="package_id"),
    "accept": _accept,
    "reject": _reject,
    "archive": _archive,
    "issues": cli.listing(interchange.list_issues, by="package_id"),
    "add-issue": cli.record(
        interchange.add_issue, "severity field_name message record_id", by="package_id"
    ),
    "resolve-issue": _resolve_issue,
    "waive-issue": _waive_issue,
    "match": cli.answer(interchange.match_report, by="package_id"),
    "dashboard": cli.dashboard(interchange_reports.interchange_dashboard),
    "distribution": cli.answer(interchange_reports.completeness_distribution),
    "package-distribution": cli.answer(
        interchange_reports.completeness_distribution, by="package_id"
    ),
    "partners": cli.answer(interchange_reports.partner_history),
    "ageing": cli.answer(interchange_reports.issue_ageing),
    "standards": cli.answer(interchange_reports.standard_coverage),
    "attention": cli.flagged_answer(interchange_reports.attention_list),
    "briefing": cli.answer(interchange_depth.package_briefing, by="package_id"),
    "checklist": cli.answer(interchange_depth.checklist, "phase"),
    "glossary": cli.answer(interchange_depth.glossary),
    "faq": cli.answer(interchange_depth.frequently_asked),
    "quality": cli.answer(interchange_depth.package_quality, by="package_id"),
    "portfolio-quality": cli.answer(interchange_depth.portfolio_quality),
    "preview-accept": cli.answer(interchange_depth.accept_preview, by="package_id"),
    "preview-reject": cli.answer(interchange_depth.reject_preview, by="package_id"),
    "methods": cli.answer(interchange_depth.method_notes),
}

GROUP = cli.Group(
    "interchange",
    "MCPD passport-data exchange packages with partner genebanks",
    _INTERCHANGE_COMMANDS,
    _INTERCHANGE_HANDLERS,
)
