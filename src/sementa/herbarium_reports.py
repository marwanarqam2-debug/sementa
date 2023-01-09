"""Herbarium reports: coverage, loans, digitisation, name drift.

The voucher register answers what sheets exist; these reports
answer whether the collection's identity is actually anchored --
which accessions have no voucher, which sheets are overdue from
borrowers, which type specimens remain undigitised, and where the
name on the sheet no longer matches the accession's taxon.
"""

import datetime

from sementa import declarations, validation
from sementa.store import Store

_VOUCHER_JOIN = (
    " FROM herbarium_vouchers AS voucher"
    " JOIN accessions AS acc ON acc.id = voucher.accession_id"
    " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
)

_LATEST_DETERMINATION = (
    "(SELECT det.id FROM voucher_determinations AS det"
    " WHERE det.voucher_id = voucher.id"
    " ORDER BY det.determination_date DESC, det.id DESC LIMIT 1)"
)


def _voucher_query(select: str, tail: str, *, latest_determination: bool = False) -> str:
    """Assemble a voucher report query from fixed fragments only.

    ``select`` and ``tail`` are literals written in this module; no
    caller input ever reaches the string, and every value stays a
    bound parameter at the query_dicts call.
    """
    join = _VOUCHER_JOIN
    if latest_determination:
        join += " JOIN voucher_determinations AS det ON det.id = " + _LATEST_DETERMINATION
    return select + join + tail


def coverage(store: Store) -> dict[str, object]:
    """Share of active accessions anchored by at least one voucher."""
    rows = store.query_dicts(
        "SELECT taxon.family AS family, COUNT(DISTINCT acc.id) AS accessions,"
        " COUNT(DISTINCT CASE WHEN voucher.id IS NOT NULL THEN acc.id END)"
        "  AS vouchered"
        " FROM accessions AS acc"
        " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " LEFT JOIN herbarium_vouchers AS voucher"
        "  ON voucher.accession_id = acc.id"
        "  AND voucher.status NOT IN ('lost', 'deaccessioned')"
        " WHERE acc.status = 'active'"
        " GROUP BY taxon.family ORDER BY taxon.family"
    )
    total = sum(int(str(row["accessions"])) for row in rows)
    vouchered = sum(int(str(row["vouchered"])) for row in rows)
    for row in rows:
        accessions = int(str(row["accessions"]))
        row["coverage_percent"] = validation.percent(int(str(row["vouchered"])), accessions)
    return {
        "active_accessions": total,
        "vouchered_accessions": vouchered,
        "coverage_percent": validation.percent(vouchered, total),
        "by_family": rows,
    }


def unvouchered_accessions(store: Store, *, limit: int = 500) -> list[dict[str, object]]:
    """Active accessions with no living voucher, oldest first."""
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    return store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " taxon.genus AS genus, taxon.species AS species,"
        " taxon.family AS family, acc.acquisition_date AS acquisition_date"
        " FROM accessions AS acc"
        " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
        " WHERE acc.status = 'active' AND NOT EXISTS"
        "  (SELECT 1 FROM herbarium_vouchers AS voucher"
        "   WHERE voucher.accession_id = acc.id"
        "   AND voucher.status NOT IN ('lost', 'deaccessioned'))"
        " ORDER BY acc.acquisition_date, acc.number LIMIT ?",
        (window,),
    )


def type_specimens(store: Store) -> list[dict[str, object]]:
    """Every type sheet held, with digitisation state."""
    return store.query_dicts(
        _voucher_query(
            "SELECT voucher.code AS code, voucher.type_status AS type_status,"
            " voucher.status AS status, voucher.digitised AS digitised,"
            " voucher.herbarium_code AS herbarium_code,"
            " acc.number AS accession_number, taxon.genus AS genus,"
            " taxon.species AS species",
            " WHERE voucher.type_status != 'none'" " ORDER BY voucher.type_status, voucher.code",
        )
    )


def digitisation_backlog(store: Store) -> list[dict[str, object]]:
    """Present sheets with no image, type material first."""
    return store.query_dicts(
        _voucher_query(
            "SELECT voucher.code AS code, voucher.type_status AS type_status,"
            " voucher.status AS status, acc.number AS accession_number,"
            " taxon.family AS family",
            " WHERE voucher.digitised = 0"
            " AND voucher.status IN ('unmounted', 'mounted')"
            " ORDER BY (voucher.type_status = 'none'), voucher.code",
        )
    )


def overdue_loans(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Sheets still out past their due date, longest overdue first."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT loan.code AS loan_code, voucher.code AS voucher_code,"
        " loan.borrower_institution AS borrower_institution,"
        " loan.borrower_name AS borrower_name, loan.loan_date AS loan_date,"
        " loan.due_date AS due_date, loan.purpose AS purpose,"
        " acc.number AS accession_number"
        " FROM voucher_loans AS loan"
        " JOIN herbarium_vouchers AS voucher ON voucher.id = loan.voucher_id"
        " JOIN accessions AS acc ON acc.id = voucher.accession_id"
        " WHERE loan.status = 'out' AND loan.due_date < ?"
        " ORDER BY loan.due_date, loan.code",
        (as_of.isoformat(),),
    )
    for row in rows:
        due = datetime.date.fromisoformat(str(row["due_date"]))
        row["days_overdue"] = (as_of - due).days
    rows.sort(key=lambda row: -int(str(row["days_overdue"])))
    return rows


def loan_ageing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Outstanding voucher loans bucketed by days overdue."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts("SELECT due_date FROM voucher_loans WHERE status = 'out'")
    overdue_days = [
        (as_of - datetime.date.fromisoformat(str(row["due_date"]))).days for row in rows
    ]
    return {
        "as_of": as_of.isoformat(),
        "outstanding": len(rows),
        "buckets": validation.overdue_buckets(overdue_days),
    }


def borrower_performance(store: Store) -> list[dict[str, object]]:
    """Loan history per borrowing institution, losses included."""
    rows = store.query_dicts(
        "SELECT borrower_institution,"
        " COUNT(*) AS loans,"
        " SUM(status = 'out') AS outstanding,"
        " SUM(status = 'returned') AS returned,"
        " SUM(status = 'lost') AS lost,"
        " SUM(condition_on_return = 'damaged') AS damaged_returns,"
        " AVG(CASE WHEN returned_date IS NOT NULL"
        "     THEN julianday(returned_date) - julianday(loan_date) END)"
        "  AS mean_days_held"
        " FROM voucher_loans GROUP BY borrower_institution"
        " ORDER BY borrower_institution"
    )
    return validation.round_row_fields(rows, "mean_days_held")


def name_mismatches(store: Store) -> list[dict[str, object]]:
    """Sheets whose current determination disagrees with the accession.

    A mismatch is not automatically an error -- the sheet may have
    been re-determined correctly and the accession not yet updated,
    or the accession reclassified and the sheet not yet revisited.
    Either way the two records disagree about what the seed is, and
    a curator has to decide which one moves.
    """
    return store.query_dicts(
        _voucher_query(
            "SELECT voucher.code AS voucher_code, acc.number AS accession_number,"
            " taxon.genus AS accession_genus, taxon.species AS accession_species,"
            " det.genus AS sheet_genus, det.species AS sheet_species,"
            " det.determined_by AS determined_by,"
            " det.determination_date AS determination_date,"
            " det.confidence AS confidence",
            " WHERE voucher.status NOT IN ('lost', 'deaccessioned')"
            " AND (det.genus != taxon.genus OR det.species != taxon.species)"
            " ORDER BY voucher.code",
            latest_determination=True,
        )
    )


def undetermined_vouchers(store: Store) -> list[dict[str, object]]:
    """Living sheets nobody has ever determined."""
    return store.query_dicts(
        _voucher_query(
            "SELECT voucher.code AS code, voucher.status AS status,"
            " acc.number AS accession_number, taxon.genus AS genus,"
            " taxon.species AS species",
            " WHERE voucher.status NOT IN ('lost', 'deaccessioned')"
            " AND NOT EXISTS (SELECT 1 FROM voucher_determinations AS det"
            "  WHERE det.voucher_id = voucher.id)"
            " ORDER BY voucher.code",
        )
    )


def stale_determinations(
    store: Store,
    *,
    stale_years: int = declarations.DETERMINATION_STALE_YEARS,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Sheets whose latest determination is decades old.

    Taxonomy moves under a sheet: a name applied a generation ago
    may since have been synonymised or split, so the determination
    is stale evidence even when nobody has contradicted it.
    """
    years = validation.require_int("stale_years", stale_years, minimum=1, maximum=200)
    as_of = validation.resolve_today(today)
    cutoff = as_of.replace(year=as_of.year - years).isoformat()
    rows = store.query_dicts(
        _voucher_query(
            "SELECT voucher.code AS voucher_code, acc.number AS accession_number,"
            " det.genus AS genus, det.species AS species,"
            " det.determined_by AS determined_by,"
            " det.determination_date AS determination_date",
            " WHERE voucher.status NOT IN ('lost', 'deaccessioned')"
            " AND det.determination_date <= ?"
            " ORDER BY det.determination_date, voucher.code",
            latest_determination=True,
        ),
        (cutoff,),
    )
    for row in rows:
        determined = datetime.date.fromisoformat(str(row["determination_date"]))
        row["determination_age_years"] = round((as_of - determined).days / 365.25, 1)
    return rows


def herbarium_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    cov = coverage(store)
    overdue = overdue_loans(store, today=today)
    mismatches = name_mismatches(store)
    undetermined = undetermined_vouchers(store)
    backlog = digitisation_backlog(store)
    return validation.checked_dashboard(
        (len(overdue), "{n} voucher loan(s) overdue"),
        (len(mismatches), "{n} voucher(s) named differently from their accession"),
        (len(undetermined), "{n} voucher(s) never determined"),
        (
            int(str(cov["active_accessions"])) - int(str(cov["vouchered_accessions"])),
            "{n} active accession(s) without a voucher",
        ),
        vouchers=store.count("herbarium_vouchers"),
        by_status=store.grouped_counts("herbarium_vouchers", "status"),
        by_type_status=store.grouped_counts("herbarium_vouchers", "type_status"),
        coverage=cov,
        overdue_loans=overdue,
        loan_ageing=loan_ageing(store, today=today),
        digitisation_backlog=len(backlog),
        undigitised_types=sum(1 for row in backlog if row["type_status"] != "none"),
        name_mismatches=mismatches,
        stale_determinations=stale_determinations(store, today=today),
    )


def holdings_by_herbarium(store: Store) -> list[dict[str, object]]:
    """Sheets held per herbarium code, split by presence and type."""
    rows = store.query_dicts(
        "SELECT herbarium_code,"
        " COUNT(*) AS sheets,"
        " SUM(sheet_count) AS physical_sheets,"
        " SUM(status IN ('unmounted', 'mounted')) AS present,"
        " SUM(status = 'on_loan') AS on_loan,"
        " SUM(type_status != 'none') AS type_specimens,"
        " SUM(digitised) AS digitised,"
        " COUNT(DISTINCT accession_id) AS accessions"
        " FROM herbarium_vouchers"
        " WHERE status != 'deaccessioned'"
        " GROUP BY herbarium_code ORDER BY sheets DESC, herbarium_code"
    )
    for row in rows:
        sheets = int(str(row["sheets"]))
        row["digitised_percent"] = validation.percent(int(str(row["digitised"])), sheets)
        row["herbarium_code"] = row["herbarium_code"] or "(unrecorded)"
    return rows


def collector_summary(store: Store) -> list[dict[str, object]]:
    """Collecting effort behind the vouchers, per collector.

    A collector whose sheets anchor many accessions across several
    countries is a provenance risk worth knowing: if their field
    numbers were ever transposed, the error is collection-wide.
    """
    rows = store.query_dicts(
        "SELECT collector,"
        " COUNT(*) AS vouchers,"
        " COUNT(DISTINCT accession_id) AS accessions,"
        " COUNT(DISTINCT country) AS countries,"
        " MIN(collected_date) AS earliest_collection,"
        " MAX(collected_date) AS latest_collection,"
        " SUM(type_status != 'none') AS type_specimens"
        " FROM herbarium_vouchers"
        " WHERE collector != '' AND status != 'deaccessioned'"
        " GROUP BY collector ORDER BY vouchers DESC, collector"
    )
    for row in rows:
        earliest = row["earliest_collection"]
        latest = row["latest_collection"]
        if earliest and latest:
            span = datetime.date.fromisoformat(str(latest)) - datetime.date.fromisoformat(
                str(earliest)
            )
            row["collecting_span_years"] = round(span.days / 365.25, 1)
        else:
            row["collecting_span_years"] = None
    return rows


def determiner_summary(store: Store) -> list[dict[str, object]]:
    """Determination work per botanist, with revision behaviour.

    ``revisions`` counts determinations that replaced an earlier
    name on the same sheet: a determiner who mostly revises is
    doing taxonomic cleanup, one who mostly names fresh sheets is
    clearing the undetermined backlog, and the dashboard needs to
    know which kind of capacity the collection actually has.
    """
    rows = store.query_dicts(
        "SELECT det.determined_by AS determined_by,"
        " COUNT(*) AS determinations,"
        " COUNT(DISTINCT det.voucher_id) AS sheets_named,"
        " SUM(det.confidence = 'certain') AS certain,"
        " SUM(det.confidence = 'probable') AS probable,"
        " SUM(det.confidence = 'possible') AS possible,"
        " MIN(det.determination_date) AS first_determination,"
        " MAX(det.determination_date) AS latest_determination"
        " FROM voucher_determinations AS det"
        " GROUP BY det.determined_by"
        " ORDER BY determinations DESC, det.determined_by"
    )
    revisions = {
        str(row["determined_by"]): int(str(row["revisions"]))
        for row in store.query_dicts(
            "SELECT det.determined_by AS determined_by, COUNT(*) AS revisions"
            " FROM voucher_determinations AS det"
            " WHERE EXISTS (SELECT 1 FROM voucher_determinations AS earlier"
            "  WHERE earlier.voucher_id = det.voucher_id"
            "  AND (earlier.determination_date < det.determination_date"
            "   OR (earlier.determination_date = det.determination_date"
            "    AND earlier.id < det.id)))"
            " GROUP BY det.determined_by"
        )
    }
    for row in rows:
        total = int(str(row["determinations"]))
        row["revisions"] = revisions.get(str(row["determined_by"]), 0)
        row["certain_percent"] = validation.percent(int(str(row["certain"])), total)
    return rows


def redetermination_rate(store: Store) -> dict[str, object]:
    """How often sheets change name, and how long names last."""
    sheets = store.count("herbarium_vouchers", "status != 'deaccessioned'")
    determined = store.query_dicts(
        "SELECT COUNT(DISTINCT voucher_id) AS n FROM voucher_determinations"
    )[0]["n"]
    multi = store.query_dicts(
        "SELECT COUNT(*) AS n FROM (SELECT voucher_id"
        " FROM voucher_determinations GROUP BY voucher_id"
        " HAVING COUNT(*) > 1)"
    )[0]["n"]
    intervals = store.query_dicts(
        "SELECT AVG(julianday(later.determination_date)"
        "        - julianday(earlier.determination_date)) AS mean_days"
        " FROM voucher_determinations AS later"
        " JOIN voucher_determinations AS earlier"
        "  ON earlier.voucher_id = later.voucher_id AND earlier.id ="
        "   (SELECT prev.id FROM voucher_determinations AS prev"
        "    WHERE prev.voucher_id = later.voucher_id"
        "    AND (prev.determination_date < later.determination_date"
        "     OR (prev.determination_date = later.determination_date"
        "      AND prev.id < later.id))"
        "    ORDER BY prev.determination_date DESC, prev.id DESC LIMIT 1)"
    )[0]["mean_days"]
    return {
        "sheets": sheets,
        "determined_sheets": int(str(determined)),
        "redetermined_sheets": int(str(multi)),
        "redetermination_percent": validation.percent(int(str(multi)), int(str(determined))),
        "mean_days_between_determinations": (
            round(float(str(intervals)), 1) if intervals is not None else None
        ),
    }


def recall_notices(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Recall letter text for every overdue voucher loan.

    Chasing a borrowed sheet is a letter, not a dashboard row: the
    notice names the sheet, the accession it anchors, the agreed
    return date, and the escalation the borrower should expect, so
    staff send it rather than drafting it under time pressure.
    """
    as_of = validation.resolve_today(today)
    notices: list[dict[str, object]] = []
    for loan in overdue_loans(store, today=as_of):
        days = int(str(loan["days_overdue"]))
        if days > 90:
            escalation = (
                "This loan is now escalated: further loans to your"
                " institution are suspended until the sheet is returned"
                " or its loss is formally reported."
            )
        elif days > 30:
            escalation = (
                "Please return the sheet within fourteen days or reply"
                " with a revised return date and the reason for delay."
            )
        else:
            escalation = "Please return the sheet at your earliest convenience."
        borrower = loan["borrower_name"] or loan["borrower_institution"]
        text = (
            f"Dear {borrower},\n\n"
            f"Herbarium voucher {loan['voucher_code']} (accession"
            f" {loan['accession_number']}), lent on {loan['loan_date']}"
            f" for {loan['purpose']}, was due back on {loan['due_date']}"
            f" and is now {days} day(s) overdue.\n\n"
            f"{escalation}\n\n"
            f"Loan reference: {loan['loan_code']}."
        )
        notices.append(
            {
                "loan_code": loan["loan_code"],
                "voucher_code": loan["voucher_code"],
                "borrower_institution": loan["borrower_institution"],
                "days_overdue": days,
                "escalated": days > 90,
                "notice": text,
            }
        )
    return notices
