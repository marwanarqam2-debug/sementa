"""Glasshouse depth: briefings, quality, previews, and guidance."""

import datetime

import pytest

from conftest import run_json_line
from sementa import declarations, glasshouse, glasshouse_depth
from sementa.errors import ValidationError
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


def test_portfolio_quality_worst_first(store: Store) -> None:
    tidy_id = make_room(store, "GH-TIDY")
    messy_id = make_room(store, "GH-MESSY", notes="")
    make_booking(
        store, messy_id, "BK-1", benches_reserved=10, start_date="2026-06-05", end_date="2026-06-20"
    )
    confirmed(
        store, messy_id, "BK-2", benches_reserved=10, start_date="2026-06-01", end_date="2026-06-30"
    )
    rows = glasshouse_depth.portfolio_quality(store, today=TODAY)
    assert [row["compartment_code"] for row in rows] == ["GH-MESSY", "GH-TIDY"]
    assert float(str(rows[0]["score"])) < float(str(rows[1]["score"]))
    assert tidy_id != messy_id


def test_confirm_preview_fits_and_blocked(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=6)
    candidate = make_booking(store, room_id, "BK-2", benches_reserved=4)
    make_booking(store, room_id, "BK-RIVAL", benches_reserved=3, purpose="trial")
    preview = glasshouse_depth.confirm_preview(store, candidate, today=TODAY)
    assert preview["fits"] is True and preview["headroom_after"] == 0
    assert preview["rival_requested"] == ["BK-RIVAL"]
    assert preview["rival_requested_benches"] == 3
    glasshouse.confirm_booking(store, candidate)
    again = glasshouse_depth.confirm_preview(store, candidate, today=TODAY)
    assert again["fits"] is False
    assert "not requested" in " ".join(again["blockers"])  # type: ignore[arg-type]
    tight = make_booking(store, room_id, "BK-3", benches_reserved=1)
    blocked = glasshouse_depth.confirm_preview(store, tight, today=TODAY)
    assert blocked["fits"] is False and blocked["headroom_after"] == -1
    assert "exceeds 10" in " ".join(blocked["blockers"])  # type: ignore[arg-type]
    # Preview wrote nothing: the tight ask is still merely requested.
    assert glasshouse.get_booking(store, tight).status == "requested"


def test_confirm_preview_maintenance_room(store: Store) -> None:
    room_id = make_room(store, status="closed")
    booking_id = make_booking(store, room_id)
    preview = glasshouse_depth.confirm_preview(store, booking_id, today=TODAY)
    assert preview["fits"] is False
    assert "is closed" in " ".join(preview["blockers"])  # type: ignore[arg-type]


def test_request_preview(store: Store) -> None:
    room_id = make_room(store)
    confirmed(store, room_id, "BK-1", benches_reserved=7)
    make_booking(store, room_id, "BK-RIVAL", benches_reserved=2, purpose="nursery")
    fits = glasshouse_depth.request_preview(
        store,
        compartment_id=room_id,
        benches_reserved=3,
        start_date="2026-06-01",
        end_date="2026-06-30",
    )
    assert fits["would_confirm"] is True and fits["headroom_after"] == 0
    assert fits["rival_requested_benches"] == 2
    too_big = glasshouse_depth.request_preview(
        store,
        compartment_id=room_id,
        benches_reserved=11,
        start_date="2026-06-01",
        end_date="2026-06-30",
    )
    assert too_big["would_confirm"] is False
    assert "request itself would refuse" in " ".join(too_big["blockers"])  # type: ignore[arg-type]
    tight = glasshouse_depth.request_preview(
        store,
        compartment_id=room_id,
        benches_reserved=4,
        start_date="2026-06-01",
        end_date="2026-06-30",
    )
    assert tight["would_confirm"] is False and tight["peak_benches"] == 7
    with pytest.raises(ValidationError, match="benches_reserved"):
        glasshouse_depth.request_preview(
            store,
            compartment_id=room_id,
            benches_reserved=0,
            start_date="2026-06-01",
            end_date="2026-06-30",
        )
    with pytest.raises(ValidationError, match="predates"):
        glasshouse_depth.request_preview(
            store,
            compartment_id=room_id,
            benches_reserved=1,
            start_date="2026-06-30",
            end_date="2026-06-01",
        )


def test_request_preview_closed_room_may_lodge(store: Store) -> None:
    room_id = make_room(store, status="maintenance")
    preview = glasshouse_depth.request_preview(
        store,
        compartment_id=room_id,
        benches_reserved=2,
        start_date="2026-07-01",
        end_date="2026-07-31",
    )
    assert preview["would_confirm"] is False
    assert "may lodge but cannot confirm" in " ".join(preview["blockers"])  # type: ignore[arg-type]
    assert "lodging is allowed" in str(preview["reading"])


def test_guidance_payloads(store: Store) -> None:
    phases = (
        "compartment_setup",
        "requesting",
        "confirming",
        "activation",
        "occupancy_review",
        "maintenance",
        "completion",
        "contention",
    )
    for phase in phases:
        payload = glasshouse_depth.checklist(store, phase)
        assert payload["phase"] == phase
        assert int(str(payload["step_count"])) >= 5
        steps = payload["steps"]
        assert steps[0]["step"] == 1  # type: ignore[index]
    with pytest.raises(ValidationError, match="phase must be one of"):
        glasshouse_depth.checklist(store, "harvesting")
    glossary = glasshouse_depth.glossary(store)
    terms = [row["term"] for row in glossary["terms"]]  # type: ignore[union-attr]
    assert len(terms) == 72 and "peak occupancy" in terms
    faq = glasshouse_depth.frequently_asked(store)
    assert len(faq["questions"]) == 36  # type: ignore[arg-type]
    first_q = faq["questions"][0]["question"]  # type: ignore[index]
    assert "requested booking hold benches" in first_q


def test_method_notes_thresholds(store: Store) -> None:
    notes = glasshouse_depth.method_notes(store)
    assert notes["booking_warning_days"] == declarations.GLASSHOUSE_BOOKING_WARNING_DAYS
    assert notes["booking_warning_days"] == 14
    assert notes["overdue_grace_days"] == 7
    assert "peak" in str(notes["thresholds"]["capacity"])  # type: ignore[index]
    assert len(notes["notes"]) >= 15  # type: ignore[arg-type]


def test_cli_depth_and_attention_exit_codes(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import run_ok_line

    run_ok_line(
        db,
        "glasshouse compartment-create --code GH-1 --name House"
        " --climate-zone arid --bench-count 4 --bench-area-m2 8",
    )
    run_ok_line(
        db,
        "glasshouse booking-request --code BK-1 --compartment-id 1"
        " --purpose trial --benches-reserved 4"
        " --start-date 2022-06-05 --end-date 2022-06-20 --requester ana",
    )
    # Unconfirmed ask starting inside the warning window: dashboard
    # and contention exit 1 while a decision waits.
    code, payload = run_json_line(db, capsys, "glasshouse dashboard")
    assert code == 1 and payload["healthy"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse briefing")
    assert code == 0 and "attention" in str(payload["reading"])  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse checklist confirming")
    assert code == 0 and payload["step_count"] >= 5  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse glossary")
    assert len(payload["terms"]) == 72  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse faq")
    assert len(payload["questions"]) == 36  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse methods")
    assert payload["overdue_grace_days"] == 7  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "glasshouse quality 1")
    assert payload["compartment_code"] == "GH-1"  # type: ignore[index]
    code, payload = run_json_line(
        db,
        capsys,
        "glasshouse preview-request --compartment-id 1 --benches-reserved 2"
        " --start-date 2022-07-01 --end-date 2022-07-31",
    )
    assert code == 0 and payload["would_confirm"] is True  # type: ignore[index]
    code, payload = run_json_line(
        db, capsys, "glasshouse utilization --start-date 2022-06-01 --end-date 2022-06-30"
    )
    assert payload["window_days"] == 30  # type: ignore[index]
