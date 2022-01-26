import datetime

from sementa.accessions import create_accession
from sementa.chambers import create_chamber
from sementa.donors import create_donor
from sementa.lots import create_lot
from sementa.reports import (
    accessions_without_live_lots,
    audit_trail,
    chamber_utilisation,
    collection_summary,
    lots_below_viability_floor,
)
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import record_test

TODAY = datetime.date(2026, 6, 1)


def seed_collection(store: Store) -> None:
    taxon = create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        storage_behaviour="orthodox",
    )
    donor = create_donor(store, code="DNR-1", name="Institute", donor_type="institution")
    chamber = create_chamber(
        store,
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=4,
    )
    accession = create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2020-01-15",
        today=TODAY,
    )
    lot = create_lot(
        store,
        code="LOT-1",
        accession_id=accession.id,
        chamber_id=chamber.id,
        harvest_year=2020,
        quantity_seeds=5000,
        today=TODAY,
    )
    record_test(
        store,
        lot_id=lot.id,
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=150,
        analyst="lab",
        today=TODAY,
    )
    create_accession(
        store,
        number="ACC-0002",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2026-02-01",
        today=TODAY,
    )


def test_collection_summary(store: Store) -> None:
    seed_collection(store)
    summary = collection_summary(store, today=TODAY)
    assert summary["taxa"] == 1
    assert summary["accessions_total"] == 2
    assert summary["accessions_by_status"] == {"active": 2}
    assert summary["seeds_in_live_lots"] == 5000
    assert summary["accessions_by_storage_behaviour"] == {"orthodox": 2}
    assert summary["untested_live_lots"] == 0
    assert summary["lots_below_viability_floor"] == 1


def test_chamber_utilisation(store: Store) -> None:
    seed_collection(store)
    assert chamber_utilisation(store) == [
        {
            "code": "BASE-1",
            "chamber_type": "base",
            "used_lots": 1,
            "capacity_lots": 4,
            "utilisation_percent": 25.0,
        }
    ]


def test_below_floor_and_without_lots(store: Store) -> None:
    seed_collection(store)
    below = lots_below_viability_floor(store)
    assert len(below) == 1
    assert below[0]["lot_code"] == "LOT-1"
    assert below[0]["germination_percent"] == 75.0
    assert accessions_without_live_lots(store) == [
        {"number": "ACC-0002", "taxon": "Triticum aestivum"}
    ]


def test_audit_trail_filters(store: Store) -> None:
    seed_collection(store)
    trail = audit_trail(store, entity="seed_lot")
    assert [entry["action"] for entry in trail] == ["lot.create"]
    assert audit_trail(store, actor="nobody") == []
    assert len(audit_trail(store, limit=2)) == 2
