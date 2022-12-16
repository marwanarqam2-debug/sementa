"""Feedback reports: follow-up queues and recipient performance.

Reports themselves live in :mod:`sementa.feedback`; this module
finds the requests nobody has reported on, ranks recipients by
how reliably they close the loop, and compares reported
germination against what the vault measured before shipment.
"""

import datetime

from sementa import validation
from sementa.store import Store
from sementa.viability_stats import LATEST_TEST_ID


def follow_up_due(
    store: Store,
    *,
    arrival_days: int = 60,
    final_days: int = 365,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Shipped requests with no arrival report, received with no final."""
    arrival_window = validation.require_int("arrival_days", arrival_days, minimum=1, maximum=3650)
    final_window = validation.require_int("final_days", final_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT request.id AS request_id, request.code AS code,"
        " request.status AS status, request.shipped_date AS shipped_date,"
        " recipient.code AS recipient_code,"
        " EXISTS (SELECT 1 FROM distribution_feedback AS fb"
        "  WHERE fb.request_id = request.id AND fb.stage = 'arrival') AS arrival_reported,"
        " EXISTS (SELECT 1 FROM distribution_feedback AS fb"
        "  WHERE fb.request_id = request.id AND fb.stage = 'final') AS final_reported"
        " FROM distribution_requests AS request"
        " JOIN recipients AS recipient ON recipient.id = request.recipient_id"
        " WHERE request.status IN ('shipped', 'received')"
        " AND request.shipped_date IS NOT NULL ORDER BY request.shipped_date, request.code"
    )
    due: list[dict[str, object]] = []
    for row in rows:
        shipped = datetime.date.fromisoformat(str(row["shipped_date"]))
        age = (as_of - shipped).days
        if not row["arrival_reported"] and age > arrival_window:
            due.append({**row, "missing_stage": "arrival", "days_since_shipment": age})
        elif row["arrival_reported"] and not row["final_reported"] and age > final_window:
            due.append({**row, "missing_stage": "final", "days_since_shipment": age})
    return due


def recipient_performance(store: Store) -> list[dict[str, object]]:
    """Reporting reliability and satisfaction per recipient."""
    rows = store.query_dicts(
        "SELECT recipient.id AS recipient_id, recipient.code AS recipient_code,"
        " COUNT(DISTINCT request.id) AS shipped_requests,"
        " COUNT(DISTINCT CASE WHEN fb.stage = 'arrival' THEN request.id END)"
        "  AS arrival_reports,"
        " COUNT(DISTINCT CASE WHEN fb.stage = 'final' THEN request.id END)"
        "  AS final_reports,"
        " AVG(fb.satisfaction) AS mean_satisfaction,"
        " AVG(fb.germination_percent) AS mean_reported_germination"
        " FROM recipients AS recipient"
        " JOIN distribution_requests AS request ON request.recipient_id = recipient.id"
        "  AND request.status IN ('shipped', 'received')"
        " LEFT JOIN distribution_feedback AS fb ON fb.request_id = request.id"
        " GROUP BY recipient.id ORDER BY recipient.code"
    )
    for row in rows:
        shipped = int(str(row["shipped_requests"]))
        row["arrival_report_rate"] = (
            round(int(str(row["arrival_reports"])) / shipped, 3) if shipped else None
        )
    return validation.round_row_fields(rows, "mean_satisfaction", "mean_reported_germination")


_GERMINATION_GAP_QUERY = (
    """
SELECT request.code AS request_code, recipient.code AS recipient_code,
       lot.code AS lot_code, fb.germination_percent AS reported_percent,
       ROUND(100.0 * test.normal_seedlings / test.seeds_tested, 1) AS vault_percent,
       ROUND(100.0 * test.normal_seedlings / test.seeds_tested
             - fb.germination_percent, 1) AS gap_points
FROM distribution_feedback AS fb
JOIN distribution_requests AS request ON request.id = fb.request_id
JOIN recipients AS recipient ON recipient.id = request.recipient_id
JOIN distribution_items AS item ON item.request_id = request.id
JOIN seed_lots AS lot ON lot.id = item.lot_id
JOIN viability_tests AS test ON test.lot_id = lot.id
WHERE fb.germination_percent IS NOT NULL AND test.id = """
    + LATEST_TEST_ID
    + """
  AND 100.0 * test.normal_seedlings / test.seeds_tested
      - fb.germination_percent > 20
ORDER BY gap_points DESC
"""
)


def germination_gap(store: Store) -> list[dict[str, object]]:
    """Reported germination far below the lot's pre-shipment test.

    A gap over twenty points suggests transit damage or handling
    problems at the destination rather than vault viability, and
    is worth a conversation before the next shipment.
    """
    return store.query_dicts(_GERMINATION_GAP_QUERY)


def outcome_summary(store: Store) -> dict[str, int]:
    """Final use outcomes across all reported distributions."""
    return store.grouped_counts("distribution_feedback", "use_outcome", "stage = 'final'")


def feedback_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    due = follow_up_due(store, today=today)
    gaps = germination_gap(store)
    return validation.checked_dashboard(
        (len(due), "{n} distribution(s) awaiting recipient feedback"),
        (len(gaps), "{n} reported germination gap(s) over twenty points"),
        (
            store.count("distribution_feedback", "condition = 'not_received'"),
            "{n} shipment(s) reported not received",
        ),
        feedback_reports=store.count("distribution_feedback"),
        follow_up_due=due,
        recipient_performance=recipient_performance(store),
        germination_gaps=gaps,
        final_outcomes=outcome_summary(store),
    )
