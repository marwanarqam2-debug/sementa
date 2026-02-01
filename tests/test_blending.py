"""Blending recipes, components, runs, draws, samples, release."""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_donor, make_lot, make_taxon, maker
from sementa import blending, lots
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_recipe = maker(
    blending.create_recipe,
    code="RCP-1",
    name="Wheat variety mixture 60/40",
    crop_name="wheat",
    blend_kind="variety_mixture",
    purpose="commercial_sowing",
    target_batch_kg=100.0,
    tolerance_percent=2.0,
    target_marker_percent=60.0,
    max_marker_deviation_percent=5.0,
    max_cv_percent=5.0,
    min_samples=3,
    min_germination_percent=80.0,
    min_purity_percent=98.0,
    max_moisture_percent=13.0,
    run_fee_cents=15000,
    sample_fee_cents=2500,
    notes="marker is the primary variety share by assay",
)

make_run = maker(
    blending.create_run,
    "recipe_id",
    code="RUN-1",
    operator="sam",
    planned_batch_kg=100.0,
    output_lot_code="LOT-BLEND-1",
    equipment="drum mixer 2",
    planned_date="2026-05-20",
    notes="bags numbered in fill sequence",
)


def make_lots(store: Store, count: int = 2, suffix: str = "") -> list[int]:
    taxon_id = make_taxon(store)
    donor_id = make_donor(store, code=f"DNR{suffix or '-1'}")
    accession_id = make_accession(store, taxon_id, donor_id, number=f"ACC{suffix or '-0001'}")
    chamber_id = make_chamber(store, code=f"BASE{suffix or '-1'}")
    return [
        make_lot(
            store,
            accession_id,
            chamber_id,
            code=f"LOT-{chr(65 + index)}{suffix}",
            quantity_seeds=100000,
        )
        for index in range(count)
    ]


def make_active_recipe(store: Store, **overrides: object) -> tuple[int, list[int]]:
    lot_ids = make_lots(store)
    recipe_id = make_recipe(store, **overrides)
    blending.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[0],
        proportion_percent=60.0,
        component_role="primary",
        unit_cost_cents_per_kg=400,
        sequence=1,
    )
    blending.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[1],
        proportion_percent=40.0,
        component_role="secondary",
        unit_cost_cents_per_kg=300,
        sequence=2,
    )
    blending.activate_recipe(store, recipe_id)
    return recipe_id, lot_ids


def make_blended_run(store: Store, **overrides: object) -> int:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id, **overrides)
    blending.start_run(store, run_id, started_date="2026-05-21")
    run = blending.get_run(store, run_id)
    for draw in blending.current_draws(store, run):
        blending.record_draw(
            store,
            draw.id,
            drawn_kg=draw.planned_kg,
            drawn_by="sam",
            drawn_date="2026-05-21",
        )
    blending.complete_run(store, run_id, output_kg=98.0, completed_date="2026-05-22")
    return run_id


def add_verified_samples(
    store: Store,
    run_id: int,
    markers: tuple[float, ...] = (59.0, 60.0, 61.0),
    sample_date: str = "2026-05-23",
    verified_date: str = "2026-05-24",
) -> list[int]:
    points = ("start", "middle", "end", "quarter", "three_quarter")
    sample_ids = []
    run = blending.get_run(store, run_id)
    for index, marker in enumerate(markers):
        sample = blending.record_sample(
            store,
            code=f"SMP-{run.blend_round}-{index + 1}",
            run_id=run_id,
            sampler="lee",
            marker_percent=marker,
            sample_point=points[index % len(points)],
            sample_kg=1.0,
            germination_percent=90.0,
            purity_percent=99.0,
            moisture_percent=12.0,
            sample_date=sample_date,
        )
        blending.verify_sample(store, sample.id, verified_by="pat", verified_date=verified_date)
        sample_ids.append(sample.id)
    return sample_ids


def make_released_run(store: Store) -> tuple[int, int]:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id)
    release = blending.record_release(
        store,
        code="REL-1",
        run_id=run_id,
        decision="release",
        decided_by="ada",
        checked_by="ben",
        rationale="draws in tolerance, samples homogeneous",
        decision_date="2026-05-25",
    )
    return run_id, release.id


def test_recipe_activation_requires_proportions_sum_100(store: Store) -> None:
    lot_ids = make_lots(store)
    recipe_id = make_recipe(store)
    blending.add_component(
        store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=60.0
    )
    blockers = blending.recipe_blockers(store, recipe_id)
    assert any("sum to 60%" in item for item in blockers)
    assert any("at least 2" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="not 100"):
        blending.activate_recipe(store, recipe_id)
    blending.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[1],
        proportion_percent=37.0,
        component_role="secondary",
    )
    with pytest.raises(RuleRefusedError, match="sum to 97"):
        blending.activate_recipe(store, recipe_id)
    component = blending.included_components(store, recipe_id)[1]
    blending.update_component(store, component.id, proportion_percent=40.0)
    assert blending.proportion_sum(store, recipe_id) == 100.0
    assert blending.activate_recipe(store, recipe_id).accepting
    with pytest.raises(RuleRefusedError, match="draft recipe"):
        blending.add_component(
            store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=1.0
        )
    with pytest.raises(ConflictError, match="already exists"):
        make_recipe(store)
    with pytest.raises(NotFoundError):
        blending.get_recipe(store, 9999)


def test_component_gates_remove_and_reinclude(store: Store) -> None:
    lot_ids = make_lots(store, count=3)
    recipe_id = make_recipe(store)
    component = blending.add_component(
        store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=60.0
    )
    with pytest.raises(RuleRefusedError, match="already a component"):
        blending.add_component(
            store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=10.0
        )
    removed = blending.remove_component(store, component.id, reason="lot identity doubted")
    assert removed.status == "removed" and removed.status_reason
    assert blending.proportion_sum(store, recipe_id) == 0.0
    reincluded = blending.add_component(
        store, recipe_id=recipe_id, seed_lot_id=lot_ids[0], proportion_percent=55.0
    )
    assert reincluded.id == component.id and reincluded.included
    assert reincluded.proportion_percent == 55.0 and reincluded.status_reason == ""
    lots.adjust_lot_quantity(store, lot_ids[2], delta=-100000, reason="all distributed")
    with pytest.raises(RuleRefusedError, match="depleted"):
        blending.add_component(
            store, recipe_id=recipe_id, seed_lot_id=lot_ids[2], proportion_percent=5.0
        )


def test_recipe_suspend_reinstate_retire(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    suspended = blending.suspend_recipe(store, recipe_id, reason="component questioned")
    assert suspended.status_reason == "component questioned"
    with pytest.raises(RuleRefusedError, match="active recipe"):
        make_run(store, recipe_id)
    assert blending.reinstate_recipe(store, recipe_id).accepting
    run_id = make_run(store, recipe_id)
    with pytest.raises(RuleRefusedError, match="open run"):
        blending.retire_recipe(store, recipe_id, reason="superseded formulation")
    blending.cancel_run(store, run_id, reason="order withdrawn")
    assert blending.retire_recipe(store, recipe_id, reason="superseded").status == "retired"


def test_run_creation_seeds_draws_and_snapshots_fee(store: Store) -> None:
    recipe_id, lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id)
    run = blending.get_run(store, run_id)
    assert run.status == "planned" and run.open
    assert run.due_date == datetime.date(2026, 6, 3)
    assert run.cost_cents == 15000
    draws = blending.current_draws(store, run)
    assert [draw.planned_kg for draw in draws] == [60.0, 40.0]
    assert [draw.seed_lot_id for draw in draws] == lot_ids
    assert all(draw.status == "planned" for draw in draws)


def test_run_creation_rechecks_usable_lots(store: Store) -> None:
    recipe_id, lot_ids = make_active_recipe(store)
    lots.adjust_lot_quantity(store, lot_ids[1], delta=-100000, reason="all distributed")
    with pytest.raises(RuleRefusedError, match="depleted"):
        make_run(store, recipe_id)


def test_draw_recording_gates_and_cost(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id)
    run = blending.get_run(store, run_id)
    draw = blending.current_draws(store, run)[0]
    with pytest.raises(RuleRefusedError, match="in-progress run"):
        blending.record_draw(store, draw.id, drawn_kg=60.0, drawn_by="sam")
    blending.start_run(store, run_id, started_date="2026-05-21")
    recorded = blending.record_draw(
        store, draw.id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-21"
    )
    assert recorded.recorded and recorded.cost_cents == 24000
    superseded = blending.supersede_draw(store, draw.id, reason="scale misread")
    assert superseded.status == "superseded"
    replacement = [
        row
        for row in blending.current_draws(store, blending.get_run(store, run_id))
        if row.component_id == draw.component_id
    ]
    assert len(replacement) == 1 and replacement[0].status == "planned"


def test_completion_gates_missing_and_out_of_tolerance(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id)
    blending.start_run(store, run_id, started_date="2026-05-21")
    run = blending.get_run(store, run_id)
    draws = blending.current_draws(store, run)
    blending.record_draw(store, draws[0].id, drawn_kg=70.0, drawn_by="sam", drawn_date="2026-05-21")
    with pytest.raises(RuleRefusedError, match="no recorded draw"):
        blending.complete_run(store, run_id, output_kg=98.0)
    blending.record_draw(store, draws[1].id, drawn_kg=30.0, drawn_by="sam", drawn_date="2026-05-21")
    blockers = blending.completion_blockers(store, run_id)
    assert any("outside the 2-point tolerance" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="tolerance"):
        blending.complete_run(store, run_id, output_kg=98.0)


def test_completion_output_cannot_exceed_drawn_plus_additive(store: Store) -> None:
    recipe_id, _lot_ids = make_active_recipe(store)
    run_id = make_run(store, recipe_id, additive_kg=5.0)
    blending.start_run(store, run_id, started_date="2026-05-21")
    for draw in blending.current_draws(store, blending.get_run(store, run_id)):
        blending.record_draw(
            store,
            draw.id,
            drawn_kg=draw.planned_kg,
            drawn_by="sam",
            drawn_date="2026-05-21",
        )
    with pytest.raises(RuleRefusedError, match="no blend gains seed"):
        blending.complete_run(store, run_id, output_kg=106.0)
    completed = blending.complete_run(store, run_id, output_kg=103.0, completed_date="2026-05-22")
    assert completed.status == "blended" and completed.output_kg == 103.0
    assert blending.run_row(store, completed)["loss_kg"] == 2.0


def test_sample_verdict_and_second_person_verification(store: Store) -> None:
    run_id = make_blended_run(store)
    sample = blending.record_sample(
        store,
        code="SMP-X",
        run_id=run_id,
        sampler="lee",
        marker_percent=80.0,
        sample_date="2026-05-23",
    )
    assert sample.verdict == "fail" and "deviates 20" in sample.failure_reasons
    assert sample.deviation_percent == 20.0
    with pytest.raises(RuleRefusedError, match="second person"):
        blending.verify_sample(store, sample.id, verified_by="lee")
    verified = blending.verify_sample(
        store, sample.id, verified_by="pat", verified_date="2026-05-24"
    )
    assert verified.status == "verified" and not verified.passed
    superseded = blending.supersede_sample(store, sample.id, reason="probe mislabelled")
    assert superseded.status == "superseded"


def test_homogeneity_stats_mean_and_cv(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(59.0, 60.0, 61.0))
    stats = blending.homogeneity_stats(store, run_id)
    assert stats["verified_samples"] == 3
    assert stats["mean_marker_percent"] == 60.0
    assert stats["std_dev_percent"] == 1.0
    assert stats["cv_percent"] == 1.67
    assert stats["failed_samples"] == 0


def test_release_variance_gate_refuses_rich_lean_alternation(store: Store) -> None:
    run_id = make_blended_run(store)
    # Every sample inside the 5-point deviation band, mean on
    # target, but CV 8.33% over the 5% ceiling.
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    stats = blending.homogeneity_stats(store, run_id)
    assert stats["mean_marker_percent"] == 60.0 and stats["failed_samples"] == 0
    assert stats["cv_percent"] == 8.33
    blockers = blending.release_blockers(store, run_id)
    assert any("coefficient of variation" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="not homogeneous"):
        blending.record_release(
            store,
            code="REL-1",
            run_id=run_id,
            decision="release",
            decided_by="ada",
            checked_by="ben",
            rationale="mean on target",
        )
    quarantine = blending.record_release(
        store,
        code="REL-1",
        run_id=run_id,
        decision="quarantine",
        decided_by="ada",
        checked_by="ben",
        rationale="variance over ceiling; reblend",
        decision_date="2026-05-25",
    )
    assert quarantine.decision == "quarantine"
    assert blending.get_run(store, run_id).status == "quarantined"


def test_release_requires_samples_and_second_person(store: Store) -> None:
    run_id = make_blended_run(store)
    with pytest.raises(RuleRefusedError, match="requires 3"):
        blending.record_release(
            store,
            code="REL-1",
            run_id=run_id,
            decision="release",
            decided_by="ada",
            checked_by="ben",
            rationale="looks fine",
        )
    add_verified_samples(store, run_id)
    with pytest.raises(RuleRefusedError, match="second person"):
        blending.record_release(
            store,
            code="REL-1",
            run_id=run_id,
            decision="release",
            decided_by="ada",
            checked_by="ada",
            rationale="evidence homogeneous",
        )
    with pytest.raises(RuleRefusedError, match="operator does not check"):
        blending.record_release(
            store,
            code="REL-1",
            run_id=run_id,
            decision="release",
            decided_by="ada",
            checked_by="sam",
            rationale="evidence homogeneous",
        )
    release = blending.record_release(
        store,
        code="REL-1",
        run_id=run_id,
        decision="release",
        decided_by="ada",
        checked_by="ben",
        rationale="evidence homogeneous",
        decision_date="2026-05-25",
    )
    assert release.standing
    assert release.expiry_date == datetime.date(2026, 11, 21)
    assert blending.get_run(store, run_id).status == "released"


def test_release_supersede_returns_run_to_blended(store: Store) -> None:
    run_id, release_id = make_released_run(store)
    superseded = blending.supersede_release(store, release_id, reason="sample chain questioned")
    assert superseded.status == "superseded"
    assert blending.get_run(store, run_id).status == "blended"
    assert blending.standing_release(store, run_id) is None
    again = blending.record_release(
        store,
        code="REL-2",
        run_id=run_id,
        decision="reject",
        decided_by="ada",
        checked_by="ben",
        rationale="chain cannot be re-established",
        decision_date="2026-05-26",
    )
    assert again.decision == "reject" and again.expiry_date is None
    assert blending.get_run(store, run_id).status == "rejected"


def test_quarantine_resume_new_round_earns_new_evidence(store: Store) -> None:
    run_id = make_blended_run(store)
    add_verified_samples(store, run_id, markers=(55.0, 60.0, 65.0))
    blending.quarantine_run(store, run_id, reason="variance over ceiling")
    resumed = blending.resume_run(
        store, run_id, reason="reblend with longer drum time", started_date="2026-05-27"
    )
    assert resumed.blend_round == 2 and resumed.status == "in_progress"
    assert resumed.output_kg == 0.0 and resumed.completed_date is None
    draws = blending.current_draws(store, resumed)
    assert len(draws) == 2 and all(draw.blend_round == 2 for draw in draws)
    for draw in draws:
        blending.record_draw(
            store,
            draw.id,
            drawn_kg=draw.planned_kg,
            drawn_by="sam",
            drawn_date="2026-05-27",
        )
    blending.complete_run(store, run_id, output_kg=97.0, completed_date="2026-05-28")
    # Round 1 samples are history; round 2 owes its own.
    blockers = blending.release_blockers(store, run_id)
    assert any("0 verified homogeneity" in item for item in blockers)
    add_verified_samples(store, run_id, sample_date="2026-05-29", verified_date="2026-05-30")
    assert blending.release_blockers(store, run_id) == []


def test_validation_refusals(store: Store) -> None:
    with pytest.raises(ValidationError):
        make_recipe(store, code="RCP-9", blend_kind="soup")
    recipe_id, _lot_ids = make_active_recipe(store)
    with pytest.raises(ValidationError):
        make_run(store, recipe_id, code="RUN-9", planned_batch_kg=0.0)
    assert datetime.date(2026, 6, 1) == TODAY
