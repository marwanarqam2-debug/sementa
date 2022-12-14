"""Distribution feedback: arrival reports close the loop."""

import datetime

import pytest

from conftest import approve_request, certify_request, make_request, run, run_json
from sementa import feedback, feedback_reports
from sementa.distribution import get_request, set_mta, set_payment, transition_request
from sementa.errors import RuleRefusedError
from sementa.store import Store


@pytest.fixture()
def shipped(store: Store, stocked: dict[str, int]) -> int:
    request_id = make_request(store, stocked["recipient"], stocked["lot"])
    approve_request(store, request_id)
    set_mta(store, request_id, reference="MTA-2026-9", status="signed")
    set_payment(store, request_id, "paid")
    certify_request(store, request_id)
    transition_request(store, request_id, "shipped")
    return request_id


def test_arrival_report_marks_received(store: Store, shipped: int) -> None:
    report = feedback.record_feedback(
        store,
        shipped,
        reported_date="2026-06-01",
        germination_percent=88.0,
        satisfaction=5,
        reporter="University",
    )
    assert report.stage == "arrival"
    assert get_request(store, shipped).status == "received"
    final = feedback.record_feedback(
        store,
        shipped,
        reported_date="2026-06-01",
        stage="final",
        use_outcome="breeding",
        plants_established=170,
    )
    assert final.use_outcome == "breeding"
    summary = feedback.request_feedback_summary(store, shipped)
    assert summary["stages_reported"] == ["arrival", "final"]
    assert summary["final_outcome"] == "breeding"
    assert summary["mean_reported_germination"] == 88.0


def test_feedback_rules(store: Store, stocked: dict[str, int], shipped: int) -> None:
    draft = make_request(store, stocked["recipient"], stocked["lot"], code="REQ-2")
    with pytest.raises(RuleRefusedError, match="follows shipment"):
        feedback.record_feedback(store, draft, reported_date="2026-06-01")
    with pytest.raises(RuleRefusedError, match="use outcome"):
        feedback.record_feedback(store, shipped, reported_date="2026-06-01", stage="final")
    lost = feedback.record_feedback(
        store, shipped, reported_date="2026-06-01", condition="not_received"
    )
    assert lost.condition == "not_received"
    # Not-received does not move the request to received.
    assert get_request(store, shipped).status == "shipped"


def test_follow_up_performance_and_gap(store: Store, shipped: int) -> None:
    later = datetime.date(2026, 9, 1)
    due = feedback_reports.follow_up_due(store, today=later)
    assert due[0]["missing_stage"] == "arrival"
    assert due[0]["days_since_shipment"] == 92
    feedback.record_feedback(
        store,
        shipped,
        reported_date="2026-06-01",
        germination_percent=55.0,
        satisfaction=2,
    )
    assert feedback_reports.follow_up_due(store, today=later) == []
    performance = feedback_reports.recipient_performance(store)
    assert performance[0]["arrival_report_rate"] == 1.0
    assert performance[0]["mean_satisfaction"] == 2.0
    gaps = feedback_reports.germination_gap(store)
    assert gaps[0]["vault_percent"] == 92.0
    assert gaps[0]["gap_points"] == 37.0
    dashboard = feedback_reports.feedback_dashboard(store, today=later)
    assert dashboard["healthy"] is False
    assert dashboard["feedback_reports"] == 1


def test_feedback_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "feedback", "dashboard") == 0
    code, payload = run_json(db, capsys, "feedback", "follow-up")
    assert code == 0 and payload == []
    assert run(db, "feedback", "recipients") == 0


def test_outcome_summary_and_final_follow_up(store: Store, shipped: int) -> None:
    feedback.record_feedback(store, shipped, reported_date="2026-06-01", satisfaction=4)
    much_later = datetime.date(2027, 7, 1)
    due = feedback_reports.follow_up_due(store, today=much_later)
    assert due[0]["missing_stage"] == "final"
    assert due[0]["recipient_code"] == "RCP-1"
    feedback.record_feedback(
        store,
        shipped,
        reported_date="2026-06-01",
        stage="final",
        use_outcome="conservation",
        plants_established=150,
    )
    assert feedback_reports.outcome_summary(store) == {"conservation": 1}
    assert feedback_reports.follow_up_due(store, today=much_later) == []
    performance = feedback_reports.recipient_performance(store)
    assert performance[0]["final_reports"] == 1
    assert performance[0]["mean_satisfaction"] == 4.0
