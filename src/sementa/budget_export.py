"""Budget exports: funder-ready tables and grant certificates.

Funders audit in spreadsheets. These exports render grants,
lines, and expenditures as flat CSV with money in USD decimal
form, plus a certificate stating one grant's position for
attachment to reports. Values render exactly as stored in cents,
converted once at the edge.

Export discipline:

- Send grants CSV for portfolio reviews, lines CSV for grant
  meetings, and expenditures CSV for audit sampling.
- Keep filenames carrying the grant code and export date.
- Never edit exported money in a spreadsheet and re-import it;
  the register in cents is the record, exports are views.
- Attach the certificate to funder reports so the position
  statement and the tables cannot be separated.
"""

import csv
import io

from sementa import budget, budget_reports, budget_spend, validation
from sementa.store import Store


def _csv(columns: list[str], rows: list[dict[str, object]] | list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({column: row.get(column, "") for column in columns})
    return buffer.getvalue()


def grants_csv(store: Store) -> str:
    """Every grant with award, approved, and remaining in USD."""
    rows = []
    for grant in budget.list_grants(store, limit=10000):
        summary = budget_reports.grant_summary(store, grant.id)
        rows.append(
            {
                "code": grant.code,
                "title": grant.title,
                "funder": grant.funder,
                "funder_reference": grant.funder_reference,
                "status": grant.status,
                "start_date": grant.start_date.isoformat(),
                "end_date": grant.end_date.isoformat(),
                "award_usd": validation.format_money(grant.award_cents),
                "approved_usd": validation.format_money(int(str(summary["approved_cents"]))),
                "pending_usd": validation.format_money(int(str(summary["pending_cents"]))),
                "reserved_usd": validation.format_money(int(str(summary["reserved_cents"]))),
                "remaining_usd": validation.format_money(int(str(summary["remaining_cents"]))),
                "spent_percent": summary["spent_percent"],
            }
        )
    return _csv(
        [
            "code",
            "title",
            "funder",
            "funder_reference",
            "status",
            "start_date",
            "end_date",
            "award_usd",
            "approved_usd",
            "pending_usd",
            "reserved_usd",
            "remaining_usd",
            "spent_percent",
        ],
        rows,
    )


def lines_csv(store: Store, grant_id: int) -> str:
    """Budget lines of one grant with claim state in USD."""
    grant = budget.get_grant(store, grant_id)
    rows = []
    for line in budget.list_lines(store, grant_id=grant_id, limit=10000):
        balance = budget.line_balance(store, line.id)
        rows.append(
            {
                "grant_code": grant.code,
                "category": line.category,
                "label": line.label,
                "allocated_usd": validation.format_money(line.allocated_cents),
                "approved_usd": validation.format_money(int(str(balance["approved_cents"]))),
                "pending_usd": validation.format_money(int(str(balance["pending_cents"]))),
                "reserved_usd": validation.format_money(int(str(balance["reserved_cents"]))),
                "available_usd": validation.format_money(int(str(balance["available_cents"]))),
                "claimed_percent": balance["claimed_percent"],
            }
        )
    return _csv(
        [
            "grant_code",
            "category",
            "label",
            "allocated_usd",
            "approved_usd",
            "pending_usd",
            "reserved_usd",
            "available_usd",
            "claimed_percent",
        ],
        rows,
    )


def expenditures_csv(store: Store, grant_id: int) -> str:
    """Every expenditure on one grant, oldest first, for audit."""
    grant = budget.get_grant(store, grant_id)
    line_categories = {
        line.id: line.category for line in budget.list_lines(store, grant_id=grant_id, limit=10000)
    }
    rows = []
    for expenditure in budget_spend.list_expenditures(store, limit=10000):
        if expenditure.line_id not in line_categories:
            continue
        rows.append(
            {
                "grant_code": grant.code,
                "code": expenditure.code,
                "category": line_categories[expenditure.line_id],
                "spent_date": expenditure.spent_date.isoformat(),
                "payee": expenditure.payee,
                "description": expenditure.description,
                "reference": expenditure.reference,
                "amount_usd": validation.format_money(expenditure.amount_cents),
                "status": expenditure.status,
                "decided_by": expenditure.decided_by,
                "decided_date": (
                    expenditure.decided_date.isoformat() if expenditure.decided_date else ""
                ),
            }
        )
    rows.sort(key=lambda row: (str(row["spent_date"]), str(row["code"])))
    return _csv(
        [
            "grant_code",
            "code",
            "category",
            "spent_date",
            "payee",
            "description",
            "reference",
            "amount_usd",
            "status",
            "decided_by",
            "decided_date",
        ],
        rows,
    )


def grant_certificate(store: Store, grant_id: int) -> str:
    """Statement of one grant's position for report attachment."""
    grant = budget.get_grant(store, grant_id)
    summary = budget_reports.grant_summary(store, grant_id)
    return "\n".join(
        [
            "GRANT POSITION CERTIFICATE",
            f"Grant: {grant.code} -- {grant.title}",
            f"Funder: {grant.funder}"
            + (f" (reference {grant.funder_reference})" if grant.funder_reference else ""),
            f"Period: {grant.start_date.isoformat()} to {grant.end_date.isoformat()}"
            f"; status {grant.status}",
            f"Award: {validation.format_money(grant.award_cents)} {grant.currency}",
            f"Approved spend: {validation.format_money(int(str(summary['approved_cents'])))}",
            f"Pending approval: {validation.format_money(int(str(summary['pending_cents'])))}",
            "Reserved by commitments: "
            f"{validation.format_money(int(str(summary['reserved_cents'])))}",
            f"Remaining: {validation.format_money(int(str(summary['remaining_cents'])))}",
            "Pending spend claims against lines from entry; commitments"
            " reserve funds until converted to expenditure.",
        ]
    )
