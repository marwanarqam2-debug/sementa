"""Drying analysis: trends, forecasts, and room exposure.

Reports state where batches stand; analysis estimates where they
are heading. A least-squares line through a batch's readings
gives a drying slope and, when the slope falls, a forecast date
for reaching target -- the number that decides whether to wait,
swap silica, or move the batch to a better room. Forecasts are
labelled with the reading count behind them, because a line
through two points is arithmetic, not knowledge.

Humidity exposure reads the other half of each reading: a batch
can dry on schedule inside a room whose humidity excursions
explain why its neighbour stalled. Season summaries close the
loop yearly, so method choices next harvest rest on this
harvest's evidence.
"""

import datetime

from sementa import declarations, drying, validation
from sementa.store import Store


def _regression(points: list[tuple[float, float]]) -> tuple[float, float] | None:
    """Least-squares slope and intercept, or None without spread."""
    if len(points) < 2:
        return None
    mean_x = sum(point[0] for point in points) / len(points)
    mean_y = sum(point[1] for point in points) / len(points)
    spread = sum((point[0] - mean_x) ** 2 for point in points)
    if spread == 0:
        return None
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / spread
    return slope, mean_y - slope * mean_x


def moisture_trend(store: Store, batch_id: int) -> dict[str, object]:
    """One batch's drying slope, forecast, and honest confidence."""
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    points = [
        (float((reading.reading_date - batch.started_date).days), reading.moisture_percent)
        for reading in readings
    ]
    fitted = _regression(points)
    slope = round(fitted[0], 4) if fitted else None
    forecast_date: str | None = None
    days_to_target: float | None = None
    if fitted and fitted[0] < 0 and readings:
        _latest_day, latest_moisture = points[-1]
        remaining = latest_moisture - batch.target_moisture_percent
        days_to_target = round(max(0.0, remaining / -fitted[0]), 1)
        forecast = readings[-1].reading_date + datetime.timedelta(days=days_to_target)
        forecast_date = forecast.isoformat()
    if slope is None:
        classification = "unmeasured" if not readings else "single_reading"
    elif slope >= 0:
        classification = "rising"
    elif slope > -0.05:
        classification = "stalled"
    elif slope > -0.2:
        classification = "steady"
    else:
        classification = "fast"
    return {
        "batch_code": batch.code,
        "status": batch.status,
        "reading_count": len(readings),
        "slope_points_per_day": slope,
        "classification": classification,
        "target_moisture_percent": batch.target_moisture_percent,
        "latest_moisture_percent": readings[-1].moisture_percent if readings else None,
        "forecast_days_to_target": days_to_target,
        "forecast_date": forecast_date,
        "confidence": "low" if len(readings) < 4 else "moderate" if len(readings) < 7 else "good",
    }


def forecast_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active batches by forecast, rising and stalled first."""
    as_of = validation.resolve_today(today)
    rows = []
    for batch in drying.active_batches(store):
        trend = moisture_trend(store, batch.id)
        trend["age_days"] = (as_of - batch.started_date).days
        trend["method"] = batch.method
        rows.append(trend)
    order = {
        "rising": 0,
        "stalled": 1,
        "unmeasured": 2,
        "single_reading": 3,
        "steady": 4,
        "fast": 5,
    }
    rows.sort(
        key=lambda row: (
            order.get(str(row["classification"]), 9),
            str(row["forecast_date"] or "9999-12-31"),
            str(row["batch_code"]),
        )
    )
    return rows


def humidity_exposure(store: Store, batch_id: int) -> dict[str, object]:
    """Room conditions a batch actually dried in, excursions counted."""
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    if not readings:
        return {
            "batch_code": batch.code,
            "reading_count": 0,
            "average_relative_humidity_percent": None,
            "average_temperature_c": None,
            "humidity_excursions": 0,
            "warmest_reading_c": None,
        }
    humidities = [reading.relative_humidity_percent for reading in readings]
    temperatures = [reading.temperature_c for reading in readings]
    return {
        "batch_code": batch.code,
        "reading_count": len(readings),
        "average_relative_humidity_percent": round(sum(humidities) / len(humidities), 1),
        "average_temperature_c": round(sum(temperatures) / len(temperatures), 1),
        "humidity_excursions": sum(1 for value in humidities if value > 60.0),
        "warmest_reading_c": max(temperatures),
    }


def season_summary(store: Store, *, year: int) -> dict[str, object]:
    """One season's drying record by method and outcome."""
    checked = validation.require_int("year", year, minimum=1900, maximum=2200)
    batches = [
        batch
        for batch in drying.list_batches(store, limit=10000)
        if batch.started_date.year == checked
    ]
    by_method: dict[str, dict[str, object]] = {}
    for method in declarations.DRYING_METHODS:
        own = [batch for batch in batches if batch.method == method]
        released = [batch for batch in own if batch.status == "released"]
        durations = [batch.days_to_release or 0 for batch in released]
        by_method[method] = {
            "batches": len(own),
            "released": len(released),
            "failed": sum(1 for batch in own if batch.status == "failed"),
            "average_days_to_release": (
                round(sum(durations) / len(durations), 1) if durations else None
            ),
        }
    return {
        "year": checked,
        "batches": len(batches),
        "released": sum(1 for batch in batches if batch.status == "released"),
        "failed": sum(1 for batch in batches if batch.status == "failed"),
        "cancelled": sum(1 for batch in batches if batch.status == "cancelled"),
        "active": sum(1 for batch in batches if batch.active),
        "by_method": by_method,
    }


__all__ = ["forecast_queue", "humidity_exposure", "moisture_trend", "season_summary"]
