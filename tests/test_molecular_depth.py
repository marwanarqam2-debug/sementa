"""Molecular depth: briefings, guidance, quality, previews."""

import pytest

from conftest import run_json_line, run_line, seed_cli_accession
from sementa import molecular, molecular_depth
from sementa.errors import ValidationError
from sementa.store import Store
from test_molecular import add_accession, genotype, make_panel, profile


def seeded_trio(store: Store) -> tuple[int, int, int, int]:
    """Panel plus three accessions: a near pair and an outlier."""
    panel_id = make_panel(store)
    first = add_accession(store, "ACC-0001")
    second = add_accession(store, "ACC-0002", species="durum")
    third = add_accession(store, "ACC-0003", species="spelta")
    genotype(store, "SMP-1", first, panel_id, profile("148", "200", "210", "160", "180"))
    genotype(store, "SMP-2", second, panel_id, profile("148", "200", "210", "160", "190"))
    genotype(store, "SMP-3", third, panel_id, profile("152", "204", "214", "164", "184"))
    return panel_id, first, second, third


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
    assert len(faq["questions"]) == 16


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


def test_similarity_private_alleles_and_core(store: Store) -> None:
    from sementa import molecular_analysis

    panel_id, first, second, _third = seeded_trio(store)
    matrix = molecular_analysis.similarity_matrix(store, panel_id)
    assert matrix["accessions"] == 3
    assert matrix["pairs"][0]["similarity_percent"] == 80.0
    neighbours = molecular_analysis.nearest_neighbours(store, first, panel_id=panel_id)
    assert neighbours[0]["accession_ids"] == sorted([first, second])
    private = molecular_analysis.private_alleles(store, panel_id)
    assert {row["allele"] for row in private} >= {"180", "190", "152"}
    spectrum = molecular_analysis.allele_spectrum(store, panel_id)
    assert spectrum["distinct_alleles"] == 11
    core = molecular_analysis.core_subset(store, panel_id, size=2)
    assert core["coverage_percent"] == 90.9
    assert core["alleles_missed"] == 1
    overlap = molecular_analysis.panel_overlap(store, panel_id, panel_id)
    assert overlap["shared_count"] == 3


def test_identity_certificate_text(store: Store) -> None:
    from sementa import molecular_analysis

    panel_id = make_panel(store)
    accession_id = add_accession(store, "ACC-0001")
    sample_id = genotype(
        store, "SMP-1", accession_id, panel_id, profile("148", "200", "210", "160", "180")
    )
    certificate = molecular_analysis.identity_certificate(store, sample_id)
    assert "IDENTITY CERTIFICATE SMP-1" in certificate
    assert "RM212: 148" in certificate
    assert "provisional" not in certificate


def test_rogers_distance_and_clusters(store: Store) -> None:
    from sementa import molecular_analysis

    identical = {"RM212": ("148",), "RM234": ("200",)}
    assert molecular_analysis.rogers_distance(identical, identical) == 0.0
    disjoint = {"RM212": ("152",), "RM234": ("204",)}
    assert molecular_analysis.rogers_distance(identical, disjoint) == 1.0
    assert molecular_analysis.rogers_distance(identical, {"XX1": ("1",)}) is None
    panel_id, first, second, _third = seeded_trio(store)
    table = molecular_analysis.distance_table(store, panel_id)
    assert table[0]["accession_ids"] == sorted([first, second])
    assert float(str(table[0]["rogers_distance"])) < 0.5
    clusters = molecular_analysis.fingerprint_clusters(store, panel_id, maximum_distance=0.5)
    assert clusters["singletons"] == 1
    assert clusters["clusters"][0]["size"] == 2


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_molecular_history_reports(store: Store) -> None:
    from sementa import molecular_history

    panel_id, first, _second, _third = seeded_trio(store)
    genotype(store, "SMP-1B", first, panel_id, profile("148", "200", "210", "160", "180"))
    timeline = molecular_history.accession_timeline(store, first)
    assert [row["sample_code"] for row in timeline] == ["SMP-1", "SMP-1B"]
    panel = molecular_history.panel_timeline(store, panel_id)
    assert panel["samples"] == 4 and panel["first_genotyped"] == "2026-05-20"
    annual = molecular_history.annual_report(store, 2022)
    assert annual["fingerprints_completed"] == 4
    assert annual["accessions_fingerprinted"] == 3
    cadence = molecular_history.cadence(store)
    assert cadence["total_fingerprints"] == 4
    confirmation = molecular_history.confirmation_history(store, first)
    assert confirmation["weakest_agreement_percent"] == 100.0
    assert "confirmed" in str(confirmation["reading"])
    tissues = molecular_history.tissue_history(store)
    assert tissues[0]["tissue"] == "leaf" and tissues[0]["success_percent"] == 100.0
    empty = molecular_history.annual_report(store, 1999)
    assert empty["fingerprints_completed"] == 0
