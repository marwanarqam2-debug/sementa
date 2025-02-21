"""Budget depth: briefing, analysis, guidance, quality, scenarios."""

from conftest import TODAY
from sementa.store import Store
from test_budget import approved_spend, funded_grant


def test_budget_methods(store: Store) -> None:
    from sementa import budget_methods

    notes = budget_methods.method_notes(store)
    assert notes["money"]["unit"].startswith("integer USD cents")  # type: ignore[index]
    assert notes["burn_rate"]["pace_band_points"] == 10.0  # type: ignore[index]
    assert notes["categories"][0] == "staff"  # type: ignore[index]
    categories = budget_methods.category_notes(store)["categories"]
    assert len(categories) == 7  # type: ignore[arg-type]
    assert "serial" in categories[2]["covers"]  # type: ignore[index]


def test_budget_scenarios(store: Store) -> None:
    from sementa import budget_scenarios

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "30000.00")
    preview = budget_scenarios.reallocation_preview(
        store, lines["equipment"], lines["fieldwork"], "5000.00"
    )
    assert preview["feasible"] is True
    assert preview["target_allocated_after"] == 4_500_000
    too_much = budget_scenarios.reallocation_preview(
        store, lines["equipment"], lines["fieldwork"], "25000.00"
    )
    assert too_much["feasible"] is False
    assert too_much["shortfall_cents"] == 500_000
    extension = budget_scenarios.extension_preview(store, grant_id, "2027-06-30", today=TODAY)
    assert extension["extension_days"] == 181
    amendment = budget_scenarios.amendment_preview(store, grant_id, "150000.00")
    assert amendment["headroom_after_cents"] == 3_000_000
    assert amendment["feasible"] is True
    cut = budget_scenarios.amendment_preview(store, grant_id, "100000.00")
    assert cut["feasible"] is False


def test_budget_quality(store: Store) -> None:
    from sementa import budget_quality

    grant_id, lines = funded_grant(store)
    approved_spend(store, lines["staff"], "EXP-1", "10000.00")
    quality = budget_quality.grant_quality(store, grant_id, today=TODAY)
    assert quality["grade"] in {"minor_cleanup", "audit_ready"}
    assert any("references" in finding for finding in quality["findings"])  # type: ignore[union-attr]
    portfolio = budget_quality.portfolio_quality(store, today=TODAY)
    assert portfolio[0]["grant_code"] == "GRT-1"
