"""Climate analysis depth: dose response, profiles, guidance, quality.

Split from test_climate.py, which keeps protocols, runs, scoring,
and the CLI; this file carries the analysis and guidance suites so
neither file outgrows a reader.
"""


from conftest import TODAY, make_accession
from sementa import climate_analysis, site_environment
from sementa.store import Store
from test_climate import (
    accession_id,
    finish,
    growing_run,
    make_protocol,
    make_salinity_protocol,
    plan,
    protocol_id,
    score_pair,
    scored_run,
    second_accession,
)

__all__ = ["accession_id", "protocol_id"]


def test_dose_response_slope_and_crossing(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    for code, intensity, pairs in (
        ("RUN-LOW", 25.0, [(95.0, 70.0), (95.0, 70.0)]),
        ("RUN-MID", 40.0, [(80.0, 70.0), (80.0, 70.0)]),
        ("RUN-HIGH", 55.0, [(65.0, 70.0), (65.0, 70.0)]),
    ):
        run_id = growing_run(store, protocol_id, accession_id, code, applied_intensity=intensity)
        score_pair(store, run_id, pairs)
        finish(store, run_id)
    response = climate_analysis.dose_response(store, accession_id, "drought")
    assert response["fitted"] is True
    assert response["scored_runs"] == 3
    assert float(str(response["slope_per_unit"])) == -1.0
    assert response["sensitive_crossing_intensity"] == 60.0
    assert response["crossing_within_fitted_range"] is False
    assert "extrapolation" in str(response["interpretation"])
    single = climate_analysis.dose_response(store, accession_id, "frost")
    assert single["fitted"] is False
    assert "two intensities" in str(single["reason"])


def test_accession_climate_profile_and_discrimination(
    store: Store, seeded_ids: dict[str, int], accession_id: int
) -> None:
    drought_id = make_protocol(store)
    salinity_id = make_salinity_protocol(store)
    scored_run(store, drought_id, accession_id, "RUN-D", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, salinity_id, accession_id, "RUN-S", [(50.0, 70.0), (50.0, 70.0)])
    profile = climate_analysis.accession_climate_profile(store, accession_id)
    assert profile["stresses_screened"] == 2
    assert profile["stresses_tolerant"] == 1
    assert profile["stresses_sensitive"] == 1
    assert profile["weakest_stress"] == "salinity"
    assert profile["classification"] == "stress_specific"
    other_id = second_accession(store, seeded_ids)
    empty = climate_analysis.accession_climate_profile(store, other_id)
    assert empty["classification"] == "unscreened"
    assert empty["weakest_stress"] is None
    discrimination = climate_analysis.protocol_discrimination(store)
    assert {row["protocol_code"] for row in discrimination} == {"DRT-40", "SAL-8"}
    assert all(row["accessions_screened"] == 1 for row in discrimination)


def test_trait_contributions(store: Store, seeded_ids: dict[str, int], protocol_id: int) -> None:
    run_id = growing_run(store, protocol_id, seeded_ids["accession"])
    score_pair(store, run_id, [(90.0, 70.0), (90.0, 70.0)], trait="survival")
    score_pair(store, run_id, [(50.0, 70.0), (50.0, 70.0)], trait="biomass")
    finish(store, run_id)
    contributions = climate_analysis.trait_contributions(store, run_id)
    assert contributions["strongest_trait"] == "survival"
    assert contributions["weakest_trait"] == "biomass"
    assert contributions["trait_spread"] == 40.0
    by_trait = {row["trait"]: row for row in contributions["traits"]}  # type: ignore[union-attr]
    assert by_trait["survival"]["mean_contribution"] == 120.0
    assert by_trait["biomass"]["band"] == "sensitive"


def test_screening_priorities_and_breadth(
    store: Store, seeded_ids: dict[str, int], accession_id: int
) -> None:
    drought_id = make_protocol(store)
    salinity_id = make_salinity_protocol(store)
    scored_run(store, drought_id, accession_id, "RUN-D1", [(90.0, 70.0), (90.0, 70.0)])
    scored_run(store, drought_id, accession_id, "RUN-D2", [(50.0, 70.0), (50.0, 70.0)])
    scored_run(store, salinity_id, accession_id, "RUN-S1", [(90.0, 70.0), (90.0, 70.0)])
    priorities = climate_analysis.screening_priorities(store)
    kinds = [row["kind"] for row in priorities]
    assert "unrepeatable_result" in kinds
    unrepeatable = next(row for row in priorities if row["kind"] == "unrepeatable_result")
    assert unrepeatable["stress_type"] == "drought"
    assert "decides which number" in str(unrepeatable["reason"])
    board = climate_analysis.stress_breadth_leaderboard(store)
    assert len(board) == 1
    assert board[0]["accession_number"] == "ACC-0001"
    assert board[0]["stresses_screened"] == 2
    assert board[0]["weakest_stress"] == "drought"
    assert climate_analysis.stress_breadth_leaderboard(store, minimum_stresses=3) == []


def test_target_environment_match(
    store: Store, seeded_ids: dict[str, int], protocol_id: int, accession_id: int
) -> None:
    for code, intensity, value in (
        ("RUN-LOW", 25.0, 95.0),
        ("RUN-HIGH", 55.0, 65.0),
    ):
        run_id = growing_run(store, protocol_id, accession_id, code, applied_intensity=intensity)
        score_pair(store, run_id, [(value, 70.0), (value, 70.0)])
        finish(store, run_id)
    other_id = second_accession(store, seeded_ids)
    scored_run(store, protocol_id, other_id, "RUN-OTHER", [(90.0, 70.0), (90.0, 70.0)])
    matches = climate_analysis.target_environment_match(store, "drought", 40.0)
    assert len(matches) == 2
    by_number = {row["accession_number"]: row for row in matches}
    fitted = by_number["ACC-0001"]
    assert fitted["evidence"] == "dose_response"
    assert fitted["predicted_tolerance_index"] == 110.0
    assert fitted["predicted_band"] == "tolerant"
    assert fitted["extrapolation"] is False
    single = by_number["ACC-0002"]
    assert single["evidence"] == "single_intensity_mean"
    assert single["predicted_tolerance_index"] == 120.0
    far = climate_analysis.target_environment_match(store, "drought", 80.0)
    far_fitted = next(row for row in far if row["accession_number"] == "ACC-0001")
    assert far_fitted["extrapolation"] is True
    assert far_fitted["predicted_band"] == "sensitive"


def test_climate_briefings(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_briefing

    card = climate_briefing.protocol_card(store, protocol_id)
    assert card.startswith("PROTOCOL DRT-40 -- Drought at 40 percent field capacity")
    assert "Stress drought at 40 percent field capacity" in card
    assert "higher scores are healthier" in card
    assert "Tolerance bands: 110+ tolerant" in card
    run_id = scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    briefing = climate_briefing.run_briefing(store, run_id)
    assert "RUN RUN-1 -- drought screening of ACC-0001" in briefing
    assert "Tolerance index 115 (tolerant)" in briefing
    assert "survival: contribution 115" in briefing
    summary = climate_briefing.accession_briefing(store, accession_id)
    assert "ACCESSION ACC-0001 -- climate screening summary" in summary
    assert "drought: mean index 115 (tolerant" in summary
    assert "salinity: never screened" in summary
    other_id = second_accession(store, seeded_ids)
    empty = climate_briefing.accession_briefing(store, other_id)
    assert "No climate evidence yet" in empty


def test_climate_analogues_and_inference(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_analogue

    neighbour_id = second_accession(store, seeded_ids)
    far_id = make_accession(
        store, seeded_ids["taxon"], None, number="ACC-0003", acquisition_source="exchange"
    )
    for target, rainfall, aridity, max_temp in (
        (accession_id, 420.0, 0.32, 36.0),
        (neighbour_id, 450.0, 0.35, 35.0),
        (far_id, 2400.0, 1.40, 24.0),
    ):
        site_environment.record_profile(
            store,
            accession_id=target,
            annual_rainfall_mm=rainfall,
            aridity_index=aridity,
            max_temp_c=max_temp,
            soil_type="sand",
        )
    analogues = climate_analogue.climate_analogues(store, accession_id)
    assert analogues["profiled"] is True
    rows = analogues["analogues"]
    assert rows[0]["accession_number"] == "ACC-0002"  # type: ignore[index]
    assert rows[0]["similarity"] == "close"  # type: ignore[index]
    assert rows[-1]["accession_number"] == "ACC-0003"  # type: ignore[index]
    scored_run(store, protocol_id, neighbour_id, "RUN-N", [(90.0, 70.0), (90.0, 70.0)])
    inferred = climate_analogue.inferred_tolerance(store, accession_id, "drought")
    assert inferred["basis"] == "analogue_inference"
    assert inferred["inferred_tolerance_index"] == 120.0
    assert inferred["contributing_accessions"] == ["ACC-0002"]
    direct = climate_analogue.inferred_tolerance(store, neighbour_id, "drought")
    assert direct["basis"] == "direct_evidence"
    missing = climate_analogue.inferred_tolerance(store, accession_id, "frost")
    assert missing["basis"] == "no_evidence"


def test_bench_calendar_and_capacity(
    store: Store, protocol_id: int, accession_id: int, seeded_ids: dict[str, int]
) -> None:
    from sementa import climate_planning

    plan(store, protocol_id, accession_id, "RUN-PLAN", planned_date="2026-06-01")
    growing_run(store, protocol_id, second_accession(store, seeded_ids), "RUN-GROW")
    calendar = climate_planning.bench_calendar(store, weeks=6, today=TODAY)
    assert len(calendar) == 6
    assert calendar[0]["week_start"] == "2026-06-01"
    assert calendar[0]["replicate_plots"] == 4
    assert sorted(calendar[0]["runs_active"]) == ["RUN-GROW", "RUN-PLAN"]  # type: ignore[arg-type]
    assert calendar[0]["stresses"] == ["drought"]
    check = climate_planning.capacity_check(store, bench_capacity=3, today=TODAY)
    assert check["verdict"] == "over_capacity"
    assert check["peak_demand"] == 4
    assert check["overloaded_weeks"][0]["excess_plots"] == 1  # type: ignore[index]
    roomy = climate_planning.capacity_check(store, bench_capacity=40, today=TODAY)
    assert roomy["verdict"] == "within_capacity"
    assert roomy["utilisation_at_peak_percent"] == 10.0
    season = climate_planning.season_summary(store, today=TODAY)
    assert season["total_runs"] == 2
    assert season["total_scored"] == 0
    advice = climate_planning.sowing_recommendations(store, bench_capacity=3, today=TODAY)
    assert advice[0].startswith("Delay sowing")
