"""Climate screening analysis: dose response and accession profiles.

Rankings say who bore one imposed intensity best; these analyses
ask the harder questions a breeding programme actually spends
bench space on. How fast does tolerance fall as the stress
intensifies, and at what intensity does an accession cross from
moderate to sensitive? Across stresses, where is an accession
broadly tolerant and where is its Achilles heel? And which
protocols discriminate between accessions at all, rather than
returning parity for everything sown under them?
"""

import math
import statistics
from collections import defaultdict
from typing import cast

from sementa import climate, declarations, validation
from sementa.accessions import get_accession
from sementa.store import Store


def _scored_points(
    store: Store, accession_id: int, stress_type: str
) -> list[tuple[float, float, str]]:
    """(applied intensity, tolerance index, unit) per scored run."""
    rows = store.query_dicts(
        "SELECT run.applied_intensity AS intensity,"
        " run.tolerance_index AS tolerance_index,"
        " protocol.intensity_unit AS unit"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " WHERE run.status = 'scored' AND run.accession_id = ?"
        " AND protocol.stress_type = ?"
        " ORDER BY run.applied_intensity, run.finished_date",
        (accession_id, stress_type),
    )
    return [
        (
            float(str(row["intensity"])),
            float(str(row["tolerance_index"])),
            str(row["unit"]),
        )
        for row in rows
    ]


def dose_response(store: Store, accession_id: int, stress_type: str) -> dict[str, object]:
    """Tolerance against applied intensity, by least-squares line.

    One scored run is a point; several runs at different
    intensities are a slope. The slope is tolerance points lost
    per unit of stress, and inverting the fitted line at the
    sensitive boundary (index 90) estimates the intensity this
    accession can bear before it reads sensitive -- the figure a
    target-environment decision needs, stated with the intensity
    range it was fitted over so extrapolation is visible.
    """
    accession = get_accession(store, accession_id)
    stress = validation.require_choice("stress_type", stress_type, declarations.STRESS_TYPES)
    points = _scored_points(store, accession_id, stress)
    base: dict[str, object] = {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "stress_type": stress,
        "scored_runs": len(points),
    }
    if len(points) < 2:
        return {**base, "fitted": False, "reason": "needs scored runs at two intensities"}
    intensities = [point[0] for point in points]
    if len(set(intensities)) < 2:
        return {**base, "fitted": False, "reason": "all runs at one intensity; no slope"}
    indices = [point[1] for point in points]
    mean_x = statistics.fmean(intensities)
    mean_y = statistics.fmean(indices)
    denominator = sum((value - mean_x) ** 2 for value in intensities)
    slope = (
        sum(
            (intensity - mean_x) * (index - mean_y)
            for intensity, index in zip(intensities, indices, strict=True)
        )
        / denominator
    )
    intercept = mean_y - slope * mean_x
    residuals = [
        index - (intercept + slope * intensity)
        for intensity, index in zip(intensities, indices, strict=True)
    ]
    residual_sd = (
        math.sqrt(sum(residual**2 for residual in residuals) / (len(points) - 2))
        if len(points) > 2
        else 0.0
    )
    sensitive = declarations.SCREENING_SENSITIVE_INDEX
    crossing = (sensitive - intercept) / slope if slope < 0 else None
    return {
        **base,
        "fitted": True,
        "intensity_unit": points[0][2],
        "intensity_range": [min(intensities), max(intensities)],
        "slope_per_unit": round(slope, 4),
        "intercept_index": round(intercept, 2),
        "residual_sd": round(residual_sd, 2),
        "predicted_index_at_mean_intensity": round(mean_y, 2),
        "sensitive_crossing_intensity": round(crossing, 2) if crossing else None,
        "crossing_within_fitted_range": bool(
            crossing is not None and min(intensities) <= crossing <= max(intensities)
        ),
        "interpretation": (
            "tolerance does not fall with intensity over the fitted range"
            if slope >= 0
            else "crossing inside the fitted range; estimate is interpolated"
            if crossing is not None and crossing <= max(intensities)
            else "crossing beyond the fitted range; treat as extrapolation"
        ),
    }


def accession_climate_profile(store: Store, accession_id: int) -> dict[str, object]:
    """One accession across every stress: breadth and weak point.

    A donor parent for a drought-prone target needs drought
    tolerance; a donor for a changing climate needs breadth. The
    profile states per-stress mean index and band, counts how
    many stresses read tolerant, and names the weakest screened
    stress so a single sensitive result is not averaged away.
    """
    accession = get_accession(store, accession_id)
    rows = store.query_dicts(
        "SELECT protocol.stress_type AS stress_type,"
        " run.tolerance_index AS tolerance_index,"
        " run.finished_date AS finished_date"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " WHERE run.status = 'scored' AND run.accession_id = ?"
        " ORDER BY protocol.stress_type, run.finished_date",
        (accession_id,),
    )
    grouped: dict[str, list[float]] = defaultdict(list)
    latest: dict[str, str] = {}
    for row in rows:
        grouped[str(row["stress_type"])].append(float(str(row["tolerance_index"])))
        latest[str(row["stress_type"])] = str(row["finished_date"])
    per_stress: list[dict[str, object]] = []
    for stress in declarations.STRESS_TYPES:
        indices = grouped.get(stress, [])
        if not indices:
            per_stress.append({"stress_type": stress, "screened": False})
            continue
        mean_index = statistics.fmean(indices)
        per_stress.append(
            {
                "stress_type": stress,
                "screened": True,
                "scored_runs": len(indices),
                "mean_tolerance_index": round(mean_index, 2),
                "best_tolerance_index": round(max(indices), 2),
                "band": tolerance_band(mean_index),
                "last_scored_date": latest[stress],
            }
        )
    screened = [row for row in per_stress if row["screened"]]
    tolerant = [row for row in screened if row["band"] == "tolerant"]
    sensitive = [row for row in screened if row["band"] == "sensitive"]
    weakest = (
        min(screened, key=lambda row: float(str(row["mean_tolerance_index"]))) if screened else None
    )
    if not screened:
        classification = "unscreened"
    elif len(tolerant) == len(screened) and len(screened) >= 3:
        classification = "broadly_tolerant"
    elif sensitive and tolerant:
        classification = "stress_specific"
    elif sensitive:
        classification = "sensitive_where_screened"
    else:
        classification = "moderate"
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "stresses_screened": len(screened),
        "stresses_tolerant": len(tolerant),
        "stresses_sensitive": len(sensitive),
        "weakest_stress": weakest["stress_type"] if weakest else None,
        "classification": classification,
        "per_stress": per_stress,
    }


def tolerance_band(mean_index: float) -> str:
    if mean_index >= declarations.SCREENING_TOLERANT_INDEX:
        return "tolerant"
    if mean_index >= declarations.SCREENING_SENSITIVE_INDEX:
        return "moderate"
    return "sensitive"


def protocol_discrimination(store: Store) -> list[dict[str, object]]:
    """Which protocols actually separate accessions from each other?

    A protocol under which every accession scores near parity is
    either too gentle to discriminate or too harsh for anything to
    differ; either way its bench space earns little. Spread of
    tolerance indices across distinct accessions, with the share
    landing in each band, ranks protocols by information yield.
    """
    rows = store.query_dicts(
        "SELECT protocol.id AS protocol_id, protocol.code AS protocol_code,"
        " protocol.stress_type AS stress_type, protocol.status AS status,"
        " run.accession_id AS accession_id,"
        " run.tolerance_index AS tolerance_index"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " WHERE run.status = 'scored'"
        " ORDER BY protocol.code, run.finished_date"
    )
    grouped: dict[int, dict[str, object]] = {}
    indices: dict[int, list[float]] = defaultdict(list)
    accessions: dict[int, set[int]] = defaultdict(set)
    for row in rows:
        protocol_id = int(str(row["protocol_id"]))
        grouped[protocol_id] = {
            "protocol_id": protocol_id,
            "protocol_code": row["protocol_code"],
            "stress_type": row["stress_type"],
            "status": row["status"],
        }
        indices[protocol_id].append(float(str(row["tolerance_index"])))
        accessions[protocol_id].add(int(str(row["accession_id"])))
    report: list[dict[str, object]] = []
    for protocol_id, identity in grouped.items():
        values = indices[protocol_id]
        spread = statistics.pstdev(values) if len(values) > 1 else 0.0
        bands = [tolerance_band(value) for value in values]
        report.append(
            {
                **identity,
                "scored_runs": len(values),
                "accessions_screened": len(accessions[protocol_id]),
                "mean_tolerance_index": round(statistics.fmean(values), 2),
                "index_spread_sd": round(spread, 2),
                "index_range": [round(min(values), 2), round(max(values), 2)],
                "share_tolerant_percent": validation.percent(bands.count("tolerant"), len(values)),
                "share_sensitive_percent": validation.percent(
                    bands.count("sensitive"), len(values)
                ),
                "discrimination": (
                    "strong" if spread >= 15.0 else "moderate" if spread >= 7.5 else "weak"
                ),
            }
        )
    report.sort(key=lambda row: -float(str(row["index_spread_sd"])))
    return report


def trait_contributions(store: Store, run_id: int) -> dict[str, object]:
    """Which traits drove one run's tolerance index, and by how much.

    The index averages per-score contributions; a run carried by
    survival while biomass collapsed tells a different story from
    one where every trait held up. Per-trait mean contribution,
    signed the same way as the index, keeps that visible.
    """
    run = climate.get_run(store, run_id)
    protocol = climate.get_protocol(store, run.protocol_id)
    scores = climate.list_scores(store, run_id)
    direction = 1.0 if protocol.scale_direction == "higher_is_better" else -1.0
    grouped: dict[str, list[float]] = defaultdict(list)
    for score in scores:
        if score.control_value is None:
            continue
        contribution = (
            100.0
            + direction * 100.0 * (score.score_value - score.control_value) / protocol.scale_range
        )
        grouped[score.trait].append(contribution)
    traits = [
        {
            "trait": trait,
            "paired_scores": len(values),
            "mean_contribution": round(statistics.fmean(values), 2),
            "band": tolerance_band(statistics.fmean(values)),
        }
        for trait, values in sorted(grouped.items())
    ]
    strongest = max(traits, key=lambda row: float(str(row["mean_contribution"])), default=None)
    weakest = min(traits, key=lambda row: float(str(row["mean_contribution"])), default=None)
    return {
        "run_id": run_id,
        "run_code": run.code,
        "tolerance_index": run.tolerance_index,
        "traits": traits,
        "strongest_trait": strongest["trait"] if strongest else None,
        "weakest_trait": weakest["trait"] if weakest else None,
        "trait_spread": (
            round(
                float(str(strongest["mean_contribution"]))
                - float(str(weakest["mean_contribution"])),
                2,
            )
            if strongest and weakest
            else None
        ),
    }


def screening_priorities(store: Store, *, limit: int = 50) -> list[dict[str, object]]:
    """Where the next screening bench space earns the most knowledge.

    Three queues compete for the same benches: accessions never
    screened for a stress their origin argues for, accessions
    whose repeat screenings disagree, and stresses with thin
    collection-wide coverage. This ranking merges the first two
    into one scored list -- a coverage gap on a stress the whole
    collection barely knows outranks one on a well-mapped stress,
    and an unrepeatable result outranks a merely missing one at
    the same coverage, because acting on a wrong number is worse
    than knowing there is no number.
    """
    from sementa import climate_reports

    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    by_stress = cast(
        "list[dict[str, object]]", climate_reports.screening_coverage(store)["by_stress"]
    )
    coverage = {str(row["stress_type"]): row["coverage_percent"] for row in by_stress}
    priorities: list[dict[str, object]] = []
    for gap in climate_reports.coverage_gaps(store, limit=10000):
        stress = str(gap["stress_type"])
        covered = coverage.get(stress)
        scarcity = 100.0 - float(str(covered)) if covered is not None else 100.0
        priorities.append(
            {
                "accession_id": gap["accession_id"],
                "accession_number": gap["accession_number"],
                "stress_type": stress,
                "kind": "coverage_gap",
                "priority_score": round(50.0 + scarcity / 2.0, 2),
                "reason": (
                    f"origin profile argues for {stress} screening;"
                    f" collection coverage is {covered}%"
                ),
            }
        )
    for row in climate_reports.repeatability(store):
        if row["repeatable"]:
            continue
        variation = float(str(row["coefficient_of_variation_percent"]))
        priorities.append(
            {
                "accession_id": row["accession_id"],
                "accession_number": row["accession_number"],
                "stress_type": row["stress_type"],
                "kind": "unrepeatable_result",
                "priority_score": round(60.0 + min(variation, 40.0), 2),
                "reason": (
                    f"repeat indices vary by {variation}% of their mean;"
                    " a further run decides which number to trust"
                ),
            }
        )
    priorities.sort(
        key=lambda row: (
            -float(str(row["priority_score"])),
            str(row["accession_number"]),
            str(row["stress_type"]),
        )
    )
    return priorities[:window]


def stress_breadth_leaderboard(
    store: Store, *, minimum_stresses: int = 2, limit: int = 50
) -> list[dict[str, object]]:
    """Accessions tolerant across the most stresses, for donor choice.

    Single-stress rankings flatter specialists. A donor parent
    meant to carry a population through a changing climate is
    chosen on breadth first -- stresses reading tolerant -- then
    on mean index across everything screened, with the weakest
    stress named so breadth never hides a sensitive flank.
    """
    floor = validation.require_int(
        "minimum_stresses", minimum_stresses, minimum=1, maximum=len(declarations.STRESS_TYPES)
    )
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    accession_ids = [
        int(str(row["accession_id"]))
        for row in store.query_dicts(
            "SELECT DISTINCT run.accession_id AS accession_id"
            " FROM screening_runs AS run WHERE run.status = 'scored'"
        )
    ]
    board: list[dict[str, object]] = []
    for accession_id in accession_ids:
        profile = accession_climate_profile(store, accession_id)
        if int(str(profile["stresses_screened"])) < floor:
            continue
        per_stress = cast("list[dict[str, object]]", profile["per_stress"])
        means = [float(str(row["mean_tolerance_index"])) for row in per_stress if row["screened"]]
        board.append(
            {
                "accession_id": accession_id,
                "accession_number": profile["accession_number"],
                "stresses_screened": profile["stresses_screened"],
                "stresses_tolerant": profile["stresses_tolerant"],
                "stresses_sensitive": profile["stresses_sensitive"],
                "mean_index_across_stresses": round(statistics.fmean(means), 2),
                "weakest_stress": profile["weakest_stress"],
                "classification": profile["classification"],
            }
        )
    board.sort(
        key=lambda row: (
            -int(str(row["stresses_tolerant"])),
            int(str(row["stresses_sensitive"])),
            -float(str(row["mean_index_across_stresses"])),
            str(row["accession_number"]),
        )
    )
    return board[:window]


def target_environment_match(
    store: Store, stress_type: str, intensity: float, *, limit: int = 50
) -> list[dict[str, object]]:
    """Accessions predicted to bear a stated target intensity.

    A deployment decision names its environment first -- salinity
    at 10 dS/m, drought at 30 percent field capacity -- and asks
    who is known to bear it. Where an accession has a fitted dose
    response, the prediction comes off its own slope; where it
    has only single-intensity evidence, the mean index stands but
    is labelled as such, and predictions rank below fitted ones
    at the same predicted index because they carry less evidence.
    """
    stress = validation.require_choice("stress_type", stress_type, declarations.STRESS_TYPES)
    target = validation.require_number("intensity", intensity, minimum=-10000.0, maximum=10000.0)
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    accession_ids = [
        int(str(row["accession_id"]))
        for row in store.query_dicts(
            "SELECT DISTINCT run.accession_id AS accession_id"
            " FROM screening_runs AS run"
            " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
            " WHERE run.status = 'scored' AND protocol.stress_type = ?",
            (stress,),
        )
    ]
    matches: list[dict[str, object]] = []
    for accession_id in accession_ids:
        response = dose_response(store, accession_id, stress)
        if response["fitted"]:
            slope = float(str(response["slope_per_unit"]))
            intercept = float(str(response["intercept_index"]))
            predicted = intercept + slope * target
            evidence = "dose_response"
            fitted_range = cast("list[float]", response["intensity_range"])
            extrapolation = target < fitted_range[0] or target > fitted_range[1]
        else:
            points = _scored_points(store, accession_id, stress)
            predicted = statistics.fmean(point[1] for point in points)
            evidence = "single_intensity_mean"
            extrapolation = True
        matches.append(
            {
                "accession_id": accession_id,
                "accession_number": response["accession_number"],
                "stress_type": stress,
                "target_intensity": target,
                "predicted_tolerance_index": round(predicted, 2),
                "predicted_band": tolerance_band(predicted),
                "evidence": evidence,
                "extrapolation": extrapolation,
                "scored_runs": response["scored_runs"],
            }
        )
    matches.sort(
        key=lambda row: (
            -float(str(row["predicted_tolerance_index"])),
            row["evidence"] != "dose_response",
            str(row["accession_number"]),
        )
    )
    return matches[:window]
