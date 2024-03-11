"""Interchange validation: MCPD scoring, package runs, and issues.

Split from interchange.py at the seam catalogue uses for its entries:
the package register and lifecycle stay there, while judging the
passport data -- completeness scoring against the MCPD core, the
validation run that materialises findings as issues, and resolving
or waiving those findings -- lives here and is re-exported.
"""

import datetime
import re
import typing

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.interchange import (
    InterchangeIssue,
    InterchangeRecord,
    _require_draft,
    get_issue,
    get_package,
    get_record,
    list_records,
    open_issue_count,
)
from sementa.store import Store, transactional

_INSTITUTE = re.compile(r"^[A-Z0-9][A-Z0-9-]{1,19}$")
_COUNTRY = re.compile(r"^[A-Z]{2}$")
_TAXON = re.compile(r"^[A-Z][a-z]+(?: [a-z][a-z-]+)?(?: .+)?$")  # genus, epithet, authority


def assess_record(
    record: InterchangeRecord, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Completeness score, verdict, and findings for one record. A scored
    field counts when present and free of error findings; warnings lower
    the verdict, not the score, beyond the absent recommended field."""
    day = validation.resolve_today(today)
    findings: list[tuple[str, str, str]] = []

    def add(field: str, severity: str, message: str) -> None:
        findings.append((field, severity, message))

    shapes = (
        ("institute_code", record.institute_code, _INSTITUTE, "an uppercase institute code"),
        ("taxon_name", record.taxon_name, _TAXON, "a capitalised genus and epithet"),
        ("country_of_origin", record.country_of_origin, _COUNTRY, "an ISO alpha-2 code"),
    )
    for field, value, pattern, shape in shapes:
        if not value:
            add(field, "error", f"{field} is required by the MCPD core but blank")
        elif not pattern.match(value):
            add(field, "error", f"{field} must be {shape}")
    if " " in record.accession_number:
        add("accession_number", "warning", "accession_number contains spaces")
    if record.taxon_name and " " not in record.taxon_name and _TAXON.match(record.taxon_name):
        add("taxon_name", "warning", "taxon_name gives genus only, no species")
    if not record.biological_status:
        add(
            "biological_status", "error", "biological_status is required by the MCPD core but blank"
        )
    elif record.biological_status not in declarations.BIOLOGICAL_STATUSES:
        add("biological_status", "error", "biological_status is outside the MCPD vocabulary")
    elif record.biological_status == "unknown":
        add("biological_status", "warning", "biological_status is recorded as unknown")
    if not record.acquisition_date:
        add("acquisition_date", "error", "acquisition_date is required by the MCPD core but blank")
    else:
        try:
            acquired = datetime.date.fromisoformat(record.acquisition_date)
        except ValueError:
            add("acquisition_date", "error", "acquisition_date must be an ISO date")
        else:
            if acquired > day:
                add("acquisition_date", "error", "acquisition_date is in the future")
    if not record.collecting_number:
        add("collecting_number", "warning", "collecting_number is recommended but blank")
    error_fields = {field for field, severity, _ in findings if severity == "error"}
    satisfied = sum(
        1
        for field in declarations.INTERCHANGE_SCORED_FIELDS
        if str(getattr(record, field)).strip() and field not in error_fields
    )
    severities = {severity for _, severity, _ in findings}
    return {
        "completeness_score": round(
            100.0 * satisfied / len(declarations.INTERCHANGE_SCORED_FIELDS), 1
        ),
        "validation_status": "error"
        if "error" in severities
        else "warning"
        if severities
        else "valid",
        "findings": [{"field_name": f, "severity": s, "message": m} for f, s, m in findings],
        "issue_text": "; ".join(f"{f}: {m}" for f, _, m in findings),
    }


def _insert_issue(
    store: Store,
    package_id: int,
    record_id: int | None,
    severity: str,
    field_name: str,
    message: str,
    day: datetime.date,
) -> None:
    store.insert(
        "interchange_issues",
        {
            "package_id": package_id,
            "record_id": record_id,
            "severity": severity,
            "field_name": field_name,
            "message": message,
            "status": "open",
            "origin": "auto",
            "detected_date": day.isoformat(),
        },
    )


@transactional
def validate_package(
    store: Store, package_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Score every record, materialise issues, pass or hold the package.

    Findings are recorded, never raised: a failed validation stays draft
    with issues open. Open auto issues regenerate, except findings
    matching a waived issue, or waivers would mean nothing. Passing
    needs records present, declared count matching, no open errors."""
    package = get_package(store, package_id)
    _require_draft(package, "validation")
    day = validation.resolve_today(today)
    records = list_records(store, package_id)
    waived = {
        (row["record_id"], row["field_name"], row["severity"])
        for row in store.query_dicts(
            "SELECT record_id, field_name, severity FROM interchange_issues"
            " WHERE package_id = ? AND status = 'waived'",
            (package_id,),
        )
    }
    counts = {"valid": 0, "warning": 0, "error": 0}
    scores: list[float] = []
    with store.transaction():
        store.execute(
            "DELETE FROM interchange_issues WHERE package_id = ?"
            " AND origin = 'auto' AND status = 'open'",
            (package_id,),
        )
        for record in records:
            assessed = assess_record(record, today=day)
            counts[str(assessed["validation_status"])] += 1
            scores.append(float(str(assessed["completeness_score"])))
            for field in ("completeness_score", "validation_status", "issue_text"):
                store.update_field("interchange_records", field, assessed[field], record.id)
            findings = typing.cast(list[dict[str, object]], assessed["findings"])
            for finding in findings:
                if (record.id, finding["field_name"], finding["severity"]) not in waived:
                    _insert_issue(
                        store,
                        package_id,
                        record.id,
                        str(finding["severity"]),
                        str(finding["field_name"]),
                        str(finding["message"]),
                        day,
                    )
        package_finding = (
            "package holds no records; there is nothing to exchange"
            if not records
            else "record_count is undeclared; declare the manifest count"
            if package.record_count == 0
            else f"declared record_count {package.record_count} does not match"
            f" {len(records)} record(s) loaded"
            if package.record_count != len(records)
            else ""
        )
        if package_finding and (None, "record_count", "error") not in waived:
            _insert_issue(store, package_id, None, "error", "record_count", package_finding, day)
        open_errors = open_issue_count(store, package_id)
        passed = bool(records) and not package_finding and open_errors == 0
        if passed:
            store.transition_record(
                "exchange_packages",
                package,
                "validated",
                declarations.INTERCHANGE_PACKAGE_TRANSITIONS,
                label="exchange package",
                action="interchange.validated",
                entity="exchange_package",
                detail=f"{package.code} {len(records)} records, no open errors",
                extra={"validated_date": day.isoformat()},
            )
        store.audit(
            "interchange.validate",
            "exchange_package",
            package_id,
            f"{'passed' if passed else 'held'}: {counts['valid']} valid,"
            f" {counts['warning']} warning, {counts['error']} error, {open_errors} open",
        )
    return {
        "package_code": package.code,
        "status": "validated" if passed else "draft",
        "passed": passed,
        "records": len(records),
        "declared_record_count": package.record_count,
        "count_matches": package.record_count == len(records) and bool(records),
        "valid": counts["valid"],
        "warning": counts["warning"],
        "error": counts["error"],
        "open_errors": open_errors,
        "open_warnings": open_issue_count(store, package_id, "warning"),
        "mean_completeness": round(sum(scores) / len(scores), 1) if scores else None,
    }


@transactional
def add_issue(
    store: Store,
    package_id: int,
    *,
    severity: str = "warning",
    field_name: str,
    message: str,
    record_id: int | None = None,
    today: datetime.date | None = None,
) -> InterchangeIssue:
    """Raise a curator's own finding against a package or one record."""
    package = get_package(store, package_id)
    if package.status in ("accepted", "rejected", "archived"):
        raise RuleRefusedError(
            f"package {package.code} is {package.status}; its issue list is closed"
        )
    if record_id is not None and get_record(store, record_id).package_id != package_id:
        raise ValidationError(f"record {record_id} does not belong to package {package.code}")
    values = validation.field_values(
        "severity@INTERCHANGE_ISSUE_SEVERITIES field_name:text64 message:text500",
        severity=severity,
        field_name=field_name,
        message=message,
    )
    issue_id = store.create_record(
        "interchange_issues",
        {
            **values,
            "package_id": package_id,
            "record_id": record_id,
            "status": "open",
            "origin": "manual",
            "detected_date": validation.resolve_today(today).isoformat(),
        },
        "interchange.add_issue",
        "interchange_issue",
        f"{package.code} {values['severity']} {values['field_name']}",
    )
    return get_issue(store, issue_id)


@transactional
def close_issue(
    store: Store,
    issue_id: int,
    *,
    status: str,
    reason: str = "",
    today: datetime.date | None = None,
) -> InterchangeIssue:
    """Resolve or waive an open issue; waiving requires a reason.
    Resolving asserts the data now satisfies the check (re-validation
    verifies auto issues); a waived finding is never re-raised."""
    checked_status = validation.require_choice("status", status, ("resolved", "waived"))
    checked = (
        validation.require_reason(reason)
        if checked_status == "waived"
        else validation.optional_text("reason", reason, max_length=300)
    )
    issue = get_issue(store, issue_id)
    if not issue.open:
        raise RuleRefusedError(
            f"issue {issue_id} is already {issue.status}; closed issues do not reopen"
        )
    with store.transaction():
        store.execute(
            "UPDATE interchange_issues SET status = ?, resolution_reason = ?,"
            " resolved_date = ? WHERE id = ?",
            (checked_status, checked, validation.resolve_today(today).isoformat(), issue_id),
        )
        store.audit(f"interchange.issue_{checked_status}", "interchange_issue", issue_id, checked)
    return get_issue(store, issue_id)
