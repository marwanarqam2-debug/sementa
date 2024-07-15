"""Data-quality completeness, orphans, staleness, dashboard, CLI.

Split from test_data_quality so duplicate detection and
completeness reporting each fit in one file.
"""

import pytest

from conftest import (
    make_chamber,
    make_donor,
    make_lot,
    make_request,
    make_taxon,
    make_viability_test,
    run_json,
)
from sementa.chambers import set_chamber_status
from sementa.data_quality import (
    accession_completeness,
    collection_completeness,
    orphan_entities,
    quality_dashboard,
    stale_accessions,
)
from sementa.errors import ValidationError
from sementa.parties import create_recipient, set_recipient_status
from sementa.seed_health import record_health_test
from sementa.store import Store
from test_data_quality import add, complete_accession, duplicate_pair, seed


def test_accession_completeness_scores(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    complete_accession(store, taxon_id, donor_id, "ACC-FULL")
    add(store, taxon_id, None, "ACC-BARE", acquisition_source="exchange")
    add(store, taxon_id, donor_id, "ACC-PART", origin_country="ET")
    rows = accession_completeness(store)
    assert [(row["number"], row["completeness_percent"]) for row in rows] == [
        ("ACC-BARE", 0.0),
        ("ACC-PART", 40.0),
        ("ACC-FULL", 100.0),
    ]
    assert rows[0]["missing_fields"] == [
        "origin_country",
        "collecting_number",
        "coordinates",
        "biological_status",
        "provenance",
    ]
    assert rows[2]["missing_fields"] == []
    assert [row["number"] for row in accession_completeness(store, below=100.0)] == [
        "ACC-BARE",
        "ACC-PART",
    ]
    assert accession_completeness(store, below=0.0) == []
    with pytest.raises(ValidationError, match="below"):
        accession_completeness(store, below=101.0)


def test_collection_completeness_by_taxon_and_family(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    barley_id = make_taxon(store, genus="Hordeum", species="vulgare")
    complete_accession(store, taxon_id, donor_id, "ACC-0001")
    add(store, taxon_id, donor_id, "ACC-0002")
    add(store, barley_id, donor_id, "ACC-0003")
    by_taxon = collection_completeness(store, group_by="taxon")
    assert by_taxon[0]["group"] == "Hordeum vulgare"
    assert by_taxon[0]["mean_completeness_percent"] == 20.0
    wheat = next(row for row in by_taxon if row["group"] == "Triticum aestivum")
    assert wheat == {
        "group": "Triticum aestivum",
        "accessions": 2,
        "complete_accessions": 1,
        "mean_completeness_percent": 60.0,
        "minimum_completeness_percent": 20.0,
    }
    by_family = collection_completeness(store, group_by="family", below=40.0)
    assert by_family == []
    assert collection_completeness(store, group_by="family")[0]["accessions"] == 3
    with pytest.raises(ValidationError, match="group_by"):
        collection_completeness(store, group_by="genus")


def test_orphan_entities(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    accession_id = add(store, taxon_id, donor_id, "ACC-0001")
    chamber_id = make_chamber(store)
    make_lot(store, accession_id, chamber_id)
    make_taxon(store, genus="Hordeum", species="vulgare")
    make_donor(store, code="DNR-2")
    make_chamber(store, code="BASE-2")
    maintenance_id = make_chamber(store, code="BASE-3")
    set_chamber_status(store, maintenance_id, "maintenance")
    recipient = create_recipient(store, code="RCP-1", name="Breeder", recipient_type="breeder")
    create_recipient(store, code="RCP-2", name="Institute", recipient_type="institution")
    suspended = create_recipient(store, code="RCP-3", name="Gone", recipient_type="institution")
    set_recipient_status(store, suspended.id, "suspended")
    make_request(store, recipient.id)
    orphans = orphan_entities(store)
    assert [row["code"] for row in orphans["taxa_without_accessions"]] == ["Hordeum vulgare"]
    assert [row["code"] for row in orphans["donors_without_accessions"]] == ["DNR-2"]
    assert [row["code"] for row in orphans["chambers_empty"]] == ["BASE-2"]
    assert [row["code"] for row in orphans["recipients_never_ordered"]] == ["RCP-2"]


def test_stale_accessions_reasons_and_boundary(store: Store) -> None:
    taxon_id, donor_id = seed(store)
    add(store, taxon_id, donor_id, "ACC-NOLOT", acquisition_date="2020-01-15")
    untested_id = add(store, taxon_id, donor_id, "ACC-NOTEST", acquisition_date="2020-01-15")
    make_lot(store, untested_id, None, code="LOT-OLD", harvest_year=2020)
    tested_id = add(store, taxon_id, donor_id, "ACC-OLDTEST", acquisition_date="2020-01-15")
    old_lot_id = make_lot(store, tested_id, None, code="LOT-TESTED", harvest_year=2020)
    make_viability_test(store, old_lot_id, test_date="2020-06-01")
    fresh_id = add(store, taxon_id, donor_id, "ACC-FRESH", acquisition_date="2020-01-15")
    fresh_lot_id = make_lot(store, fresh_id, None, code="LOT-FRESH", harvest_year=2020)
    record_health_test(
        store,
        lot_id=fresh_lot_id,
        test_date="2026-05-01",
        organism="Fusarium oxysporum",
        method="blotter",
        seeds_tested=400,
        infected_seeds=0,
        analyst="lab",
    )
    stale = stale_accessions(store)
    assert {row["number"]: row["reasons"] for row in stale} == {
        "ACC-NOLOT": ["no_lots"],
        "ACC-NOTEST": ["no_tests"],
        "ACC-OLDTEST": ["no_recent_activity"],
    }
    # Exactly at the window edge is not stale; one day inside it is.
    add(store, taxon_id, donor_id, "ACC-EDGE", acquisition_date="2025-06-01")
    edge = stale_accessions(store, older_than_days=365)
    assert "ACC-EDGE" not in [row["number"] for row in edge]
    edge = stale_accessions(store, older_than_days=364)
    assert "ACC-EDGE" in [row["number"] for row in edge]
    with pytest.raises(ValidationError, match="older_than_days"):
        stale_accessions(store, older_than_days=-1)


def test_dashboard_empty_and_messy(store: Store) -> None:
    empty = quality_dashboard(store)
    assert empty["healthy"] is True
    assert empty["mean_completeness_percent"] is None
    assert empty["attention"] == []
    duplicate_pair(store)
    make_chamber(store)
    dashboard = quality_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["accessions_assessed"] == 2
    assert dashboard["mean_completeness_percent"] == 60.0
    checks = dashboard["checks"]
    assert isinstance(checks, dict)
    assert checks["duplicate_accession_candidates"] == 1
    assert checks["incomplete_accessions"] == 2
    assert checks["stale_accessions"] == 2
    assert checks["chambers_empty"] == 1
    attention = dashboard["attention"]
    assert isinstance(attention, list)
    assert attention[0] == {
        "check": "duplicate_accession_candidates",
        "severity": "high",
        "count": 1,
    }
    assert dashboard["issues_by_severity"] == {"high": 1, "medium": 4, "low": 1}


def test_quality_cli_exit_codes(store: Store, capsys: pytest.CaptureFixture[str]) -> None:
    duplicate_pair(store)
    make_taxon(store, genus="Hordeum", species="vulgare")
    db = str(store.path)
    code, payload = run_json(db, capsys, "quality", "duplicates")
    assert code == 1
    assert isinstance(payload, dict)
    assert len(payload["accession_candidates"]) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "quality", "duplicates", "--kind", "taxon")
    assert (code, payload) == (0, [])
    code, payload = run_json(db, capsys, "quality", "duplicates", "--kind", "accession")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(db, capsys, "quality", "completeness")
    assert code == 1 and isinstance(payload, list) and len(payload) == 2
    code, payload = run_json(db, capsys, "quality", "completeness", "--by", "family")
    assert code == 1 and isinstance(payload, list) and payload[0]["group"] == "Poaceae"
    code, payload = run_json(db, capsys, "quality", "orphans")
    assert code == 1 and isinstance(payload, dict)
    assert payload["taxa_without_accessions"][0]["code"] == "Hordeum vulgare"  # type: ignore[index]
    code, payload = run_json(db, capsys, "quality", "stale", "--older-than-days", "365")
    assert code == 1 and isinstance(payload, list) and len(payload) == 2
    code, payload = run_json(db, capsys, "quality", "dashboard")
    assert code == 1 and isinstance(payload, dict) and payload["healthy"] is False


def test_quality_cli_clean_dashboard(store: Store, capsys: pytest.CaptureFixture[str]) -> None:
    taxon_id, donor_id = seed(store)
    accession_id = complete_accession(store, taxon_id, donor_id, "ACC-0001")
    chamber_id = make_chamber(store)
    make_lot(store, accession_id, chamber_id)
    code, payload = run_json(str(store.path), capsys, "quality", "dashboard")
    assert code == 0
    assert isinstance(payload, dict) and payload["healthy"] is True
    code, payload = run_json(str(store.path), capsys, "quality", "completeness")
    assert (code, payload) == (0, [])
    code, payload = run_json(str(store.path), capsys, "quality", "orphans")
    assert code == 0 and isinstance(payload, dict)
    assert not any(payload.values())  # type: ignore[arg-type]
