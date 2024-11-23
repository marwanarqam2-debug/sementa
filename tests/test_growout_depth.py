"""Grow-out reports, depth, guidance, and the growout CLI group."""

import datetime

import pytest

from conftest import run, run_json, run_json_line, run_line, run_ok, run_ok_line, seed_cli_accession
from sementa import growout, growout_depth, growout_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_growout import (
    active_planting,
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


def test_dashboard_healthy_when_current(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, planting = active_planting(store, seeded_ids["accession"])
    drive_to_returned(store, planting)
    growout.complete_contract(store, contract_id)
    dashboard = growout_reports.growout_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["accession"])
    briefing = growout_depth.briefing(store)
    assert briefing["open_growouts"] == 4 and briefing["awaiting_return"] == 1
    assert briefing["planned_on_unsigned"] == 1
    assert "growers' stores" in str(briefing["reading"])
    draft = growout_depth.contract_briefing(store, ids["institute"])
    assert "none sown until signed" in str(draft["reading"])
    active = growout_depth.contract_briefing(store, ids["baraka"])
    assert "3 planting(s) open, 2 overdue" in str(active["reading"])
    closed = growout_depth.contract_briefing(store, ids["last_year"])
    assert "multiplication 1.2" in str(closed["reading"])
    growout.terminate_contract(store, ids["institute"], reason="funding cut")
    ended = growout_depth.contract_briefing(store, ids["institute"])
    assert "still open" in str(ended["reading"])


def test_briefing_quiet_programme(store: Store) -> None:
    briefing = growout_depth.briefing(store)
    assert briefing["open_growouts"] == 0
    assert "every contracted planting has ended" in str(briefing["reading"])


def test_contract_quality_and_portfolio(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["accession"])
    quality = growout_depth.contract_quality(store, ids["baraka"])
    assert quality["score"] == 70.0  # 100 - 12 awaiting - 10 late - 8 failed
    findings = quality["findings"]
    assert any("overdue for return" in line for line in findings)  # type: ignore[union-attr]
    portfolio = growout_depth.portfolio_quality(store)
    assert [row["contract_code"] for row in portfolio] == ["GC-2026-01", "GC-2026-02"]
    assert portfolio[1]["score"] == 85.0  # unsigned plantings only
    bare = make_contract(
        store, code="GC-2026-09", contact_email="", notes="", grower_name="Solo Grower"
    )
    bare_quality = growout_depth.contract_quality(store, bare)
    assert bare_quality["score"] == 90.0  # missing email and notes


def test_previews(store: Store, seeded_ids: dict[str, int]) -> None:
    ids = seed_programme(store, seeded_ids["accession"])
    ready = growout_depth.activate_preview(store, ids["institute"])
    assert ready["ready"] is True and ready["planned_growouts"] == ["GO-PLAN"]
    assert ready["seed_to_dispatch_grams"] == 200.0
    future = growout_depth.activate_preview(store, ids["institute"], signed_date="2026-07-01")
    assert future["ready"] is False
    assert any("in the future" in line for line in future["blockers"])  # type: ignore[union-attr]
    signed = growout_depth.activate_preview(store, ids["baraka"])
    assert signed["ready"] is False
    blank = growout_depth.return_preview(store, ids["waiting"])
    assert blank["ready"] is False and blank["days_since_harvest"] == 47
    blank_blockers = blank["blockers"]
    assert any("required" in line for line in blank_blockers)  # type: ignore[union-attr]
    excess = growout_depth.return_preview(
        store, ids["waiting"], returned_grams=7500.0, germination_percent=90.0
    )
    excess_blockers = excess["blockers"]
    assert any("exceeds" in line for line in excess_blockers)  # type: ignore[union-attr]
    weak = growout_depth.return_preview(
        store, ids["waiting"], returned_grams=6000.0, germination_percent=60.0
    )
    assert weak["ready"] is False and weak["multiplication_ratio"] == 30.0
    waived = growout_depth.return_preview(
        store,
        ids["waiting"],
        returned_grams=6000.0,
        germination_percent=60.0,
        waiver_reason="irreplaceable",
    )
    assert waived["ready"] is True


def test_guidance_and_methods(store: Store) -> None:
    for phase in (
        "contracting",
        "seed_dispatch",
        "sowing",
        "crop_care",
        "harvest_return",
        "settlement",
    ):
        assert growout_depth.checklist(store, phase)["step_count"] == 15
    for phase in ("quality_control", "records"):
        assert growout_depth.checklist(store, phase)["step_count"] == 15
    with pytest.raises(ValidationError, match="phase"):
        growout_depth.checklist(store, "lunch")
    assert len(growout_depth.glossary(store)["terms"]) == 40  # type: ignore[arg-type]
    assert len(growout_depth.frequently_asked(store)["questions"]) == 16  # type: ignore[arg-type]
    methods = growout_depth.method_notes(store)
    assert methods["germination_floor_percent"] == 70.0
    assert methods["return_grace_days"] == 30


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


def test_growout_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    cli_contract_and_plan(db, "2026-09-15", email=True)
    assert run_line(db, "growout sow 1 --sowing-date 2022-03-01") == 1
    code, payload = run_json_line(db, capsys, "growout preview-activate 1")
    assert code == 0 and payload["ready"] is True  # type: ignore[index]
    run_ok_line(db, "growout activate 1 --signed-date 2022-02-01")
    run_ok_line(db, "growout sow 1 --sowing-date 2022-03-01")
    run_ok_line(db, "growout growing 1")
    run_ok_line(db, "growout harvest 1 --harvested-grams 9000 --harvested-date 2022-04-15")
    assert run_line(db, "growout overdue") == 1  # grace spent, seed still out
    assert run_line(db, "growout dashboard") == 1
    code, payload = run_json_line(
        db, capsys, "growout preview-return 1 --returned-grams 8000 --germination-percent 62"
    )
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    refused = "growout return 1 --returned-grams 8000 --germination-percent 62"
    assert run_line(db, refused) == 1
    run_ok_line(
        db,
        "growout return 1 --returned-grams 8000 --germination-percent 88"
        " --returned-date 2022-05-28",
    )
    assert run_line(db, "growout overdue") == 0
    assert run_line(db, "growout dashboard") == 0
    run_ok_line(db, "growout complete 1")
    code, payload = run_json_line(db, capsys, "growout contract-list --status completed")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json_line(db, capsys, "growout checklist sowing")
    assert code == 0 and payload["phase"] == "sowing"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "growout growout-show 1")
    assert code == 0 and payload["multiplication_ratio"] == 40.0  # type: ignore[index]


def test_growout_cli_due_soon_flagged(db: str) -> None:
    cli_contract_and_plan(db, "2026-06-10")
    run_ok(db, "growout", "activate", "1", "--signed-date", "2026-02-01")
    run_ok(db, "growout", "sow", "1", "--sowing-date", "2026-03-01")
    assert run(db, "growout", "due-soon") == 1  # harvest inside the window
    assert run(db, "growout", "overdue") == 0
    assert run(db, "growout", "terminate", "1", "--reason", "farm sold") == 0
    assert run(db, "growout", "dashboard") == 1  # open planting stranded


def test_growout_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("growout", "glossary"),
        ("growout", "faq"),
        ("growout", "methods"),
        ("growout", "workload"),
        ("growout", "seasons"),
        ("growout", "yields"),
        ("growout", "briefing"),
        ("growout", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "growout", "dashboard") == 0  # empty programme is healthy
    assert run(db, "growout", "overdue") == 0
    assert run(db, "growout", "due-soon") == 0
    code, payload = run_json(db, capsys, "growout", "growout-list")
    assert code == 0 and payload == []


def test_briefing_reading_variants(store: Store, seeded_ids: dict[str, int]) -> None:
    accession = seeded_ids["accession"]
    draft = make_contract(store, code="GC-DRAFT")
    make_growout(store, draft, accession, code="GO-UNSIGNED")
    unsigned = growout_depth.briefing(store)
    assert "unsigned contracts" in str(unsigned["reading"])
    growout.activate_contract(store, draft, signed_date="2026-02-01")
    planting = growout.get_growout_by_code(store, "GO-UNSIGNED")
    growout.sow_growout(store, planting.id, sowing_date="2026-03-01")
    calm = growout_depth.briefing(store)
    assert "none late" in str(calm["reading"])
    late_contract = make_active_contract(store, code="GC-LATE")
    late = make_growout(
        store, late_contract, accession, code="GO-STANDING", expected_harvest_date="2026-05-20"
    )
    growout.sow_growout(store, late, sowing_date="2026-03-01")
    standing = growout_depth.briefing(store)
    assert "past expected harvest" in str(standing["reading"])


def test_return_blocker_numeric_edges(store: Store, seeded_ids: dict[str, int]) -> None:
    contract_id, planting = active_planting(store, seeded_ids["accession"])
    growout.sow_growout(store, planting, sowing_date="2026-03-01")
    growout.mark_growing(store, planting)
    growout.harvest_growout(store, planting, harvested_grams=9000.0, harvested_date="2026-05-20")
    negative = growout.return_blockers(
        store, planting, returned_grams=-1.0, germination_percent=90.0
    )
    assert any("must be positive" in line for line in negative)
    impossible = growout.return_blockers(
        store, planting, returned_grams=100.0, germination_percent=120.0
    )
    assert any("between 0 and 100" in line for line in impossible)


def test_analysis_trend_reliability_crops(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import growout_analysis

    assert growout_analysis.multiplication_trend(store) == []
    assert growout_analysis.grower_reliability(store) == []
    assert growout_analysis.crop_summary(store) == []
    seed_programme(store, seeded_ids["accession"])
    trend = growout_analysis.multiplication_trend(store)
    assert trend and trend[0]["season_year"] == 2025
    assert all(row["average_multiplication"] > 0 for row in trend)  # type: ignore[operator]
    reliability = growout_analysis.grower_reliability(store)
    assert reliability[0]["reliability_score"] <= reliability[-1]["reliability_score"]  # type: ignore[operator]
    crops = growout_analysis.crop_summary(store)
    assert crops[0]["plantings"] >= 1
    assert crops[0]["overall_multiplication"] is not None


def test_return_forecast_orders_risk(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import growout_analysis

    assert growout_analysis.return_forecast(store) == []
    seed_programme(store, seeded_ids["accession"])
    forecast = growout_analysis.return_forecast(store)
    assert forecast
    risks = [row["risk"] for row in forecast]
    assert risks == sorted(risks, key={"overdue": 0, "due_soon": 1, "on_track": 2}.get)
    assert all("return_deadline" in row for row in forecast)
