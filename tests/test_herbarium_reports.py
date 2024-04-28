"""Herbarium reporting and CLI suites split from test_herbarium.

Coverage, type backlog, overdue loans, dashboard, and CLI suites
read the vouchers the registration suite mounts and determines;
helpers live in test_herbarium so both files hold identical sheets.
"""

import datetime

import pytest

from conftest import TODAY, run_json_line, run_line
from sementa import herbarium, herbarium_reports
from sementa.store import Store
from test_herbarium import mounted_voucher, seed_herbarium


def test_coverage_and_unvouchered(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    coverage = herbarium_reports.coverage(store)
    assert coverage["active_accessions"] == 2
    assert coverage["vouchered_accessions"] == 1
    assert coverage["coverage_percent"] == 50.0
    family = coverage["by_family"][0]  # type: ignore[index]
    assert family["family"] == "Poaceae"
    assert family["coverage_percent"] == 50.0
    unvouchered = herbarium_reports.unvouchered_accessions(store)
    assert [row["accession_number"] for row in unvouchered] == ["ACC-0002"]


def test_type_backlog_and_mismatch_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    types = herbarium_reports.type_specimens(store)
    assert [(row["code"], row["type_status"]) for row in types] == [("VCH-TYPE", "holotype")]
    backlog = herbarium_reports.digitisation_backlog(store)
    assert backlog[0]["code"] == "VCH-TYPE"
    assert {row["code"] for row in backlog} == {"VCH-1", "VCH-TYPE"}
    mismatches = herbarium_reports.name_mismatches(store)
    assert [(row["voucher_code"], row["sheet_species"]) for row in mismatches] == [
        ("VCH-TYPE", "durum")
    ]
    assert herbarium_reports.undetermined_vouchers(store) == []
    stale = herbarium_reports.stale_determinations(store, today=TODAY)
    assert [row["voucher_code"] for row in stale] == ["VCH-TYPE"]
    assert float(str(stale[0]["determination_age_years"])) > 25


def test_undetermined_and_accession_vouchers(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    undetermined = herbarium_reports.undetermined_vouchers(store)
    assert [row["code"] for row in undetermined] == ["VCH-1"]
    summary = herbarium.voucher_summary(store, voucher_id)
    assert summary["current_name"] is None
    assert summary["name_matches_accession"] is None
    accession = herbarium.accession_vouchers(store, seeded_ids["accession"])
    assert accession["voucher_count"] == 1
    assert accession["type_specimens"] == 0
    assert accession["vouchers"][0]["current_name"] is None  # type: ignore[index]


def test_overdue_ageing_and_borrowers(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    first = mounted_voucher(store, accession_id, "VCH-1")
    second = mounted_voucher(store, accession_id, "VCH-2")
    third = mounted_voucher(store, accession_id, "VCH-3")
    herbarium.lend_voucher(
        store,
        code="LOAN-1",
        voucher_id=first,
        borrower_institution="Kew",
        loan_date="2026-01-05",
        due_date="2026-02-01",
    )
    herbarium.lend_voucher(
        store,
        code="LOAN-2",
        voucher_id=second,
        borrower_institution="Kew",
        loan_date="2026-05-01",
        due_date="2026-08-01",
    )
    returned_loan = herbarium.lend_voucher(
        store,
        code="LOAN-3",
        voucher_id=third,
        borrower_institution="Paris",
        loan_date="2026-03-01",
        due_date="2026-04-01",
    )
    herbarium.return_voucher(
        store, returned_loan.id, returned_date="2026-03-20", condition="damaged"
    )
    overdue = herbarium_reports.overdue_loans(store, today=TODAY)
    assert [(row["loan_code"], row["days_overdue"]) for row in overdue] == [("LOAN-1", 120)]
    ageing = herbarium_reports.loan_ageing(store, today=TODAY)
    assert ageing["outstanding"] == 2
    assert ageing["buckets"] == {
        "not_due": 1,
        "1_30_days": 0,
        "31_90_days": 0,
        "over_90_days": 1,
    }
    borrowers = {
        row["borrower_institution"]: row for row in herbarium_reports.borrower_performance(store)
    }
    assert borrowers["Kew"]["loans"] == 2
    assert borrowers["Kew"]["outstanding"] == 2
    assert borrowers["Paris"]["damaged_returns"] == 1
    assert borrowers["Paris"]["mean_days_held"] == 19.0


def test_dashboard_flags_attention(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    dashboard = herbarium_reports.herbarium_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["vouchers"] == 2
    assert dashboard["undigitised_types"] == 1
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "without a voucher" in attention
    assert "named differently" in attention


def test_empty_dashboard_is_healthy(store: Store) -> None:
    dashboard = herbarium_reports.herbarium_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is True
    assert dashboard["coverage"]["coverage_percent"] is None  # type: ignore[index]
    assert herbarium_reports.coverage(store)["by_family"] == []


def test_voucher_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "voucher register --code VCH-1 --accession-id 1 --collector Collector"
        " --collected-date 2025-09-14 --country ET --herbarium-code ETH",
    )
    assert code == 0
    assert payload["status"] == "unmounted"  # type: ignore[index]
    assert run_line(db, "voucher mount 1") == 0
    assert (
        run_line(
            db,
            "voucher determine 1 --determined-by Botanist"
            " --determination-date 2025-10-02 --genus Triticum --species aestivum",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "voucher show 1")
    assert code == 0
    assert payload["current_name"] == "Triticum aestivum"  # type: ignore[index]
    assert (
        run_line(
            db,
            "voucher lend --code LOAN-1 --voucher-id 1 --borrower-institution Kew"
            " --loan-date 2022-04-01 --due-date 2022-05-01",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "voucher overdue")
    assert code == 1
    assert payload[0]["loan_code"] == "LOAN-1"  # type: ignore[index]
    assert run_line(db, "voucher return 1 --returned-date 2022-05-20") == 0
    code, payload = run_json_line(db, capsys, "voucher coverage")
    assert code == 0
    assert payload["coverage_percent"] == 100.0  # type: ignore[index]
    code, _payload = run_json_line(db, capsys, "voucher dashboard")
    assert code == 0
    code, payload = run_json_line(db, capsys, "voucher list --status mounted")
    assert [row["code"] for row in payload] == ["VCH-1"]  # type: ignore[union-attr]


def test_voucher_cli_refusals(db: str) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    assert run_line(db, "voucher register --code VCH-1 --accession-id 99") == 1
    assert run_line(db, "voucher show 99") == 1
    assert (
        run_line(
            db,
            "voucher register --code VCH-1 --accession-id 1 --type-status holotype",
        )
        == 0
    )
    assert run_line(db, "voucher mount 1") == 0
    assert (
        run_line(
            db,
            "voucher lend --code LOAN-T --voucher-id 1 --borrower-institution Paris"
            " --loan-date 2022-04-03 --due-date 2022-06-01",
        )
        == 1
    )
    code = run_line(db, "voucher unvouchered")
    assert code == 0
    assert datetime.date(2026, 6, 1) == TODAY
