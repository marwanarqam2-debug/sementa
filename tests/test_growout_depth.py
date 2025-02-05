"""Grow-out reports, depth, guidance, and the growout CLI group."""

import datetime

import pytest

from conftest import run_ok_line, seed_cli_accession
from sementa import growout, growout_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_growout import (
    drive_to_returned,
    make_active_contract,
    make_contract,
    make_growout,
)


def seed_programme(store: Store, accession_id: int) -> dict[str, int]:
    """Two 2022 contracts plus a closed 2025 season with a waived lot."""
    baraka = make_active_contract(store)
    returned = make_growout(store, baraka, accession_id, code="GO-RET")
    drive_to_returned(store, returned)
    waiting = make_growout(store, baraka, accession_id, code="GO-WAIT")
    growout.sow_growout(store, waiting, sowing_date="2026-03-01")
    growout.mark_growing(store, waiting)
    growout.harvest_growout(store, waiting, harvested_grams=7000.0, harvested_date="2026-04-15")
    late = make_growout(
        store, baraka, accession_id, code="GO-LATE", expected_harvest_date="2026-05-20"
    )
    growout.sow_growout(store, late, sowing_date="2026-03-01")
    growout.mark_growing(store, late)
    soon = make_growout(
        store, baraka, accession_id, code="GO-SOON", expected_harvest_date="2026-06-10"
    )
    growout.sow_growout(store, soon, sowing_date="2026-03-01")
    failed = make_growout(store, baraka, accession_id, code="GO-FAIL")
    growout.sow_growout(store, failed, sowing_date="2026-03-01")
    growout.fail_growout(store, failed, reason="armyworm, stand destroyed")
    institute = make_contract(
        store,
        code="GC-2026-02",
        grower_name="Drylands Institute",
        grower_type="institute",
        country="ET",
        payment_terms="fixed_fee",
    )
    planned = make_growout(store, institute, accession_id, code="GO-PLAN")
    last_year = make_contract(store, code="GC-2025-01", season_year=2025, grower_name="Baraka Farm")
    growout.activate_contract(store, last_year, signed_date="2025-02-01")
    weak = make_growout(
        store,
        last_year,
        accession_id,
        code="GO-WEAK",
        crop_name="millet",
        seed_sent_grams=1000.0,
        expected_harvest_date="2025-09-15",
    )
    growout.sow_growout(store, weak, sowing_date="2025-03-01")
    growout.mark_growing(store, weak)
    growout.harvest_growout(store, weak, harvested_grams=1500.0, harvested_date="2025-09-01")
    growout.return_growout(
        store,
        weak,
        returned_grams=1200.0,
        germination_percent=62.0,
        returned_date="2025-09-20",
        waiver_reason="only surviving lot",
    )
    growout.complete_contract(store, last_year)
    return {
        "baraka": baraka,
        "institute": institute,
        "last_year": last_year,
        "waiting": waiting,
        "late": late,
        "planned": planned,
    }


def test_overdue_two_clocks(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    overdue = growout_reports.overdue_returns(store)
    assert [row["code"] for row in overdue] == ["GO-WAIT", "GO-LATE"]
    assert overdue[0]["overdue_kind"] == "awaiting_return"
    assert overdue[0]["days_overdue"] == 17  # harvested 04-15 + 30 grace, today 06-01
    assert overdue[0]["grower_name"] == "Baraka Farm"
    assert overdue[1]["overdue_kind"] == "harvest_late"
    assert overdue[1]["days_overdue"] == 12  # expected 05-20
    generous = growout_reports.overdue_returns(store, grace_days=60)
    assert [row["code"] for row in generous] == ["GO-LATE"]
    with pytest.raises(ValidationError, match="grace_days"):
        growout_reports.overdue_returns(store, grace_days=-1)
    later = growout_reports.overdue_returns(store, today=datetime.date(2026, 6, 20))
    assert "GO-SOON" in [row["code"] for row in later]


def test_harvest_due_soon(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    soon = growout_reports.harvest_due_soon(store)
    assert [row["code"] for row in soon] == ["GO-SOON"]
    assert soon[0]["days_to_expected_harvest"] == 9
    assert growout_reports.harvest_due_soon(store, within_days=3) == []
    with pytest.raises(ValidationError, match="within_days"):
        growout_reports.harvest_due_soon(store, within_days=999)


def test_grower_workload(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    workload = growout_reports.grower_workload(store)
    assert [row["contract_code"] for row in workload] == ["GC-2026-01", "GC-2026-02"]
    baraka = workload[0]
    assert baraka["open_growouts"] == 3 and baraka["overdue"] == 2
    assert baraka["awaiting_return"] == 1 and baraka["in_ground"] == 2
    assert baraka["open_area_hectares"] == 1.5 and baraka["seed_out_grams"] == 600.0
    assert baraka["next_expected_harvest"] == "2026-05-20"
    institute = workload[1]
    assert institute["planned"] == 1 and institute["contract_status"] == "draft"


def test_season_summary_arithmetic(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    seasons = {row["season_year"]: row for row in growout_reports.season_summary(store)}
    current = seasons[2026]
    assert current["contracts"] == 2 and current["growouts"] == 6
    assert current["returned"] == 1 and current["failed"] == 1
    assert current["harvested"] == 1 and current["growing"] == 1
    assert current["seed_sent_grams"] == 1200.0
    assert current["returned_grams"] == 8000.0
    assert current["multiplication_ratio"] == 6.667
    assert current["mean_germination_percent"] == 88.0
    assert current["failure_rate_percent"] == 16.7
    previous = seasons[2025]
    assert previous["multiplication_ratio"] == 1.2
    assert previous["mean_germination_percent"] == 62.0
    assert previous["failure_rate_percent"] == 0.0


def test_yield_report_flags(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    report = growout_reports.yield_report(store)
    lots = report["returned_lots"]
    assert [lot["code"] for lot in lots] == ["GO-WEAK", "GO-RET"]  # weakest first
    assert lots[0]["low_multiplication"] is True
    assert lots[0]["below_germination_floor"] is True
    assert lots[1]["multiplication_ratio"] == 40.0
    assert report["low_multiplication_lots"] == 1
    assert report["below_floor_lots"] == 1
    by_crop = {row["crop_name"]: row for row in report["by_crop"]}
    assert by_crop["millet"]["mean_germination_percent"] == 62.0
    assert by_crop["sorghum"]["multiplication_ratio"] == 40.0
    weak = growout_reports.low_germination_returns(store)
    assert [row["code"] for row in weak] == ["GO-WEAK"]


def test_failure_summary_and_status_counts(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_programme(store, seeded_ids["accession"])
    failures = growout_reports.failure_summary(store)
    assert len(failures) == 1
    assert failures[0]["crop_name"] == "sorghum" and failures[0]["failed"] == 1
    assert failures[0]["codes"] == ["GO-FAIL"]
    counts = growout_reports.status_counts(store)
    assert counts["contracts_by_status"] == {
        "draft": 1,
        "active": 1,
        "completed": 1,
        "terminated": 0,
    }
    assert counts["growouts_by_status"]["returned"] == 2


def test_contract_summary_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["accession"])
    summary = growout_reports.contract_summary(store, ids["baraka"])
    assert summary["open_growouts"] == 3
    assert summary["overdue_growouts"] == ["GO-WAIT", "GO-LATE"]
    assert summary["seed_sent_grams"] == 1000.0
    assert summary["returned_grams"] == 8000.0
    assert summary["multiplication_ratio"] == 8.0
    assert len(summary["completion_blockers"]) == 3
    dashboard = growout_reports.growout_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "overdue for return" in attention
    assert "unsigned" in attention and "germination floor" in attention
    assert dashboard["contracts_by_status"]["draft"] == 1  # type: ignore[index]


def cli_contract_and_plan(db: str, harvest: str, *, email: bool = False) -> None:
    """Contract GC-2026-01 plus planting GO-2026-01 through the CLI."""
    seed_cli_accession(db)
    contact = " --contact-email grower@example.org" if email else ""
    run_ok_line(
        db,
        "growout contract-add --code GC-2026-01 --grower-name 'Baraka Farm'"
        f" --grower-type farm --country KE --season-year 2022 --payment-terms per_kg{contact}",
    )
    run_ok_line(
        db,
        "growout plan --code GO-2026-01 --contract-id 1 --accession-id 1"
        " --crop-name sorghum --area-hectares 0.5 --seed-sent-grams 200"
        f" --expected-harvest-date {harvest}",
    )
