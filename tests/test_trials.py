"""Field trials: lifecycle, observations, pollinator evidence."""

import pytest

from conftest import make_accession, make_taxon, run, run_json
from sementa import trial_reports, trials
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def plan(store: Store, accession_id: int, **overrides: object) -> trials.FieldTrial:
    values: dict[str, object] = dict(
        code="TRIAL-1",
        accession_id=accession_id,
        site_name="North Field",
        country="KE",
        season_year=2026,
    )
    values.update(overrides)
    return trials.plan_trial(store, **values)  # type: ignore[arg-type]


def test_trial_lifecycle_and_observations(store: Store, seeded_ids: dict[str, int]) -> None:
    trial = plan(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="nothing is growing"):
        trials.record_observation(
            store, trial.id, observation_date="2026-04-01", emergence_percent=80.0
        )
    with pytest.raises(RuleRefusedError, match="cannot move"):
        trials.transition_trial(store, trial.id, "harvested")
    trials.transition_trial(store, trial.id, "sown", event_date="2026-03-15")
    with pytest.raises(ValidationError, match="at least one metric"):
        trials.record_observation(store, trial.id, observation_date="2026-04-01")
    trials.record_observation(
        store,
        trial.id,
        observation_date="2026-04-01",
        emergence_percent=82.0,
        plant_count=240,
        observer="field team",
    )
    trials.transition_trial(store, trial.id, "growing", event_date="2026-04-20")
    trials.record_observation(
        store,
        trial.id,
        observation_date="2026-05-10",
        flowering_percent=60.0,
        pollinator_visits_per_hour=4.5,
        seed_set_percent=78.0,
    )
    harvested = trials.transition_trial(store, trial.id, "harvested", event_date="2026-05-30")
    assert harvested.harvest_date is not None
    summary = trials.trial_summary(store, trial.id)
    assert summary["observations"] == 2
    assert summary["mean_emergence_percent"] == 82.0
    assert summary["mean_pollinator_visits_per_hour"] == 4.5
    assert summary["pollinator_concern"] is False


def test_pollinator_concern_for_outcrosser(store: Store) -> None:
    taxon_id = make_taxon(
        store,
        genus="Helianthus",
        species="annuus",
        family="Asteraceae",
        mating_system="outcrossing",
    )
    accession_id = make_accession(
        store, taxon_id, None, number="ACC-SUN", acquisition_source="exchange"
    )
    trial = plan(store, accession_id, code="TRIAL-SUN")
    trials.transition_trial(store, trial.id, "sown", event_date="2026-03-01")
    trials.record_observation(
        store,
        trial.id,
        observation_date="2026-05-01",
        pollinator_visits_per_hour=0.4,
        seed_set_percent=31.0,
    )
    summary = trials.trial_summary(store, trial.id)
    assert summary["pollinator_concern"] is True
    report = trial_reports.pollinator_report(store)
    assert report["trials_measured"] == 1
    assert report["visits_seed_set_correlation"] is None
    assert len(report["low_visitation_outcrossers"]) == 1


def test_comparison_unobserved_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    first = plan(store, seeded_ids["accession"], code="TRIAL-A")
    second = plan(store, seeded_ids["accession"], code="TRIAL-B")
    for trial, seed_set in ((first, 55.0), (second, 81.0)):
        trials.transition_trial(store, trial.id, "sown", event_date="2026-03-01")
        trials.record_observation(
            store, trial.id, observation_date="2026-05-01", seed_set_percent=seed_set
        )
    ranked = trial_reports.season_comparison(store, season_year=2026)
    assert [row["code"] for row in ranked] == ["TRIAL-B", "TRIAL-A"]
    third = plan(store, seeded_ids["accession"], code="TRIAL-C")
    trials.transition_trial(store, third.id, "sown", event_date="2026-03-05")
    assert [row["code"] for row in trial_reports.unobserved_trials(store)] == ["TRIAL-C"]
    dashboard = trial_reports.trial_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["trials"] == 3
    with pytest.raises(RuleRefusedError, match="needs a reason"):
        trials.transition_trial(store, third.id, "failed")


def test_trial_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "trial", "dashboard") == 0
    code, payload = run_json(db, capsys, "trial", "pollinators")
    assert code == 0 and payload["trials_measured"] == 0
    assert run(db, "trial", "unobserved") == 0
    assert run(db, "trial", "history", "1") != 0
    assert run(db, "trial", "sites") == 0
    code, payload = run_json(
        db,
        capsys,
        "trial",
        "sowing-plan",
        "--target-plants-per-replicate",
        "50",
        "--expected-germination-percent",
        "80",
    )
    assert code == 0 and payload["seeds_per_replicate"] == 84


def test_pollinator_correlation_across_trials(store: Store, seeded_ids: dict[str, int]) -> None:
    for index, (visits, seed_set) in enumerate(((0.5, 30.0), (2.0, 55.0), (5.0, 85.0))):
        trial = plan(store, seeded_ids["accession"], code=f"TRIAL-P{index}")
        trials.transition_trial(store, trial.id, "sown", event_date="2026-03-01")
        trials.record_observation(
            store,
            trial.id,
            observation_date="2026-05-01",
            pollinator_visits_per_hour=visits,
            seed_set_percent=seed_set,
        )
    report = trial_reports.pollinator_report(store)
    assert report["trials_measured"] == 3
    correlation = report["visits_seed_set_correlation"]
    assert correlation is not None and float(str(correlation)) > 0.95


def test_accession_trial_history(store: Store, seeded_ids: dict[str, int]) -> None:
    for year, seed_set in ((2025, 61.0), (2026, 74.0)):
        trial = plan(store, seeded_ids["accession"], code=f"TRIAL-H{year}", season_year=year)
        trials.transition_trial(store, trial.id, "sown", event_date=f"{year}-03-01")
        trials.record_observation(
            store,
            trial.id,
            observation_date=f"{year}-05-01",
            seed_set_percent=seed_set,
        )
    history = trial_reports.accession_trial_history(store, seeded_ids["accession"])
    assert history["seasons_triallled"] == 2
    assert history["best_mean_seed_set_percent"] == 74.0
    assert history["mean_seed_set_across_trials"] == 67.5


def test_trial_design_fields_round_trip(store: Store, seeded_ids: dict[str, int]) -> None:
    trial = plan(
        store,
        seeded_ids["accession"],
        code="TRIAL-DESIGN",
        purpose="characterization",
        replicates=4,
        plot_size_m2=12.5,
        isolation="cage",
    )
    assert trial.purpose == "characterization"
    assert trial.replicates == 4
    assert trial.plot_size_m2 == 12.5
    assert trial.isolation == "cage"
    assert trial.status == "planned"
    assert trial.sowing_date is None
    listed = trials.list_trials(store, purpose="characterization")
    assert [row.code for row in listed] == ["TRIAL-DESIGN"]
    assert trials.list_trials(store, season_year=2026)[0].code == "TRIAL-DESIGN"


def test_yield_per_replicate(store: Store, seeded_ids: dict[str, int]) -> None:
    trial = plan(store, seeded_ids["accession"], code="TRIAL-YIELD", replicates=4)
    trials.transition_trial(store, trial.id, "sown", event_date="2026-03-01")
    trials.record_observation(store, trial.id, observation_date="2026-05-20", yield_grams=840.0)
    summary = trials.trial_summary(store, trial.id)
    assert summary["max_yield_grams"] == 840.0
    assert summary["yield_per_replicate_grams"] == 210.0


def test_site_comparison(store: Store, seeded_ids: dict[str, int]) -> None:
    for site, seed_set in (("North Field", 80.0), ("Dry Plot", 45.0)):
        trial = plan(
            store,
            seeded_ids["accession"],
            code=f"TRIAL-{site.split()[0].upper()}",
            site_name=site,
        )
        trials.transition_trial(store, trial.id, "sown", event_date="2026-03-01")
        trials.record_observation(
            store,
            trial.id,
            observation_date="2026-05-01",
            emergence_percent=90.0,
            seed_set_percent=seed_set,
            yield_grams=500.0,
        )
    sites = trial_reports.site_comparison(store)
    assert [row["site_name"] for row in sites] == ["North Field", "Dry Plot"]
    assert sites[0]["mean_seed_set_percent"] == 80.0
    assert sites[0]["seasons"] == 1
    assert sites[1]["best_yield_grams"] == 500.0


def test_sowing_plan_arithmetic() -> None:
    plan = trials.sowing_plan(
        target_plants_per_replicate=50,
        replicates=4,
        expected_germination_percent=80.0,
        expected_emergence_percent=90.0,
        safety_margin_percent=20.0,
    )
    # Establishment 72%; 50 / 0.72 = 69.44, +20% margin = 83.33 -> 84.
    assert plan["establishment_rate_percent"] == 72.0
    assert plan["seeds_per_replicate"] == 84
    assert plan["total_seeds_to_sow"] == 336
    assert plan["expected_plants_total"] == 200
    perfect = trials.sowing_plan(
        target_plants_per_replicate=30,
        replicates=2,
        expected_germination_percent=100.0,
        expected_emergence_percent=100.0,
        safety_margin_percent=0.0,
    )
    assert perfect["seeds_per_replicate"] == 30
    assert perfect["total_seeds_to_sow"] == 60


def test_sowing_plan_refuses_impossible_expectations() -> None:
    with pytest.raises(Exception, match="expected_germination_percent"):
        trials.sowing_plan(
            target_plants_per_replicate=10,
            replicates=1,
            expected_germination_percent=0.0,
        )
    with pytest.raises(Exception, match="target_plants_per_replicate"):
        trials.sowing_plan(
            target_plants_per_replicate=0,
            replicates=1,
            expected_germination_percent=90.0,
        )
