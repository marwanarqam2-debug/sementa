"""Drying reports: stalled sessions, method performance, release queue.

The core records sessions and readings; these reports read them
as room management. Three questions dominate. Which batches are
stuck -- drying past the stale ceiling or unmeasured inside the
reading window, because silica exhausts silently. Which methods
actually deliver -- days to release and moisture shed per method,
with failures stated beside releases. And what can leave the
room today -- equilibrated batches awaiting release, oldest
proof first, since proved seed sitting in a humid room is risk
without benefit.

Reading the numbers honestly:

- Stalled counts active batches only; a released batch's long
  session is history for the method table, not an alarm.
- Method averages divide by released batches, with failed and
  cancelled counts beside them. A fast method that spoils a
  third of its batches must not win on speed alone.
- Drying rate is moisture points per day between first and last
  reading; a batch measured once has no rate, stated as None
  rather than invented from the initial value.
- Above-target queue lists active batches whose latest reading
  still exceeds target, worst excess first: those rooms need
  intervention, not more calendar.
"""

import datetime

from sementa import declarations, drying, validation
from sementa.store import Store


def _batch_rows(store: Store) -> list[dict[str, object]]:
    """Every batch with its lot code and latest reading joined in."""
    return store.query_dicts(
        "SELECT b.id AS batch_id, b.code AS code, b.lot_id AS lot_id,"
        " l.code AS lot_code, b.method AS method, b.operator AS operator,"
        " b.target_moisture_percent AS target_moisture_percent,"
        " b.initial_moisture_percent AS initial_moisture_percent,"
        " b.started_date AS started_date, b.status AS status,"
        " b.released_date AS released_date,"
        " b.final_moisture_percent AS final_moisture_percent,"
        " (SELECT COUNT(*) FROM moisture_readings r WHERE r.batch_id = b.id)"
        " AS reading_count,"
        " (SELECT r.moisture_percent FROM moisture_readings r"
        " WHERE r.batch_id = b.id ORDER BY r.reading_date DESC, r.id DESC"
        " LIMIT 1) AS latest_moisture_percent,"
        " (SELECT MAX(r.reading_date) FROM moisture_readings r"
        " WHERE r.batch_id = b.id) AS latest_reading_date"
        " FROM drying_batches AS b JOIN seed_lots AS l ON l.id = b.lot_id",
        (),
    )


def _decorate(row: dict[str, object], as_of: datetime.date) -> dict[str, object]:
    """Age and excess arithmetic every batch row carries, once here."""
    started = datetime.date.fromisoformat(str(row["started_date"]))
    row["age_days"] = (as_of - started).days
    latest_date = row["latest_reading_date"]
    row["days_since_reading"] = (
        (as_of - datetime.date.fromisoformat(str(latest_date))).days
        if latest_date
        else row["age_days"]
    )
    latest = row["latest_moisture_percent"]
    row["excess_points"] = (
        round(float(str(latest)) - float(str(row["target_moisture_percent"])), 3)
        if latest is not None
        else None
    )
    return row


def _active_rows(store: Store, as_of: datetime.date) -> list[dict[str, object]]:
    """Active batches decorated, oldest session first."""
    rows = [
        _decorate(row, as_of)
        for row in _batch_rows(store)
        if row["status"] in declarations.DRYING_ACTIVE_STATUSES
    ]
    rows.sort(key=lambda row: (str(row["started_date"]), str(row["code"])))
    return rows


def stalled_batches(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active batches drying too long or unmeasured too long.

    Either signal alone stalls: a young batch nobody has measured
    in a week is as forgotten as an old one measured yesterday.
    """
    as_of = validation.resolve_today(today)
    return [
        row
        for row in _active_rows(store, as_of)
        if int(str(row["age_days"])) > declarations.DRYING_STALE_DAYS
        or int(str(row["days_since_reading"])) > declarations.DRYING_READING_STALE_DAYS
    ]


def above_target_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active batches still reading over target, worst excess first."""
    as_of = validation.resolve_today(today)
    rows = [
        row
        for row in _active_rows(store, as_of)
        if row["excess_points"] is not None and float(str(row["excess_points"])) > 0
    ]
    rows.sort(key=lambda row: (-float(str(row["excess_points"])), str(row["code"])))
    return rows


def release_ready_queue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Equilibrated batches awaiting release, oldest proof first."""
    as_of = validation.resolve_today(today)
    rows = [row for row in _active_rows(store, as_of) if row["status"] == "equilibrated"]
    rows.sort(key=lambda row: (str(row["latest_reading_date"] or ""), str(row["code"])))
    return rows


def method_performance(store: Store) -> list[dict[str, object]]:
    """Each method's record: speed, moisture shed, failures stated."""
    rows: list[dict[str, object]] = []
    for method in declarations.DRYING_METHODS:
        batches = drying.list_batches(store, method=method, limit=10000)
        released = [batch for batch in batches if batch.status == "released"]
        durations = [batch.days_to_release or 0 for batch in released]
        shed = [
            batch.initial_moisture_percent - (batch.final_moisture_percent or 0.0)
            for batch in released
        ]
        rows.append(
            {
                "method": method,
                "batches": len(batches),
                "active": sum(1 for batch in batches if batch.active),
                "released": len(released),
                "failed": sum(1 for batch in batches if batch.status == "failed"),
                "cancelled": sum(1 for batch in batches if batch.status == "cancelled"),
                "average_days_to_release": (
                    round(sum(durations) / len(durations), 1) if durations else None
                ),
                "average_moisture_shed": round(sum(shed) / len(shed), 2) if shed else None,
                "release_rate_percent": validation.percent(len(released), len(batches)),
            }
        )
    rows.sort(key=lambda row: (-int(str(row["batches"])), str(row["method"])))
    return rows


def operator_load(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Active sessions per operator, heaviest and stalest first."""
    as_of = validation.resolve_today(today)
    operators: dict[str, dict[str, object]] = {}
    for row in _active_rows(store, as_of):
        entry = operators.setdefault(
            str(row["operator"]),
            {
                "operator": row["operator"],
                "active": 0,
                "equilibrated": 0,
                "stalled": 0,
                "oldest_started": row["started_date"],
            },
        )
        entry["active"] = int(str(entry["active"])) + 1
        if row["status"] == "equilibrated":
            entry["equilibrated"] = int(str(entry["equilibrated"])) + 1
        if (
            int(str(row["age_days"])) > declarations.DRYING_STALE_DAYS
            or int(str(row["days_since_reading"])) > declarations.DRYING_READING_STALE_DAYS
        ):
            entry["stalled"] = int(str(entry["stalled"])) + 1
        if str(row["started_date"]) < str(entry["oldest_started"]):
            entry["oldest_started"] = row["started_date"]
    rows = list(operators.values())
    rows.sort(
        key=lambda row: (
            -int(str(row["stalled"])),
            -int(str(row["active"])),
            str(row["operator"]),
        )
    )
    return rows


def batch_summary(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One session whole: readings, rate, and what blocks release."""
    as_of = validation.resolve_today(today)
    batch = drying.get_batch(store, batch_id)
    readings = drying.batch_readings(store, batch_id)
    rate: float | None = None
    if len(readings) >= 2:
        span = (readings[-1].reading_date - readings[0].reading_date).days
        if span > 0:
            drop = readings[0].moisture_percent - readings[-1].moisture_percent
            rate = round(drop / span, 3)
    latest = readings[-1] if readings else None
    return {
        "batch": batch.as_dict(),
        "readings": [reading.as_dict() for reading in readings],
        "reading_count": len(readings),
        "latest_moisture_percent": latest.moisture_percent if latest else None,
        "excess_points": (
            round(latest.moisture_percent - batch.target_moisture_percent, 3) if latest else None
        ),
        "drying_rate_points_per_day": rate,
        "age_days": (as_of - batch.started_date).days,
        "equilibration_blockers": drying.equilibration_blockers(store, batch_id)
        if batch.status == "drying"
        else [],
    }


def drying_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The room reading: stalled, wet, and proved-but-unreleased.

    Health fails on stalled sessions and equilibrated seed left
    sitting, because both are known risk with a known remedy.
    Ordinary drying in progress is workload, stated plainly.
    """
    as_of = validation.resolve_today(today)
    stalled = stalled_batches(store, today=as_of)
    above = above_target_queue(store, today=as_of)
    ready = release_ready_queue(store, today=as_of)
    active = _active_rows(store, as_of)
    unmeasured = [row for row in active if int(str(row["reading_count"])) == 0]
    return validation.checked_dashboard(
        (len(stalled), "{n} drying batch(es) stalled past the stale ceiling"),
        (len(ready), "{n} equilibrated batch(es) awaiting release to storage"),
        (len(above), "{n} active batch(es) still reading over target moisture"),
        (len(unmeasured), "{n} active batch(es) with no moisture reading yet"),
        as_of=as_of.isoformat(),
        batches_by_status=store.grouped_counts("drying_batches", "status"),
        batches_by_method=store.grouped_counts("drying_batches", "method"),
        stalled_batches=stalled,
        above_target=above,
        release_ready=ready,
        method_performance=method_performance(store),
    )


__all__ = [
    "above_target_queue",
    "batch_summary",
    "drying_dashboard",
    "method_performance",
    "operator_load",
    "release_ready_queue",
    "stalled_batches",
]
