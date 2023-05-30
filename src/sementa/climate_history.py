"""Climate screening history: the story of the evidence, in order.

Registers answer what exists; history answers how knowledge
accumulated -- when each stress was first screened, which
protocols carried the work, where failures clustered, and how
coverage grew season by season. Curators inherit collections
whose screening past is usually oral tradition; this renders it
from the register so it survives staff changes.
"""

import datetime
from collections import defaultdict
from typing import cast

from sementa import climate, declarations, validation
from sementa.accessions import get_accession
from sementa.store import Store


def accession_timeline(store: Store, accession_id: int) -> list[dict[str, object]]:
    """Every screening event for one accession, chronological."""
    accession = get_accession(store, accession_id)
    events: list[dict[str, object]] = []
    for run in climate.list_runs(store, accession_id=accession_id, limit=10000):
        protocol = climate.get_protocol(store, run.protocol_id)
        events.append(
            {
                "date": run.planned_date.isoformat(),
                "event": "planned",
                "run_code": run.code,
                "stress_type": protocol.stress_type,
                "detail": f"{protocol.code} at {run.applied_intensity:g}"
                f" {protocol.intensity_unit or 'units'} in {run.environment}",
            }
        )
        if run.started_date is not None:
            events.append(
                {
                    "date": run.started_date.isoformat(),
                    "event": "sown",
                    "run_code": run.code,
                    "stress_type": protocol.stress_type,
                    "detail": (
                        f"{run.replicate_count} replicates under"
                        f" {run.operator or 'unrecorded operator'}"
                    ),
                }
            )
        if run.finished_date is not None:
            detail = (
                f"tolerance index {run.tolerance_index:g} ({run.tolerance_band})"
                if run.status == "scored"
                else run.outcome_reason
            )
            events.append(
                {
                    "date": run.finished_date.isoformat(),
                    "event": run.status,
                    "run_code": run.code,
                    "stress_type": protocol.stress_type,
                    "detail": detail,
                }
            )
    events.sort(key=lambda row: (str(row["date"]), str(row["run_code"]), str(row["event"])))
    for event in events:
        event["accession_number"] = accession.number
    return events


def collection_history(store: Store) -> dict[str, object]:
    """How screening coverage accumulated, year by year and stress by stress."""
    runs = climate.list_runs(store, limit=10000)
    scored_by_year: dict[int, int] = defaultdict(int)
    accessions_by_year: dict[int, set[int]] = defaultdict(set)
    first_scored: dict[str, str] = {}
    failures_by_year: dict[int, int] = defaultdict(int)
    for run in runs:
        protocol = climate.get_protocol(store, run.protocol_id)
        if run.status == "scored" and run.finished_date is not None:
            scored_by_year[run.finished_date.year] += 1
            accessions_by_year[run.finished_date.year].add(run.accession_id)
            stamp = run.finished_date.isoformat()
            if (
                protocol.stress_type not in first_scored
                or stamp < first_scored[protocol.stress_type]
            ):
                first_scored[protocol.stress_type] = stamp
        if run.status == "failed" and run.finished_date is not None:
            failures_by_year[run.finished_date.year] += 1
    years = sorted(set(scored_by_year) | set(failures_by_year))
    cumulative: set[int] = set()
    yearly: list[dict[str, object]] = []
    for year in years:
        cumulative |= accessions_by_year[year]
        yearly.append(
            {
                "year": year,
                "runs_scored": scored_by_year[year],
                "runs_failed": failures_by_year[year],
                "accessions_screened_cumulative": len(cumulative),
            }
        )
    return {
        "total_runs": len(runs),
        "first_scored_by_stress": {
            stress: first_scored.get(stress) for stress in declarations.STRESS_TYPES
        },
        "stresses_never_scored": [
            stress for stress in declarations.STRESS_TYPES if stress not in first_scored
        ],
        "yearly": yearly,
    }


def protocol_lifecycle(store: Store, protocol_id: int) -> dict[str, object]:
    """One protocol's working life: first use, peak, failures, retirement."""
    protocol = climate.get_protocol(store, protocol_id)
    runs = climate.list_runs(store, protocol_id=protocol_id, limit=10000)
    by_year: dict[int, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for run in runs:
        by_year[run.planned_date.year][run.status] += 1
        by_year[run.planned_date.year]["total"] += 1
    scored = [run for run in runs if run.status == "scored"]
    indices = [float(run.tolerance_index or 0.0) for run in scored]
    return {
        "protocol_code": protocol.code,
        "stress_type": protocol.stress_type,
        "status": protocol.status,
        "total_runs": len(runs),
        "first_planned": min((run.planned_date.isoformat() for run in runs), default=None),
        "last_planned": max((run.planned_date.isoformat() for run in runs), default=None),
        "mean_tolerance_index": round(sum(indices) / len(indices), 2) if indices else None,
        "failure_share_percent": validation.percent(
            sum(1 for run in runs if run.status == "failed"), len(runs)
        ),
        "yearly": [{"year": year, **dict(counts)} for year, counts in sorted(by_year.items())],
    }


def history_narrative(store: Store, *, today: datetime.date | None = None) -> str:
    """The collection's screening story as prose for annual reports."""
    history = collection_history(store)
    as_of = validation.resolve_today(today)
    lines = [f"Climate screening history to {as_of.isoformat()}"]
    if not history["total_runs"]:
        lines.append("No screening runs have been planned yet.")
        lines.append("Coverage gaps and priorities reports name where to start.")
        return "\n".join(lines)
    lines.append(f"{history['total_runs']} runs planned across the register.")
    first_scored = cast("dict[str, str | None]", history["first_scored_by_stress"])
    for stress, stamp in first_scored.items():
        if stamp:
            lines.append(f"{stress} screening began with a scored run on {stamp}.")
    for stress in cast("list[str]", history["stresses_never_scored"]):
        lines.append(f"{stress} has never produced a scored run.")
    for row in cast("list[dict[str, object]]", history["yearly"]):
        lines.append(
            f"In {row['year']}: {row['runs_scored']} runs scored,"
            f" {row['runs_failed']} failed,"
            f" {row['accessions_screened_cumulative']} accessions screened cumulatively."
        )
    return "\n".join(lines)
