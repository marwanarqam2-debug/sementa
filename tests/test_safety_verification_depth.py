"""Verification depth: briefings, guidance, quality grades, previews.

Depth is where evidence becomes judgement, so these tests check the
readings and grades a curator would quote upward -- and that the
guidance payloads keep the shared shapes the CLI renders elsewhere.
"""

import pytest

from conftest import run_json_line, run_line
from sementa import safety
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa import safety_verification_depth as depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_safety_verification import (
    TODAY,
    add_deposit,
    make_partner_site,
    only_item,
    open_round,
)


@pytest.fixture()
def site_id(store: Store) -> int:
    return make_partner_site(store)


def missing_packet_round(store: Store, ids: dict[str, int], site: int) -> int:
    """One deposit, one round, one packet that is not on the shelf."""
    add_deposit(store, ids, site)
    round_id = open_round(store, site)
    cases.record_observation(store, only_item(store, round_id).id, condition="missing")
    return round_id


def confirm_one(store: Store, site: int, code: str = "VR-1") -> int:
    round_id = open_round(store, site, code=code)
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    verify.complete_round(store, round_id)
    return round_id


def test_site_briefing_readings(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    empty = depth.site_briefing(store, site_id, today=TODAY)
    assert "nothing to sample" in str(empty["reading"])
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    weak = depth.site_briefing(store, site_id, today=TODAY)
    assert "under half" in str(weak["reading"])
    confirm_one(store, site_id)
    confirm_one(store, site_id, code="VR-2")
    sound = depth.site_briefing(store, site_id, today=TODAY)
    assert sound["reading"] == "deposits confirmed within interval and no cases outstanding"
    assert sound["rounds"] == 2 and sound["open_rounds"] == 0


def test_site_briefing_critical_outranks_coverage(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    round_id = missing_packet_round(store, seeded_ids, site_id)
    briefing = depth.site_briefing(store, site_id, today=TODAY)
    assert briefing["critical_cases"] == 1
    assert "contradicts the register" in str(briefing["reading"])
    round_view = depth.round_briefing(store, round_id)
    assert round_view["reading"] == "all packets observed, but completion is blocked"


def test_round_briefing_pending_and_clean(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id)
    pending = depth.round_briefing(store, round_id)
    assert "awaiting a shelf visit" in str(pending["reading"])
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    verify.complete_round(store, round_id)
    clean = depth.round_briefing(store, round_id)
    assert clean["reading"] == "every sampled packet confirmed as registered"


def test_guidance_payload_shapes(store: Store) -> None:
    checklist = depth.checklist(store, "observing")
    assert checklist["phase"] == "observing"
    steps = checklist["steps"]
    assert isinstance(steps, list) and steps[0]["step"] == 1
    assert checklist["step_count"] == len(steps)
    with pytest.raises(ValidationError, match="phase must be one of"):
        depth.checklist(store, "tidying")
    glossary = depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 102
    assert terms[0]["term"] == "verification round"
    faq = depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 26
    assert all(row["question"].endswith("?") for row in questions)


def test_site_quality_deductions(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    bare = depth.site_quality(store, site_id, today=TODAY)
    assert bare["site_code"] == "PARTNER-1"
    assert float(str(bare["score"])) < 100.0
    assert any("no eligible deposits" in finding for finding in bare["findings"])  # type: ignore[union-attr]
    add_deposit(store, seeded_ids, site_id)
    unconfirmed = depth.site_quality(store, site_id, today=TODAY)
    findings = unconfirmed["findings"]
    assert isinstance(findings, list)
    assert any("never confirmed" in finding for finding in findings)
    assert any("coverage is 0.0%" in finding for finding in findings)
    confirm_one(store, site_id)
    clean = depth.site_quality(store, site_id, today=TODAY)
    assert clean["score"] == 100.0
    assert clean["grade"] == "audit_ready"
    assert clean["findings"] == ["no audit hygiene findings"]


def test_site_quality_critical_and_lapsed_agreement(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    missing_packet_round(store, seeded_ids, site_id)
    safety.set_site_agreement(store, site_id, "expired")
    quality = depth.site_quality(store, site_id, today=TODAY)
    findings = quality["findings"]
    assert isinstance(findings, list)
    assert any("critical case" in finding for finding in findings)
    assert any("agreement is expired" in finding for finding in findings)
    assert quality["grade"] in ("needs_work", "audit_risk")


def test_portfolio_quality_worst_first(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id)
    confirm_one(store, site_id)
    safety.create_site(
        store,
        code="PARTNER-EMPTY",
        name="Empty",
        country="SE",
        agreement_status="pending",
    )
    rows = depth.portfolio_quality(store, today=TODAY)
    assert [row["site_code"] for row in rows] == ["PARTNER-EMPTY", "PARTNER-1"]
    assert float(str(rows[0]["score"])) < float(str(rows[1]["score"]))


def test_plan_preview_matches_planning_draw(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    oldest = add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2025-01-01")
    preview = depth.plan_preview(store, site_id, sample_size=1)
    assert preview["fillable"] is True
    sample = preview["sample"]
    assert isinstance(sample, list) and len(sample) == 1
    assert sample[0]["expected_seeds"] == 1000
    assert sample[0]["last_verified_date"] == "2023-01-01"
    round_id = open_round(store, site_id)
    assert only_item(store, round_id).safety_deposit_id == oldest
    too_big = depth.plan_preview(store, site_id, sample_size=9)
    assert too_big["fillable"] is False
    assert "cannot fill" in str(too_big["reading"])


def test_complete_preview_blockers(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id)
    blocked = depth.complete_preview(store, round_id)
    assert blocked["completable"] is False
    assert any("pending" in blocker for blocker in blocked["blockers"])  # type: ignore[union-attr]
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="damaged", observed_seeds=1000)
    ready = depth.complete_preview(store, round_id)
    assert ready["completable"] is True
    assert ready["unresolved_cases"] == 1  # minor case rides on
    assert "follow-up" in str(ready["reading"])


def test_method_notes_thresholds(store: Store) -> None:
    notes = depth.method_notes(store)
    assert notes["tolerance_percent"] == 5.0
    assert notes["critical_deviation_percent"] == 25.0
    thresholds = notes["thresholds"]
    assert isinstance(thresholds, dict)
    assert "missing packet" in thresholds["critical_case"]
    assert isinstance(notes["notes"], list) and len(notes["notes"]) >= 8


def test_depth_cli_commands(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json_line(db, capsys, "verify glossary")
    assert code == 0 and isinstance(payload, dict) and payload["terms"]
    code, payload = run_json_line(db, capsys, "verify checklist planning")
    assert code == 0 and isinstance(payload, dict) and payload["step_count"] == 13
    code, payload = run_json_line(db, capsys, "verify faq")
    assert code == 0 and isinstance(payload, dict) and payload["questions"]
    code, payload = run_json_line(db, capsys, "verify methods")
    assert code == 0 and isinstance(payload, dict)
    assert payload["tolerance_percent"] == 5.0
    assert run_line(db, "verify portfolio-quality") == 0
    assert run_line(db, "verify discrepancies") == 0


def test_briefing_slipping_and_follow_up_readings(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    confirm_one(store, site_id)
    verify.plan_round(
        store,
        code="VR-LATE",
        partner_site_id=site_id,
        scheduled_date="2026-05-01",
        sample_size=1,
        verifier="V",
    )
    slipping = depth.site_briefing(store, site_id, today=TODAY)
    assert slipping["reading"] == "coverage sound but a scheduled round is slipping"
    quality = depth.site_quality(store, site_id, today=TODAY)
    assert any("overdue" in finding for finding in quality["findings"])  # type: ignore[union-attr]
    verify.cancel_round(store, 2, reason="partner unavailable")
    cancelled = depth.round_briefing(store, 2)
    assert "cancelled" in str(cancelled["reading"])


def test_briefing_follow_up_and_ageing_major(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id, method="visual", sample_size=2)
    items = verify.list_items(store, round_id)
    cases.record_observation(store, items[0].id, condition="intact")
    cases.record_observation(store, items[1].id, condition="mouldy")
    verify.complete_round(store, round_id)
    briefing = depth.site_briefing(store, site_id, today=TODAY)
    assert briefing["reading"] == "verified lately, with follow-up cases still to close"
    round_view = depth.round_briefing(store, round_id)
    assert "follow-up cases" in str(round_view["reading"])
    import datetime

    aged = depth.site_quality(store, site_id, today=datetime.date(2026, 12, 1))
    assert any("ageing past 90" in finding for finding in aged["findings"])  # type: ignore[union-attr]
