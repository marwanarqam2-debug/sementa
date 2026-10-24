"""Economics overview commands answer on an empty register."""

import pytest

from conftest import run, run_json

GROUPS = ("fleet", "substrate", "certification", "soil", "blending", "energy")


@pytest.mark.parametrize("group", GROUPS)
def test_economics_overview_empty(db, capsys, group: str) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(db, capsys, group, "economics")
    assert code == 0
    assert isinstance(payload, dict)
    assert payload


def test_nursery_dashboard_empty(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(db, capsys, "nursery", "dashboard")
    assert code in (0, 1)
    assert isinstance(payload, dict)


def test_analytics_errors_empty(db, capsys) -> None:  # type: ignore[no-untyped-def]
    from sementa import error_tracking

    error_tracking.default_tracker().reset()
    code, payload = run_json(db, capsys, "analytics", "errors")
    assert code == 0
    assert payload["total"] == 0


ECONOMICS_COMMANDS = (
    ("nursery", "economics"),
    ("nursery", "batch-unit-costs"),
    ("nursery", "germination-loss-cost"),
    ("nursery", "tray-utilisation"),
    ("nursery", "hardening-attrition"),
    ("nursery", "protocol-comparison"),
    ("irrigation", "economics"),
    ("irrigation", "zone-delivery-costs"),
    ("irrigation", "source-cost-comparison"),
    ("irrigation", "schedule-adherence-cost"),
    ("irrigation", "leakage-loss-cost"),
    ("irrigation", "maintenance-cost-by-zone"),
    ("irrigation", "seasonal-economics"),
    ("pollination", "economics"),
    ("pollination", "assignment-visit-costs"),
    ("pollination", "colony-seed-set-costs"),
    ("pollination", "cage-utilisation"),
    ("pollination", "species-costs"),
    ("pollination", "wasted-cost"),
    ("pollination", "hand-vs-insect"),
    ("glasshouse", "economics"),
    ("glasshouse", "booking-unit-costs"),
    ("glasshouse", "purpose-cost-mix"),
    ("glasshouse", "accession-costs"),
    ("glasshouse", "unmet-demand"),
    ("glasshouse", "seasonal-economics"),
    ("chemicals", "economics"),
    ("chemicals", "shelf-valuation"),
    ("chemicals", "batch-fates"),
    ("chemicals", "expiry-waste"),
    ("chemicals", "cabinet-occupancy"),
    ("chemicals", "quarantine-hold"),
    ("chemicals", "reorder-exposure"),
    ("chemicals", "draw-economics"),
    ("drying", "economics"),
    ("drying", "room-occupancy"),
    ("drying", "moisture-removal"),
    ("drying", "climb-rework"),
    ("drying", "proof-holding"),
    ("drying", "closed-sunk-cost"),
    ("drying", "method-economics"),
    ("voucher", "economics"),
    ("voucher", "shelf-occupancy"),
    ("voucher", "mounting-cost"),
    ("voucher", "imaging-cost"),
    ("voucher", "determination-cost"),
    ("voucher", "loan-custody"),
    ("voucher", "writeoff-cost"),
    ("cryo", "economics"),
    ("cryo", "vessel-ledger"),
    ("cryo", "material-preparation"),
    ("cryo", "viability-cost"),
    ("cryo", "thaw-withdrawals"),
    ("cryo", "audit-transfers"),
    ("cryo", "closure-writeoffs"),
    ("disposal", "economics"),
    ("disposal", "method-route"),
    ("disposal", "reason-writeoff"),
    ("disposal", "witness-chain"),
    ("disposal", "queue-holding"),
    ("disposal", "certificate-proof"),
    ("disposal", "spared-seed"),
)


@pytest.mark.parametrize("args", ECONOMICS_COMMANDS)
def test_economics_commands_answer_empty(db, capsys, args) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(db, capsys, *args)
    assert code == 0
    assert payload is not None


def test_nursery_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "nursery",
        "economics",
        "--seedling-price-cents",
        "55",
        "--seed-value-cents-per-thousand",
        "9000",
        "--bench-cents-per-thousand-cell-days",
        "120",
        "--hardening-cents-per-seedling-day",
        "3",
    )
    assert code == 0
    assert payload["seedling_price_cents"] == 55
    assert payload["batches"] == 0
    assert payload["cents_per_dispatched_seedling"] is None


def test_irrigation_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "irrigation",
        "economics",
        "--water-cents-per-m3",
        "210",
        "--energy-cents-per-m3",
        "35",
        "--labour-cents-per-run",
        "4200",
    )
    assert code == 0
    assert isinstance(payload, dict)


def test_pollination_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "pollination",
        "economics",
        "--colony-purchase-cents",
        "18000",
        "--colony-cents-per-day",
        "140",
        "--cage-cents-per-day",
        "260",
        "--handling-cents-per-assignment",
        "900",
        "--hand-cents-per-flower",
        "12",
        "--hand-cents-per-event",
        "300",
    )
    assert code == 0
    assert isinstance(payload, dict)


def test_glasshouse_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "glasshouse",
        "economics",
        "--bench-cents-per-bench-day",
        "85",
        "--heating-cents-per-m2-day",
        "6",
        "--handling-cents-per-booking",
        "1500",
        "--plants-per-bench",
        "24",
        "--trays-per-bench",
        "6",
    )
    assert code == 0
    assert isinstance(payload, dict)


def test_glasshouse_compartment_costs_needs_window(db) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(SystemExit) as exit_info:
        run(db, "glasshouse", "compartment-costs")
    assert exit_info.value.code == 2
    window = ("--start-date", "2026-06-01", "--end-date", "2026-06-30")
    assert run(db, "glasshouse", "compartment-costs", *window) == 0


def test_negative_tariff_refuses_at_cli(db) -> None:  # type: ignore[no-untyped-def]
    assert run(db, "nursery", "economics", "--seedling-price-cents", "-5") != 0
    assert run(db, "irrigation", "economics", "--water-cents-per-m3", "-1") != 0
    assert run(db, "pollination", "economics", "--cage-cents-per-day", "-9") != 0
    assert run(db, "glasshouse", "economics", "--bench-cents-per-bench-day", "-2") != 0
    assert run(db, "chemicals", "draw-economics", "--drawn-value-cents-per-unit", "-1") != 0
    assert run(db, "drying", "economics", "--overview-cents-per-climb", "-1") != 0
    assert run(db, "voucher", "loan-custody", "--loan-overdue-cents-per-sheet-day", "-1") != 0
    assert run(db, "cryo", "economics", "--overview-cents-per-vial-year", "-1") != 0
    assert run(db, "disposal", "economics", "--overview-cents-per-certificate", "-1") != 0


def test_chemicals_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "chemicals",
        "economics",
        "--overview-value-cents-per-unit",
        "10",
        "--overview-disposal-cents-per-batch",
        "700",
        "--overview-storage-cents-per-batch-day",
        "2",
        "--overview-review-cents-per-batch",
        "150",
        "--overview-restock-handling-cents-per-order",
        "300",
    )
    assert code == 0
    assert payload["products"] == 0
    assert payload["unpriced_legs"] == []
    code, payload = run_json(db, capsys, "chemicals", "shelf-valuation")
    assert code == 0
    assert payload == []


def test_drying_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "drying",
        "economics",
        "--overview-handling-cents-per-batch",
        "250",
        "--overview-cents-per-session-day",
        "40",
        "--overview-reading-cents-each",
        "15",
        "--overview-cents-per-kg-water",
        "900",
        "--overview-cents-per-climb",
        "600",
        "--overview-holding-cents-per-day",
        "25",
    )
    assert code == 0
    assert payload["sessions"] == 0
    assert payload["unpriced_legs"] == []
    code, payload = run_json(db, capsys, "drying", "moisture-removal")
    assert code == 0
    assert payload == []


def test_voucher_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "voucher",
        "economics",
        "--overview-replacement-cents-per-sheet",
        "9000",
        "--overview-cents-per-sheet-year",
        "36525",
        "--overview-overdue-cents-per-sheet-day",
        "50",
        "--overview-mounting-cents-per-sheet",
        "1200",
        "--overview-loan-handling-cents-each",
        "2000",
        "--overview-imaging-cents-per-sheet",
        "2500",
        "--overview-determination-cents-each",
        "4000",
    )
    assert code == 0
    assert payload["vouchers"] == 0
    assert payload["unpriced_legs"] == []
    code, payload = run_json(db, capsys, "voucher", "shelf-occupancy")
    assert code == 0
    assert payload == []


def test_cryo_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "cryo",
        "economics",
        "--overview-replacement-cents-per-stranded-vial",
        "4000",
        "--overview-audit-cents-per-inventory",
        "2500",
        "--overview-thaw-cents-per-vial",
        "1500",
        "--overview-viability-cents-per-check",
        "5000",
        "--overview-preparation-cents-per-initial-vial",
        "300",
        "--overview-cents-per-vial-year",
        "36525",
    )
    assert code == 0
    assert payload["units_on_record"] == 0
    assert payload["unpriced_legs"] == []
    code, payload = run_json(db, capsys, "cryo", "vessel-ledger")
    assert code == 0
    assert payload == []


def test_disposal_economics_accepts_tariffs(db, capsys) -> None:  # type: ignore[no-untyped-def]
    code, payload = run_json(
        db,
        capsys,
        "disposal",
        "economics",
        "--overview-cents-per-spared-order",
        "900",
        "--overview-cents-per-certificate",
        "1500",
        "--overview-cents-per-thousand-seed-days-held",
        "10",
        "--overview-cents-per-witnessed-order",
        "4000",
        "--overview-cents-per-thousand-seeds-written-off",
        "2500",
        "--overview-cents-per-destroyed-order",
        "12000",
    )
    assert code == 0
    assert payload["orders_on_record"] == 0
    assert payload["unpriced_legs"] == []
    code, payload = run_json(db, capsys, "disposal", "witness-chain")
    assert code == 0
    assert payload == []
