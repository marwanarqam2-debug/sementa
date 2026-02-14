"""Blending companions: analysis, planning, export, history, scenarios."""

import pytest

from sementa import (
    blending,
    blending_analysis,
    blending_export,
    blending_history,
    blending_planning,
    blending_scenarios,
)
from sementa.errors import NotFoundError, ValidationError
from sementa.store import Store
from test_blending import (
    add_verified_samples,
    make_blended_run,
    make_recipe,
    make_released_run,
    make_run,
)


def _portfolio(store: Store) -> dict[str, int]:
    """Released run, CV-failed blended run, in-progress run, draft.

    RUN-1 released (samples 59/60/61, CV 1.67), RUN-2 blended
    with rich-lean samples 55/60/65 (CV 8.33, every sample
    passing), RUN-3 in progress at 50 kg owing both draws, and
    draft RCP-2 at 60% over one component. Today is the frozen
    2022-06-01 throughout.
    """
    run_id, release_id = make_released_run(store)
    recipe_id = blending.get_run(store, run_id).recipe_id
    run2_id = make_run(
        store,
        recipe_id,
        code="RUN-2",
        output_lot_code="LOT-BLEND-2",
        planned_date="2026-05-26",
    )
    blending.start_run(store, run2_id, started_date="2026-05-27")
    for draw in blending.current_draws(store, blending.get_run(store, run2_id)):
        blending.record_draw(
            store, draw.id, drawn_kg=draw.planned_kg, drawn_by="sam", drawn_date="2026-05-27"
        )
    blending.complete_run(store, run2_id, output_kg=97.0, completed_date="2026-05-28")
    for index, marker in enumerate((55.0, 60.0, 65.0)):
        sample = blending.record_sample(
            store,
            code=f"SMP-B-{index + 1}",
            run_id=run2_id,
            sampler="lee",
            marker_percent=marker,
            sample_point=("start", "middle", "end")[index],
            sample_kg=1.0,
            germination_percent=90.0,
            purity_percent=99.0,
            moisture_percent=12.0,
            sample_date="2026-05-29",
        )
        blending.verify_sample(store, sample.id, verified_by="pat", verified_date="2026-05-30")
    run3_id = make_run(
        store,
        recipe_id,
        code="RUN-3",
        planned_batch_kg=50.0,
        output_lot_code="LOT-BLEND-3",
        planned_date="2026-05-30",
    )
    blending.start_run(store, run3_id, started_date="2026-05-31")
    draft_id = make_recipe(
        store,
        code="RCP-2",
        name="Forage species mixture",
        blend_kind="species_mixture",
        purpose="restoration",
    )
    lot_id = blending.included_components(store, recipe_id)[0].seed_lot_id
    blending.add_component(store, recipe_id=draft_id, seed_lot_id=lot_id, proportion_percent=60.0)
    return {
        "recipe": recipe_id,
        "draft": draft_id,
        "run": run_id,
        "run2": run2_id,
        "run3": run3_id,
        "release": release_id,
    }


def _by(rows: list[dict[str, object]], field: str, value: object) -> dict[str, object]:
    return next(row for row in rows if row[field] == value)


def test_empty_store_companions_answer_zeros(store: Store) -> None:
    age = blending_analysis.sample_age_horizon(store)
    assert [row["bucket"] for row in age] == [
        "no_verified_samples",
        "0_30_days",
        "31_90_days",
        "stale_over_90",
    ]
    assert all(row["runs"] == 0 and row["share_of_open_percent"] is None for row in age)
    kinds = blending_analysis.blend_kind_profile(store)
    assert len(kinds) == 5
    assert all(
        row["recipes"] == 0 and row["sample_pass_percent_of_verified"] is None for row in kinds
    )
    assert len(blending_analysis.purpose_profile(store)) == 6
    assert blending_analysis.recipe_profile(store) == []
    assert blending_analysis.operator_profile(store) == []
    assert blending_analysis.sampler_profile(store) == []
    points = blending_analysis.sample_point_profile(store)
    assert len(points) == 6 and all(row["pass_percent_of_verified"] is None for row in points)
    mix = blending_analysis.failure_reason_mix(store)
    assert len(mix) == 7
    assert all(row["assessed"] == 0 and row["failure_percent_of_assessed"] is None for row in mix)
    turnaround = blending_analysis.release_turnaround(store)
    assert len(turnaround) == 5
    assert all(row["mean_planned_to_completed_days"] is None for row in turnaround)
    roles = blending_analysis.proportion_deviation_profile(store)
    assert len(roles) == 5
    assert all(row["within_tolerance_percent_of_assessed"] is None for row in roles)
    homogeneity = blending_analysis.homogeneity_profile(store)
    assert len(homogeneity) == 4 and all(row["runs"] == 0 for row in homogeneity)
    expiry = blending_analysis.release_expiry_profile(store)
    assert len(expiry) == 6 and all(row["standing_decisions"] == 0 for row in expiry)

    assert blending_planning.recipe_activation_plan(store)["draft_recipes"] == 0
    assert blending_planning.run_schedule_plan(store)["runs_to_move"] == 0
    assert blending_planning.draw_weighing_plan(store)["draws_owed"] == 0
    capacity = blending_planning.sample_capacity_plan(store)
    assert capacity["samples_owed"] == 0 and capacity["sessions_needed"] == 0
    assert blending_planning.verification_queue_plan(store)["samples_awaiting_verification"] == 0
    docket = blending_planning.release_docket_plan(store)
    assert docket["blended_runs"] == 0 and docket["ready_percent_of_blended"] is None
    assert blending_planning.release_renewal_plan(store)["releases_lapsing"] == 0

    summary = blending_export.export_summary(store)
    assert summary["recipes"] == 0 and summary["runs"] == 0 and summary["releases"] == 0
    for csv_text in (
        blending_export.recipes_csv(store),
        blending_export.components_csv(store),
        blending_export.runs_csv(store),
        blending_export.draws_csv(store),
        blending_export.samples_csv(store),
        blending_export.releases_csv(store),
    ):
        assert csv_text.count("\n") == 1 and csv_text.endswith("\n")

    scenarios = blending_scenarios.worked_scenarios(store)
    assert scenarios["scenario_count"] == 10
    readiness = blending_scenarios.seasonal_readiness(store)
    assert readiness["ceiling_runs"] == 0
    assert readiness["window_start"] == "2026-07-01"
    assert readiness["window_end"] == "2026-07-31"
    assert readiness["releases_valid_through_window"] == 0
    with pytest.raises(NotFoundError):
        blending_scenarios.recipe_briefing(store, 9999)


def test_analysis_exact_numbers(store: Store) -> None:
    _portfolio(store)
    age = blending_analysis.sample_age_horizon(store)
    unevidenced = _by(age, "bucket", "no_verified_samples")
    assert unevidenced["runs"] == 1 and unevidenced["planned_batch_kg"] == 50.0
    assert unevidenced["run_codes"] == ["RUN-3"]
    assert unevidenced["share_of_open_percent"] == 50.0
    assert unevidenced["open_runs_denominator"] == 2
    assert unevidenced["evidenced_open_runs_denominator"] == 1
    fresh = _by(age, "bucket", "0_30_days")
    assert fresh["runs"] == 1 and fresh["run_codes"] == ["RUN-2"]

    variety = _by(blending_analysis.blend_kind_profile(store), "blend_kind", "variety_mixture")
    assert variety["recipes"] == 1 and variety["active_recipes"] == 1
    assert variety["runs"] == 3 and variety["open_runs"] == 2
    assert variety["planned_batch_kg"] == 250.0 and variety["output_kg"] == 195.0
    assert variety["verified_samples"] == 6 and variety["samples_passed"] == 6
    assert variety["sample_pass_percent_of_verified"] == 100.0
    assert variety["standing_decisions"] == 1 and variety["release"] == 1
    assert variety["release_percent_of_standing"] == 100.0
    assert variety["recorded_draws"] == 4 and variety["drawn_kg"] == 200.0
    assert variety["draw_cost_cents"] == 72000 and variety["run_fee_cents"] == 45000
    species = _by(blending_analysis.blend_kind_profile(store), "blend_kind", "species_mixture")
    assert species["recipes"] == 1 and species["runs"] == 0
    assert species["sample_pass_percent_of_verified"] is None
    restoration = _by(blending_analysis.purpose_profile(store), "purpose", "restoration")
    assert restoration["recipes"] == 1 and restoration["runs"] == 0

    recipes = blending_analysis.recipe_profile(store)
    main = _by(recipes, "recipe_code", "RCP-1")
    assert main["included_components"] == 2 and main["proportion_sum_percent"] == 100.0
    assert main["runs"] == 3 and main["released_runs"] == 1
    assert main["runs_with_cv"] == 2 and main["mean_cv_percent"] == 5.0
    draft = _by(recipes, "recipe_code", "RCP-2")
    assert draft["proportion_sum_percent"] == 60.0 and draft["mean_cv_percent"] is None

    operator = _by(blending_analysis.operator_profile(store), "operator", "sam")
    assert operator["runs"] == 3 and operator["blended_or_beyond_runs"] == 2
    assert operator["recorded_current_draws"] == 4
    assert operator["within_tolerance_percent_of_recorded"] == 100.0
    assert operator["completed_rounds"] == 2 and operator["loss_kg"] == 5.0
    assert operator["loss_percent_of_drawn_plus_additive"] == 2.5

    sampler = _by(blending_analysis.sampler_profile(store), "sampler", "lee")
    assert sampler["samples"] == 6 and sampler["verified"] == 6
    assert sampler["pass_percent_of_verified"] == 100.0
    assert sampler["mean_marker_deviation_percent"] == 2.0
    assert sampler["mean_verification_lag_days"] == 1.0

    points = blending_analysis.sample_point_profile(store)
    start = _by(points, "sample_point", "start")
    assert start["samples"] == 2 and start["mean_marker_deviation_percent"] == 3.0
    assert start["mean_signed_deviation_percent"] == -3.0
    end = _by(points, "sample_point", "end")
    assert end["mean_signed_deviation_percent"] == 3.0
    assert _by(points, "sample_point", "quarter")["pass_percent_of_verified"] is None

    mix = blending_analysis.failure_reason_mix(store)
    cv = _by(mix, "criterion", "coefficient_of_variation")
    assert cv["assessed"] == 2 and cv["failed"] == 1
    assert cv["failure_percent_of_assessed"] == 50.0
    marker = _by(mix, "criterion", "marker_deviation")
    assert marker["assessed"] == 6 and marker["failed"] == 0
    proportion = _by(mix, "criterion", "proportion_tolerance")
    assert proportion["assessed"] == 4 and proportion["failed"] == 0
    germination = _by(mix, "criterion", "germination_floor")
    assert germination["assessed"] == 2 and germination["failed"] == 0

    turnaround = _by(blending_analysis.release_turnaround(store), "blend_kind", "variety_mixture")
    assert turnaround["completed_runs"] == 2
    assert turnaround["mean_planned_to_completed_days"] == 2.0
    assert turnaround["median_planned_to_completed_days"] == 2.0
    assert turnaround["on_time_percent_of_completed"] == 100.0
    assert turnaround["decisions_taken"] == 1
    assert turnaround["mean_completed_to_decision_days"] == 3.0

    roles = blending_analysis.proportion_deviation_profile(store)
    primary = _by(roles, "component_role", "primary")
    assert primary["assessed_draws"] == 2 and primary["drawn_kg"] == 120.0
    assert primary["within_tolerance_percent_of_assessed"] == 100.0
    assert _by(roles, "component_role", "secondary")["drawn_kg"] == 80.0
    assert _by(roles, "component_role", "companion")["mean_absolute_deviation_percent"] is None

    homogeneity = blending_analysis.homogeneity_profile(store)
    within = _by(homogeneity, "bucket", "within_cv_ceiling")
    assert within["runs"] == 1 and within["mean_cv_percent"] == 1.67
    assert within["share_of_runs_percent"] == 33.3 and within["runs_denominator"] == 3
    over = _by(homogeneity, "bucket", "over_cv_ceiling")
    assert over["runs"] == 1 and over["mean_cv_percent"] == 8.33
    assert over["output_kg"] == 97.0
    assert _by(homogeneity, "bucket", "no_verified_samples")["run_codes"] == ["RUN-3"]

    expiry = blending_analysis.release_expiry_profile(store)
    bucket = _by(expiry, "bucket", "91_180_days")
    assert bucket["standing_decisions"] == 1 and bucket["output_kg"] == 98.0
    assert bucket["release_codes"] == ["REL-1"]
    assert bucket["standing_releases_denominator"] == 1
    assert _by(expiry, "bucket", "expired")["standing_decisions"] == 0


def test_planning_exact_numbers(store: Store) -> None:
    _portfolio(store)
    activation = blending_planning.recipe_activation_plan(store)
    assert activation["draft_recipes"] == 1 and activation["ready_recipes"] == 0
    assert activation["denominators"] == {
        "recipes": 2,
        "active_recipes": 1,
        "draft_recipes": 1,
    }
    draft = activation["activation_list"][0]  # type: ignore[index]
    assert draft["recipe_code"] == "RCP-2" and draft["proportion_gap_percent"] == 40.0
    assert any("sum to 60%" in blocker for blocker in draft["blockers"])
    assert any("at least 2" in blocker for blocker in draft["blockers"])

    schedule = blending_planning.run_schedule_plan(store)
    assert schedule["horizon_end"] == "2026-07-01" and schedule["runs_to_move"] == 1
    assert schedule["denominators"]["open_runs"] == 2  # type: ignore[index]
    assert schedule["denominators"]["in_progress_runs"] == 1  # type: ignore[index]
    scheduled = schedule["schedule"][0]  # type: ignore[index]
    assert scheduled["run_code"] == "RUN-3" and scheduled["days_to_due"] == 12
    assert scheduled["proposed_date"] == "2026-06-13" and scheduled["overdue"] is False
    assert scheduled["draws_owed"] == 2 and scheduled["lot_blockers"] == []

    weighing = blending_planning.draw_weighing_plan(store)
    assert weighing["runs_owing_draws"] == 1 and weighing["draws_owed"] == 2
    assert weighing["planned_kg_owed"] == 50.0
    assert weighing["estimated_cost_cents"] == 18000
    assert weighing["denominators"] == {"in_progress_runs": 1, "current_round_draws": 2}
    owed = weighing["weighing_list"][0]["owed_draws"]  # type: ignore[index]
    assert [row["planned_kg"] for row in owed] == [30.0, 20.0]
    assert [row["component_role"] for row in owed] == ["primary", "secondary"]

    capacity = blending_planning.sample_capacity_plan(store)
    assert capacity["samples_owed"] == 0 and capacity["sessions_needed"] == 0
    assert capacity["denominators"] == {"blended_runs": 1, "blended_meeting_minimum": 1}

    queue = blending_planning.verification_queue_plan(store)
    assert queue["samples_awaiting_verification"] == 0
    assert queue["denominators"] == {"recorded_samples": 0, "verified_samples": 6}

    docket = blending_planning.release_docket_plan(store)
    assert docket["blended_runs"] == 1 and docket["ready_runs"] == 0
    assert docket["ready_percent_of_blended"] == 0.0
    row = docket["docket"][0]  # type: ignore[index]
    assert row["run_code"] == "RUN-2" and row["cv_percent"] == 8.33
    assert row["must_not_check"] == "sam" and row["ready"] is False
    assert any("coefficient of variation" in blocker for blocker in row["blockers"])

    renewal = blending_planning.release_renewal_plan(store, horizon_days=200)
    assert renewal["releases_lapsing"] == 1 and renewal["already_expired"] == 0
    assert renewal["output_kg_lapsing"] == 98.0
    assert renewal["denominators"]["standing_releases"] == 1  # type: ignore[index]
    lapsing = renewal["renewal_list"][0]  # type: ignore[index]
    assert lapsing["release_code"] == "REL-1" and lapsing["days_to_expiry"] == 173
    assert blending_planning.release_renewal_plan(store)["releases_lapsing"] == 0
    with pytest.raises(ValidationError):
        blending_planning.run_schedule_plan(store, horizon_days=0)


def test_planning_owing_evidence_branches(store: Store) -> None:
    run_id = make_blended_run(store)
    capacity = blending_planning.sample_capacity_plan(store, samples_per_session=2)
    assert capacity["samples_owed"] == 3 and capacity["sessions_needed"] == 2
    assert capacity["sample_fee_cents_owed"] == 7500
    row = capacity["sampling_list"][0]  # type: ignore[index]
    assert row["verified_samples"] == 0 and row["min_samples"] == 3

    sample = blending.record_sample(
        store,
        code="SMP-Q",
        run_id=run_id,
        sampler="lee",
        marker_percent=80.0,
        sample_date="2026-05-23",
    )
    queue = blending_planning.verification_queue_plan(store)
    assert queue["samples_awaiting_verification"] == 1
    assert queue["failed_awaiting_verification"] == 1
    queued = queue["verification_queue"][0]  # type: ignore[index]
    assert queued["sample_code"] == sample.code and queued["must_not_verify"] == "lee"
    assert queued["age_days"] == 9 and queued["current_round"] is True

    blending.supersede_sample(store, sample.id, reason="probe mislabelled")
    add_verified_samples(store, run_id)
    docket = blending_planning.release_docket_plan(store)
    assert docket["ready_runs"] == 1 and docket["ready_percent_of_blended"] == 100.0
    assert docket["output_kg_ready"] == 98.0


def test_export_exact_numbers_and_csv_shape(store: Store) -> None:
    _portfolio(store)
    recipes = blending_export.recipe_register(store)
    assert len(recipes) == 2
    main = _by(recipes, "recipe_code", "RCP-1")
    assert main["proportion_sum_percent"] == 100.0 and main["included_components"] == 2
    assert main["run_count"] == 3 and main["open_run_count"] == 2
    assert main["released_run_count"] == 1 and main["accepting"] is True

    components = blending_export.component_register(store)
    assert len(components) == 3
    primary = _by(components, "component_role", "primary")
    # Two primary rows exist (RCP-1 and draft RCP-2); the first is RCP-1's.
    assert primary["recipe_code"] == "RCP-1"
    assert primary["draw_count"] == 3 and primary["recorded_draw_count"] == 2
    assert primary["drawn_kg_total"] == 120.0 and primary["draw_cost_cents_total"] == 48000

    runs = blending_export.run_register(store)
    assert len(runs) == 3
    released = _by(runs, "run_code", "RUN-1")
    assert released["loss_kg"] == 2.0 and released["mean_marker_percent"] == 60.0
    assert released["cv_percent"] == 1.67 and released["standing_release_code"] == "REL-1"
    assert released["standing_release_expiry_date"] == "2026-11-21"
    pending = _by(runs, "run_code", "RUN-3")
    assert pending["loss_kg"] == "" and pending["mean_marker_percent"] == ""
    assert pending["cv_percent"] == "" and pending["standing_release_code"] == ""
    assert pending["started_date"] == "2026-05-31" and pending["completed_date"] == ""

    draws = blending_export.draw_register(store)
    assert len(draws) == 6
    recorded = [row for row in draws if row["recorded"]]
    assert [row["actual_proportion_percent"] for row in recorded] == [60.0, 40.0, 60.0, 40.0]
    assert all(row["within_tolerance"] is True for row in recorded)
    planned = [row for row in draws if not row["recorded"]]
    assert all(row["actual_proportion_percent"] == "" for row in planned)
    assert all(row["within_tolerance"] == "" and row["drawn_date"] == "" for row in planned)

    samples = blending_export.sample_register(store)
    assert len(samples) == 6
    first = _by(samples, "sample_code", "SMP-1-1")
    assert first["deviation_percent"] == 1.0 and first["verification_lag_days"] == 1
    assert first["passed"] is True and first["failure_reasons"] == ""

    releases = blending_export.release_register(store)
    assert len(releases) == 1
    assert releases[0]["validity_days"] == 180 and releases[0]["standing"] is True
    assert releases[0]["operator"] == "sam" and releases[0]["checked_by"] == "ben"

    summary = blending_export.export_summary(store)
    assert summary["recipes"] == 2 and summary["components"] == 3
    assert summary["runs"] == 3 and summary["draws"] == 6
    assert summary["samples"] == 6 and summary["releases"] == 1
    assert summary["planned_batch_kg_total"] == 250.0
    assert summary["output_kg_total"] == 195.0
    assert summary["run_fee_cents_total"] == 45000
    assert summary["drawn_kg_total"] == 200.0
    assert summary["draw_cost_cents_total"] == 72000
    assert summary["samples_by_verdict"] == {"pass": 6, "fail": 0}
    assert summary["releases_by_decision"] == {"release": 1, "quarantine": 0, "reject": 0}

    registers = (
        (recipes, blending_export.recipes_csv(store)),
        (components, blending_export.components_csv(store)),
        (runs, blending_export.runs_csv(store)),
        (draws, blending_export.draws_csv(store)),
        (samples, blending_export.samples_csv(store)),
        (releases, blending_export.releases_csv(store)),
    )
    for rows, csv_text in registers:
        header = csv_text.splitlines()[0]
        assert header == ",".join(rows[0].keys())
        assert len(csv_text.splitlines()) == len(rows) + 1
        assert all(value is not None for row in rows for value in row.values())


def test_history_traces_exact_numbers(store: Store) -> None:
    ids = _portfolio(store)
    recipe = blending_history.recipe_trace(store, ids["recipe"])
    assert recipe["denominators"] == {
        "runs": 3,
        "standing_decisions": 1,
        "superseded_decisions": 0,
    }
    assert recipe["released"] == 1 and recipe["release_percent_of_standing"] == 100.0
    assert recipe["output_kg_total"] == 195.0 and recipe["run_fee_cents_total"] == 45000
    assert len(recipe["timeline"]) == 25  # type: ignore[arg-type]
    assert recipe["timeline"][0]["date"] == "2026-05-20"  # type: ignore[index]
    assert "active variety_mixture" in str(recipe["reading"])

    component_id = blending.included_components(store, ids["recipe"])[0].id
    component = blending_history.component_trace(store, component_id)
    assert component["denominators"] == {"draws": 3, "recorded_draws": 2}
    assert component["drawn_kg_total"] == 120.0
    assert component["draw_cost_cents_total"] == 48000
    assert len(component["sibling_components"]) == 1  # type: ignore[arg-type]
    assert "60% of recipe RCP-1" in str(component["reading"])

    run = blending_history.run_trace(store, ids["run"])
    assert len(run["samples"]) == 3 and len(run["releases"]) == 1  # type: ignore[arg-type]
    assert len(run["timeline"]) == 12  # type: ignore[arg-type]
    assert run["release_blockers"] != []  # released: no longer blended
    assert "released for commercial_sowing under REL-1" in str(run["reading"])

    draw_id = blending.run_draws(store, ids["run"])[0].id
    draw = blending_history.draw_trace(store, draw_id)
    assert draw["is_current_round"] is True
    assert len(draw["sibling_draws"]) == 1  # type: ignore[arg-type]
    assert draw["standing_decision"] == "release"
    assert "counts toward completion" in str(draw["reading"])

    sample_id = blending.run_samples(store, ids["run"])[0].id
    sample = blending_history.sample_trace(store, sample_id)
    assert sample["carries_gate"] is True
    assert len(sample["sibling_samples"]) == 2  # type: ignore[arg-type]
    assert sample["homogeneity"]["cv_percent"] == 1.67  # type: ignore[index]

    release = blending_history.release_trace(store, ids["release"])
    assert release["validity_days"] == 180 and release["days_to_expiry"] == 173
    assert release["decision_age_days"] == 7 and release["operator"] == "sam"
    assert "173 day(s) of validity remain" in str(release["reading"])

    for trace in (
        blending_history.recipe_trace,
        blending_history.component_trace,
        blending_history.run_trace,
        blending_history.draw_trace,
        blending_history.sample_trace,
        blending_history.release_trace,
    ):
        with pytest.raises(NotFoundError):
            trace(store, 9999)


def test_scenarios_seasonal_and_recipe_briefing(store: Store) -> None:
    empty = blending_scenarios.worked_scenarios(store)
    ids = _portfolio(store)
    seeded = blending_scenarios.worked_scenarios(store)
    assert seeded == empty
    scenarios = seeded["scenarios"]
    assert seeded["scenario_count"] == 10 and len(scenarios) == 10  # type: ignore[arg-type]
    titles = [row["title"] for row in scenarios]  # type: ignore[index]
    assert len(set(titles)) == 10
    verdicts = [row["verdict"] for row in scenarios]  # type: ignore[index]
    assert verdicts == [
        "recorded",
        "refused",
        "allowed",
        "refused",
        "refused",
        "refused",
        "refused",
        "refused",
        "refused",
        "refused",
    ]
    assert scenarios[0]["blockers"] == []  # type: ignore[index]
    assert "8.33" in scenarios[4]["blockers"][0]  # type: ignore[index]
    assert len(scenarios[5]["blockers"]) == 2  # type: ignore[index]

    readiness = blending_scenarios.seasonal_readiness(store)
    assert readiness["window_start"] == "2026-07-01"
    assert readiness["window_end"] == "2026-07-31"
    assert readiness["window_days"] == 31
    assert readiness["ceilings"] == {
        "releasable_through_window": 0,
        "runs_owing_evidence": 2,
        "decision_throughput_proxy": 1,
    }
    assert readiness["pipeline_runs"] == 1 and readiness["ceiling_runs"] == 1
    assert readiness["limiting_ceiling"] == "decision_throughput_proxy"
    assert readiness["releases_valid_through_window"] == 1
    assert readiness["denominators"]["open_runs"] == 2  # type: ignore[index]
    assert readiness["denominators"]["decisions_trailing_30_days"] == 1  # type: ignore[index]

    briefing = blending_scenarios.recipe_briefing(store, ids["recipe"])
    assert briefing["status"] == "active" and briefing["runs"] == 3
    assert briefing["open_runs"] == 2 and briefing["awaiting_release_run_codes"] == []
    assert briefing["standing_decisions"] == 1
    assert briefing["release_percent_of_standing"] == 100.0
    assert briefing["output_kg_total"] == 195.0
    assert "still owe draws, samples" in str(briefing["reading"])

    draft = blending_scenarios.recipe_briefing(store, ids["draft"])
    assert draft["proportion_sum_percent"] == 60.0 and draft["runs"] == 0
    assert "draft species_mixture at 60%" in str(draft["reading"])
    assert draft["release_percent_of_standing"] is None
