"""Molecular reports: duplicates, diversity, and fingerprint coverage.

The point of fingerprinting is comparison. These reports put
genotyped samples side by side: identical allele profiles across
different accessions (duplicate suspects a curator must resolve
before distribution), per-locus allele counts and heterozygosity
(how informative a panel actually is on this collection), sample
failure rates by tissue (where the lab loses material), and the
coverage gap between accessions held and accessions fingerprinted.
Nothing here merges or renames anything; identity decisions stay
with curators, with this evidence in front of them.

Interpreting the reports:

- Identical fingerprints over five loci are a prompt to check
  passport data, not proof that two accessions are one.
- Near-duplicates often trace to a single mis-scored locus;
  re-calling that locus is cheaper than re-sampling.
- A panel whose informative loci shrink as accessions accumulate
  is saturating; consider a second panel for the family.
- Expected heterozygosity above observed suggests inbreeding or
  population structure worth a curator's attention.
- Coverage gaps by family show where identity still rests on
  morphology and paperwork alone.
- Failure rates by tissue should steer sampling protocol: if
  seed tissue fails twice as often, grow plants for leaf tissue.
- Stalled samples are usually a queue problem, not a science
  problem; the dashboard names them so they get scheduled.
- Duplicate suspects block distribution decisions, so resolving
  them outranks fingerprinting new accessions.
"""

import datetime
from collections import Counter, defaultdict
from typing import cast

from sementa import molecular, validation
from sementa.store import Store


def _genotyped_profiles(store: Store) -> list[dict[str, object]]:
    samples = molecular.list_samples(store, status="genotyped", limit=10000)
    profiles = []
    for sample in samples:
        calls = molecular.list_calls(store, sample.id)
        profiles.append(
            {
                "sample_id": sample.id,
                "sample_code": sample.code,
                "accession_id": sample.accession_id,
                "panel_id": sample.panel_id,
                "profile": {call.locus: call.alleles for call in calls},
            }
        )
    return profiles


def _comparable_pairs(
    profiles: list[dict[str, object]], floor: int
) -> list[tuple[dict[str, object], dict[str, object], list[str], list[str]]]:
    """Same-panel, different-accession pairs with enough shared loci.

    Returns (left, right, shared loci, differing loci) so duplicate
    and near-duplicate reports share the comparison walk instead of
    restating it; they differ only in which agreement they keep.
    """
    pairs = []
    for index, left in enumerate(profiles):
        for right in profiles[index + 1 :]:
            if left["accession_id"] == right["accession_id"]:
                continue
            if left["panel_id"] != right["panel_id"]:
                continue
            left_profile = cast("dict[str, tuple[str, ...]]", left["profile"])
            right_profile = cast("dict[str, tuple[str, ...]]", right["profile"])
            shared = sorted(set(left_profile) & set(right_profile))
            if len(shared) < floor:
                continue
            differing = [locus for locus in shared if left_profile[locus] != right_profile[locus]]
            pairs.append((left, right, shared, differing))
    return pairs


def duplicate_suspects(store: Store, *, minimum_loci: int = 3) -> list[dict[str, object]]:
    """Accession pairs whose fingerprints agree at every shared locus.

    Agreement over few loci is weak evidence, so pairs sharing fewer
    than ``minimum_loci`` called loci are not reported. Suspects are
    ranked by shared loci, strongest evidence first.
    """
    floor = validation.require_int("minimum_loci", minimum_loci, minimum=1, maximum=10000)
    suspects: list[dict[str, object]] = []
    for left, right, shared, differing in _comparable_pairs(_genotyped_profiles(store), floor):
        if differing:
            continue
        suspects.append(
            {
                "accession_ids": sorted(
                    [int(str(left["accession_id"])), int(str(right["accession_id"]))]
                ),
                "sample_codes": [left["sample_code"], right["sample_code"]],
                "panel_id": left["panel_id"],
                "shared_loci": len(shared),
                "identical_loci": len(shared),
                "reading": "identical fingerprint; resolve identity before distribution",
            }
        )
    suspects.sort(key=lambda row: -int(str(row["shared_loci"])))
    return suspects


def near_duplicates(
    store: Store, *, minimum_loci: int = 5, minimum_agreement: float = 90.0
) -> list[dict[str, object]]:
    """Pairs agreeing at most but not all shared loci (scoring error?)."""
    floor = validation.require_int("minimum_loci", minimum_loci, minimum=1, maximum=10000)
    threshold = validation.require_number(
        "minimum_agreement", minimum_agreement, minimum=0.0, maximum=100.0
    )
    rows: list[dict[str, object]] = []
    for left, right, shared, differing in _comparable_pairs(_genotyped_profiles(store), floor):
        identical = len(shared) - len(differing)
        agreement = round(100.0 * identical / len(shared), 1)
        if agreement < threshold or not differing:
            continue
        rows.append(
            {
                "accession_ids": sorted(
                    [int(str(left["accession_id"])), int(str(right["accession_id"]))]
                ),
                "sample_codes": [left["sample_code"], right["sample_code"]],
                "shared_loci": len(shared),
                "identical_loci": identical,
                "agreement_percent": agreement,
                "differing_loci": differing,
            }
        )
    rows.sort(key=lambda row: -float(str(row["agreement_percent"])))
    return rows


def panel_diversity(store: Store, panel_id: int) -> dict[str, object]:
    """Allele counts and heterozygosity per locus across a panel."""
    panel = molecular.get_panel(store, panel_id)
    samples = [
        sample
        for sample in molecular.list_samples(store, panel_id=panel_id, limit=10000)
        if sample.fingerprinted
    ]
    alleles_by_locus: dict[str, Counter[str]] = defaultdict(Counter)
    heterozygous_by_locus: Counter[str] = Counter()
    called_by_locus: Counter[str] = Counter()
    for sample in samples:
        for call in molecular.list_calls(store, sample.id):
            called_by_locus[call.locus] += 1
            if call.heterozygous:
                heterozygous_by_locus[call.locus] += 1
            for allele in (call.allele_a, call.allele_b):
                if allele:
                    alleles_by_locus[call.locus][allele] += 1
    loci = []
    for locus in sorted(called_by_locus):
        counts = alleles_by_locus[locus]
        total = sum(counts.values())
        frequencies = [count / total for count in counts.values()] if total else []
        expected = round(1.0 - sum(frequency**2 for frequency in frequencies), 3)
        loci.append(
            {
                "locus": locus,
                "samples_called": called_by_locus[locus],
                "alleles": dict(sorted(counts.items())),
                "allele_count": len(counts),
                "observed_heterozygosity": round(
                    heterozygous_by_locus[locus] / called_by_locus[locus], 3
                ),
                "expected_heterozygosity": expected,
                "monomorphic": len(counts) <= 1,
            }
        )
    informative = [row for row in loci if not row["monomorphic"]]
    return {
        "panel_code": panel.code,
        "genotyped_samples": len(samples),
        "loci_observed": len(loci),
        "informative_loci": len(informative),
        "mean_alleles_per_locus": (
            round(sum(int(str(row["allele_count"])) for row in loci) / len(loci), 2)
            if loci
            else None
        ),
        "loci": loci,
    }


def coverage_gap(store: Store) -> dict[str, object]:
    """Active accessions with and without a fingerprint, by family."""
    rows = store.query_dicts(
        "SELECT t.family AS family, COUNT(DISTINCT a.id) AS accessions,"
        " COUNT(DISTINCT CASE WHEN s.status = 'genotyped' THEN a.id END)"
        "   AS fingerprinted"
        " FROM accessions AS a JOIN taxa AS t ON t.id = a.taxon_id"
        " LEFT JOIN genotype_samples AS s ON s.accession_id = a.id"
        " WHERE a.status = 'active'"
        " GROUP BY t.family ORDER BY accessions DESC, t.family"
    )
    families = []
    for row in rows:
        accessions = int(str(row["accessions"]))
        fingerprinted = int(str(row["fingerprinted"]))
        families.append(
            {
                "family": row["family"],
                "accessions": accessions,
                "fingerprinted": fingerprinted,
                "gap": accessions - fingerprinted,
                "coverage_percent": (
                    round(100.0 * fingerprinted / accessions, 1) if accessions else None
                ),
            }
        )
    total = sum(int(str(row["accessions"])) for row in families)
    done = sum(int(str(row["fingerprinted"])) for row in families)
    return {
        "active_accessions": total,
        "fingerprinted": done,
        "gap": total - done,
        "coverage_percent": round(100.0 * done / total, 1) if total else None,
        "families": families,
    }


def failure_rates(store: Store) -> list[dict[str, object]]:
    """Where samples die: failure and discard share by tissue."""
    rows = store.query_dicts(
        "SELECT tissue, COUNT(*) AS samples,"
        " SUM(status = 'failed') AS failed,"
        " SUM(status = 'discarded') AS discarded,"
        " SUM(status = 'genotyped') AS genotyped"
        " FROM genotype_samples GROUP BY tissue ORDER BY samples DESC, tissue"
    )
    result = []
    for row in rows:
        samples = int(str(row["samples"]))
        lost = int(str(row["failed"] or 0)) + int(str(row["discarded"] or 0))
        result.append(
            {
                "tissue": row["tissue"],
                "samples": samples,
                "failed": int(str(row["failed"] or 0)),
                "discarded": int(str(row["discarded"] or 0)),
                "genotyped": int(str(row["genotyped"] or 0)),
                "loss_percent": round(100.0 * lost / samples, 1) if samples else None,
            }
        )
    return result


def stalled_samples(
    store: Store, *, stalled_days: int = 90, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Collected or extracted samples ageing without a genotype."""
    window = validation.require_int("stalled_days", stalled_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT s.code AS sample_code, a.number AS accession_number,"
        " p.code AS panel_code, s.status AS status,"
        " s.collected_date AS collected_date,"
        " CAST(julianday(?) - julianday(s.collected_date) AS INTEGER)"
        "   AS days_waiting"
        " FROM genotype_samples AS s"
        " JOIN accessions AS a ON a.id = s.accession_id"
        " JOIN marker_panels AS p ON p.id = s.panel_id"
        " WHERE s.status IN ('collected','extracted')"
        " ORDER BY days_waiting DESC, s.code",
        (as_of.isoformat(),),
    )
    return [row for row in rows if int(str(row["days_waiting"])) > window]


def molecular_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Fingerprinting health: coverage, suspects, stalls, losses."""
    as_of = validation.resolve_today(today)
    suspects = duplicate_suspects(store)
    stalled = stalled_samples(store, today=as_of)
    gap = coverage_gap(store)
    return validation.checked_dashboard(
        (len(suspects), "{n} duplicate-suspect accession pair(s) unresolved"),
        (len(stalled), "{n} sample(s) stalled before genotyping"),
        (
            store.count("marker_panels", "status = 'draft'"),
            "{n} draft panel(s) not yet active",
        ),
        as_of=as_of.isoformat(),
        panels=store.count("marker_panels"),
        panels_by_status=store.grouped_counts("marker_panels", "status"),
        samples=store.count("genotype_samples"),
        samples_by_status=store.grouped_counts("genotype_samples", "status"),
        allele_calls=store.count("allele_calls"),
        coverage=gap,
        duplicate_suspects=suspects,
        stalled_samples=stalled,
    )
