"""Standards compliance: scorecards, pass rates, gaps."""

import pytest

from conftest import make_lot, make_recalcitrant_accession, make_viability_test, run, run_json
from sementa import compliance, cryo
from sementa.store import Store


def test_scorecard_on_seeded_accession(store: Store, seeded_ids: dict[str, int]) -> None:
    make_viability_test(store, seeded_ids["lot"])
    card = compliance.accession_scorecard(store, seeded_ids["accession"])
    checks = card["checks"]
    assert checks["base_storage"]["status"] == "pass"
    assert checks["cryo_backup"]["status"] == "not_applicable"
    assert checks["viability"]["status"] == "pass"
    assert checks["minimum_quantity"]["status"] == "pass"
    assert checks["safety_duplication"]["status"] == "fail"
    assert checks["seed_moisture"]["status"] == "not_assessed"
    assert checks["documentation"]["status"] == "fail"
    assert card["compliant"] is False


def test_recalcitrant_judged_on_cryo(store: Store) -> None:
    accession_id = make_recalcitrant_accession(store)
    card = compliance.accession_scorecard(store, accession_id)
    assert card["checks"]["base_storage"]["status"] == "not_applicable"
    assert card["checks"]["cryo_backup"]["status"] == "fail"
    cryo.store_unit(
        store,
        code="CRYO-OAK",
        accession_id=accession_id,
        material_type="embryo",
        protocol="vitrification",
        vessel="TANK-A",
        stored_date="2022-01-15",
        vials=5,
    )
    card = compliance.accession_scorecard(store, accession_id)
    assert card["checks"]["cryo_backup"]["status"] == "pass"


def test_report_gaps_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    report = compliance.compliance_report(store)
    assert report["active_accessions"] == 1
    by_standard = {row["standard"]: row for row in report["standards"]}
    assert by_standard["base_storage"]["pass"] == 1
    assert by_standard["viability"]["not_assessed"] == 1
    assert by_standard["safety_duplication"]["pass_percent_of_judged"] == 0.0
    gaps = compliance.compliance_gaps(store, standard="safety_duplication")
    assert gaps[0]["number"] == "ACC-0001"
    assert gaps[0]["status"] == "fail"
    dashboard = compliance.compliance_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["fully_compliant"] == 0


def test_wet_base_lot_fails_moisture(store: Store, seeded_ids: dict[str, int]) -> None:
    make_lot(
        store,
        seeded_ids["accession"],
        seeded_ids["chamber"],
        code="LOT-WET",
        moisture_percent=12.0,
    )
    card = compliance.accession_scorecard(store, seeded_ids["accession"])
    assert card["checks"]["seed_moisture"]["status"] == "fail"
    assert "12" in card["checks"]["seed_moisture"]["evidence"]


def test_compliance_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "compliance", "report") == 0
    code, payload = run_json(db, capsys, "compliance", "gaps")
    assert code == 0 and payload == []
    assert run(db, "compliance", "dashboard") == 0
