"""Interchange reports: completeness, partners, issues, and drift.

A package verdict is one exchange; these reports read the whole
interchange ledger. Completeness distribution shows whether passport
quality is broad or carried by a few tidy records, partner history
shows whose data arrives clean and whose verdicts come back rejected,
issue ageing separates this week's findings from last season's
neglect, and the attention list names packages stuck between the
states a curator controls. Everything is computed from the package,
record, and issue tables at read time; nothing here writes.
"""

import datetime
import typing

from sementa import declarations, interchange, validation
from sementa.store import Store

# Completeness bands over the seven scored MCPD fields: complete is
# every field satisfied, good allows one gap (6/7 = 85.7), partial
# two (5/7 = 71.4), poor is anything thinner.
_BANDS = (("complete", 100.0), ("good", 85.0), ("partial", 60.0), ("poor", 0.0))


def _band(score: float) -> str:
    for name, floor in _BANDS:
        if score >= floor:
            return name
    return "poor"


def package_summary(store: Store, package_id: int) -> dict[str, object]:
    """One package with its record verdicts and open-issue balance."""
    package = interchange.get_package(store, package_id)
    records = interchange.list_records(store, package_id)
    by_status = dict.fromkeys(declarations.INTERCHANGE_RECORD_STATUSES, 0)
    for record in records:
        by_status[record.validation_status] += 1
    scores = [record.completeness_score for record in records]
    return {
        "package": package.as_dict(),
        "records": len(records),
        "declared_record_count": package.record_count,
        "count_matches": package.record_count == len(records) and bool(records),
        "checksum_present": bool(package.checksum),
        "records_by_status": by_status,
        "mean_completeness": round(sum(scores) / len(scores), 1) if scores else None,
        "open_issues": {
            severity: interchange.open_issue_count(store, package_id, severity)
            for severity in declarations.INTERCHANGE_ISSUE_SEVERITIES
        },
    }


def completeness_distribution(
    store: Store,
    package_id: int | None = None,
) -> dict[str, object]:
    """Record completeness in bands, for one package or the whole ledger.

    Unchecked records are counted apart: a record never validated has
    no completeness to band, and folding it into "poor" would punish
    packages still being loaded. The by-field split names which MCPD
    fields drive the gaps, from open auto issues.
    """
    if package_id is not None:
        interchange.get_package(store, package_id)
    rows = store.query_dicts(
        "SELECT completeness_score, validation_status FROM interchange_records"
        " WHERE (? IS NULL OR package_id = ?)",
        (package_id, package_id),
    )
    bands = dict.fromkeys((name for name, _ in _BANDS), 0)
    unchecked = 0
    scores: list[float] = []
    for row in rows:
        if row["validation_status"] == "unchecked":
            unchecked += 1
            continue
        score = float(str(row["completeness_score"]))
        scores.append(score)
        bands[_band(score)] += 1
    field_rows = store.query_dicts(
        "SELECT field_name, severity, COUNT(*) AS n FROM interchange_issues"
        " WHERE status = 'open' AND origin = 'auto'"
        " AND (? IS NULL OR package_id = ?)"
        " GROUP BY field_name, severity ORDER BY n DESC, field_name",
        (package_id, package_id),
    )
    return {
        "package_id": package_id,
        "records": len(rows),
        "checked": len(scores),
        "unchecked": unchecked,
        "bands": bands,
        "band_percent": {
            name: validation.percent(count, len(scores)) for name, count in bands.items()
        },
        "mean_completeness": round(sum(scores) / len(scores), 1) if scores else None,
        "median_completeness": _median(scores),
        "open_findings_by_field": field_rows,
    }


def _median(values: list[float]) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return round((ordered[middle - 1] + ordered[middle]) / 2, 1)


def partner_history(store: Store) -> list[dict[str, object]]:
    """Every partner's exchange record, busiest first.

    Acceptance rate is over decided packages only -- a partner with
    three packages in flight has no verdict history yet, which is a
    different statement from a 0% acceptance rate. Mean completeness
    covers checked records in both directions: it describes the data
    quality of the relationship, not one side of it.
    """
    rows = store.query_dicts(
        "SELECT pkg.partner_name AS partner_name, COUNT(DISTINCT pkg.id) AS packages,"
        " SUM(pkg.direction = 'inbound') AS inbound,"
        " SUM(pkg.direction = 'outbound') AS outbound,"
        " SUM(pkg.status = 'accepted') AS accepted,"
        " SUM(pkg.status = 'rejected') AS rejected,"
        " SUM(pkg.status IN ('draft','validated','sent','received')) AS in_flight,"
        " MAX(COALESCE(pkg.decided_date, pkg.sent_date, pkg.received_date,"
        "     pkg.validated_date)) AS last_activity"
        " FROM exchange_packages AS pkg GROUP BY pkg.partner_name"
    )
    record_rows = store.query_dicts(
        "SELECT pkg.partner_name AS partner_name, COUNT(rec.id) AS records,"
        " AVG(CASE WHEN rec.validation_status != 'unchecked'"
        "     THEN rec.completeness_score END) AS mean_completeness,"
        " SUM(rec.validation_status = 'error') AS error_records"
        " FROM exchange_packages AS pkg"
        " LEFT JOIN interchange_records AS rec ON rec.package_id = pkg.id"
        " GROUP BY pkg.partner_name"
    )
    by_partner = {str(row["partner_name"]): row for row in record_rows}
    issue_rows = store.query_dicts(
        "SELECT pkg.partner_name AS partner_name, COUNT(*) AS open_errors"
        " FROM interchange_issues AS issue"
        " JOIN exchange_packages AS pkg ON pkg.id = issue.package_id"
        " WHERE issue.status = 'open' AND issue.severity = 'error'"
        " GROUP BY pkg.partner_name"
    )
    open_errors = {str(row["partner_name"]): int(str(row["open_errors"])) for row in issue_rows}
    for row in rows:
        partner = str(row["partner_name"])
        decided = int(str(row["accepted"])) + int(str(row["rejected"]))
        row["decided"] = decided
        row["acceptance_percent"] = validation.percent(int(str(row["accepted"])), decided)
        records = by_partner.get(partner, {})
        row["records"] = int(str(records.get("records") or 0))
        mean = records.get("mean_completeness")
        row["mean_completeness"] = round(float(str(mean)), 1) if mean is not None else None
        row["error_records"] = int(str(records.get("error_records") or 0))
        row["open_errors"] = open_errors.get(partner, 0)
    rows.sort(key=lambda row: (-int(str(row["packages"])), str(row["partner_name"])))
    return rows


def issue_ageing(
    store: Store,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Open issues by severity and age, oldest first.

    Age runs from detected_date, the day validation or a curator
    raised the finding, so a re-validation that regenerates an issue
    restarts its clock honestly rather than inheriting the age of a
    finding that may have changed shape. Waived and resolved issues
    are counted for closure rate but never aged.
    """
    day = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT issue.id AS issue_id, pkg.code AS package_code,"
        " pkg.partner_name AS partner_name, issue.record_id AS record_id,"
        " rec.accession_number AS accession_number, issue.severity AS severity,"
        " issue.field_name AS field_name, issue.message AS message,"
        " issue.origin AS origin, issue.detected_date AS detected_date"
        " FROM interchange_issues AS issue"
        " JOIN exchange_packages AS pkg ON pkg.id = issue.package_id"
        " LEFT JOIN interchange_records AS rec ON rec.id = issue.record_id"
        " WHERE issue.status = 'open' ORDER BY issue.detected_date, issue.id"
    )
    by_severity = dict.fromkeys(declarations.INTERCHANGE_ISSUE_SEVERITIES, 0)
    ages: list[int] = []
    stale = 0
    for row in rows:
        detected = datetime.date.fromisoformat(str(row["detected_date"]))
        age = (day - detected).days
        row["age_days"] = age
        row["bucket"] = validation.overdue_bucket(age)
        by_severity[str(row["severity"])] += 1
        ages.append(age)
        if age > declarations.INTERCHANGE_ISSUE_STALE_DAYS:
            stale += 1
    closed = store.grouped_counts(
        "interchange_issues", "status", "status IN ('resolved', 'waived')"
    )
    total = len(rows) + sum(closed.values())
    return {
        "as_of": day.isoformat(),
        "open": len(rows),
        "by_severity": by_severity,
        "by_bucket": validation.overdue_buckets(ages),
        "stale": stale,
        "stale_days": declarations.INTERCHANGE_ISSUE_STALE_DAYS,
        "oldest_age_days": max(ages) if ages else None,
        "resolved": closed.get("resolved", 0),
        "waived": closed.get("waived", 0),
        "closure_percent": validation.percent(sum(closed.values()), total),
        "issues": rows,
    }


def standard_coverage(store: Store) -> list[dict[str, object]]:
    """Exchange volume and quality per claimed standard, zeros included.

    A standard nobody exchanges in is itself a finding -- the EURISCO
    row staying at zero while MCPD grows says where partner tooling
    actually points -- so every vocabulary member renders a row.
    """
    rows = store.query_dicts(
        "SELECT pkg.standard AS standard, COUNT(DISTINCT pkg.id) AS packages,"
        " SUM(pkg.direction = 'inbound') AS inbound,"
        " SUM(pkg.direction = 'outbound') AS outbound,"
        " SUM(pkg.status = 'accepted') AS accepted,"
        " SUM(pkg.status = 'rejected') AS rejected,"
        " COUNT(rec.id) AS records,"
        " AVG(CASE WHEN rec.validation_status != 'unchecked'"
        "     THEN rec.completeness_score END) AS mean_completeness"
        " FROM exchange_packages AS pkg"
        " LEFT JOIN interchange_records AS rec ON rec.package_id = pkg.id"
        " GROUP BY pkg.standard"
    )
    by_standard = {str(row["standard"]): row for row in rows}
    coverage: list[dict[str, object]] = []
    for standard in declarations.INTERCHANGE_STANDARDS:
        row = by_standard.get(
            standard,
            {
                "standard": standard,
                "packages": 0,
                "inbound": 0,
                "outbound": 0,
                "accepted": 0,
                "rejected": 0,
                "records": 0,
                "mean_completeness": None,
            },
        )
        decided = int(str(row["accepted"] or 0)) + int(str(row["rejected"] or 0))
        row["acceptance_percent"] = validation.percent(int(str(row["accepted"] or 0)), decided)
        mean = row["mean_completeness"]
        row["mean_completeness"] = round(float(str(mean)), 1) if mean is not None else None
        coverage.append(row)
    return coverage


def attention_list(
    store: Store,
    *,
    today: datetime.date | None = None,
    stale_days: int = declarations.INTERCHANGE_STALE_DAYS,
    verdict_days: int = declarations.INTERCHANGE_VERDICT_STALE_DAYS,
) -> list[dict[str, object]]:
    """Packages stuck where a curator's next action is overdue.

    Four queues share one list, worst first: drafts carrying open
    errors, validated packages never dispatched or taken in, crossed
    packages awaiting a verdict, and validated packages with no
    checksum ready for the crossing. Days waiting runs from the date
    the package entered its current state.
    """
    checked_stale = validation.require_int("stale_days", stale_days, minimum=1, maximum=36500)
    checked_verdict = validation.require_int("verdict_days", verdict_days, minimum=1, maximum=36500)
    day = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT pkg.id AS package_id, pkg.code AS code, pkg.partner_name AS partner_name,"
        " pkg.direction AS direction, pkg.standard AS standard, pkg.status AS status,"
        " pkg.checksum AS checksum, pkg.validated_date AS validated_date,"
        " pkg.sent_date AS sent_date, pkg.received_date AS received_date,"
        " (SELECT COUNT(*) FROM interchange_issues AS issue"
        "  WHERE issue.package_id = pkg.id AND issue.status = 'open'"
        "  AND issue.severity = 'error') AS open_errors"
        " FROM exchange_packages AS pkg"
        " WHERE pkg.status IN ('draft','validated','sent','received')"
        " ORDER BY pkg.code"
    )
    attention: list[dict[str, object]] = []
    for row in rows:
        status = str(row["status"])
        open_errors = int(str(row["open_errors"]))
        reason = ""
        since: str | None = None
        if status == "draft" and open_errors:
            reason = f"{open_errors} open error issue(s) block validation"
            since = None
        elif status == "validated":
            since = str(row["validated_date"])
            waiting = (day - datetime.date.fromisoformat(since)).days
            if not row["checksum"]:
                reason = "validated with no checksum ready for dispatch"
            elif waiting > checked_stale:
                reason = f"validated {waiting} days ago, not yet dispatched or received"
        elif status in ("sent", "received"):
            since = str(row["sent_date"] or row["received_date"])
            waiting = (day - datetime.date.fromisoformat(since)).days
            if waiting > checked_verdict:
                reason = f"{status} {waiting} days ago, verdict still outstanding"
        if not reason:
            continue
        attention.append(
            {
                "package_id": row["package_id"],
                "code": row["code"],
                "partner_name": row["partner_name"],
                "direction": row["direction"],
                "standard": row["standard"],
                "status": status,
                "open_errors": open_errors,
                "reason": reason,
                "days_waiting": (day - datetime.date.fromisoformat(since)).days if since else None,
            }
        )
    attention.sort(
        key=lambda item: (
            0 if item["status"] == "draft" else 1,
            -(int(str(item["days_waiting"])) if item["days_waiting"] is not None else 0),
            str(item["code"]),
        )
    )
    return attention


def interchange_dashboard(
    store: Store,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Ledger health: volumes, quality, and what needs a curator."""
    day = validation.resolve_today(today)
    attention = attention_list(store, today=day)
    ageing = issue_ageing(store, today=day)
    distribution = completeness_distribution(store)
    by_severity = typing.cast(dict[str, object], ageing["by_severity"])
    return validation.checked_dashboard(
        (int(str(by_severity["error"])), "{n} open error issue(s) block dispatch or acceptance"),
        (int(str(ageing["stale"])), "{n} open issue(s) stale beyond the ageing window"),
        (len(attention), "{n} package(s) awaiting curator or partner action"),
        (
            store.count("exchange_packages", "status = 'validated' AND checksum = ''"),
            "{n} validated package(s) have no checksum",
        ),
        as_of=day.isoformat(),
        packages=store.count("exchange_packages"),
        by_status=store.grouped_counts("exchange_packages", "status"),
        by_direction=store.grouped_counts("exchange_packages", "direction"),
        by_standard=store.grouped_counts("exchange_packages", "standard"),
        records=store.count("interchange_records"),
        records_by_status=store.grouped_counts("interchange_records", "validation_status"),
        mean_completeness=distribution["mean_completeness"],
        completeness_bands=distribution["bands"],
        open_issues_by_severity=by_severity,
        partners=partner_history(store),
        standards=standard_coverage(store),
        attention_queue=attention,
    )
