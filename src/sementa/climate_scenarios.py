"""Climate scenarios: readiness of the collection for stated futures.

A scenario is a bundle of target intensities -- hotter, drier,
saltier -- and the question is portfolio-shaped: across the whole
collection, how many accessions are predicted to bear each leg,
where is the collection exposed, and which accessions bear the
whole bundle rather than one stress at a time. Predictions reuse
dose-response and single-intensity evidence, labelled as in
target-environment matching, never upgraded by repetition here.
"""

from sementa import climate_analysis, declarations, validation
from sementa.errors import ValidationError
from sementa.store import Store

# Named scenario bundles in protocol intensity units as commonly
# recorded: drought as percent field capacity (lower is drier),
# heat as degrees above ambient, salinity as dS/m, flooding as
# days submerged, frost as degrees below zero, nutrient as
# percent of standard feed. Curators may pass explicit targets
# instead; these names exist so meetings share a vocabulary.
SCENARIOS: dict[str, dict[str, float]] = {
    "hotter_drier": {"drought": 30.0, "heat": 4.0},
    "coastal_salinisation": {"salinity": 10.0, "flooding": 7.0},
    "continental_extremes": {"heat": 5.0, "frost": 6.0, "drought": 35.0},
    "low_input_farming": {"nutrient": 25.0, "drought": 40.0},
    "wet_and_warm": {"flooding": 10.0, "heat": 3.0, "nutrient": 50.0},
}


def _checked_targets(targets: dict[str, float]) -> dict[str, float]:
    if not targets:
        raise ValidationError("scenario needs at least one stress target")
    checked: dict[str, float] = {}
    for stress, intensity in targets.items():
        name = validation.require_choice("stress_type", stress, declarations.STRESS_TYPES)
        checked[name] = validation.require_number(
            f"{name}_intensity", intensity, minimum=-10000.0, maximum=10000.0
        )
    return checked


def scenario_readiness(
    store: Store, targets: dict[str, float], *, scenario_name: str = "custom"
) -> dict[str, object]:
    """Collection readiness for one bundle of target intensities."""
    checked = _checked_targets(targets)
    legs: list[dict[str, object]] = []
    bear_all: set[int] | None = None
    for stress, intensity in sorted(checked.items()):
        matches = climate_analysis.target_environment_match(store, stress, intensity, limit=10000)
        tolerant = [row for row in matches if row["predicted_band"] == "tolerant"]
        moderate = [row for row in matches if row["predicted_band"] == "moderate"]
        sensitive = [row for row in matches if row["predicted_band"] == "sensitive"]
        fitted = [row for row in matches if row["evidence"] == "dose_response"]
        legs.append(
            {
                "stress_type": stress,
                "target_intensity": intensity,
                "accessions_with_evidence": len(matches),
                "predicted_tolerant": len(tolerant),
                "predicted_moderate": len(moderate),
                "predicted_sensitive": len(sensitive),
                "dose_response_backed": len(fitted),
                "best_predicted_index": (
                    matches[0]["predicted_tolerance_index"] if matches else None
                ),
                "exposure": (
                    "no_evidence"
                    if not matches
                    else "exposed"
                    if not tolerant
                    else "covered"
                    if len(tolerant) >= 3
                    else "thin_cover"
                ),
            }
        )
        bearing = {
            int(str(row["accession_id"]))
            for row in matches
            if row["predicted_band"] in {"tolerant", "moderate"}
        }
        bear_all = bearing if bear_all is None else bear_all & bearing
    exposed_legs = [
        leg["stress_type"] for leg in legs if leg["exposure"] in {"exposed", "no_evidence"}
    ]
    return {
        "scenario": scenario_name,
        "targets": checked,
        "legs": legs,
        "accessions_bearing_all_legs": len(bear_all or set()),
        "exposed_legs": exposed_legs,
        "verdict": (
            "exposed"
            if exposed_legs
            else "thin"
            if any(leg["exposure"] == "thin_cover" for leg in legs)
            else "ready"
        ),
    }


def named_scenario(store: Store, name: str) -> dict[str, object]:
    """Readiness for one of the shared named scenario bundles."""
    if name not in SCENARIOS:
        raise ValidationError(f"scenario must be one of {', '.join(sorted(SCENARIOS))}: {name!r}")
    return scenario_readiness(store, SCENARIOS[name], scenario_name=name)


def all_scenarios(store: Store) -> list[dict[str, object]]:
    """Every named scenario, most exposed first, for planning meetings."""
    reports = [named_scenario(store, name) for name in sorted(SCENARIOS)]
    order = {"exposed": 0, "thin": 1, "ready": 2}
    reports.sort(key=lambda row: (order[str(row["verdict"])], str(row["scenario"])))
    return [
        {
            "scenario": row["scenario"],
            "verdict": row["verdict"],
            "exposed_legs": row["exposed_legs"],
            "accessions_bearing_all_legs": row["accessions_bearing_all_legs"],
        }
        for row in reports
    ]
