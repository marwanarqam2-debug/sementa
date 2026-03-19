"""Fulfilment depth: guidance, quality, previews, and the CLI group."""

import datetime

import pytest

from sementa import fulfilment, fulfilment_depth
from sementa import fulfilment_reservations as reservations
from sementa.distribution import create_request
from sementa.errors import ValidationError
from sementa.parties import create_recipient
from sementa.store import Store
from test_fulfilment import make_req, make_wait

TODAY = datetime.date(2026, 6, 1)


def test_guidance_accessors(store: Store) -> None:
    checklist = fulfilment_depth.checklist(store, "filling_a_backorder")
    assert checklist["phase"] == "filling_a_backorder"
    steps = checklist["steps"]
    assert isinstance(steps, list) and steps[0]["step"] == 1
    assert checklist["step_count"] == len(steps)
    with pytest.raises(ValidationError, match="phase must be one of"):
        fulfilment_depth.checklist(store, "winging_it")
    glossary = fulfilment_depth.glossary(store)
    terms = glossary["terms"]
    assert isinstance(terms, list)
    assert terms[0]["term"] == "backorder"
    assert any(term["term"] == "free seed" for term in terms)
    faq = fulfilment_depth.frequently_asked(store)
    questions = faq["questions"]
    assert isinstance(questions, list) and len(questions) == 32
    assert "priority" in questions[0]["question"]


def test_queue_briefing_readings(store: Store, stocked: dict[str, int]) -> None:
    empty = fulfilment_depth.queue_briefing(store, today=TODAY)
    assert empty["open_waits"] == 0
    assert "nobody is waiting" in str(empty["reading"])
    request_id = make_req(store, stocked)
    make_wait(
        store,
        stocked,
        request_id,
        needed_by="2026-05-01",
        requested_date="2026-04-01",
        notes="late already",
    )
    briefing = fulfilment_depth.queue_briefing(store, today=TODAY)
    assert briefing["overdue_waits"] == 1
    assert briefing["remaining_seeds"] == 300
    assert "past needed-by" in str(briefing["reading"])
    request = fulfilment_depth.request_briefing(store, request_id)
    assert "300 seed still owed" in str(request["reading"])


def test_wait_quality_deductions(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    tidy = fulfilment.create_backorder(
        store,
        code="BO-TIDY",
        request_id=request_id,
        accession_id=stocked["accession"],
        quantity_wanted=100,
        needed_by="2026-09-01",
        notes="substitute agreed",
    )
    graded = fulfilment_depth.wait_quality(store, tidy.id, today=TODAY)
    assert graded["score"] == 100.0 and graded["grade"] == "audit_ready"
    other = make_req(store, stocked, "REQ-2")
    messy = fulfilment.create_backorder(
        store,
        code="BO-MESSY",
        request_id=other,
        accession_id=stocked["accession"],
        quantity_wanted=100,
        priority="critical",
        requested_date="2026-01-10",
    )
    graded = fulfilment_depth.wait_quality(store, messy.id, today=TODAY)
    findings = graded["findings"]
    assert isinstance(findings, list)
    assert graded["score"] == 40.0  # undated, stale, critical, unnoted
    assert any("no needed-by" in finding for finding in findings)
    assert any("no fill at all" in finding for finding in findings)
    portfolio = fulfilment_depth.portfolio_quality(store, today=TODAY)
    assert [row["backorder_code"] for row in portfolio] == ["BO-MESSY", "BO-TIDY"]
    fulfilment.cancel_backorder(store, messy.id, reason="season missed")
    closed = fulfilment_depth.wait_quality(store, messy.id, today=TODAY)
    assert closed["score"] == 100.0 and closed["status"] == "cancelled"
    assert [
        row["backorder_code"] for row in fulfilment_depth.portfolio_quality(store, today=TODAY)
    ] == ["BO-TIDY"]


def test_wait_quality_overdue_and_partial_ageing(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait = fulfilment.create_backorder(
        store,
        code="BO-1",
        request_id=request_id,
        accession_id=stocked["accession"],
        quantity_wanted=300,
        needed_by="2026-05-01",
        requested_date="2026-01-10",
        notes="called twice",
    )
    fulfilment.fill_backorder(store, wait.id, lot_id=stocked["lot"], quantity_seeds=50)
    graded = fulfilment_depth.wait_quality(store, wait.id, today=TODAY)
    findings = graded["findings"]
    assert isinstance(findings, list)
    assert any("passed unswept" in finding for finding in findings)
    assert any("remainder ageing" in finding for finding in findings)
    assert graded["remaining_seeds"] == 250


def test_previews_write_nothing(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_req(store, stocked)
    wait_id = make_wait(
        store,
        stocked,
        request_id,
        needed_by="2026-05-01",
        requested_date="2026-04-01",
        notes="preview me",
    )
    wait = fulfilment.get_backorder(store, wait_id)
    reservations.reserve_stock(
        store,
        code="RSV-1",
        lot_id=stocked["lot"],
        request_id=request_id,
        quantity_seeds=4900,
        reason="paperwork",
        held_date="2026-04-20",
        expires_date="2026-05-20",
    )
    preview = fulfilment_depth.fill_preview(
        store, wait.id, lot_id=stocked["lot"], quantity_seeds=300
    )
    assert preview["blockers"] == []
    assert preview["status_after"] == "filled" and preview["remaining_after"] == 0
    too_much = fulfilment_depth.fill_preview(
        store, wait.id, lot_id=stocked["lot"], quantity_seeds=400
    )
    blockers = too_much["blockers"]
    assert isinstance(blockers, list) and "exceeds the remainder" in blockers[0]
    reserve = fulfilment_depth.reserve_preview(store, lot_id=stocked["lot"], quantity_seeds=200)
    assert reserve["fits"] is False and reserve["free_seeds"] == 100
    sweep = fulfilment_depth.sweep_preview(store, today=TODAY)
    assert sweep["reservations_to_expire"] == ["RSV-1"]
    assert sweep["backorders_to_expire"] == ["BO-1"]
    # Nothing moved: the wait is open and the hold still blocks.
    assert fulfilment.get_backorder(store, wait.id).status == "waiting"
    assert fulfilment.held_quantity(store, stocked["lot"]) == 4900
    reservations.sweep_expired(store, today=TODAY)
    closed_preview = fulfilment_depth.fill_preview(
        store, wait.id, lot_id=stocked["lot"], quantity_seeds=10
    )
    closed_blockers = closed_preview["blockers"]
    assert isinstance(closed_blockers, list)
    assert any("expired" in blocker for blocker in closed_blockers)
    clean = fulfilment_depth.sweep_preview(store, today=TODAY)
    assert "close nothing" in str(clean["reading"])


def test_method_notes(store: Store) -> None:
    notes = fulfilment_depth.method_notes(store)
    assert notes["reservation_default_days"] == 30
    assert notes["stale_days"] == 90
    thresholds = notes["thresholds"]
    assert isinstance(thresholds, dict)
    assert "needed-by" in thresholds["queue_order"]
    lines = notes["notes"]
    assert isinstance(lines, list) and len(lines) >= 10


def seed_cli_db(db: str) -> None:
    """Stocked collection plus one request, written through the API."""
    from conftest import make_lot, make_viability_test
    from sementa.accessions import create_accession
    from sementa.chambers import create_chamber
    from sementa.parties import create_donor
    from sementa.taxa import create_taxon

    store = Store(db, actor="curator")
    try:
        taxon = create_taxon(
            store,
            genus="Triticum",
            species="aestivum",
            family="Poaceae",
            storage_behaviour="orthodox",
        )
        donor = create_donor(
            store,
            code="DNR-1",
            name="Institute",
            donor_type="institution",
            agreement_status="signed",
        )
        accession = create_accession(
            store,
            taxon_id=taxon.id,
            donor_id=donor.id,
            number="ACC-0001",
            acquisition_date="2022-01-15",
        )
        chamber = create_chamber(
            store,
            code="ACT-9",
            name="Working store",
            chamber_type="active",
            temperature_c=5.0,
            relative_humidity=30.0,
            capacity_lots=40,
        )
        lot_id = make_lot(store, accession.id, chamber.id)
        make_viability_test(store, lot_id)
        recipient = create_recipient(
            store, code="RCP-1", name="University", recipient_type="institution", country="KE"
        )
        create_request(
            store,
            code="REQ-1",
            recipient_id=recipient.id,
            purpose="research",
            requested_date="2026-05-20",
        )
    finally:
        store.close()
