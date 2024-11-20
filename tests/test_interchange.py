"""Passport-data interchange: packages, validation, verdicts, matching."""

import pytest

from conftest import TODAY
from sementa import interchange
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

CHECKSUM = "a" * 64
GOOD: dict[str, object] = dict(
    institute_code="ETH001",
    taxon_name="Triticum aestivum",
    country_of_origin="ET",
    biological_status="landrace",
    acquisition_date="2024-03-01",
    collecting_number="COLL-17",
)


def make_package(store: Store, code: str = "PKG-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code, partner_name="Partner Genebank", record_count=1, contact="Curator"
    )
    return interchange.create_package(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def add_good(store: Store, package_id: int, number: str = "ACC-0001", **overrides: object) -> int:
    fields = {**GOOD, **overrides}
    return interchange.add_record(store, package_id, accession_number=number, **fields).id  # type: ignore[arg-type]


def validated_package(store: Store, code: str = "PKG-1", **overrides: object) -> int:
    package_id = make_package(store, code, **overrides)
    add_good(store, package_id)
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is True
    return package_id


def test_create_list_and_identity_rules(store: Store) -> None:
    package_id = make_package(store, direction="inbound", standard="EURISCO")
    package = interchange.get_package(store, package_id)
    assert package.status == "draft" and package.outbound is False
    assert interchange.get_package_by_code(store, "PKG-1").id == package_id
    assert [row.code for row in interchange.list_packages(store, direction="inbound")] == ["PKG-1"]
    assert interchange.list_packages(store, standard="Genesys") == []
    with pytest.raises(ConflictError, match="already exists"):
        make_package(store)
    with pytest.raises(ValidationError, match="direction"):
        make_package(store, "PKG-2", direction="sideways")
    with pytest.raises(ValidationError, match="standard"):
        make_package(store, "PKG-2", standard="MCPD_v9")
    with pytest.raises(ValidationError, match="sha256"):
        make_package(store, "PKG-2", checksum="not-a-digest")
    with pytest.raises(ValidationError, match="record_count"):
        make_package(store, "PKG-2", record_count=-1)
    with pytest.raises(NotFoundError):
        interchange.get_package(store, 9999)


def test_revise_package_draft_only(store: Store) -> None:
    package_id = make_package(store, checksum=CHECKSUM)
    revised = interchange.revise_package(store, package_id, record_count=4, contact="New Lead")
    assert revised.record_count == 4 and revised.contact == "New Lead"
    cleared = interchange.revise_package(store, package_id, clear_checksum=True)
    assert cleared.checksum == ""
    with pytest.raises(ValidationError, match="not both"):
        interchange.revise_package(store, package_id, checksum=CHECKSUM, clear_checksum=True)
    with pytest.raises(ValidationError, match="nothing to revise"):
        interchange.revise_package(store, package_id)
    interchange.revise_package(store, package_id, record_count=1)
    add_good(store, package_id)
    interchange.validate_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        interchange.revise_package(store, package_id, contact="Too Late")


def test_add_and_remove_records(store: Store) -> None:
    package_id = make_package(store, record_count=2)
    record_id = add_good(store, package_id)
    with pytest.raises(ConflictError, match="already has a record"):
        add_good(store, package_id)
    messy = interchange.add_record(
        store, package_id, accession_number="PGR-9", country_of_origin="Ethiopia"
    )
    assert messy.validation_status == "unchecked" and messy.completeness_score == 0
    interchange.validate_package(store, package_id)
    assert interchange.list_issues(store, package_id)
    package = interchange.remove_record(store, messy.id)
    assert package.code == "PKG-1"
    assert [row.id for row in interchange.list_records(store, package_id)] == [record_id]
    assert all(issue.record_id != messy.id for issue in interchange.list_issues(store, package_id))
    with pytest.raises(NotFoundError):
        interchange.get_record(store, messy.id)


@pytest.mark.parametrize(
    ("overrides", "score", "status"),
    [
        ({}, 100.0, "valid"),
        ({"collecting_number": ""}, 85.7, "warning"),
        ({"biological_status": "unknown"}, 100.0, "warning"),
        ({"taxon_name": "Triticum"}, 100.0, "warning"),
        ({"country_of_origin": ""}, 85.7, "error"),
        ({"country_of_origin": "et"}, 85.7, "error"),
        ({"country_of_origin": "", "collecting_number": ""}, 71.4, "error"),
        ({"taxon_name": "triticum aestivum"}, 85.7, "error"),
        ({"biological_status": "cultivated"}, 85.7, "error"),
        ({"acquisition_date": "2027-01-01"}, 85.7, "error"),
        ({"acquisition_date": "March 2024"}, 85.7, "error"),
        ({"institute_code": "eth 001"}, 85.7, "error"),
    ],
)
def test_assess_record_scoring(
    store: Store,
    overrides: dict[str, object],
    score: float,
    status: str,
) -> None:
    package_id = make_package(store)
    record_id = add_good(store, package_id, **overrides)
    assessed = interchange.assess_record(interchange.get_record(store, record_id), today=TODAY)
    assert assessed["completeness_score"] == score
    assert assessed["validation_status"] == status
    findings = assessed["findings"]
    assert isinstance(findings, list)
    assert bool(findings) is (status != "valid")


def test_validate_passes_with_warnings_and_stamps_date(store: Store) -> None:
    package_id = make_package(store)
    add_good(store, package_id, collecting_number="")
    result = interchange.validate_package(store, package_id)
    assert result == {
        "package_code": "PKG-1",
        "status": "validated",
        "passed": True,
        "records": 1,
        "declared_record_count": 1,
        "count_matches": True,
        "valid": 0,
        "warning": 1,
        "error": 0,
        "open_errors": 0,
        "open_warnings": 1,
        "mean_completeness": 85.7,
    }
    package = interchange.get_package(store, package_id)
    assert package.status == "validated" and package.validated_date == TODAY
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        interchange.validate_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="belongs in draft"):
        add_good(store, package_id, "ACC-0002")


@pytest.mark.parametrize(
    ("record_count", "records", "fragment"),
    [(0, 1, "undeclared"), (3, 1, "does not match"), (1, 0, "no records")],
)
def test_validate_held_by_count_rules(
    store: Store,
    record_count: int,
    records: int,
    fragment: str,
) -> None:
    package_id = make_package(store, record_count=record_count)
    for index in range(records):
        add_good(store, package_id, f"ACC-000{index + 1}")
    result = interchange.validate_package(store, package_id)
    assert result["passed"] is False and result["status"] == "draft"
    assert result["count_matches"] is False and result["open_errors"] == 1
    issues = interchange.list_issues(store, package_id)
    assert len(issues) == 1 and issues[0].record_id is None
    assert issues[0].field_name == "record_count" and fragment in issues[0].message
