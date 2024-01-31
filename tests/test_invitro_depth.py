"""In-vitro depth: briefings, guidance, quality, previews."""

import pytest

from conftest import run_json_line, run_line, seed_cli_accession
from sementa import invitro, invitro_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_invitro import add_accession, growing_line, make_line


def test_guidance_payloads(store: Store) -> None:
    checklist = invitro_depth.checklist(store, "subculture")
    assert checklist["phase"] == "subculture"
    assert checklist["step_count"] == len(checklist["steps"])
    with pytest.raises(ValidationError):
        invitro_depth.checklist(store, "sequencing")
    terms = {row["term"] for row in invitro_depth.glossary(store)["terms"]}
    assert {"explant", "subculture", "acclimatisation"} <= terms
    assert len(invitro_depth.frequently_asked(store)["questions"]) == 22


def test_line_briefing_readings(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    briefing = invitro_depth.line_briefing(store, line_id)
    assert "overdue" in str(briefing["reading"])
    invitro.record_subculture(store, line_id, event_date="2026-05-25", vessels_after=12)
    briefing = invitro_depth.line_briefing(store, line_id)
    assert "within its transfer interval" in str(briefing["reading"])


def test_accession_briefing_and_previews(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    preview = invitro_depth.initiation_preview(store, accession_id)
    assert "uncovered" in str(preview["reading"])
    line_id = growing_line(store, accession_id)
    briefing = invitro_depth.accession_briefing(store, accession_id)
    assert briefing["living_lines"] == 1
    discard = invitro_depth.discard_preview(store, line_id)
    assert "only living line" in str(discard["reading"])
    make_line(store, accession_id, code="IV-2")
    discard = invitro_depth.discard_preview(store, line_id)
    assert "other living lines" in str(discard["reading"])


def test_line_quality_grading(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = make_line(store, accession_id, initiated_date="2026-01-01", operator="")
    invitro.begin_multiplication(store, line_id)
    quality = invitro_depth.line_quality(store, line_id)
    assert quality["score"] == 55.0
    assert quality["grade"] == "needs_work"
    portfolio = invitro_depth.portfolio_quality(store)
    assert portfolio[0]["line_code"] == "IV-1"
    notes = invitro_depth.method_notes(store)
    assert notes["subculture_grace_days"] == 14


def test_depth_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "invitro initiate --code IV-1 --accession-id 1"
            " --initiated-date 2022-05-01 --operator tech",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "invitro quality 1")
    assert code == 0 and isinstance(payload, dict)
    assert run_line(db, "invitro checklist subculture") == 0
    assert run_line(db, "invitro glossary") == 0
    assert run_line(db, "invitro faq") == 0
    assert run_line(db, "invitro methods") == 0
    assert run_line(db, "invitro briefing 1") == 0
    assert run_line(db, "invitro accession-briefing 1") == 0
    assert run_line(db, "invitro preview-discard 1") == 0
    assert run_line(db, "invitro preview-initiate 1") == 0
    assert run_line(db, "invitro portfolio-quality") == 0
    assert run_line(db, "invitro coverage") == 0
    assert run_line(db, "invitro contamination") == 0
    assert run_line(db, "invitro forecast") == 0
