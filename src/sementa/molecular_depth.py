"""Molecular depth: briefings, guidance, quality, and previews.

The bench discipline around fingerprinting -- when to sample, what
a duplicate suspect obliges, why a retired panel's fingerprints
still count -- served as data beside the records, plus quality
grading for panels and previews for retiring a panel or
re-genotyping an accession. Guidance wording matches the
operations guide so training and tooling speak one vocabulary.
"""

import datetime
from typing import cast

from sementa import declarations, guidance, molecular, molecular_reports
from sementa.store import Store

_CHECKLISTS: dict[str, tuple[str, ...]] = {
    "sampling": (
        "Confirm the accession is active and the panel is active.",
        "Take leaf tissue from several plants, not one favourite.",
        "Label the sample code on the tube before leaving the plot.",
        "Record tissue and collection date the same day.",
        "Freeze or dry tissue within the lab's stated window.",
    ),
    "extraction": (
        "Record concentration and purity for every extract.",
        "A zero yield is a failed sample with a reason, not a retry in secret.",
        "Keep extract aliquots so a failed plate does not need new tissue.",
        "Note the protocol version in the sample notes.",
    ),
    "calling": (
        "Call every locus the plate supports; blanks are missing data.",
        "Correct a call in place; the audit keeps both readings.",
        "Check call quality before completing the genotype.",
        "Complete only at or above the panel call minimum.",
    ),
    "resolving_duplicates": (
        "Treat identical fingerprints as suspects, not proof of identity.",
        "Compare passport data and morphology before merging anything.",
        "Re-sample both accessions when the stakes are distribution.",
        "Record the resolution in both accessions' notes.",
        "Never delete the losing record; deaccession with a reason.",
    ),
}

_GLOSSARY: dict[str, str] = {
    "panel": "A named locus set for one marker technology and family.",
    "locus": "One marker position scored across samples.",
    "allele": "The variant observed at a locus in one sample.",
    "fingerprint": "A sample's allele profile across a panel's loci.",
    "heterozygosity": "Share of called loci carrying two different alleles.",
    "duplicate suspect": "Two accessions with identical fingerprints.",
    "call minimum": "Coverage share a sample needs to count as genotyped.",
    "monomorphic": "A locus showing one allele across the collection.",
}

_QUESTIONS: tuple[tuple[str, str], ...] = (
    (
        "Why can a sample not complete below the call minimum?",
        "A fingerprint built on a few loci matches by chance; the "
        "minimum keeps identity claims honest.",
    ),
    (
        "Does retiring a panel invalidate its fingerprints?",
        "No. Retirement stops new samples; existing genotypes remain "
        "evidence and stay comparable within the panel.",
    ),
    (
        "Two accessions share a fingerprint. Are they duplicates?",
        "They are suspects. Passport data, morphology, and a fresh "
        "sample decide; the tool only surfaces the pair.",
    ),
    (
        "Why keep failed samples?",
        "Failure rates by tissue show where material is lost, and a "
        "failed extraction is evidence about the accession itself.",
    ),
)


def checklist(store: Store, phase: str) -> dict[str, object]:
    """Ordered bench steps for one molecular phase."""
    return guidance.checklist_payload(phase, _CHECKLISTS)


def glossary(store: Store) -> dict[str, object]:
    """Molecular terms in teaching order."""
    return guidance.glossary_payload(_GLOSSARY)


def frequently_asked(store: Store) -> dict[str, object]:
    """Questions new lab staff ask first."""
    return guidance.faq_payload(_QUESTIONS)


def panel_briefing(store: Store, panel_id: int) -> dict[str, object]:
    """One panel as the lab manager reads it: yield and diversity."""
    summary = molecular.panel_summary(store, panel_id)
    diversity = molecular_reports.panel_diversity(store, panel_id)
    return {
        "panel": summary,
        "diversity": {
            key: diversity[key]
            for key in (
                "genotyped_samples",
                "loci_observed",
                "informative_loci",
                "mean_alleles_per_locus",
            )
        },
        "reading": _panel_reading(summary, diversity),
    }


def _panel_reading(summary: dict[str, object], diversity: dict[str, object]) -> str:
    if int(str(summary["samples"])) == 0:
        return "no samples yet; the panel is defined but unproven"
    if int(str(diversity["informative_loci"])) == 0:
        return "no informative loci observed; this panel cannot separate accessions"
    yield_percent = summary["fingerprint_yield_percent"]
    if yield_percent is not None and float(str(yield_percent)) < 50.0:
        return "fingerprint yield under half; review tissue and extraction losses"
    return "panel is producing usable fingerprints"


def accession_briefing(store: Store, accession_id: int) -> dict[str, object]:
    """One accession's fingerprint standing and duplicate exposure."""
    fingerprints = molecular.accession_fingerprints(store, accession_id)
    suspects = [
        row
        for row in molecular_reports.duplicate_suspects(store)
        if accession_id in cast("list[int]", row["accession_ids"])
    ]
    return {
        "accession_id": accession_id,
        "fingerprints": fingerprints,
        "fingerprint_count": len(fingerprints),
        "duplicate_suspects": suspects,
        "reading": (
            "unresolved duplicate suspect; resolve before distribution"
            if suspects
            else "fingerprinted with no identical match"
            if fingerprints
            else "no fingerprint yet; identity rests on passport data"
        ),
    }


def panel_quality(
    store: Store, panel_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Audit-readiness grade for one panel, with reasons."""
    panel = molecular.get_panel(store, panel_id)
    summary = molecular.panel_summary(store, panel_id)
    diversity = molecular_reports.panel_diversity(store, panel_id)
    score = 100.0
    findings: list[str] = []
    if panel.status == "draft":
        score -= 20.0
        findings.append("panel still in draft")
    samples = int(str(summary["samples"]))
    if samples == 0:
        score -= 30.0
        findings.append("no samples taken on this panel")
    by_status = cast("dict[str, int]", summary["samples_by_status"])
    failed = by_status.get("failed", 0)
    if samples and failed / samples > 0.25:
        score -= 15.0
        findings.append(f"{failed} of {samples} samples failed")
    if samples and int(str(diversity["informative_loci"])) == 0:
        score -= 25.0
        findings.append("no informative loci observed")
    stalled = [
        row
        for row in molecular_reports.stalled_samples(store, today=today)
        if row["panel_code"] == panel.code
    ]
    if stalled:
        score -= min(15.0, 5.0 * len(stalled))
        findings.append(f"{len(stalled)} sample(s) stalled before genotyping")
    if not findings:
        findings.append("no audit hygiene findings")
    score = max(0.0, score)
    return {
        "panel_code": panel.code,
        "score": round(score, 1),
        "grade": guidance.audit_grade(score),
        "findings": findings,
    }


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every non-retired panel graded, worst first."""
    rows = [
        panel_quality(store, panel.id, today=today)
        for panel in molecular.list_panels(store, limit=10000)
        if panel.status != "retired"
    ]
    rows.sort(key=lambda row: float(str(row["score"])))
    return rows


def retire_preview(store: Store, panel_id: int) -> dict[str, object]:
    """What retiring a panel would strand, before recording it."""
    panel = molecular.get_panel(store, panel_id)
    summary = molecular.panel_summary(store, panel_id)
    by_status = cast("dict[str, int]", summary["samples_by_status"])
    in_flight = int(str(by_status.get("collected", 0))) + int(str(by_status.get("extracted", 0)))
    return {
        "panel_code": panel.code,
        "status": panel.status,
        "samples_in_flight": in_flight,
        "fingerprints_kept": summary["genotyped"],
        "accessions_fingerprinted": summary["accessions_fingerprinted"],
        "reading": (
            f"{in_flight} in-flight sample(s) would need another panel or a reason"
            if in_flight
            else "nothing in flight; retirement strands no work"
        ),
    }


def regenotype_preview(store: Store, accession_id: int) -> dict[str, object]:
    """Whether re-genotyping an accession would add evidence."""
    briefing = accession_briefing(store, accession_id)
    count = int(str(briefing["fingerprint_count"]))
    return {
        "accession_id": accession_id,
        "existing_fingerprints": count,
        "duplicate_suspects": len(cast("list[object]", briefing["duplicate_suspects"])),
        "reading": (
            "re-genotype to resolve the duplicate suspect"
            if briefing["duplicate_suspects"]
            else "a second fingerprint would confirm, not discover"
            if count
            else "first fingerprint; identity evidence is currently passport-only"
        ),
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the molecular reports."""
    return {
        "call_minimum_percent": declarations.MOLECULAR_CALL_MINIMUM_PERCENT,
        "thresholds": {
            "fingerprint_minimum": "calls covering at least 80% of panel loci",
            "duplicate_suspect": "identical alleles at every shared locus, 3+ shared",
            "near_duplicate": "90%+ agreement over 5+ shared loci, not identical",
            "stalled_sample": "collected or extracted for over 90 days",
        },
        "notes": [
            "Allele labels are compared as recorded; binning is a lab decision.",
            "Heterozygosity is observed, not Hardy-Weinberg expected, unless labelled.",
            "Panels are never compared locus-by-locus across technologies.",
        ],
    }
