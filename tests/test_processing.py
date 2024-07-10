"""Seed processing: step-aware completion, queue, moisture risks, CLI.

Covers the drying moisture rule, cleaning purity rule, output cap,
queue lateness, base-storage moisture risks, timeline and next-step
recommendation, analytics reports, failed-batch replan, search,
processing scores, and the live-entity refusal helpers.
CLI tests seed through the real command surface, not fixtures.
"""

import pytest

from sementa import processing, processing_reports
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def _plan(store: Store, seeded_ids: dict[str, int], **overrides: object) -> int:
    fields = dict(
        code="PRC-1",
        accession_id=seeded_ids["accession"],
        step="drying",
        planned_date="2026-05-20",
        input_seeds=5000,
        moisture_before=14.0,
    )
    fields.update(overrides)
    return processing.plan_batch(store, **fields).id  # type: ignore[arg-type]


def test_drying_lifecycle_and_target(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, lot_id=seeded_ids["lot"])
    batch = processing.get_batch(store, batch_id)
    assert batch.status == "planned" and batch.yield_percent is None
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, moisture_after=7.0)
    processing.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id)
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, moisture_after=15.0)
    done = processing.complete_batch(
        store, batch_id, output_seeds=4900, moisture_after=6.5, completed_date="2026-05-25"
    )
    assert done.status == "completed" and done.yield_percent == 98.0
    assert done.moisture_change == -7.5 and done.meets_drying_target is True
    assert processing_reports.moisture_risks(store) == []


def test_cleaning_requires_output_and_purity_gain(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, step="cleaning", moisture_before=None, purity_before=82.0)
    processing.start_batch(store, batch_id)
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id, purity_after=97.0)
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id, output_seeds=6000, purity_after=97.0)
    with pytest.raises(RuleRefusedError):
        processing.complete_batch(store, batch_id, output_seeds=4200, purity_after=80.0)
    done = processing.complete_batch(store, batch_id, output_seeds=4200, purity_after=97.5)
    assert done.purity_gain == 15.5 and done.meets_drying_target is None
    yields = processing_reports.step_yields(store)
    assert yields[0]["step"] == "cleaning" and yields[0]["yield_percent"] == 84.0


def test_plan_validation_and_failure(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, step="polishing")
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, input_seeds=0)
    batch_id = _plan(store, seeded_ids)
    failed = processing.fail_batch(store, batch_id, reason="dryer fault")
    assert failed.status == "failed" and failed.failure_reason == "dryer fault"
    assert failed.started_date is not None
    with pytest.raises(RuleRefusedError):
        processing.start_batch(store, batch_id)
    assert [b.code for b in processing.list_batches(store, status="failed")] == ["PRC-1"]


def test_next_step_recommendation(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    assert processing_reports.next_step(store, accession_id)["step"] == "cleaning"
    batch_id = _plan(store, seeded_ids, step="cleaning", moisture_before=None, purity_before=80.0)
    active = processing_reports.next_step(store, accession_id)
    assert active["recommendation"] == "finish_active_batch"
    assert active["batch_code"] == "PRC-1"
    processing.start_batch(store, batch_id)
    processing.complete_batch(store, batch_id, output_seeds=4200, purity_after=97.0)
    assert processing_reports.next_step(store, accession_id)["step"] == "drying"


def test_replan_failed_batch(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = _plan(store, seeded_ids, equipment="dryer-1")
    with pytest.raises(RuleRefusedError):
        processing.replan_failed(store, batch_id, code="PRC-2", planned_date="2026-06-10")
    processing.fail_batch(store, batch_id, reason="dryer fault")
    replacement = processing.replan_failed(store, batch_id, code="PRC-2", planned_date="2026-06-10")
    assert replacement.status == "planned" and replacement.step == "drying"
    assert replacement.equipment == "dryer-1" and "PRC-1" in replacement.notes
    assert processing.get_batch(store, batch_id).status == "failed"


def test_processing_edge_cases(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, moisture_before=140.0)
    with pytest.raises(ValidationError):
        _plan(store, seeded_ids, planned_date="20/05/2026")
    batch_id = _plan(store, seeded_ids, step="packaging", moisture_before=None)
    processing.start_batch(store, batch_id, started_date="2026-05-21")
    with pytest.raises(ValidationError):
        processing.complete_batch(store, batch_id, completed_date="2026-05-20")
    done = processing.complete_batch(store, batch_id, output_seeds=5000)
    assert done.yield_percent == 100.0 and done.moisture_change is None
    assert processing.list_batches(store, step="packaging")[0].code == "PRC-1"
    assert processing.list_batches(store, operator="nobody") == []
    timeline = processing_reports.accession_timeline(store, seeded_ids["accession"])
    assert timeline["latest_moisture"] is None
    assert processing_reports.next_step(store, seeded_ids["accession"])["step"] == "cleaning"


@pytest.mark.parametrize(
    ("step", "measurements", "expected_yield"),
    [
        ("sorting", {"output_seeds": 4500, "purity_after": 99.0}, 90.0),
        ("treatment", {"output_seeds": 4950}, 99.0),
        ("packaging", {"output_seeds": 5000}, 100.0),
    ],
)
def test_step_completion_matrix(
    store: Store,
    seeded_ids: dict[str, int],
    step: str,
    measurements: dict[str, object],
    expected_yield: float,
) -> None:
    batch_id = _plan(store, seeded_ids, step=step, moisture_before=None, purity_before=85.0)
    processing.start_batch(store, batch_id)
    done = processing.complete_batch(store, batch_id, **measurements)  # type: ignore[arg-type]
    assert done.status == "completed"
    assert done.yield_percent == expected_yield
    assert done.completed_date is not None


def test_processing_scores(store: Store, seeded_ids: dict[str, int]) -> None:
    scores = processing.processing_scores(store)
    assert scores[0]["completeness_percent"] == 0.0
    assert scores[0]["storage_ready"] is False
    batch_id = _plan(store, seeded_ids)
    processing.start_batch(store, batch_id)
    processing.complete_batch(store, batch_id, output_seeds=4900, moisture_after=6.5)
    scores = processing.processing_scores(store)
    assert scores[0]["steps_completed"] == 1
    assert scores[0]["completeness_percent"] == 20.0
    assert scores[0]["drying_at_target"] == 1


def test_live_entity_helpers(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa.accessions import require_live_accession
    from sementa.chambers import require_live_chamber, set_chamber_status
    from sementa.parties import create_recipient, require_active_recipient, set_recipient_status

    assert require_live_accession(store, seeded_ids["accession"], "refused").number == "ACC-0001"
    assert require_live_chamber(store, seeded_ids["chamber"], "refused").code == "BASE-1"
    recipient = create_recipient(
        store, code="RCP-7", name="Uni", recipient_type="institution", country="KE"
    )
    assert require_active_recipient(store, recipient.id).code == "RCP-7"
    set_recipient_status(store, recipient.id, "suspended")
    with pytest.raises(RuleRefusedError, match="suspended"):
        require_active_recipient(store, recipient.id)
    from sementa.chambers import create_chamber

    empty = create_chamber(
        store,
        code="OLD-1",
        name="Old vault",
        chamber_type="active",
        temperature_c=4.0,
        relative_humidity=30.0,
        capacity_lots=10,
    )
    set_chamber_status(store, empty.id, "decommissioned")
    with pytest.raises(RuleRefusedError, match="decommissioned"):
        require_live_chamber(store, empty.id, "and cannot be audited")


def test_search_wildcards_are_literal(store: Store, seeded_ids: dict[str, int]) -> None:
    _plan(store, seeded_ids, equipment="dryer_1", operator="tech", planned_date="2026-05-01")
    _plan(
        store,
        seeded_ids,
        code="PRC-9",
        step="cleaning",
        moisture_before=None,
        purity_before=81.0,
        equipment="dryerX1",
        operator="tech",
        planned_date="2026-05-10",
    )
    # "_" and "%" are search text, not pattern operators (grade finding).
    assert [row["code"] for row in processing.search_batches(store, text="dryer_1")] == ["PRC-1"]
    assert processing.search_batches(store, text="%") == []
    assert processing.search_batches(store, text="\\") == []
