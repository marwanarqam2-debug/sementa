"""Dormancy treatments: recording, linking, and effectiveness."""

import pytest

from conftest import make_lot, make_viability_test
from sementa.dormancy import (
    get_dormancy_treatment,
    link_treatment_test,
    list_dormancy_treatments,
    treatment_effectiveness,
)
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.lots import discard_lot
from sementa.store import Store
from test_seed_health import lot_id, make_treatment

__all__ = ["lot_id"]


def test_record_dormancy_treatment(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    treatment = get_dormancy_treatment(store, treatment_id)
    assert treatment.end_date.isoformat() == "2026-04-09"
    assert treatment.as_dict()["end_date"] == "2026-04-09"
    assert treatment.viability_test_id is None
    control_id = make_treatment(store, lot_id, method="none", duration_days=0, temperature_c=None)
    assert get_dormancy_treatment(store, control_id).method == "none"
    assert [t.id for t in list_dormancy_treatments(store, lot_id=lot_id)] == [
        control_id,
        treatment_id,
    ]


def test_dormancy_treatment_rules(store: Store, lot_id: int) -> None:
    with pytest.raises(ValidationError, match="untreated control"):
        make_treatment(store, lot_id, method="none", duration_days=7, temperature_c=None)
    with pytest.raises(ValidationError, match="temperature_c is required"):
        make_treatment(store, lot_id, temperature_c=None)
    with pytest.raises(ValidationError, match="at least 1"):
        make_treatment(store, lot_id, duration_days=0)
    with pytest.raises(ValidationError, match="method must be one of"):
        make_treatment(store, lot_id, method="prayer")
    with pytest.raises(ValidationError, match="future"):
        make_treatment(store, lot_id, treatment_date="2027-03-10")
    discard_lot(store, lot_id, reason="mould")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_treatment(store, lot_id)


def test_linked_viability_test_must_be_this_lots_after_treatment(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    lot_id = seeded_ids["lot"]
    other_id = make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-2")
    foreign_test = make_viability_test(store, other_id, test_date="2026-04-15")
    early_test = make_viability_test(store, lot_id, test_date="2026-03-01")
    with pytest.raises(ValidationError, match="belongs to lot"):
        make_treatment(store, lot_id, viability_test_id=foreign_test)
    with pytest.raises(ValidationError, match="predates"):
        make_treatment(store, lot_id, viability_test_id=early_test)
    follow_up = make_viability_test(store, lot_id, test_date="2026-04-15")
    treatment_id = make_treatment(store, lot_id, viability_test_id=follow_up)
    assert get_dormancy_treatment(store, treatment_id).viability_test_id == follow_up


def test_link_treatment_test_is_set_once(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    follow_up = make_viability_test(store, lot_id, test_date="2026-04-15")
    linked = link_treatment_test(store, treatment_id, follow_up)
    assert linked.viability_test_id == follow_up
    # Relinking the same test is a no-op answer; a different one conflicts.
    assert link_treatment_test(store, treatment_id, follow_up).id == treatment_id
    another = make_viability_test(store, lot_id, test_date="2026-05-01")
    with pytest.raises(ConflictError, match="already linked"):
        link_treatment_test(store, treatment_id, another)
    with pytest.raises(NotFoundError):
        link_treatment_test(store, 9999, follow_up)


def test_treatment_effectiveness_pairs_nearest_tests(store: Store, lot_id: int) -> None:
    before = make_viability_test(
        store, lot_id, test_date="2026-03-01", normal_seedlings=80, dormant_seeds=100
    )
    treatment_id = make_treatment(store, lot_id)
    # Mid-stratification: never read as the outcome.
    make_viability_test(store, lot_id, test_date="2026-03-20", normal_seedlings=90)
    after = make_viability_test(
        store, lot_id, test_date="2026-04-15", normal_seedlings=170, dormant_seeds=10
    )
    effect = treatment_effectiveness(store, treatment_id)
    assert (effect.before_test_id, effect.after_test_id) == (before, after)
    assert effect.after_source == "nearest"
    assert effect.germination_before_percent == 40.0
    assert effect.germination_after_percent == 85.0
    assert effect.germination_delta_points == 45.0
    assert effect.dormant_before_percent == 50.0
    assert effect.dormant_after_percent == 5.0
    assert effect.verdict == "improved"
    assert effect.as_dict()["verdict"] == "improved"


def test_treatment_effectiveness_linked_test_outranks_nearest(store: Store, lot_id: int) -> None:
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=80)
    treatment_id = make_treatment(store, lot_id)
    linked = make_viability_test(store, lot_id, test_date="2026-04-10", normal_seedlings=150)
    make_viability_test(store, lot_id, test_date="2026-05-01", normal_seedlings=190)
    link_treatment_test(store, treatment_id, linked)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.after_test_id == linked
    assert effect.after_source == "linked"


def test_treatment_effectiveness_unchanged_and_insufficient(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.verdict == "insufficient_data"
    assert effect.germination_delta_points is None
    assert effect.after_source is None
    # Overlapping Wilson intervals are "unchanged", however the
    # point estimates moved.
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=184)
    make_viability_test(store, lot_id, test_date="2026-04-15", normal_seedlings=186)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.germination_delta_points == 1.0
    assert effect.verdict == "unchanged"
    with pytest.raises(NotFoundError):
        treatment_effectiveness(store, 9999)
