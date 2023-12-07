"""CLI handlers for molecular panels, samples, and fingerprints."""

import argparse

from sementa import cli_support as cli
from sementa import molecular, molecular_depth, molecular_reports
from sementa.store import Store

_MOLECULAR_COMMANDS = (
    (
        "panel-create",
        "define a draft marker panel",
        "--code! --name! --marker-type=ssr@MOLECULAR_MARKER_TYPES --family="
        " --locus-count!:int --provider= ...notes",
    ),
    (
        "panel-list",
        "list marker panels",
        "--status@MOLECULAR_PANEL_STATUSES --marker-type@MOLECULAR_MARKER_TYPES"
        " --family ...page",
    ),
    ("panel-show", "one panel with sample census and yield", "panel_id:int"),
    ("panel-activate", "activate a draft panel for sampling", "panel_id:int"),
    ("panel-retire", "retire a panel, reason on record", "panel_id:int --reason!"),
    (
        "sample-collect",
        "take tissue from an accession for a panel",
        "--code! --accession-id!:int --panel-id!:int"
        " --tissue=leaf@MOLECULAR_TISSUES --collected-date! ...notes",
    ),
    (
        "sample-list",
        "list genotype samples",
        "--status@MOLECULAR_SAMPLE_STATUSES --panel-id:int --accession-id:int"
        " --tissue@MOLECULAR_TISSUES ...page",
    ),
    ("sample-show", "one sample with call coverage", "sample_id:int"),
    (
        "sample-extract",
        "record DNA extraction yield",
        "sample_id:int --dna-concentration!:float --purity-ratio:float",
    ),
    (
        "call",
        "record or correct one locus allele call",
        "sample_id:int --locus! --allele-a= --allele-b=" " --call-quality=1.0:float ...notes",
    ),
    ("calls", "every allele call on one sample", "sample_id:int"),
    ("coverage", "called loci against the fingerprint minimum", "sample_id:int"),
    ("complete", "complete genotyping at or above the minimum", "sample_id:int --genotyped-date"),
    ("fail", "fail a sample, reason on record", "sample_id:int --reason!"),
    ("discard", "discard a sample, reason on record", "sample_id:int --reason!"),
    ("fingerprint", "one sample's allele profile and heterozygosity", "sample_id:int"),
    ("accession", "every fingerprint held for one accession", "accession_id:int"),
    ("duplicates", "identical-fingerprint accession pairs (exit 1 if any)", "--minimum-loci=3:int"),
    (
        "near-duplicates",
        "near-identical fingerprint pairs",
        "--minimum-loci=5:int --minimum-agreement=90.0:float",
    ),
    ("diversity", "allele counts and heterozygosity per locus", "panel_id:int"),
    ("coverage-gap", "active accessions without a fingerprint, by family"),
    ("failures", "sample loss rates by tissue"),
    ("stalled", "samples ageing before genotyping (exit 1 if any)", "--stalled-days=90:int"),
    ("dashboard", "molecular fingerprinting health (exit 1 if attention)"),
    ("briefing", "one panel as the lab manager reads it", "panel_id:int"),
    ("accession-briefing", "one accession's fingerprint standing", "accession_id:int"),
    ("checklist", "ordered bench steps for one molecular phase", "phase"),
    ("glossary", "molecular terms in teaching order"),
    ("faq", "questions new lab staff ask first"),
    ("quality", "audit-readiness grade for one panel", "panel_id:int"),
    ("portfolio-quality", "every live panel graded, worst first"),
    ("preview-retire", "what retiring a panel would strand", "panel_id:int"),
    ("preview-regenotype", "whether re-genotyping adds evidence", "accession_id:int"),
    ("methods", "molecular definitions and thresholds"),
)


def _discard(store: Store, args: argparse.Namespace) -> cli.HandlerResult:
    sample = molecular.fail_sample(store, args.sample_id, reason=args.reason, discard=True)
    return sample.as_dict(), 0


_MOLECULAR_HANDLERS: dict[str, cli.Handler] = {
    "panel-create": cli.record(
        molecular.create_panel,
        "code name marker_type family locus_count provider notes",
    ),
    "panel-list": cli.listing(molecular.list_panels, "status marker_type family limit offset"),
    "panel-show": cli.answer(molecular.panel_summary, by="panel_id"),
    "panel-activate": cli.record(molecular.activate_panel, by="panel_id"),
    "panel-retire": cli.record(molecular.retire_panel, "reason", by="panel_id"),
    "sample-collect": cli.record(
        molecular.collect_sample,
        "code accession_id panel_id tissue collected_date notes",
    ),
    "sample-list": cli.listing(
        molecular.list_samples, "status panel_id accession_id tissue limit offset"
    ),
    "sample-show": cli.answer(molecular.call_coverage, by="sample_id"),
    "sample-extract": cli.record(
        molecular.record_extraction, "dna_concentration purity_ratio", by="sample_id"
    ),
    "call": cli.record(
        molecular.record_call, "locus allele_a allele_b call_quality notes", by="sample_id"
    ),
    "calls": cli.listing(molecular.list_calls, by="sample_id"),
    "coverage": cli.answer(molecular.call_coverage, by="sample_id"),
    "complete": cli.record(molecular.complete_genotyping, "genotyped_date", by="sample_id"),
    "fail": cli.record(molecular.fail_sample, "reason", by="sample_id"),
    "discard": _discard,
    "fingerprint": cli.answer(molecular.fingerprint, by="sample_id"),
    "accession": cli.answer(molecular.accession_fingerprints, by="accession_id"),
    "duplicates": cli.flagged_answer(molecular_reports.duplicate_suspects, "minimum_loci"),
    "near-duplicates": cli.answer(
        molecular_reports.near_duplicates, "minimum_loci minimum_agreement"
    ),
    "diversity": cli.answer(molecular_reports.panel_diversity, by="panel_id"),
    "coverage-gap": cli.answer(molecular_reports.coverage_gap),
    "failures": cli.answer(molecular_reports.failure_rates),
    "stalled": cli.flagged_answer(molecular_reports.stalled_samples, "stalled_days"),
    "dashboard": cli.dashboard(molecular_reports.molecular_dashboard),
    "briefing": cli.answer(molecular_depth.panel_briefing, by="panel_id"),
    "accession-briefing": cli.answer(molecular_depth.accession_briefing, by="accession_id"),
    "checklist": cli.answer(molecular_depth.checklist, "phase"),
    "glossary": cli.answer(molecular_depth.glossary),
    "faq": cli.answer(molecular_depth.frequently_asked),
    "quality": cli.answer(molecular_depth.panel_quality, by="panel_id"),
    "portfolio-quality": cli.answer(molecular_depth.portfolio_quality),
    "preview-retire": cli.answer(molecular_depth.retire_preview, by="panel_id"),
    "preview-regenotype": cli.answer(molecular_depth.regenotype_preview, by="accession_id"),
    "methods": cli.answer(molecular_depth.method_notes),
}

GROUP = cli.Group(
    "molecular",
    "marker panels, genotype samples, and DNA fingerprints",
    _MOLECULAR_COMMANDS,
    _MOLECULAR_HANDLERS,
)
