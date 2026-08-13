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


def test_number_of_reads_numbers_and_absence() -> None:
    assert guidance.number_of(12) == 12.0
    assert guidance.number_of(2.5) == 2.5
    assert guidance.number_of(None) == 0.0
    for value in ("12", True, [1]):
        with pytest.raises(TypeError, match="numeric payload entry"):
            guidance.number_of(value)


def test_joined_checks_text_entries() -> None:
    assert guidance.joined(["RUN-1", "RUN-2"]) == "RUN-1, RUN-2"
    assert guidance.joined(("a", "b"), separator="; ") == "a; b"
    assert guidance.joined([]) == ""
    with pytest.raises(TypeError, match="list payload entry"):
        guidance.joined("RUN-1")
    with pytest.raises(TypeError, match="text payload entries"):
        guidance.joined(["RUN-1", 2])


def test_first_row_checks_shape() -> None:
    assert guidance.first_row([{"week_start": "2026-06-01"}]) == {"week_start": "2026-06-01"}
    for value in ([], "rows", [7], None):
        with pytest.raises(TypeError):
            guidance.first_row(value)
