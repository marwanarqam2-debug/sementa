"""Interchange depth: briefings, guidance, grading, and previews.

The domain module enforces the gates; this module explains them to
the people standing at them. A briefing states one package as a
curator reads it before dispatch or verdict, checklists carry the
sequence for each phase, quality grading turns completeness and
open findings into one trackable score, and the accept/reject
previews run the decision's checks without recording anything --
what would block acceptance, what matching would reconcile, what
rejection would strand. Method notes state the MCPD field
definitions the scoring actually uses, so partner correspondence
and the register argue from the same page.
"""

import datetime
import typing

from sementa import (
    declarations,
    guidance,
    interchange,
    interchange_guidance,
    interchange_reports,
    validation,
)
from sementa.store import Store

# Bench guidance lives in interchange_guidance/interchange_glossary
# so this module stays about reading one package; the accessors are
# re-exported here because the CLI asks the depth module.
checklist = interchange_guidance.checklist
glossary = interchange_guidance.glossary
frequently_asked = interchange_guidance.frequently_asked


# MCPD descriptor definitions for the scored fields, in scoring order.
_MCPD_FIELDS: tuple[dict[str, object], ...] = (
    {
        "field": "institute_code",
        "descriptor": "INSTCODE",
        "requirement": "required",
        "meaning": "WIEWS institute code of the holding genebank",
        "check": "uppercase code, letters, digits, and hyphens",
    },
    {
        "field": "accession_number",
        "descriptor": "ACCENUMB",
        "requirement": "required",
        "meaning": "the holding institute's accession identifier",
        "check": "present and unique within the package; spaces warn",
    },
    {
        "field": "taxon_name",
        "descriptor": "GENUS + SPECIES",
        "requirement": "required",
        "meaning": "genus and species epithet, authority may follow",
        "check": "capitalised genus, lowercase epithet; genus alone warns",
    },
    {
        "field": "country_of_origin",
        "descriptor": "ORIGCTY",
        "requirement": "required",
        "meaning": "country where the material was collected or bred",
        "check": "ISO 3166-1 alpha-2 code, uppercase",
    },
    {
        "field": "biological_status",
        "descriptor": "SAMPSTAT",
        "requirement": "required",
        "meaning": "wild, weedy, landrace, cultivar, breeding line, or research material",
        "check": "closed vocabulary; recorded unknown warns",
    },
    {
        "field": "acquisition_date",
        "descriptor": "ACQDATE",
        "requirement": "required",
        "meaning": "date the holding institute acquired the accession",
        "check": "ISO date, not in the future",
    },
    {
        "field": "collecting_number",
        "descriptor": "COLLNUMB",
        "requirement": "recommended",
        "meaning": "collector's original number for the gathering",
        "check": "presence only; blank warns, never blocks",
    },
)


def package_briefing(
    store: Store,
    package_id: int,
    *,
    today: datetime.date | None = None,
) -> str:
    """One package as a curator reads it before dispatch or verdict."""
    package = interchange.get_package(store, package_id)
    summary = interchange_reports.package_summary(store, package_id)
    day = validation.resolve_today(today)
    lines = [
        f"PACKAGE {package.code} -- {package.direction} with {package.partner_name}",
        f"Standard {package.standard}; status {package.status};"
        f" contact {package.contact or 'unnamed'}.",
        f"Records: {summary['records']} loaded, {package.record_count} declared"
        f" ({'matching' if summary['count_matches'] else 'NOT matching'});"
        f" mean completeness {summary['mean_completeness']}%.",
    ]
    by_status = typing.cast(dict[str, object], summary["records_by_status"])
    lines.append(
        "Verdicts: " + ", ".join(f"{count} {status}" for status, count in by_status.items()) + "."
    )
    open_issues = typing.cast(dict[str, object], summary["open_issues"])
    lines.append(
        "Open issues: "
        + ", ".join(f"{count} {severity}" for severity, count in open_issues.items())
        + "."
    )
    lines.append(
        f"Checksum {'recorded' if package.checksum else 'MISSING'};"
        f" validated {package.validated_date or 'never'};"
        f" sent {package.sent_date or '-'}; received {package.received_date or '-'};"
    )
    if package.status in ("accepted", "rejected"):
        lines.append(
            f"Decided {package.status} on {package.decided_date}:"
            f" {package.decision_reason or 'no reason recorded'}"
        )
    if package.status == "validated" and package.validated_date is not None:
        waiting = (day - package.validated_date).days
        if waiting > declarations.INTERCHANGE_STALE_DAYS:
            lines.append(f"Validated {waiting} days ago; dispatch is overdue.")
    if not package.outbound and summary["records"]:
        report = interchange.match_report(store, package_id)
        lines.append(
            f"Matching: {report['matched']} of {report['records']} records match local"
            f" accessions ({report['matched_percent']}%),"
            f" {report['with_discrepancies']} with discrepancies."
        )
    return "\n".join(lines)


def package_quality(
    store: Store,
    package_id: int,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Audit-readiness score and findings for one package.

    The score starts from mean record completeness -- the data itself
    -- and deducts for the ledger around it: open errors, a count
    that does not match its declaration, a missing checksum once
    validated, no named contact. A complete package badly filed and
    a tidy package of thin records both score as what they are.
    """
    package = interchange.get_package(store, package_id)
    summary = interchange_reports.package_summary(store, package_id)
    mean = summary["mean_completeness"]
    grade = guidance.Deductions(float(str(mean)) if mean is not None else 0.0)
    by_status = typing.cast(dict[str, object], summary["records_by_status"])
    open_issues = typing.cast(dict[str, object], summary["open_issues"])
    grade.note("no records loaded", when=not summary["records"])
    grade.deduct(
        min(20.0, int(str(by_status["unchecked"])) * 2.0),
        f"{by_status['unchecked']} record(s) never validated",
        when=bool(by_status["unchecked"]),
    )
    grade.note(f"{by_status['error']} record(s) with error verdicts", when=bool(by_status["error"]))
    grade.deduct(
        min(30.0, int(str(open_issues["error"])) * 10.0),
        f"{open_issues['error']} open error issue(s)",
        when=bool(open_issues["error"]),
    )
    grade.deduct(
        min(10.0, int(str(open_issues["warning"])) * 2.0),
        f"{open_issues['warning']} open warning issue(s)",
        when=bool(open_issues["warning"]),
    )
    grade.deduct(
        15.0,
        "declared record_count does not match records loaded",
        when=bool(summary["records"] and not summary["count_matches"]),
    )
    grade.deduct(
        10.0,
        "no checksum binding the exchanged bytes",
        when=package.status != "draft" and not package.checksum,
    )
    grade.deduct(5.0, "no named contact for the partner exchange", when=not package.contact)
    grade.score = min(100.0, grade.score)
    return grade.payload(
        "package_code",
        package.code,
        partner_name=package.partner_name,
        direction=package.direction,
        status=package.status,
        mean_completeness=mean,
    )


def portfolio_quality(
    store: Store,
    *,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Every package graded, worst first."""
    rows = [
        package_quality(store, package.id, today=today)
        for package in interchange.list_packages(store)
    ]
    return sorted(rows, key=lambda row: float(str(row["score"])))


def accept_preview(store: Store, package_id: int) -> dict[str, object]:
    """What accepting this package would require and reconcile.

    Blockers mirror decide_package's gates exactly, so a preview
    saying ready is a decision that will record; the matching block
    is inbound-only, since outbound acceptance reconciles nothing
    locally -- it files the partner's verdict.
    """
    package = interchange.get_package(store, package_id)
    summary = interchange_reports.package_summary(store, package_id)
    blockers: list[str] = []
    if package.status not in ("sent", "received"):
        blockers.append(f"package is {package.status}; acceptance follows dispatch")
    open_issues = typing.cast(dict[str, object], summary["open_issues"])
    if open_issues["error"]:
        blockers.append(f"{open_issues['error']} open error issue(s) must settle or waive")
    if not summary["count_matches"]:
        blockers.append("declared record_count does not match records loaded")
    preview: dict[str, object] = {
        "package_code": package.code,
        "direction": package.direction,
        "status": package.status,
        "ready": not blockers,
        "blockers": blockers,
        "records": summary["records"],
        "records_by_status": summary["records_by_status"],
        "mean_completeness": summary["mean_completeness"],
        "open_issues": open_issues,
    }
    if not package.outbound:
        report = interchange.match_report(store, package_id)
        preview["matching"] = {
            "matched": report["matched"],
            "unmatched": report["unmatched"],
            "matched_percent": report["matched_percent"],
            "with_discrepancies": report["with_discrepancies"],
            "unmatched_numbers": [
                str(row["accession_number"])
                for row in typing.cast(list[dict[str, object]], report["unmatched_records"])
            ],
        }
    preview["reading"] = (
        "ready to accept; the verdict will record as previewed"
        if not blockers
        else "not acceptable yet; clear the blockers first"
    )
    return preview


def reject_preview(store: Store, package_id: int) -> dict[str, object]:
    """What rejecting this package would strand and settle.

    Rejection is never blocked by findings, so the preview is about
    consequence: records that will not reconcile, issues that close
    with the package undecided, and whether this partner has been
    rejected before -- a pattern worth a conversation, not a form.
    """
    package = interchange.get_package(store, package_id)
    summary = interchange_reports.package_summary(store, package_id)
    history = {str(row["partner_name"]): row for row in interchange_reports.partner_history(store)}
    partner = history.get(package.partner_name, {})
    ready = package.status in ("sent", "received")
    preview: dict[str, object] = {
        "package_code": package.code,
        "direction": package.direction,
        "status": package.status,
        "ready": ready,
        "blockers": [] if ready else [f"package is {package.status}; rejection follows dispatch"],
        "records_stranded": summary["records"],
        "records_by_status": summary["records_by_status"],
        "open_issues": summary["open_issues"],
        "partner_prior_rejections": int(str(partner.get("rejected") or 0)),
        "partner_acceptance_percent": partner.get("acceptance_percent"),
        "reason_required": True,
    }
    if not package.outbound:
        report = interchange.match_report(store, package_id)
        preview["matched_records_forgone"] = report["matched"]
    preview["reading"] = (
        "rejection records with a reason; stranded records stay in the"
        " ledger as the history of what was refused"
        if ready
        else "not rejectable yet; the package has not crossed"
    )
    return preview


def method_notes(store: Store) -> dict[str, object]:
    """The interchange method as structured notes, MCPD fields included."""
    return {
        "notes": [
            "Snapshot and delta exchanges are different contracts: absence "
            "is evidence in one and meaningless in the other, so the "
            "manifest must declare which.",
            "Tombstone records keep partner copies honest when accessions "
            "are lost, merged, or withdrawn between exchanges.",
            "Identity fields -- number, DOI, taxon determination, origin, "
            "rights -- carry a per-accession change log because partners "
            "cite them.",
            "Placeholder values are scored as absence only when recognised; "
            "unknown, dashes, and zero coordinates must be normalised to "
            "blanks at source.",
            "Collecting source, crop name, and accession name are "
            "partner-facing descriptors, not decoration; farmers and "
            "breeders search by them.",
            "Availability, embargo, and MLS status govern use after "
            "acceptance, so they are checked at verdict and again before "
            "publication.",
            "A duplicated DOI inside one package is an identity collision "
            "to resolve by evidence, never a finding a waiver can absorb.",
            "Half-keys such as donor number without donor institute cannot "
            "triangulate duplicates and are reported as their own finding "
            "class.",
            "Trial packages, failed uploads, and abandoned drafts stay in "
            "the ledger so gaps in the package sequence are explained.",
            "Archive verification is scheduled work: artefacts are "
            "re-opened and re-checksummed, because storage corruption "
            "announces itself to no one.",
        ],
        "standards": list(declarations.INTERCHANGE_STANDARDS),
        "mcpd_fields": [dict(field) for field in _MCPD_FIELDS],
        "scoring": {
            "formula": "present-and-error-free scored fields over scored fields, percent",
            "required_fields": list(declarations.INTERCHANGE_REQUIRED_FIELDS),
            "recommended_fields": list(declarations.INTERCHANGE_RECOMMENDED_FIELDS),
            "warnings": "lower the record verdict, not the score",
            "bands": "complete 100, good 85+, partial 60+, poor below 60",
        },
        "gates": {
            "validation_pass": "records present, declared count matching, no open errors",
            "dispatch": "validated, checksum recorded, no open errors; direction-aware",
            "acceptance": "dispatched, no open errors, either direction",
            "rejection": "dispatched, reason required, findings never block",
            "waiver": "reason required; waived findings are not re-raised",
        },
        "lifecycle": {
            "statuses": list(declarations.INTERCHANGE_PACKAGE_STATUSES),
            "transitions": {
                status: list(targets)
                for status, targets in declarations.INTERCHANGE_PACKAGE_TRANSITIONS.items()
            },
            "direction_rule": "outbound is sent, inbound is received",
        },
        "thresholds": {
            "stale_days": declarations.INTERCHANGE_STALE_DAYS,
            "verdict_stale_days": declarations.INTERCHANGE_VERDICT_STALE_DAYS,
            "issue_stale_days": declarations.INTERCHANGE_ISSUE_STALE_DAYS,
        },
    }
