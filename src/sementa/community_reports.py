"""Community lending reports: overdue loans and return performance.

Loans and banks live in :mod:`sementa.community`; this module
aggregates them -- which loans are past their harvest due date,
how reliably each bank returns seed, and how much of each
accession is currently out in community hands.
"""

import datetime

from sementa import validation
from sementa.community import get_bank, list_loans
from sementa.store import Store

_BANK_LOANS = (
    " FROM community_banks AS bank" " LEFT JOIN seed_loans AS loan ON loan.bank_id = bank.id"
)
_LOAN_ACCESSION = (
    " FROM seed_loans AS loan" " JOIN accessions AS accession ON accession.id = loan.accession_id"
)


def overdue_loans(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT loan.id AS loan_id, loan.code AS code, bank.code AS bank_code,"
        " accession.number AS accession_number, loan.quantity_seeds AS quantity_seeds,"
        " loan.returned_seeds AS returned_seeds, loan.due_date AS due_date"
        " FROM seed_loans AS loan"
        " JOIN community_banks AS bank ON bank.id = loan.bank_id"
        " JOIN accessions AS accession ON accession.id = loan.accession_id"
        " WHERE loan.status = 'outstanding' AND loan.due_date < ?"
        " ORDER BY loan.due_date, loan.code",
        (as_of.isoformat(),),
    )
    for row in rows:
        row["outstanding_seeds"] = int(str(row["quantity_seeds"])) - int(str(row["returned_seeds"]))
        row["days_overdue"] = (as_of - datetime.date.fromisoformat(str(row["due_date"]))).days
    return rows


def bank_performance(store: Store) -> list[dict[str, object]]:
    """Lent vs returned per bank; ratio above 1 means multiplication."""
    rows = store.query_dicts(
        "SELECT bank.id AS bank_id, bank.code AS bank_code, bank.status AS status,"
        " COUNT(loan.id) AS loans,"
        " COALESCE(SUM(loan.quantity_seeds), 0) AS seeds_lent,"
        " COALESCE(SUM(loan.returned_seeds), 0) AS seeds_returned,"
        " COALESCE(SUM(CASE WHEN loan.status = 'outstanding' THEN 1 ELSE 0 END), 0)"
        "  AS outstanding_loans,"
        " COALESCE(SUM(CASE WHEN loan.status = 'written_off' THEN 1 ELSE 0 END), 0)"
        "  AS written_off_loans" + _BANK_LOANS + " GROUP BY bank.id ORDER BY bank.code"
    )
    for row in rows:
        lent = int(str(row["seeds_lent"]))
        row["return_ratio"] = round(int(str(row["seeds_returned"])) / lent, 3) if lent else None
    return rows


def bank_profile(store: Store, bank_id: int) -> dict[str, object]:
    bank = get_bank(store, bank_id)
    loans = list_loans(store, bank_id=bank_id, limit=10000)
    performance = next(row for row in bank_performance(store) if row["bank_id"] == bank_id)
    return {
        **bank.as_dict(),
        "performance": performance,
        "loans": [loan.as_dict() for loan in loans],
    }


def outstanding_by_accession(store: Store) -> list[dict[str, object]]:
    """Seed currently out on loan, grouped by accession."""
    return store.query_dicts(
        "SELECT accession.number AS accession_number, COUNT(*) AS loans,"
        " SUM(loan.quantity_seeds - loan.returned_seeds) AS outstanding_seeds,"
        " COUNT(DISTINCT loan.bank_id) AS banks"
        + _LOAN_ACCESSION
        + " WHERE loan.status = 'outstanding'"
        " GROUP BY accession.id ORDER BY outstanding_seeds DESC, accession.number"
    )


def community_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    overdue = overdue_loans(store, today=today)
    performance = bank_performance(store)
    return validation.checked_dashboard(
        (len(overdue), "{n} seed loan(s) overdue"),
        (
            sum(1 for row in performance if row["written_off_loans"]),
            "{n} bank(s) with written-off loans",
        ),
        (
            store.count("community_banks", "status = 'suspended'"),
            "{n} community bank(s) suspended",
        ),
        banks=store.count("community_banks"),
        active_banks=store.count("community_banks", "status = 'active'"),
        outstanding_loans=store.count("seed_loans", "status = 'outstanding'"),
        overdue_loans=overdue,
        bank_performance=performance,
        outstanding_by_accession=outstanding_by_accession(store),
    )


def loan_ageing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Outstanding loans bucketed by how far past due they are."""
    as_of = validation.resolve_today(today)
    buckets = {"not_due": 0, "1_30_days": 0, "31_90_days": 0, "over_90_days": 0}
    seeds_at_risk = 0
    for loan in store.query_dicts(
        "SELECT due_date, quantity_seeds - returned_seeds AS outstanding"
        " FROM seed_loans WHERE status = 'outstanding'"
    ):
        overdue = (as_of - datetime.date.fromisoformat(str(loan["due_date"]))).days
        if overdue <= 0:
            buckets["not_due"] += 1
        elif overdue <= 30:
            buckets["1_30_days"] += 1
        elif overdue <= 90:
            buckets["31_90_days"] += 1
        else:
            buckets["over_90_days"] += 1
        if overdue > 0:
            seeds_at_risk += int(str(loan["outstanding"]))
    return {"as_of": as_of.isoformat(), "buckets": buckets, "seeds_overdue": seeds_at_risk}


def banks_by_country(store: Store) -> list[dict[str, object]]:
    """Partner-bank footprint: banks, households, and loans per country."""
    return store.query_dicts(
        "SELECT bank.country AS country, COUNT(DISTINCT bank.id) AS banks,"
        " COALESCE(SUM(bank.member_households), 0) AS member_households,"
        " COUNT(loan.id) AS loans,"
        " COALESCE(SUM(loan.returned_seeds), 0) AS seeds_returned"
        + _BANK_LOANS
        + " GROUP BY bank.country ORDER BY bank.country"
    )
