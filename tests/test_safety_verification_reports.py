"""Safety-verification reporting and CLI suites split from the core suite.

Coverage, overdue rounds, discrepancy reports, dashboard, and the
CLI round trip read the rounds the lifecycle suite plans and
observes; helpers and the site fixture live in
test_safety_verification.
"""

import datetime

import pytest

from conftest import run_json_line, run_ok_line, seed_cli_accession
from sementa import safety_verification as verify
from sementa import safety_verification_cases as cases
from sementa import safety_verification_reports as reports
from sementa.store import Store
from test_safety_verification import add_deposit, only_item, open_round, site_id

__all__ = ["site_id"]

TODAY = datetime.date(2026, 6, 1)


def test_site_coverage_never_and_stale(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    confirmed = add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id)
    item = only_item(store, round_id)
    assert item.safety_deposit_id == confirmed
    cases.record_observation(store, item.id, condition="intact", observed_seeds=1000)
    coverage = reports.site_coverage(store, site_id, interval_years=5, today=TODAY)
    assert coverage["eligible_deposits"] == 2
    assert coverage["confirmed_within_interval"] == 1
    assert coverage["coverage_percent"] == 50.0
    assert len(coverage["never_confirmed"]) == 1  # type: ignore[arg-type]
    assert coverage["stale_confirmations"] == []
    # Six years on, the same confirmation is stale, not never.
    later = reports.site_coverage(store, site_id, interval_years=5, today=datetime.date(2032, 6, 2))
    assert later["coverage_percent"] == 0.0
    assert len(later["stale_confirmations"]) == 1  # type: ignore[arg-type]
    rows = reports.coverage_by_site(store, today=TODAY)
    assert rows[0]["site_code"] == "PARTNER-1"


def test_overdue_rounds_boundary(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    verify.plan_round(
        store,
        code="VR-LATE",
        partner_site_id=site_id,
        scheduled_date="2026-05-20",
        sample_size=1,
        verifier="V",
    )
    verify.plan_round(
        store,
        code="VR-TODAY",
        partner_site_id=site_id,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier="V",
    )
    overdue = reports.overdue_rounds(store, today=TODAY)
    assert [row["round_code"] for row in overdue] == ["VR-LATE"]
    assert overdue[0]["days_overdue"] == 12 and overdue[0]["pending_items"] == 1


def test_discrepancy_reports_and_dashboard(
    store: Store, seeded_ids: dict[str, int], site_id: int
) -> None:
    add_deposit(store, seeded_ids, site_id, verified="2023-01-01")
    add_deposit(store, seeded_ids, site_id, verified="2024-01-01")
    round_id = open_round(store, site_id, sample_size=2)
    items = verify.list_items(store, round_id)
    cases.record_observation(store, items[0].id, condition="missing")
    cases.record_observation(store, items[1].id, condition="damaged", observed_seeds=1000)
    open_rows = reports.open_discrepancies(store, today=TODAY)
    assert [row["severity"] for row in open_rows] == ["critical", "minor"]
    assert open_rows[0]["age_days"] == 0
    critical_only = reports.open_discrepancies(store, severity="critical", today=TODAY)
    assert len(critical_only) == 1
    summary = reports.discrepancy_summary(store)
    assert summary["cases"] == 2 and summary["closed_percent"] == 0.0
    assert summary["by_condition"] == {"damaged": 1, "missing": 1}
    census = reports.condition_census(store)
    assert census["by_condition"]["missing"] == 1  # type: ignore[index]
    outcomes = reports.method_outcomes(store)
    assert outcomes[0]["method"] == "count"
    assert outcomes[0]["discrepancy_percent"] == 100.0
    dashboard = reports.verification_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["coverage_percent"] == 0.0
    history = reports.deposit_history(store, items[0].safety_deposit_id)
    assert history["times_sampled"] == 1 and history["unresolved_cases"] == 1
    assert history["last_confirmed_date"] is None
    round_view = reports.round_summary(store, round_id)
    assert round_view["items_by_verdict"] == {"pending": 0, "confirmed": 0, "discrepancy": 2}
    assert round_view["unresolved_cases"] == 2


def test_verify_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "chamber add --code VERIFY-VAULT --name Verify-vault --type base"
        " --temperature-c -18 --relative-humidity 12 --capacity-lots 40",
    )
    run_ok_line(
        db,
        "lot add --code LOT-VERIFY --accession-id 1 --chamber-id 1"
        " --harvest-year 2025 --quantity-seeds 5000",
    )
    run_ok_line(
        db,
        "safety add-site --code PARTNER-1 --name Partner --country NO" " --agreement-status signed",
    )
    run_ok_line(
        db,
        "safety plan --code DEP-1 --accession-id 1 --lot-id 1 --site-id 1" " --quantity-seeds 1000",
    )
    run_ok_line(db, "safety ship 1 --shipped-date 2022-05-01")
    run_ok_line(db, "safety store 1 --stored-date 2022-05-10")
    run_ok_line(
        db,
        "verify plan --code VR-1 --partner-site-id 1 --scheduled-date 2022-06-01"
        " --sample-size 1 --method count --verifier Verifier",
    )
    run_ok_line(db, "verify dispatch 1 --dispatched-date 2022-06-01")
    run_ok_line(db, "verify start 1 --started-date 2022-06-01")
    run_ok_line(db, "verify observe 1 --condition intact --observed-seeds 990")
    run_ok_line(db, "verify complete 1 --completed-date 2022-06-01")
    code, payload = run_json_line(db, capsys, "verify coverage 1")
    assert code == 0
    assert isinstance(payload, dict) and payload["coverage_percent"] == 100.0
    code, payload = run_json_line(db, capsys, "verify overdue")
    assert code == 0 and payload == []
    run_ok_line(db, "verify dashboard")


def test_coverage_cutoff_leap_day(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    add_deposit(store, seeded_ids, site_id)
    coverage = reports.site_coverage(
        store, site_id, interval_years=5, today=datetime.date(2028, 2, 29)
    )
    assert coverage["cutoff_date"] == "2023-02-28"
