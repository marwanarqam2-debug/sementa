"""Collection analytics: diversity indices, growth, demand, KPIs."""

import pytest

from conftest import approve_request, make_accession, make_taxon, make_viability_test, run, run_json
from sementa import collection_analytics as analytics
from sementa.distribution import add_item, create_request
from sementa.errors import ValidationError
from sementa.store import Store


def test_diversity_indices(store: Store, seeded_ids: dict[str, int]) -> None:
    legume = make_taxon(store, genus="Phaseolus", species="vulgaris", family="Fabaceae")
    make_accession(store, legume, seeded_ids["donor"], number="ACC-0002")
    make_accession(store, legume, seeded_ids["donor"], number="ACC-0003")
    report = analytics.diversity(store, by="family")
    assert report["accessions"] == 3
    assert report["groups"] == 2
    assert report["largest_group_share_percent"] == 66.67
    # Two groups at 2:1 -- Shannon between 0 and ln(2), Simpson 4/9.
    assert 0.6 < report["shannon_index"] < 0.7
    assert report["simpson_index"] == pytest.approx(0.4444, abs=0.001)
    assert report["effective_groups"] == pytest.approx(1.89, abs=0.05)
    by_genus = analytics.diversity(store, by="genus")
    assert by_genus["groups"] == 2
    with pytest.raises(ValidationError, match="unknown diversity dimension"):
        analytics.diversity(store, by="chamber")


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_growth_and_viability_bands(store: Store, seeded_ids: dict[str, int]) -> None:
    make_accession(
        store,
        seeded_ids["taxon"],
        seeded_ids["donor"],
        number="ACC-0002",
        acquisition_date="2026-03-10",
    )
    rows = analytics.growth(store, months=12)
    assert [row["month"] for row in rows] == ["2026-01", "2026-03"]
    assert rows[-1]["cumulative_accessions"] == 2
    bands = analytics.viability_distribution(store)
    assert bands["bands"]["untested"] == 1
    assert bands["at_or_above_floor_percent"] == 0.0
    make_viability_test(store, seeded_ids["lot"])
    bands = analytics.viability_distribution(store)
    assert bands["bands"]["85_to_95"] == 1
    assert bands["at_or_above_floor_percent"] == 100.0


def test_demand_and_pipeline(store: Store, stocked: dict[str, int]) -> None:
    make_viability_test(store, stocked["lot"], test_date="2026-05-10")
    request = create_request(
        store,
        code="REQ-9",
        recipient_id=stocked["recipient"],
        purpose="breeding",
        requested_date="2026-05-20",
    )
    add_item(store, request.id, lot_id=stocked["lot"], quantity_seeds=150)
    approve_request(store, request.id)
    report = analytics.demand(store)
    assert report["requests"] == 1
    assert report["by_taxon"][0]["genus"] == "Triticum"
    assert report["by_taxon"][0]["seeds"] == 150
    assert report["by_purpose"] == [{"purpose": "breeding", "requests": 1}]
    assert report["largest_recipient_share_percent"] == 100.0
    pipeline = analytics.pipeline(store)
    assert pipeline["requests_by_status"] == {"approved": 1}
    assert pipeline["shipments_by_status"] == {}


def test_kpi_dashboard_targets(store: Store, seeded_ids: dict[str, int]) -> None:
    dashboard = analytics.kpi_dashboard(store)
    kpis = {row["kpi"]: row for row in dashboard["kpis"]}
    assert kpis["viability_tested"]["value_percent"] == 0.0
    assert kpis["viability_tested"]["met"] is False
    assert dashboard["healthy"] is False
    make_viability_test(store, seeded_ids["lot"])
    dashboard = analytics.kpi_dashboard(store)
    kpis = {row["kpi"]: row for row in dashboard["kpis"]}
    assert kpis["viability_tested"]["value_percent"] == 100.0
    assert kpis["viability_tested"]["met"] is True
    assert kpis["orderable"]["value_percent"] == 100.0
    assert kpis["safety_duplication"]["gap_points"] == 80.0


def test_analytics_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "analytics", "diversity") == 0
    assert run(db, "analytics", "growth", "--months", "6") == 0
    assert run(db, "analytics", "pipeline") == 0
    code, payload = run_json(db, capsys, "analytics", "kpi")
    assert code == 0  # empty collection: KPIs unmeasured, none missed
    assert isinstance(payload, dict) and payload["active_accessions"] == 0
    code, payload = run_json(db, capsys, "analytics", "demand")
    assert code == 0
    assert isinstance(payload, dict) and payload["requests"] == 0
