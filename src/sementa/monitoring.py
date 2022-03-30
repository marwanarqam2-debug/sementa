"""Storage monitoring: chamber condition readings and excursions.

A chamber's registered temperature and humidity are its setpoints.
Readings are what the sensors (or the technician with a handheld
meter) actually saw. Deviation from setpoint is classified warning
or critical; excursions stay visible until acknowledged with the
action taken, because a warm weekend in a base vault is exactly the
event that must not scroll away unnoticed. Stale chambers -- no
reading inside the monitoring interval -- are reported too: silence
from a sensor is not evidence of good conditions.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.chambers import get_chamber
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_child_lister, make_getter

# Deviation bands from setpoint: (warning, critical) per measure.
TEMPERATURE_BANDS = (2.0, 5.0)
HUMIDITY_BANDS = (5.0, 10.0)


@dataclasses.dataclass(frozen=True)
class ChamberReading(TimestampedRecord):
    chamber_id: int
    recorded_date: datetime.date
    temperature_c: float
    relative_humidity: float
    recorded_by: str
    notes: str
    severity: str


@dataclasses.dataclass(frozen=True)
class AlertAcknowledgement(TimestampedRecord):
    reading_id: int
    acknowledged_date: datetime.date
    acknowledged_by: str
    action_taken: str


def classify(
    setpoint_temp: float, setpoint_rh: float, temperature_c: float, relative_humidity: float
) -> str:
    """Worst deviation band across temperature and humidity."""
    temp_deviation = abs(temperature_c - setpoint_temp)
    rh_deviation = abs(relative_humidity - setpoint_rh)
    if temp_deviation > TEMPERATURE_BANDS[1] or rh_deviation > HUMIDITY_BANDS[1]:
        return "critical"
    if temp_deviation > TEMPERATURE_BANDS[0] or rh_deviation > HUMIDITY_BANDS[0]:
        return "warning"
    return "ok"


def record_reading(
    store: Store,
    *,
    chamber_id: int,
    recorded_date: str,
    temperature_c: float,
    relative_humidity: float,
    recorded_by: str,
    notes: str = "",
    today: datetime.date | None = None,
) -> ChamberReading:
    recorded = validation.parse_past_date("recorded_date", recorded_date, today)
    temperature = validation.require_number(
        "temperature_c", temperature_c, minimum=-80.0, maximum=60.0
    )
    humidity = validation.require_number(
        "relative_humidity", relative_humidity, minimum=0.0, maximum=100.0
    )
    with store.transaction():
        chamber = get_chamber(store, chamber_id)
        if chamber.status == "decommissioned":
            raise RuleRefusedError(f"chamber {chamber.code} is decommissioned; no readings")
        duplicate = store.fetch_one(
            "SELECT id FROM chamber_readings WHERE chamber_id = ? AND recorded_date = ?",
            (chamber_id, recorded.isoformat()),
        )
        if duplicate is not None:
            raise ConflictError(f"chamber {chamber.code} already has a reading on {recorded}")
        severity = classify(chamber.temperature_c, chamber.relative_humidity, temperature, humidity)
        reading_id = store.insert(
            "chamber_readings",
            {
                "chamber_id": chamber_id,
                "recorded_date": recorded.isoformat(),
                "temperature_c": temperature,
                "relative_humidity": humidity,
                "recorded_by": validation.require_text("recorded_by", recorded_by, max_length=120),
                "notes": validation.optional_text("notes", notes, max_length=500),
                "severity": severity,
            },
        )
        store.audit(
            "monitoring.reading",
            "chamber_reading",
            reading_id,
            f"{chamber.code} {temperature}C {humidity}%RH {severity}",
        )
    return get_reading(store, reading_id)


get_reading = make_getter("chamber_readings", "chamber reading", ChamberReading)

readings_for_chamber = make_child_lister(
    "chamber_readings",
    ChamberReading,
    "chambers",
    "chamber",
    "chamber_id",
    "recorded_date DESC, id DESC",
)


def unacknowledged_alerts(store: Store, *, severity: str | None = None) -> list[dict[str, object]]:
    """Warning/critical readings nobody has acknowledged yet."""
    wanted = validation.optional_choice("severity", severity, declarations.ALERT_SEVERITIES)
    return store.query_dicts(
        "SELECT r.id AS reading_id, ch.code AS chamber_code,"
        " r.recorded_date AS recorded_date, r.temperature_c AS temperature_c,"
        " r.relative_humidity AS relative_humidity, r.severity AS severity,"
        " ch.temperature_c AS setpoint_temperature_c,"
        " ch.relative_humidity AS setpoint_relative_humidity"
        " FROM chamber_readings AS r JOIN chambers AS ch ON ch.id = r.chamber_id"
        " WHERE r.severity != 'ok'"
        " AND (? IS NULL OR r.severity = ?)"
        " AND NOT EXISTS (SELECT 1 FROM alert_acknowledgements AS ack"
        "  WHERE ack.reading_id = r.id)"
        " ORDER BY CASE r.severity WHEN 'critical' THEN 0 ELSE 1 END,"
        "  r.recorded_date, ch.code",
        (wanted, wanted),
    )


def acknowledge_alert(
    store: Store,
    reading_id: int,
    *,
    acknowledged_date: str,
    acknowledged_by: str,
    action_taken: str,
    today: datetime.date | None = None,
) -> AlertAcknowledgement:
    acknowledged = validation.parse_past_date("acknowledged_date", acknowledged_date, today)
    with store.transaction():
        reading = get_reading(store, reading_id)
        if reading.severity == "ok":
            raise RuleRefusedError(f"reading {reading_id} is within setpoint bands; no alert")
        if acknowledged < reading.recorded_date:
            raise ValidationError(
                f"acknowledged_date {acknowledged} predates reading {reading.recorded_date}"
            )
        existing = store.fetch_one(
            "SELECT id FROM alert_acknowledgements WHERE reading_id = ?", (reading_id,)
        )
        if existing is not None:
            raise ConflictError(f"reading {reading_id} is already acknowledged")
        ack_id = store.insert(
            "alert_acknowledgements",
            {
                "reading_id": reading_id,
                "acknowledged_date": acknowledged.isoformat(),
                "acknowledged_by": validation.require_text(
                    "acknowledged_by", acknowledged_by, max_length=120
                ),
                "action_taken": validation.require_text(
                    "action_taken", action_taken, max_length=500
                ),
            },
        )
        store.audit("monitoring.acknowledge", "chamber_reading", reading_id, action_taken.strip())
    return store.record(
        "alert_acknowledgements", "alert acknowledgement", AlertAcknowledgement, ack_id
    )


def chamber_health(
    store: Store, chamber_id: int, *, days: int = 90, today: datetime.date | None = None
) -> dict[str, object]:
    """Recent condition summary for one chamber, aggregated in SQL."""
    window = validation.require_int("days", days, minimum=1, maximum=3650)
    effective = validation.resolve_today(today)
    since = effective - datetime.timedelta(days=window)
    chamber = get_chamber(store, chamber_id)
    row = store.fetch_one(
        "SELECT COUNT(*) AS readings,"
        " SUM(CASE WHEN severity = 'ok' THEN 1 ELSE 0 END) AS in_spec,"
        " SUM(CASE WHEN severity = 'warning' THEN 1 ELSE 0 END) AS warnings,"
        " SUM(CASE WHEN severity = 'critical' THEN 1 ELSE 0 END) AS criticals,"
        " AVG(temperature_c) AS mean_temp, MIN(temperature_c) AS min_temp,"
        " MAX(temperature_c) AS max_temp, AVG(relative_humidity) AS mean_rh,"
        " MAX(recorded_date) AS latest"
        " FROM chamber_readings WHERE chamber_id = ? AND recorded_date >= ?",
        (chamber_id, since.isoformat()),
    )
    readings = int(row["readings"]) if row is not None else 0
    in_spec = int(row["in_spec"] or 0) if row is not None else 0
    latest = str(row["latest"]) if row is not None and row["latest"] else None
    return {
        "chamber_code": chamber.code,
        "chamber_type": chamber.chamber_type,
        "setpoint_temperature_c": chamber.temperature_c,
        "setpoint_relative_humidity": chamber.relative_humidity,
        "window_days": window,
        "readings": readings,
        "in_spec_percent": round(100.0 * in_spec / readings, 1) if readings else None,
        "warnings": int(row["warnings"] or 0) if row is not None else 0,
        "criticals": int(row["criticals"] or 0) if row is not None else 0,
        "mean_temperature_c": (
            round(float(row["mean_temp"]), 2)
            if row is not None and row["mean_temp"] is not None
            else None
        ),
        "temperature_range_c": (
            [float(row["min_temp"]), float(row["max_temp"])]
            if row is not None and row["min_temp"] is not None
            else None
        ),
        "mean_relative_humidity": (
            round(float(row["mean_rh"]), 2)
            if row is not None and row["mean_rh"] is not None
            else None
        ),
        "latest_reading_date": latest,
        "days_since_latest": (
            (effective - datetime.date.fromisoformat(latest)).days if latest else None
        ),
    }


def stale_chambers(
    store: Store, *, interval_days: int = 7, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Operational chambers with no reading inside the interval."""
    interval = validation.require_int("interval_days", interval_days, minimum=1, maximum=365)
    effective = validation.resolve_today(today)
    cutoff = effective - datetime.timedelta(days=interval)
    return store.query_dicts(
        "SELECT ch.code AS chamber_code, ch.chamber_type AS chamber_type,"
        " MAX(r.recorded_date) AS latest_reading_date,"
        " CAST(julianday(?) - julianday(MAX(r.recorded_date)) AS INTEGER)"
        "  AS days_since_latest"
        " FROM chambers AS ch"
        " LEFT JOIN chamber_readings AS r ON r.chamber_id = ch.id"
        " WHERE ch.status = 'operational'"
        " GROUP BY ch.id, ch.code, ch.chamber_type"
        " HAVING latest_reading_date IS NULL OR latest_reading_date <= ?"
        " ORDER BY latest_reading_date, ch.code",
        (effective.isoformat(), cutoff.isoformat()),
    )


def excursion_streaks(store: Store, chamber_id: int) -> dict[str, object]:
    """Longest run of consecutive non-ok readings for one chamber.

    Readings are daily by design (one per chamber per day), so a
    streak is a count of successive recorded days out of band --
    the difference between a door left open and a failing plant.
    """
    chamber = get_chamber(store, chamber_id)
    rows = store.fetch_all(
        "SELECT recorded_date, severity FROM chamber_readings"
        " WHERE chamber_id = ? ORDER BY recorded_date, id",
        (chamber_id,),
    )
    longest = current = 0
    longest_start: str | None = None
    current_start: str | None = None
    for row in rows:
        if str(row["severity"]) == "ok":
            current, current_start = 0, None
            continue
        if current == 0:
            current_start = str(row["recorded_date"])
        current += 1
        if current > longest:
            longest, longest_start = current, current_start
    return {
        "chamber_code": chamber.code,
        "readings": len(rows),
        "longest_excursion_days": longest,
        "longest_excursion_start": longest_start,
        "current_excursion_days": current,
    }
