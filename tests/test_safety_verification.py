"""Safety verification rounds: sampling, verdicts, cases, reports.

The suite follows a verifier's visit end to end -- sample drawn
oldest-unverified first, shelf observations deriving verdicts,
discrepancies opening graded cases -- because the rules that matter
are sequence rules: what blocks completion, what refreshes a
deposit, and what must never be edited after the fact.
"""

import datetime

import pytest

from conftest import (
    make_accession,
    make_lot,
    run_json_line,
    run_ok_line,
    seed_cli_accession,
)
from sementa import safety
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa import safety_verification_reports as reports
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_partner_site(store: Store) -> int:
    """The signed black-box partner most tests verify against."""
    site = safety.create_site(
        store,
        code="PARTNER-1",
        name="Verification Partner",
        country="NL",
        agreement_status="signed",
        storage_conditions="sealed-packet vault",
    )
    return site.id


@pytest.fixture()
def site_id(store: Store) -> int:
    return make_partner_site(store)


_counter = iter(range(100, 10000))


def add_deposit(
    store: Store,
    ids: dict[str, int],
    site: int,
    *,
    quantity: int = 1000,
    stored: str = "2022-01-10",
    verified: str | None = None,
) -> int:
    """One stored deposit on its own accession, optionally re-verified."""
    number = next(_counter)
    accession_id = make_accession(store, ids["taxon"], ids["donor"], number=f"ACC-{number:04d}")
    lot_id = make_lot(
        store, accession_id, ids["chamber"], code=f"LOT-{number}", quantity_seeds=5000
    )
    deposit = safety.plan_deposit(
        store,
        code=f"DEP-{number}",
        accession_id=accession_id,
        lot_id=lot_id,
        site_id=site,
        quantity_seeds=quantity,
    )
    safety.ship_deposit(store, deposit.id, shipped_date="2022-01-02")
    safety.confirm_stored(store, deposit.id, stored_date=stored)
    if verified:
        safety.verify_deposit(store, deposit.id, verified_date=verified)
    return deposit.id


def open_round(
    store: Store,
    site: int,
    *,
    code: str = "VR-1",
    sample_size: int = 1,
    method: str = "count",
    verifier: str = "A. Verifier",
    scheduled: str = "2026-06-01",
) -> int:
    """A round dispatched and started on the frozen today."""
    round_row = verify.plan_round(
        store,
        code=code,
        partner_site_id=site,
        scheduled_date=scheduled,
        sample_size=sample_size,
        method=method,
        verifier=verifier,
    )
    verify.dispatch_round(store, round_row.id, dispatched_date="2026-06-01")
    verify.start_round(store, round_row.id, started_date="2026-06-01")
    return round_row.id


def only_item(store: Store, round_id: int) -> verify.VerificationItem:
    items = verify.list_items(store, round_id)
    assert len(items) == 1
    return items[0]


def plan_single(store: Store, site: int, *, verifier: str = "") -> verify.VerificationRound:
    """Plan a one-deposit round scheduled for the frozen today."""
    return verify.plan_round(
        store,
        code="VR-1",
        partner_site_id=site,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier=verifier,
    )


def test_sample_draws_oldest_unverified_first(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2025-06-01")
    oldest = add_deposit(store, seeded_ids, site_id, verified="2023-03-01")
    middle = add_deposit(store, seeded_ids, site_id, verified="2024-04-01")
    sample = verify.select_sample(store, site_id, 2)
    assert [deposit.id for deposit in sample] == [oldest, middle]
    round_row = verify.plan_round(
        store,
        code="VR-1",
        partner_site_id=site_id,
        scheduled_date="2026-07-01",
        sample_size=2,
        verifier="A. Verifier",
    )
    items = verify.list_items(store, round_row.id)
    assert [item.safety_deposit_id for item in items] == [oldest, middle]
    assert all(item.expected_seeds == 1000 and item.verdict == "pending" for item in items)
    # Deposits promised to the open round are invisible to the next draw.
    remaining = verify.select_sample(store, site_id, 5)
    assert len(remaining) == 1 and remaining[0].id not in (oldest, middle)
    assert verify.get_round_by_code(store, "VR-1").id == round_row.id
    assert [row.code for row in verify.list_rounds(store, status="planned")] == ["VR-1"]


def test_plan_refusals(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    with pytest.raises(RuleRefusedError, match="fewer than the requested sample"):
        verify.plan_round(
            store,
            code="VR-X",
            partner_site_id=site_id,
            scheduled_date="2026-07-01",
            sample_size=3,
        )
    with pytest.raises(ValidationError):
        verify.plan_round(
            store,
            code="VR-Y",
            partner_site_id=site_id,
            scheduled_date="2026-07-01",
            sample_size=0,
        )
    with pytest.raises(ValidationError, match="method"):
        verify.plan_round(
            store,
            code="VR-Z",
            partner_site_id=site_id,
            scheduled_date="2026-07-01",
            sample_size=1,
            method="guesswork",
        )
    with pytest.raises(NotFoundError):
        verify.plan_round(
            store,
            code="VR-W",
            partner_site_id=999,
            scheduled_date="2026-07-01",
            sample_size=1,
        )


def test_round_lifecycle_and_dispatch_needs_verifier(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_row = plan_single(store, site_id)
    with pytest.raises(RuleRefusedError, match="no verifier"):
        verify.dispatch_round(store, round_row.id)
    with pytest.raises(RuleRefusedError, match="cannot move from planned to in_progress"):
        verify.start_round(store, round_row.id)
    cancelled = verify.cancel_round(store, round_row.id, reason="partner freezer audit")
    assert cancelled.status == "cancelled" and cancelled.cancelled_reason
    with pytest.raises(RuleRefusedError, match="cannot move from cancelled"):
        verify.cancel_round(store, round_row.id, reason="again")
    with pytest.raises(ValidationError):
        verify.cancel_round(store, round_row.id, reason="  ")


def test_confirmation_refreshes_deposit_at_tolerance_boundary(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    deposit_id = add_deposit(store, seeded_ids, site_id, quantity=1000)
    assert safety.get_deposit(store, deposit_id).status == "stored"
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    # Exactly 5 percent short still confirms; the boundary is inclusive.
    observed = cases.record_observation(
        store,
        item.id,
        condition="intact",
        observed_seeds=950,
        observed_date="2026-06-01",
    )
    assert observed.verdict == "confirmed" and observed.deviation_percent == 5.0
    deposit = safety.get_deposit(store, deposit_id)
    assert deposit.status == "verified"
    assert deposit.last_verified_date == TODAY
    assert cases.case_for_item(store, item.id) is None
    done = verify.complete_round(store, round_id, completed_date="2026-06-01")
    assert done.status == "completed" and done.completed_date == TODAY


def test_visual_round_confirms_without_a_count(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id)
    round_id = open_round(store, site_id, method="visual")
    item = only_item(store, round_id)
    observed = cases.record_observation(store, item.id, condition="intact")
    assert observed.verdict == "confirmed" and observed.observed_seeds is None
    assert observed.deviation_percent is None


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


def test_observation_shape_rules(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    planned = verify.plan_round(
        store,
        code="VR-0",
        partner_site_id=site_id,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier="V",
    )
    pending = only_item(store, planned.id)
    with pytest.raises(RuleRefusedError, match="open shelf visit"):
        cases.record_observation(store, pending.id, condition="intact", observed_seeds=1000)
    verify.cancel_round(store, planned.id, reason="reschedule")
    round_id = open_round(store, site_id, code="VR-1")
    item = only_item(store, round_id)
    with pytest.raises(ValidationError, match="observed_seeds"):
        cases.record_observation(store, item.id, condition="intact")
    with pytest.raises(ValidationError, match="missing packet cannot hold"):
        cases.record_observation(store, item.id, condition="missing", observed_seeds=40)
    with pytest.raises(ValidationError, match="record it as missing"):
        cases.record_observation(store, item.id, condition="intact", observed_seeds=0)
    with pytest.raises(ValidationError, match="predates started_date"):
        cases.record_observation(
            store,
            item.id,
            condition="intact",
            observed_seeds=1000,
            observed_date="2026-05-01",
        )
    with pytest.raises(ValidationError, match="condition"):
        cases.record_observation(store, item.id, condition="shiny", observed_seeds=1000)


def test_add_and_remove_items(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    first = add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    second = add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    other_site = safety.create_site(
        store, code="PARTNER-2", name="Other", country="SE", agreement_status="signed"
    ).id
    foreign = add_deposit(store, seeded_ids, other_site)
    round_row = plan_single(store, site_id, verifier="V")
    added = verify.add_item(store, round_row.id, safety_deposit_id=second)
    assert verify.get_round(store, round_row.id).sample_size == 2
    with pytest.raises(ConflictError, match="already sampled"):
        verify.add_item(store, round_row.id, safety_deposit_id=first)
    with pytest.raises(ValidationError, match="not this round's site"):
        verify.add_item(store, round_row.id, safety_deposit_id=foreign)
    trimmed = verify.remove_item(store, added.id)
    assert trimmed.sample_size == 1
    last = only_item(store, round_row.id)
    with pytest.raises(RuleRefusedError, match="no sample"):
        verify.remove_item(store, last.id)


def test_deposit_returned_mid_round_can_be_removed_with_reason(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    kept = add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    returned = add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id, sample_size=2)
    items = {item.safety_deposit_id: item for item in verify.list_items(store, round_id)}
    with pytest.raises(RuleRefusedError, match="still verified"):
        verify.remove_item(store, items[kept].id, reason="awkward packet")
    safety.return_deposit(store, returned, new_lot_code="LOT-HOME")
    with pytest.raises(RuleRefusedError, match="no longer on the partner shelf"):
        cases.record_observation(store, items[returned].id, condition="intact", observed_seeds=1000)
    with pytest.raises(ValidationError):
        verify.remove_item(store, items[returned].id)
    shrunk = verify.remove_item(store, items[returned].id, reason="deposit returned home mid-round")
    assert shrunk.sample_size == 1
    cases.record_observation(store, items[kept].id, condition="intact", observed_seeds=1000)
    assert verify.complete_round(store, round_id).status == "completed"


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


def test_site_coverage_never_and_stale(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    confirmed = add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    assert item.safety_deposit_id == confirmed
    cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    coverage = reports.site_coverage(store, site_id, interval_years=5, today=TODAY)
    assert coverage["eligible_deposits"] == 2
    assert coverage["confirmed_within_interval"] == 1
    assert coverage["coverage_percent"] == 50.0
    assert len(coverage["never_confirmed"]) == 1  # type: ignore[arg-type]
    assert coverage["stale_confirmations"] == []
    # Six years on, the same confirmation is stale, not never.
    later = reports.site_coverage(store, site_id, interval_years=5, today=datetime.date(2032, 6, 2))
    assert later["coverage_percent"] == 0.0
    assert len(later["stale_confirmations"]) == 1  # type: ignore[arg-type]
    rows = reports.coverage_by_site(store, today=TODAY)
    assert rows[0]["site_code"] == "PARTNER-1"


def test_overdue_rounds_boundary(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    verify.plan_round(
        store,
        code="VR-LATE",
        partner_site_id=site_id,
        scheduled_date="2026-05-20",
        sample_size=1,
        verifier="V",
    )
    verify.plan_round(
        store,
        code="VR-TODAY",
        partner_site_id=site_id,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier="V",
    )
    overdue = reports.overdue_rounds(store, today=TODAY)
    assert [row["round_code"] for row in overdue] == ["VR-LATE"]
    assert overdue[0]["days_overdue"] == 12 and overdue[0]["pending_items"] == 1


def test_discrepancy_reports_and_dashboard(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id, sample_size=2)
    items = verify.list_items(store, round_id)
    cases.record_observation(store, items[0].id, condition="missing")
    cases.record_observation(store, items[1].id, condition="damaged", observed_seeds=1000)
    open_rows = reports.open_discrepancies(store, today=TODAY)
    assert [row["severity"] for row in open_rows] == ["critical", "minor"]
    assert open_rows[0]["age_days"] == 0
    critical_only = reports.open_discrepancies(store, severity="critical", today=TODAY)
    assert len(critical_only) == 1
    summary = reports.discrepancy_summary(store)
    assert summary["cases"] == 2 and summary["closed_percent"] == 0.0
    assert summary["by_condition"] == {"damaged": 1, "missing": 1}
    census = reports.condition_census(store)
    assert census["by_condition"]["missing"] == 1  # type: ignore[index]
    outcomes = reports.method_outcomes(store)
    assert outcomes[0]["method"] == "count"
    assert outcomes[0]["discrepancy_percent"] == 100.0
    dashboard = reports.verification_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["coverage_percent"] == 0.0
    history = reports.deposit_history(store, items[0].safety_deposit_id)
    assert history["times_sampled"] == 1 and history["unresolved_cases"] == 1
    assert history["last_confirmed_date"] is None
    round_view = reports.round_summary(store, round_id)
    assert round_view["items_by_verdict"] == {"pending": 0, "confirmed": 0, "discrepancy": 2}
    assert round_view["unresolved_cases"] == 2


def test_verify_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "chamber add --code VERIFY-VAULT --name Verify-vault --type base"
        " --temperature-c -18 --relative-humidity 12 --capacity-lots 40",
    )
    run_ok_line(
        db,
        "lot add --code LOT-VERIFY --accession-id 1 --chamber-id 1"
        " --harvest-year 2025 --quantity-seeds 5000",
    )
    run_ok_line(
        db,
        "safety add-site --code PARTNER-1 --name Partner --country NO" " --agreement-status signed",
    )
    run_ok_line(
        db,
        "safety plan --code DEP-1 --accession-id 1 --lot-id 1 --site-id 1" " --quantity-seeds 1000",
    )
    run_ok_line(db, "safety ship 1 --shipped-date 2022-05-01")
    run_ok_line(db, "safety store 1 --stored-date 2022-05-10")
    run_ok_line(
        db,
        "verify plan --code VR-1 --partner-site-id 1 --scheduled-date 2022-06-01"
        " --sample-size 1 --method count --verifier Verifier",
    )
    run_ok_line(db, "verify dispatch 1 --dispatched-date 2022-06-01")
    run_ok_line(db, "verify start 1 --started-date 2022-06-01")
    run_ok_line(db, "verify observe 1 --condition intact --observed-seeds 990")
    run_ok_line(db, "verify complete 1 --completed-date 2022-06-01")
    code, payload = run_json_line(db, capsys, "verify coverage 1")
    assert code == 0
    assert isinstance(payload, dict) and payload["coverage_percent"] == 100.0
    code, payload = run_json_line(db, capsys, "verify overdue")
    assert code == 0 and payload == []
    run_ok_line(db, "verify dashboard")


def test_add_item_guards_and_remove_observed(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    spare = add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id)
    with pytest.raises(RuleRefusedError, match="only while planned"):
        verify.add_item(store, round_id, safety_deposit_id=spare)
    item = only_item(store, round_id)
    cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    with pytest.raises(RuleRefusedError, match="evidence"):
        verify.remove_item(store, item.id)
    verify.complete_round(store, round_id)
    safety.return_deposit(store, spare, new_lot_code="LOT-BACK")
    planned = verify.plan_round(
        store,
        code="VR-2",
        partner_site_id=site_id,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier="V",
    )
    with pytest.raises(RuleRefusedError, match="cannot be verified"):
        verify.add_item(store, planned.id, safety_deposit_id=spare)


def test_coverage_cutoff_leap_day(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    coverage = reports.site_coverage(
        store, site_id, interval_years=5, today=datetime.date(2028, 2, 29)
    )
    assert coverage["cutoff_date"] == "2023-02-28"
