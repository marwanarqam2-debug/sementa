"""Moisture equilibration: lifecycle, proof gates, reopening, CLI."""

import datetime

import pytest
from tests.conftest import run, run_json, run_ok

from sementa import drying
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_batch(store: Store, lot_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="DRY-1",
        lot_id=lot_id,
        method="drying_room",
        operator="S. Okafor",
        target_moisture_percent=8.0,
        initial_moisture_percent=14.5,
        started_date="2026-05-20",
        notes="harvest intake",
    )
    return drying.start_batch(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def add_reading(store: Store, batch_id: int, code: str, moisture: float, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        batch_id=batch_id,
        moisture_percent=moisture,
        temperature_c=15.0,
        relative_humidity_percent=15.0,
        reader="S. Okafor",
        reading_date="2026-05-25",
    )
    return drying.record_reading(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_equilibrated(store: Store, lot_id: int, **kw: object) -> int:
    batch_id = make_batch(store, lot_id, **kw)
    add_reading(store, batch_id, "MR-1", 8.1, reading_date="2026-05-27")
    add_reading(store, batch_id, "MR-2", 7.9, reading_date="2026-05-30")
    drying.mark_equilibrated(store, batch_id)
    return batch_id


def test_start_and_derived(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    batch = drying.get_batch_by_code(store, "DRY-1")
    assert batch.id == batch_id and batch.status == "drying" and batch.active
    assert batch.moisture_to_shed == 6.5 and batch.days_to_release is None
    assert drying.latest_reading(store, batch_id) is None
    assert [row.code for row in drying.active_batches(store)] == ["DRY-1"]
    assert drying.active_batches(store, operator="nobody") == []


def test_start_refuses_seed_at_target(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="already at or under"):
        make_batch(store, seeded_ids["lot"], initial_moisture_percent=8.0)


def test_start_refuses_future_and_bad_method(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        make_batch(store, seeded_ids["lot"], started_date="2027-01-01", today=TODAY)
    with pytest.raises(ValidationError):
        make_batch(store, seeded_ids["lot"], method="microwave")


def test_equilibration_needs_two_agreeing_readings(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="needs 2"):
        drying.mark_equilibrated(store, batch_id)
    add_reading(store, batch_id, "MR-1", 9.5, reading_date="2026-05-24")
    add_reading(store, batch_id, "MR-2", 7.8, reading_date="2026-05-27")
    with pytest.raises(RuleRefusedError, match="differ by 1.70"):
        drying.mark_equilibrated(store, batch_id)
    add_reading(store, batch_id, "MR-3", 7.9, reading_date="2026-05-30")
    batch = drying.mark_equilibrated(store, batch_id)
    assert batch.status == "equilibrated"
    with pytest.raises(RuleRefusedError, match="only a drying batch"):
        drying.mark_equilibrated(store, batch_id)


def test_equilibration_refuses_over_target(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    add_reading(store, batch_id, "MR-1", 8.6, reading_date="2026-05-27")
    add_reading(store, batch_id, "MR-2", 8.5, reading_date="2026-05-30")
    blockers = drying.equilibration_blockers(store, batch_id)
    assert any("over the 8.0% target" in blocker for blocker in blockers)


def test_wet_reading_reopens_equilibrated(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_equilibrated(store, seeded_ids["lot"])
    add_reading(store, batch_id, "MR-3", 9.2, reading_date="2026-05-31")
    assert drying.get_batch(store, batch_id).status == "drying"
    add_reading(store, batch_id, "MR-4", 7.8, reading_date="2026-06-01", today=TODAY)
    add_reading(store, batch_id, "MR-5", 7.9, reading_date="2026-06-01", today=TODAY)
    assert drying.mark_equilibrated(store, batch_id).status == "equilibrated"


def test_release_stamps_final_moisture(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_equilibrated(store, seeded_ids["lot"])
    with pytest.raises(ValidationError, match="predates the latest reading"):
        drying.release_batch(store, batch_id, released_date="2026-05-29")
    batch = drying.release_batch(
        store, batch_id, released_date="2026-06-01", notes="sealed in foil"
    )
    assert batch.status == "released" and batch.final_moisture_percent == 7.9
    assert batch.days_to_release == 12 and not batch.active
    assert "sealed in foil" in batch.notes
    with pytest.raises(RuleRefusedError, match="readings attach only"):
        add_reading(store, batch_id, "MR-9", 7.0, reading_date="2026-06-01", today=TODAY)


def test_release_refuses_drying_batch(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="only an equilibrated"):
        drying.release_batch(store, batch_id)


def test_reading_dates_validated(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    with pytest.raises(ValidationError, match="predates batch"):
        add_reading(store, batch_id, "MR-1", 10.0, reading_date="2026-05-19")
    with pytest.raises(ValidationError):
        add_reading(store, batch_id, "MR-1", 10.0, reading_date="2026-06-02", today=TODAY)
    with pytest.raises(ValidationError):
        add_reading(store, batch_id, "MR-1", 99.0)


def test_fail_and_cancel_keep_reason(store: Store, seeded_ids: dict[str, int]) -> None:
    batch_id = make_batch(store, seeded_ids["lot"])
    failed = drying.fail_batch(store, batch_id, reason="mould on surface")
    assert failed.status == "failed" and "failed: mould" in failed.notes
    other = make_batch(store, seeded_ids["lot"], code="DRY-2")
    cancelled = drying.cancel_batch(store, other, reason="room needed for harvest")
    assert cancelled.status == "cancelled"
    with pytest.raises(Exception, match="cancelled|transition|not allowed"):
        drying.fail_batch(store, other, reason="again")


def test_listing_filters(store: Store, seeded_ids: dict[str, int]) -> None:
    make_batch(store, seeded_ids["lot"])
    make_batch(store, seeded_ids["lot"], code="DRY-2", method="silica_gel", operator="M. Haddad")
    assert len(drying.list_batches(store, method="silica_gel")) == 1
    assert len(drying.list_batches(store, status="drying")) == 2
    assert len(drying.list_batches(store, lot_id=seeded_ids["lot"])) == 2
    batch_id = drying.get_batch_by_code(store, "DRY-1").id
    reading_id = add_reading(store, batch_id, "MR-1", 11.0)
    assert drying.get_reading(store, reading_id).moisture_percent == 11.0
    assert drying.get_reading_by_code(store, "MR-1").id == reading_id
    assert len(drying.list_readings(store, batch_id=batch_id)) == 1
    assert drying.latest_reading(store, batch_id) is not None


def test_cli_round_trip(
    store: Store, seeded_ids: dict[str, int], tmp_path: object, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(store.path)
    run_ok(
        db,
        "drying",
        "start",
        "--code",
        "DRY-CLI",
        "--lot-id",
        str(seeded_ids["lot"]),
        "--method",
        "silica_gel",
        "--operator",
        "S. Okafor",
        "--target-moisture-percent",
        "8",
        "--initial-moisture-percent",
        "15",
        "--started-date",
        "2026-05-20",
    )
    code, payload = run_json(db, capsys, "drying", "batch-list", "--status", "drying")
    assert code == 0 and isinstance(payload, list) and payload[0]["code"] == "DRY-CLI"
    batch_id = str(payload[0]["id"])
    for number, moisture, when in ((1, "8.1", "2026-05-27"), (2, "7.9", "2026-05-30")):
        run_ok(
            db,
            "drying",
            "reading",
            "--code",
            f"MR-CLI-{number}",
            "--batch-id",
            batch_id,
            "--moisture-percent",
            moisture,
            "--temperature-c",
            "15",
            "--relative-humidity-percent",
            "15",
            "--reader",
            "S. Okafor",
            "--reading-date",
            when,
        )
    assert run(db, "drying", "release-ready") == 0
    run_ok(db, "drying", "equilibrate", batch_id)
    assert run(db, "drying", "release-ready") == 1
    run_ok(db, "drying", "release", batch_id, "--released-date", "2026-06-01")
    code, payload = run_json(db, capsys, "drying", "batch-show", batch_id)
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "released"
    assert run(db, "drying", "checklist", "intake") == 0
    assert run(db, "drying", "checklist", "bogus") == 2
    assert run(db, "drying", "glossary") == 0
    assert run(db, "drying", "faq") == 0
    assert run(db, "drying", "method-notes") == 0
