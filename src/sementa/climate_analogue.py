"""Climate analogues: borrowing tolerance evidence from similar origins.

Screening every accession for every stress would take decades of
bench space. Accessions collected from climatically similar sites
share much of the selection history that screening measures, so a
tolerance index earned by one is weak evidence about its analogue
-- weak, labelled, and still better than the blank it replaces
when a deployment decision cannot wait for a run. Distances are
standardised per metric over the profiled collection, so rainfall
millimetres do not drown temperature degrees.
"""

import math
import statistics
from typing import cast

from sementa import climate_analysis, declarations, validation
from sementa.accessions import get_accession
from sementa.site_environment import METRICS, SiteProfile, list_profiles
from sementa.store import Store


def _profiled_accessions(store: Store) -> list[SiteProfile]:
    return [profile for profile in list_profiles(store, limit=10000) if profile.accession_id]


def _metric_scales(profiles: list[SiteProfile]) -> dict[str, float]:
    """Per-metric standard deviation across profiled accessions."""
    scales: dict[str, float] = {}
    for metric in METRICS:
        values = [
            float(getattr(profile, metric))
            for profile in profiles
            if getattr(profile, metric) is not None
        ]
        if len(values) >= 2:
            spread = statistics.pstdev(values)
            scales[metric] = spread if spread > 0 else 1.0
    return scales


def profile_distance(
    left: SiteProfile, right: SiteProfile, scales: dict[str, float]
) -> tuple[float, list[str]] | None:
    """Standardised distance over metrics both profiles carry.

    Metrics missing on either side are skipped rather than
    imputed -- an invented rainfall figure would manufacture
    similarity -- and the shared metric list travels with the
    distance so a match on two metrics never reads as a match
    on eight.
    """
    shared = [
        metric
        for metric in METRICS
        if metric in scales
        and getattr(left, metric) is not None
        and getattr(right, metric) is not None
    ]
    if len(shared) < 2:
        return None
    squared = sum(
        ((float(getattr(left, metric)) - float(getattr(right, metric))) / scales[metric]) ** 2
        for metric in shared
    )
    return math.sqrt(squared / len(shared)), shared


def climate_analogues(store: Store, accession_id: int, *, limit: int = 20) -> dict[str, object]:
    """Nearest origin-climate neighbours of one accession."""
    accession = get_accession(store, accession_id)
    profiles = _profiled_accessions(store)
    mine = next((profile for profile in profiles if profile.accession_id == accession_id), None)
    if mine is None:
        return {
            "accession_id": accession_id,
            "accession_number": accession.number,
            "profiled": False,
            "reason": "no site profile; analogues need an origin climate",
            "analogues": [],
        }
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    scales = _metric_scales(profiles)
    neighbours: list[dict[str, object]] = []
    for profile in profiles:
        if profile.accession_id == accession_id:
            continue
        measured = profile_distance(mine, profile, scales)
        if measured is None:
            continue
        distance, shared = measured
        neighbour = get_accession(store, int(profile.accession_id or 0))
        neighbours.append(
            {
                "accession_id": profile.accession_id,
                "accession_number": neighbour.number,
                "distance": round(distance, 3),
                "shared_metrics": shared,
                "similarity": (
                    "close" if distance < 0.5 else "moderate" if distance < 1.0 else "distant"
                ),
                "same_soil_type": profile.soil_type == mine.soil_type,
                "same_land_use": profile.land_use == mine.land_use,
            }
        )
    neighbours.sort(key=lambda row: (float(str(row["distance"])), str(row["accession_number"])))
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "profiled": True,
        "metrics_available": sorted(scales),
        "analogues": neighbours[:window],
    }


def inferred_tolerance(store: Store, accession_id: int, stress_type: str) -> dict[str, object]:
    """Tolerance borrowed from screened analogues, distance-weighted.

    Each analogue with scored evidence for the stress contributes
    its mean index weighted by closeness, so a near neighbour
    counts for more than a distant one. The result is explicitly
    an inference: the analogue count, the nearest distance, and
    the spread of contributed indices all ride along, and direct
    evidence on the accession itself always outranks it.
    """
    accession = get_accession(store, accession_id)
    stress = validation.require_choice("stress_type", stress_type, declarations.STRESS_TYPES)
    own = climate_analysis.accession_climate_profile(store, accession_id)
    own_rows = cast("list[dict[str, object]]", own["per_stress"])
    own_row = next(row for row in own_rows if row["stress_type"] == stress)
    if own_row["screened"]:
        return {
            "accession_id": accession_id,
            "accession_number": accession.number,
            "stress_type": stress,
            "basis": "direct_evidence",
            "mean_tolerance_index": own_row["mean_tolerance_index"],
            "band": own_row["band"],
        }
    analogues = cast(
        "list[dict[str, object]]",
        climate_analogues(store, accession_id, limit=10000)["analogues"],
    )
    contributions: list[tuple[float, float, str]] = []
    for analogue in analogues:
        profile = climate_analysis.accession_climate_profile(
            store, int(str(analogue["accession_id"]))
        )
        profile_rows = cast("list[dict[str, object]]", profile["per_stress"])
        row = next(item for item in profile_rows if item["stress_type"] == stress)
        if row["screened"]:
            weight = 1.0 / (0.25 + float(str(analogue["distance"])))
            contributions.append(
                (weight, float(str(row["mean_tolerance_index"])), str(analogue["accession_number"]))
            )
    if not contributions:
        return {
            "accession_id": accession_id,
            "accession_number": accession.number,
            "stress_type": stress,
            "basis": "no_evidence",
            "reason": "neither this accession nor any analogue is screened for the stress",
        }
    total_weight = sum(weight for weight, _index, _number in contributions)
    inferred = sum(weight * index for weight, index, _number in contributions) / total_weight
    indices = [index for _weight, index, _number in contributions]
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "stress_type": stress,
        "basis": "analogue_inference",
        "inferred_tolerance_index": round(inferred, 2),
        "inferred_band": climate_analysis.tolerance_band(inferred),
        "analogues_contributing": len(contributions),
        "contributing_accessions": [number for _w, _i, number in contributions],
        "index_spread": round(max(indices) - min(indices), 2),
        "caution": "inferred from origin similarity; screen before relying on it",
    }
