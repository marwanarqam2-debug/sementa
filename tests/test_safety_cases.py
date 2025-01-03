"""Safety verification cases, deposits, and rounds."""

import pytest

import test_safety_verification as _helpers
from sementa import safety
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = _helpers.TODAY
add_deposit = _helpers.add_deposit
make_partner_site = _helpers.make_partner_site
only_item = _helpers.only_item
open_round = _helpers.open_round
plan_single = _helpers.plan_single


@pytest.fixture()
def site_id(store: Store) -> int:
    return make_partner_site(store)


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
