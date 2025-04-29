"""Herbarium vouchers: registration, determinations, loans, reports."""

import pytest

from conftest import make_accession, make_taxon, maker
from sementa import herbarium
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

make_voucher = maker(
    herbarium.register_voucher,
    "accession_id",
    "code",
    collector="A. Collector",
    collection_number="AC-104",
    collected_date="2025-09-14",
    country="ET",
    locality="Simien foothills",
    herbarium_code="ETH",
    code="VCH-1",
)


def mounted_voucher(
    store: Store, accession_id: int, code: str = "VCH-1", **overrides: object
) -> int:
    voucher_id = make_voucher(store, accession_id, code, **overrides)
    herbarium.mount_voucher(store, voucher_id)
    return voucher_id


def determine(
    store: Store,
    voucher_id: int,
    genus: str = "Triticum",
    species: str = "aestivum",
    date: str = "2025-10-02",
    **overrides: object,
) -> object:
    fields: dict[str, object] = dict(
        determined_by="Dr. Botanist",
        determination_date=date,
        genus=genus,
        species=species,
    )
    return herbarium.record_determination(store, voucher_id, **{**fields, **overrides})  # type: ignore[arg-type]


def test_register_and_mount_voucher(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = make_voucher(store, seeded_ids["accession"])
    voucher = herbarium.get_voucher(store, voucher_id)
    assert voucher.status == "unmounted"
    assert voucher.available is True
    assert voucher.is_type is False
    assert voucher.digitised == 0
    assert herbarium.get_voucher_by_code(store, "VCH-1").id == voucher_id
    mounted = herbarium.mount_voucher(store, voucher_id)
    assert mounted.status == "mounted"
    with pytest.raises(RuleRefusedError, match="only an unmounted"):
        herbarium.mount_voucher(store, voucher_id)
    listed = herbarium.list_vouchers(store, accession_id=seeded_ids["accession"])
    assert [row.code for row in listed] == ["VCH-1"]
    assert herbarium.list_vouchers(store, country="KE") == []


def test_register_refuses_bad_input(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    make_voucher(store, accession_id)
    with pytest.raises(ConflictError, match="already exists"):
        make_voucher(store, accession_id)
    with pytest.raises(ValidationError, match="in the future"):
        make_voucher(store, accession_id, "VCH-2", collected_date="2027-01-01")
    with pytest.raises(ValidationError, match="together"):
        make_voucher(store, accession_id, "VCH-3", latitude=13.5)
    with pytest.raises(ValidationError, match="country"):
        make_voucher(store, accession_id, "VCH-4", country="ETH")
    with pytest.raises(NotFoundError):
        make_voucher(store, 9999, "VCH-5")


def test_digitised_voucher_needs_image_reference(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = make_voucher(
        store, seeded_ids["accession"], image_reference="https://images.example/VCH-1.jpg"
    )
    assert herbarium.get_voucher(store, voucher_id).digitised == 1
    plain_id = make_voucher(store, seeded_ids["accession"], "VCH-2")
    digitised = herbarium.digitise_voucher(store, plain_id, image_reference="scan-2.tif")
    assert digitised.digitised == 1
    assert digitised.image_reference == "scan-2.tif"
    with pytest.raises(ValidationError, match="must not be blank"):
        herbarium.digitise_voucher(store, plain_id, image_reference="  ")


def test_condition_marks_and_type_protection(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    type_id = mounted_voucher(store, accession_id, "VCH-TYPE", type_status="holotype")
    assert herbarium.get_voucher(store, type_id).is_type is True
    with pytest.raises(RuleRefusedError, match="never deaccessioned"):
        herbarium.mark_voucher_condition(
            store, type_id, condition="deaccessioned", reason="duplicate"
        )
    plain_id = mounted_voucher(store, accession_id, "VCH-2")
    with pytest.raises(ValidationError, match="reason"):
        herbarium.mark_voucher_condition(store, plain_id, condition="lost")
    lost = herbarium.mark_voucher_condition(
        store, plain_id, condition="lost", reason="flood damage in transit"
    )
    assert lost.status == "lost"
    assert lost.available is False
    with pytest.raises(RuleRefusedError, match="already lost"):
        herbarium.mark_voucher_condition(store, plain_id, condition="lost", reason="again")
    with pytest.raises(RuleRefusedError, match="no sheet to scan"):
        herbarium.digitise_voucher(store, plain_id, image_reference="scan.tif")
    damaged_id = mounted_voucher(store, accession_id, "VCH-3")
    damaged = herbarium.mark_voucher_condition(store, damaged_id, condition="damaged")
    assert damaged.status == "damaged"


def seed_herbarium(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    """Vouchered accession plus a second, unvouchered one."""
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    determine(store, voucher_id)
    type_id = mounted_voucher(
        store,
        seeded_ids["accession"],
        "VCH-TYPE",
        type_status="holotype",
        collected_date="1997-08-20",
    )
    determine(store, type_id, species="durum", date="1998-05-01")
    other_taxon = make_taxon(store, genus="Hordeum", species="vulgare", family="Poaceae")
    other_accession = make_accession(
        store, other_taxon, None, number="ACC-0002", acquisition_source="exchange"
    )
    return {"voucher": voucher_id, "type": type_id, "other": other_accession}
