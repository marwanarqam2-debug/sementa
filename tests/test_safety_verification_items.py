"""Safety verification items: adding, removing, and guards."""

import pytest

from sementa import safety
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store
from test_safety_verification import add_deposit, only_item, open_round, plan_single, site_id

__all__ = ["site_id"]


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
