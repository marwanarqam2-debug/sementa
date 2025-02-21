"""Pollination reports: cages ending, colonies loaded, seed set.

The core module records colonies and assignments; these reports
read them back as season management. Three questions dominate.
What finishes soon or already should have -- assignments ending
inside the warning window, and active ones past flowering end
still awaiting visit counts, because seed set uncounted in the
week after flowering is seed set guessed at harvest. Which
colonies carry the work -- workload per colony, open windows
first, so the one strong bumble bee colony is not promised to
every cage. And what actually worked -- seed set averaged by
pollinator species and by crop over completed assignments,
the evidence next season's ordering should argue from.

Reading the numbers honestly:

- Overdue completion means active past flowering_end. Planned
  assignments past their window are a different failure -- the
  colony never went on -- and the dashboard names them apart.
- Seed-set averages divide by completed assignments only, with
  counts stated beside them. A species with one lucky cage at
  ninety percent is an anecdote wearing an average's clothes.
- The census names every species and status even at zero, so
  the grid's shape never changes between meetings.
- Workload includes colonies with no assignments: an idle
  strong colony beside an overloaded weak one is the finding.
"""

import datetime

from sementa import declarations, pollination, validation
from sementa.store import Store


def _assignment_rows(store: Store) -> list[dict[str, object]]:
    """Every assignment with colony and accession identity joined."""
    return store.query_dicts(
        "SELECT a.id AS assignment_id, a.code AS code,"
        " a.colony_id AS colony_id, c.code AS colony_code,"
        " c.species AS species, c.strength AS strength,"
        " c.status AS colony_status, a.accession_id AS accession_id,"
        " ac.number AS accession_number, a.crop_name AS crop_name,"
        " a.cage_code AS cage_code,"
        " a.flowering_start AS flowering_start,"
        " a.flowering_end AS flowering_end, a.status AS status,"
        " a.visits_observed AS visits_observed,"
        " a.seed_set_percent AS seed_set_percent"
        " FROM pollination_assignments AS a"
        " JOIN pollinator_colonies AS c ON c.id = a.colony_id"
        " JOIN accessions AS ac ON ac.id = a.accession_id",
        (),
    )


def _decorate(row: dict[str, object], as_of: datetime.date) -> dict[str, object]:
    """Date arithmetic every assignment row carries, computed once."""
    start = datetime.date.fromisoformat(str(row["flowering_start"]))
    end = datetime.date.fromisoformat(str(row["flowering_end"]))
    row["days_to_flowering_end"] = (end - as_of).days
    row["days_overdue"] = max(0, (as_of - end).days)
    row["flowering_days"] = (end - start).days + 1
    row["open"] = row["status"] in declarations.POLLINATION_OPEN_ASSIGNMENT_STATUSES
    return row


def colony_census(store: Store) -> dict[str, object]:
    """Colonies by species and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        species: dict.fromkeys(declarations.POLLINATOR_COLONY_STATUSES, 0)
        for species in declarations.POLLINATOR_SPECIES
    }
    strengths = dict.fromkeys(declarations.POLLINATOR_STRENGTHS, 0)
    for colony in pollination.list_colonies(store, limit=10000):
        grid[colony.species][colony.status] += 1
        if colony.status in ("installed", "active"):
            strengths[colony.strength] += 1
    species_rows = [
        {
            "species": species,
            **grid[species],
            "live_total": sum(
                grid[species][status] for status in declarations.POLLINATOR_LIVE_COLONY_STATUSES
            ),
            "total": sum(grid[species].values()),
        }
        for species in declarations.POLLINATOR_SPECIES
    ]
    return {
        "species": species_rows,
        "by_status": {
            status: sum(grid[species][status] for species in grid)
            for status in declarations.POLLINATOR_COLONY_STATUSES
        },
        "installed_or_active_by_strength": strengths,
    }


def ending_soon(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.POLLINATION_ENDING_SOON_DAYS,
) -> list[dict[str, object]]:
    """Open assignments whose flowering ends inside the window.

    This is the last cheap moment: count visits while insects
    still fly, decide whether the colony moves to its next
    cage or rests, and diary the seed-set count.
    """
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = [
        _decorate(row, as_of)
        for row in _assignment_rows(store)
        if row["status"] in declarations.POLLINATION_OPEN_ASSIGNMENT_STATUSES
    ]
    rows = [row for row in rows if 0 <= int(str(row["days_to_flowering_end"])) <= window]
    rows.sort(key=lambda row: (str(row["flowering_end"]), str(row["code"])))
    return rows


def overdue_assignments(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active assignments past flowering end, longest overdue first.

    The flowers have finished and completion -- visits and seed
    set -- is still owed. Every week of delay makes the visit
    count more memory than observation.
    """
    as_of = validation.resolve_today(today)
    rows = [_decorate(row, as_of) for row in _assignment_rows(store) if row["status"] == "active"]
    rows = [row for row in rows if int(str(row["days_overdue"])) > 0]
    rows.sort(key=lambda row: (-int(str(row["days_overdue"])), str(row["code"])))
    return rows


def missed_assignments(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Planned assignments whose flowering already ended unstarted.

    Distinct from overdue completion: nothing was pollinated
    under this plan, and the honest moves are cancel with the
    reason or explain the cage that went without insects.
    """
    as_of = validation.resolve_today(today)
    rows = [_decorate(row, as_of) for row in _assignment_rows(store) if row["status"] == "planned"]
    rows = [row for row in rows if int(str(row["days_overdue"])) > 0]
    rows.sort(key=lambda row: (str(row["flowering_end"]), str(row["code"])))
    return rows


def _seed_set_rows(store: Store, key: str, groups: tuple[str, ...]) -> list[dict[str, object]]:
    """Completed seed set averaged per group, counts stated."""
    buckets: dict[str, list[dict[str, object]]] = {group: [] for group in groups}
    for row in _assignment_rows(store):
        if row["status"] != "completed":
            continue
        buckets.setdefault(str(row[key]), []).append(row)
    rows: list[dict[str, object]] = []
    ordered = sorted(buckets, key=lambda name: (groups.index(name) if name in groups else 99, name))
    for group in ordered:
        done = buckets[group]
        seed_sets = [float(str(row["seed_set_percent"])) for row in done]
        visits = [int(str(row["visits_observed"])) for row in done]
        rows.append(
            {
                key: group,
                "completed": len(done),
                "average_seed_set_percent": round(sum(seed_sets) / len(seed_sets), 1)
                if seed_sets
                else None,
                "lowest_seed_set_percent": min(seed_sets) if seed_sets else None,
                "highest_seed_set_percent": max(seed_sets) if seed_sets else None,
                "average_visits_observed": round(sum(visits) / len(visits), 1) if visits else None,
                "low_seed_set": sum(
                    1
                    for value in seed_sets
                    if value < declarations.POLLINATION_LOW_SEED_SET_PERCENT
                ),
            }
        )
    return rows


def seed_set_by_species(store: Store) -> list[dict[str, object]]:
    """Seed set per pollinator species: next season's ordering evidence."""
    return _seed_set_rows(store, "species", declarations.POLLINATOR_SPECIES)


def seed_set_by_crop(store: Store) -> list[dict[str, object]]:
    """Seed set per crop, across whichever insects served it."""
    crops = tuple(sorted({str(row["crop_name"]) for row in _assignment_rows(store)}))
    return _seed_set_rows(store, "crop_name", crops)


def colony_workload(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Assignments per colony, heaviest open load first.

    Every colony appears, idle ones included, because the
    remedy for an overloaded weak colony is usually the strong
    colony nobody remembered to assign.
    """
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for colony in pollination.list_colonies(store, limit=10000):
        assignments = pollination.colony_assignments(store, colony.id)
        counts = pollination.assignments_by_status(store, colony.id)
        done = [row for row in assignments if row.status == "completed"]
        seed_sets = [
            float(row.seed_set_percent) for row in done if row.seed_set_percent is not None
        ]
        open_rows = [row for row in assignments if row.open]
        rows.append(
            {
                "colony_id": colony.id,
                "colony_code": colony.code,
                "species": colony.species,
                "strength": colony.strength,
                "status": colony.status,
                "location": colony.location,
                "assignments": len(assignments),
                **counts,
                "open_assignments": len(open_rows),
                "overdue_completions": sum(
                    1 for row in assignments if row.status == "active" and row.flowering_end < as_of
                ),
                "average_seed_set_percent": round(sum(seed_sets) / len(seed_sets), 1)
                if seed_sets
                else None,
                "next_flowering_end": min(
                    (row.flowering_end.isoformat() for row in open_rows), default=None
                ),
            }
        )
    rows.sort(
        key=lambda row: (
            -int(str(row["overdue_completions"])),
            -int(str(row["open_assignments"])),
            declarations.POLLINATOR_STRENGTH_RANK[str(row["strength"])],
            str(row["colony_code"]),
        )
    )
    return rows


def assignment_summary(
    store: Store, assignment_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One assignment whole: colony, accession, window, standing."""
    as_of = validation.resolve_today(today)
    assignment = pollination.get_assignment(store, assignment_id)
    colony = pollination.get_colony(store, assignment.colony_id)
    row = next(item for item in _assignment_rows(store) if item["assignment_id"] == assignment_id)
    return {
        "assignment": assignment.as_dict(),
        "colony": colony.as_dict(),
        "accession_number": row["accession_number"],
        "days_to_flowering_end": (assignment.flowering_end - as_of).days,
        "overdue_completion": assignment.status == "active" and assignment.flowering_end < as_of,
        "low_seed_set": assignment.seed_set_percent is not None
        and assignment.seed_set_percent < declarations.POLLINATION_LOW_SEED_SET_PERCENT,
    }


def colony_summary(
    store: Store, colony_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One colony whole: standing, assignments, seed-set record."""
    as_of = validation.resolve_today(today)
    colony = pollination.get_colony(store, colony_id)
    assignments = pollination.colony_assignments(store, colony_id)
    done = [row for row in assignments if row.status == "completed"]
    seed_sets = [float(row.seed_set_percent) for row in done if row.seed_set_percent is not None]
    return {
        "colony": colony.as_dict(),
        "assignments": [row.as_dict() for row in assignments],
        "assignments_by_status": pollination.assignments_by_status(store, colony_id),
        "open_assignments": sum(1 for row in assignments if row.open),
        "overdue_completions": sum(
            1 for row in assignments if row.status == "active" and row.flowering_end < as_of
        ),
        "average_seed_set_percent": round(sum(seed_sets) / len(seed_sets), 1)
        if seed_sets
        else None,
    }


def pollination_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: cages ending, counts owed, colonies weak.

    Health is unforgiving about active assignments past
    flowering uncompleted and planned windows already missed,
    because both are seed set being lost or invented later.
    Ordinary open work is workload, stated without crying wolf.
    """
    as_of = validation.resolve_today(today)
    overdue = overdue_assignments(store, today=as_of)
    missed = missed_assignments(store, today=as_of)
    soon = ending_soon(store, today=as_of)
    weak = [
        colony.as_dict()
        for colony in pollination.list_colonies(store, strength="weak", limit=10000)
        if colony.status in ("installed", "active")
    ]
    stranded = [
        row
        for row in (_decorate(item, as_of) for item in _assignment_rows(store))
        if row["open"] and row["colony_status"] in declarations.POLLINATOR_TERMINAL_COLONY_STATUSES
    ]
    low = [
        row
        for row in _assignment_rows(store)
        if row["status"] == "completed"
        and float(str(row["seed_set_percent"])) < declarations.POLLINATION_LOW_SEED_SET_PERCENT
    ]
    return validation.checked_dashboard(
        (len(overdue), "{n} active assignment(s) past flowering awaiting completion"),
        (len(missed), "{n} planned assignment(s) missed their flowering window"),
        (
            len(soon),
            "{n} assignment(s) ending within" f" {declarations.POLLINATION_ENDING_SOON_DAYS} days",
        ),
        (len(weak), "{n} installed or active colony(ies) inspected weak"),
        (len(stranded), "{n} open assignment(s) held by removed or dead colonies"),
        (len(low), "{n} completed assignment(s) below the low seed-set line"),
        as_of=as_of.isoformat(),
        colonies_by_status=store.grouped_counts("pollinator_colonies", "status"),
        assignments_by_status=store.grouped_counts("pollination_assignments", "status"),
        census=colony_census(store),
        overdue_assignments=overdue,
        missed_assignments=missed,
        ending_soon=soon,
        weak_colonies=weak,
        stranded_assignments=stranded,
        seed_set_by_species=seed_set_by_species(store),
        workload=colony_workload(store, today=as_of),
    )


__all__ = [
    "assignment_summary",
    "colony_census",
    "colony_summary",
    "colony_workload",
    "ending_soon",
    "missed_assignments",
    "overdue_assignments",
    "pollination_dashboard",
    "seed_set_by_crop",
    "seed_set_by_species",
]
