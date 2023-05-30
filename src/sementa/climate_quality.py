"""Climate evidence quality: how much to trust a tolerance claim.

An index from one run of two replicates, scored years ago under
a protocol since retired, is not the same evidence as three
repeatable runs last season -- but rankings print both in the
same column. Quality scoring makes the difference explicit:
replication, repeatability, recency, and control pairing each
contribute, and the grade travels with the claim wherever the
claim is quoted.
"""

import datetime
import statistics

from sementa import climate, climate_reports, declarations, validation
from sementa.accessions import get_accession
from sementa.store import Store


def _recency_points(latest: datetime.date | None, as_of: datetime.date) -> tuple[float, str]:
    if latest is None:
        return 0.0, "never scored"
    age_days = (as_of - latest).days
    if age_days <= 365:
        return 25.0, f"scored within the last year ({age_days} days ago)"
    if age_days <= 3 * 365:
        return 15.0, f"scored {age_days} days ago; ageing evidence"
    if age_days <= 5 * 365:
        return 8.0, f"scored {age_days} days ago; stale evidence"
    return 3.0, f"scored {age_days} days ago; historical evidence only"


def evidence_quality(
    store: Store,
    accession_id: int,
    stress_type: str,
    *,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Grade the evidence behind one accession/stress tolerance claim."""
    accession = get_accession(store, accession_id)
    stress = validation.require_choice("stress_type", stress_type, declarations.STRESS_TYPES)
    as_of = validation.resolve_today(today)
    runs = [
        run
        for run in climate.list_runs(store, accession_id=accession_id, limit=10000)
        if run.status == "scored"
        and climate.get_protocol(store, run.protocol_id).stress_type == stress
    ]
    if not runs:
        return {
            "accession_id": accession_id,
            "accession_number": accession.number,
            "stress_type": stress,
            "grade": "no_evidence",
            "score": 0.0,
            "reasons": ["no scored run for this stress"],
        }
    reasons: list[str] = []
    replication = min(30.0, 10.0 * len(runs))
    reasons.append(f"{len(runs)} scored run(s) contribute replication points")
    total_replicates = sum(run.replicate_count for run in runs)
    replicate_points = min(20.0, 2.5 * total_replicates)
    reasons.append(f"{total_replicates} replicates in total across those runs")
    indices = [float(run.tolerance_index or 0.0) for run in runs]
    if len(indices) >= 2:
        mean_index = statistics.fmean(indices)
        variation = 100.0 * statistics.stdev(indices) / mean_index if mean_index else 100.0
        repeatability = max(0.0, 25.0 - variation)
        reasons.append(
            f"repeat indices vary by {variation:.1f}% of their mean"
            f" (ceiling {declarations.SCREENING_REPEATABILITY_CV_CEILING:g}%)"
        )
    else:
        variation = None
        repeatability = 8.0
        reasons.append("single run; repeatability untested, partial credit only")
    latest = max(run.finished_date for run in runs if run.finished_date)
    recency, recency_reason = _recency_points(latest, as_of)
    reasons.append(recency_reason)
    score = round(replication + replicate_points + repeatability + recency, 1)
    grade = (
        "strong"
        if score >= 80.0
        else "adequate"
        if score >= 60.0
        else "thin"
        if score >= 40.0
        else "weak"
    )
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "stress_type": stress,
        "grade": grade,
        "score": score,
        "scored_runs": len(runs),
        "total_replicates": total_replicates,
        "mean_tolerance_index": round(statistics.fmean(indices), 2),
        "variation_percent": round(variation, 1) if variation is not None else None,
        "latest_scored_date": latest.isoformat(),
        "reasons": reasons,
    }


def weak_evidence_claims(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Tolerance claims resting on thin or weak evidence, weakest first.

    These are the numbers most likely to be quoted beyond their
    strength: a tolerant band earned once, long ago, on few
    replicates. Listing them is the rescreening queue for claim
    hygiene, distinct from the coverage queue for missing claims.
    """
    claims: list[dict[str, object]] = []
    ranking_rows: list[dict[str, object]] = []
    for stress in declarations.STRESS_TYPES:
        ranking_rows.extend(climate_reports.tolerance_ranking(store, stress, limit=10000))
    for row in ranking_rows:
        quality = evidence_quality(
            store, int(str(row["accession_id"])), str(row["stress_type"]), today=today
        )
        if quality["grade"] in {"thin", "weak"}:
            claims.append(
                {
                    "accession_number": row["accession_number"],
                    "stress_type": row["stress_type"],
                    "mean_tolerance_index": row["mean_tolerance_index"],
                    "evidence_grade": quality["grade"],
                    "evidence_score": quality["score"],
                    "latest_scored_date": quality["latest_scored_date"],
                }
            )
    claims.sort(key=lambda claim: float(str(claim["evidence_score"])))
    return claims
