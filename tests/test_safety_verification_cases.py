"""Safety verification cases: discrepancies and resolution.

Split from test_safety_verification so rounds and cases
each fit in one file; shared makers stay imported."""

import pytest

from sementa import safety
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store
from test_safety_verification import TODAY, add_deposit, only_item, open_round, site_id

__all__ = ["site_id"]


def test_short_count_opens_minor_case_and_leaves_deposit(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    deposit_id = add_deposit(store, seeded_ids, site_id, quantity=1000)
    before = safety.get_deposit(store, deposit_id)
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    observed = cases.record_observation(store, item.id, condition="intact", observed_seeds=920)
    assert observed.verdict == "discrepancy"
    case = cases.case_for_item(store, item.id)
    assert case is not None and case.severity == "minor" and case.status == "open"
    assert case.opened_date == TODAY
    after = safety.get_deposit(store, deposit_id)
    assert after.status == before.status
    assert after.last_verified_date == before.last_verified_date
    with pytest.raises(ConflictError, match="already recorded"):
        cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    # A minor case does not hold the round open.
    assert verify.complete_round(store, round_id).status == "completed"
    assert [row.id for row in verify.list_cases(store, severity="minor")] == [case.id]


def test_severity_bands() -> None:
    assert verify.severity_for(1000, None, "missing") == "critical"
    assert verify.severity_for(1000, 0, "missing") == "critical"
    assert verify.severity_for(1000, 700, "intact") == "critical"
    assert verify.severity_for(1000, 1300, "intact") == "critical"  # surplus counts
    assert verify.severity_for(1000, 880, "intact") == "major"
    assert verify.severity_for(1000, 1000, "mouldy") == "major"
    assert verify.severity_for(1000, 1000, "damaged") == "minor"
    assert verify.severity_for(1000, 940, "damaged") == "minor"
    assert verify.deviation_percent(1000, 1050) == 5.0


def test_missing_packet_is_critical_and_blocks_completion(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    deposit_id = add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="missing")
    case = cases.case_for_item(store, item.id)
    assert case is not None and case.severity == "critical"
    assert verify.round_blockers(store, round_id)
    with pytest.raises(RuleRefusedError, match="critical discrepancy"):
        verify.complete_round(store, round_id)
    investigating = cases.investigate_case(store, case.id, notes="searching bay 4")
    assert investigating.status == "investigating" and investigating.unresolved
    with pytest.raises(ValidationError):
        cases.write_off_case(store, case.id, reason="")
    closed = cases.write_off_case(store, case.id, reason="bay searched twice; packet not found")
    assert closed.status == "written_off" and closed.resolved_date == TODAY
    assert verify.complete_round(store, round_id).status == "completed"
    # Write-off closed the investigation, not the deposit.
    assert safety.get_deposit(store, deposit_id).status == "stored"
    with pytest.raises(RuleRefusedError, match="cannot move from written_off"):
        cases.resolve_case(store, case.id, reason="found after all")


def test_major_case_rides_on_as_follow_up(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id, method="visual")
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="mouldy")
    case = cases.case_for_item(store, item.id)
    assert case is not None and case.severity == "major"
    assert verify.complete_round(store, round_id).status == "completed"
    resolved = cases.resolve_case(
        store, case.id, reason="packet dried, repacked, germination drawn"
    )
    assert resolved.status == "resolved" and not resolved.unresolved


def test_case_resolution_date_rules(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="damaged", observed_seeds=1000)
    case = cases.case_for_item(store, item.id)
    assert case is not None
    with pytest.raises(ValidationError, match="predates opened_date"):
        cases.resolve_case(store, case.id, reason="repacked", resolved_date="2026-05-01")
    resolved = cases.resolve_case(store, case.id, reason="seal replaced, count agreed")
    assert resolved.resolution_reason.startswith("seal replaced")
