"""CLI handlers for distribution feedback and follow-up."""

from sementa import cli_support as cli
from sementa import feedback, feedback_reports

_FEEDBACK_COMMANDS = (
    (
        "record",
        "record a recipient report against a request",
        "request_id:int --reported-date! --stage=arrival@FEEDBACK_STAGES"
        " --condition=good@FEEDBACK_CONDITIONS --germination-percent:float"
        " --plants-established:int --use-outcome=not_yet_used@FEEDBACK_OUTCOMES"
        " --satisfaction:int --reporter= ...notes",
    ),
    ("list", "list feedback reports", "--request-id:int --stage@FEEDBACK_STAGES ...page"),
    ("request", "all reports for one request", "request_id:int"),
    ("follow-up", "requests awaiting feedback (exit 1 if any)"),
    ("recipients", "reporting reliability per recipient"),
    ("gaps", "reported germination far below vault tests (exit 1 if any)"),
    ("dashboard", "feedback health (exit 1 if attention)"),
)

_FEEDBACK_HANDLERS: dict[str, cli.Handler] = {
    "record": cli.record(
        feedback.record_feedback,
        "reported_date stage condition germination_percent plants_established"
        " use_outcome satisfaction reporter notes",
        by="request_id",
    ),
    "list": cli.listing(feedback.list_feedback, "request_id stage limit offset"),
    "request": cli.answer(feedback.request_feedback_summary, by="request_id"),
    "follow-up": cli.flagged_answer(feedback_reports.follow_up_due),
    "recipients": cli.answer(feedback_reports.recipient_performance),
    "gaps": cli.flagged_answer(feedback_reports.germination_gap),
    "dashboard": cli.dashboard(feedback_reports.feedback_dashboard),
}

GROUP = cli.Group("feedback", "distribution feedback", _FEEDBACK_COMMANDS, _FEEDBACK_HANDLERS)
