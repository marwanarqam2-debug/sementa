"""Schema validation: coercion, aggregation, accession import wiring."""

import datetime

from sementa import accessions, taxa, transfer
from sementa import schema_validation as sv

SCHEMA = (
    sv.FieldSpec("code", required=True, pattern=r"[A-Z]+-\d+", max_length=12),
    sv.FieldSpec("count", kind="integer", minimum=0, maximum=100),
    sv.FieldSpec("ratio", kind="number", minimum=0.0, maximum=1.0),
    sv.FieldSpec("when", kind="date"),
    sv.FieldSpec("flag", kind="boolean"),
    sv.FieldSpec("kind", choices=("a", "b")),
)


def test_coerces_types() -> None:
    result = sv.validate_row(
        SCHEMA,
        {
            "code": "ABC-12",
            "count": "7",
            "ratio": "0.5",
            "when": "2026-06-01",
            "flag": "yes",
            "kind": "b",
        },
        line=2,
    )
    assert result.ok
    assert result.values["count"] == 7
    assert result.values["ratio"] == 0.5
    assert result.values["when"] == datetime.date(2026, 6, 1)
    assert result.values["flag"] is True


def test_aggregates_every_error() -> None:
    result = sv.validate_row(
        SCHEMA,
        {
            "code": "lower",
            "count": "101",
            "ratio": "x",
            "when": "June",
            "flag": "maybe",
            "kind": "c",
            "extra": "1",
        },
        line=5,
    )
    assert not result.ok
    fields = {error.field for error in result.errors}
    assert fields == {"code", "count", "ratio", "when", "flag", "kind", "extra"}
    assert all(str(error).startswith("line 5: ") for error in result.errors)
    summary = sv.error_summary([result])
    assert summary["errors"] == 7


def test_blank_optional_is_none_blank_required_errors() -> None:
    result = sv.validate_row(SCHEMA, {"code": ""}, line=2)
    assert [error.field for error in result.errors] == ["code"]
    ok = sv.validate_row(SCHEMA, {"code": "ABC-1"}, line=2)
    assert ok.ok
    assert ok.values["count"] is None


def test_validate_rows_line_numbers() -> None:
    results = sv.validate_rows(SCHEMA, [{"code": "ABC-1"}, {"code": ""}])
    assert [result.line for result in results] == [2, 3]
    assert results[0].ok and not results[1].ok


def test_import_rejects_out_of_range_coordinates(store) -> None:  # type: ignore[no-untyped-def]
    text = (
        "number,genus,species,acquisition_date,latitude,longitude\n"
        "ACC-1,Zea,mays,2026-01-01,91,0\n"
    )
    result = transfer.import_accessions_csv(store, text)
    assert result.imported == 0
    assert result.failed == 1
    assert "latitude" in result.errors[0]


def test_import_keeps_zero_coordinates_and_blank_pair(store) -> None:  # type: ignore[no-untyped-def]
    taxa.create_taxon(store, genus="Zea", species="mays", family="Poaceae")
    text = (
        "number,genus,species,acquisition_date,latitude,longitude\n"
        "ACC-GULF,Zea,mays,2026-01-01,0.0,0.0\n"
        "ACC-NONE,Zea,mays,2026-01-02,,\n"
    )
    result = transfer.import_accessions_csv(store, text)
    assert result.imported == 2
    assert result.failed == 0
    gulf = accessions.get_accession_by_number(store, "ACC-GULF")
    assert gulf.latitude == 0.0
    assert gulf.longitude == 0.0
    unrecorded = accessions.get_accession_by_number(store, "ACC-NONE")
    assert unrecorded.latitude is None
    assert unrecorded.longitude is None
