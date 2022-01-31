import datetime

import pytest

from sementa.accessions import create_accession, set_accession_status
from sementa.chambers import create_chamber, set_chamber_status
from sementa.donors import create_donor
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import (
    accession_seed_total,
    adjust_lot_quantity,
    create_lot,
    discard_lot,
    get_lot,
    get_lot_by_code,
    list_lots,
    move_lot,
    split_lot,
)
from sementa.store import Store
from sementa.taxa import create_taxon

TODAY = datetime.date(2026, 6, 1)


@pytest.fixture()
def accession_id(store: Store) -> int:
    taxon = create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        storage_behaviour="orthodox",
    )
    donor = create_donor(store, code="DNR-1", name="Institute", donor_type="institution")
    return create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2022-01-15",
        today=TODAY,
    ).id


@pytest.fixture()
def chamber_id(store: Store) -> int:
    return create_chamber(
        store,
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=2,
    ).id


def make_lot(store: Store, accession_id: int, chamber_id: int, code: str = "LOT-1") -> int:
    return create_lot(
        store,
        code=code,
        accession_id=accession_id,
        chamber_id=chamber_id,
        harvest_year=2025,
        quantity_seeds=5000,
        thousand_seed_weight_g=45.0,
        moisture_percent=6.5,
        today=TODAY,
    ).id


def test_create_lot_and_weight_estimate(store: Store, accession_id: int, chamber_id: int) -> None:
    lot_id = make_lot(store, accession_id, chamber_id)
    lot = get_lot_by_code(store, "LOT-1")
    assert lot.id == lot_id
    assert lot.estimated_weight_g == 225.0
    assert accession_seed_total(store, accession_id) == 5000


def test_chamber_capacity_enforced(store: Store, accession_id: int, chamber_id: int) -> None:
    make_lot(store, accession_id, chamber_id, "LOT-1")
    make_lot(store, accession_id, chamber_id, "LOT-2")
    with pytest.raises(ConflictError, match="is full"):
        make_lot(store, accession_id, chamber_id, "LOT-3")
    assert len(list_lots(store, chamber_id=chamber_id)) == 2


def test_recalcitrant_seed_refused_in_base_chamber(store: Store, chamber_id: int) -> None:
    taxon = create_taxon(
        store,
        genus="Mangifera",
        species="indica",
        family="Anacardiaceae",
        storage_behaviour="recalcitrant",
    )
    donor = create_donor(store, code="DNR-2", name="Orchard", donor_type="company")
    accession = create_accession(
        store,
        number="ACC-0002",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2022-01-15",
        today=TODAY,
    )
    with pytest.raises(RuleRefusedError, match="recalcitrant"):
        create_lot(
            store,
            code="LOT-M",
            accession_id=accession.id,
            chamber_id=chamber_id,
            harvest_year=2026,
            quantity_seeds=100,
            today=TODAY,
        )


def test_split_lot_conserves_seed(store: Store, accession_id: int, chamber_id: int) -> None:
    lot_id = make_lot(store, accession_id, chamber_id)
    child = split_lot(store, lot_id, new_code="LOT-1B", quantity_seeds=1000)
    assert child.parent_lot_id == lot_id
    assert get_lot(store, lot_id).quantity_seeds == 4000
    assert accession_seed_total(store, accession_id) == 5000
    with pytest.raises(ValidationError, match="must leave seed"):
        split_lot(store, lot_id, new_code="LOT-1C", quantity_seeds=4000)


def test_adjust_quantity_with_reason(store: Store, accession_id: int, chamber_id: int) -> None:
    lot_id = make_lot(store, accession_id, chamber_id)
    adjusted = adjust_lot_quantity(store, lot_id, delta=-250, reason="viability sample")
    assert adjusted.quantity_seeds == 4750
    with pytest.raises(ValidationError, match="below zero"):
        adjust_lot_quantity(store, lot_id, delta=-99999, reason="typo")
    depleted = adjust_lot_quantity(store, lot_id, delta=-4750, reason="all distributed")
    assert depleted.status == "depleted"
    revived = adjust_lot_quantity(store, lot_id, delta=10, reason="found in envelope")
    assert revived.status == "available"
    audit = store.fetch_all("SELECT detail FROM audit_log WHERE action = 'lot.adjust'")
    assert "5000 -> 4750: viability sample" in [row["detail"] for row in audit]


def test_move_and_discard(store: Store, accession_id: int, chamber_id: int) -> None:
    lot_id = make_lot(store, accession_id, chamber_id)
    active = create_chamber(
        store,
        code="ACT-1",
        name="Active store",
        chamber_type="active",
        temperature_c=5.0,
        relative_humidity=25.0,
        capacity_lots=10,
    )
    moved = move_lot(store, lot_id, active.id)
    assert moved.chamber_id == active.id
    with pytest.raises(ConflictError, match="already in that chamber"):
        move_lot(store, lot_id, active.id)
    discarded = discard_lot(store, lot_id, reason="mould contamination")
    assert discarded.status == "discarded"
    assert discarded.chamber_id is None
    assert accession_seed_total(store, accession_id) == 0
    with pytest.raises(RuleRefusedError, match="discarded"):
        adjust_lot_quantity(store, lot_id, delta=1, reason="undo")


def test_deaccessioned_and_maintenance_refusals(
    store: Store, accession_id: int, chamber_id: int
) -> None:
    set_chamber_status(store, chamber_id, "maintenance")
    with pytest.raises(RuleRefusedError, match="maintenance"):
        make_lot(store, accession_id, chamber_id)
    set_chamber_status(store, chamber_id, "operational")
    set_accession_status(store, accession_id, "deaccessioned", reason="duplicate")
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        make_lot(store, accession_id, chamber_id)
