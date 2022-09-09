"""Origin-environment profiles, envelopes, similarity, climate match."""

import pytest

from conftest import make_accession, make_mission, run, run_json
from sementa import site_environment as env
from sementa.errors import ConflictError, NotFoundError, ValidationError
from sementa.mission_sites import add_site
from sementa.store import Store

HIGHLAND = dict(
    elevation_m=2400.0,
    annual_rainfall_mm=900.0,
    mean_temp_c=16.0,
    min_temp_c=4.0,
    max_temp_c=26.0,
    frost_days=20,
    soil_ph=6.2,
    aridity_index=0.65,
)


def test_record_and_read_profile(store: Store, seeded_ids: dict[str, int]) -> None:
    profile = env.record_profile(
        store,
        accession_id=seeded_ids["accession"],
        soil_type="clay_loam",
        land_use="cropland",
        recorded_date="2026-05-01",
        **HIGHLAND,
    )
    assert profile.completeness_percent == 100.0
    assert env.profile_for(store, accession_id=seeded_ids["accession"]).id == profile.id
    with pytest.raises(ConflictError, match="already has"):
        env.record_profile(store, accession_id=seeded_ids["accession"], elevation_m=10.0)
    with pytest.raises(NotFoundError):
        env.profile_for(store, mission_site_id=99)


def test_profile_validation(store: Store, seeded_ids: dict[str, int]) -> None:
    accession = seeded_ids["accession"]
    with pytest.raises(ValidationError, match="exactly one"):
        env.record_profile(store, elevation_m=100.0)
    with pytest.raises(ValidationError, match="exactly one"):
        env.record_profile(store, accession_id=accession, mission_site_id=1)
    with pytest.raises(ValidationError, match="unknown environment metric"):
        env.record_profile(store, accession_id=accession, humidity=50.0)
    with pytest.raises(ValidationError):
        env.record_profile(store, accession_id=accession, annual_rainfall_mm=90000.0)
    with pytest.raises(ValidationError, match="min_temp_c is above"):
        env.record_profile(store, accession_id=accession, min_temp_c=30.0, max_temp_c=20.0)
    sparse = env.record_profile(store, accession_id=accession, elevation_m=1800.0)
    assert sparse.completeness_percent == 12.5


def test_envelope_similarity_and_match(store: Store, seeded_ids: dict[str, int]) -> None:
    env.record_profile(store, accession_id=seeded_ids["accession"], **HIGHLAND)
    neighbour = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0002")
    env.record_profile(
        store,
        accession_id=neighbour,
        elevation_m=2300.0,
        annual_rainfall_mm=950.0,
        mean_temp_c=17.0,
        soil_ph=6.0,
    )
    distant = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0003")
    env.record_profile(
        store,
        accession_id=distant,
        elevation_m=50.0,
        annual_rainfall_mm=250.0,
        mean_temp_c=31.0,
        soil_ph=8.4,
    )
    envelope = env.taxon_envelope(store, seeded_ids["taxon"])
    assert envelope["profiled_accessions"] == 3
    assert envelope["coverage_percent"] == 100.0
    rainfall = envelope["envelope"]["annual_rainfall_mm"]
    assert rainfall["min"] == 250.0 and rainfall["max"] == 950.0
    similar = env.similar_accessions(store, seeded_ids["accession"])
    assert [row["accession_number"] for row in similar] == ["ACC-0002", "ACC-0003"]
    assert similar[0]["similarity_percent"] > similar[1]["similarity_percent"]
    match = env.climate_match(
        store, seeded_ids["accession"], annual_rainfall_mm=880.0, mean_temp_c=16.5
    )
    assert match["verdict"] == "close"
    poor = env.climate_match(store, seeded_ids["accession"], mean_temp_c=45.0)
    assert poor["verdict"] in ("moderate", "poor")
    with pytest.raises(ValidationError, match="at least one candidate"):
        env.climate_match(store, seeded_ids["accession"])


def test_coverage_dashboard_and_unprofiled(store: Store, seeded_ids: dict[str, int]) -> None:
    dashboard = env.environment_dashboard(store)
    assert dashboard["coverage_percent"] == 0.0
    assert dashboard["healthy"] is False
    assert [row["accession_number"] for row in env.unprofiled_accessions(store)] == ["ACC-0001"]
    env.record_profile(store, accession_id=seeded_ids["accession"], soil_ph=6.2)
    coverage = env.environment_coverage(store)
    assert coverage[0]["family"] == "Poaceae"
    assert coverage[0]["coverage_percent"] == 100.0
    dashboard = env.environment_dashboard(store)
    # Profile exists but carries no climate/elevation metric.
    assert dashboard["healthy"] is False
    assert any("no climate" in line for line in dashboard["attention"])


def test_environment_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "environment", "unprofiled") == 0
    code, payload = run_json(db, capsys, "environment", "dashboard")
    assert code == 0
    assert isinstance(payload, dict) and payload["accessions"] == 0
    assert run(db, "environment", "record", "--elevation-m", "100") == 2
    assert run(db, "environment", "coverage") == 0


def test_mission_site_profile_and_sparse_similarity(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    mission_id = make_mission(store)
    site = add_site(store, mission_id, code="SITE-1", name="Highland plot")
    profile = env.record_profile(
        store, mission_site_id=site.id, elevation_m=2100.0, source="climate_database"
    )
    assert env.profile_for(store, mission_site_id=site.id).id == profile.id
    assert env.environment_dashboard(store)["site_profiles"] == 1
    env.record_profile(store, accession_id=seeded_ids["accession"], elevation_m=2000.0)
    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0009")
    env.record_profile(store, accession_id=other, soil_ph=7.0)
    # One shared metric at most: not enough evidence for similarity.
    assert env.similar_accessions(store, seeded_ids["accession"]) == []
    with pytest.raises(ValidationError, match="share nothing"):
        env.climate_match(store, seeded_ids["accession"], mean_temp_c=20.0)
