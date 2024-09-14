"""Climate scoring: tolerance index and scale direction."""

import pytest

from sementa import climate, climate_reports, climate_scoring
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store
from test_climate import (
    finish,
    make_protocol,
    plan,
    protocol_id,
    score_one,
    score_pair,
    scored_run,
)

__all__ = ["protocol_id"]


def test_scoring_lifecycle_and_tolerance_index(
    store: Store, seeded_ids: dict[str, int], protocol_id: int
) -> None:
    run_id = plan(store, protocol_id, seeded_ids["accession"], lot_id=seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="only while a run is running"):
        score_pair(store, run_id, [(80.0, 70.0)])
    climate.start_run(store, run_id, started_date="2026-05-02")
    with pytest.raises(RuleRefusedError, match="cannot move from running to running"):
        climate.start_run(store, run_id, started_date="2026-05-03")
    score_pair(store, run_id, [(80.0, 70.0)])
    with pytest.raises(ConflictError, match="already has a survival score"):
        score_pair(store, run_id, [(81.0, 70.0)])
    with pytest.raises(ValidationError, match="exceeds run RUN-1 replicate_count"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=3,
            trait="biomass",
            score_value=10.0,
            scored_date="2026-05-20",
        )
    with pytest.raises(ValidationError, match="outside protocol DRT-40 scale"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=2,
            trait="survival",
            score_value=140.0,
            scored_date="2026-05-20",
        )
    with pytest.raises(RuleRefusedError, match="predates run RUN-1 sowing"):
        score_one(store, run_id, 2, 90.0, scored_date="2026-05-01")
    with pytest.raises(RuleRefusedError, match="no score for replicate"):
        finish(store, run_id)
    score_one(store, run_id, 2, 90.0)
    with pytest.raises(RuleRefusedError, match="no control value for replicate 2"):
        finish(store, run_id)
    stray = climate.list_scores(store, run_id)[-1]
    assert stray.has_control is False
    with pytest.raises(ValidationError, match="reason"):
        climate_scoring.discard_score(store, stray.id, reason=" ")
    climate_scoring.discard_score(store, stray.id, reason="control plot label swapped")
    score_one(store, run_id, 2, 90.0, control=70.0)
    with pytest.raises(ValidationError, match="predates the last score"):
        climate_scoring.complete_run(store, run_id, finished_date="2026-05-19")
    finished = finish(store, run_id)
    assert finished.status == "scored"
    assert finished.tolerance_index == 115.0
    assert finished.mean_score == 85.0
    assert finished.mean_control == 70.0
    assert finished.tolerance_band == "tolerant"
    assert finished.is_open is False
    with pytest.raises(RuleRefusedError, match="only while a run is running"):
        climate_scoring.record_score(
            store,
            run_id,
            replicate_no=1,
            trait="biomass",
            score_value=5.0,
            scored_date="2026-05-22",
        )
    summary = climate_reports.run_summary(store, run_id)
    assert summary["stress_type"] == "drought"
    assert summary["accession_number"] == "ACC-0001"
    assert summary["lot_code"] == "LOT-1"
    assert summary["replicates_missing"] == []
    assert summary["scores_without_control"] == 0


def test_lower_is_better_scale_reads_the_same_way(store: Store, seeded_ids: dict[str, int]) -> None:
    protocol_id = make_protocol(
        store,
        "SAL-12",
        name="Salinity damage score at 12 dS/m",
        stress_type="salinity",
        intensity_value=12.0,
        intensity_min=8.0,
        intensity_max=16.0,
        intensity_unit="dS/m",
        scale_min=1.0,
        scale_max=9.0,
        scale_direction="lower_is_better",
    )
    run_id = scored_run(
        store,
        protocol_id,
        seeded_ids["accession"],
        "RUN-SAL",
        [(2.0, 5.0), (3.0, 5.0)],
        trait="leaf_damage",
    )
    run = climate.get_run(store, run_id)
    # Damage 2 and 3 against a control's 5 on a 1..9 scale: gains
    # of 3/8 and 2/8 of the range, indices 137.5 and 125.
    assert run.tolerance_index == 131.25
    assert run.tolerance_band == "tolerant"
