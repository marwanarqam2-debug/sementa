"""Pollination analysis: flowering horizon, seed-set pace, colony load.

Reports queue the assignments demanding action today; analysis
reads the season's shape -- when open flowering windows close,
how seed set accumulates by flowering year, which species carry
the completed work, and which colonies are overloaded or idle.
"""

import datetime

from sementa import declarations, pollination, validation
from sementa.store import Store


def _record_completion(
    entry: dict[str, object], assignment: pollination.PollinationAssignment
) -> None:
    """Count one assignment into a trend or species entry."""
    validation.bump(entry, "assignments")
    if assignment.status == "completed":
        validation.bump(entry, "completed")
        if assignment.seed_set_percent is not None:
            validation.add_float(entry, "seed_set_total", assignment.seed_set_percent)
            validation.bump(entry, "seed_set_count")


def flowering_horizon(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open assignments grouped by the month flowering ends."""
    as_of = validation.resolve_today(today)
    months: dict[str, dict[str, object]] = {}
    for assignment in pollination.list_assignments(store, limit=10000):
        if not assignment.open:
            continue
        if assignment.flowering_end < as_of:
            key = "overdue"
        else:
            key = f"{assignment.flowering_end.year}-{assignment.flowering_end.month:02d}"
        entry = months.setdefault(key, {"period": key, "assignments": 0, "codes": []})
        validation.bump(entry, "assignments")
        codes = entry["codes"]
        if isinstance(codes, list):
            codes.append(assignment.code)
    order = {"overdue": ""}
    return [months[key] for key in sorted(months, key=lambda k: order.get(k, k))]


def seed_set_trend(store: Store) -> list[dict[str, object]]:
    """Completed assignments and seed set by flowering year."""
    years: dict[int, dict[str, object]] = {}
    for assignment in pollination.list_assignments(store, limit=10000):
        entry = years.setdefault(
            assignment.flowering_start.year,
            {
                "year": assignment.flowering_start.year,
                "assignments": 0,
                "completed": 0,
                "cancelled": 0,
                "seed_set_total": 0.0,
                "seed_set_count": 0,
                "low_seed_set": 0,
            },
        )
        _record_completion(entry, assignment)
        if (
            assignment.status == "completed"
            and assignment.seed_set_percent is not None
            and assignment.seed_set_percent < declarations.POLLINATION_LOW_SEED_SET_PERCENT
        ):
            validation.bump(entry, "low_seed_set")
        if assignment.status == "cancelled":
            validation.bump(entry, "cancelled")
    rows: list[dict[str, object]] = []
    for year in sorted(years):
        entry = years[year]
        count = int(str(entry.pop("seed_set_count")))
        total = float(str(entry.pop("seed_set_total")))
        entry["average_seed_set_percent"] = round(total / count, 1) if count else None
        rows.append(entry)
    return rows


def species_performance(store: Store) -> list[dict[str, object]]:
    """Completed work and seed set ranked by pollinator species."""
    colonies = {c.id: c for c in pollination.list_colonies(store, limit=10000)}
    species: dict[str, dict[str, object]] = {}
    for colony in colonies.values():
        entry = species.setdefault(
            colony.species,
            {
                "species": colony.species,
                "colonies": 0,
                "live_colonies": 0,
                "assignments": 0,
                "completed": 0,
                "seed_set_total": 0.0,
                "seed_set_count": 0,
            },
        )
        validation.bump(entry, "colonies")
        if colony.status in declarations.POLLINATOR_LIVE_COLONY_STATUSES:
            validation.bump(entry, "live_colonies")
    for assignment in pollination.list_assignments(store, limit=10000):
        owner = colonies.get(assignment.colony_id)
        if owner is None:
            continue
        _record_completion(species[owner.species], assignment)
    rows: list[dict[str, object]] = []
    for entry in species.values():
        count = int(str(entry.pop("seed_set_count")))
        total = float(str(entry.pop("seed_set_total")))
        entry["average_seed_set_percent"] = round(total / count, 1) if count else None
        rows.append(entry)
    return sorted(
        rows,
        key=lambda r: (
            -(
                float(str(r["average_seed_set_percent"]))
                if r["average_seed_set_percent"] is not None
                else -1.0
            ),
            str(r["species"]),
        ),
    )


def colony_load(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live colonies ranked by open assignments against strength."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for colony in pollination.list_colonies(store, limit=10000):
        if colony.status not in declarations.POLLINATOR_LIVE_COLONY_STATUSES:
            continue
        assignments = pollination.colony_assignments(store, colony.id)
        open_rows = [row for row in assignments if row.open]
        rows.append(
            {
                "code": colony.code,
                "species": colony.species,
                "strength": colony.strength,
                "status": colony.status,
                "open_assignments": len(open_rows),
                "overdue_assignments": sum(1 for row in open_rows if row.flowering_end < as_of),
                "next_flowering_end": min(
                    (row.flowering_end.isoformat() for row in open_rows), default=None
                ),
                "idle": not open_rows,
            }
        )
    return sorted(
        rows,
        key=lambda r: (
            -int(str(r["overdue_assignments"])),
            -int(str(r["open_assignments"])),
            declarations.POLLINATOR_STRENGTH_RANK[str(r["strength"])],
            str(r["code"]),
        ),
    )


__all__ = ["colony_load", "flowering_horizon", "seed_set_trend", "species_performance"]
