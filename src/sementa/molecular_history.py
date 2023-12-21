"""Molecular history: fingerprinting cadence and sample timelines.

Identity evidence accumulates over years, and its history matters:
when an accession was first fingerprinted, whether re-genotyping
confirmed the first profile, and whether the lab's throughput is
keeping pace with the collection. These reports read the sample
ledger as a timeline rather than a census.

Why history is kept:

- A first fingerprint dates the moment identity became testable
  rather than assumed from labels.
- Confirmation history shows whether repeat sampling reproduced
  the profile or exposed a labelling problem.
- Annual cadence reveals whether fingerprinting keeps pace with
  new accessions or falls behind each collecting season.
- Panel timelines expose panels that were defined, used once,
  and quietly abandoned.
- Tissue history turns individual failures into protocol lessons
  the next sampling round can use.
- Timelines support partner questions about when evidence was
  gathered, not only what it says.
"""

import datetime
from collections import Counter
from typing import cast

from sementa import molecular, validation
from sementa.accessions import get_accession
from sementa.store import Store


def accession_timeline(store: Store, accession_id: int) -> list[dict[str, object]]:
    """Every sample taken from one accession, oldest first."""
    accession = get_accession(store, accession_id)
    samples = molecular.list_samples(store, accession_id=accession_id, limit=10000)
    events: list[dict[str, object]] = []
    for sample in sorted(samples, key=lambda row: (row.collected_date, row.code)):
        panel = molecular.get_panel(store, sample.panel_id)
        events.append(
            {
                "accession_number": accession.number,
                "sample_code": sample.code,
                "panel_code": panel.code,
                "tissue": sample.tissue,
                "collected_date": sample.collected_date.isoformat(),
                "status": sample.status,
                "genotyped_date": (
                    sample.genotyped_date.isoformat() if sample.genotyped_date else None
                ),
                "failure_reason": sample.failure_reason,
            }
        )
    return events


def panel_timeline(store: Store, panel_id: int) -> dict[str, object]:
    """One panel's working life: first sample to latest fingerprint."""
    panel = molecular.get_panel(store, panel_id)
    samples = molecular.list_samples(store, panel_id=panel_id, limit=10000)
    if not samples:
        return {
            "panel_code": panel.code,
            "status": panel.status,
            "samples": 0,
            "reading": "defined but never used",
        }
    collected = [sample.collected_date for sample in samples]
    genotyped = [sample.genotyped_date for sample in samples if sample.genotyped_date]
    return {
        "panel_code": panel.code,
        "status": panel.status,
        "samples": len(samples),
        "first_collected": min(collected).isoformat(),
        "latest_collected": max(collected).isoformat(),
        "first_genotyped": min(genotyped).isoformat() if genotyped else None,
        "latest_genotyped": max(genotyped).isoformat() if genotyped else None,
        "active_span_days": (max(collected) - min(collected)).days,
        "reading": (
            "panel is producing fingerprints" if genotyped else "samples taken but none completed"
        ),
    }


def annual_report(store: Store, year: int) -> dict[str, object]:
    """One year of fingerprinting work as the lab reports it."""
    checked = validation.require_int("year", year, minimum=1900, maximum=2200)
    rows = store.query_dicts(
        "SELECT status, COUNT(*) AS samples FROM genotype_samples"
        " WHERE substr(collected_date, 1, 4) = ? GROUP BY status ORDER BY status",
        (str(checked),),
    )
    by_status = {str(row["status"]): int(str(row["samples"])) for row in rows}
    completed = store.count(
        "genotype_samples",
        "status = 'genotyped' AND substr(genotyped_date, 1, 4) = ?",
        (str(checked),),
    )
    accessions = store.query_dicts(
        "SELECT COUNT(DISTINCT accession_id) AS n FROM genotype_samples"
        " WHERE status = 'genotyped' AND substr(genotyped_date, 1, 4) = ?",
        (str(checked),),
    )[0]["n"]
    return {
        "year": checked,
        "samples_collected": sum(by_status.values()),
        "samples_by_status": by_status,
        "fingerprints_completed": completed,
        "accessions_fingerprinted": int(str(accessions)),
        "reading": (
            f"{completed} fingerprint(s) completed across {accessions} accession(s)"
            if completed
            else "no fingerprints completed this year"
        ),
    }


def cadence(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Fingerprinting throughput by year, with the current pace."""
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT substr(genotyped_date, 1, 4) AS year, COUNT(*) AS fingerprints"
        " FROM genotype_samples WHERE status = 'genotyped'"
        " GROUP BY year ORDER BY year"
    )
    years = [
        {"year": int(str(row["year"])), "fingerprints": int(str(row["fingerprints"]))}
        for row in rows
    ]
    recent = [row for row in years if int(str(row["year"])) >= as_of.year - 2]
    return {
        "as_of": as_of.isoformat(),
        "years": years,
        "total_fingerprints": sum(int(str(row["fingerprints"])) for row in years),
        "recent_three_years": sum(int(str(row["fingerprints"])) for row in recent),
        "reading": (
            "fingerprinting is current"
            if recent and int(str(recent[-1]["fingerprints"])) > 0
            else "no recent fingerprints; identity evidence is ageing"
        ),
    }


def confirmation_history(store: Store, accession_id: int) -> dict[str, object]:
    """Whether repeat fingerprints of one accession agree with each other."""
    get_accession(store, accession_id)
    fingerprints = molecular.accession_fingerprints(store, accession_id)
    if len(fingerprints) < 2:
        return {
            "accession_id": accession_id,
            "fingerprints": len(fingerprints),
            "reading": "single fingerprint; nothing to confirm against",
        }
    profiles = [cast("dict[str, list[str]]", row["profile"]) for row in fingerprints]
    agreements = []
    for index, left in enumerate(profiles):
        for right in profiles[index + 1 :]:
            shared = sorted(set(left) & set(right))
            identical = sum(1 for locus in shared if left[locus] == right[locus])
            agreements.append(
                {
                    "shared_loci": len(shared),
                    "identical_loci": identical,
                    "agreement_percent": (
                        round(100.0 * identical / len(shared), 1) if shared else None
                    ),
                }
            )
    weakest = min(
        (float(str(row["agreement_percent"])) for row in agreements if row["shared_loci"]),
        default=None,
    )
    return {
        "accession_id": accession_id,
        "fingerprints": len(fingerprints),
        "comparisons": agreements,
        "weakest_agreement_percent": weakest,
        "reading": (
            "repeat fingerprints agree; identity is confirmed"
            if weakest is not None and weakest >= 95.0
            else "repeat fingerprints disagree; investigate before distribution"
        ),
    }


def tissue_history(store: Store) -> list[dict[str, object]]:
    """Sample outcomes by tissue over the whole ledger, oldest lesson first."""
    samples = molecular.list_samples(store, limit=10000)
    by_tissue: dict[str, Counter[str]] = {}
    for sample in samples:
        by_tissue.setdefault(sample.tissue, Counter())[sample.status] += 1
    rows = []
    for tissue in sorted(by_tissue):
        counts = by_tissue[tissue]
        total = sum(counts.values())
        rows.append(
            {
                "tissue": tissue,
                "samples": total,
                "genotyped": counts.get("genotyped", 0),
                "success_percent": round(100.0 * counts.get("genotyped", 0) / total, 1),
            }
        )
    rows.sort(key=lambda row: -float(str(row["success_percent"])))
    return rows
