"""Climate screening planning: bench capacity and the season ahead.

Protocols and runs describe work; planning asks whether the
benches can hold it. A run occupies replicate plots for its
protocol's duration, so overlapping runs contend for the same
growth-chamber shelves. These reports lay planned and running
work on a calendar, flag weeks where demand exceeds a stated
bench capacity, and summarise the season by stress so sowing
decisions are made with the whole queue in view.
"""

import datetime
from collections import defaultdict

from sementa import climate, declarations, validation
from sementa.store import Store


def _run_window(
    run: climate.ScreeningRun, protocol: climate.ScreeningProtocol
) -> tuple[datetime.date, datetime.date]:
    start = run.started_date or run.planned_date
    finish = run.finished_date or start + datetime.timedelta(days=protocol.duration_days)
    return start, finish


def bench_calendar(
    store: Store, *, weeks: int = 12, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Replicate-plot demand per week from planned and running runs."""
    horizon = validation.require_int("weeks", weeks, minimum=1, maximum=104)
    as_of = validation.resolve_today(today)
    monday = as_of - datetime.timedelta(days=as_of.weekday())
    week_starts = [monday + datetime.timedelta(weeks=offset) for offset in range(horizon)]
    plots: dict[datetime.date, int] = dict.fromkeys(week_starts, 0)
    active: dict[datetime.date, list[str]] = {week: [] for week in week_starts}
    stresses: dict[datetime.date, set[str]] = {week: set() for week in week_starts}
    for run in climate.list_runs(store, limit=10000):
        if run.status not in {"planned", "running"}:
            continue
        protocol = climate.get_protocol(store, run.protocol_id)
        start, finish = _run_window(run, protocol)
        for week_start in week_starts:
            if start <= week_start + datetime.timedelta(days=6) and finish >= week_start:
                plots[week_start] += run.replicate_count
                active[week_start].append(run.code)
                stresses[week_start].add(protocol.stress_type)
    return [
        {
            "week_start": week_start.isoformat(),
            "replicate_plots": plots[week_start],
            "runs_active": active[week_start],
            "run_count": len(active[week_start]),
            "stresses": sorted(stresses[week_start]),
        }
        for week_start in week_starts
    ]


def capacity_check(
    store: Store,
    *,
    bench_capacity: int,
    weeks: int = 12,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Weeks where planned screening demand exceeds bench capacity."""
    capacity = validation.require_int("bench_capacity", bench_capacity, minimum=1, maximum=100000)
    calendar = bench_calendar(store, weeks=weeks, today=today)
    overloaded = [
        {
            "week_start": row["week_start"],
            "replicate_plots": row["replicate_plots"],
            "excess_plots": int(str(row["replicate_plots"])) - capacity,
            "runs_active": row["runs_active"],
        }
        for row in calendar
        if int(str(row["replicate_plots"])) > capacity
    ]
    peak = max(calendar, key=lambda row: int(str(row["replicate_plots"])), default=None)
    return {
        "bench_capacity": capacity,
        "weeks_examined": len(calendar),
        "overloaded_weeks": overloaded,
        "peak_week": peak["week_start"] if peak else None,
        "peak_demand": peak["replicate_plots"] if peak else 0,
        "utilisation_at_peak_percent": (
            validation.percent(int(str(peak["replicate_plots"])), capacity) if peak else None
        ),
        "verdict": (
            "over_capacity"
            if overloaded
            else "within_capacity"
            if peak and int(str(peak["replicate_plots"])) > 0
            else "benches_idle"
        ),
    }


def season_summary(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The screening season by stress: done, running, and still owed."""
    as_of = validation.resolve_today(today)
    by_stress: dict[str, dict[str, int]] = defaultdict(
        lambda: {"planned": 0, "running": 0, "scored": 0, "failed": 0, "cancelled": 0}
    )
    overdue_codes: list[str] = []
    for run in climate.list_runs(store, limit=10000):
        protocol = climate.get_protocol(store, run.protocol_id)
        by_stress[protocol.stress_type][run.status] += 1
        if run.status == "running" and run.started_date is not None:
            due = run.started_date + datetime.timedelta(
                days=protocol.duration_days + declarations.SCREENING_OVERDUE_GRACE_DAYS
            )
            if as_of > due:
                overdue_codes.append(run.code)
    stresses = [
        {
            "stress_type": stress,
            **by_stress[stress],
            "completion_percent": validation.percent(
                by_stress[stress]["scored"],
                sum(by_stress[stress].values()),
            ),
        }
        for stress in declarations.STRESS_TYPES
    ]
    total_scored = sum(by_stress[stress]["scored"] for stress in declarations.STRESS_TYPES)
    total_runs = sum(sum(by_stress[stress].values()) for stress in declarations.STRESS_TYPES)
    return {
        "as_of": as_of.isoformat(),
        "total_runs": total_runs,
        "total_scored": total_scored,
        "overall_completion_percent": validation.percent(total_scored, total_runs),
        "overdue_run_codes": sorted(overdue_codes),
        "by_stress": stresses,
    }


def sowing_recommendations(
    store: Store, *, bench_capacity: int, today: datetime.date | None = None
) -> list[str]:
    """Plain-language sowing advice from capacity and priorities."""
    from sementa import climate_analysis

    check = capacity_check(store, bench_capacity=bench_capacity, today=today)
    advice: list[str] = []
    if check["verdict"] == "over_capacity":
        first = check["overloaded_weeks"][0]  # type: ignore[index]
        advice.append(
            f"Delay sowing: week of {first['week_start']} needs"
            f" {first['replicate_plots']} plots against capacity {bench_capacity}"
        )
    elif check["verdict"] == "benches_idle":
        advice.append("Benches are idle over the horizon; sow the priority queue now")
    else:
        advice.append(
            f"Capacity holds; peak demand {check['peak_demand']} plots"
            f" in week of {check['peak_week']}"
        )
    for priority in climate_analysis.screening_priorities(store, limit=5):
        advice.append(
            f"Prioritise {priority['accession_number']} for {priority['stress_type']}:"
            f" {priority['reason']}"
        )
    season = season_summary(store, today=today)
    if season["overdue_run_codes"]:
        advice.append(
            "Score off or write off overdue runs first: " + ", ".join(season["overdue_run_codes"])  # type: ignore[arg-type]
        )
    return advice
