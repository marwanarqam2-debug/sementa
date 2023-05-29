"""Climate screening methods: what the numbers mean, stated once.

Tolerance indices, bands, repeatability ceilings, and dose
responses are only useful if every reader interprets them the
same way. This module is the single statement of those
definitions, served through the CLI so the explanation travels
with the tool instead of living in a wiki nobody opens at the
bench.
"""

from sementa import declarations
from sementa.errors import ValidationError
from sementa.store import Store


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind every climate report."""
    return {
        "tolerance_index": {
            "definition": (
                "100 is parity with the paired control; each point is one"
                " percent of the protocol scale range gained or lost"
            ),
            "direction": (
                "signed so better than control is always above 100, on"
                " higher-is-better and damage scales alike"
            ),
            "not_a_percentage": (
                "an index of 115 does not mean 115 percent survival; it"
                " means fifteen scale-range points better than control"
            ),
            "pairing": (
                "every score needs its own control value; unpaired scores"
                " block completion rather than being averaged away"
            ),
        },
        "bands": {
            "tolerant_at_or_above": declarations.SCREENING_TOLERANT_INDEX,
            "sensitive_below": declarations.SCREENING_SENSITIVE_INDEX,
            "moderate_between": (
                f"{declarations.SCREENING_SENSITIVE_INDEX:g} to"
                f" {declarations.SCREENING_TOLERANT_INDEX:g}"
            ),
            "reading": (
                "bands describe this run against this control, not an"
                " absolute property of the accession"
            ),
        },
        "repeatability": {
            "measure": "coefficient of variation of indices across repeat runs",
            "ceiling_percent": declarations.SCREENING_REPEATABILITY_CV_CEILING,
            "reading": (
                "above the ceiling the accession is not yet characterised;"
                " a further run earns its bench space"
            ),
        },
        "dose_response": {
            "measure": "least-squares slope of index against applied intensity",
            "crossing": (
                "intensity where the fitted line crosses the sensitive"
                " boundary, labelled when extrapolated"
            ),
            "needs": "scored runs at at least two distinct intensities",
        },
        "coverage_gaps": {
            "basis": "origin site profile thresholds per stress",
            "reading": (
                "a gap means the origin climate argues for screening that"
                " has never happened, not that tolerance is absent"
            ),
        },
        "analogues": {
            "measure": "standardised origin-climate distance over shared metrics",
            "inference": (
                "distance-weighted borrowing from screened neighbours,"
                " always labelled and always weaker than direct evidence"
            ),
        },
        "overdue": {
            "grace_days": declarations.SCREENING_OVERDUE_GRACE_DAYS,
            "reading": (
                "running past protocol duration plus grace; score it off,"
                " fail it, or cancel it with a reason"
            ),
        },
        "stresses": list(declarations.STRESS_TYPES),
        "traits": list(declarations.SCREENING_TRAITS),
        "environments": list(declarations.SCREENING_ENVIRONMENTS),
    }


def stress_guidance(store: Store, stress_type: str) -> dict[str, object]:
    """Bench guidance for imposing one stress credibly."""
    guidance = {
        "drought": {
            "impose": "withhold water to a stated field-capacity percentage",
            "watch": "wilting and survival separate accessions earliest",
            "pitfall": "pot size differences masquerade as tolerance",
        },
        "heat": {
            "impose": "raise daytime temperature in stated degree steps",
            "watch": "chlorophyll retention and flowering delay",
            "pitfall": "humidity swings confound heat with drought",
        },
        "salinity": {
            "impose": "irrigate at a stated electrical conductivity",
            "watch": "leaf damage on a lower-is-better scale",
            "pitfall": "salt accumulation drifts intensity upward over time",
        },
        "flooding": {
            "impose": "submerge to a stated depth for stated days",
            "watch": "survival and root length after drainage",
            "pitfall": "water temperature changes oxygen availability",
        },
        "frost": {
            "impose": "expose to stated sub-zero minima for stated nights",
            "watch": "leaf damage and regrowth, not just immediate survival",
            "pitfall": "acclimation state before the frost dominates results",
        },
        "nutrient": {
            "impose": "grow on stated low-nutrient substrate or solution",
            "watch": "biomass and chlorophyll against fed controls",
            "pitfall": "seed reserves carry seedlings through short runs",
        },
    }
    if stress_type not in guidance:
        raise ValidationError(
            f"stress_type must be one of {', '.join(declarations.STRESS_TYPES)}: {stress_type!r}"
        )
    return {"stress_type": stress_type, **guidance[stress_type]}
