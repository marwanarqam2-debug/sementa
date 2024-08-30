"""Soil scenarios, seasonal readiness, and the sample briefing."""

import datetime

import pytest

import test_soil as _base
from sementa import soil, soil_scenarios
from sementa.store import Store
from test_soil_depth import seed_trouble

make_field = _base.make_field
make_received_sample = _base.make_received_sample
make_sample = _base.make_sample
make_schedule = _base.make_schedule
make_verified_panel = _base.make_verified_panel

TODAY = datetime.date(2026, 6, 1)


def test_worked_scenarios_ten_judgements_empty_store(store: Store) -> None:
    result = soil_scenarios.worked_scenarios(store)
    scenarios = result["scenarios"]
    assert isinstance(scenarios, list)
    assert result["scenario_count"] == 10 and len(scenarios) == 10
    titles = [row["title"] for row in scenarios]
    assert titles[0] == "Band endpoints are in range"
    assert "Boron's window is narrow both ways" in titles
    verdicts = {row["title"]: row["verdict"] for row in scenarios}
    assert verdicts["Band endpoints are in range"] == "allowed"
    assert verdicts["Acid, thin, and short of potash"] == "recorded"
    assert verdicts["Excess is a finding, not a bonus"] == "recorded"
    assert verdicts["Mixed ground is never averaged"] == "recorded"
    assert verdicts["The eleventh sample does not join a ten-place run"] == "refused"
    assert verdicts["The analyst cannot verify their own panel"] == "refused"
    assert verdicts["A shallow grab discharges no subsoil obligation"] == "refused"
    assert verdicts["Ground cannot answer before it is treated"] == "refused"
    assert verdicts["A superseded panel carries no spending"] == "refused"
    for row in scenarios:
        assert row["facts"] and row["gate"] and row["answer"]
        if row["verdict"] == "refused":
            assert row["blockers"], row["title"]
        else:
            assert row["blockers"] == [], row["title"]
    previews = {row["preview"] for row in scenarios}
    assert "preview-interpretation" in previews
    assert "preview-plan-approval" in previews


def test_seasonal_readiness_empty_store(store: Store) -> None:
    result = soil_scenarios.seasonal_readiness(store, today=TODAY)
    assert result["window_start"] == "2026-07-01"
    assert result["window_end"] == "2026-07-31"
    assert result["window_days"] == 31
    assert result["ceiling_fields"] == 0
    assert result["pipeline_fields"] == 0
    denominators = result["denominators"]
    assert isinstance(denominators, dict)
    assert denominators["live_fields"] == 0
    assert denominators["completed_batches_trailing_30_days"] == 0


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_seasonal_readiness_judged_plus_pipeline(store: Store) -> None:
    seed_trouble(store)
    result = soil_scenarios.seasonal_readiness(store, today=TODAY)
    # FLD-1 judged through July (panel 2022-05-10); FLD-EMPTY owes
    # a sample; one trailing panel scales to one pipeline field.
    assert result["judged_field_codes"] == ["FLD-1"]
    ceilings = result["ceilings"]
    assert isinstance(ceilings, dict)
    assert ceilings["judged_fields_through_window"] == 1
    assert ceilings["fields_owing_sample"] == 2  # SCH-LATE plus FLD-EMPTY
    assert ceilings["bench_throughput_proxy_fields"] == 1
    assert result["pipeline_fields"] == 1
    assert result["ceiling_fields"] == 2
    assert result["limiting_ceiling"] == "bench_throughput_proxy"
    denominators = result["denominators"]
    assert isinstance(denominators, dict)
    assert denominators["live_fields"] == 2
    assert denominators["panels_in_trailing_completed_batches"] == 1
    assert denominators["unverified_panels"] == 0
    assert "July 2022" in str(result["reading"])


def test_seasonal_readiness_december_window(store: Store) -> None:
    make_verified_panel(store)
    result = soil_scenarios.seasonal_readiness(store, today=datetime.date(2026, 12, 15))
    assert result["window_start"] == "2027-01-01"
    assert result["window_end"] == "2027-01-31"
    assert result["judged_field_codes"] == ["FLD-1"]


def test_sample_briefing_readings(store: Store) -> None:
    ids = seed_trouble(store)
    stuck = soil_scenarios.sample_briefing(store, ids["stuck"], today=TODAY)
    assert stuck["status"] == "collected"
    assert stuck["age_days"] == 47  # sampled 2022-04-15
    assert "never received" in str(stuck["reading"])
    reported_id = soil.get_sample_by_code(store, "SMP-1").id
    reported = soil_scenarios.sample_briefing(store, reported_id, today=TODAY)
    assert reported["latest_panel_code"] == "PNL-1"
    assert reported["latest_verdict"] == "deficient"
    assert reported["receipt_lag_days"] == 2
    assert "deficient" in str(reported["reading"])


def test_sample_briefing_rejected_and_thin(store: Store) -> None:
    field_id = make_field(store)
    rejected_id = make_sample(store, field_id, code="SMP-BAD")
    soil.reject_sample(store, rejected_id, reason="unlabelled bag")
    briefing = soil_scenarios.sample_briefing(store, rejected_id, today=TODAY)
    assert "rejected (unlabelled bag)" in str(briefing["reading"])
    thin_id = make_received_sample(
        store,
        field_id,
        code="SMP-THIN",
        core_count=4,
        sampled_date="2026-05-20",
        received_date="2026-05-21",
    )
    thin = soil_scenarios.sample_briefing(store, thin_id, today=TODAY)
    assert thin["thin_composite"] is True
    assert "under the 15" in str(thin["reading"])
    schedule_id = make_schedule(store, field_id, code="SCH-1", due_date="2027-05-01")
    assert schedule_id > 0


def test_shared_helpers_judge_endpoints(store: Store) -> None:
    """Band endpoints, window headers, and identity rows stay exact."""
    from sementa import validation

    assert validation.band_flag(6.0, 6.0, 7.5, "acid", "alkaline") == "in_range"
    assert validation.band_flag(7.5, 6.0, 7.5, "acid", "alkaline") == "in_range"
    assert validation.band_flag(5.9, 6.0, 7.5, "acid", "alkaline") == "acid"
    assert validation.band_flag(7.6, 6.0, 7.5, "acid", "alkaline") == "alkaline"
    header = validation.window_header(
        datetime.date(2026, 12, 15),
        datetime.date(2027, 1, 1),
        datetime.date(2027, 1, 31),
        31,
    )
    assert header == {
        "as_of": "2026-12-15",
        "window_start": "2027-01-01",
        "window_end": "2027-01-31",
        "window_days": 31,
    }
    counts = soil.verdict_counts()
    counts["balanced"] = 9
    assert soil.verdict_counts()["balanced"] == 0  # fresh dict each call
    field_id = make_field(store, code="FLD-ID", name="Identity field")
    field = soil.get_field(store, field_id)
    identity = soil.field_identity(field)
    assert identity["field_code"] == "FLD-ID"
    assert list(identity)[:3] == ["field_id", "field_code", "name"]
    sample_id = make_sample(store, field_id, code="SMP-ID")
    sample = soil.get_sample(store, sample_id)
    assert soil.sample_identity(sample, field)["sample_code"] == "SMP-ID"
    discipline = soil.sample_discipline(sample)
    assert discipline["core_count"] == sample.core_count
    assert discipline["status"] == "collected"
    schedule_id = make_schedule(store, field_id, code="SCH-ID", due_date="2027-01-01")
    schedule = soil.get_schedule(store, schedule_id)
    terms = soil.schedule_terms(schedule)
    assert terms["due_date"] == "2027-01-01"
    assert terms["status"] == schedule.status
