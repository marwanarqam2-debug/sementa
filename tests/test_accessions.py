import datetime

import pytest

from sementa.accessions import (
    count_accessions,
    create_accession,
    get_accession_by_number,
    list_accessions,
    set_accession_status,
)
from sementa.donors import create_donor
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.missions import create_mission
from sementa.store import Store
from sementa.taxa import create_taxon

TODAY = datetime.date(2026, 6, 1)


@pytest.fixture()
def taxon_id(store: Store) -> int:
    return create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        storage_behaviour="orthodox",
    ).id


@pytest.fixture()
def donor_id(store: Store) -> int:
    return create_donor(store, code="DNR-1", name="Institute", donor_type="institution").id


def test_create_donated_accession(store: Store, taxon_id: int, donor_id: int) -> None:
    accession = create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon_id,
        donor_id=donor_id,
        acquisition_date="2022-01-15",
        origin_country="EG",
        biological_status="landrace",
        today=TODAY,
    )
    assert accession.status == "active"
    assert get_accession_by_number(store, "ACC-0001").id == accession.id
    assert accession.as_dict()["acquisition_date"] == "2022-01-15"
    assert count_accessions(store, status="active") == 1


def test_provenance_rules(store: Store, taxon_id: int, donor_id: int) -> None:
    with pytest.raises(ValidationError, match="must name its donor"):
        create_accession(
            store,
            number="ACC-1",
            taxon_id=taxon_id,
            acquisition_date="2022-01-15",
            today=TODAY,
        )
    with pytest.raises(ValidationError, match="must name its mission"):
        create_accession(
            store,
            number="ACC-1",
            taxon_id=taxon_id,
            donor_id=donor_id,
            acquisition_source="collecting",
            acquisition_date="2022-01-15",
            today=TODAY,
        )
    with pytest.raises(ValidationError, match="in the future"):
        create_accession(
            store,
            number="ACC-1",
            taxon_id=taxon_id,
            donor_id=donor_id,
            acquisition_date="2027-01-15",
            today=TODAY,
        )
    with pytest.raises(NotFoundError, match="taxon"):
        create_accession(
            store,
            number="ACC-1",
            taxon_id=999,
            donor_id=donor_id,
            acquisition_date="2022-01-15",
            today=TODAY,
        )
    assert count_accessions(store) == 0


def test_collected_accession_with_coordinates(store: Store, taxon_id: int) -> None:
    mission = create_mission(
        store,
        code="MSN-1",
        title="Survey",
        lead_collector="A",
        start_date="2025-03-01",
        end_date="2025-03-10",
        permit_reference="P-1",
    )
    accession = create_accession(
        store,
        number="ACC-0002",
        taxon_id=taxon_id,
        mission_id=mission.id,
        acquisition_source="collecting",
        acquisition_date="2025-03-05",
        collecting_number="COLL-77",
        latitude=9.03,
        longitude=38.74,
        today=TODAY,
    )
    assert accession.latitude == 9.03
    with pytest.raises(ValidationError, match="together"):
        create_accession(
            store,
            number="ACC-0003",
            taxon_id=taxon_id,
            mission_id=mission.id,
            acquisition_source="collecting",
            acquisition_date="2025-03-05",
            latitude=9.03,
            today=TODAY,
        )
    with pytest.raises(ConflictError, match="already exists"):
        create_accession(
            store,
            number="ACC-0002",
            taxon_id=taxon_id,
            mission_id=mission.id,
            acquisition_source="collecting",
            acquisition_date="2025-03-06",
            today=TODAY,
        )


def test_status_lifecycle_and_deaccession_reason(
    store: Store, taxon_id: int, donor_id: int
) -> None:
    accession = create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon_id,
        donor_id=donor_id,
        acquisition_date="2022-01-15",
        today=TODAY,
    )
    held = set_accession_status(store, accession.id, "quarantine")
    assert held.status == "quarantine"
    with pytest.raises(ConflictError, match="already quarantine"):
        set_accession_status(store, accession.id, "quarantine")
    with pytest.raises(ValidationError, match="reason"):
        set_accession_status(store, accession.id, "deaccessioned")
    gone = set_accession_status(
        store, accession.id, "deaccessioned", reason="duplicate of ACC-0009"
    )
    assert gone.deaccession_reason == "duplicate of ACC-0009"
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        set_accession_status(store, accession.id, "active")
    assert [a.number for a in list_accessions(store, status="deaccessioned")] == ["ACC-0001"]
    assert list_accessions(store, taxon_id=taxon_id, origin_country="KE") == []
