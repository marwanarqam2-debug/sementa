"""Inventory CLI and variance-decision suites split from audits.

The CLI flow, privileged variance decisions, count history,
shrinkage, and progress suites audit the same chambers and lots
the counting suite builds; helpers live in test_inventory_audits.
"""

import pytest

from conftest import make_lot, run_json, run_json_line
from sementa import access_control, reports
from sementa.errors import (
    PermissionDeniedError,
)
from sementa.inventory import (
    audit_progress,
    start_audit,
)
from sementa.inventory_counts import complete_audit
from sementa.inventory_variance import (
    lot_count_history,
    resolve_variance,
    shrinkage_by_chamber,
)
from sementa.lots import get_lot
from sementa.store import Store
from test_inventory_audits import count, plan, started


def test_inventory_cli_flow(
    store: Store, seeded_ids: dict[str, int], capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(store.path)
    chamber = str(seeded_ids["chamber"])
    lot = str(seeded_ids["lot"])
    code, planned = run_json(
        db,
        capsys,
        "inventory",
        "plan",
        "--code",
        "AUD-CLI",
        "--planned-date",
        "2026-05-20",
        "--auditor",
        "curator",
        "--chamber-id",
        chamber,
    )
    assert code == 0 and isinstance(planned, dict) and planned["status"] == "planned"
    audit_id = str(planned["id"])
    code, listing = run_json(db, capsys, "inventory", "list", "--status", "planned")
    assert code == 0 and isinstance(listing, list) and listing[0]["code"] == "AUD-CLI"
    code, shown = run_json(db, capsys, "inventory", "show", audit_id)
    assert code == 0 and isinstance(shown, dict) and shown["scope"] == f"chamber:{chamber}"
    run_json(db, capsys, "inventory", "start", audit_id, "--started-date", "2026-05-21")
    code, counts = run_json(db, capsys, "inventory", "counts", audit_id)
    assert code == 0 and isinstance(counts, list) and counts[0]["expected_seeds"] == 5000
    run_json(
        db,
        capsys,
        "inventory",
        "count",
        audit_id,
        "--lot-id",
        lot,
        "--counted-seeds",
        "4900",
        "--counted-by",
        "technician",
        "--counted-date",
        "2026-05-22",
    )
    code, report = run_json(db, capsys, "inventory", "variance", audit_id)
    assert code == 1 and isinstance(report, dict) and report["open_variances"] == 1
    run_json(db, capsys, "inventory", "complete", audit_id, "--completed-date", "2026-05-23")
    run_json(
        db,
        capsys,
        "inventory",
        "resolve",
        audit_id,
        "--lot-id",
        lot,
        "--resolution",
        "adjusted",
        "--note",
        "shelf count confirmed",
    )
    code, report = run_json(db, capsys, "inventory", "variance", audit_id)
    assert code == 0 and isinstance(report, dict) and report["shrinkage_percent"] == 2.0
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 4900

    code, late = run_json_line(
        db, capsys, "inventory" " plan --code AUD-LATE --planned-date 2022-05-01 --auditor curator"
    )
    assert code == 0 and isinstance(late, dict)
    code, overdue = run_json(db, capsys, "inventory", "overdue")
    assert code == 1 and isinstance(overdue, list) and overdue[0]["audit_code"] == "AUD-LATE"
    run_json(db, capsys, "inventory", "cancel", str(late["id"]), "--reason", "superseded")
    code, coverage = run_json(db, capsys, "inventory", "coverage", "--interval-days", "3650")
    assert code == 0 and isinstance(coverage, list) and coverage[0]["audit_due"] is False


def test_variance_decisions_privileged_and_on_compliance_dashboard(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    audit_id = started(store, planned_date="2026-05-01")
    count(store, audit_id, seeded_ids["lot"], 4900)
    dashboard = reports.compliance_dashboard(store)
    checks = dashboard["checks"]
    assert isinstance(checks, dict)
    assert checks["inventory_audits_overdue"] == 1
    assert checks["inventory_variances_unresolved"] == 1
    access_control.create_operator(store, code="ADMIN-1", name="Ada", role="admin")
    with Store(store.path, actor="ADMIN-1") as admin:
        access_control.create_operator(admin, code="TECH-1", name="Tess", role="technician")
    with Store(store.path, actor="TECH-1") as technician:
        # Recount is counting-team work; accepting is not.
        resolve_variance(
            technician,
            audit_id,
            lot_id=seeded_ids["lot"],
            resolution="recount",
            note=" recount the shelf ",
        )
        count(technician, audit_id, seeded_ids["lot"], 4900)
        with pytest.raises(PermissionDeniedError, match="privileged"):
            resolve_variance(
                technician,
                audit_id,
                lot_id=seeded_ids["lot"],
                resolution="accepted",
                note="shrinkage explained",
            )
    resolve_variance(
        store, audit_id, lot_id=seeded_ids["lot"], resolution="accepted", note="shrinkage explained"
    )
    dashboard = reports.compliance_dashboard(store)
    checks = dashboard["checks"]
    assert isinstance(checks, dict)
    assert checks["inventory_variances_unresolved"] == 0


def test_lot_count_history_tracks_repeat_disagreement(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    first = started(store, "AUD-H1")
    count(store, first, seeded_ids["lot"], 4900)
    complete_audit(store, first, completed_date="2026-05-23")
    resolve_variance(
        store, first, lot_id=seeded_ids["lot"], resolution="adjusted", note="shelf count confirmed"
    )
    second = started(store, "AUD-H2")
    count(store, second, seeded_ids["lot"], 4850)
    history = lot_count_history(store, seeded_ids["lot"])
    assert history["times_counted"] == 2
    assert history["times_disagreed"] == 2
    assert history["cumulative_variance_seeds"] == -150
    assert history["last_count_agreed"] is False
    assert history["repeat_disagreement"] is True
    entries = history["entries"]
    assert isinstance(entries, list)
    assert [entry["audit_code"] for entry in entries] == ["AUD-H1", "AUD-H2"]
    empty = lot_count_history(store, seeded_ids["lot"])
    assert empty["current_quantity_seeds"] == 4900


def test_shrinkage_by_chamber_groups_unchambered_lots(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    loose = make_lot(store, seeded_ids["accession"], None, code="LOT-LOOSE", quantity_seeds=400)
    audit_id = started(store)
    count(store, audit_id, seeded_ids["lot"], 4900)
    count(store, audit_id, loose, 430)
    grouped = {row["chamber_code"]: row for row in shrinkage_by_chamber(store)}
    assert grouped["BASE-1"]["lots_counted_in_chamber"] == 1
    unchambered = grouped[None]
    assert unchambered["net_variance_in_chamber"] == 30
    assert unchambered["gross_extra_in_chamber"] == 30
    assert unchambered["shrinkage_percent_in_chamber"] == 0.0
    assert unchambered["open_variances_in_chamber"] == 1
    short = [row for row in grouped.values() if row["net_variance_in_chamber"] == -100]
    assert len(short) == 1
    assert short[0]["shrinkage_percent_in_chamber"] == 2.0


def test_audit_progress_before_and_during_counting(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    audit_id = plan(store)
    before = audit_progress(store, audit_id)
    assert before["snapshotted_lots"] == 0
    assert before["percent_counted"] is None
    start_audit(store, audit_id, started_date="2026-05-21")
    during = audit_progress(store, audit_id)
    assert during["snapshotted_lots"] == 1
    assert during["uncounted_lots"] == 1
    count(store, audit_id, seeded_ids["lot"], 5000)
    done = audit_progress(store, audit_id)
    assert done["percent_counted"] == 100.0
    assert done["counted_seeds_so_far"] == 5000
