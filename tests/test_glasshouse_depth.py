"""Glasshouse depth: briefings, quality, previews, and guidance."""

import datetime

from sementa import glasshouse, glasshouse_depth
from sementa.store import Store
from test_glasshouse import TODAY, confirmed, make_booking, make_room


def test_briefing_estate_and_room(store: Store) -> None:
    room_id = make_room(store)
    growing = confirmed(store, room_id, "BK-1", benches_reserved=6)
    glasshouse.activate_booking(store, growing, today=TODAY)
    make_booking(store, room_id, "BK-2", benches_reserved=2, purpose="trial")
    estate = glasshouse_depth.glasshouse_briefing(store, today=TODAY)
    assert estate["occupancy_today"]["reserved_benches"] == 6  # type: ignore[index]
    assert "6 of 10 benches promised" in str(estate["reading"])
    room = glasshouse_depth.glasshouse_briefing(store, room_id, today=TODAY)
    assert room["today"]["free_benches"] == 4  # type: ignore[index]
    assert len(room["open_bookings"]) == 2  # type: ignore[arg-type]
    assert "awaiting a decision" in str(room["reading"])
    glasshouse.set_compartment_status(store, room_id, "maintenance")
    room = glasshouse_depth.glasshouse_briefing(store, room_id, today=TODAY)
    assert "no new confirmations" in str(room["reading"])
    assert "1 active booking(s) still growing" in str(room["reading"])


def test_briefing_empty_house(store: Store) -> None:
    estate = glasshouse_depth.glasshouse_briefing(store, today=TODAY)
    assert "no compartments registered" in str(estate["reading"])
    assert estate["healthy"] is True


def test_compartment_quality_clean_room(store: Store) -> None:
    room_id = make_room(store)
    confirmed(
        store, room_id, "BK-1", benches_reserved=4, start_date="2026-08-01", end_date="2026-08-31"
    )
    quality = glasshouse_depth.compartment_quality(store, room_id, today=TODAY)
    assert quality["score"] == 100.0 and quality["grade"] == "audit_ready"
    assert quality["findings"] == ["no audit hygiene findings"]


def test_compartment_quality_deductions(store: Store) -> None:
    room_id = make_room(store, bench_area_m2=200.0, notes="")
    growing = confirmed(
        store,
        room_id,
        "BK-OLD",
        benches_reserved=9,
        start_date="2026-05-01",
        end_date="2026-05-20",
    )
    glasshouse.activate_booking(store, growing, today=datetime.date(2026, 5, 1))
    make_booking(
        store, room_id, "BK-ASK", benches_reserved=5, start_date="2026-06-05", end_date="2026-06-20"
    )
    glasshouse.set_compartment_status(store, room_id, "maintenance")
    quality = glasshouse_depth.compartment_quality(store, room_id, today=TODAY)
    findings = " ".join(quality["findings"])  # type: ignore[arg-type]
    assert "growing while compartment is maintenance" in findings
    assert "overrun beyond" in findings
    assert "cannot confirm as-is" in findings
    assert "unconfirmed" in findings
    assert "area per bench" in findings
    assert "no compartment notes" in findings
    # 25 + 20 + 15 + 10 + 10 + 5 deducted; peak window is past, so no
    # crowding deduction for a booking that already overran.
    assert quality["score"] == 15.0 and quality["grade"] == "audit_risk"


def test_compartment_quality_crowded_peak(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=9)
    quality = glasshouse_depth.compartment_quality(store, room_id, today=TODAY)
    assert quality["score"] == 90.0
    assert "peak occupancy 90%" in " ".join(quality["findings"])  # type: ignore[arg-type]
