"""Climate screening annual report: the year in tolerance evidence.

Annual reports are where screening programmes justify their bench
space. This renders one calendar year -- runs scored, accessions
newly characterised, tolerance highlights, failures and what they
taught, coverage movement, and the queue carried into next year --
as prose a director can read without opening the register.
"""

import datetime
from typing import cast

from sementa import climate, climate_analysis, climate_reports, declarations, validation
from sementa.store import Store


def annual_report(store: Store, year: int, *, today: datetime.date | None = None) -> str:
    """Prose annual report for one calendar year of screening."""
    checked_year = validation.require_int("year", year, minimum=1900, maximum=2200)
    as_of = validation.resolve_today(today)
    runs = climate.list_runs(store, limit=10000)
    scored = [
        run
        for run in runs
        if run.status == "scored" and run.finished_date and run.finished_date.year == checked_year
    ]
    failed = [
        run
        for run in runs
        if run.status == "failed" and run.finished_date and run.finished_date.year == checked_year
    ]
    cancelled = [
        run
        for run in runs
        if run.status == "cancelled"
        and run.finished_date
        and run.finished_date.year == checked_year
    ]
    lines = [
        f"CLIMATE SCREENING ANNUAL REPORT {checked_year}",
        f"Prepared {as_of.isoformat()} from the screening register.",
        f"Runs scored off in {checked_year}: {len(scored)}.",
        f"Runs failed in {checked_year}: {len(failed)}; cancelled: {len(cancelled)}.",
    ]
    if not scored:
        lines.append("No run reached a tolerance index this year.")
        lines.append("The priority queue below is therefore unchanged in substance.")
    accessions = {run.accession_id for run in scored}
    lines.append(f"Distinct accessions characterised this year: {len(accessions)}.")
    for stress in declarations.STRESS_TYPES:
        stress_runs = [
            run
            for run in scored
            if climate.get_protocol(store, run.protocol_id).stress_type == stress
        ]
        if stress_runs:
            best = max(stress_runs, key=lambda run: float(run.tolerance_index or 0.0))
            lines.append(
                f"{stress}: {len(stress_runs)} scored run(s); best index"
                f" {best.tolerance_index:g} by run {best.code}."
            )
        else:
            lines.append(f"{stress}: no scored run this year.")
    tolerant_runs = [run for run in scored if run.tolerance_band == "tolerant"]
    sensitive_runs = [run for run in scored if run.tolerance_band == "sensitive"]
    lines.append(f"Tolerant results this year: {len(tolerant_runs)}.")
    lines.append(f"Sensitive results this year: {len(sensitive_runs)}.")
    for run in sorted(failed, key=lambda item: item.code):
        lines.append(f"Failure {run.code}: {run.outcome_reason}")
    coverage = climate_reports.screening_coverage(store)
    for row in cast("list[dict[str, object]]", coverage["by_stress"]):
        lines.append(
            f"Coverage {row['stress_type']}: {row['screened_accessions']} accessions"
            f" ({row['coverage_percent']} percent of active collection)."
        )
    priorities = climate_analysis.screening_priorities(store, limit=5)
    if priorities:
        lines.append("Carried into next year, in priority order:")
        for priority in priorities:
            lines.append(
                f"  {priority['accession_number']} for {priority['stress_type']}:"
                f" {priority['reason']}"
            )
    else:
        lines.append("No coverage gaps or unrepeatable results carry forward.")
    breadth = climate_analysis.stress_breadth_leaderboard(store, limit=3)
    for row in breadth:
        lines.append(
            f"Breadth leader {row['accession_number']}: tolerant across"
            f" {row['stresses_tolerant']} stress(es), weakest {row['weakest_stress']}."
        )
    lines.append("Index reminder: 100 is parity with the paired control.")
    return "\n".join(lines)
