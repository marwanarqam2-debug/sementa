"""Interchange matching and CLI suites split from test_interchange.

Match reports and the CLI round trips read the packages the
lifecycle suite validates and dispatches; helpers live in
test_interchange.
"""

import pytest

from conftest import make_accession, make_taxon, run_json_line, run_line, seed_cli_accession
from sementa import interchange
from sementa.errors import RuleRefusedError
from sementa.store import Store
from test_interchange import CHECKSUM, add_good, make_package


def _local_accession(store: Store, taxon_id: int, number: str = "ACC-0001") -> int:
    return make_accession(
        store,
        taxon_id,
        None,
        number=number,
        acquisition_source="exchange",
        origin_country="ET",
        biological_status="landrace",
    )


def test_match_report_matched_unmatched_discrepancies(store: Store) -> None:
    taxon_id = make_taxon(store)
    _local_accession(store, taxon_id)
    package_id = make_package(store, direction="inbound", record_count=3, checksum=CHECKSUM)
    add_good(store, package_id, "ACC-0001")
    add_good(store, package_id, "ACC-0002", taxon_name="Hordeum vulgare")
    # Second local accession would match ACC-0002; instead make the
    # discrepancy case a third record reusing a local number shape.
    add_good(store, package_id, "ACC-0003", country_of_origin="KE", biological_status="cultivar")
    _local_accession(store, taxon_id, "ACC-0003")
    provisional = interchange.match_report(store, package_id)
    assert provisional["provisional"] is True
    assert provisional["matched"] == 2 and provisional["unmatched"] == 1
    assert provisional["matched_percent"] == 66.7
    assert provisional["with_discrepancies"] == 1
    matched = provisional["matched_records"]
    assert isinstance(matched, list)
    discrepancy_row = next(row for row in matched if row["accession_number"] == "ACC-0003")
    assert len(discrepancy_row["discrepancies"]) == 2
    interchange.validate_package(store, package_id)
    interchange.dispatch_package(store, package_id)
    interchange.decide_package(store, package_id, outcome="accepted")
    final = interchange.match_report(store, package_id)
    assert final["provisional"] is False and final["package_status"] == "accepted"


def test_match_report_refuses_outbound(store: Store) -> None:
    package_id = make_package(store)
    add_good(store, package_id)
    with pytest.raises(RuleRefusedError, match="outbound"):
        interchange.match_report(store, package_id)


def test_interchange_cli_outbound_round_trip(
    db: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, payload = run_json_line(
        db,
        capsys,
        "interchange create --code PKG-CLI --partner-name Partner --record-count 1"
        " --contact Curator",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "draft"
    code, payload = run_json_line(
        db,
        capsys,
        "interchange add-record 1 --accession-number ACC-0001 --institute-code ETH001"
        " --taxon-name 'Triticum aestivum' --country-of-origin ET"
        " --biological-status landrace --acquisition-date 2024-03-01"
        " --collecting-number COLL-17",
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["validation_status"] == "unchecked"
    code, payload = run_json_line(db, capsys, "interchange validate 1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["passed"] is True and payload["mean_completeness"] == 100.0
    # Dispatch without a checksum is a rule refusal: exit 1.
    assert run_line(db, "interchange dispatch 1") == 1
    code, payload = run_json_line(db, capsys, f"interchange dispatch 1 --checksum {CHECKSUM}")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "sent"
    code, payload = run_json_line(db, capsys, "interchange accept 1 --reason confirmed")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "accepted"
    code, payload = run_json_line(db, capsys, "interchange archive 1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "archived"
    code, payload = run_json_line(db, capsys, "interchange dashboard")
    assert code == 0 and isinstance(payload, dict) and payload["healthy"] is True


def test_interchange_cli_inbound_match_and_refusals(
    db: str,
    capsys: pytest.CaptureFixture[str],
) -> None:
    seed_cli_accession(db)
    code, _ = run_json_line(
        db,
        capsys,
        "interchange create --code PKG-IN --partner-name Partner --direction inbound"
        f" --record-count 2 --checksum {CHECKSUM}",
    )
    assert code == 0
    for number in ("ACC-0001", "ACC-9999"):
        code, _ = run_json_line(
            db,
            capsys,
            f"interchange add-record 1 --accession-number {number} --institute-code ETH001"
            " --taxon-name 'Triticum aestivum' --country-of-origin ET"
            " --biological-status landrace --acquisition-date 2024-03-01"
            " --collecting-number COLL-17",
        )
        assert code == 0
    # Duplicate accession number in one package: conflict, exit 1.
    assert run_line(db, "interchange add-record 1 --accession-number ACC-0001") == 1
    code, payload = run_json_line(db, capsys, "interchange validate 1")
    assert code == 0 and isinstance(payload, dict) and payload["passed"] is True
    code, payload = run_json_line(db, capsys, "interchange dispatch 1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "received"
    code, payload = run_json_line(db, capsys, "interchange match 1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["matched"] == 1 and payload["unmatched"] == 1
    assert payload["matched_percent"] == 50.0 and payload["provisional"] is True
    # Rejecting without a reason is unusable input: argparse exit 2.
    with pytest.raises(SystemExit) as exit_info:
        run_line(db, "interchange reject 1")
    assert exit_info.value.code == 2
    code, payload = run_json_line(db, capsys, "interchange reject 1 --reason 'half unknown'")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "rejected"
    # Unknown package id: not found, exit 1.
    assert run_line(db, "interchange show 9999") == 1
