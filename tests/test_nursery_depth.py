"""Nursery reports, depth, analysis, planning, export, history, CLI."""

import pytest

from conftest import run, run_json
from sementa import nursery as nursery
from sementa import nursery_analysis as analysis
from sementa import nursery_depth as depth
from sementa import nursery_export as export
from sementa import nursery_history as history
from sementa import nursery_planning as planning
from sementa import nursery_reports as reports
from sementa import nursery_scenarios as scenarios
from sementa.store import Store
from test_nursery import World, make_protocol, seed_lot


def cli_ok(db: str, *args: str) -> None:
    """One nursery CLI command that must succeed."""
    assert run(db, "nursery", *args) == 0


def test_census_and_queues(store: Store) -> None:
    counted = World(store).count()
    census = reports.nursery_census(store)
    kinds = census["tray_kinds"]
    assert isinstance(kinds, list)
    plug = next(row for row in kinds if row["tray_kind"] == "plug_tray")
    assert plug["sown"] == 1 and plug["total"] == 1 and plug["open_cells"] == 1280
    assert census["protocols_by_status"] == {"active": 1}
    assert reports.awaiting_counts(store) == []
    assert [row["batch_code"] for row in reports.awaiting_pricking(store)] == ["BAT-1"]
    assert reports.awaiting_dispatch(store) == []
    counted.prick()
    assert [row["batch_code"] for row in reports.awaiting_survival(store)] == ["BAT-1"]
    counted.survive().harden(finish=False)
    hardening = reports.awaiting_hardening(store)
    assert hardening[0]["batch_code"] == "BAT-1"
    assert hardening[0]["min_days"] == 7


def test_overdue_unverified_failed_and_emergence(store: Store) -> None:
    planned = World(store).activate().plan(planned_date="2026-03-01")
    nursery.sow_batch(store, planned.batch_id, sown_date="2026-03-02")
    overdue = reports.overdue_batches(store)
    assert len(overdue) == 1 and overdue[0]["days_to_due"] == -32
    dashboard = reports.nursery_dashboard(store)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list)
    assert any("past their due date" in item for item in attention)
    count = nursery.record_count(
        store,
        code="CNT-U",
        batch_id=planned.batch_id,
        counted_by="lee",
        cells_checked=640,
        cells_with_seedling=256,
        empty_cells=352,
        abnormal_cells=32,
        emerged_seedlings=288,
        count_date="2026-03-12",
    )
    unverified = reports.unverified_counts(store)
    assert [row["count_code"] for row in unverified] == ["CNT-U"]
    nursery.verify_count(store, count.id, verified_by="pat", verified_date="2026-03-12")
    failed = reports.failed_counts(store)
    assert [row["count_code"] for row in failed] == ["CNT-U"]
    failures = reports.emergence_failures(store)
    assert len(failures) == 1 and failures[0]["emergence_percent"] == 45.0


def test_outcomes_occupancy_costs_and_expiry(store: Store) -> None:
    dispatched = World(store).dispatch()
    assert reports.dispatch_outcomes(store) == [
        {"decision": "dispatch", "total": 1},
        {"decision": "hold", "total": 0},
        {"decision": "reject", "total": 0},
    ]
    occupancy = reports.bench_occupancy(store)
    assert occupancy == []  # dispatched batches free the bench
    costs = reports.cost_summary(store)
    assert costs["batch_cost_cents"] == 17000
    assert costs["count_fee_cents"] == 1000
    assert costs["cells_sown"] == 1280
    expiring = reports.expiring_dispatches(store, within_days=30)
    assert len(expiring) == 1 and expiring[0]["batch_code"] == "BAT-1"
    assert reports.expiring_substrate(store) == []
    assert nursery.get_batch(store, dispatched.batch_id).status == "dispatched"


def test_summaries_and_healthy_dashboard(store: Store) -> None:
    active = World(store).activate()
    summary = reports.protocol_summary(store, active.protocol_id)
    assert summary["activation_blockers"] == [
        "protocol NPR-1 is active; only a draft protocol activates"
    ]
    assert summary["batches"] == 0
    dashboard = reports.nursery_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_batch_summary_and_briefings(store: Store) -> None:
    counted = World(store).count()
    summary = reports.batch_summary(store, counted.batch_id)
    assert summary["status"] == "sown" and summary["cells_sown"] == 1280
    emergence = summary["emergence"]
    assert isinstance(emergence, dict) and emergence["emergence_percent"] == 90.0
    briefing = depth.briefing(store)
    assert "await counts" in str(briefing["reading"])
    batch_briefing = depth.batch_briefing(store, counted.batch_id)
    assert "cleared to prick out" in str(batch_briefing["reading"])
    counted.prick().survive().harden()
    ready = depth.batch_briefing(store, counted.batch_id)
    assert "awaits only its dispatch" in str(ready["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    active = World(store).activate()
    active.plan(bench_location="", substrate_name="", notes="")
    quality = depth.batch_quality(store, active.batch_id)
    assert quality["batch_code"] == "BAT-1"
    findings = quality["findings"]
    assert isinstance(findings, list)
    assert any("bench location" in item for item in findings)
    portfolio = depth.portfolio_quality(store)
    assert len(portfolio) == 1 and portfolio[0]["batch_code"] == "BAT-1"


def test_previews_share_blocker_logic(store: Store) -> None:
    protocol_id = make_protocol(store, cells_per_tray=12)
    preview = depth.protocol_preview(store, protocol_id)
    assert preview["ready"] is False
    nursery.update_protocol(store, protocol_id, cells_per_tray=128)
    nursery.activate_protocol(store, protocol_id)
    lot_id = seed_lot(store)
    sowing = depth.sowing_preview(store, protocol_id=protocol_id, seed_lot_id=lot_id, trays_sown=10)
    assert sowing["ready"] is True and sowing["seeds"] == 1280
    target = depth.target_preview(store, protocol_id=protocol_id, target_seedlings=850)
    assert target["trays_needed"] == 12  # 128 x 70% x 85% per tray, rounded up
    assert target["ready"] is False  # twelve trays exceed the bench
    draft = object.__new__(World)
    draft.store = store
    draft.lot_id = seed_lot(store, suffix="-7")
    draft.protocol_id = make_protocol(store, code="NPR-7")
    draft.batch_id = draft.count_id = draft.transplant_id = 0
    draft.hardening_id = draft.dispatch_id = 0
    draft.sow()
    pricking = depth.pricking_preview(store, draft.batch_id)
    assert pricking["ready"] is False and pricking["verified_counts"] == 0
    hardening = depth.hardening_preview(store, draft.batch_id)
    assert hardening["ready"] is False
    dispatch = depth.dispatch_preview(store, draft.batch_id)
    assert dispatch["ready"] is False
    assert any("only a ready batch" in item for item in dispatch["blockers"])


def test_analysis_profiles(store: Store) -> None:
    World(store).dispatch()
    horizon = analysis.count_age_horizon(store)
    assert horizon[0]["bucket"] == "no_verified_counts"
    kinds = analysis.tray_kind_profile(store)
    plug = next(row for row in kinds if row["tray_kind"] == "plug_tray")
    assert plug["batches"] == 1 and plug["dispatch"] == 1
    assert plug["emergence_percent_of_seed_checked"] == 90.0
    purposes = analysis.purpose_profile(store)
    commercial = next(row for row in purposes if row["purpose"] == "commercial_dispatch")
    assert commercial["batches"] == 1
    protocols = analysis.protocol_profile(store)
    assert protocols[0]["dispatched_batches"] == 1
    assert protocols[0]["mean_emergence_percent"] == 90.0
    growers = analysis.grower_profile(store)
    assert growers[0]["grower"] == "sam"
    assert growers[0]["survival_percent_of_net_checked"] == 91.84
    counters = analysis.counter_profile(store)
    assert counters[0]["counted_by"] == "lee"
    assert counters[0]["verified_passed"] == 1
    benches = analysis.bench_profile(store)
    assert len(benches) == 4
    heated = next(row for row in benches if row["bench_kind"] == "heated_bench")
    assert heated["counts"] == 1
    mix = analysis.failure_reason_mix(store)
    assert len(mix) == 6
    assert all(row["failed"] == 0 for row in mix)
    turnaround = analysis.dispatch_turnaround(store)
    plug_turn = next(row for row in turnaround if row["tray_kind"] == "plug_tray")
    assert plug_turn["decisions_taken"] == 1 and plug_turn["ready_on_time"] == 1
    survival = analysis.survival_profile(store)
    assert len(survival) == 5
    pot = next(row for row in survival if row["destination_kind"] == "pot")
    assert pot["survival_percent_of_net_checked"] == 91.84
    quality = analysis.quality_profile(store)
    assert quality[0]["ready_batches_denominator"] == 0
    expiry = analysis.dispatch_expiry_profile(store)
    soon = next(row for row in expiry if row["bucket"] == "0_7_days")
    assert soon["standing_decisions"] == 1


def test_planning_plans(store: Store) -> None:
    counted = World(store).count()
    draft_id = make_protocol(store, code="NPR-DRAFT")
    activation = planning.protocol_activation_plan(store)
    assert activation["ready_protocols"] == 1
    assert draft_id != counted.protocol_id
    schedule = planning.batch_schedule_plan(store)
    assert schedule["batches_in_horizon"] == 1
    coverage = planning.count_coverage_plan(store)
    assert coverage["cells_owed"] == 0
    counted.prick()
    capacity = planning.transplant_capacity_plan(store)
    assert capacity["seedlings_remaining"] == 132
    survival = planning.survival_check_plan(store)
    assert survival["checks_awaiting"] == 1 and survival["checks_due"] == 1
    counted.survive().harden()
    docket = planning.dispatch_docket_plan(store)
    assert docket["ready_batches"] == 1 and docket["dispatchable_batches"] == 1
    renewal = planning.dispatch_renewal_plan(store)
    assert renewal["dispatches_in_horizon"] == 0


def test_export_registers_and_column_order(store: Store) -> None:
    World(store).dispatch()
    registers = [
        (export.protocols_csv(store), export.protocol_register(store)),
        (export.batches_csv(store), export.batch_register(store)),
        (export.counts_csv(store), export.count_register(store)),
        (
            export.transplants_csv(store),
            export.transplant_register(store),
        ),
        (export.hardening_csv(store), export.hardening_register(store)),
        (
            export.dispatches_csv(store),
            export.dispatch_register(store),
        ),
    ]
    for csv_text, rows in registers:
        header = csv_text.splitlines()[0].split(",")
        assert rows and list(rows[0]) == header
        assert "None" not in csv_text
    summary = export.export_summary(store)
    assert summary["protocols"] == 1 and summary["batches"] == 1
    assert summary["cells_sown_total"] == 1280
    assert summary["survivors_total"] == 900


def test_history_traces(store: Store) -> None:
    dispatched = World(store).dispatch()
    assert history.protocol_trace(store, dispatched.protocol_id)["dispatched"] == 1
    batch_trace = history.batch_trace(store, dispatched.batch_id)
    assert "dispatched 800" in str(batch_trace["reading"])
    timeline = batch_trace["timeline"]
    assert isinstance(timeline, list) and timeline
    assert history.count_trace(store, dispatched.count_id)["carries_gate"] is True
    transplant_trace = history.transplant_trace(store, dispatched.transplant_id)
    assert "900 survivors" in str(transplant_trace["reading"])
    hardening_trace = history.hardening_trace(store, dispatched.hardening_id)
    assert hardening_trace["hardened_seedlings"] == 850
    dispatch_trace = history.dispatch_trace(store, dispatched.dispatch_id)
    assert dispatch_trace["validity_days"] == 14
    assert dispatch_trace["days_to_expiry"] == 2


def test_scenarios_seasonal_and_protocol_briefing(store: Store) -> None:
    payload = scenarios.worked_scenarios(store)
    assert payload["scenario_count"] == 10
    worked = payload["scenarios"]
    assert isinstance(worked, list) and len(worked) == 10
    assert worked[0]["verdict"] == "recorded"
    assert worked[4]["blockers"]
    seasonal = scenarios.seasonal_readiness(store)
    assert seasonal["ceiling_batches"] == 0
    dispatched = World(store).dispatch()
    briefing = scenarios.protocol_briefing(store, dispatched.protocol_id)
    assert briefing["status"] == "active"
    assert briefing["standing_decisions"] == 1
    seasonal = scenarios.seasonal_readiness(store)
    assert seasonal["dispatches_valid_through_window"] == 0


def test_cli_nursery_end_to_end(tmp_path: object, capsys: pytest.CaptureFixture[str]) -> None:
    db = str(tmp_path) + "/collection.db"  # type: ignore[operator]
    assert run(db, "nursery", "dashboard") == 0
    seed = Store(db, actor="curator")
    lot_id = seed_lot(seed)
    seed.close()
    code, payload = run_json(
        db,
        capsys,
        "nursery",
        "protocol-add",
        "--code",
        "NPR-1",
        "--name",
        "Tomato plug protocol",
        "--crop-name",
        "tomato",
        "--purpose",
        "commercial_dispatch",
        "--bench-kind",
        "heated_bench",
        "--cells-per-tray",
        "128",
        "--bench-capacity-cells",
        "1280",
        "--target-height-cm",
        "15",
        "--batch-fee-cents",
        "10000",
        "--per-tray-cost-cents",
        "500",
        "--dispatch-fee-cents",
        "2000",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "draft"
    code, payload = run_json(db, capsys, "nursery", "preview-protocol", "1")
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    assert run(db, "nursery", "protocol-activate", "1") == 0
    code, payload = run_json(
        db,
        capsys,
        "nursery",
        "batch-add",
        "--code",
        "BAT-1",
        "--protocol-id",
        "1",
        "--seed-lot-id",
        str(lot_id),
        "--grower",
        "sam",
        "--trays-sown",
        "10",
        "--bench-location",
        "heated bench 2",
        "--substrate-name",
        "peat perlite mix",
        "--substrate-expiry-date",
        "2027-01-01",
        "--planned-date",
        "2026-04-20",
    )
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "planned"
    assert run(db, "nursery", "batch-sow", "1", "--sown-date", "2026-04-21") == 0
    cli_ok(
        db,
        "count-record",
        "--code",
        "CNT-1",
        "--batch-id",
        "1",
        "--counted-by",
        "lee",
        "--cells-checked",
        "640",
        "--cells-with-seedling",
        "544",
        "--empty-cells",
        "64",
        "--abnormal-cells",
        "32",
        "--emerged-seedlings",
        "576",
        "--count-date",
        "2026-05-01",
    )
    assert run(db, "nursery", "unverified-counts") == 1
    cli_ok(db, "count-verify", "1", "--verified-by", "pat", "--verified-date", "2026-05-01")
    code, payload = run_json(db, capsys, "nursery", "preview-pricking", "1")
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    cli_ok(db, "batch-pricking", "1", "--started-date", "2026-05-02")
    cli_ok(
        db,
        "transplant-record",
        "--code",
        "TRP-1",
        "--batch-id",
        "1",
        "--transplanted-by",
        "pat",
        "--seedlings-moved",
        "1000",
        "--pots-filled",
        "950",
        "--destination-capacity",
        "1000",
        "--handling-losses",
        "20",
        "--transplant-date",
        "2026-05-03",
    )
    cli_ok(
        db,
        "transplant-survival",
        "1",
        "--survivors-count",
        "900",
        "--checked-by",
        "quinn",
        "--checked-date",
        "2026-05-07",
    )
    cli_ok(
        db,
        "hardening-start",
        "--code",
        "HRD-1",
        "--batch-id",
        "1",
        "--started-by",
        "pat",
        "--seedlings-in",
        "900",
        "--regime",
        "cold_frame",
        "--started-date",
        "2026-05-08",
    )
    cli_ok(
        db,
        "hardening-finish",
        "1",
        "--seedlings-out",
        "850",
        "--checked-by",
        "quinn",
        "--losses",
        "30",
        "--finished-date",
        "2026-05-16",
    )
    code, payload = run_json(db, capsys, "nursery", "preview-dispatch", "1")
    assert code == 0 and isinstance(payload, dict) and payload["ready"] is True
    cli_ok(
        db,
        "dispatch-record",
        "--code",
        "DSP-1",
        "--batch-id",
        "1",
        "--decision",
        "dispatch",
        "--decided-by",
        "ada",
        "--checked-by",
        "ben",
        "--rationale",
        "evidence complete",
        "--recipient-name",
        "Riverside Growers",
        "--quantity",
        "800",
        "--decision-date",
        "2026-05-20",
    )
    assert run(db, "nursery", "dashboard") == 0
    code, payload = run_json(db, capsys, "nursery", "scenarios")
    assert code == 0 and isinstance(payload, dict) and payload["scenario_count"] == 10
    assert run(db, "nursery", "overdue-batches") == 0
