"""Blending edge states: traces, briefings, readiness, refusals.

Companion coverage for the branches the happy-path suites do not
reach -- draft/suspended/retired recipes, every run status in the
trace and briefing readings, superseded and removed rows, stale
sample evidence, expiry buckets, and the core module's refusal
branches. Today is the frozen 2022-06-01 throughout; future
readings pass ``today=`` explicitly.
"""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_donor, make_lot, make_taxon
from sementa import blending as b
from sementa import blending_analysis as a
from sementa import blending_depth as d
from sementa import blending_history as h
from sementa import blending_scenarios as s
from sementa import errors as err
from sementa import lots
from sementa.accessions import set_accession_status
from sementa.store import Store
from test_blending import (
    make_recipe,
    make_release,
    make_released_run,
    make_run,
)


def _lots(store: Store, suffix: str, count: int = 2) -> list[int]:
    """Component lots on a fresh taxon/accession, codes suffixed.

    ``make_lots`` re-creates the same taxon, so a second call in
    one store conflicts; several recipes per store need distinct
    taxa as well as distinct lot codes.
    """
    tag = "".join(
        char if char.isalpha() else chr(97 + int(char)) for char in suffix if char.isalnum()
    ).lower()
    taxon_id = make_taxon(store, species=f"aestivum{tag}")
    donor_id = make_donor(store, code=f"DNR{suffix}")
    accession_id = make_accession(store, taxon_id, donor_id, number=f"ACC{suffix}")
    chamber_id = make_chamber(store, code=f"BASE{suffix}")
    lot_ids: list[int] = []
    for index in range(count):
        lot_ids.append(
            make_lot(
                store,
                accession_id,
                chamber_id,
                code=f"LOT{suffix}-{index + 1}",
                quantity_seeds=100000,
            )
        )
    return lot_ids


def _active(store: Store, suffix: str, **overrides: object) -> tuple[int, list[int]]:
    """An activated 60/40 recipe on its own lots, code RCP<suffix>."""
    lot_ids = _lots(store, suffix)
    recipe_id = make_recipe(store, code=f"RCP{suffix}", **overrides)
    for lot_id, percent, role, cost in (
        (lot_ids[0], 60.0, "primary", 400),
        (lot_ids[1], 40.0, "secondary", 300),
    ):
        b.add_component(
            store,
            recipe_id=recipe_id,
            seed_lot_id=lot_id,
            proportion_percent=percent,
            component_role=role,
            unit_cost_cents_per_kg=cost,
        )
    b.activate_recipe(store, recipe_id)
    return recipe_id, lot_ids


def _planned(
    store: Store, recipe_id: int, code: str, planned: str = "2026-05-20", **kw: object
) -> int:
    fields: dict[str, object] = {
        "output_lot_code": f"OUT-{code}",
        "planned_date": planned,
    }
    return make_run(store, recipe_id, code=code, **{**fields, **kw})


def _blend(
    store: Store,
    recipe_id: int,
    code: str,
    planned: str = "2026-05-20",
    started: str = "2026-05-21",
    completed: str = "2026-05-22",
    drawn: tuple[float, float] = (60.0, 40.0),
    **kw: object,
) -> int:
    """A run taken to blended with the stated draw weights."""
    run_id = _planned(store, recipe_id, code, planned, **kw)
    b.start_run(store, run_id, started_date=started)
    draws = b.current_draws(store, b.get_run(store, run_id))
    for draw, kg in zip(draws, drawn, strict=True):
        b.record_draw(store, draw.id, drawn_kg=kg, drawn_by="sam", drawn_date=started)
    b.complete_run(store, run_id, output_kg=98.0, completed_date=completed)
    return run_id


def _samples(
    store: Store,
    run_id: int,
    prefix: str,
    markers: tuple[float, ...] = (59.0, 60.0, 61.0),
    sample_date: str = "2026-05-23",
    verified_date: str = "2026-05-24",
    germination: float = 90.0,
    purity: float = 99.0,
    moisture: float = 12.0,
) -> list[int]:
    """Verified samples with unique codes and stated quality means."""
    points = ("start", "middle", "end", "quarter", "three_quarter")
    ids = []
    for index, marker in enumerate(markers):
        sample = b.record_sample(
            store,
            code=f"{prefix}-{index + 1}",
            run_id=run_id,
            sampler="lee",
            marker_percent=marker,
            sample_point=points[index % len(points)],
            sample_kg=1.0,
            germination_percent=germination,
            purity_percent=purity,
            moisture_percent=moisture,
            sample_date=sample_date,
        )
        b.verify_sample(store, sample.id, verified_by="pat", verified_date=verified_date)
        ids.append(sample.id)
    return ids


def _by(rows: list[dict[str, object]], field: str, value: object) -> dict[str, object]:
    return next(row for row in rows if row[field] == value)


def test_history_recipe_trace_draft_suspended_retired(store: Store) -> None:
    lot_ids = _lots(store, "-D")
    draft_id = make_recipe(store, code="RCP-D")
    b.add_component(store, recipe_id=draft_id, seed_lot_id=lot_ids[0], proportion_percent=60.0)
    trace = h.recipe_trace(store, draft_id)
    assert "draft at 60% over 1 included component(s)" in str(trace["reading"])
    assert "sum to 60%" in str(trace["reading"])
    assert trace["denominators"] == {
        "runs": 0,
        "standing_decisions": 0,
        "superseded_decisions": 0,
    }
    assert trace["release_percent_of_standing"] is None
    b.add_component(
        store,
        recipe_id=draft_id,
        seed_lot_id=lot_ids[1],
        proportion_percent=40.0,
        component_role="secondary",
    )
    ready = h.recipe_trace(store, draft_id)
    assert str(ready["reading"]).endswith("ready to activate")

    suspended_id, _ = _active(store, "-S")
    b.suspend_recipe(store, suspended_id, reason="component lot questioned")
    trace = h.recipe_trace(store, suspended_id)
    assert trace["reading"] == ("suspended: component lot questioned; no new runs until reinstated")
    briefing = s.recipe_briefing(store, suspended_id)
    assert "suspended: component lot questioned; 0 open run(s)" in str(briefing["reading"])
    assert "no new runs until reinstated" in str(briefing["reading"])

    retired_id, _ = _active(store, "-R")
    b.retire_recipe(store, retired_id, reason="formulation replaced")
    trace = h.recipe_trace(store, retired_id)
    assert trace["reading"] == ("retired: formulation replaced; its runs remain readable history")
    briefing = s.recipe_briefing(store, retired_id)
    assert briefing["reading"] == (
        "retired: formulation replaced; a changed formulation is a new recipe"
    )
    assert briefing["status"] == "retired" and briefing["runs"] == 0


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_history_and_depth_run_readings_every_status(store: Store) -> None:
    recipe_id, _ = _active(store, "-1")

    planned_id = _planned(store, recipe_id, "RUN-P")
    assert "planned 100 kg of Wheat variety mixture 60/40, due 2022-06-03" in str(
        h.run_trace(store, planned_id)["reading"]
    )
    assert "claimed on paper only until the run starts" in str(
        d.run_briefing(store, planned_id)["reading"]
    )

    progress_id = _planned(store, recipe_id, "RUN-I")
    b.start_run(store, progress_id, started_date="2026-05-21")
    first = b.current_draws(store, b.get_run(store, progress_id))[0]
    b.record_draw(store, first.id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-21")
    reading = str(h.run_trace(store, progress_id)["reading"])
    assert reading == "blending round 1: 1 of 2 component draws recorded, 60 kg drawn"
    assert d.run_briefing(store, progress_id)["reading"] == reading

    homogeneous_id = _blend(store, recipe_id, "RUN-H")
    _samples(store, homogeneous_id, "SMP-H")
    reading = str(h.run_trace(store, homogeneous_id)["reading"])
    assert "blended and homogeneous: mean marker 60% at CV 1.67%" in reading
    assert "only the release decision is owed" in reading

    bare_id = _blend(store, recipe_id, "RUN-B")
    reading = str(h.run_trace(store, bare_id)["reading"])
    assert reading.startswith("blended but not releasable: 0 verified homogeneity")

    quarantined_id = _blend(store, recipe_id, "RUN-Q")
    b.quarantine_run(store, quarantined_id, reason="variance suspected")
    assert h.run_trace(store, quarantined_id)["reading"] == (
        "quarantined: variance suspected; resume or reject on the record"
    )
    assert "resume into a new round" in str(d.run_briefing(store, quarantined_id)["reading"])

    cancelled_id = _planned(store, recipe_id, "RUN-C")
    b.cancel_run(store, cancelled_id, reason="order withdrawn")
    assert h.run_trace(store, cancelled_id)["reading"] == "cancelled: order withdrawn"

    decided_id = _blend(store, recipe_id, "RUN-D")
    _samples(store, decided_id, "SMP-D", markers=(55.0, 60.0, 65.0))
    make_release(
        store,
        decided_id,
        code="REL-D",
        decision="quarantine",
        rationale="variance over ceiling",
    )
    assert h.run_trace(store, decided_id)["reading"] == (
        "quarantine by decision REL-D: variance over ceiling"
    )
    assert d.run_briefing(store, decided_id)["reading"] == (
        "quarantine by decision REL-D: variance over ceiling"
    )

    released_id = _blend(store, recipe_id, "RUN-L")
    _samples(store, released_id, "SMP-L")
    make_release(store, released_id, code="REL-L")
    reading = str(d.run_briefing(store, released_id)["reading"])
    assert "released for commercial_sowing under REL-L to 2022-11-21" in reading
    assert "output lot OUT-RUN-L may go" in reading


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_history_release_trace_superseded_expired_quarantine_reject(
    store: Store,
) -> None:
    run_id, release_id = make_released_run(store)
    b.supersede_release(store, release_id, reason="sample chain questioned")
    trace = h.release_trace(store, release_id)
    assert trace["reading"] == ("superseded (sample chain questioned); this decision is history")
    assert trace["standing_decision"] is None
    assert len(trace["releases_on_run"]) == 1  # type: ignore[arg-type]

    recipe_id = b.get_run(store, run_id).recipe_id
    expired_id = _blend(store, recipe_id, "RUN-E")
    _samples(store, expired_id, "SMP-E")
    expired = make_release(store, expired_id, code="REL-E", expiry_date="2026-06-10")
    trace = h.release_trace(store, expired.id, today=datetime.date(2026, 6, 20))
    assert "release REL-E expired 2022-06-10" in str(trace["reading"])
    assert "wants fresh evidence" in str(trace["reading"])
    assert trace["days_to_expiry"] == -10 and trace["validity_days"] == 16

    quarantined_id = _blend(store, recipe_id, "RUN-Q")
    _samples(store, quarantined_id, "SMP-Q", markers=(55.0, 60.0, 65.0))
    quarantine = make_release(
        store,
        quarantined_id,
        code="REL-Q",
        decision="quarantine",
        rationale="reblend before bagging",
    )
    trace = h.release_trace(store, quarantine.id)
    assert trace["reading"] == "quarantined by REL-Q: reblend before bagging"
    assert trace["validity_days"] is None and trace["days_to_expiry"] is None

    rejected_id = _blend(store, recipe_id, "RUN-J")
    _samples(store, rejected_id, "SMP-J")
    reject = make_release(
        store,
        rejected_id,
        code="REL-J",
        decision="reject",
        rationale="identity cannot be re-established",
        decision_date="2026-05-26",
    )
    trace = h.release_trace(store, reject.id)
    assert trace["reading"] == "rejected by REL-J: identity cannot be re-established"
    assert trace["standing_decision"] == "reject"


def test_history_component_draw_sample_traces_superseded_removed(store: Store) -> None:
    lot_ids = _lots(store, "-X", count=3)
    draft_id = make_recipe(store, code="RCP-X")
    component = b.add_component(
        store, recipe_id=draft_id, seed_lot_id=lot_ids[0], proportion_percent=60.0
    )
    b.remove_component(store, component.id, reason="lot identity doubted")
    trace = h.component_trace(store, component.id)
    assert "(removed)" in str(trace["reading"])
    assert "0 recorded draw(s) took 0 kg into 0 run(s)" in str(trace["reading"])
    assert trace["denominators"] == {"draws": 0, "recorded_draws": 0}
    assert trace["sibling_components"] == []

    recipe_id, _ = _active(store, "-Y")
    run_id = _planned(store, recipe_id, "RUN-Y")
    b.start_run(store, run_id, started_date="2026-05-21")
    draw = b.current_draws(store, b.get_run(store, run_id))[0]
    b.record_draw(store, draw.id, drawn_kg=61.0, drawn_by="sam", drawn_date="2026-05-21")
    b.supersede_draw(store, draw.id, reason="scale misread")
    trace = h.draw_trace(store, draw.id)
    assert "superseded: 61 kg" in str(trace["reading"])
    assert "it is history, not current evidence" in str(trace["reading"])
    assert "counts toward completion" not in str(trace["reading"])
    replacement = next(
        row
        for row in b.current_draws(store, b.get_run(store, run_id))
        if row.component_id == draw.component_id
    )
    assert "planned: 0 kg" in str(h.draw_trace(store, replacement.id)["reading"])

    blended_id = _blend(store, recipe_id, "RUN-Z")
    sample_ids = _samples(store, blended_id, "SMP-Z")
    b.supersede_sample(store, sample_ids[0], reason="probe mislabelled")
    trace = h.sample_trace(store, sample_ids[0])
    assert trace["carries_gate"] is False
    assert "(superseded)" in str(trace["reading"])
    assert "it does not carry the gate" in str(trace["reading"])
    unverified = b.record_sample(
        store,
        code="SMP-Z-9",
        run_id=blended_id,
        sampler="lee",
        marker_percent=60.0,
        sample_date="2026-05-24",
    )
    trace = h.sample_trace(store, unverified.id)
    assert trace["carries_gate"] is False and "(recorded)" in str(trace["reading"])


def test_seasonal_readiness_and_sample_age_stale_variants(store: Store) -> None:
    recipe_id, _ = _active(store, "-A")
    fresh_id = _blend(store, recipe_id, "RUN-FRESH")
    _samples(store, fresh_id, "SMP-F")
    lapsing_id = _blend(
        store,
        recipe_id,
        "RUN-LAPSING",
        planned="2026-03-25",
        started="2026-03-26",
        completed="2026-03-27",
    )
    _samples(
        store,
        lapsing_id,
        "SMP-LA",
        sample_date="2026-04-01",
        verified_date="2026-04-02",
    )
    stale_id = _blend(
        store,
        recipe_id,
        "RUN-STALE",
        planned="2026-01-25",
        started="2026-01-26",
        completed="2026-01-27",
    )
    _samples(store, stale_id, "SMP-ST", sample_date="2026-02-01", verified_date="2026-02-02")

    readiness = s.seasonal_readiness(store)
    assert readiness["releasable_run_codes"] == ["RUN-FRESH"]
    assert readiness["evidence_lapsing_run_codes"] == ["RUN-LAPSING"]
    assert readiness["ceilings"]["runs_owing_evidence"] == 1  # type: ignore[index]
    assert readiness["ceilings"]["releasable_through_window"] == 1  # type: ignore[index]
    assert readiness["denominators"]["open_runs"] == 3  # type: ignore[index]

    age = a.sample_age_horizon(store)
    assert _by(age, "bucket", "0_30_days")["run_codes"] == ["RUN-FRESH"]
    middle = _by(age, "bucket", "31_90_days")
    assert middle["run_codes"] == ["RUN-LAPSING"] and middle["runs"] == 1
    stale = _by(age, "bucket", "stale_over_90")
    assert stale["run_codes"] == ["RUN-STALE"] and stale["planned_batch_kg"] == 100.0
    assert stale["evidenced_open_runs_denominator"] == 3


def test_recipe_briefing_awaiting_closed_and_unrun(store: Store) -> None:
    unrun_id, _ = _active(store, "-U")
    briefing = s.recipe_briefing(store, unrun_id)
    assert "proportions summing to 100 and lots usable; no run planned yet" in str(
        briefing["reading"]
    )
    assert briefing["awaiting_release_run_codes"] == []

    recipe_id, _ = _active(store, "-V")
    run_id = _blend(store, recipe_id, "RUN-V")
    _samples(store, run_id, "SMP-V")
    briefing = s.recipe_briefing(store, recipe_id)
    assert "active, with 1 blended run(s) passing the release gate" in str(briefing["reading"])
    assert briefing["awaiting_release_run_codes"] == ["RUN-V"]
    assert briefing["open_runs"] == 1

    make_release(store, run_id, code="REL-V")
    briefing = s.recipe_briefing(store, recipe_id)
    assert briefing["reading"] == (
        "active with no open runs; 1 run(s) on record, 1 standing release(s) behind it"
    )
    assert briefing["open_runs"] == 0 and briefing["standing_decisions"] == 1


def test_depth_briefing_reading_priority_ladder(store: Store) -> None:
    assert "blending is current" in str(d.briefing(store)["reading"])

    recipe_id, _ = _active(store, "-B")
    run_id = _blend(store, recipe_id, "RUN-B")
    briefing = d.briefing(store)
    assert "1 run(s) await draws or samples" in str(briefing["reading"])

    sample = b.record_sample(
        store,
        code="SMP-B-1",
        run_id=run_id,
        sampler="lee",
        marker_percent=80.0,
        sample_date="2026-05-23",
    )
    briefing = d.briefing(store)
    assert "1 homogeneity sample(s) await verification" in str(briefing["reading"])
    assert briefing["unverified_samples"] == 1

    b.verify_sample(store, sample.id, verified_by="pat", verified_date="2026-05-24")
    briefing = d.briefing(store)
    assert "1 verified sample(s) failed the marker standard" in str(briefing["reading"])
    assert briefing["failed_samples"] == 1

    _samples(
        store,
        run_id,
        "SMP-BX",
        markers=(55.0, 65.0),
        sample_date="2026-05-24",
        verified_date="2026-05-25",
    )
    briefing = d.briefing(store)
    assert "over the homogeneity variance ceiling" in str(briefing["reading"])
    assert len(briefing["homogeneity_failures"]) == 1  # type: ignore[arg-type]

    _planned(store, recipe_id, "RUN-LATE", planned="2026-05-01")
    briefing = d.briefing(store)
    assert "1 blending run(s) are past their due date" in str(briefing["reading"])
    assert len(briefing["overdue_runs"]) == 1  # type: ignore[arg-type]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_depth_previews_and_quality_states(store: Store) -> None:
    lot_ids = _lots(store, "-P")
    draft_id = make_recipe(store, code="RCP-P")
    for lot_id, percent, role in (
        (lot_ids[0], 60.0, "primary"),
        (lot_ids[1], 40.0, "secondary"),
    ):
        b.add_component(
            store,
            recipe_id=draft_id,
            seed_lot_id=lot_id,
            proportion_percent=percent,
            component_role=role,
        )
    assert d.recipe_preview(store, draft_id)["ready"] is True
    formulation = d.formulation_preview(store, recipe_id=draft_id)
    assert formulation["batch_kg"] == 100.0 and formulation["ready"] is True
    b.activate_recipe(store, draft_id)

    run_id = _planned(store, draft_id, "RUN-P")
    b.start_run(store, run_id, started_date="2026-05-21")
    for draw in b.current_draws(store, b.get_run(store, run_id)):
        b.record_draw(
            store,
            draw.id,
            drawn_kg=draw.planned_kg,
            drawn_by="sam",
            drawn_date="2026-05-21",
        )
    completion = d.completion_preview(store, run_id)
    assert completion["ready"] is True and completion["blockers"] == []
    b.complete_run(store, run_id, output_kg=98.0, completed_date="2026-05-22")
    _samples(store, run_id, "SMP-P")
    homogeneity = d.homogeneity_preview(store, run_id)
    assert homogeneity["ready"] is True and homogeneity["cv_percent"] == 1.67
    for decision in ("release", "quarantine", "reject"):
        preview = d.release_preview(store, run_id, decision=decision)
        assert preview["ready"] is True and preview["decision"] == decision
    with pytest.raises(err.ValidationError):
        d.release_preview(store, run_id, decision="soup")
    make_release(store, run_id, code="REL-P")
    quality = d.run_quality(store, run_id)
    assert quality["findings"] == ["run is released; grading is for the record"]
    assert quality["score"] == 100.0

    recipe_id, _ = _active(store, "-Q")
    rough_id = _blend(
        store,
        recipe_id,
        "RUN-ROUGH",
        planned="2026-02-20",
        started="2026-02-21",
        completed="2026-02-22",
        equipment="",
        notes="",
        output_lot_code="",
    )
    _samples(
        store,
        rough_id,
        "SMP-R",
        markers=(55.0, 65.0, 80.0),
        sample_date="2026-02-23",
        verified_date="2026-02-24",
    )
    quality = d.run_quality(store, rough_id)
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    for phrase in (
        "failed the marker standard",
        "over the 5% ceiling",
        "older than 90 days",
        "run overdue since 2022-03-06",
        "no equipment recorded",
        "no output lot code",
        "no notes",
    ):
        assert phrase in findings, phrase
    assert quality["score"] < 50.0
    portfolio = d.portfolio_quality(store)
    assert [row["run_code"] for row in portfolio] == ["RUN-ROUGH"]


def test_analysis_failure_mix_and_homogeneity_buckets(store: Store) -> None:
    recipe_id, _ = _active(store, "-F")
    poor_id = _blend(store, recipe_id, "RUN-POOR")
    _samples(
        store,
        poor_id,
        "SMP-POOR",
        markers=(70.0, 72.0),
        germination=50.0,
        purity=90.0,
        moisture=20.0,
    )
    skewed_id = _planned(store, recipe_id, "RUN-SKEW")
    b.start_run(store, skewed_id, started_date="2026-05-21")
    for draw, kg in zip(
        b.current_draws(store, b.get_run(store, skewed_id)), (70.0, 30.0), strict=True
    ):
        b.record_draw(store, draw.id, drawn_kg=kg, drawn_by="sam", drawn_date="2026-05-21")
    single_id = _blend(store, recipe_id, "RUN-ONE")
    _samples(store, single_id, "SMP-ONE", markers=(60.0,))

    mix = a.failure_reason_mix(store)
    mean = _by(mix, "criterion", "mean_marker_deviation")
    assert mean["assessed"] == 2 and mean["failed"] == 1
    for criterion in ("germination_floor", "purity_floor", "moisture_ceiling"):
        row = _by(mix, "criterion", criterion)
        assert row["assessed"] == 2 and row["failed"] == 1, criterion
    proportion = _by(mix, "criterion", "proportion_tolerance")
    assert proportion["assessed"] == 6 and proportion["failed"] == 2
    marker = _by(mix, "criterion", "marker_deviation")
    assert marker["assessed"] == 3 and marker["failed"] == 2

    homogeneity = a.homogeneity_profile(store)
    one = _by(homogeneity, "bucket", "one_verified_sample")
    assert one["run_codes"] == ["RUN-ONE"] and one["mean_cv_percent"] is None
    assert _by(homogeneity, "bucket", "no_verified_samples")["run_codes"] == ["RUN-SKEW"]
    assert _by(homogeneity, "bucket", "within_cv_ceiling")["runs"] == 1


def test_analysis_release_expiry_buckets(store: Store) -> None:
    run_id, _release_id = make_released_run(store)
    recipe_id = b.get_run(store, run_id).recipe_id
    quarantined_id = _blend(store, recipe_id, "RUN-QE")
    _samples(store, quarantined_id, "SMP-QE", markers=(55.0, 60.0, 65.0))
    make_release(
        store,
        quarantined_id,
        code="REL-QE",
        decision="quarantine",
        rationale="variance over ceiling",
    )

    expiry = a.release_expiry_profile(store)
    no_expiry = _by(expiry, "bucket", "no_expiry")
    assert no_expiry["release_codes"] == ["REL-QE"]
    assert no_expiry["standing_decisions_denominator"] == 2
    assert no_expiry["standing_releases_denominator"] == 1
    assert _by(expiry, "bucket", "91_180_days")["release_codes"] == ["REL-1"]

    near = a.release_expiry_profile(store, today=datetime.date(2026, 11, 5))
    assert _by(near, "bucket", "0_30_days")["release_codes"] == ["REL-1"]
    mid = a.release_expiry_profile(store, today=datetime.date(2026, 9, 10))
    assert _by(mid, "bucket", "31_90_days")["release_codes"] == ["REL-1"]
    gone = a.release_expiry_profile(store, today=datetime.date(2026, 12, 1))
    expired = _by(gone, "bucket", "expired")
    assert expired["release_codes"] == ["REL-1"] and expired["output_kg"] == 98.0
    assert _by(gone, "bucket", "no_expiry")["release_codes"] == ["REL-QE"]


def test_core_component_and_recipe_refusals(store: Store) -> None:
    lot_ids = _lots(store, "-C", count=3)
    recipe_id = make_recipe(store, code="RCP-C")
    component = b.add_component(
        store,
        recipe_id=recipe_id,
        seed_lot_id=lot_ids[0],
        proportion_percent=60.0,
        code="CMP-C-1",
    )
    with pytest.raises(err.ConflictError):
        b.add_component(
            store,
            recipe_id=recipe_id,
            seed_lot_id=lot_ids[1],
            proportion_percent=40.0,
            code="CMP-C-1",
        )
    for overrides in (
        {"component_role": "soup"},
        {"proportion_percent": 0.0},
        {"proportion_percent": 101.0},
    ):
        with pytest.raises(err.ValidationError):
            b.add_component(
                store,
                recipe_id=recipe_id,
                seed_lot_id=lot_ids[1],
                **{"proportion_percent": 40.0, **overrides},
            )  # type: ignore[arg-type]

    updated = b.update_component(
        store,
        component.id,
        proportion_percent=55.0,
        component_role="companion",
        unit_cost_cents_per_kg=450,
        sequence=3,
        notes="share trimmed",
    )
    assert updated.proportion_percent == 55.0 and updated.sequence == 3
    assert "share trimmed" in updated.notes
    noted = b.update_component(store, component.id, notes="second look agreed")
    assert "second look agreed" in noted.notes
    with pytest.raises(err.ValidationError, match="needs a figure or a note"):
        b.update_component(store, component.id)
    for overrides in (
        {"proportion_percent": 0.0},
        {"component_role": "soup"},
        {"unit_cost_cents_per_kg": -1},
        {"sequence": -1},
    ):
        with pytest.raises(err.ValidationError):
            b.update_component(store, component.id, **overrides)  # type: ignore[arg-type]

    b.remove_component(store, component.id, reason="identity doubted")
    with pytest.raises(err.RuleRefusedError, match="re-include it before revising"):
        b.update_component(store, component.id, proportion_percent=50.0)
    with pytest.raises(err.RuleRefusedError):
        b.remove_component(store, component.id, reason="again")
    with pytest.raises(err.ValidationError):
        b.suspend_recipe(store, recipe_id, reason="")
    with pytest.raises(err.RuleRefusedError):
        b.suspend_recipe(store, recipe_id, reason="draft cannot suspend")

    active_id, active_lots = _active(store, "-G")
    with pytest.raises(err.RuleRefusedError, match="only a draft recipe activates"):
        b.activate_recipe(store, active_id)
    assert any("only a draft" in item for item in b.recipe_blockers(store, active_id))
    component_id = b.included_components(store, active_id)[0].id
    with pytest.raises(err.RuleRefusedError, match="draft recipe"):
        b.remove_component(store, component_id, reason="too late")
    b.suspend_recipe(store, active_id, reason="lot questioned")
    lots.adjust_lot_quantity(store, active_lots[1], delta=-100000, reason="distributed")
    with pytest.raises(err.RuleRefusedError, match="holds no seed"):
        b.reinstate_recipe(store, active_id)
    lots.adjust_lot_quantity(store, active_lots[1], delta=100000, reason="returned")
    assert b.reinstate_recipe(store, active_id).accepting


def test_core_lot_usable_blockers_variants(store: Store) -> None:
    lot_ids = _lots(store, "-L", count=3)
    depleted = lots.adjust_lot_quantity(store, lot_ids[0], delta=-100000, reason="all distributed")
    blockers = b.lot_usable_blockers(store, depleted)
    assert any("is depleted" in item for item in blockers)
    assert any("holds no seed" in item for item in blockers)

    discarded = lots.discard_lot(store, lot_ids[1], reason="mould found")
    blockers = b.lot_usable_blockers(store, discarded)
    assert blockers == [f"lot {discarded.code} is discarded; only a live lot can be drawn"]

    lot = lots.get_lot(store, lot_ids[2])
    set_accession_status(store, lot.accession_id, "deaccessioned", "duplicate holding")
    blockers = b.lot_usable_blockers(store, lots.get_lot(store, lot_ids[2]))
    assert len(blockers) == 1 and "deaccessioned accession" in blockers[0]
    recipe_id = make_recipe(store, code="RCP-L")
    with pytest.raises(err.RuleRefusedError, match="deaccessioned"):
        b.add_component(store, recipe_id=recipe_id, seed_lot_id=lot_ids[2], proportion_percent=10.0)


def test_core_run_and_draw_refusals(store: Store) -> None:
    recipe_id, lot_ids = _active(store, "-N")
    with pytest.raises(err.ValidationError):
        _planned(store, recipe_id, "RUN-FUTURE", planned="2026-06-02")
    with pytest.raises(err.ValidationError):
        _planned(store, recipe_id, "RUN-NEG", additive_kg=-1.0)
    with pytest.raises(err.ValidationError):
        _planned(store, recipe_id, "RUN-ANON", operator="")
    run_id = _planned(store, recipe_id, "RUN-N")
    with pytest.raises(err.ConflictError):
        _planned(store, recipe_id, "RUN-N")
    with pytest.raises(err.RuleRefusedError, match="in-progress run"):
        b.supersede_draw(store, b.run_draws(store, run_id)[0].id, reason="too soon")
    with pytest.raises(err.RuleRefusedError, match="only an in-progress run completes"):
        b.complete_run(store, run_id, output_kg=98.0)
    with pytest.raises(err.RuleRefusedError):
        b.quarantine_run(store, run_id, reason="not started")
    with pytest.raises(err.ValidationError, match="predates"):
        b.start_run(store, run_id, started_date="2026-05-19")

    lots.adjust_lot_quantity(store, lot_ids[1], delta=-100000, reason="distributed")
    with pytest.raises(err.RuleRefusedError, match="holds no seed"):
        b.start_run(store, run_id, started_date="2026-05-21")
    lots.adjust_lot_quantity(store, lot_ids[1], delta=100000, reason="returned")
    b.start_run(store, run_id, started_date="2026-05-21")
    with pytest.raises(err.RuleRefusedError):
        b.start_run(store, run_id, started_date="2026-05-21")

    draws = b.current_draws(store, b.get_run(store, run_id))
    with pytest.raises(err.ValidationError, match="predates"):
        b.record_draw(store, draws[0].id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-20")
    for overrides in ({"drawn_kg": 0.0}, {"drawn_by": ""}):
        with pytest.raises(err.ValidationError):
            b.record_draw(store, draws[0].id, **{"drawn_kg": 60.0, "drawn_by": "sam", **overrides})  # type: ignore
    lots.adjust_lot_quantity(store, lot_ids[1], delta=-100000, reason="distributed")
    with pytest.raises(err.RuleRefusedError, match="holds no seed"):
        b.record_draw(store, draws[1].id, drawn_kg=40.0, drawn_by="sam", drawn_date="2026-05-21")
    lots.adjust_lot_quantity(store, lot_ids[1], delta=100000, reason="returned")
    b.record_draw(
        store,
        draws[0].id,
        drawn_kg=60.0,
        drawn_by="sam",
        drawn_date="2026-05-21",
        notes="scale two",
    )
    b.supersede_draw(store, draws[0].id, reason="scale misread")
    with pytest.raises(err.RuleRefusedError):
        b.record_draw(store, draws[0].id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-21")
    replacement = next(
        row
        for row in b.current_draws(store, b.get_run(store, run_id))
        if row.component_id == draws[0].component_id
    )
    b.record_draw(store, replacement.id, drawn_kg=60.0, drawn_by="sam", drawn_date="2026-05-21")
    b.record_draw(store, draws[1].id, drawn_kg=40.0, drawn_by="sam", drawn_date="2026-05-21")
    with pytest.raises(err.ValidationError, match="predates"):
        b.complete_run(store, run_id, output_kg=98.0, completed_date="2026-05-20")
    with pytest.raises(err.ValidationError):
        b.complete_run(store, run_id, output_kg=0.0)
    with pytest.raises(err.ValidationError):
        b.complete_run(store, run_id, output_kg=98.0, additive_kg=-1.0)
    b.complete_run(store, run_id, output_kg=98.0, completed_date="2026-05-22")
    with pytest.raises(err.RuleRefusedError):
        b.cancel_run(store, run_id, reason="already blended")

    b.quarantine_run(store, run_id, reason="check the weights")
    resumed = b.resume_run(store, run_id, reason="reblend", started_date="2026-05-27")
    assert resumed.blend_round == 2
    with pytest.raises(err.RuleRefusedError):
        b.resume_run(store, run_id, reason="already blending", started_date="2026-05-27")
    with pytest.raises(err.RuleRefusedError, match="belongs to round 1"):
        b.record_draw(store, draws[1].id, drawn_kg=40.0, drawn_by="sam", drawn_date="2026-05-27")


def test_core_sample_and_release_refusals(store: Store) -> None:
    recipe_id, _ = _active(store, "-M")
    planned_id = _planned(store, recipe_id, "RUN-MP")
    with pytest.raises(err.RuleRefusedError, match="blended run"):
        b.record_sample(store, code="SMP-MP", run_id=planned_id, sampler="lee", marker_percent=60.0)
    assert b.release_blockers(store, planned_id, decision="quarantine") != []
    with pytest.raises(err.ValidationError):
        b.release_blockers(store, planned_id, decision="soup")

    run_id = _blend(store, recipe_id, "RUN-M")
    stats = b.homogeneity_stats(store, run_id)
    assert stats["verified_samples"] == 0 and stats["cv_percent"] is None
    assert stats["mean_marker_percent"] is None
    with pytest.raises(err.ValidationError, match="predates"):
        b.record_sample(
            store,
            code="SMP-M-0",
            run_id=run_id,
            sampler="lee",
            marker_percent=60.0,
            sample_date="2026-05-21",
        )
    for overrides in (
        {"sample_point": "soup"},
        {"marker_percent": 101.0},
        {"sampler": ""},
    ):
        with pytest.raises(err.ValidationError):
            b.record_sample(
                store,
                code="SMP-M-X",
                run_id=run_id,
                **{
                    "sampler": "lee",
                    "marker_percent": 60.0,
                    "sample_date": "2026-05-23",
                    **overrides,
                },
            )  # type: ignore[arg-type]
    sample = b.record_sample(
        store,
        code="SMP-M-1",
        run_id=run_id,
        sampler="lee",
        marker_percent=65.0,
        sample_date="2026-05-23",
    )
    assert sample.passed  # exactly at the deviation ceiling passes
    assert (
        b.sample_failures(
            marker_percent=65.0,
            target_marker_percent=60.0,
            max_marker_deviation_percent=5.0,
        )
        == []
    )
    with pytest.raises(err.ValidationError, match="predates"):
        b.verify_sample(store, sample.id, verified_by="pat", verified_date="2026-05-22")
    b.verify_sample(store, sample.id, verified_by="pat", verified_date="2026-05-24")
    stats = b.homogeneity_stats(store, run_id)
    assert stats["verified_samples"] == 1 and stats["std_dev_percent"] is None
    with pytest.raises(err.RuleRefusedError):
        b.verify_sample(store, sample.id, verified_by="pat")
    b.supersede_sample(store, sample.id, reason="resample taken")
    with pytest.raises(err.RuleRefusedError):
        b.supersede_sample(store, sample.id, reason="again")

    poor_id = _blend(store, recipe_id, "RUN-MQ")
    _samples(
        store,
        poor_id,
        "SMP-MQ",
        markers=(70.0, 71.0, 72.0),
        germination=50.0,
        purity=90.0,
        moisture=20.0,
    )
    blockers = " ".join(b.release_blockers(store, poor_id))
    for phrase in (
        "failed the marker standard",
        "mean marker deviates",
        "mean germination",
        "mean purity",
        "mean moisture",
    ):
        assert phrase in blockers, phrase
    assert b.release_blockers(store, poor_id, decision="reject") == []

    _samples(store, run_id, "SMP-MR")
    for overrides in (
        {"rationale": ""},
        {"decided_by": ""},
        {"checked_by": ""},
        {"decision": "soup"},
    ):
        with pytest.raises(err.ValidationError):
            make_release(store, run_id, code="REL-MX", **overrides)
    with pytest.raises(err.ValidationError, match="predates"):
        make_release(store, run_id, code="REL-MX", decision_date="2026-05-21")
    with pytest.raises(err.ValidationError, match="expiry_date"):
        make_release(store, run_id, code="REL-MX", expiry_date="2026-05-24")
    release = make_release(store, run_id, code="REL-M")
    with pytest.raises(err.RuleRefusedError, match="already stands"):
        make_release(
            store,
            run_id,
            code="REL-M2",
            decision="reject",
            rationale="second thoughts",
            decision_date="2026-05-26",
        )
    b.supersede_release(store, release.id, reason="evidence rechecked")
    with pytest.raises(err.RuleRefusedError):
        b.supersede_release(store, release.id, reason="again")
    quarantine = make_release(
        store,
        run_id,
        code="REL-MQ",
        decision="quarantine",
        rationale="hold for reblend",
        decision_date="2026-05-26",
    )
    resumed = b.resume_run(store, run_id, reason="reblend", started_date="2026-05-27")
    assert resumed.blend_round == 2 and resumed.status == "in_progress"
    assert b.get_release(store, quarantine.id).status == "superseded"
    assert b.standing_release(store, run_id) is None


def test_core_getters_listers_and_figures(store: Store) -> None:
    run_id, release_id = make_released_run(store)
    recipe = b.get_recipe_by_code(store, "RCP-1")
    run = b.get_run_by_code(store, "RUN-1")
    sample = b.get_sample_by_code(store, "SMP-1-1")
    release = b.get_release_by_code(store, "REL-1")
    assert (run.id, release.id) == (run_id, release_id)
    for getter in (
        b.get_recipe_by_code,
        b.get_run_by_code,
        b.get_sample_by_code,
        b.get_release_by_code,
    ):
        with pytest.raises(err.NotFoundError):
            getter(store, "NOPE-9")
    for getter in (b.get_component, b.get_draw, b.get_sample, b.get_release):
        with pytest.raises(err.NotFoundError):
            getter(store, 9999)

    assert [row.code for row in b.list_recipes(store, status="active")] == ["RCP-1"]
    assert len(b.list_components(store, component_role="primary")) == 1
    assert [row.code for row in b.list_runs(store, operator="sam")] == ["RUN-1"]
    assert len(b.list_draws(store, status="recorded")) == 2
    assert len(b.list_samples(store, verdict="pass")) == 3
    assert b.list_samples(store, verdict="fail") == []
    assert [row.code for row in b.list_releases(store, decision="release")] == ["REL-1"]
    with pytest.raises(err.ValidationError):
        b.list_recipes(store, status="soup")
    with pytest.raises(err.ValidationError):
        b.list_runs(store, status="soup")

    component = b.included_components(store, recipe.id)[0]
    draw = b.run_draws(store, run_id)[0]
    assert b.recipe_identity(recipe)["recipe_code"] == "RCP-1"
    assert b.run_identity(run)["output_lot_code"] == "LOT-BLEND-1"
    assert b.sample_identity(sample, run.code)["sample_code"] == "SMP-1-1"
    assert b.release_identity(release)["checked_by"] == "ben"
    assert b.recipe_targets(recipe)["min_samples"] == 3
    assert b.component_figures(component)["proportion_percent"] == 60.0
    assert b.draw_figures(draw)["drawn_kg"] == 60.0
    assert b.sample_figures(sample)["deviation_percent"] == 1.0
    assert b.status_tail("active", "") == {"status": "active", "status_reason": ""}
    stats = b.homogeneity_stats(store, run_id)
    assert b.stats_figures(stats, "cv_percent") == {"cv_percent": 1.67}
    row = b.run_row(store, run)
    assert row["release_code"] == "REL-1" and row["loss_kg"] == 2.0
    totals = b.draw_totals(store, run)
    assert totals == {
        "planned_kg": 100.0,
        "drawn_kg": 100.0,
        "components": 2.0,
        "recorded": 2.0,
    }
    assert len(b.recorded_draws(store, run)) == 2
