"""Distribution feedback: what recipients report back after shipment.

Shipping seed is not the end of a distribution. Recipients report
arrival condition, the germination they observed, and eventually
what the material did in their programme. Those reports close the
loop the approval checks opened: a lot that germinated at 92% in
the vault and 40% on arrival points at transit conditions, not at
the accession. Feedback is recorded per request in stages --
arrival, growing, final -- and an arrival report on a shipped
request is the evidence that moves it to received.
"""

import datetime

from sementa import declarations, validation
from sementa.distribution import get_request, transition_request
from sementa.errors import RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional


class DistributionFeedback(TimestampedRecord):
    request_id: int
    reported_date: datetime.date
    stage: str
    condition: str
    germination_percent: float | None
    plants_established: int | None
    use_outcome: str
    satisfaction: int | None
    reporter: str
    notes: str


get_feedback = make_getter("distribution_feedback", "distribution feedback", DistributionFeedback)
list_feedback = make_lister(
    "distribution_feedback",
    DistributionFeedback,
    "reported_date, id",
    {"request_id": None, "stage": declarations.FEEDBACK_STAGES},
)


@transactional
def record_feedback(
    store: Store,
    request_id: int,
    *,
    reported_date: str,
    stage: str = "arrival",
    condition: str = "good",
    germination_percent: float | None = None,
    plants_established: int | None = None,
    use_outcome: str = "not_yet_used",
    satisfaction: int | None = None,
    reporter: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> DistributionFeedback:
    """Record one recipient report against a shipped request."""
    request = get_request(store, request_id)
    if request.status not in ("shipped", "received"):
        raise RuleRefusedError(
            f"request {request.code} is {request.status}; feedback follows shipment"
        )
    reported = validation.parse_past_date("reported_date", reported_date, today)
    if request.shipped_date is not None and reported < request.shipped_date:
        raise RuleRefusedError(
            f"feedback predates shipment of {request.code} on {request.shipped_date}"
        )
    checked_stage = validation.require_choice("stage", stage, declarations.FEEDBACK_STAGES)
    if checked_stage == "final" and use_outcome == "not_yet_used":
        raise RuleRefusedError("a final report must state the use outcome")
    values = {
        **validation.field_values(
            "condition@FEEDBACK_CONDITIONS use_outcome@FEEDBACK_OUTCOMES"
            " germination_percent:opt-num0..100 plants_established:opt-int0"
            " satisfaction:opt-int1..5 reporter:opt120 notes:opt",
            condition=condition,
            use_outcome=use_outcome,
            germination_percent=germination_percent,
            plants_established=plants_established,
            satisfaction=satisfaction,
            reporter=reporter,
            notes=notes,
        ),
        "request_id": request_id,
        "reported_date": reported.isoformat(),
        "stage": checked_stage,
    }
    feedback_id = store.create_record(
        "distribution_feedback",
        values,
        "distribution.feedback",
        "distribution_request",
        f"{request.code} {checked_stage} report",
    )
    if checked_stage == "arrival" and request.status == "shipped" and condition != "not_received":
        transition_request(store, request_id, "received", today=reported)
    return get_feedback(store, feedback_id)


def request_feedback_summary(store: Store, request_id: int) -> dict[str, object]:
    request = get_request(store, request_id)
    reports = list_feedback(store, request_id=request_id, limit=10000)
    germinations = [
        report.germination_percent for report in reports if report.germination_percent is not None
    ]
    return {
        "request_id": request_id,
        "request_code": request.code,
        "request_status": request.status,
        "reports": [report.as_dict() for report in reports],
        "stages_reported": sorted({report.stage for report in reports}),
        "mean_reported_germination": (
            round(sum(germinations) / len(germinations), 2) if germinations else None
        ),
        "final_outcome": next(
            (report.use_outcome for report in reversed(reports) if report.stage == "final"),
            None,
        ),
    }
