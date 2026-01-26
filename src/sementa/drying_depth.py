"""Drying depth: briefings, batch quality, and previews.

Reports count; this module judges. A briefing turns the room
into sentences a manager can repeat, batch quality grades how
well a session is being kept -- measured on schedule, proved
before release, not left equilibrated on a bench -- and previews
rehearse equilibration and release with the operations' own
blocker logic, so a preview that says ready and an operation
that refuses is a bug, never a difference of opinion.
"""

import datetime

from sementa import declarations, drying, drying_guidance, drying_reports, guidance, validation
from sementa.store import Store

checklist = drying_guidance.checklist
glossary = drying_guidance.glossary
frequently_asked = drying_guidance.frequently_asked


def _room_reading(active: int, stalled: int, ready: int, above: int) -> str:
    """The one-sentence version of the drying room position."""
    if active == 0:
        return "no batches drying; the room is clear"
    if stalled:
        return (
            f"{stalled} batch(es) stalled; visit those rooms first,"
            " exhausted silica and lost labels hide there"
        )
    if ready:
        return f"{ready} batch(es) proved stable; release them before humidity undoes it"
    if above:
        return f"{above} batch(es) still over target; check desiccant and room envelope"
    return f"{active} batch(es) drying on schedule; keep readings coming"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The drying room as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    active = drying.active_batches(store)
    stalled = drying_reports.stalled_batches(store, today=as_of)
    ready = drying_reports.release_ready_queue(store, today=as_of)
    above = drying_reports.above_target_queue(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _room_reading(len(active), len(stalled), len(ready), len(above)),
        "active_batches": len(active),
        "stalled_batches": [row["code"] for row in stalled],
        "release_ready": [row["code"] for row in ready],
        "above_target": len(above),
        "operator_load": drying_reports.operator_load(store, today=as_of),
        "method_performance": drying_reports.method_performance(store),
    }


def batch_briefing(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One session's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = drying_reports.batch_summary(store, batch_id, today=as_of)
    batch = drying.get_batch(store, batch_id)
    latest = summary["latest_moisture_percent"]
    if batch.status == "drying":
        blockers = summary["equilibration_blockers"]
        listed = "; ".join(blockers) if isinstance(blockers, list) and blockers else "none"
        reading = (
            f"drying since {batch.started_date} by {batch.method};"
            f" latest {latest}% against {batch.target_moisture_percent}% target;"
            f" equilibration blockers: {listed}"
        )
    elif batch.status == "equilibrated":
        reading = (
            f"equilibrated at {latest}% under the {batch.target_moisture_percent}%"
            " target; release to storage before the room changes its mind"
        )
    elif batch.status == "released":
        reading = (
            f"released {batch.released_date} at {batch.final_moisture_percent}%"
            f" after {batch.days_to_release} day(s) of drying"
        )
    else:
        reading = f"{batch.status}; readings kept as evidence of the session"
    return {**summary, "reading": reading}


def batch_quality(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one session still demanding action."""
    as_of = validation.resolve_today(today)
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    grade = guidance.Deductions()
    age = (as_of - batch.started_date).days
    last_measured = readings[-1].reading_date if readings else batch.started_date
    silent = (as_of - last_measured).days
    latest = readings[-1] if readings else None
    excess = (latest.moisture_percent - batch.target_moisture_percent) if latest else 0.0
    grade.deduct_all(
        (
            (
                25.0,
                f"session {age} days old and still active",
                batch.active and age > declarations.DRYING_STALE_DAYS,
            ),
            (
                20.0,
                f"no moisture reading for {silent} day(s)",
                batch.active and silent > declarations.DRYING_READING_STALE_DAYS,
            ),
            (15.0, "no readings at all; the session is unmeasured", batch.active and not readings),
            (
                min(20.0, 4.0 * excess),
                f"latest reading {excess:.2f} points over target",
                batch.active and excess > 0,
            ),
            (
                10.0,
                "equilibrated but unreleased; proved seed waits in room humidity",
                batch.status == "equilibrated" and silent > declarations.DRYING_READING_STALE_DAYS,
            ),
            (5.0, "no notes; intake condition and room history unrecorded", not batch.notes),
        )
    )
    return grade.payload(
        "batch_code",
        batch.code,
        status=batch.status,
        method=batch.method,
        reading_count=len(readings),
        latest_moisture_percent=latest.moisture_percent if latest else None,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every active session graded, worst first: the visit list."""
    return guidance.portfolio(store, drying.active_batches(store), batch_quality, today=today)


def equilibrate_preview(store: Store, batch_id: int) -> dict[str, object]:
    """Whether equilibration would record, and what stands in its way."""
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    blockers = drying.equilibration_blockers(store, batch_id)
    return {
        "batch_code": batch.code,
        "status": batch.status,
        "target_moisture_percent": batch.target_moisture_percent,
        "reading_count": len(readings),
        "latest_moisture_percent": readings[-1].moisture_percent if readings else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def release_preview(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Whether release would land today, proof and dates checked."""
    as_of = validation.resolve_today(today)
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    blockers: list[str] = []
    if batch.status != "equilibrated":
        blockers.append(f"batch is {batch.status}; only equilibrated seed can be released")
    latest = readings[-1] if readings else None
    if latest is not None and as_of < latest.reading_date:
        blockers.append(f"release would predate the proving reading {latest.reading_date}")
    return {
        "batch_code": batch.code,
        "status": batch.status,
        "ready": not blockers,
        "blockers": blockers,
        "final_moisture_percent": latest.moisture_percent if latest else None,
        "days_drying": (as_of - batch.started_date).days,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the drying reports."""
    return {
        "min_readings": declarations.DRYING_MIN_READINGS,
        "equilibration_tolerance_points": declarations.DRYING_EQUILIBRATION_TOLERANCE,
        "stale_days": declarations.DRYING_STALE_DAYS,
        "reading_stale_days": declarations.DRYING_READING_STALE_DAYS,
        "thresholds": {
            "equilibration": "two readings agreeing within tolerance," " latest at or under target",
            "stalled": "active past the stale ceiling or unmeasured" " inside the reading window",
            "above_target": "latest reading exceeds the batch target",
            "release": "equilibrated only, final moisture from latest reading",
        },
        "notes": [
            "A single low reading is a sample, not stability.",
            "Wet readings reopen equilibrated batches automatically.",
            "Seed starting at target needs sealing, not a session.",
            "Method speed is read beside failures, never alone.",
            "Proved seed left in the room is risk without benefit.",
            "Silica exhausts silently; readings are the alarm.",
            "Final moisture is inherited by the vault, so it is measured.",
            "Failed sessions keep readings as evidence.",
            "Drying rate needs two readings; one rate is invented.",
            "Previews share blocker logic with the operations.",
            "Humidity exposure counts wet days, not only wet readings.",
            "Season summaries expose intake surges the room must absorb.",
            "Forecasts state the observed rate beside the promise.",
            "Trend readings compare methods on proof, not on speed.",
            "Meter identity travels with readings for drift tracing.",
            "Equilibration proof needs agreement, not a single dip.",
            "Released seed carries its final moisture into the vault.",
            "Stalled batches are reviewed before they become failures.",
            "Silica regeneration dates sit beside the batch code.",
            "Intake moisture limits tighten when failures repeat.",
            "Reading calendars stop sessions drifting unmeasured.",
            "Room occupancy explains slow drying during surges.",
            "Calibration records make proof pairs defensible.",
            "Quarantined seed never shares air with clean intake.",
            "Ambient humidity at intake frames the whole session.",
            "Envelope excursions are noted beside affected readings.",
            "Harrington's thumb rules -- halving moisture or storage "
            "temperature roughly doubles life within orthodox limits -- "
            "frame why small drying shortfalls cost years.",
            "Moisture basis converts arithmetically: dry-weight percentage "
            "divided by one hundred plus itself gives the fresh-weight "
            "figure; unconverted comparisons mislead.",
            "Desiccant capacity is finite and budgeted against water mass "
            "to be removed, not against seed count or container size.",
            "Equilibrium is predicted from room humidity and the species "
            "isotherm before proof readings, so impossible results trigger "
            "instrument checks.",
            "Wet seed at warm temperature ages during drying itself; time "
            "spent above target is longevity spent, however good the final "
            "figure.",
            "Over-drying has a floor: below the equilibrium target, extra "
            "dryness buys little life and risks coat and embryo damage in "
            "sensitive species.",
            "Room moisture load is calculated from incoming wet mass at "
            "harvest peak, sizing dehumidification for the surge rather "
            "than the average week.",
            "Destructive oven samples are excluded from lot counts "
            "permanently; measurement must never return dead seed to a "
            "viability denominator.",
            "Drying rate is compared between methods only at equal initial "
            "moisture and layer depth, or the comparison measures loading, "
            "not method.",
            "A batch's humidity exposure integrates time and wetness "
            "together; brief excursions and long damp plateaus are not "
            "equivalent insults.",
        ],
    }


__all__ = [
    "batch_briefing",
    "batch_quality",
    "briefing",
    "checklist",
    "equilibrate_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "portfolio_quality",
    "release_preview",
]
