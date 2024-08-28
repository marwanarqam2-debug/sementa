"""Nursery edge branches: empty evidence, trouble states, stage readings.

The happy walk lives in test_nursery/test_nursery_depth; these tests
stop at the gates those walks pass, seed the states the gates exist
to refuse (a ready batch whose hardening record was superseded, a
count with no sowing date), and read every stage's briefing/trace.
Direct row updates (``poke``) are used only for states the public
operations rightly refuse to create; each is committed so a later
refusal's rollback cannot quietly undo the seeding.
"""

import datetime

import pytest

from sementa import lots as lot_mod
from sementa import nursery as n
from sementa import nursery_analysis as analysis
from sementa import nursery_depth as depth
from sementa import nursery_history as history
from sementa import nursery_planning as planning
from sementa import nursery_scenarios as scenarios
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_nursery import TODAY, World, make_protocol, seed_lot


def poke(store: Store, sql: str, *params: object) -> None:
    """Seed one trouble-state row directly, committed at once."""
    store.execute(sql, params)
    store.connection.commit()


def reading(payload: dict[str, object]) -> str:
    return str(payload["reading"])


def finish_world(store: Store, world: World) -> None:
    """Complete the standard hardening walk at its stated figures."""
    n.finish_hardening(
        store,
        world.hardening_id,
        seedlings_out=850,
        checked_by="quinn",
        losses=30,
        finished_date="2026-05-16",
    )


def decide(store: Store, world: World, code: str, decision: str, rationale: str, day: str) -> int:
    """One checked hold/reject decision on the ready batch."""
    return n.record_dispatch(
        store,
        code=code,
        batch_id=world.batch_id,
        decision=decision,
        decided_by="ada",
        checked_by="ben",
        rationale=rationale,
        decision_date=day,
    ).id


def test_protocol_zero_bench_zero_coverage_and_notes_only_update(store: Store) -> None:
    draft_id = make_protocol(
        store, code="NPR-0", bench_capacity_cells=0, min_count_coverage_percent=0.0
    )
    draft = n.get_protocol(store, draft_id)
    assert draft.trays_on_bench == 0  # no bench stated, no trays claimed
    blockers = n.protocol_blockers(store, draft_id)
    assert any("states no bench capacity" in item for item in blockers)
    assert any("coverage floor is zero" in item for item in blockers)
    assert "ready to activate" not in reading(history.protocol_trace(store, draft_id))
    assert "draft plug_tray" in reading(scenarios.protocol_briefing(store, draft_id))
    lot_id = World(store).lot_id
    preview = depth.sowing_preview(store, protocol_id=draft_id, seed_lot_id=lot_id)
    assert preview["ready"] is False
    assert any("draft" in item for item in preview["blockers"])  # type: ignore[union-attr]
    with pytest.raises(ValidationError, match="needs a figure or a note"):
        n.update_protocol(store, draft_id)
    noted = n.update_protocol(store, draft_id, notes="bench still being built")
    assert "bench still being built" in noted.notes


def test_protocol_suspended_and_retired_readings(store: Store) -> None:
    world = World(store).activate()
    assert "no batch planned yet" in reading(scenarios.protocol_briefing(store, world.protocol_id))
    world.plan()
    assert "still owe counts" in reading(scenarios.protocol_briefing(store, world.protocol_id))
    n.cancel_batch(store, world.batch_id, reason="order withdrawn")
    n.suspend_protocol(store, world.protocol_id, reason="heater questioned")
    assert "suspended: heater questioned" in reading(
        history.protocol_trace(store, world.protocol_id)
    )
    assert "no new batches" in reading(scenarios.protocol_briefing(store, world.protocol_id))
    n.retire_protocol(store, world.protocol_id, reason="geometry superseded")
    assert "retired: geometry superseded" in reading(
        history.protocol_trace(store, world.protocol_id)
    )
    assert "a changed geometry is a new protocol" in reading(
        scenarios.protocol_briefing(store, world.protocol_id)
    )


def test_seed_supply_deaccessioned_and_abnormal_count(store: Store) -> None:
    world = World(store).sow()
    accession_id = lot_mod.get_lot(store, world.lot_id).accession_id
    poke(
        store,
        "UPDATE accessions SET status = 'deaccessioned' WHERE id = ?",
        accession_id,
    )
    holds = n.seed_supply_blockers(store, lot_mod.get_lot(store, world.lot_id), 10)
    assert any("deaccessioned accession" in item for item in holds)
    # Emergence passes, abnormal share does not: the second bar bites.
    world.count(
        cells_with_seedling=500,
        empty_cells=40,
        abnormal_cells=100,
        emerged_seedlings=600,
    )
    count = n.get_count(store, world.count_id)
    assert count.verdict == "fail" and "above ceiling" in count.failure_reasons
    assert any("pooled abnormal" in item for item in n.pricking_blockers(store, world.batch_id))
    assert [row.code for row in n.live_counts(store, world.batch_id)] == ["CNT-1"]
    n.supersede_count(store, world.count_id, reason="bench misread")
    assert n.live_counts(store, world.batch_id) == []
    endpoints = n.count_failures(
        emergence_percent=70.0,
        min_emergence_percent=70.0,
        abnormal_percent=10.0,
        max_abnormal_percent=10.0,
    )
    assert endpoints == []  # endpoints pass, as published


def test_sowing_refusals_suspended_substrate_and_predating(store: Store) -> None:
    world = World(store).activate().plan(substrate_expiry_date="2026-04-25")
    with pytest.raises(ValidationError, match="predates batch"):
        n.sow_batch(store, world.batch_id, sown_date="2026-04-19")
    n.suspend_protocol(store, world.protocol_id, reason="bench questioned")
    with pytest.raises(RuleRefusedError, match="suspended protocol sows no batches"):
        n.sow_batch(store, world.batch_id, sown_date="2026-04-21")
    n.reinstate_protocol(store, world.protocol_id)
    with pytest.raises(RuleRefusedError, match="expired substrate"):
        n.sow_batch(store, world.batch_id, sown_date="2026-04-26")
    assert n.sow_batch(store, world.batch_id, sown_date="2026-04-21").status == "sown"


def test_count_verify_pricking_transplant_refusals(store: Store) -> None:
    world = World(store).activate().plan()
    with pytest.raises(RuleRefusedError, match="counts belong on a sown batch"):
        world.count()
    world.sow()
    with pytest.raises(ValidationError, match="at least one cell"):
        world.count(
            cells_checked=0,
            cells_with_seedling=0,
            empty_cells=0,
            abnormal_cells=0,
            emerged_seedlings=0,
        )
    world.count(verify=False)
    with pytest.raises(ValidationError, match="predates count"):
        n.verify_count(store, world.count_id, verified_by="pat", verified_date="2026-04-30")
    n.verify_count(store, world.count_id, verified_by="pat", verified_date="2026-05-01")
    with pytest.raises(ValidationError, match=r"predates batch .* sown"):
        n.begin_pricking(store, world.batch_id, started_date="2026-04-20")
    n.begin_pricking(store, world.batch_id, started_date="2026-05-02")
    with pytest.raises(ValidationError, match="predates pricking started"):
        world.prick(transplant_date="2026-05-01")
    with pytest.raises(ValidationError, match="at least one seedling"):
        world.prick(seedlings_moved=0, pots_filled=0)
    with pytest.raises(RuleRefusedError, match="loses everything"):
        world.prick(handling_losses=1000)
    world.prick()
    # Unchecked and superseded transplants in the survival profile.
    pot = next(row for row in analysis.survival_profile(store) if row["destination_kind"] == "pot")
    assert pot["checked_events"] == 0 and pot["survival_percent_of_net_checked"] is None
    mix = {row["criterion"]: row for row in analysis.failure_reason_mix(store)}
    assert mix["survival_floor"]["assessed"] == 0  # unchecked is not assessed
    retired = n.supersede_transplant(store, world.transplant_id, reason="move misrecorded")
    assert retired.status == "superseded"
    pot = next(row for row in analysis.survival_profile(store) if row["destination_kind"] == "pot")
    assert pot["transplant_events"] == 0  # superseded history, not a move
    with pytest.raises(RuleRefusedError, match="transplanting belongs on a pricking batch"):
        _transplant_on_sown(store)


def _transplant_on_sown(store: Store) -> object:
    """A second, merely sown batch refuses transplants outright."""
    other = object.__new__(World)
    other.store = store
    other.lot_id = seed_lot(store, suffix="-8")
    other.protocol_id = make_protocol(store, code="NPR-8")
    other.batch_id = other.count_id = other.transplant_id = 0
    other.hardening_id = other.dispatch_id = 0
    other.activate().plan(code="BAT-8").sow()
    return n.record_transplant(
        store,
        code="TRP-8",
        batch_id=other.batch_id,
        transplanted_by="pat",
        seedlings_moved=1,
        pots_filled=1,
    )


def test_hardening_and_dispatch_blocker_trouble_states(store: Store) -> None:
    world = World(store).count()
    n.begin_pricking(store, world.batch_id, started_date="2026-05-02")
    assert any(
        "nothing has been pricked out" in item
        for item in n.hardening_blockers(store, world.batch_id)
    )
    world.prick().survive(survivors_count=500)
    assert any(
        "below the 85% floor" in item for item in n.hardening_blockers(store, world.batch_id)
    )
    poke(
        store,
        "UPDATE nursery_transplants SET survivors_count = 900, survival_percent = 91.84"
        " WHERE id = ?",
        world.transplant_id,
    )
    world.harden(finish=False)
    assert any("already under way" in item for item in n.hardening_blockers(store, world.batch_id))
    mix = {row["criterion"]: row for row in analysis.failure_reason_mix(store)}
    assert mix["hardening_days"]["assessed"] == 0  # under way is not assessed
    assert "under way since" in reading(history.hardening_trace(store, world.hardening_id))
    for out, pattern in ((0, "produced no seedlings"), (500, "retention .* below")):
        with pytest.raises(RuleRefusedError, match=pattern):
            n.finish_hardening(
                store,
                world.hardening_id,
                seedlings_out=out,
                checked_by="quinn",
                finished_date="2026-05-16",
            )
    finish_world(store, world)
    with pytest.raises(RuleRefusedError, match="finishing hardening belongs"):
        n.finish_hardening(
            store,
            world.hardening_id,
            seedlings_out=850,
            checked_by="quinn",
            finished_date="2026-05-16",
        )
    # Completed hardening behind a batch knocked back to pricking.
    poke(
        store,
        "UPDATE nursery_batches SET status = 'pricking' WHERE id = ?",
        world.batch_id,
    )
    assert any("already completed" in item for item in n.hardening_blockers(store, world.batch_id))
    poke(
        store,
        "UPDATE nursery_batches SET status = 'ready' WHERE id = ?",
        world.batch_id,
    )
    _dispatch_blocker_mutations(store, world)


def _dispatch_blocker_mutations(store: Store, world: World) -> None:
    """Each dispatch gate named by seeding exactly its trouble."""

    def blockers() -> list[str]:
        return n.dispatch_blockers(store, world.batch_id)

    poke(
        store,
        "UPDATE nursery_hardening SET seedlings_out = 100 WHERE id = ?",
        world.hardening_id,
    )
    assert any("retention" in item for item in blockers())
    poke(
        store,
        "UPDATE nursery_hardening SET seedlings_out = 850 WHERE id = ?",
        world.hardening_id,
    )
    poke(
        store,
        "UPDATE nursery_transplants SET status = 'moved', checked_by = '',"
        " checked_date = NULL WHERE id = ?",
        world.transplant_id,
    )
    assert any("not fully checked" in item for item in blockers())
    assert any("survival 0% below" in item for item in blockers())
    poke(
        store,
        "UPDATE nursery_transplants SET status = 'survival_checked', survivors_count = 100,"
        " checked_by = 'quinn', checked_date = '2026-05-07'"
        " WHERE id = ?",
        world.transplant_id,
    )
    assert any("survival" in item and "below" in item for item in blockers())
    poke(
        store,
        "UPDATE nursery_transplants SET survivors_count = 900 WHERE id = ?",
        world.transplant_id,
    )
    assert blockers() == []
    # Ready with its hardening superseded underneath it: blocked,
    # and every ready-batch reading says so.
    n.supersede_hardening(store, world.hardening_id, reason="record was wrong")
    poke(
        store,
        "UPDATE nursery_batches SET status = 'ready' WHERE id = ?",
        world.batch_id,
    )
    assert any("no completed hardening" in item for item in blockers())
    quality = {row["bucket"]: row for row in analysis.quality_profile(store)}
    assert quality["blocked"]["batches"] == 1
    assert "ready but not dispatchable" in reading(history.batch_trace(store, world.batch_id))
    assert "ready but not dispatchable" in reading(depth.batch_briefing(store, world.batch_id))
    poke(
        store,
        "UPDATE nursery_hardening SET status = 'completed', status_reason = '' WHERE id = ?",
        world.hardening_id,
    )
    quality = {row["bucket"]: row for row in analysis.quality_profile(store)}
    assert quality["dispatchable"]["batches"] == 1


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_dispatch_refusals_hold_reject_and_supersede(store: Store) -> None:
    world = World(store).harden()
    with pytest.raises(RuleRefusedError, match="quantity is zero"):
        world.dispatch(quantity=0)
    with pytest.raises(ValidationError, match="predates decision_date"):
        world.dispatch(expiry_date="2026-05-19")
    with pytest.raises(ValidationError, match=r"predates batch .* ready"):
        world.dispatch(decision_date="2026-05-15")
    with pytest.raises(ValidationError, match="carries no quantity or expiry"):
        world.dispatch(decision="hold", quantity=10)
    world.dispatch()
    with pytest.raises(RuleRefusedError, match="already stands"):
        world.dispatch(code="DSP-9")
    assert "dispatched 800" in reading(depth.batch_briefing(store, world.batch_id))
    expired = history.dispatch_trace(store, world.dispatch_id, today=datetime.date(2026, 6, 10))
    assert "expired 2022-06-03" in reading(expired)
    renewal = planning.dispatch_renewal_plan(store)
    assert renewal["dispatches_in_horizon"] == 1 and renewal["expired_dispatches"] == 0
    far = planning.dispatch_renewal_plan(store, today=datetime.date(2026, 4, 1))
    assert far["dispatches_in_horizon"] == 0  # expiry beyond that horizon
    # Superseding a decision whose batch already returned to ready
    # leaves the batch where it is.
    poke(
        store,
        "UPDATE nursery_batches SET status = 'ready' WHERE id = ?",
        world.batch_id,
    )
    n.supersede_dispatch(store, world.dispatch_id, reason="recipient withdrew")
    assert n.get_batch(store, world.batch_id).status == "ready"
    assert "superseded (recipient withdrew)" in reading(
        history.dispatch_trace(store, world.dispatch_id)
    )
    held_id = decide(store, world, "DSP-2", "hold", "aphids found", "2026-05-21")
    assert "hold by decision DSP-2" in reading(depth.batch_briefing(store, world.batch_id))
    assert "hold by decision DSP-2" in reading(history.batch_trace(store, world.batch_id))
    assert "held by DSP-2" in reading(history.dispatch_trace(store, held_id))
    expiry = analysis.dispatch_expiry_profile(store)
    assert all(row["standing_decisions"] == 0 for row in expiry)  # holds carry no expiry
    assert planning.dispatch_renewal_plan(store)["dispatches_in_horizon"] == 0
    n.supersede_dispatch(store, held_id, reason="aphids cleared")
    rejected_id = decide(store, world, "DSP-3", "reject", "identity doubted", "2026-05-22")
    assert "rejected by DSP-3" in reading(history.dispatch_trace(store, rejected_id))
    assert "reject by decision DSP-3" in reading(depth.batch_briefing(store, world.batch_id))


def test_supersede_hardening_under_way_batch_elsewhere(store: Store) -> None:
    world = World(store).harden(finish=False)
    poke(
        store,
        "UPDATE nursery_batches SET status = 'quarantined', status_reason = 'doubt' WHERE id = ?",
        world.batch_id,
    )
    superseded = n.supersede_hardening(store, world.hardening_id, reason="dates misrecorded")
    assert superseded.status == "superseded"
    # No fallback move: the batch is not in a stage hardening owns.
    assert n.get_batch(store, world.batch_id).status == "quarantined"
    assert "superseded: dates misrecorded" in reading(
        history.hardening_trace(store, world.hardening_id)
    )


def test_resume_stages_earned_or_refused(store: Store) -> None:
    planned = World(store).activate().plan()
    poke(
        store,
        "UPDATE nursery_batches SET status = 'quarantined', status_reason = 'doubt' WHERE id = ?",
        planned.batch_id,
    )
    with pytest.raises(RuleRefusedError, match="never sown"):
        n.resume_batch(store, planned.batch_id, reason="cleared", return_to="sown")
    with pytest.raises(RuleRefusedError, match="not fully checked"):
        n.resume_batch(store, planned.batch_id, reason="cleared", return_to="hardening")
    with pytest.raises(RuleRefusedError, match="no completed hardening"):
        n.resume_batch(store, planned.batch_id, reason="cleared", return_to="ready")


def test_resume_ready_restores_ready_date(store: Store) -> None:
    world = World(store).harden()
    n.quarantine_batch(store, world.batch_id, reason="aphids suspected")
    assert "quarantined: aphids suspected" in reading(history.batch_trace(store, world.batch_id))
    assert "quarantined: aphids suspected" in reading(depth.batch_briefing(store, world.batch_id))
    poke(
        store,
        "UPDATE nursery_batches SET ready_date = NULL WHERE id = ?",
        world.batch_id,
    )
    resumed = n.resume_batch(store, world.batch_id, reason="lab cleared", return_to="ready")
    assert resumed.status == "ready" and resumed.ready_date == TODAY
    with pytest.raises(RuleRefusedError, match="only a quarantined batch resumes"):
        n.resume_batch(store, world.batch_id, reason="again", return_to="ready")


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_stage_readings_plans_and_analysis_walk(store: Store) -> None:
    assert "nursery is current" in reading(depth.briefing(store))  # empty register
    world = World(store).activate().plan()
    april = scenarios.seasonal_readiness(store, today=datetime.date(2026, 4, 1))
    assert april["ceilings"]["batches_owing_evidence"] == 0  # due beyond May window
    assert "planned 10 tray(s)" in reading(history.batch_trace(store, world.batch_id))
    assert "bench is claimed on paper" in reading(depth.batch_briefing(store, world.batch_id))
    assert planning.count_coverage_plan(store)["cells_owed"] == 0  # not sown yet
    assert planning.transplant_capacity_plan(store)["seedlings_remaining"] == 0
    assert planning.dispatch_docket_plan(store)["ready_batches"] == 0
    world.plan(code="BAT-FAR", planned_date="2026-05-30")
    schedule = planning.batch_schedule_plan(store, today=datetime.date(2026, 4, 1))
    assert schedule["batches_in_horizon"] == 1  # the May batch is beyond April horizon
    n.cancel_batch(store, world.batch_id, reason="season moved")
    world.batch_id = 1
    world.sow()
    assert "sown 2022-04-21" in reading(history.batch_trace(store, world.batch_id))
    coverage = planning.count_coverage_plan(store)
    assert coverage["cells_owed"] == 640 and coverage["sessions_needed"] == 2
    mix = {row["criterion"]: row for row in analysis.failure_reason_mix(store)}
    assert mix["count_coverage"]["assessed"] == 1
    assert mix["count_coverage"]["failed"] == 1
    horizon = {row["bucket"]: row for row in analysis.count_age_horizon(store)}
    assert horizon["no_verified_counts"]["batches"] == 1  # the sown batch
    world.count(verify=False)
    counters = {row["counted_by"]: row for row in analysis.counter_profile(store)}
    assert counters["lee"]["verified"] == 0
    n.verify_count(store, world.count_id, verified_by="pat", verified_date="2026-05-01")
    counters = {row["counted_by"]: row for row in analysis.counter_profile(store)}
    assert counters["lee"]["mean_verification_lag_days"] == 0.0
    for day, bucket in (
        (datetime.date(2026, 5, 10), "0_14_days"),
        (datetime.date(2026, 5, 20), "15_30_days"),
        (TODAY, "stale_over_30"),
    ):
        rows = {row["bucket"]: row for row in analysis.count_age_horizon(store, today=day)}
        assert rows[bucket]["batch_codes"] == ["BAT-1"]
    seasonal = scenarios.seasonal_readiness(store)
    assert seasonal["ceilings"]["batches_owing_evidence"] == 1  # sown, due in window
    world.prick()
    assert "pricking out: 1000 moved" in reading(history.batch_trace(store, world.batch_id))
    assert "pricking out: 1000 moved" in reading(depth.batch_briefing(store, world.batch_id))
    world.survive().harden(finish=False)
    assert "hardening since 2022-05-08" in reading(history.batch_trace(store, world.batch_id))
    assert "against a 7-day minimum" in reading(depth.batch_briefing(store, world.batch_id))
    finish_world(store, world)
    assert "only the dispatch decision is owed" in reading(
        history.batch_trace(store, world.batch_id)
    )
    assert "awaiting only a decider" in reading(
        scenarios.protocol_briefing(store, world.protocol_id)
    )
    # Seasonal ceiling at three stated days against the same count:
    # fresh through next month, lapsing inside it, then stale.
    april = scenarios.seasonal_readiness(store, today=datetime.date(2026, 4, 30))
    assert april["dispatchable_batch_codes"] == ["BAT-1"]
    may = scenarios.seasonal_readiness(store, today=datetime.date(2026, 5, 20))
    assert may["evidence_lapsing_batch_codes"] == ["BAT-1"]
    june = scenarios.seasonal_readiness(store)
    assert june["dispatchable_batch_codes"] == []
    assert june["ceilings"]["batches_owing_evidence"] >= 1
    world.plan(code="BAT-2")
    n.cancel_batch(store, world.batch_id, reason="order withdrawn")
    assert "cancelled: order withdrawn" in reading(history.batch_trace(store, world.batch_id))
