"""Growout lifecycle cases."""

import datetime

import pytest

from sementa import growout
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store
from test_growout import (
    TODAY,
    active_planting,
    drive_to_harvested,
    drive_to_returned,
    make_active_contract,
    make_contract,
    make_growout,
)


def test_sow_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    draft = make_contract(store)
    planting = make_growout(store, draft, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="cannot be sown"):
        growout.sow_growout(store, planting, sowing_date="2026-03-01")
    growout.activate_contract(store, draft, signed_date="2026-02-01")
    with pytest.raises(ValidationError, match="in the future"):
        growout.sow_growout(store, planting, sowing_date="2026-06-02")
    with pytest.raises(ValidationError, match="after expected_harvest_date"):
        growout.sow_growout(
            store, planting, sowing_date="2026-09-16", today=datetime.date(2026, 10, 1)
        )
    sown = growout.sow_growout(store, planting, sowing_date="2026-03-01")
    assert sown.status == "sown" and sown.sowing_date == datetime.date(2026, 3, 1)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.sow_growout(store, planting)


def test_sow_under_terminated_contract_refused(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, planting = active_planting(store, seeded_ids["accession"])
    growout.terminate_contract(store, contract_id, reason="dispute over payment")
    with pytest.raises(RuleRefusedError, match="terminated"):
        growout.sow_growout(store, planting, sowing_date="2026-03-01")
    # The planting itself stays open for accounting, then fails honestly.
    assert growout.get_growout(store, planting).open
    growout.fail_growout(store, planting, reason="contract terminated pre-sowing")
    assert not growout.get_growout(store, planting).open


def test_growing_and_harvest_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    _contract_id, planting = active_planting(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.mark_growing(store, planting)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.harvest_growout(store, planting, harvested_grams=100.0)
    growout.sow_growout(store, planting, sowing_date="2026-03-01")
    growing = growout.mark_growing(store, planting, notes="even emergence")
    assert growing.status == "growing" and "even emergence" in growing.notes
    with pytest.raises(ValidationError, match="harvested_grams"):
        growout.harvest_growout(store, planting, harvested_grams=0)
    with pytest.raises(ValidationError, match="predates sowing_date"):
        growout.harvest_growout(store, planting, harvested_grams=100.0, harvested_date="2026-02-01")
    with pytest.raises(ValidationError, match="in the future"):
        growout.harvest_growout(store, planting, harvested_grams=100.0, harvested_date="2026-06-02")
    harvested = growout.harvest_growout(
        store, planting, harvested_grams=9000.0, harvested_date="2026-05-20"
    )
    assert harvested.harvest_grams_per_hectare == 18000.0
    assert harvested.multiplication_ratio is None
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.cancel_growout(store, planting, reason="changed our minds")


def test_return_happy_path_and_derived(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, planting = active_planting(store, seeded_ids["accession"])
    drive_to_returned(store, planting)
    returned = growout.get_growout_by_code(store, "GO-2026-01")
    assert returned.status == "returned" and not returned.open
    assert returned.multiplication_ratio == 40.0  # 8000 back from 200 sent
    assert returned.germination_below_floor is False
    row = returned.as_dict()
    assert row["returned_date"] == "2026-05-28" and row["open"] is False
    growout.complete_contract(store, contract_id)  # season can close now


def test_return_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    _contract_id, planting = active_planting(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="only a harvested"):
        growout.return_growout(store, planting, returned_grams=100.0, germination_percent=90.0)
    drive_to_harvested(store, planting)  # 9000g harvested 2022-05-20
    with pytest.raises(ValidationError, match="returned_grams"):
        growout.return_growout(store, planting, returned_grams=0, germination_percent=90.0)
    with pytest.raises(ValidationError, match="germination_percent"):
        growout.return_growout(store, planting, returned_grams=100.0, germination_percent=101.0)
    with pytest.raises(RuleRefusedError, match="exceeds harvested"):
        growout.return_growout(store, planting, returned_grams=9001.0, germination_percent=90.0)
    with pytest.raises(ValidationError, match="predates harvested_date"):
        growout.return_growout(
            store,
            planting,
            returned_grams=8000.0,
            germination_percent=90.0,
            returned_date="2026-05-19",
        )
    with pytest.raises(ValidationError, match="in the future"):
        growout.return_growout(
            store,
            planting,
            returned_grams=8000.0,
            germination_percent=90.0,
            returned_date="2026-06-02",
        )
    exact = growout.return_growout(store, planting, returned_grams=9000.0, germination_percent=90.0)
    assert exact.returned_date == TODAY  # defaults to frozen today


def test_return_germination_floor_and_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, planting = active_planting(store, seeded_ids["accession"])
    drive_to_harvested(store, planting)
    with pytest.raises(RuleRefusedError, match="below the 70"):
        growout.return_growout(store, planting, returned_grams=8000.0, germination_percent=62.0)
    assert growout.get_growout(store, planting).status == "harvested"
    waived = growout.return_growout(
        store,
        planting,
        returned_grams=8000.0,
        germination_percent=62.0,
        waiver_reason="only surviving lot of this accession",
    )
    assert waived.germination_below_floor is True
    assert "germination waiver (62.0%): only surviving lot" in waived.notes
    at_floor = make_growout(store, contract_id, seeded_ids["accession"], code="GO-2026-02")
    drive_to_harvested(store, at_floor)
    banked = growout.return_growout(
        store, at_floor, returned_grams=5000.0, germination_percent=70.0
    )
    assert banked.germination_below_floor is False  # floor itself passes


def test_fail_and_cancel_reasons(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id = make_active_contract(store)
    accession = seeded_ids["accession"]
    planned = make_growout(store, contract_id, accession, code="GO-A")
    with pytest.raises(ValidationError, match="reason"):
        growout.cancel_growout(store, planned, reason="")
    cancelled = growout.cancel_growout(store, planned, reason="field reallocated")
    assert cancelled.status == "cancelled"
    assert "cancelled: field reallocated" in cancelled.notes
    growing = make_growout(store, contract_id, accession, code="GO-B")
    growout.sow_growout(store, growing, sowing_date="2026-03-01")
    failed = growout.fail_growout(store, growing, reason="drought, stand lost")
    assert failed.status == "failed" and "failed: drought" in failed.notes
    harvested = make_growout(store, contract_id, accession, code="GO-C")
    drive_to_harvested(store, harvested)
    spoiled = growout.fail_growout(store, harvested, reason="mould in drying")
    assert spoiled.status == "failed" and spoiled.harvested_grams == 9000.0
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.fail_growout(store, harvested, reason="again")
    returned = make_growout(store, contract_id, accession, code="GO-D")
    drive_to_returned(store, returned)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        growout.cancel_growout(store, returned, reason="too late")


def test_listing_filters_and_helpers(store: Store, seeded_ids: dict[str, int]) -> None:
    first = make_active_contract(store)
    second = make_contract(
        store,
        code="GC-2026-02",
        grower_name="Institute of Drylands",
        grower_type="institute",
        country="ET",
        payment_terms="fixed_fee",
    )
    accession = seeded_ids["accession"]
    make_growout(store, first, accession, code="GO-A", crop_name="sorghum")
    returned = make_growout(store, first, accession, code="GO-B", crop_name="millet")
    drive_to_returned(store, returned)
    make_growout(store, second, accession, code="GO-C", crop_name="sorghum")
    assert [c.code for c in growout.list_contracts(store, grower_type="institute")] == [
        "GC-2026-02"
    ]
    assert len(growout.list_contracts(store, season_year=2026)) == 2
    assert len(growout.list_contracts(store, country="KE")) == 1
    assert [g.code for g in growout.list_growouts(store, crop_name="sorghum")] == ["GO-A", "GO-C"]
    assert len(growout.contract_growouts(store, first)) == 2
    assert growout.growouts_by_status(store, first) == {
        "planned": 1,
        "sown": 0,
        "growing": 0,
        "harvested": 0,
        "returned": 1,
        "failed": 0,
        "cancelled": 0,
    }
    assert [g.code for g in growout.open_growouts(store)] == ["GO-A", "GO-C"]
    assert [g.code for g in growout.open_growouts(store, contract_id=second)] == ["GO-C"]
    with pytest.raises(ValidationError, match="status"):
        growout.list_growouts(store, status="thriving")
    with pytest.raises(NotFoundError):
        growout.contract_growouts(store, 9999)


def test_blocker_helpers_agree_with_operations(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id = make_contract(store)
    assert growout.activation_blockers(store, contract_id) == []
    future = growout.activation_blockers(store, contract_id, signed_date="2026-07-01")
    assert len(future) == 1 and "in the future" in future[0]
    growout.activate_contract(store, contract_id, signed_date="2026-02-01")
    again = growout.activation_blockers(store, contract_id)
    assert len(again) == 1 and "only a draft" in again[0]
    planting = make_growout(store, contract_id, seeded_ids["accession"])
    early = growout.return_blockers(store, planting)
    assert any("only a harvested" in line for line in early)
    assert any("returned_grams is required" in line for line in early)
    assert any("germination_percent is required" in line for line in early)
    drive_to_harvested(store, planting)
    assert (
        growout.return_blockers(store, planting, returned_grams=8000.0, germination_percent=88.0)
        == []
    )
    excess = growout.return_blockers(
        store, planting, returned_grams=9500.0, germination_percent=88.0
    )
    assert any("exceeds harvested" in line for line in excess)
    weak = growout.return_blockers(store, planting, returned_grams=8000.0, germination_percent=55.0)
    assert any("waiver" in line for line in weak)
    assert (
        growout.return_blockers(
            store,
            planting,
            returned_grams=8000.0,
            germination_percent=55.0,
            waiver_reason="irreplaceable",
        )
        == []
    )
