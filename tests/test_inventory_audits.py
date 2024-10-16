"""Inventory audits: snapshot scope, counting, variance, coverage."""

import pytest

from conftest import make_chamber, make_lot, maker
from sementa.chambers import set_chamber_status
from sementa.errors import (
    ConflictError,
    NotFoundError,
    RuleRefusedError,
    ValidationError,
)
from sementa.inventory import (
    cancel_audit,
    get_audit_by_code,
    list_audits,
    plan_audit,
    start_audit,
)
from sementa.inventory_counts import complete_audit, count_for_lot, counts_for_audit, record_count
from sementa.inventory_variance import (
    resolve_variance,
)
from sementa.lots import discard_lot
from sementa.store import Store

plan = maker(plan_audit, "code", code="AUD-1", planned_date="2026-05-20", auditor="curator")


def started(store: Store, code: str = "AUD-1", **overrides: object) -> int:
    audit_id = plan(store, code, **overrides)
    start_audit(store, audit_id, started_date="2026-05-21")
    return audit_id


count = maker(
    record_count,
    "audit_id",
    "lot_id",
    "counted_seeds",
    positional=1,
    counted_by="technician",
    counted_date="2026-05-22",
)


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
        start_audit(store, base_audit, started_date="2026-05-21")
    active_audit = started(store, "AUD-2", chamber_id=other)
    whole = plan(store, "AUD-3")
    with pytest.raises(ConflictError, match="overlapping scope"):
        start_audit(store, whole, started_date="2026-05-21")
    with pytest.raises(RuleRefusedError, match="cannot move from planned to completed"):
        complete_audit(store, whole, completed_date="2026-05-22")
    cancel_audit(store, base_audit, reason="vault sealed")
    cancel_audit(store, active_audit, reason="vault sealed")
    start_audit(store, whole, started_date="2026-05-22")
    with pytest.raises(RuleRefusedError, match="cannot move from counting to counting"):
        start_audit(store, whole, started_date="2026-05-22")


def test_record_count_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    other = active_chamber(store)
    outside = make_lot(store, seeded_ids["accession"], other, code="LOT-2", quantity_seeds=10)
    planned = plan(store, chamber_id=seeded_ids["chamber"])
    with pytest.raises(RuleRefusedError, match="not accepting counts"):
        count(store, planned, seeded_ids["lot"], 5000)
    start_audit(store, planned, started_date="2026-05-21")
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
        complete_audit(store, audit_id, completed_date="2026-05-23")
    with pytest.raises(ValidationError, match="predates audit start"):
        complete_audit(store, audit_id, completed_date="2026-05-20", waiver_reason="sealed")
    done = complete_audit(
        store, audit_id, completed_date="2026-05-23", waiver_reason="second vault sealed for repair"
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
        complete_audit(store, again, completed_date="2026-05-24", waiver_reason="habit")
    finished = complete_audit(store, again, completed_date="2026-05-24")
    assert finished.waiver_reason == ""
