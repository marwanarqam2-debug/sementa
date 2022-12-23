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
        row["coverage_percent"] = (
            round(100.0 * int(str(row["vouchered"])) / accessions, 1) if accessions else None
        )
    return {
        "active_accessions": total,
        "vouchered_accessions": vouchered,
        "coverage_percent": round(100.0 * vouchered / total, 1) if total else None,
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
    buckets = {"not_due": 0, "1_30_days": 0, "31_90_days": 0, "over_90_days": 0}
    for row in rows:
        overdue = (as_of - datetime.date.fromisoformat(str(row["due_date"]))).days
        if overdue <= 0:
            buckets["not_due"] += 1
        elif overdue <= 30:
            buckets["1_30_days"] += 1
        elif overdue <= 90:
            buckets["31_90_days"] += 1
        else:
            buckets["over_90_days"] += 1
    return {"as_of": as_of.isoformat(), "outstanding": len(rows), "buckets": buckets}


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
