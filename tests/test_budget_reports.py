"""Budget reports, CLI, and depth suites split from test_budget.

Helpers (funded grants, spend, commitments) live in test_budget so
the lifecycle suite and this reporting suite build identical books;
only the questions asked of those books differ between the files.
"""

from conftest import TODAY
from sementa import budget_reports, budget_spend
from sementa.store import Store
from test_budget import approved_spend, funded_grant, spend


def test_burn_rate_and_categories(store: Store) -> None:
    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "55000.00")
    approved_spend(store, lines["fieldwork"], "EXP-2", "35000.00")
    burn = budget_reports.burn_rate(store, grant_id=grant_id, today=TODAY)[0]
    assert burn["elapsed_percent"] == 41.6
    assert burn["spent_percent"] == 75.0
    assert burn["variance_points"] == 33.4
    assert burn["pace"] == "ahead"
    assert int(str(burn["projected_spend_cents"])) > 12_000_000
    categories = {
        row["category"]: row
        for row in budget_reports.remaining_by_category(store, grant_id=grant_id)
    }
    assert categories["staff"]["remaining_cents"] == 500_000
    assert categories["equipment"]["available_cents"] == 2_000_000
    assert categories["overhead"]["allocated_cents"] == 0
    assert categories["overhead"]["claimed_percent"] is None
    behind_id, behind_lines = funded_grant(
        store,
        "GRT-2",
        start_date="2026-01-01",
        end_date="2026-06-30",
        final_report_due="2026-07-31",
    )
    approved_spend(store, behind_lines["staff"], "EXP-3", "6000.00")
    behind = budget_reports.burn_rate(store, grant_id=behind_id, today=TODAY)[0]
    assert behind["pace"] == "behind"
    assert behind["days_remaining"] == 29


def test_expiring_ageing_and_stale(store: Store) -> None:
    _grant_id, lines = funded_grant(store, end_date="2026-08-15", final_report_due="2026-09-30")
    funded_grant(
        store,
        "GRT-OLD",
        start_date="2025-07-01",
        end_date="2026-05-01",
        final_report_due="2026-06-30",
    )
    expiring = budget_reports.expiring_soon(store, days=90, today=TODAY)
    assert [(r["code"], r["days_remaining"]) for r in expiring] == [("GRT-OLD", -31), ("GRT-1", 75)]
    spend(store, lines["staff"], "EXP-OLD", "100.00", spent_date="2026-03-01")
    spend(store, lines["staff"], "EXP-NEW", "200.00", spent_date="2026-05-20")
    ageing = budget_reports.expenditure_ageing(store, today=TODAY)
    assert ageing["pending"] == 2
    assert ageing["buckets"]["over_90_days"] == {  # type: ignore[index]
        "expenditures": 1,
        "amount_cents": 10_000,
    }
    assert ageing["buckets"]["8_30_days"]["expenditures"] == 1  # type: ignore[index]
    budget_spend.create_commitment(
        store,
        code="PO-STALE",
        line_id=lines["equipment"],
        committed_date="2026-02-01",
        supplier="Slow Boats",
        amount="5000.00",
        expected_date="2026-05-01",
    )
    stale = budget_reports.stale_commitments(store, today=TODAY)
    assert [(row["code"], row["reserved_cents"]) for row in stale] == [("PO-STALE", 500_000)]
