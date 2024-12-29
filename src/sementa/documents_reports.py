"""Document reports: reviews coming due, signatures still owed.

The core module records what governs and who signed; these
reports read it back as the quality lead's working lists. Three
questions dominate. Which live texts are ageing towards their
review date, and which have already passed it while still
governing the bench -- an overdue review means staff follow
wording nobody has re-read against current practice. Who has
actually read each effective document, and whose promised
training is still outstanding -- coverage without a staff
roster is a count and a name list, never an invented percent.
And where the load sits: owners carrying many live texts with
reviews bunching in one quarter, areas whose instructions are
mostly drafts, types nobody has made effective.

Reading the numbers honestly:

- The review queue holds effective documents only. A superseded
  text past its old review date is history, not a debt, and a
  draft has no review to miss.
- Overdue and due-soon are one queue ordered by review date,
  flagged apart: the remedy differs -- re-read now versus book
  the re-read -- but the diary is the same.
- Coverage names every effective document, including the ones
  with no signatures at all, because an unread live procedure
  is the finding, not a row to omit for tidiness.
- Training outstanding counts signatures, not people: one
  technician owing training on three documents is three debts
  until each is taught and dated.
- Breakdowns name every area and type even at zero, so the
  shape never changes between meetings.
"""

import datetime

from sementa import declarations, documents, validation
from sementa.store import Store


def _document_rows(store: Store) -> list[dict[str, object]]:
    """Every document with signature counts joined in, unsorted."""
    return store.query_dicts(
        "SELECT d.id AS document_id, d.code AS code, d.title AS title,"
        " d.doc_type AS doc_type, d.owner AS owner, d.area AS area,"
        " d.version_label AS version_label, d.status AS status,"
        " d.effective_date AS effective_date,"
        " d.review_due_date AS review_due_date,"
        " d.supersedes_id AS supersedes_id,"
        " COUNT(a.id) AS acknowledged_count,"
        " COALESCE(SUM(a.training_required), 0) AS training_required_count,"
        " COALESCE(SUM(CASE WHEN a.training_required = 1"
        " AND a.training_completed_date IS NOT NULL THEN 1 ELSE 0 END), 0)"
        " AS training_completed_count,"
        " COALESCE(SUM(CASE WHEN a.training_required = 1"
        " AND a.training_completed_date IS NULL THEN 1 ELSE 0 END), 0)"
        " AS training_outstanding,"
        " MAX(a.acknowledged_date) AS latest_acknowledged_date"
        " FROM controlled_documents AS d"
        " LEFT JOIN document_acknowledgements AS a ON a.document_id = d.id"
        " GROUP BY d.id",
        (),
    )


def _decorate(row: dict[str, object], as_of: datetime.date) -> dict[str, object]:
    """Review-date arithmetic every document row carries, once."""
    review = row["review_due_date"]
    if review is None:
        row["days_to_review"] = None
        row["days_overdue"] = 0
        row["overdue"] = False
    else:
        due = datetime.date.fromisoformat(str(review))
        row["days_to_review"] = (due - as_of).days
        row["days_overdue"] = max(0, (as_of - due).days)
        row["overdue"] = due < as_of
    row["live"] = row["status"] in declarations.DOCUMENT_LIVE_STATUSES
    return row


def _live_rows(store: Store, as_of: datetime.date) -> list[dict[str, object]]:
    """Effective documents, soonest review first, undated last."""
    rows = [
        _decorate(row, as_of)
        for row in _document_rows(store)
        if row["status"] in declarations.DOCUMENT_LIVE_STATUSES
    ]
    rows.sort(
        key=lambda row: (
            row["review_due_date"] is None,
            str(row["review_due_date"] or ""),
            str(row["code"]),
        )
    )
    return rows


def review_queue(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.DOCUMENT_REVIEW_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Live documents past review or due inside the warning window.

    One queue, soonest first, each row flagged overdue or merely
    approaching: the quality lead books re-reads from this list
    while booking is still cheaper than apologising to an
    auditor for wording nobody has checked in years.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=730)
    as_of = validation.resolve_today(today)
    queue = []
    for row in _live_rows(store, as_of):
        days = row["days_to_review"]
        if days is not None and int(str(days)) <= window:
            row["due_soon"] = 0 <= int(str(days)) <= window
            queue.append(row)
    return queue


def overdue_reviews(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live documents governing past their review date, worst first."""
    as_of = validation.resolve_today(today)
    rows = [row for row in _live_rows(store, as_of) if row["overdue"]]
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["code"])))
    for row in rows:
        row["due_soon"] = False
    return rows


def acknowledgement_coverage(store: Store) -> list[dict[str, object]]:
    """Who has signed each live text, and whose training is owed.

    Every effective document appears, signed or not; retired
    documents appear only while signatures still stand against
    them, as history. There is no percentage: the register knows
    who signed, not the full roster who should, and inventing a
    denominator would flatter exactly the gaps this report
    exists to expose.
    """
    rows = []
    for row in _document_rows(store):
        if row["status"] != "effective" and not int(str(row["acknowledged_count"])):
            continue
        signatures = documents.document_acknowledgements(store, int(str(row["document_id"])))
        row["staff"] = sorted(signature.staff_name for signature in signatures)
        row["training_outstanding_staff"] = sorted(
            signature.staff_name for signature in signatures if signature.training_outstanding
        )
        row["unacknowledged"] = row["status"] == "effective" and not signatures
        rows.append(row)
    rows.sort(
        key=lambda row: (
            row["status"] != "effective",
            int(str(row["acknowledged_count"])),
            str(row["area"]),
            str(row["title"]),
            str(row["code"]),
        )
    )
    return rows


def training_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Signatures on live texts still owing teaching, oldest first.

    A training debt against a superseded version is history:
    the successor collects its own signatures and teaching, so
    only effective documents queue here, matching the owner
    workload and breakdown counts.
    """
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT a.id AS acknowledgement_id, a.code AS code,"
        " a.document_id AS document_id, d.code AS document_code,"
        " d.title AS document_title, d.area AS area, d.owner AS owner,"
        " a.staff_name AS staff_name,"
        " a.acknowledged_date AS acknowledged_date"
        " FROM document_acknowledgements AS a"
        " JOIN controlled_documents AS d ON d.id = a.document_id"
        " WHERE a.training_required = 1"
        " AND a.training_completed_date IS NULL"
        " AND d.status = 'effective'",
        (),
    )
    for row in rows:
        signed = datetime.date.fromisoformat(str(row["acknowledged_date"]))
        row["days_outstanding"] = (as_of - signed).days
        row["stale"] = int(str(row["days_outstanding"])) > declarations.DOCUMENT_TRAINING_STALE_DAYS
    rows.sort(key=lambda row: (-int(str(row["days_outstanding"])), str(row["code"])))
    return rows


def owner_workload(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Document load per owner, heaviest and latest first.

    Counts split by remedy: drafts need writing time, in-review
    texts need a reviewer's diary, overdue reviews need the
    owner re-reading now, and training outstanding on their
    live documents needs teaching booked, whoever delivers it.
    """
    as_of = validation.resolve_today(today)
    owners: dict[str, dict[str, object]] = {}
    for raw in _document_rows(store):
        row = _decorate(raw, as_of)
        entry = owners.setdefault(
            str(row["owner"]),
            {
                "owner": row["owner"],
                "draft": 0,
                "in_review": 0,
                "effective": 0,
                "superseded": 0,
                "withdrawn": 0,
                "overdue_reviews": 0,
                "reviews_due_soon": 0,
                "unacknowledged_effective": 0,
                "training_outstanding": 0,
                "next_review_due": None,
            },
        )
        status = str(row["status"])
        entry[status] = int(str(entry[status])) + 1
        if row["live"]:
            entry["training_outstanding"] = int(str(entry["training_outstanding"])) + int(
                str(row["training_outstanding"])
            )
            if not int(str(row["acknowledged_count"])):
                entry["unacknowledged_effective"] = int(str(entry["unacknowledged_effective"])) + 1
            days = row["days_to_review"]
            if row["overdue"]:
                entry["overdue_reviews"] = int(str(entry["overdue_reviews"])) + 1
            elif days is not None and int(str(days)) <= (declarations.DOCUMENT_REVIEW_WARNING_DAYS):
                entry["reviews_due_soon"] = int(str(entry["reviews_due_soon"])) + 1
            review = row["review_due_date"]
            next_due = entry["next_review_due"]
            if review is not None and (next_due is None or str(review) < str(next_due)):
                entry["next_review_due"] = review
    rows = list(owners.values())
    rows.sort(
        key=lambda row: (
            -int(str(row["overdue_reviews"])),
            -int(str(row["training_outstanding"])),
            -int(str(row["effective"])),
            str(row["owner"]),
        )
    )
    return rows


def area_type_breakdown(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Live, ageing, and retired texts by area and by type.

    Every area and type is named even at zero: an area with no
    effective procedure is a governance gap the grid should
    show, not a row that quietly disappears.
    """
    as_of = validation.resolve_today(today)
    decorated = [_decorate(row, as_of) for row in _document_rows(store)]

    def summarise(key: str, vocabulary: tuple[str, ...]) -> list[dict[str, object]]:
        rows: list[dict[str, object]] = []
        for value in vocabulary:
            mine = [row for row in decorated if row[key] == value]
            rows.append(
                {
                    key: value,
                    **{
                        status: sum(1 for row in mine if row["status"] == status)
                        for status in declarations.DOCUMENT_STATUSES
                    },
                    "overdue_reviews": sum(1 for row in mine if row["live"] and row["overdue"]),
                    "acknowledged_count": sum(int(str(row["acknowledged_count"])) for row in mine),
                    "training_outstanding": sum(
                        int(str(row["training_outstanding"])) for row in mine if row["live"]
                    ),
                }
            )
        return rows

    return {
        "areas": summarise("area", declarations.DOCUMENT_AREAS),
        "doc_types": summarise("doc_type", declarations.DOCUMENT_TYPES),
    }


def document_summary(
    store: Store, document_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One document whole: standing, signatures, and its lineage."""
    as_of = validation.resolve_today(today)
    document = documents.get_document(store, document_id)
    signatures = documents.document_acknowledgements(store, document_id)
    predecessor = (
        documents.get_document(store, document.supersedes_id)
        if document.supersedes_id is not None
        else None
    )
    successor = documents.successor_of(store, document_id)
    days_to_review = (document.review_due_date - as_of).days if document.review_due_date else None
    return {
        "document": document.as_dict(),
        "acknowledgements": [signature.as_dict() for signature in signatures],
        "acknowledged_count": len(signatures),
        "staff": sorted(signature.staff_name for signature in signatures),
        "training_required_count": sum(s.training_required for s in signatures),
        "training_completed_count": sum(1 for s in signatures if s.training_complete),
        "training_outstanding": sum(1 for s in signatures if s.training_outstanding),
        "training_outstanding_staff": sorted(
            s.staff_name for s in signatures if s.training_outstanding
        ),
        "days_to_review": days_to_review,
        "overdue": bool(document.live and days_to_review is not None and days_to_review < 0),
        "supersedes_code": predecessor.code if predecessor else None,
        "superseded_by_code": successor.code if successor else None,
        "effective_blockers": documents.effective_blockers(store, document_id, today=as_of)
        if document.status == "in_review"
        else [],
    }


def documents_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: stale wording, unread texts, owed teaching.

    Health is unforgiving about live documents past their review
    date and effective texts nobody has signed, because both
    mean the bench may be following instruction the bank cannot
    defend. Drafts and reviews in flight are workload, stated
    in the sections without crying wolf.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_reviews(store, today=as_of)
    queue = review_queue(store, today=as_of)
    due_soon = [row for row in queue if row["due_soon"]]
    coverage = acknowledgement_coverage(store)
    unacknowledged = [row for row in coverage if row["unacknowledged"]]
    training = training_queue(store, today=as_of)
    stale_training = [row for row in training if row["stale"]]
    return validation.checked_dashboard(
        (len(overdue), "{n} effective document(s) past their review date"),
        (
            len(due_soon),
            "{n} document review(s) due within"
            f" {declarations.DOCUMENT_REVIEW_WARNING_DAYS} days",
        ),
        (len(unacknowledged), "{n} effective document(s) with no acknowledgements"),
        (len(training), "{n} acknowledgement(s) still owing training"),
        (len(stale_training), "{n} training debt(s) stale past the teaching window"),
        as_of=as_of.isoformat(),
        documents_by_status=store.grouped_counts("controlled_documents", "status"),
        documents_by_area=store.grouped_counts("controlled_documents", "area"),
        documents_by_type=store.grouped_counts("controlled_documents", "doc_type"),
        review_queue=queue,
        overdue_reviews=overdue,
        unacknowledged_effective=unacknowledged,
        training_queue=training,
        owner_workload=owner_workload(store, today=as_of),
        breakdown=area_type_breakdown(store, today=as_of),
    )


__all__ = [
    "acknowledgement_coverage",
    "area_type_breakdown",
    "document_summary",
    "documents_dashboard",
    "overdue_reviews",
    "owner_workload",
    "review_queue",
    "training_queue",
]
