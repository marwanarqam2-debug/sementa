"""Laboratory chemical store: hazard gates, expiry, stock movements."""

import datetime

import pytest

from conftest import maker
from sementa import chemicals
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


make_product = maker(
    chemicals.register_product,
    code="CHEM-TTC",
    name="Tetrazolium chloride",
    cas_number="298-96-4",
    hazard_class="irritant",
    storage_zone="desiccator",
    unit="g",
    reorder_level=25.0,
    sds_reference="SDS-TTC-2026",
    notes="1% solution for cut tests",
)


def make_ethanol(store: Store, **kw: object) -> int:
    """Flammable ethanol in its cabinet, the zone-gate exemplar."""
    fields: dict[str, object] = dict(
        code="CHEM-ETOH",
        name="Ethanol 96%",
        cas_number="64-17-5",
        hazard_class="flammable",
        storage_zone="flammables_cabinet",
        unit="ml",
    )
    return make_product(store, **{**fields, **kw})


def make_agar(store: Store, **kw: object) -> int:
    """Unbound agar powder in the general store."""
    fields: dict[str, object] = dict(
        code="CHEM-AGAR",
        name="Agar powder",
        cas_number="",
        hazard_class="none",
        storage_zone="general_store",
        unit="kg",
        sds_reference="",
    )
    return make_product(store, **{**fields, **kw})


make_batch = maker(
    chemicals.receive_batch,
    "product_id",
    code="BATCH-TTC-1",
    lot_reference="LOT-8841",
    quantity_received=100.0,
    received_date="2026-05-01",
    expiry_date="2027-05-01",
)


def make_opened(store: Store, product_id: int, **kw: object) -> int:
    batch_id = make_batch(store, product_id, **kw)
    chemicals.open_batch(store, batch_id, opened_date="2026-05-10")
    return batch_id


def test_register_and_receive(store: Store) -> None:
    product_id = make_product(store)
    product = chemicals.get_product_by_code(store, "CHEM-TTC")
    assert product.status == "active" and not product.withdrawn
    assert product.required_zone is None  # irritants are not zone-bound
    batch_id = make_batch(store, product_id)
    batch = chemicals.get_batch_by_code(store, "BATCH-TTC-1")
    assert batch.id == batch_id and batch.status == "in_stock"
    assert batch.quantity_remaining == batch.quantity_received == 100.0
    assert batch.opened_date is None and batch.usable
    assert batch.consumed_quantity == 0.0 and batch.shelf_life_days == 365


def test_hazard_zone_gate(store: Store) -> None:
    with pytest.raises(RuleRefusedError, match="flammables_cabinet"):
        make_product(
            store,
            code="CHEM-ETOH",
            name="Ethanol 96%",
            cas_number="64-17-5",
            hazard_class="flammable",
            storage_zone="general_store",
            unit="ml",
        )
    with pytest.raises(RuleRefusedError, match="acids_cabinet"):
        make_product(
            store,
            code="CHEM-HCL",
            name="Hydrochloric acid",
            cas_number="7647-01-0",
            hazard_class="corrosive",
            storage_zone="cold_room",
            unit="ml",
        )
    ethanol = make_ethanol(store)
    assert chemicals.get_product(store, ethanol).required_zone == "flammables_cabinet"
    # Unbound classes may sit anywhere the bench chooses.
    make_agar(store)
    assert chemicals.storage_blockers("toxic", "desiccator") == []
    assert chemicals.storage_blockers("corrosive", "acids_cabinet") == []


def test_register_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="hazard_class"):
        make_product(store, hazard_class="spicy")
    with pytest.raises(ValidationError, match="storage_zone"):
        make_product(store, storage_zone="roof")
    with pytest.raises(ValidationError, match="unit"):
        make_product(store, unit="bucket")
    with pytest.raises(ValidationError, match="reorder_level"):
        make_product(store, reorder_level=-1.0)
    with pytest.raises(ValidationError, match="name"):
        make_product(store, name="  ")
    make_product(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_product(store)


def test_cas_number_pattern(store: Store) -> None:
    assert chemicals.clean_cas_number("") == ""
    assert chemicals.clean_cas_number(None) == ""
    assert chemicals.clean_cas_number(" 64-17-5 ") == "64-17-5"
    assert chemicals.clean_cas_number("1234567-89-0") == "1234567-89-0"
    for bad in ("64-17", "6417-5", "64-175-5", "ethanol", "64_17_5", "6-17-5"):
        with pytest.raises(ValidationError, match="cas_number"):
            chemicals.clean_cas_number(bad)
    with pytest.raises(ValidationError, match="cas_number"):
        make_product(store, cas_number="not-a-cas")


def test_receive_validation(store: Store) -> None:
    product_id = make_product(store)
    with pytest.raises(ValidationError, match="greater than zero"):
        make_batch(store, product_id, quantity_received=0.0)
    with pytest.raises(ValidationError, match="quantity_received"):
        make_batch(store, product_id, quantity_received=-5.0)
    with pytest.raises(ValidationError, match="lot_reference"):
        make_batch(store, product_id, lot_reference=" ")
    with pytest.raises(ValidationError, match="in the future"):
        make_batch(store, product_id, received_date="2026-06-02")
    with pytest.raises(ValidationError, match="must fall after received_date"):
        make_batch(store, product_id, expiry_date="2026-05-01")
    with pytest.raises(ValidationError, match="expiry_date"):
        make_batch(store, product_id, expiry_date="01/05/2027")
    make_batch(store, product_id)
    with pytest.raises(ConflictError, match="already exists"):
        make_batch(store, product_id)
