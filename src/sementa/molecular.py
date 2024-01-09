"""Molecular characterization: marker panels, samples, allele calls.

Morphology cannot tell two seed lots apart once labels are in doubt;
a DNA fingerprint can. A marker panel names a locus set for one
technology (SSR, SNP, DArT, ...), a genotype sample carries one
accession's tissue through extraction to a called genotype, and
allele calls are the per-locus evidence. A sample only counts as
genotyped when calls cover at least the declared minimum share of
panel loci, so a mostly-empty plate never masquerades as a
fingerprint, and identical fingerprints across accessions surface
as duplicate suspects in the reports rather than being merged by
hand. Panels retire with a reason; samples fail or are discarded
with a reason; nothing is deleted, because a failed extraction is
still evidence about the accession's material.

Reading a fingerprint well:

- Allele labels are laboratory readings, not universal names; two
  panels can label the same variant differently.
- A heterozygous call proves two variants were seen, not that the
  accession is genetically uniform across its seed lot.
- Bulk tissue from several plants averages the accession; single
  plant tissue fingerprints that plant, which may differ.
- Call quality below 0.9 deserves a second look at the raw plate
  before the sample completes, especially at distinguishing loci.
- Correcting a call overwrites the reading but not the audit
  trail, so a disputed fingerprint can be reconstructed.
- A sample that fails extraction twice from seed tissue may need
  leaf tissue from a grow-out rather than a third attempt.
- Panel family matters: loci polymorphic in wheat may be silent
  in barley, and silent loci cannot separate accessions.
- Retiring a panel is a statement about future sampling, never a
  retraction of fingerprints already taken on it.
- The 80 percent call minimum is a floor for identity claims,
  not a target; complete plates should be the norm.
- Tissue choice follows the material: seed for dormant lots,
  leaf for growing plants, embryo where seed is scarce.
"""

import datetime
import re

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

_LOCUS = re.compile(r"^[A-Za-z][A-Za-z0-9._-]{0,63}$")
_ALLELE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")


class MarkerPanel(TimestampedRecord):
    """A named locus set for one marker technology.

    Panels are versioned by retirement rather than edited, because
    fingerprints taken under one locus set must stay interpretable
    after the lab moves to a better set.
    """

    code: str
    name: str
    marker_type: str
    family: str
    locus_count: int
    status: str
    provider: str
    retired_reason: str
    notes: str

    @property
    def usable(self) -> bool:
        return self.status == "active"

    DERIVED = ("usable",)


class GenotypeSample(TimestampedRecord):
    """One accession's tissue on its way to a fingerprint.

    The sample, not the accession, carries status and failure
    reasons, so repeat sampling never overwrites earlier evidence.
    """

    code: str
    accession_id: int
    panel_id: int
    tissue: str
    collected_date: datetime.date
    dna_concentration: float | None
    purity_ratio: float | None
    status: str
    failure_reason: str
    genotyped_date: datetime.date | None
    notes: str

    @property
    def fingerprinted(self) -> bool:
        return self.status == "genotyped"

    DERIVED = ("fingerprinted",)


class AlleleCall(TimestampedRecord):
    """One locus reading on one sample, corrected in place.

    Two rows for one locus would make the fingerprint ambiguous,
    so correction updates the row and the audit keeps both values.
    """

    sample_id: int
    locus: str
    allele_a: str
    allele_b: str
    call_quality: float
    notes: str

    @property
    def heterozygous(self) -> bool:
        return bool(self.allele_a and self.allele_b and self.allele_a != self.allele_b)

    @property
    def alleles(self) -> tuple[str, ...]:
        return tuple(sorted({a for a in (self.allele_a, self.allele_b) if a}))

    DERIVED = ("heterozygous",)


get_panel = make_getter("marker_panels", "marker panel", MarkerPanel)
get_panel_by_code = make_code_getter("marker_panels", "marker panel", MarkerPanel)
list_panels = make_lister(
    "marker_panels",
    MarkerPanel,
    "code",
    {
        "status": declarations.MOLECULAR_PANEL_STATUSES,
        "marker_type": declarations.MOLECULAR_MARKER_TYPES,
        "family": None,
    },
)
get_sample = make_getter("genotype_samples", "genotype sample", GenotypeSample)
get_sample_by_code = make_code_getter("genotype_samples", "genotype sample", GenotypeSample)
list_samples = make_lister(
    "genotype_samples",
    GenotypeSample,
    "collected_date DESC, code",
    {
        "status": declarations.MOLECULAR_SAMPLE_STATUSES,
        "panel_id": None,
        "accession_id": None,
        "tissue": declarations.MOLECULAR_TISSUES,
    },
)
list_calls = make_child_lister(
    "allele_calls", AlleleCall, "genotype_samples", "genotype sample", "sample_id", "locus, id"
)


def _require_locus(value: str) -> str:
    locus = validation.require_text("locus", value, max_length=64)
    if not _LOCUS.match(locus):
        raise ValidationError(f"locus must be a marker name like RM212 or SNP-1042: {locus!r}")
    return locus


def _require_allele(field: str, value: str) -> str:
    allele = validation.optional_text(field, value, max_length=32)
    if allele and not _ALLELE.match(allele):
        raise ValidationError(f"{field} must be an allele label like 148 or A: {allele!r}")
    return allele


@transactional
def create_panel(
    store: Store,
    *,
    code: str,
    name: str,
    marker_type: str = "ssr",
    family: str = "",
    locus_count: int,
    provider: str = "",
    notes: str = "",
) -> MarkerPanel:
    """Define a marker panel in draft; activation is a separate step."""
    values = validation.field_values(
        "name:text160 marker_type@MOLECULAR_MARKER_TYPES family:opt80"
        " locus_count:int1..100000 provider:opt160 notes:opt",
        name=name,
        marker_type=marker_type,
        family=family,
        locus_count=locus_count,
        provider=provider,
        notes=notes,
    )
    panel_id = store.create_coded_record(
        "marker_panels", code, {**values, "status": "draft"}, "marker panel", "molecular.panel"
    )
    return get_panel(store, panel_id)


@transactional
def activate_panel(store: Store, panel_id: int) -> MarkerPanel:
    """Draft -> active: the panel may now take samples."""
    panel = get_panel(store, panel_id)
    store.transition_record(
        "marker_panels",
        panel,
        "active",
        declarations.MOLECULAR_PANEL_TRANSITIONS,
        label="marker panel",
        action="molecular.panel_active",
        entity="marker_panel",
    )
    return get_panel(store, panel_id)


@transactional
def retire_panel(store: Store, panel_id: int, *, reason: str) -> MarkerPanel:
    """Retire a panel with a reason; existing fingerprints stay valid."""
    panel = get_panel(store, panel_id)
    store.transition_record(
        "marker_panels",
        panel,
        "retired",
        declarations.MOLECULAR_PANEL_TRANSITIONS,
        label="marker panel",
        action="molecular.panel_retired",
        entity="marker_panel",
        detail=validation.require_reason(reason),
        extra={"retired_reason": validation.require_reason(reason)},
    )
    return get_panel(store, panel_id)


@transactional
def collect_sample(
    store: Store,
    *,
    code: str,
    accession_id: int,
    panel_id: int,
    tissue: str = "leaf",
    collected_date: str | datetime.date,
    notes: str = "",
) -> GenotypeSample:
    """Take tissue from one accession for one active panel."""
    accession = get_accession(store, accession_id)
    panel = get_panel(store, panel_id)
    if not panel.usable:
        raise RuleRefusedError(
            f"panel {panel.code} is {panel.status}; samples need an active panel"
        )
    if accession.status == "deaccessioned":
        raise RuleRefusedError(
            f"accession {accession.number} is deaccessioned and cannot be sampled"
        )
    values = validation.field_values(
        "tissue@MOLECULAR_TISSUES collected_date:date notes:opt",
        tissue=tissue,
        collected_date=collected_date,
        notes=notes,
    )
    sample_id = store.create_coded_record(
        "genotype_samples",
        code,
        {**values, "accession_id": accession_id, "panel_id": panel_id, "status": "collected"},
        "genotype sample",
        "molecular.sample",
    )
    return get_sample(store, sample_id)


@transactional
def record_extraction(
    store: Store,
    sample_id: int,
    *,
    dna_concentration: float,
    purity_ratio: float | None = None,
) -> GenotypeSample:
    """Collected -> extracted, with the yield that proves DNA exists."""
    sample = get_sample(store, sample_id)
    values = validation.field_values(
        "dna_concentration:num0..10000 purity_ratio:opt-num0..3",
        dna_concentration=dna_concentration,
        purity_ratio=purity_ratio,
    )
    if float(str(values["dna_concentration"])) <= 0:
        raise ValidationError("dna_concentration must be positive for an extraction")
    store.transition_record(
        "genotype_samples",
        sample,
        "extracted",
        declarations.MOLECULAR_SAMPLE_TRANSITIONS,
        label="genotype sample",
        action="molecular.extracted",
        entity="genotype_sample",
        extra=values,
    )
    return get_sample(store, sample_id)


@transactional
def record_call(
    store: Store,
    sample_id: int,
    *,
    locus: str,
    allele_a: str = "",
    allele_b: str = "",
    call_quality: float = 1.0,
    notes: str = "",
) -> AlleleCall:
    """One locus call on an extracted sample; re-calling replaces it.

    A corrected call overwrites the earlier reading in the same row
    (the audit trail keeps both events), because two rows for one
    locus would make the fingerprint ambiguous.
    """
    sample = get_sample(store, sample_id)
    if sample.status != "extracted":
        raise RuleRefusedError(
            f"sample {sample.code} is {sample.status}; calls need an extracted sample"
        )
    clean_locus = _require_locus(locus)
    first = _require_allele("allele_a", allele_a)
    second = _require_allele("allele_b", allele_b)
    if not first and not second:
        raise ValidationError("a call needs at least one allele; leave the locus uncalled")
    quality = validation.require_number("call_quality", call_quality, minimum=0.0, maximum=1.0)
    clean_notes = validation.optional_text("notes", notes)
    existing = store.fetch_one(
        "SELECT id FROM allele_calls WHERE sample_id = ? AND locus = ?",
        (sample_id, clean_locus),
    )
    if existing is not None:
        store.execute(
            "UPDATE allele_calls SET allele_a = ?, allele_b = ?,"
            " call_quality = ?, notes = ? WHERE id = ?",
            (first, second, quality, clean_notes, int(existing["id"])),
        )
        store.audit(
            "molecular.call_corrected",
            "genotype_sample",
            sample_id,
            f"locus={clean_locus} {first}/{second}",
        )
        call_id = int(existing["id"])
    else:
        called = store.count("allele_calls", "sample_id = ?", (sample_id,))
        panel = get_panel(store, sample.panel_id)
        if called >= panel.locus_count:
            raise RuleRefusedError(
                f"sample {sample.code} already calls all {panel.locus_count}"
                f" loci of panel {panel.code}"
            )
        call_id = store.create_record(
            "allele_calls",
            {
                "sample_id": sample_id,
                "locus": clean_locus,
                "allele_a": first,
                "allele_b": second,
                "call_quality": quality,
                "notes": clean_notes,
            },
            "molecular.call",
            "genotype_sample",
            f"locus={clean_locus} {first}/{second}",
        )
    row = store.fetch_one("SELECT * FROM allele_calls WHERE id = ?", (call_id,))
    if row is None:  # pragma: no cover - just written in this transaction
        raise RuleRefusedError(f"allele call {call_id} vanished")
    return record_from_row(AlleleCall, row)


def call_coverage(store: Store, sample_id: int) -> dict[str, object]:
    """Called loci against panel size, with the genotyping threshold."""
    sample = get_sample(store, sample_id)
    panel = get_panel(store, sample.panel_id)
    called = store.count("allele_calls", "sample_id = ?", (sample_id,))
    percent = round(100.0 * called / panel.locus_count, 1) if panel.locus_count else 0.0
    return {
        "sample_code": sample.code,
        "panel_code": panel.code,
        "loci_called": called,
        "locus_count": panel.locus_count,
        "coverage_percent": percent,
        "minimum_percent": declarations.MOLECULAR_CALL_MINIMUM_PERCENT,
        "meets_minimum": percent >= declarations.MOLECULAR_CALL_MINIMUM_PERCENT,
    }


@transactional
def complete_genotyping(
    store: Store,
    sample_id: int,
    *,
    genotyped_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> GenotypeSample:
    """Extracted -> genotyped, only at or above the call minimum."""
    sample = get_sample(store, sample_id)
    coverage = call_coverage(store, sample_id)
    if not coverage["meets_minimum"]:
        raise RuleRefusedError(
            f"sample {sample.code} calls {coverage['loci_called']} of"
            f" {coverage['locus_count']} loci ({coverage['coverage_percent']}%),"
            f" below the {coverage['minimum_percent']}% fingerprint minimum"
        )
    when = (
        validation.parse_past_date("genotyped_date", genotyped_date, today)
        if genotyped_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("collected_date", sample.collected_date, "genotyped_date", when)
    store.transition_record(
        "genotype_samples",
        sample,
        "genotyped",
        declarations.MOLECULAR_SAMPLE_TRANSITIONS,
        label="genotype sample",
        action="molecular.genotyped",
        entity="genotype_sample",
        extra={"genotyped_date": when.isoformat()},
    )
    return get_sample(store, sample_id)


@transactional
def fail_sample(
    store: Store, sample_id: int, *, reason: str, discard: bool = False
) -> GenotypeSample:
    """Fail or discard a sample with the reason kept on the record."""
    sample = get_sample(store, sample_id)
    target = "discarded" if discard else "failed"
    store.transition_record(
        "genotype_samples",
        sample,
        target,
        declarations.MOLECULAR_SAMPLE_TRANSITIONS,
        label="genotype sample",
        action=f"molecular.{target}",
        entity="genotype_sample",
        detail=validation.require_reason(reason),
        extra={"failure_reason": validation.require_reason(reason)},
    )
    return get_sample(store, sample_id)


def fingerprint(store: Store, sample_id: int) -> dict[str, object]:
    """One sample's allele profile with heterozygosity, locus by locus."""
    sample = get_sample(store, sample_id)
    calls = list_calls(store, sample.id)
    heterozygous = sum(1 for call in calls if call.heterozygous)
    return {
        "sample_code": sample.code,
        "accession_id": sample.accession_id,
        "status": sample.status,
        "loci_called": len(calls),
        "heterozygous_loci": heterozygous,
        "heterozygosity_percent": (round(100.0 * heterozygous / len(calls), 1) if calls else None),
        "mean_call_quality": (
            round(sum(call.call_quality for call in calls) / len(calls), 3) if calls else None
        ),
        "profile": {call.locus: list(call.alleles) for call in calls},
    }


def panel_summary(store: Store, panel_id: int) -> dict[str, object]:
    """One panel with its sample census and fingerprint yield."""
    panel = get_panel(store, panel_id)
    rows = store.query_dicts(
        "SELECT status, COUNT(*) AS samples FROM genotype_samples"
        " WHERE panel_id = ? GROUP BY status ORDER BY status",
        (panel_id,),
    )
    by_status = {str(row["status"]): int(str(row["samples"])) for row in rows}
    total = sum(by_status.values())
    genotyped = by_status.get("genotyped", 0)
    return {
        **panel.as_dict(),
        "samples": total,
        "samples_by_status": by_status,
        "genotyped": genotyped,
        "fingerprint_yield_percent": round(100.0 * genotyped / total, 1) if total else None,
        "accessions_fingerprinted": int(
            str(
                store.query_dicts(
                    "SELECT COUNT(DISTINCT accession_id) AS n FROM genotype_samples"
                    " WHERE panel_id = ? AND status = 'genotyped'",
                    (panel_id,),
                )[0]["n"]
            )
        ),
    }


def accession_fingerprints(store: Store, accession_id: int) -> list[dict[str, object]]:
    """Every genotyped sample for one accession, newest first."""
    get_accession(store, accession_id)
    samples = [
        sample
        for sample in list_samples(store, accession_id=accession_id, limit=10000)
        if sample.fingerprinted
    ]
    return [fingerprint(store, sample.id) for sample in samples]


__all__ = [
    "AlleleCall",
    "GenotypeSample",
    "MarkerPanel",
    "accession_fingerprints",
    "activate_panel",
    "call_coverage",
    "collect_sample",
    "complete_genotyping",
    "create_panel",
    "fail_sample",
    "fingerprint",
    "get_panel",
    "get_panel_by_code",
    "get_sample",
    "get_sample_by_code",
    "list_calls",
    "list_panels",
    "list_samples",
    "panel_summary",
    "record_call",
    "record_extraction",
    "retire_panel",
]
