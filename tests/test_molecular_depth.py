"""Molecular depth: briefings, guidance, quality, previews."""

import pytest

from conftest import run_json_line, run_line, seed_cli_accession
from sementa import molecular, molecular_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_molecular import add_accession, genotype, make_panel, profile


def test_guidance_payloads(store: Store) -> None:
    checklist = molecular_depth.checklist(store, "sampling")
    assert checklist["phase"] == "sampling"
    assert checklist["step_count"] == len(checklist["steps"])
    with pytest.raises(ValidationError):
        molecular_depth.checklist(store, "sequencing")
    glossary = molecular_depth.glossary(store)
    terms = {row["term"] for row in glossary["terms"]}
    assert {"panel", "fingerprint", "duplicate suspect"} <= terms
    faq = molecular_depth.frequently_asked(store)
    assert len(faq["questions"]) == 4


def test_panel_briefing_readings(store: Store) -> None:
    panel_id = make_panel(store)
    briefing = molecular_depth.panel_briefing(store, panel_id)
    assert "unproven" in str(briefing["reading"])
    accession_id = add_accession(store, "ACC-0001")
    genotype(store, "SMP-1", accession_id, panel_id, profile("148", "200", "210", "160", "180"))
    briefing = molecular_depth.panel_briefing(store, panel_id)
    assert briefing["diversity"]["genotyped_samples"] == 1
    assert "no informative loci" in str(briefing["reading"])


def test_accession_briefing_and_previews(store: Store) -> None:
    panel_id = make_panel(store)
    first = add_accession(store, "ACC-0001")
    second = add_accession(store, "ACC-0002", species="durum")
    genotype(store, "SMP-1", first, panel_id, profile("148", "200", "210", "160", "180"))
    genotype(store, "SMP-2", second, panel_id, profile("148", "200", "210", "160", "180"))
    briefing = molecular_depth.accession_briefing(store, first)
    assert briefing["fingerprint_count"] == 1
    assert len(briefing["duplicate_suspects"]) == 1
    assert "resolve before distribution" in str(briefing["reading"])
    preview = molecular_depth.regenotype_preview(store, first)
    assert preview["duplicate_suspects"] == 1
    third = add_accession(store, "ACC-0003", species="spelta")
    assert "passport-only" in str(molecular_depth.regenotype_preview(store, third)["reading"])
    retire = molecular_depth.retire_preview(store, panel_id)
    assert retire["samples_in_flight"] == 0 and retire["fingerprints_kept"] == 2


def test_panel_quality_grading(store: Store) -> None:
    draft = molecular.create_panel(store, code="SSR-D", name="Draft", locus_count=5)
    quality = molecular_depth.panel_quality(store, draft.id)
    assert quality["score"] == 50.0
    assert quality["grade"] == "audit_risk"
    panel_id = make_panel(store)
    accession_id = add_accession(store, "ACC-0001")
    genotype(store, "SMP-1", accession_id, panel_id, profile("148", "200", "210", "160", "180"))
    quality = molecular_depth.panel_quality(store, panel_id)
    assert quality["score"] == 75.0
    portfolio = molecular_depth.portfolio_quality(store)
    assert portfolio[0]["panel_code"] == "SSR-D"
    notes = molecular_depth.method_notes(store)
    assert notes["call_minimum_percent"] == 80.0


def test_depth_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    assert run_line(db, "molecular panel-create --code SSR-1 --name Wheat --locus-count 2") == 0
    code, payload = run_json_line(db, capsys, "molecular quality 1")
    assert code == 0 and isinstance(payload, dict) and payload["score"] == 50.0
    code, payload = run_json_line(db, capsys, "molecular checklist sampling")
    assert code == 0 and isinstance(payload, dict) and payload["step_count"] >= 4
    assert run_line(db, "molecular glossary") == 0
    assert run_line(db, "molecular faq") == 0
    assert run_line(db, "molecular methods") == 0
    assert run_line(db, "molecular briefing 1") == 0
    assert run_line(db, "molecular preview-retire 1") == 0
    assert run_line(db, "molecular preview-regenotype 1") == 0
    assert run_line(db, "molecular accession-briefing 1") == 0
    assert run_line(db, "molecular portfolio-quality") == 0
    assert run_line(db, "molecular coverage-gap") == 0
    assert run_line(db, "molecular failures") == 0
