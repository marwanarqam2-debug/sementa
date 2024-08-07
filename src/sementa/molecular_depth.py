"""Molecular depth: briefings, guidance, quality, and previews.

The bench discipline around fingerprinting -- when to sample, what
a duplicate suspect obliges, why a retired panel's fingerprints
still count -- served as data beside the records, plus quality
grading for panels and previews for retiring a panel or
re-genotyping an accession. Guidance wording matches the
operations guide so training and tooling speak one vocabulary.

Quality grading in practice:

- Grade panels before the sampling season, not after it.
- A draft panel with no samples is a plan, not a capability.
- Failure share above a quarter points at tissue or protocol,
  rarely at the accessions themselves.
- Informative loci are the panel's real size; locus count alone
  flatters panels whose markers are silent here.
- Stalled samples drag the grade because evidence delayed is
  distribution delayed.
- Previews exist so retirement and re-genotyping are argued
  with numbers before they are recorded.
- Briefings translate counts into readings for managers who
  will not open the allele table.
- Guidance wording is reviewed with the lab, since bench staff
  are the readers who must act on it.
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
        "Sample the same plants the passport data describes.",
        "Avoid border plants where pollen contamination is likely.",
        "Photograph the sampled plants with the tube labels in frame.",
        "Note growth stage; young leaf extracts cleaner than senescent.",
        "Keep tissue cold from plot to freezer without gaps.",
        "Record plant count behind every bulk sample.",
    ),
    "extraction": (
        "Record concentration and purity for every extract.",
        "A zero yield is a failed sample with a reason, not a retry in secret.",
        "Keep extract aliquots so a failed plate does not need new tissue.",
        "Note the protocol version in the sample notes.",
        "Blank extractions travel with every batch as controls.",
        "Purity outside 1.7 to 2.0 usually means re-extract, not proceed.",
        "Aliquot extracts before the first plate, not after a failure.",
        "Record freezer position so extracts can be found in a year.",
        "Log extract yield beside concentration every time.",
        "Keep extraction blanks labelled as controls.",
    ),
    "calling": (
        "Call every locus the plate supports; blanks are missing data.",
        "Correct a call in place; the audit keeps both readings.",
        "Check call quality before completing the genotype.",
        "Complete only at or above the panel call minimum.",
        "Second-read any locus that would create a duplicate suspect.",
        "Record allele binning decisions in the sample notes.",
        "Bin alleles against the panel ladder, never by eye alone.",
        "Flag stutter peaks in notes where calling was judgement.",
        "Save plate images with the genotype record.",
        "Second-read loci that decide duplicate suspects.",
    ),
    "panel_design": (
        "Choose loci polymorphic in this collection, not just in the literature.",
        "Spread loci across chromosomes so linkage does not fake similarity.",
        "Pilot the panel on known duplicates and known distinct accessions.",
        "Record the provider and protocol version with the panel.",
        "Retire a panel when its loci stop separating new material.",
        "Cost the panel per informative locus, not per locus bought.",
        "Keep one bridge accession on every successor panel.",
        "Review locus informativeness after each season.",
        "Pilot successor panels on bridge accessions.",
    ),
    "quality_control": (
        "Re-run one known fingerprint on every plate as a control.",
        "Investigate call quality below 0.9 before completing a sample.",
        "Check heterozygosity outliers for contamination or mixed tissue.",
        "Compare new fingerprints against duplicate suspects immediately.",
        "Audit a sample of calls against the raw plate readings quarterly.",
        "Track failure rate by tissue type each quarter.",
        "Blind re-call a plate sample and compare callers.",
        "Publish failure rates where samplers can see them.",
        "Review heterozygosity outliers monthly.",
    ),
    "distribution_hold": (
        "Check duplicate suspects before promising seed to a requester.",
        "Hold distribution when repeat fingerprints disagree.",
        "Tell the requester identity is being verified, with a date.",
        "Release the hold only on a recorded resolution, not a phone call.",
        "Note the hold and its release in the accession record.",
        "Date every hold; undated holds become silent refusals.",
        "Review holds weekly with the distribution queue.",
        "Tell requesters the review date for every hold.",
        "Log hold releases with their evidence.",
    ),
    "safety_verification": (
        "Fingerprint safety duplicates on arrival at the partner site.",
        "Compare against the home fingerprint before accepting the deposit.",
        "Investigate mismatches as possible labelling errors in transit.",
        "Re-verify a rotating sample of deposits every year.",
        "Fingerprint before dispatch as well as on arrival.",
        "Share mismatch evidence with the partner in writing.",
        "Compare profiles before accepting any deposit.",
        "Archive partner fingerprints with deposits.",
    ),
    "resolving_duplicates": (
        "Treat identical fingerprints as suspects, not proof of identity.",
        "Compare passport data and morphology before merging anything.",
        "Re-sample both accessions when the stakes are distribution.",
        "Record the resolution in both accessions' notes.",
        "Never delete the losing record; deaccession with a reason.",
        "Keep both passport records linked after resolution.",
        "Tell requesters which accession name is now citable.",
        "Link resolved pairs in both accession notes.",
        "Update catalogue entries after resolution.",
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
    "private allele": "A variant carried by exactly one fingerprinted accession.",
    "core subset": "Few accessions chosen to cover most alleles in the collection.",
    "Rogers distance": "Root-mean-square allele-frequency difference, 0 to 1.",
    "bridge accession": "Material fingerprinted on two panels, linking their results.",
    "call quality": "Confidence in one locus reading, recorded from 0 to 1.",
    "extraction": "DNA isolation from tissue; yield and purity are recorded.",
    "contamination": "Foreign DNA or tissue corrupting a sample's profile.",
    "similarity": "Share of shared loci where two fingerprints agree exactly.",
    "bulk sample": "Tissue pooled from several plants, averaging the accession.",
    "single-plant sample": "Tissue from one plant; fingerprints that individual.",
    "allele binning": "Grouping raw fragment sizes into named allele classes.",
    "control sample": "Known material run on every plate to catch scoring drift.",
    "plate": "The batch of samples genotyped together in one lab run.",
    "locus dropout": "A locus failing to amplify in an otherwise good sample.",
    "null allele": "A variant invisible to the assay, mimicking homozygosity.",
    "identity confirmation": "Repeat fingerprint agreeing with the first profile.",
    "distribution hold": "Pausing distribution while identity is unresolved.",
    "safety duplicate": "A backup holding at another site, verified by fingerprint.",
    "genetic drift": "Allele frequency change between regeneration cycles.",
    "effective population": "Parents contributing genes, not just plants standing.",
    "rogueing": "Removing off-type plants before they pollinate the plot.",
    "isolation distance": "Separation keeping foreign pollen from a seed crop.",
    "seed lot": "Seed harvested together and stored as one inventory unit.",
    "viability": "Share of seed able to germinate under test conditions.",
    "dormancy": "Viable seed refusing to germinate until conditions change.",
    "recalcitrance": "Seed killed by drying or freezing, needing other storage.",
    "orthodoxy": "Seed tolerating drying and cold storage for decades.",
    "passport data": "Origin and identity records accompanying an accession.",
    "core collection": "Subset representing most diversity of the whole holding.",
    "allele capture": "Share of known alleles a sampling plan is expected to keep.",
    "regeneration": "Growing seed out to refresh quantity and viability.",
    "characterization": "Recording traits that describe an accession's material.",
    "evaluation": "Testing performance under defined conditions or stresses.",
    "quarantine": "Isolation and inspection before material joins the collection.",
    "phytosanitary certificate": "Official statement that material is pest-free.",
    "material transfer agreement": "Terms governing seed shared with a requester.",
    "deaccession": "Formal removal of an accession from the active collection.",
    "inventory audit": "Physical count reconciled against the register.",
    "germination test": "Counted sprouting under controlled conditions.",
    "moisture content": "Seed water share, governing safe storage life.",
    "base collection": "Long-term storage, opened only for regeneration.",
    "active collection": "Working stock drawn on for distribution and tests.",
    "working sample": "Seed drawn for a test, not returned to the lot.",
    "extract aliquot": "Stored portion of an extraction kept for re-runs.",
    "informative locus": "A locus that varies across this collection.",
    "panel retirement": "Stopping new samples on a panel; evidence remains.",
    "stutter peak": "PCR artefact beside a true allele peak, binned with care.",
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
        "How many loci does a panel need?",
        "Enough polymorphic loci that unrelated accessions rarely match; "
        "the diversity report shows how many loci actually inform.",
    ),
    (
        "What does a private allele oblige?",
        "Its carrier is irreplaceable for that variant: prioritise its "
        "regeneration, safety duplication, and inclusion in any core set.",
    ),
    (
        "Can fingerprints from two panels be compared?",
        "Only through bridge accessions fingerprinted on both; loci and "
        "allele labels do not translate between technologies.",
    ),
    (
        "When should distribution wait for fingerprinting?",
        "When a duplicate suspect is unresolved or the accession has no "
        "fingerprint and its passport data is thin or contested.",
    ),
    (
        "Bulk or single-plant tissue?",
        "Bulk describes the accession as distributed; single-plant "
        "describes an individual and suits purification work.",
    ),
    (
        "What if repeat fingerprints disagree?",
        "Treat the accession as mislabelled until re-sampling from the "
        "original lot settles which profile belongs to it.",
    ),
    (
        "Why keep failed samples?",
        "Failure rates by tissue show where material is lost, and a "
        "failed extraction is evidence about the accession itself.",
    ),
    (
        "What purity range should an extract show?",
        "Around 1.7 to 2.0 on the usual ratio. Outside it, re-extract "
        "rather than spending a plate on inhibited chemistry.",
    ),
    (
        "Why fingerprint safety duplicates twice?",
        "Before dispatch and on arrival. A mismatch then localises the "
        "error to transit labelling instead of either collection.",
    ),
    (
        "Can a corrected call change a duplicate verdict?",
        "Yes, and the audit keeps both readings. Re-run duplicate "
        "suspects after corrections before promising seed.",
    ),
    (
        "What makes a locus informative?",
        "It varies in this collection. A locus fixed across every "
        "accession costs a plate well and separates nothing.",
    ),
    (
        "How long should extracts be kept?",
        "At least until the fingerprint is verified and any duplicate "
        "suspect resolved; aliquots make re-runs cheap insurance.",
    ),
    (
        "Single-plant or bulk for safety verification?",
        "Match the home fingerprint's sampling. Comparing bulk against "
        "single-plant profiles manufactures mismatches from sampling.",
    ),
)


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
    grade = guidance.Deductions()
    samples = int(str(summary["samples"]))
    by_status = cast("dict[str, int]", summary["samples_by_status"])
    failed = by_status.get("failed", 0)
    grade.deduct(20.0, "panel still in draft", when=panel.status == "draft")
    grade.deduct(30.0, "no samples taken on this panel", when=samples == 0)
    grade.deduct(
        15.0,
        f"{failed} of {samples} samples failed",
        when=bool(samples and failed / samples > 0.25),
    )
    grade.deduct(
        25.0,
        "no informative loci observed",
        when=bool(samples and int(str(diversity["informative_loci"])) == 0),
    )
    stalled = [
        row
        for row in molecular_reports.stalled_samples(store, today=today)
        if row["panel_code"] == panel.code
    ]
    grade.deduct(
        min(15.0, 5.0 * len(stalled)),
        f"{len(stalled)} sample(s) stalled before genotyping",
        when=bool(stalled),
    )
    return grade.payload("panel_code", panel.code)


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every non-retired panel graded, worst first."""
    live = (
        panel for panel in molecular.list_panels(store, limit=10000) if panel.status != "retired"
    )
    return guidance.portfolio(store, live, panel_quality, today)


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
            "Duplicate suspects need passport and morphology evidence before merging.",
            "Core subsets are greedy suggestions; coverage arithmetic is shown.",
            "Rogers distance uses shared loci only and says so when none are shared.",
            "Private alleles are private among fingerprinted accessions, not worldwide.",
            "A retired panel's fingerprints remain comparable within that panel.",
            "Similarity percentages name their panel or they mean nothing.",
            "Cluster ceilings are reported so groupings can be challenged.",
            "Call quality is evidence about the reading, not the accession.",
            "Extraction yield predicts plate success better than tissue mass.",
            "Fingerprint coverage is reported by family to expose blind spots.",
        ],
    }


checklist, glossary, frequently_asked = guidance.accessors(_CHECKLISTS, _GLOSSARY, _QUESTIONS)
