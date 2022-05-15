"""Inventory audits: snapshot scope, counting, variance, coverage."""

import pytest

from conftest import TODAY, make_chamber, make_lot, merged, run_json
from sementa import access_control, reports
from sementa.chambers import set_chamber_status
from sementa.errors import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    RuleRefusedError,
    ValidationError,
)
from sementa.inventory import (
    audit_progress,
    cancel_audit,
    get_audit_by_code,
    list_audits,
    plan_audit,
    start_audit,
)
from sementa.inventory_counts import complete_audit, count_for_lot, counts_for_audit, record_count
from sementa.inventory_variance import (
    chamber_audit_coverage,
    lot_count_history,
    overdue_audits,
    resolve_variance,
    shrinkage_by_chamber,
    variance_report,
)
from sementa.lots import adjust_lot_quantity, discard_lot, get_lot
from sementa.store import Store


def plan(store: Store, code: str = "AUD-1", **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": code,
        "planned_date": "2026-05-20",
        "auditor": "curator",
    }
    return plan_audit(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def started(store: Store, code: str = "AUD-1", **overrides: object) -> int:
    audit_id = plan(store, code, **overrides)
    start_audit(store, audit_id, started_date="2026-05-21", today=TODAY)
    return audit_id


def count(store: Store, audit_id: int, lot_id: int, counted: int, **overrides: object) -> int:
    fields: dict[str, object] = {
        "lot_id": lot_id,
        "counted_seeds": counted,
        "counted_by": "technician",
        "counted_date": "2026-05-22",
        "today": TODAY,
    }
    return record_count(store, audit_id, **merged(fields, overrides)).id  # type: ignore[arg-type]


def resolve(store: Store, audit_id: int, lot_id: int, resolution: str, note: str) -> object:
    return resolve_variance(store, audit_id, lot_id=lot_id, resolution=resolution, note=note)


def active_chamber(store: Store, code: str = "ACT-1") -> int:
    return make_chamber(
        store, code=code, chamber_type="active", temperature_c=4.0, relative_humidity=30.0
    )


def test_snapshot_scope_chamber_then_all(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id, chamber_id = seeded_ids["accession"], seeded_ids["chamber"]
    other = active_chamber(store)
    elsewhere = make_lot(store, accession_id, other, code="LOT-2", quantity_seeds=1000)
    unchambered = make_lot(store, accession_id, None, code="LOT-3", quantity_seeds=250)
    make_lot(store, accession_id, chamber_id, code="LOT-4", quantity_seeds=0)
    discarded = make_lot(store, accession_id, chamber_id, code="LOT-5", quantity_seeds=10)
    discard_lot(store, discarded, reason="mould throughout")

    scoped = started(store, chamber_id=chamber_id)
    rows = counts_for_audit(store, scoped)
    assert [row.lot_id for row in rows] == [seeded_ids["lot"]]
    assert rows[0].expected_seeds == 5000
    assert rows[0].variance_seeds is None
    assert rows[0].as_dict()["variance_percent"] is None
    cancel_audit(store, scoped, reason="wrong week")

    whole = started(store, "AUD-ALL")
    snapshot = {row.lot_id: row.expected_seeds for row in counts_for_audit(store, whole)}
    assert snapshot == {seeded_ids["lot"]: 5000, elsewhere: 1000, unchambered: 250}
    assert get_audit_by_code(store, "AUD-ALL").scope == "all"


def test_plan_guards_and_listing(store: Store, seeded_ids: dict[str, int]) -> None:
    empty = active_chamber(store, "OLD-1")
    set_chamber_status(store, empty, "decommissioned")
    with pytest.raises(RuleRefusedError, match="decommissioned"):
        plan(store, chamber_id=empty)
    with pytest.raises(NotFoundError):
        plan(store, chamber_id=9999)
    with pytest.raises(ValidationError, match="chamber_id"):
        plan(store, chamber_id=0)
    with pytest.raises(ValidationError, match="auditor"):
        plan(store, auditor="  ")
    audit_id = plan(store, chamber_id=seeded_ids["chamber"], notes="annual count")
    with pytest.raises(ConflictError, match="already exists"):
        plan(store, chamber_id=seeded_ids["chamber"])
    assert [audit.id for audit in list_audits(store, status="planned")] == [audit_id]
    assert list_audits(store, chamber_id=seeded_ids["chamber"])[0].scope.startswith("chamber:")
    assert list_audits(store, status="completed") == []


def test_overlapping_counts_and_transitions(store: Store, seeded_ids: dict[str, int]) -> None:
    other = active_chamber(store)
    base_audit = started(store, chamber_id=seeded_ids["chamber"])
    with pytest.raises(RuleRefusedError, match="cannot move from counting to counting"):
        start_audit(store, base_audit, started_date="2026-05-21", today=TODAY)
    active_audit = started(store, "AUD-2", chamber_id=other)
    whole = plan(store, "AUD-3")
    with pytest.raises(ConflictError, match="overlapping scope"):
        start_audit(store, whole, started_date="2026-05-21", today=TODAY)
    with pytest.raises(RuleRefusedError, match="cannot move from planned to completed"):
        complete_audit(store, whole, completed_date="2026-05-22", today=TODAY)
    cancel_audit(store, base_audit, reason="vault sealed")
    cancel_audit(store, active_audit, reason="vault sealed")
    start_audit(store, whole, started_date="2026-05-22", today=TODAY)
    with pytest.raises(RuleRefusedError, match="cannot move from counting to counting"):
        start_audit(store, whole, started_date="2026-05-22", today=TODAY)


def test_record_count_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    other = active_chamber(store)
    outside = make_lot(store, seeded_ids["accession"], other, code="LOT-2", quantity_seeds=10)
    planned = plan(store, chamber_id=seeded_ids["chamber"])
    with pytest.raises(RuleRefusedError, match="not accepting counts"):
        count(store, planned, seeded_ids["lot"], 5000)
    start_audit(store, planned, started_date="2026-05-21", today=TODAY)
    with pytest.raises(RuleRefusedError, match="not in the snapshot scope"):
        count(store, planned, outside, 10)
    with pytest.raises(NotFoundError):
        count(store, planned, 9999, 10)
    with pytest.raises(ValidationError, match="counted_seeds"):
        count(store, planned, seeded_ids["lot"], -1)
    with pytest.raises(ValidationError, match="in the future"):
        count(store, planned, seeded_ids["lot"], 5000, counted_date="2026-06-02")
    with pytest.raises(ValidationError, match="predates audit start"):
        count(store, planned, seeded_ids["lot"], 5000, counted_date="2026-05-20")
    count(store, planned, seeded_ids["lot"], 5000)
    row = count_for_lot(store, get_audit_by_code(store, "AUD-1"), seeded_ids["lot"])
    assert row.variance_seeds == 0 and row.variance_percent == 0.0


def test_complete_requires_counts_or_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = seeded_ids["chamber"]
    second = make_lot(store, seeded_ids["accession"], chamber_id, code="LOT-2", quantity_seeds=40)
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, seeded_ids["lot"], 5000)
    with pytest.raises(RuleRefusedError, match="1 uncounted"):
        complete_audit(store, audit_id, completed_date="2026-05-23", today=TODAY)
    with pytest.raises(ValidationError, match="predates audit start"):
        complete_audit(
            store, audit_id, completed_date="2026-05-20", waiver_reason="sealed", today=TODAY
        )
    done = complete_audit(
        store,
        audit_id,
        completed_date="2026-05-23",
        waiver_reason="second vault sealed for repair",
        today=TODAY,
    )
    assert done.status == "completed" and "sealed" in done.waiver_reason
    with pytest.raises(RuleRefusedError, match="cannot move from completed to cancelled"):
        cancel_audit(store, audit_id, reason="too late")
    with pytest.raises(RuleRefusedError, match="not accepting counts"):
        count(store, audit_id, second, 40)

    again = started(store, "AUD-2", chamber_id=chamber_id)
    count(store, again, seeded_ids["lot"], 5000)
    count(store, again, second, 40)
    with pytest.raises(ValidationError, match="waiver reason does not apply"):
        complete_audit(
            store, again, completed_date="2026-05-24", waiver_reason="habit", today=TODAY
        )
    finished = complete_audit(store, again, completed_date="2026-05-24", today=TODAY)
    assert finished.waiver_reason == ""


def test_variance_report_math(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = active_chamber(store)
    lots = [
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=qty)
        for n, qty in ((2, 1000), (3, 500), (4, 200), (5, 100))
    ]
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, lots[0], 900)
    count(store, audit_id, lots[1], 0)
    count(store, audit_id, lots[2], 260)
    report = variance_report(store, audit_id)
    assert report["chamber_code"] == "ACT-1" and report["status"] == "counting"
    assert (report["lots_expected"], report["lots_counted"], report["lots_uncounted"]) == (4, 3, 1)
    assert report["expected_seeds"] == 1800 and report["expected_seeds_counted_lots"] == 1700
    assert report["counted_seeds"] == 1160 and report["net_variance_seeds"] == -540
    assert report["variance_percent"] == -31.76 and report["shrinkage_percent"] == 31.76
    assert report["gross_missing_seeds"] == 600 and report["gross_extra_seeds"] == 60
    assert (report["missing_lots"], report["short_lots"], report["extra_lots"]) == (1, 1, 1)
    assert report["exact_lots"] == 0 and report["open_variances"] == 3
    lines = report["lines"]
    assert isinstance(lines, list) and lines[1]["variance_percent"] == -100.0
    assert lines[3]["counted_seeds"] is None and lines[3]["variance_seeds"] is None


def test_resolve_accept_adjust_recount(store: Store, seeded_ids: dict[str, int]) -> None:
    chamber_id = active_chamber(store)
    lot_a, lot_b, lot_c, lot_d = (
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=qty)
        for n, qty in ((2, 1000), (3, 500), (4, 200), (5, 300))
    )
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, lot_a, 900)
    count(store, audit_id, lot_b, 500)
    count(store, audit_id, lot_c, 150)
    count(store, audit_id, lot_d, 250)
    with pytest.raises(RuleRefusedError, match="counted exactly"):
        resolve(store, audit_id, lot_b, "accepted", "fine")
    with pytest.raises(ValidationError, match="accepted, adjusted or recount"):
        resolve(store, audit_id, lot_a, "unresolved", "later")
    with pytest.raises(ValidationError, match="resolution_note"):
        resolve(store, audit_id, lot_a, "accepted", " ")

    resolve(store, audit_id, lot_c, "recount", "jar unlabelled")
    with pytest.raises(ConflictError, match="already awaiting recount"):
        resolve(store, audit_id, lot_c, "recount", "again")
    count(store, audit_id, lot_c, 180)
    resolved = resolve(store, audit_id, lot_c, "adjusted", "recount confirmed")
    assert resolved.resolution == "adjusted" and get_lot(store, lot_c).quantity_seeds == 180

    # Seed moved after the snapshot: adjustment is counted-minus-current
    # (900 - 950), not the snapshot variance (-100) applied twice.
    adjust_lot_quantity(store, lot_a, delta=-50, reason="distribution shipped mid-count")
    resolve(store, audit_id, lot_a, "adjusted", "shelf is truth")
    assert get_lot(store, lot_a).quantity_seeds == 900
    with pytest.raises(ConflictError, match="already adjusted"):
        resolve(store, audit_id, lot_a, "accepted", "changed mind")
    with pytest.raises(ConflictError, match="cannot be recounted"):
        count(store, audit_id, lot_a, 901)

    complete_audit(store, audit_id, completed_date="2026-05-23", today=TODAY)
    with pytest.raises(RuleRefusedError, match="recount needs a new audit"):
        resolve(store, audit_id, lot_d, "recount", "unsure")
    resolve(store, audit_id, lot_d, "accepted", "known shipment, paperwork filed")
    assert get_lot(store, lot_d).quantity_seeds == 300
    assert variance_report(store, audit_id)["open_variances"] == 0
    actions = [
        str(row["action"])
        for row in store.fetch_all(
            "SELECT action FROM audit_log WHERE entity = 'inventory_audit' ORDER BY id"
        )
    ]
    assert actions[:2] == ["inventory.plan", "inventory.start"]
    assert "inventory.resolve" in actions and "inventory.complete" in actions


def test_resolve_discarded_depleted_and_already_moved(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    chamber_id = active_chamber(store)
    gone, revived, waived, moved = (
        make_lot(store, seeded_ids["accession"], chamber_id, code=f"LOT-{n}", quantity_seeds=100)
        for n in (2, 3, 4, 5)
    )
    audit_id = started(store, chamber_id=chamber_id)
    count(store, audit_id, gone, 90)
    count(store, audit_id, revived, 150)
    count(store, audit_id, moved, 80)
    with pytest.raises(RuleRefusedError, match="was not counted"):
        resolve(store, audit_id, waived, "accepted", "skip")

    discard_lot(store, gone, reason="infestation found during count")
    with pytest.raises(RuleRefusedError, match="discarded"):
        resolve(store, audit_id, gone, "adjusted", "correct it")
    audit = get_audit_by_code(store, "AUD-1")
    assert count_for_lot(store, audit, gone).resolution == "unresolved"
    resolve(store, audit_id, gone, "accepted", "lot condemned")

    adjust_lot_quantity(store, revived, delta=-100, reason="sown in error, paperwork pending")
    assert get_lot(store, revived).status == "depleted"
    resolve(store, audit_id, revived, "adjusted", "found on shelf")
    lot = get_lot(store, revived)
    assert (lot.quantity_seeds, lot.status) == (150, "available")

    adjust_lot_quantity(store, moved, delta=-20, reason="distribution shipped mid-count")
    resolve(store, audit_id, moved, "adjusted", "already corrected")
    assert get_lot(store, moved).quantity_seeds == 80
    detail = store.fetch_one(
        "SELECT detail FROM audit_log WHERE action = 'inventory.resolve'"
        " AND detail LIKE '%already at counted%'"
    )
    assert detail is not None
    complete_audit(
        store, audit_id, completed_date="2026-05-23", waiver_reason="jar missing", today=TODAY
    )


def test_overdue_audits(store: Store, seeded_ids: dict[str, int]) -> None:
    late = plan(store, "AUD-LATE", planned_date="2026-05-01", chamber_id=seeded_ids["chamber"])
    plan(store, "AUD-FUTURE", planned_date="2026-06-10")
    stalled = started(
        store, "AUD-STALL", planned_date="2026-05-25", chamber_id=seeded_ids["chamber"]
    )
    count(store, stalled, seeded_ids["lot"], 5000)
    overdue = overdue_audits(store, today=TODAY)
    assert [row["audit_code"] for row in overdue] == ["AUD-LATE", "AUD-STALL"]
    assert overdue[0]["days_overdue"] == 31 and overdue[0]["chamber_code"] == "BASE-1"
    assert (overdue[1]["lots_expected"], overdue[1]["lots_counted"]) == (1, 1)
    assert [row["audit_code"] for row in overdue_audits(store, grace_days=10, today=TODAY)] == [
        "AUD-LATE"
    ]
    cancel_audit(store, late, reason="superseded")
    assert [row["audit_code"] for row in overdue_audits(store, today=TODAY)] == ["AUD-STALL"]
    with pytest.raises(ValidationError, match="grace_days"):
        overdue_audits(store, grace_days=-1, today=TODAY)


def test_chamber_audit_coverage(store: Store, seeded_ids: dict[str, int]) -> None:
    active_chamber(store)
    retired = active_chamber(store, "OLD-1")
    set_chamber_status(store, retired, "decommissioned")
    before = chamber_audit_coverage(store, today=TODAY)
    assert [row["chamber_code"] for row in before] == ["ACT-1", "BASE-1"]
    assert all(row["audit_due"] and row["days_since_last_audit"] is None for row in before)

    audit_id = started(store, chamber_id=seeded_ids["chamber"])
    count(store, audit_id, seeded_ids["lot"], 5000)
    complete_audit(store, audit_id, completed_date="2026-05-22", today=TODAY)
    rows = {row["chamber_code"]: row for row in chamber_audit_coverage(store, today=TODAY)}
    assert rows["BASE-1"]["last_audit_code"] == "AUD-1"
    assert rows["BASE-1"]["days_since_last_audit"] == 10
    assert rows["BASE-1"]["audit_due"] is False and rows["ACT-1"]["audit_due"] is True
    assert rows["BASE-1"]["live_lots"] == 1 and rows["ACT-1"]["live_lots"] == 0
    strict = {
        row["chamber_code"]: row
        for row in chamber_audit_coverage(store, interval_days=5, today=TODAY)
    }
    assert strict["BASE-1"]["audit_due"] is True

    whole = started(store, "AUD-ALL", planned_date="2026-05-28")
    count(store, whole, seeded_ids["lot"], 5000, counted_date="2026-05-29")
    complete_audit(store, whole, completed_date="2026-05-30", today=TODAY)
    covered = {row["chamber_code"]: row for row in chamber_audit_coverage(store, today=TODAY)}
    assert covered["ACT-1"]["last_completed_date"] == "2026-05-30"
    assert covered["ACT-1"]["last_audit_code"] == "AUD-ALL"
    assert covered["ACT-1"]["audit_due"] is False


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

    code, late = run_json(
        db,
        capsys,
        "inventory",
        "plan",
        "--code",
        "AUD-LATE",
        "--planned-date",
        "2026-05-01",
        "--auditor",
        "curator",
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
    dashboard = reports.compliance_dashboard(store, today=TODAY)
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
        store,
        audit_id,
        lot_id=seeded_ids["lot"],
        resolution="accepted",
        note="shrinkage explained",
    )
    dashboard = reports.compliance_dashboard(store, today=TODAY)
    checks = dashboard["checks"]
    assert isinstance(checks, dict)
    assert checks["inventory_variances_unresolved"] == 0


def test_lot_count_history_tracks_repeat_disagreement(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    first = started(store, "AUD-H1")
    count(store, first, seeded_ids["lot"], 4900)
    complete_audit(store, first, completed_date="2026-05-23", today=TODAY)
    resolve_variance(
        store,
        first,
        lot_id=seeded_ids["lot"],
        resolution="adjusted",
        note="shelf count confirmed",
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
    start_audit(store, audit_id, started_date="2026-05-21", today=TODAY)
    during = audit_progress(store, audit_id)
    assert during["snapshotted_lots"] == 1
    assert during["uncounted_lots"] == 1
    count(store, audit_id, seeded_ids["lot"], 5000)
    done = audit_progress(store, audit_id)
    assert done["percent_counted"] == 100.0
    assert done["counted_seeds_so_far"] == 5000
