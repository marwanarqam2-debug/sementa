from conftest import TODAY, make_accession, make_chamber, make_donor, make_lot, make_taxon
from sementa.reports import (
    accessions_without_live_lots,
    audit_trail,
    chamber_utilisation,
    collection_summary,
    lots_below_viability_floor,
)
from sementa.store import Store
from sementa.viability import record_test


def seed_collection(store: Store) -> None:
    taxon_id = make_taxon(store)
    donor_id = make_donor(store)
    chamber_id = make_chamber(store, capacity_lots=4)
    accession_id = make_accession(store, taxon_id, donor_id, acquisition_date="2020-01-15")
    lot_id = make_lot(store, accession_id, chamber_id, harvest_year=2020)
    record_test(
        store,
        lot_id=lot_id,
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=150,
        analyst="lab",
        today=TODAY,
    )
    make_accession(store, taxon_id, donor_id, number="ACC-0002", acquisition_date="2026-02-01")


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
