"""Documents analysis: review horizon, signing pace, lineage depth.

Reports queue the documents demanding action today; analysis
reads the register's shape over time -- when reviews fall due,
how signatures accumulate against live texts, which owners carry
the stale load, and how deep supersession chains have grown.
"""

import datetime

from sementa import documents, validation
from sementa.store import Store


def review_horizon(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live documents grouped by the quarter their review falls due."""
    as_of = validation.resolve_today(today)
    quarters: dict[str, dict[str, object]] = {}
    for document in documents.list_documents(store, status="effective", limit=10000):
        if document.review_due_date is None:
            key = "undated"
        elif document.review_due_date < as_of:
            key = "overdue"
        else:
            quarter = (document.review_due_date.month - 1) // 3 + 1
            key = f"{document.review_due_date.year}-Q{quarter}"
        entry = quarters.setdefault(key, {"period": key, "documents": 0, "codes": []})
        validation.bump(entry, "documents")
        codes = entry["codes"]
        if isinstance(codes, list):
            codes.append(document.code)
    order = {"overdue": "", "undated": "9999"}
    return [quarters[key] for key in sorted(quarters, key=lambda k: order.get(k, k))]


def acknowledgement_trend(store: Store) -> list[dict[str, object]]:
    """Signatures and training completions by calendar year."""
    years: dict[int, dict[str, object]] = {}
    for ack in documents.list_acknowledgements(store, limit=10000):
        entry = years.setdefault(
            ack.acknowledged_date.year,
            {
                "year": ack.acknowledged_date.year,
                "acknowledgements": 0,
                "training_required": 0,
                "training_completed": 0,
            },
        )
        validation.bump(entry, "acknowledgements")
        if ack.training_required:
            validation.bump(entry, "training_required")
            if ack.training_completed_date is not None:
                validation.bump(entry, "training_completed")
    rows = [years[year] for year in sorted(years)]
    for row in rows:
        row["training_completed_percent"] = validation.percent(
            int(str(row["training_completed"])), int(str(row["training_required"]))
        )
    return rows


def owner_risk(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Owners ranked by stale load: overdue reviews and old drafts."""
    as_of = validation.resolve_today(today)
    owners: dict[str, dict[str, object]] = {}
    for document in documents.list_documents(store, limit=10000):
        if document.terminal:
            continue
        entry = owners.setdefault(
            document.owner,
            {"owner": document.owner, "open": 0, "overdue_reviews": 0, "in_review": 0},
        )
        validation.bump(entry, "open")
        if document.status == "in_review":
            validation.bump(entry, "in_review")
        if (
            document.status == "effective"
            and document.review_due_date is not None
            and document.review_due_date < as_of
        ):
            validation.bump(entry, "overdue_reviews")
    rows = list(owners.values())
    rows.sort(
        key=lambda row: (
            -int(str(row["overdue_reviews"])),
            -int(str(row["open"])),
            str(row["owner"]),
        )
    )
    return rows


def version_lineage(store: Store) -> list[dict[str, object]]:
    """Supersession chains, deepest first, live head named."""
    by_id = {d.id: d for d in documents.list_documents(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for document in by_id.values():
        if document.supersedes_id is not None:
            continue
        chain = [document]
        seen = {document.id}
        while True:
            successor = documents.successor_of(store, chain[-1].id)
            if successor is None or successor.id in seen:
                break
            chain.append(successor)
            seen.add(successor.id)
        if len(chain) > 1:
            rows.append(
                {
                    "root_code": document.code,
                    "title": document.title,
                    "versions": len(chain),
                    "head_code": chain[-1].code,
                    "head_status": chain[-1].status,
                    "codes": [item.code for item in chain],
                }
            )
    rows.sort(key=lambda row: (-int(str(row["versions"])), str(row["root_code"])))
    return rows


__all__ = ["acknowledgement_trend", "owner_risk", "review_horizon", "version_lineage"]
