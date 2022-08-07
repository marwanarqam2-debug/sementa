"""Risk register: scoring bands, actions, reviews, dashboard, CLI."""

import pytest

from conftest import run, run_json, run_ok_line
from sementa import risk
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def _register(store: Store, **overrides: object) -> int:
    fields = dict(
        code="RISK-1",
        title="Freezer failure over holiday",
        category="equipment_failure",
        likelihood=3,
        impact=5,
        owner="curator",
        review_date="2026-07-01",
        mitigation="temperature alarms",
        contingency="move lots to partner site",
    )
    fields.update(overrides)
    return risk.register_risk(store, **fields).id  # type: ignore[arg-type]


def test_scoring_bands_and_register(store: Store) -> None:
    risk_id = _register(store)
    record = risk.get_risk(store, risk_id)
    assert record.score == 15 and record.band == "high"
    assert record.as_dict()["band"] == "high"
    assert risk.band_for(25) == "extreme" and risk.band_for(4) == "low"
    _register(
        store, code="RISK-2", title="Permit lapse", category="permit_lapse", likelihood=2, impact=2
    )
    register = risk.risk_register(store)
    assert [row["code"] for row in register] == ["RISK-1", "RISK-2"]
    with pytest.raises(ValidationError):
        _register(store, code="RISK-3", likelihood=6)
    with pytest.raises(ValidationError):
        _register(store, code="RISK-3", scope_kind="chamber")
    with pytest.raises(ValidationError):
        _register(store, code="RISK-3", scope_id=1)


def test_chamber_scope_and_seeds_at_risk(store: Store, seeded_ids: dict[str, int]) -> None:
    _register(store, scope_kind="chamber", scope_id=seeded_ids["chamber"])
    rows = risk.chamber_risks(store)
    assert rows[0]["chamber_code"] == "BASE-1"
    assert rows[0]["seeds_at_risk"] > 0
    assert rows[0]["band"] == "high"


def test_actions_block_closure(store: Store) -> None:
    risk_id = _register(store)
    action = risk.add_action(
        store,
        risk_id,
        title="Fit alarm dialler",
        owner="technician",
        due_date="2026-05-01",
    )
    overdue = risk.overdue_actions(store)
    assert overdue[0]["risk_code"] == "RISK-1" and overdue[0]["days_overdue"] == 31
    with pytest.raises(RuleRefusedError, match="open mitigation"):
        risk.set_risk_status(store, risk_id, "closed", reason="done")
    risk.complete_action(store, action.id, done_date="2026-05-20")
    with pytest.raises(RuleRefusedError):
        risk.complete_action(store, action.id)
    closed = risk.set_risk_status(store, risk_id, "closed", reason="mitigated")
    assert closed.status == "closed"
    with pytest.raises(RuleRefusedError):
        risk.add_action(store, risk_id, title="late action")
    assert risk.risk_register(store) == []


def test_rescore_and_reviews(store: Store) -> None:
    risk_id = _register(store, review_date="2026-05-01")
    reviews = risk.overdue_reviews(store)
    assert reviews[0]["days_overdue"] == 31
    rescored = risk.rescore_risk(store, risk_id, likelihood=1, impact=5, reason="alarms fitted")
    assert rescored.score == 5 and rescored.band == "medium"
    history = risk.risk_history(store, risk_id)
    assert any("score 15 -> 5" in row["detail"] for row in history)


def test_dashboard_and_contingency_gaps(store: Store) -> None:
    _register(store, likelihood=5, impact=5, contingency="", owner="")
    dashboard = risk.risk_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["by_band"]["extreme"] == 1
    assert dashboard["extreme"][0]["code"] == "RISK-1"
    gaps = risk.contingency_coverage(store)
    assert gaps[0]["band"] == "extreme"


def test_risk_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok_line(
        db,
        "risk register --code RISK-1 --title 'Freezer failure'"
        " --category equipment_failure --likelihood 3 --impact 5"
        " --owner curator --review-date 2022-07-01"
        " --contingency 'move lots to partner site'",
    )
    code, payload = run_json(db, capsys, "risk", "show", "1")
    assert code == 0 and payload["score"] == 15 and payload["band"] == "high"
    run_ok_line(db, "risk add-action 1 --title 'Fit alarm' --due-date 2022-05-01")
    assert run(db, "risk", "overdue-actions") == 1
    assert run(db, "risk", "dashboard") == 1
    run_ok_line(db, "risk complete-action 1 --done-date 2022-05-20")
    assert run(db, "risk", "overdue-actions") == 0
    code, payload = run_json(db, capsys, "risk", "register-report")
    assert code == 0 and payload[0]["open_actions"] == 0
