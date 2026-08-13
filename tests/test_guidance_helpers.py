"""Typed payload helpers: count_of and the facts blocks."""

import dataclasses

import pytest

from sementa import guidance


def test_count_of_counts_sized_payload_entries() -> None:
    assert guidance.count_of([1, 2, 3]) == 3
    assert guidance.count_of(("a",)) == 1
    assert guidance.count_of({"x": 1, "y": 2}) == 2
    assert guidance.count_of("seed") == 4
    assert guidance.count_of([]) == 0


def test_count_of_refuses_unsized_entries() -> None:
    for value in (None, 7, 2.5, object()):
        with pytest.raises(TypeError, match="sized payload entry"):
            guidance.count_of(value)


@dataclasses.dataclass(frozen=True)
class _Lot:
    id: int = 11
    code: str = "LOT-11"
    status: str = "available"
    quantity_seeds: int = 4200


@dataclasses.dataclass(frozen=True)
class _Accession:
    number: str = "ACC-9"


@dataclasses.dataclass(frozen=True)
class _Compartment:
    id: int = 3
    code: str = "GH-3"
    climate_zone: str = "temperate"
    status: str = "active"
    bench_count: int = 14


def test_lot_facts_block() -> None:
    assert guidance.lot_facts(_Lot(), _Accession()) == {
        "lot_id": 11,
        "lot_code": "LOT-11",
        "lot_status": "available",
        "accession_number": "ACC-9",
        "quantity_seeds": 4200,
    }


def test_compartment_facts_block() -> None:
    assert guidance.compartment_facts(_Compartment()) == {
        "compartment_id": 3,
        "compartment_code": "GH-3",
        "climate_zone": "temperate",
        "compartment_status": "active",
        "bench_count": 14,
    }
