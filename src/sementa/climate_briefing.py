"""Climate screening briefings: bench cards and accession summaries.

The reports return rows for analysis; these renderings return
pages for people -- the card pinned above a bench while a run is
scored, and the one-page summary a curator reads before choosing
donor parents. Every line is written for that reader, in the
order they ask the questions.
"""

from typing import cast

from sementa import climate, climate_analysis, climate_reports, declarations
from sementa.accessions import get_accession
from sementa.store import Store


def protocol_card(store: Store, protocol_id: int) -> str:
    """Bench card for one protocol: treatment, scale, and workload."""
    protocol = climate.get_protocol(store, protocol_id)
    usage = next(
        (
            row
            for row in climate_reports.protocol_usage(store)
            if row["protocol_code"] == protocol.code
        ),
        None,
    )
    direction = (
        "higher scores are healthier"
        if protocol.scale_direction == "higher_is_better"
        else "lower scores are healthier (damage scale)"
    )
    lines = [
        f"PROTOCOL {protocol.code} -- {protocol.name}",
        f"Stress {protocol.stress_type} at {protocol.intensity_value:g}"
        f" {protocol.intensity_unit or 'units'}"
        f" (runs may apply {protocol.intensity_min:g} to {protocol.intensity_max:g})",
        f"Scoring scale {protocol.scale_min:g} to {protocol.scale_max:g}; {direction}",
        f"Expect {protocol.replicates_expected} replicates over"
        f" {protocol.duration_days} days per run",
        f"Status {protocol.status}"
        + ("; retired protocols take no new runs" if protocol.status == "retired" else ""),
    ]
    if usage is not None:
        lines.append(
            f"History: {usage['runs']} runs, {usage['scored']} scored,"
            f" {usage['failed']} failed, {usage['cancelled']} cancelled"
        )
        lines.append(f"Accessions screened under it: {usage['accessions_scored']}")
    else:
        lines.append("History: no runs yet; this protocol is unproven on the bench")
    lines.append(
        f"Tolerance bands: {declarations.SCREENING_TOLERANT_INDEX:g}+ tolerant,"
        f" {declarations.SCREENING_SENSITIVE_INDEX:g} to"
        f" {declarations.SCREENING_TOLERANT_INDEX:g} moderate,"
        f" below {declarations.SCREENING_SENSITIVE_INDEX:g} sensitive"
    )
    if protocol.notes:
        lines.append(f"Curator notes: {protocol.notes}")
    return "\n".join(lines)


def run_briefing(store: Store, run_id: int) -> str:
    """One run on one page: material, treatment, scores, verdict."""
    summary = climate_reports.run_summary(store, run_id)
    run = climate.get_run(store, run_id)
    protocol = climate.get_protocol(store, run.protocol_id)
    accession = get_accession(store, run.accession_id)
    lines = [
        f"RUN {run.code} -- {protocol.stress_type} screening of {accession.number}",
        f"Protocol {protocol.code} ({protocol.name}); environment {run.environment}",
        f"Applied intensity {run.applied_intensity:g} {protocol.intensity_unit or 'units'}"
        f" across {run.replicate_count} replicates",
        f"Planned {run.planned_date.isoformat()}"
        + (f", sown {run.started_date.isoformat()}" if run.started_date else ", not yet sown")
        + (f", finished {run.finished_date.isoformat()}" if run.finished_date else ""),
        f"Operator {run.operator or 'unrecorded'}; status {run.status}",
    ]
    if run.lot_id is not None:
        lines.append(f"Sown from lot id {run.lot_id} (provenance, not deducted)")
    if run.control_accession_id is not None:
        control = get_accession(store, run.control_accession_id)
        lines.append(f"Named control accession {control.number}")
    covered = summary["replicates_covered"]
    lines.append(f"Replicates scored: {covered} of {run.replicate_count}")
    if run.status == "scored":
        lines.append(
            f"Tolerance index {run.tolerance_index:g} ({run.tolerance_band});"
            f" mean score {run.mean_score:g} against control mean {run.mean_control:g}"
        )
        traits = climate_analysis.trait_contributions(store, run_id)
        for trait in cast("list[dict[str, object]]", traits["traits"]):
            lines.append(
                f"  {trait['trait']}: contribution {trait['mean_contribution']:g}"
                f" ({trait['band']}, {trait['paired_scores']} paired scores)"
            )
        if traits["trait_spread"] is not None:
            lines.append(
                f"Trait spread {traits['trait_spread']:g} points between"
                f" {traits['strongest_trait']} and {traits['weakest_trait']}"
            )
    elif run.status in {"failed", "cancelled"}:
        lines.append(f"Closed without an index: {run.outcome_reason}")
        lines.append("Failure indicts the experiment, not the accession")
    elif run.status == "running":
        lines.append("Still running: scores may be added, index not yet fixed")
    else:
        lines.append("Planned only: scoring before sowing is refused")
    if run.notes:
        lines.append(f"Notes: {run.notes}")
    return "\n".join(lines)


def accession_briefing(store: Store, accession_id: int) -> str:
    """Curator summary of one accession's climate evidence."""
    profile = climate_analysis.accession_climate_profile(store, accession_id)
    accession = get_accession(store, accession_id)
    lines = [
        f"ACCESSION {accession.number} -- climate screening summary",
        f"Classification {profile['classification']}:"
        f" {profile['stresses_tolerant']} tolerant,"
        f" {profile['stresses_sensitive']} sensitive"
        f" of {profile['stresses_screened']} stresses screened",
    ]
    for row in cast("list[dict[str, object]]", profile["per_stress"]):
        if row["screened"]:
            lines.append(
                f"  {row['stress_type']}: mean index {row['mean_tolerance_index']:g}"
                f" ({row['band']}, best {row['best_tolerance_index']:g},"
                f" {row['scored_runs']} runs, last {row['last_scored_date']})"
            )
        else:
            lines.append(f"  {row['stress_type']}: never screened")
    if profile["weakest_stress"]:
        lines.append(f"Weakest screened stress: {profile['weakest_stress']}")
    gaps = [
        row
        for row in climate_reports.coverage_gaps(store, limit=10000)
        if row["accession_id"] == accession_id
    ]
    for gap in gaps:
        lines.append(
            f"Origin argues for {gap['stress_type']} screening" " that has never been done"
        )
    if profile["classification"] == "broadly_tolerant":
        lines.append("Donor candidate where breadth matters more than one stress")
    elif profile["classification"] == "unscreened":
        lines.append("No climate evidence yet; any tolerance claim would be a guess")
    return "\n".join(lines)
