"""CLI handlers for public catalogue editions, curation, and releases."""

import argparse
import hashlib

from sementa import (
    catalogue,
    catalogue_analysis,
    catalogue_briefing,
    catalogue_checklist,
    catalogue_entries,
    catalogue_export,
    catalogue_history,
    catalogue_methods,
    catalogue_quality,
    catalogue_reports,
    catalogue_scenarios,
)
from sementa import cli_support as cli
from sementa.errors import ValidationError
from sementa.store import Store

_CATALOGUE_COMMANDS = (
    (
        "create",
        "open a draft catalogue edition",
        "--code! --title! --version-label! --audience=public@CATALOGUE_AUDIENCES"
        " --licence=CC_BY_4.0@CATALOGUE_LICENCES --embargo-until --editor="
        " --introduction= --supersedes-id:int ...notes",
    ),
    (
        "list",
        "list catalogue editions",
        "--status@CATALOGUE_EDITION_STATUSES --audience@CATALOGUE_AUDIENCES"
        " --licence@CATALOGUE_LICENCES ...page",
    ),
    ("show", "one edition with curation balance and releases", "edition_id:int"),
    (
        "revise",
        "revise draft edition metadata",
        "edition_id:int --title --version-label --licence@CATALOGUE_LICENCES"
        " --embargo-until --clear-embargo+ --editor --introduction --notes",
    ),
    (
        "curate",
        "decide one accession's place in an edition",
        "edition_id:int --accession-id!:int --decision=included@CATALOGUE_DECISIONS"
        " --exclusion-reason= --featured+ --display-name= --public-note="
        " --display-order:int ...notes",
    ),
    ("entries", "every curation decision in one edition", "edition_id:int"),
    (
        "revise-entry",
        "change a curation decision in an editable edition",
        "entry_id:int --decision@CATALOGUE_DECISIONS --exclusion-reason"
        " --featured:int --display-name --public-note --display-order:int --notes",
    ),
    ("remove-entry", "drop a mistaken entry from an editable edition", "entry_id:int"),
    ("refresh", "re-snapshot included entries from live stock", "edition_id:int"),
    ("submit", "send a draft edition for review", "edition_id:int"),
    ("return", "return an edition from review to draft", "edition_id:int ...reason"),
    ("publish", "publish a reviewed edition, freezing its snapshot", "edition_id:int"),
    ("withdraw", "withdraw an edition, reason on record", "edition_id:int --reason!"),
    (
        "release",
        "render and record one issued release of a published edition",
        "edition_id:int --format=csv@CATALOGUE_RELEASE_FORMATS"
        " --channel=web@CATALOGUE_RELEASE_CHANNELS --released-by="
        " --released-date ...notes",
    ),
    ("releases", "release history of one edition", "edition_id:int"),
    ("completeness", "share of the active collection an edition decided", "edition_id:int"),
    ("featured", "featured coverage by family in one edition", "edition_id:int"),
    ("stale", "published editions gone stale (exit 1 if any)", "--stale-days=365:int"),
    ("embargo", "embargo queue, soonest lift first"),
    ("audiences", "current published edition per audience"),
    ("export-csv", "published edition as CSV (banded if public)", "edition_id:int"),
    ("export-html", "published edition as a standalone HTML page", "edition_id:int"),
    ("export-text", "published edition as a plain-text summary", "edition_id:int"),
    ("dashboard", "catalogue publishing health (exit 1 if attention)"),
    ("briefing", "one edition as an editor reads it", "edition_id:int"),
    ("manifest", "issued renderings with checksums", "edition_id:int"),
    ("docket", "exclusions and thin featured entries", "edition_id:int"),
    ("reach", "published editions and releases per audience"),
    ("bands", "availability band distribution with reading", "edition_id:int"),
    ("balance", "featured balance against family breadth", "edition_id:int"),
    ("licence-review", "editions needing editor attention"),
    ("checklist", "ordered steps for one catalogue phase", "phase"),
    ("audience-guidance", "what one audience may see", "audience@CATALOGUE_AUDIENCES"),
    ("glossary", "catalogue terms in teaching order"),
    ("faq", "questions new editors ask first"),
    ("timeline", "one edition's life as dated events", "edition_id:int"),
    ("history", "publishing cadence across years"),
    ("annual", "the publishing year as narrative", "year:int"),
    ("methods", "catalogue definitions and thresholds"),
    ("quality", "audit-readiness grade for one edition", "edition_id:int"),
    ("portfolio-quality", "every edition graded, worst first"),
    ("preview-successor", "what a successor must re-decide", "edition_id:int"),
    (
        "preview-audience",
        "what changing audience would expose",
        "edition_id:int audience@CATALOGUE_AUDIENCES",
    ),
    ("preview-withdrawal", "what withdrawal would strand", "edition_id:int"),
)


def _revise_entry(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    featured = None
    if args.featured is not None:
        if args.featured not in (0, 1):
            raise ValidationError(f"featured must be 0 or 1: {args.featured}")
        featured = bool(args.featured)
    entry = catalogue_entries.revise_entry(
        store,
        args.entry_id,
        decision=args.decision,
        exclusion_reason=args.exclusion_reason,
        featured=featured,
        display_name=args.display_name,
        public_note=args.public_note,
        display_order=args.display_order,
        notes=args.notes,
    )
    return entry.as_dict(), 0


def _release(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    # Render first so the release record carries the checksum of the
    # exact bytes issued; a refused rendering writes nothing.
    rendered = catalogue_export.render_edition(store, args.edition_id, args.format)
    release = catalogue.record_release(
        store,
        args.edition_id,
        format=args.format,
        channel=args.channel,
        released_by=args.released_by,
        released_date=args.released_date,
        checksum=hashlib.sha256(rendered.encode("utf-8")).hexdigest(),
        notes=args.notes,
    )
    return release.as_dict(), 0


def _export_csv(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return catalogue_export.edition_csv(store, args.edition_id).text.rstrip("\n"), 0


def _export_html(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return catalogue_export.edition_html(store, args.edition_id).rstrip("\n"), 0


def _export_text(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    return catalogue_export.edition_text(store, args.edition_id).rstrip("\n"), 0


_CATALOGUE_HANDLERS: dict[str, cli.Handler] = {
    "create": cli.record(
        catalogue.create_edition,
        "code title version_label audience licence embargo_until editor"
        " introduction supersedes_id notes",
    ),
    "list": cli.listing(catalogue.list_editions, "status audience licence limit offset"),
    "show": cli.answer(catalogue.edition_summary, by="edition_id"),
    "revise": cli.record(
        catalogue.revise_edition,
        "title version_label licence embargo_until clear_embargo editor" " introduction notes",
        by="edition_id",
    ),
    "curate": cli.record(
        catalogue_entries.curate_entry,
        "accession_id decision exclusion_reason featured display_name"
        " public_note display_order notes",
        by="edition_id",
    ),
    "entries": cli.listing(catalogue.list_entries, by="edition_id"),
    "revise-entry": _revise_entry,
    "remove-entry": cli.record(catalogue_entries.remove_entry, by="entry_id"),
    "refresh": cli.record(catalogue_entries.refresh_snapshots, by="edition_id"),
    "submit": cli.record(catalogue.submit_edition, by="edition_id"),
    "return": cli.record(catalogue.return_edition, "reason", by="edition_id"),
    "publish": cli.record(catalogue.publish_edition, by="edition_id"),
    "withdraw": cli.record(catalogue.withdraw_edition, "reason", by="edition_id"),
    "release": _release,
    "releases": cli.listing(catalogue.list_releases, by="edition_id"),
    "completeness": cli.answer(catalogue_reports.completeness, by="edition_id"),
    "featured": cli.answer(catalogue_reports.featured_coverage, by="edition_id"),
    "stale": cli.flagged_answer(catalogue_reports.stale_editions, "stale_days"),
    "embargo": cli.answer(catalogue_reports.embargo_queue),
    "audiences": cli.answer(catalogue_reports.audience_overview),
    "export-csv": _export_csv,
    "export-html": _export_html,
    "export-text": _export_text,
    "dashboard": cli.dashboard(catalogue_reports.catalogue_dashboard),
    "briefing": cli.answer(catalogue_briefing.edition_briefing, by="edition_id"),
    "manifest": cli.answer(catalogue_briefing.release_manifest, by="edition_id"),
    "docket": cli.answer(catalogue_briefing.curation_docket, by="edition_id"),
    "reach": cli.answer(catalogue_analysis.audience_reach),
    "bands": cli.answer(catalogue_analysis.band_distribution, by="edition_id"),
    "balance": cli.answer(catalogue_analysis.featured_balance, by="edition_id"),
    "licence-review": cli.answer(catalogue_analysis.licence_review),
    "checklist": cli.answer(catalogue_checklist.checklist, "phase"),
    "audience-guidance": cli.answer(catalogue_checklist.audience_guidance, "audience"),
    "glossary": cli.answer(catalogue_checklist.glossary),
    "faq": cli.answer(catalogue_checklist.frequently_asked),
    "timeline": cli.answer(catalogue_history.edition_timeline, by="edition_id"),
    "history": cli.answer(catalogue_history.portfolio_history),
    "annual": cli.answer(catalogue_history.annual_report, "year"),
    "methods": cli.answer(catalogue_methods.method_notes),
    "quality": cli.answer(catalogue_quality.edition_quality, by="edition_id"),
    "portfolio-quality": cli.answer(catalogue_quality.portfolio_quality),
    "preview-successor": cli.answer(catalogue_scenarios.successor_preview, by="edition_id"),
    "preview-audience": cli.answer(
        catalogue_scenarios.audience_preview, "audience", by="edition_id"
    ),
    "preview-withdrawal": cli.answer(catalogue_scenarios.withdrawal_preview, by="edition_id"),
}


GROUP = cli.Group(
    "catalogue",
    "public catalogue editions and publishing",
    _CATALOGUE_COMMANDS,
    _CATALOGUE_HANDLERS,
)
