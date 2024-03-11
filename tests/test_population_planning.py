"""Population planning suites split from test_population.

Capture plans, recollection urgency, feasibility, briefings, and
supplementation ask planning questions of the same populations the
census suite builds; helpers live in test_population; the two population fixtures
are restated here because pytest registers fixtures per module.
"""

import pytest

from conftest import run_json_line, run_ok_line
from sementa import population, population_genetics, population_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_population import (
    census,
    make_population,
    seed_declining,
    snapshot,
)


@pytest.fixture()
def population_id(store: Store, seeded_ids: dict[str, int]) -> int:
    """One established population for the planning suites."""
    return make_population(store, seeded_ids["accession"])


@pytest.fixture()
def declining_id(store: Store, seeded_ids: dict[str, int]) -> int:
    """The declining census/allele history, seeded identically."""
    return seed_declining(store, seeded_ids["accession"])


def test_allele_capture_plan() -> None:
    plan = population_genetics.allele_capture_plan()
    assert plan["gametes_needed"] == 59
    assert plan["mothers_needed"] == 10
    assert plan["seeds_total"] == 200
    assert float(str(plan["capture_probability"])) >= 0.95
    rare = population_genetics.allele_capture_plan(allele_frequency=0.01)
    assert int(str(rare["gametes_needed"])) > 290
    common = population_genetics.allele_capture_plan(allele_frequency=0.2, confidence=0.9)
    assert int(str(common["mothers_needed"])) < 10
    with pytest.raises(ValidationError, match="allele_frequency"):
        population_genetics.allele_capture_plan(allele_frequency=0.9)
    with pytest.raises(ValidationError, match="confidence"):
        population_genetics.allele_capture_plan(confidence=0.2)


def test_recollection_urgency(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_declining(store, seeded_ids["accession"])
    stable_id = make_population(store, seeded_ids["accession"], "POP-STABLE")
    census(store, stable_id, "2016-04-15", 300, 200)
    census(store, stable_id, "2026-04-15", 320, 210)
    rows = population_reports.recollection_urgency(store)
    assert rows[0]["population_code"] == "POP-1"
    assert rows[0]["recommendation"] == "recollect_now"
    reasons = " ".join(rows[0]["reasons"])  # type: ignore[arg-type]
    assert "steep decline" in reasons
    assert "below target" in reasons
    assert "allele(s) lost" in reasons
    assert rows[0]["capture_plan"]["mothers_needed"] == 10  # type: ignore[index]
    assert rows[1]["recommendation"] == "monitor"
    assert rows[1]["urgency_score"] == 0


def test_collection_feasibility(store: Store, population_id: int) -> None:
    unknown = population_genetics.collection_feasibility(store, population_id)
    assert unknown["feasible"] is False
    assert "no census" in str(unknown["binding_constraint"])
    census(store, population_id, "2026-04-15", 120, 40, seedling_count=1500)
    feasible = population_genetics.collection_feasibility(store, population_id)
    assert feasible["feasible"] is True
    assert feasible["mothers_needed"] == 10
    assert feasible["mothers_available"] == 40
    assert feasible["mother_share_percent"] == 25.0
    assert feasible["harvest_cap_seeds"] == 300
    capped = population_genetics.collection_feasibility(
        store, population_id, max_harvest_share_percent=10.0
    )
    assert capped["feasible"] is False
    assert "harvest cap" in str(capped["binding_constraint"])
    rare = population_genetics.collection_feasibility(store, population_id, allele_frequency=0.01)
    assert rare["feasible"] is False
    assert "mothers but only" in str(rare["binding_constraint"])
    census(store, population_id, "2026-05-15", 30, 0)
    barren = population_genetics.collection_feasibility(store, population_id)
    assert barren["feasible"] is False
    assert "no flowering" in str(barren["binding_constraint"])
    with pytest.raises(ValidationError, match="max_harvest_share"):
        population_genetics.collection_feasibility(
            store, population_id, max_harvest_share_percent=0.0
        )


def test_heterozygosity_trend_regression(
    store: Store, seeded_ids: dict[str, int], declining_id: int
) -> None:
    population_id = declining_id
    trend = population_genetics.heterozygosity_trend(store, population_id)
    assert trend["samplings"] == 2
    assert trend["mean_heterozygosity_first"] == 0.62
    assert trend["mean_heterozygosity_latest"] == 0.32
    assert float(str(trend["slope_per_year"])) < -0.025
    assert float(str(trend["fitted_change"])) < -0.25
    assert trend["trend"] == "losing_diversity"
    fresh_id = make_population(store, seeded_ids["accession"], "POP-FRESH")
    assert population_genetics.heterozygosity_trend(store, fresh_id)["trend"] == "insufficient_data"
    snapshot(store, fresh_id, "2020-05-01", "EST-1", "a", 0.5)
    snapshot(store, fresh_id, "2020-05-01", "EST-1", "b", 0.5)
    snapshot(store, fresh_id, "2025-05-01", "EST-1", "a", 0.55)
    snapshot(store, fresh_id, "2025-05-01", "EST-1", "b", 0.45)
    stable = population_genetics.heterozygosity_trend(store, fresh_id)
    assert stable["trend"] == "stable"


def test_field_briefing(store: Store, seeded_ids: dict[str, int], declining_id: int) -> None:
    population_id = declining_id
    briefing = population_genetics.field_briefing(store, population_id)
    assert briefing.startswith("POPULATION POP-1 -- Simien foothills")
    assert "Accession ACC-0001" in briefing
    assert "Last census 2022-04-15: 120 plants, 40 flowering" in briefing
    assert "Trend steep_decline" in briefing
    assert "Breeding plants 40 against target 50 (shortfall 10)" in briefing
    assert "Heterozygosity 0.62 -> 0.32 (losing_diversity" in briefing
    assert "Capture plan: 10 mothers, 200 seeds" in briefing
    fresh_id = make_population(store, seeded_ids["accession"], "POP-FRESH")
    fresh = population_genetics.field_briefing(store, fresh_id)
    assert "No census recorded yet" in fresh
    assert "not feasible" in fresh


def test_temporal_effective_size(
    store: Store, seeded_ids: dict[str, int], declining_id: int
) -> None:
    population_id = declining_id
    estimate = population_genetics.temporal_effective_size(store, population_id)
    assert estimate["estimated"] is True
    assert estimate["alleles_compared"] == 3
    assert estimate["generations_between"] == 10.0
    ne = float(str(estimate["effective_population_size"]))
    assert 5 < ne < 60
    assert "inbreeding" in str(estimate["interpretation"]) or "50 bound" in str(
        estimate["interpretation"]
    )
    perennial = population_genetics.temporal_effective_size(
        store, population_id, generation_years=5.0
    )
    assert perennial["generations_between"] == 2.0
    assert float(str(perennial["effective_population_size"])) < ne
    fresh_id = make_population(store, seeded_ids["accession"], "POP-FRESH")
    missing = population_genetics.temporal_effective_size(store, fresh_id)
    assert missing["estimated"] is False
    snapshot(store, fresh_id, "2020-05-01", "EST-1", "a", 1.0)
    snapshot(store, fresh_id, "2025-05-01", "EST-1", "a", 1.0)
    fixed = population_genetics.temporal_effective_size(store, fresh_id)
    assert fixed["estimated"] is False
    assert "fixed" in str(fixed["reason"])
    with pytest.raises(ValidationError, match="generation_years"):
        population_genetics.temporal_effective_size(store, population_id, generation_years=0.0)


def test_active_populations_and_briefing_cli(
    store: Store, seeded_ids: dict[str, int], db: str, capsys: pytest.CaptureFixture[str]
) -> None:
    active_id = make_population(store, seeded_ids["accession"], "POP-ACTIVE")
    paused_id = make_population(store, seeded_ids["accession"], "POP-PAUSED")
    population.set_population_status(store, paused_id, status="paused", reason="access")
    assert [row.id for row in population.active_populations(store)] == [active_id]
    run_ok_line(
        db,
        f"population establish --code POP-CLI --accession-id {seeded_ids['accession']}"
        " --site-name Simien --established-date 2016-04-01",
    )
    code, payload = run_json_line(db, capsys, "population briefing 3")
    assert code == 0
    assert "POPULATION POP-CLI" in str(payload)
    code, payload = run_json_line(db, capsys, "population capture-plan")
    assert payload["mothers_needed"] == 10  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population feasibility 3")
    assert payload["feasible"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population ne 3")
    assert payload["estimated"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population he-trend 3")
    assert payload["trend"] == "insufficient_data"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population recollect")
    assert payload[0]["recommendation"] == "monitor"  # type: ignore[index]


def test_sampling_design_follows_evidence(
    store: Store, seeded_ids: dict[str, int], declining_id: int
) -> None:
    design = population_genetics.sampling_design(store, declining_id)
    assert design["purpose"] == "confirm allele loss"
    assert design["individuals_recommended"] == 40
    assert "capped at 40 flowering" in str(design["reasoning"])
    fresh_id = make_population(store, seeded_ids["accession"], "POP-FRESH")
    baseline = population_genetics.sampling_design(store, fresh_id)
    assert baseline["purpose"] == "baseline survey"
    assert baseline["loci_recommended"] == 20
    stable_id = make_population(store, seeded_ids["accession"], "POP-STABLE")
    census(store, stable_id, "2026-04-15", 300, 200)
    snapshot(store, stable_id, "2020-05-01", "EST-1", "a", 0.5)
    snapshot(store, stable_id, "2025-05-01", "EST-1", "a", 0.52)
    routine = population_genetics.sampling_design(store, stable_id)
    assert routine["purpose"] == "routine resampling"
    assert routine["individuals_recommended"] == 40


def test_trend_method_comparability(store: Store, population_id: int) -> None:
    census(store, population_id, "2016-04-15", 400, 240)
    census(store, population_id, "2026-04-15", 200, 100, method="estimate")
    trend = population_reports.population_trend(store, population_id)
    assert trend["methods_used"] == ["estimate", "full_count"]
    assert trend["method_comparable"] is False
    assert "indicative" in str(trend["comparability_note"])
    other_id = make_population(store, 1, "POP-TRANSECT")
    census(store, other_id, "2016-04-15", 400, 240, method="transect")
    census(store, other_id, "2026-04-15", 380, 220, method="transect")
    comparable = population_reports.population_trend(store, other_id)
    assert comparable["method_comparable"] is True
    assert "like-for-like" in str(comparable["comparability_note"])


def test_briefing_coordinates_and_notes(store: Store, seeded_ids: dict[str, int]) -> None:
    population_id = population.establish_population(
        store,
        code="POP-COORD",
        accession_id=seeded_ids["accession"],
        site_name="Bale highlands",
        established_date="2016-04-01",
        country="ET",
        latitude=6.75,
        longitude=39.75,
        notes="grazing pressure rising",
    ).id
    briefing = population_genetics.field_briefing(store, population_id)
    assert "Country ET" in briefing
    assert "Coordinates 6.75000, 39.75000" in briefing
    assert "Notes: grazing pressure rising" in briefing
    assert "Trend insufficient_data" in briefing


def test_capture_plan_confidence_curve() -> None:
    ninety = population_genetics.allele_capture_plan(confidence=0.90)
    ninety_five = population_genetics.allele_capture_plan(confidence=0.95)
    ninety_nine = population_genetics.allele_capture_plan(confidence=0.99)
    assert ninety["gametes_needed"] < ninety_five["gametes_needed"]  # type: ignore[operator]
    assert ninety_five["gametes_needed"] < ninety_nine["gametes_needed"]  # type: ignore[operator]
    rare = population_genetics.allele_capture_plan(allele_frequency=0.01)
    assert rare["mothers_needed"] > ninety_five["mothers_needed"]  # type: ignore[operator]
    common = population_genetics.allele_capture_plan(allele_frequency=0.20)
    assert common["seeds_total"] < ninety_five["seeds_total"]  # type: ignore[operator]


def test_breeding_target_generations_to_lose_diversity(store: Store, declining_id: int) -> None:
    breeding = population.breeding_assessment(store, declining_id)
    assert breeding["breeding_plants"] == 40
    assert breeding["inbreeding_increment_percent_per_generation"] == 1.25
    generations = float(str(breeding["generations_to_lose_10_percent_heterozygosity"]))
    assert 8.0 < generations < 9.0
    assert breeding["meets_target"] is False
    assert breeding["shortfall"] == 10


def test_supplementation_assessment(
    store: Store, seeded_ids: dict[str, int], declining_id: int
) -> None:
    verdict = population_reports.supplementation_assessment(store, declining_id)
    assert verdict["verdict"] == "supplement_now"
    assert verdict["demographic_shortfall"] is True
    assert verdict["diversity_eroding"] is True
    assert int(str(verdict["alleles_lost"])) >= 1
    healthy_id = make_population(store, seeded_ids["accession"], "POP-HEALTHY")
    census(store, healthy_id, "2026-04-15", 500, 300)
    healthy = population_reports.supplementation_assessment(store, healthy_id)
    assert healthy["verdict"] == "no_supplementation"
    assert "swamping" in str(healthy["rationale"])
    paused_id = make_population(store, seeded_ids["accession"], "POP-RESTING")
    population.set_population_status(store, paused_id, status="paused", reason="access")
    resting = population_reports.supplementation_assessment(store, paused_id)
    assert resting["verdict"] == "not_active"


def test_supplementation_prepare_branch(store: Store, seeded_ids: dict[str, int]) -> None:
    shrinking_id = make_population(store, seeded_ids["accession"], "POP-SHRINKING")
    census(store, shrinking_id, "2016-04-15", 400, 240)
    census(store, shrinking_id, "2026-04-15", 90, 30)
    verdict = population_reports.supplementation_assessment(store, shrinking_id)
    assert verdict["verdict"] == "prepare_supplementation"
    assert verdict["census_trend"] == "steep_decline"
    assert verdict["heterozygosity_trend"] == "insufficient_data"
    assert verdict["breeding_plants"] == 30
