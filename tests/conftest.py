import datetime
import pathlib

import pytest

from sementa.accessions import create_accession
from sementa.chambers import create_chamber
from sementa.lots import create_lot
from sementa.parties import create_donor
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import record_test

TODAY = datetime.date(2026, 6, 1)


def merged(defaults: dict[str, object], overrides: dict[str, object]) -> dict[str, object]:
    """Test-helper defaults with per-test overrides applied."""
    return {**defaults, **overrides}


@pytest.fixture()
def store(tmp_path: pathlib.Path) -> Store:
    instance = Store(tmp_path / "collection.db", actor="curator")
    yield instance
    instance.close()


def make_taxon(store: Store, **overrides: str) -> int:
    fields = {
        "genus": "Triticum",
        "species": "aestivum",
        "family": "Poaceae",
        "storage_behaviour": "orthodox",
    }
    return create_taxon(store, **merged(fields, overrides)).id


def make_donor(store: Store, **overrides: str) -> int:
    fields = {
        "code": "DNR-1",
        "name": "Institute",
        "donor_type": "institution",
        "agreement_status": "signed",
    }
    return create_donor(store, **merged(fields, overrides)).id


def make_chamber(store: Store, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": "BASE-1",
        "name": "Base vault",
        "chamber_type": "base",
        "temperature_c": -18.0,
        "relative_humidity": 15.0,
        "capacity_lots": 100,
    }
    return create_chamber(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def make_accession(store: Store, taxon_id: int, donor_id: int, **overrides: object) -> int:
    fields: dict[str, object] = {
        "number": "ACC-0001",
        "taxon_id": taxon_id,
        "donor_id": donor_id,
        "acquisition_date": "2022-01-15",
        "today": TODAY,
    }
    return create_accession(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def make_lot(store: Store, accession_id: int, chamber_id: int | None, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": "LOT-1",
        "accession_id": accession_id,
        "chamber_id": chamber_id,
        "harvest_year": 2025,
        "quantity_seeds": 5000,
        "today": TODAY,
    }
    return create_lot(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


@pytest.fixture()
def seeded_ids(store: Store) -> dict[str, int]:
    """Taxon + donor + accession + chamber + lot, ready to use."""
    taxon_id = make_taxon(store)
    donor_id = make_donor(store)
    accession_id = make_accession(store, taxon_id, donor_id)
    chamber_id = make_chamber(store)
    lot_id = make_lot(store, accession_id, chamber_id)
    return {
        "taxon": taxon_id,
        "donor": donor_id,
        "accession": accession_id,
        "chamber": chamber_id,
        "lot": lot_id,
    }


def make_viability_test(store: Store, lot_id: int, **overrides: object) -> int:
    """A standard monitoring test; overrides carry the interesting part."""
    fields: dict[str, object] = {
        "lot_id": lot_id,
        "test_date": "2026-05-01",
        "seeds_tested": 200,
        "normal_seedlings": 184,
        "analyst": "lab",
        "today": TODAY,
    }
    return record_test(store, **merged(fields, overrides)).id  # type: ignore[arg-type]
