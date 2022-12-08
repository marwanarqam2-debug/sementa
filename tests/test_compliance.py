"""Standards compliance: scorecards, pass rates, gaps."""

import pytest

from conftest import make_lot, make_recalcitrant_accession, make_viability_test, run, run_json
from sementa import compliance, cryo
from sementa.accessions import set_accession_status
from sementa.regeneration import (
    harvest_cycle,
    plan_cycle,
    record_establishment,
    sow_cycle,
)
from sementa.safety import create_site, plan_deposit, ship_deposit
from sementa.store import Store
from sementa.viability import record_test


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


def test_dry_lot_low_viability_and_safety_deposit(store: Store, seeded_ids: dict[str, int]) -> None:
    make_lot(
        store,
        seeded_ids["accession"],
        seeded_ids["chamber"],
        code="LOT-DRY",
        moisture_percent=5.5,
    )
    record_test(
        store,
        lot_id=seeded_ids["lot"],
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=140,
        analyst="lab",
    )
    site = create_site(
        store,
        code="PARTNER-1",
        name="Partner Institute",
        country="NO",
        agreement_status="signed",
    )
    deposit = plan_deposit(
        store,
        code="DEP-1",
        accession_id=seeded_ids["accession"],
        lot_id=seeded_ids["lot"],
        site_id=site.id,
        quantity_seeds=500,
    )
    ship_deposit(store, deposit.id, shipped_date="2026-05-01")
    card = compliance.accession_scorecard(store, seeded_ids["accession"])
    assert card["checks"]["seed_moisture"]["status"] == "pass"
    assert card["checks"]["viability"]["status"] == "fail"
    assert card["checks"]["safety_duplication"]["status"] == "pass"


def test_deaccessioned_accession_is_not_scored(store: Store) -> None:
    accession_id = make_recalcitrant_accession(store, number="ACC-GONE")
    set_accession_status(store, accession_id, "deaccessioned", reason="lost")
    card = compliance.accession_scorecard(store, accession_id)
    assert card["checks"] == {}
    assert card["note"] == "only active accessions are scored"


def test_regeneration_population_check(store: Store, seeded_ids: dict[str, int]) -> None:
    cycle = plan_cycle(
        store,
        code="REG-COMP",
        accession_id=seeded_ids["accession"],
        source_lot_id=seeded_ids["lot"],
        reason="low_stock",
        site="North field",
    )
    sow_cycle(store, cycle.id, seeds_sown=200, sowing_date="2026-03-01")
    record_establishment(store, cycle.id, plants_established=170)
    harvest_cycle(
        store,
        cycle.id,
        harvested_seeds=20000,
        new_lot_code="LOT-REG-COMP",
        chamber_id=seeded_ids["chamber"],
    )
    card = compliance.accession_scorecard(store, seeded_ids["accession"])
    check = card["checks"]["regeneration_population"]
    assert check["status"] == "pass"
    assert "170" in check["evidence"]


def test_gaps_cover_every_standard(store: Store, seeded_ids: dict[str, int]) -> None:
    gaps = compliance.compliance_gaps(store)
    standards = {gap["standard"] for gap in gaps}
    assert "safety_duplication" in standards
    assert "documentation" in standards
    assert all(gap["number"] == "ACC-0001" for gap in gaps)
    report = compliance.compliance_report(store)
    assert report["fully_compliant"] == 0
    assert len(report["standards"]) == 8


def test_dashboard_worst_gaps_are_failures(store: Store, seeded_ids: dict[str, int]) -> None:
    board = compliance.compliance_dashboard(store)
    assert board["active_accessions"] == 1
    assert all(gap["status"] == "fail" for gap in board["worst_gaps"])


def test_standard_descriptions_cover_vocabulary() -> None:
    from sementa import declarations

    assert set(compliance.STANDARD_DESCRIPTIONS) == set(declarations.COMPLIANCE_STANDARDS)
    assert "cryo" in compliance.STANDARD_DESCRIPTIONS["cryo_backup"]
    assert "1500" in compliance.STANDARD_DESCRIPTIONS["minimum_quantity"]
    assert "85%" in compliance.STANDARD_DESCRIPTIONS["viability"]
    assert "8%" in compliance.STANDARD_DESCRIPTIONS["seed_moisture"]
