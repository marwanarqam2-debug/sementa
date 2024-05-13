"""Packaging depth: briefing, quality grading, previews, guidance."""

import datetime

import pytest

from sementa import packaging, packaging_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_packaging import make_packet

TODAY = datetime.date(2026, 6, 1)


def test_briefing_readings(store: Store, seeded_ids: dict[str, int]) -> None:
    briefing = packaging_depth.shelf_briefing(store, today=TODAY)
    assert briefing["healthy"] is True
    assert "5000 seed still loose" in str(briefing["reading"])
    packet_id = make_packet(store, seeded_ids)
    packaging.quarantine_packet(store, packet_id, reason="suspect seam")
    briefing = packaging_depth.shelf_briefing(store, today=TODAY)
    assert briefing["healthy"] is False
    assert "seal verdict" in str(briefing["reading"])


def test_quality_clean_packet(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    quality = packaging_depth.packet_quality(store, packet_id, today=TODAY)
    assert quality["score"] == 100.0 and quality["grade"] == "audit_ready"
    assert quality["findings"] == ["no audit hygiene findings"]


def test_quality_deductions_stack(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(
        store,
        seeded_ids,
        chamber_id=None,
        position_label="",
        moisture_percent=None,
        sealed_date="2024-01-01",
    )
    quality = packaging_depth.packet_quality(store, packet_id, today=TODAY)
    # overdue inspection 20 + unmeasured 10 + no position 5 + no chamber 5
    assert quality["score"] == 60.0 and quality["grade"] == "needs_work"
    findings = quality["findings"]
    assert isinstance(findings, list) and len(findings) == 4


def test_quality_quarantine_and_label(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.record_inspection(
        store,
        packet_id,
        inspector="ada",
        seal_condition="compromised",
        label_legible=False,
    )
    quality = packaging_depth.packet_quality(store, packet_id, today=TODAY)
    # quarantined 40 + illegible label 15; bad seal not double-counted
    assert quality["score"] == 45.0 and quality["grade"] == "audit_risk"


def test_quality_opened_stale_and_discarded(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.open_packet(store, packet_id, opened_date="2026-05-01")
    quality = packaging_depth.packet_quality(store, packet_id, today=TODAY)
    assert quality["score"] == 85.0  # opened stale 15
    packaging.discard_packet(store, packet_id, reason="seed exhausted")
    quality = packaging_depth.packet_quality(store, packet_id, today=TODAY)
    assert quality["score"] == 100.0  # closed history grades clean


def test_portfolio_worst_first(store: Store, seeded_ids: dict[str, int]) -> None:
    make_packet(store, seeded_ids)
    bad = make_packet(store, seeded_ids, code="PKT-2", moisture_percent=None)
    packaging.quarantine_packet(store, bad, reason="suspect")
    gone = make_packet(store, seeded_ids, code="PKT-3")
    packaging.discard_packet(store, gone, reason="empty")
    rows = packaging_depth.portfolio_quality(store, today=TODAY)
    assert [row["packet_code"] for row in rows] == ["PKT-2", "PKT-1"]


def test_pack_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    make_packet(store, seeded_ids, quantity_seeds=2000)
    preview = packaging_depth.pack_preview(
        store, lot_id=seeded_ids["lot"], quantity_seeds=1000, moisture_percent=5.0
    )
    assert preview["blockers"] == [] and preview["coverage_after_percent"] == 60.0
    preview = packaging_depth.pack_preview(
        store, lot_id=seeded_ids["lot"], quantity_seeds=3001, moisture_percent=9.5
    )
    blockers = preview["blockers"]
    assert isinstance(blockers, list) and len(blockers) == 2
    assert "would refuse" in str(preview["reading"])


def test_open_preview(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids, moisture_percent=9.0, waiver_reason="rescue")
    preview = packaging_depth.open_preview(store, packet_id, today=TODAY)
    assert preview["blockers"] == [] and preview["previously_opened"] is False
    warnings = preview["warnings"]
    assert isinstance(warnings, list) and len(warnings) == 2  # wet + never inspected
    packaging.open_packet(store, packet_id, opened_date="2026-05-20")
    preview = packaging_depth.open_preview(store, packet_id, today=TODAY)
    assert preview["blockers"] != []


def test_guidance_accessors(store: Store) -> None:
    checklist = packaging_depth.checklist(store, "sealing")
    assert checklist["step_count"] == 6
    steps = checklist["steps"]
    assert isinstance(steps, list) and steps[0]["step"] == 1
    with pytest.raises(ValidationError, match="phase must be one of"):
        packaging_depth.checklist(store, "vibes")
    glossary = packaging_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list) and len(terms) == 18
    faq = packaging_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 8


def test_every_checklist_phase_has_steps(store: Store) -> None:
    phases = (
        "drying_and_moisture",
        "choosing_containers",
        "sealing",
        "labelling_and_positions",
        "chamber_placement",
        "inspection_rounds",
        "opening_and_resealing",
        "quarantine_and_discard",
    )
    for phase in phases:
        payload = packaging_depth.checklist(store, phase)
        assert 5 <= int(str(payload["step_count"])) <= 7


def test_method_notes(store: Store) -> None:
    notes = packaging_depth.method_notes(store)
    assert notes["max_seal_moisture_percent"] == 8.0
    assert notes["inspection_interval_days"] == 365
    deductions = notes["quality_deductions"]
    assert isinstance(deductions, dict) and deductions["quarantined"] == 40


def test_lot_briefing(store: Store, seeded_ids: dict[str, int]) -> None:
    briefing = packaging_depth.lot_briefing(store, seeded_ids["lot"], today=TODAY)
    assert "loose seed" in str(briefing["reading"])
    make_packet(store, seeded_ids, quantity_seeds=2500)
    briefing = packaging_depth.lot_briefing(store, seeded_ids["lot"], today=TODAY)
    assert briefing["coverage_percent"] == 50.0
    assert "seals in good order" in str(briefing["reading"])
