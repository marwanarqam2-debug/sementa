"""Budget methods: what the money numbers mean, stated once.

Claimed, reserved, unclaimed, burn pace, and exhaustion forecasts
are only useful if every reader interprets them the same way.
This module is the single statement of those definitions, served
through the CLI so the explanation travels with the tool instead
of living in a finance manual nobody opens at the bench.

How to use these definitions in practice:

- Quote the claims invariant in funder reports wherever pending
  and reserved figures appear beside approved spend.
- Use the burn pace band in management meetings so ahead and
  behind mean the same to programme and finance staff.
- Teach commitment conversion to anyone raising purchase orders,
  because double counting is the classic budget error.
- Cite the reallocation rule when proposing virements, so the
  unclaimed-only constraint is agreed before numbers move.
- Apply the approval stale threshold in weekly queue reviews,
  naming owners for items older than the threshold.
- Use the expiry warning horizon in planning calendars, so
  close-out work is scheduled before the period ends.
- Check category notes when a new line is proposed, especially
  anything headed for the other category.
- Keep money in cents in every export and spreadsheet formula;
  decimal rendering happens once, at the edge, for readers.
"""

from sementa import declarations
from sementa.store import Store


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind every budget report."""
    return {
        "money": {
            "unit": "integer USD cents everywhere; decimals only at rendering",
            "currency": "closed to USD; foreign awards converted before entry",
            "rounding": "no float money anywhere in the register",
        },
        "claims": {
            "approved": "expenditure decided in favour; money spent",
            "pending": "expenditure recorded, undecided, already claiming",
            "reserved": "open commitments minus spend raised against them",
            "invariant": "approved plus pending plus reserved never exceeds a line",
            "unclaimed": "allocation minus claimed; the only safe reallocation pool",
        },
        "burn_rate": {
            "measure": "approved percent against elapsed period percent",
            "pace_band_points": declarations.BURN_VARIANCE_POINTS,
            "ahead": "spending faster than time; exhaustion risk",
            "behind": "spending slower than time; hand-back risk",
            "projection": "straight-line extension of approved pace to period end",
        },
        "commitments": {
            "purpose": "reserve funds for purchases not yet invoiced",
            "conversion": "linked spend converts reservation without double counting",
            "settlement": "full approved cover settles the commitment",
            "stale": "open past expected date; release or chase the supplier",
        },
        "reallocation": {
            "rule": "only unclaimed money moves, within one grant, on record",
            "trail": "every virement writes an append-only row with reason",
        },
        "approval": {
            "segregation": "strict mode refuses approving your own expenditure",
            "stale_days": declarations.EXPENDITURE_STALE_DAYS,
            "close_out": "approval may postdate period end, never closure",
        },
        "expiry": {
            "warning_days": declarations.GRANT_EXPIRY_WARNING_DAYS,
            "reading": "active grants ending inside the window, overdue included",
        },
        "categories": list(declarations.BUDGET_CATEGORIES),
        "report_kinds": list(declarations.GRANT_REPORT_KINDS),
        "grant_statuses": list(declarations.GRANT_STATUSES),
    }


def category_notes(store: Store) -> dict[str, object]:
    """What each budget category is for, in funder language."""
    return {
        "categories": [
            {"category": "staff", "covers": "salaries, stipends, and staff costs"},
            {"category": "fieldwork", "covers": "site travel, per diems, local hire"},
            {"category": "equipment", "covers": "capital items, auditable by serial"},
            {"category": "consumables", "covers": "recurring small costs of operations"},
            {"category": "travel", "covers": "fares and accommodation away from base"},
            {"category": "overhead", "covers": "institutional costs at the funder rate"},
            {"category": "other", "covers": "named exceptions; keep small and labelled"},
        ]
    }
