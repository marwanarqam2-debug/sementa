"""Molecular fingerprinting: panels, samples, calls, duplicates.

The suite walks the bench sequence end to end and then the
comparison reports, because the rules that matter -- active panel
only, call minimum before completion, identical fingerprints
surfacing as suspects -- are sequence rules, not field rules.
"""

import pytest

from conftest import make_accession, make_taxon, run_json_line, run_line, seed_cli_accession
from sementa import molecular, molecular_reports
from sementa.accessions import set_accession_status
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store

LOCI = ("RM212", "RM234", "RM251", "RM259", "RM263")


def make_panel(store: Store, code: str = "SSR-WHEAT", locus_count: int = 5) -> int:
    panel = molecular.create_panel(
        store, code=code, name="Wheat SSR panel", family="Poaceae", locus_count=locus_count
    )
    molecular.activate_panel(store, panel.id)
    return panel.id


def add_accession(store: Store, number: str, *, species: str = "aestivum") -> int:
    taxon_id = make_taxon(store, species=species)
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")


def collect(store: Store, accession_id: int, panel_id: int, code: str = "SMP-1") -> int:
    sample = molecular.collect_sample(
        store,
        code=code,
        accession_id=accession_id,
        panel_id=panel_id,
        collected_date="2026-05-01",
    )
    return sample.id


def genotype(
    store: Store,
    code: str,
    accession_id: int,
    panel_id: int,
    alleles: dict[str, tuple[str, str]],
) -> int:
    sample_id = collect(store, accession_id, panel_id, code)
    molecular.record_extraction(store, sample_id, dna_concentration=42.0, purity_ratio=1.8)
    for locus, (first, second) in alleles.items():
        molecular.record_call(store, sample_id, locus=locus, allele_a=first, allele_b=second)
    molecular.complete_genotyping(store, sample_id, genotyped_date="2026-05-20")
    return sample_id


def profile(*values: str) -> dict[str, tuple[str, str]]:
    return {locus: (value, value) for locus, value in zip(LOCI, values, strict=True)}


def test_panel_lifecycle_and_retirement(store: Store) -> None:
    panel = molecular.create_panel(store, code="SNP-1", name="SNP set", locus_count=96)
    assert panel.status == "draft" and not panel.usable
    with pytest.raises(ValidationError):
        molecular.create_panel(store, code="SNP-2", name="Bad", locus_count=0)
    molecular.activate_panel(store, panel.id)
    assert molecular.get_panel(store, panel.id).usable
    with pytest.raises(RuleRefusedError):
        molecular.activate_panel(store, panel.id)
    retired = molecular.retire_panel(store, panel.id, reason="superseded by SNP-2")
    assert retired.status == "retired" and retired.retired_reason
    assert molecular.get_panel_by_code(store, "SNP-1").id == panel.id
    assert [row.code for row in molecular.list_panels(store, status="retired")] == ["SNP-1"]


def test_sampling_refusals(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    draft = molecular.create_panel(store, code="SSR-D", name="Draft", locus_count=5)
    with pytest.raises(RuleRefusedError, match="active panel"):
        molecular.collect_sample(
            store,
            code="SMP-1",
            accession_id=accession_id,
            panel_id=draft.id,
            collected_date="2026-05-01",
        )
    panel_id = make_panel(store)
    set_accession_status(store, accession_id, "deaccessioned", reason="duplicate holding")
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        molecular.collect_sample(
            store,
            code="SMP-1",
            accession_id=accession_id,
            panel_id=panel_id,
            collected_date="2026-05-01",
        )


def test_sample_flow_and_call_minimum(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    panel_id = make_panel(store)
    sample = molecular.get_sample(store, collect(store, accession_id, panel_id))
    with pytest.raises(RuleRefusedError, match="extracted"):
        molecular.record_call(store, sample.id, locus="RM212", allele_a="148")
    with pytest.raises(ValidationError, match="positive"):
        molecular.record_extraction(store, sample.id, dna_concentration=0.0)
    molecular.record_extraction(store, sample.id, dna_concentration=30.0)
    for locus in LOCI[:3]:
        molecular.record_call(store, sample.id, locus=locus, allele_a="148", allele_b="152")
    coverage = molecular.call_coverage(store, sample.id)
    assert coverage["coverage_percent"] == 60.0 and not coverage["meets_minimum"]
    with pytest.raises(RuleRefusedError, match="below the 80"):
        molecular.complete_genotyping(store, sample.id)
    molecular.record_call(store, sample.id, locus=LOCI[3], allele_a="160", allele_b="160")
    done = molecular.complete_genotyping(store, sample.id, genotyped_date="2026-05-20")
    assert done.fingerprinted and done.genotyped_date is not None
    fingerprint = molecular.fingerprint(store, sample.id)
    assert fingerprint["loci_called"] == 4
    assert fingerprint["heterozygous_loci"] == 3
    assert fingerprint["heterozygosity_percent"] == 75.0


def test_call_correction_and_panel_ceiling(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    panel_id = make_panel(store, locus_count=2)
    sample = molecular.get_sample(store, collect(store, accession_id, panel_id))
    molecular.record_extraction(store, sample.id, dna_concentration=10.0)
    molecular.record_call(store, sample.id, locus="RM212", allele_a="148")
    corrected = molecular.record_call(store, sample.id, locus="RM212", allele_a="150")
    assert corrected.allele_a == "150"
    assert len(molecular.list_calls(store, sample.id)) == 1
    molecular.record_call(store, sample.id, locus="RM234", allele_a="200")
    with pytest.raises(RuleRefusedError, match="already calls all"):
        molecular.record_call(store, sample.id, locus="RM251", allele_a="210")
    with pytest.raises(ValidationError):
        molecular.record_call(store, sample.id, locus="bad locus!", allele_a="210")
    with pytest.raises(ValidationError, match="at least one allele"):
        molecular.record_call(store, sample.id, locus="RM212")


def test_fail_and_discard_keep_reasons(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    panel_id = make_panel(store)
    first = molecular.collect_sample(
        store,
        code="SMP-1",
        accession_id=accession_id,
        panel_id=panel_id,
        collected_date="2026-05-01",
        tissue="seed",
    )
    failed = molecular.fail_sample(store, first.id, reason="no amplification")
    assert failed.status == "failed" and failed.failure_reason == "no amplification"
    discarded = molecular.fail_sample(store, first.id, reason="tube discarded", discard=True)
    assert discarded.status == "discarded"
    rates = molecular_reports.failure_rates(store)
    assert rates[0]["tissue"] == "seed" and rates[0]["loss_percent"] == 100.0


def test_duplicate_and_near_duplicate_detection(store: Store) -> None:
    panel_id = make_panel(store)
    first = add_accession(store, "ACC-0001")
    second = add_accession(store, "ACC-0002", species="durum")
    third = add_accession(store, "ACC-0003", species="spelta")
    genotype(store, "SMP-1", first, panel_id, profile("148", "200", "210", "160", "180"))
    genotype(store, "SMP-2", second, panel_id, profile("148", "200", "210", "160", "180"))
    genotype(store, "SMP-3", third, panel_id, profile("148", "200", "210", "160", "190"))
    suspects = molecular_reports.duplicate_suspects(store)
    assert len(suspects) == 1
    assert suspects[0]["accession_ids"] == sorted([first, second])
    assert suspects[0]["shared_loci"] == 5
    near = molecular_reports.near_duplicates(store, minimum_agreement=80.0)
    assert len(near) == 2
    assert all(row["agreement_percent"] == 80.0 for row in near)
    assert molecular_reports.duplicate_suspects(store, minimum_loci=6) == []


def test_panel_diversity_and_summary(store: Store) -> None:
    panel_id = make_panel(store)
    first = add_accession(store, "ACC-0001")
    second = add_accession(store, "ACC-0002", species="durum")
    genotype(store, "SMP-1", first, panel_id, profile("148", "200", "210", "160", "180"))
    mixed = profile("152", "200", "210", "160", "180")
    mixed["RM212"] = ("148", "152")
    genotype(store, "SMP-2", second, panel_id, mixed)
    diversity = molecular_reports.panel_diversity(store, panel_id)
    assert diversity["genotyped_samples"] == 2
    assert diversity["loci_observed"] == 5
    assert diversity["informative_loci"] == 1
    rm212 = next(row for row in diversity["loci"] if row["locus"] == "RM212")
    assert rm212["alleles"] == {"148": 3, "152": 1}
    assert rm212["observed_heterozygosity"] == 0.5
    summary = molecular.panel_summary(store, panel_id)
    assert summary["genotyped"] == 2 and summary["fingerprint_yield_percent"] == 100.0
    assert summary["accessions_fingerprinted"] == 2


def test_coverage_gap_and_dashboard(store: Store) -> None:
    panel_id = make_panel(store)
    first = add_accession(store, "ACC-0001")
    add_accession(store, "ACC-0002", species="durum")
    genotype(store, "SMP-1", first, panel_id, profile("148", "200", "210", "160", "180"))
    gap = molecular_reports.coverage_gap(store)
    assert gap["active_accessions"] == 2 and gap["fingerprinted"] == 1
    assert gap["coverage_percent"] == 50.0
    dashboard = molecular_reports.molecular_dashboard(store)
    assert dashboard["panels"] == 1 and dashboard["allele_calls"] == 5
    assert dashboard["healthy"] is True
    prints = molecular.accession_fingerprints(store, first)
    assert len(prints) == 1 and prints[0]["sample_code"] == "SMP-1"


def test_stalled_samples(store: Store) -> None:
    panel_id = make_panel(store)
    accession_id = add_accession(store, "ACC-0001")
    molecular.collect_sample(
        store,
        code="SMP-OLD",
        accession_id=accession_id,
        panel_id=panel_id,
        collected_date="2026-01-01",
    )
    stalled = molecular_reports.stalled_samples(store, stalled_days=90)
    assert [row["sample_code"] for row in stalled] == ["SMP-OLD"]
    assert stalled[0]["days_waiting"] > 90
    dashboard = molecular_reports.molecular_dashboard(store)
    assert dashboard["healthy"] is False


def test_molecular_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    assert run_line(db, "molecular panel-create --code SSR-1 --name Wheat --locus-count 2") == 0
    assert run_line(db, "molecular panel-activate 1") == 0
    assert (
        run_line(
            db,
            "molecular sample-collect --code SMP-1 --accession-id 1 --panel-id 1"
            " --collected-date 2022-05-01",
        )
        == 0
    )
    assert run_line(db, "molecular sample-extract 1 --dna-concentration 25.5") == 0
    assert run_line(db, "molecular call 1 --locus RM212 --allele-a 148 --allele-b 152") == 0
    assert run_line(db, "molecular call 1 --locus RM234 --allele-a 200") == 0
    assert run_line(db, "molecular complete 1 --genotyped-date 2022-05-20") == 0
    code, payload = run_json_line(db, capsys, "molecular fingerprint 1")
    assert code == 0
    assert isinstance(payload, dict) and payload["heterozygous_loci"] == 1
    code, payload = run_json_line(db, capsys, "molecular duplicates")
    assert code == 0 and payload == []
    assert run_line(db, "molecular dashboard") == 0
    assert run_line(db, "molecular panel-retire 1 --reason replaced") == 0
