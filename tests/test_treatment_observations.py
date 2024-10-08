"""Treatment observations: window and value rules, contamination."""

import pytest

from sementa import treatment
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_treatment import make_batch, observe_contamination


def test_observation_window_rules(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    with pytest.raises(RuleRefusedError, match="observations belong"):
        treatment.record_observation(
            store, batch_id, kind="moisture", value=12.0, observer="bench-a"
        )
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError, match="predates started_date"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-20",
            kind="moisture",
            value=12.0,
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="future"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-06-02",
            kind="moisture",
            value=12.0,
            observer="bench-a",
        )
    reading = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-22",
        kind="temperature",
        value=15.0,
        observer="bench-a",
    )
    assert reading.contamination_breach is False
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=88.0
    )
    final = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-28",
        kind="germination",
        value=88.0,
        observer="lab",
    )
    assert final.kind == "germination"
    with pytest.raises(ValidationError, match="after completed_date"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-29",
            kind="visual",
            detail="late note",
            observer="lab",
        )
    treatment.release_batch(store, batch_id)
    with pytest.raises(RuleRefusedError, match="observations belong"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-28",
            kind="visual",
            detail="postscript",
            observer="lab",
        )
    assert len(treatment.list_observations(store, batch_id)) == 2


def test_observation_value_rules(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError, match="between"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="moisture",
            value=140.0,
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="not a numeric value"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="visual",
            value=3.0,
            detail="looks fine",
            observer="bench-a",
        )
    with pytest.raises(ValidationError, match="need detail"):
        treatment.record_observation(
            store,
            batch_id,
            observed_date="2026-05-22",
            kind="visual",
            observer="bench-a",
        )
    note = treatment.record_observation(
        store,
        batch_id,
        observed_date="2026-05-22",
        kind="visual",
        detail="coats evenly breached",
        observer="bench-a",
    )
    assert note.value is None


def test_contamination_breach_blocks_release(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    observe_contamination(store, batch_id, 8.0)
    treatment.complete_batch(
        store, batch_id, completed_date="2026-05-28", post_germination_percent=95.0
    )
    summary = treatment.contamination_summary(store, batch_id)
    assert summary["flagged"] is True and summary["breaches"] == 1
    with pytest.raises(RuleRefusedError, match="contamination reached"):
        treatment.release_batch(store, batch_id)
    released = treatment.release_batch(
        store, batch_id, waiver_reason="re-disinfected and re-plated clean"
    )
    assert released.status == "released"


def test_contamination_at_limit_does_not_flag(store: Store, stocked: dict[str, int]) -> None:
    batch_id = make_batch(store, stocked)
    treatment.start_batch(store, batch_id, started_date="2026-05-21")
    observe_contamination(store, batch_id, 5.0)
    assert treatment.contamination_summary(store, batch_id)["flagged"] is False
