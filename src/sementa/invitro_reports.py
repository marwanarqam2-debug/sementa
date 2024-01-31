"""In-vitro reports: overdue transfers, losses, and living coverage.

A culture collection fails quietly: vessels age past their
transfer date, contamination creeps up on one medium, and
recalcitrant accessions that should be alive in vitro exist only
as paperwork. These reports make each failure visible while it
is still cheap to fix -- a transfer, a protocol change, or a new
initiation from field material.

Reading the reports together:

- Overdue lines are today's bench list, oldest first.
- Contamination by medium separates protocol problems from
  accession problems; one bad batch is not a trend.
- Multiplication rates forecast vessel demand and bench space
  for the next transfer round.
- Coverage names recalcitrant accessions with no living line,
  which is the collection's uninsured risk.
- Acclimatisation survival by location shows which greenhouse
  conditions actually harden plantlets.
- Ageing lines that never establish are candidates for protocol
  review or honest discard.
- Forecasts assume recent multiplication rates hold; a line
  whose rate is falling will miss its projection and should be
  reviewed before bench space is promised against it.
- Coverage percentages hide which accessions are uncovered; the
  uncovered list is the actionable form of the same number.
- Survival by location only compares fairly when batches are
  similar sizes and seasons; small batches swing wildly.
- Contamination percentages need vessel denominators, because
  one contaminated vessel in four is a different signal from
  twenty-five in a hundred.
- Explant loss shares guide where to take tissue next season,
  especially for species with several workable explants.
- The dashboard's healthy flag is an attention summary, not a
  quality certificate; a green dashboard with thin coverage is
  still a collection at risk.
- Overdue urgency escalates past the grace days because vigour
  loss and contamination compound together.
- Reports read the ledger as recorded; unrecorded transfers
  make lines look overdue and rates look impossible.
"""

import datetime
from collections import Counter, defaultdict

from sementa import declarations, invitro, validation
from sementa.store import Store


def _line_row(line: invitro.CultureLine, **extra: object) -> dict[str, object]:
    return {
        "line_code": line.code,
        "accession_id": line.accession_id,
        "status": line.status,
        "vessel_count": line.vessel_count,
        **extra,
    }


def overdue_lines(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Growing lines past their subculture date, most overdue first."""
    as_of = validation.resolve_today(today)
    rows = []
    for line in invitro.list_lines(store, limit=10000):
        overdue = line.days_overdue(as_of)
        if overdue <= 0:
            continue
        rows.append(
            {
                "line_code": line.code,
                "accession_id": line.accession_id,
                "status": line.status,
                "vessel_count": line.vessel_count,
                "subculture_due": line.due_date.isoformat(),
                "days_overdue": overdue,
                "urgency": (
                    "critical" if overdue > declarations.INVITRO_SUBCULTURE_OVERDUE_DAYS else "due"
                ),
            }
        )
    rows.sort(key=lambda row: -int(str(row["days_overdue"])))
    return rows


def contamination_by_medium(store: Store) -> list[dict[str, object]]:
    """Contaminated share of vessels transferred, grouped by medium."""
    rows = store.query_dicts(
        "SELECT l.medium AS medium, COUNT(*) AS transfers,"
        " SUM(e.vessels_before) AS vessels,"
        " SUM(e.contaminated_vessels) AS contaminated"
        " FROM subculture_events AS e"
        " JOIN culture_lines AS l ON l.id = e.line_id"
        " GROUP BY l.medium ORDER BY contaminated DESC, l.medium"
    )
    result = []
    for row in rows:
        vessels = int(str(row["vessels"] or 0))
        contaminated = int(str(row["contaminated"] or 0))
        result.append(
            {
                "medium": row["medium"],
                "transfers": int(str(row["transfers"])),
                "vessels": vessels,
                "contaminated": contaminated,
                "contamination_percent": (
                    round(100.0 * contaminated / vessels, 1) if vessels else None
                ),
            }
        )
    return result


def contamination_by_explant(store: Store) -> list[dict[str, object]]:
    """Line loss share by explant type: which starting tissue survives."""
    rows = store.query_dicts(
        "SELECT explant, COUNT(*) AS lines,"
        " SUM(status IN ('contaminated','discarded')) AS lost,"
        " SUM(status = 'established') AS established"
        " FROM culture_lines GROUP BY explant ORDER BY lines DESC, explant"
    )
    return [
        {
            "explant": row["explant"],
            "lines": int(str(row["lines"])),
            "lost": int(str(row["lost"] or 0)),
            "established": int(str(row["established"] or 0)),
            "loss_percent": round(100.0 * int(str(row["lost"] or 0)) / int(str(row["lines"])), 1),
        }
        for row in rows
    ]


def multiplication_forecast(store: Store, *, rounds: int = 3) -> list[dict[str, object]]:
    """Projected vessel counts if recent multiplication rates hold."""
    checked = validation.require_int("rounds", rounds, minimum=1, maximum=12)
    forecast = []
    for line in invitro.list_lines(store, limit=10000):
        if line.status not in ("multiplying", "rooting"):
            continue
        events = invitro.list_subcultures(store, line.id)
        rates = [event.multiplication_rate for event in events if event.vessels_after]
        rate = round(sum(rates) / len(rates), 2) if rates else 1.0
        projected = float(line.vessel_count)
        for _ in range(checked):
            projected *= rate
        forecast.append(
            {
                "line_code": line.code,
                "vessels_now": line.vessel_count,
                "mean_rate": rate,
                "rounds": checked,
                "projected_vessels": round(projected),
                "basis": "observed transfers" if rates else "no transfers yet; flat",
            }
        )
    forecast.sort(key=lambda row: -int(str(row["projected_vessels"])))
    return forecast


def living_coverage(store: Store) -> dict[str, object]:
    """Recalcitrant accessions with and without a living culture line."""
    rows = store.query_dicts(
        "SELECT t.storage_behaviour AS behaviour,"
        " COUNT(DISTINCT a.id) AS accessions,"
        " COUNT(DISTINCT CASE WHEN l.status IN"
        "   ('initiated','multiplying','rooting','acclimatising','established')"
        "   THEN a.id END) AS covered"
        " FROM accessions AS a JOIN taxa AS t ON t.id = a.taxon_id"
        " LEFT JOIN culture_lines AS l ON l.accession_id = a.id"
        " WHERE a.status = 'active'"
        " AND t.storage_behaviour IN ('recalcitrant', 'intermediate')"
        " GROUP BY t.storage_behaviour ORDER BY t.storage_behaviour"
    )
    groups = []
    for row in rows:
        accessions = int(str(row["accessions"]))
        covered = int(str(row["covered"]))
        groups.append(
            {
                "storage_behaviour": row["behaviour"],
                "accessions": accessions,
                "with_living_line": covered,
                "uncovered": accessions - covered,
                "coverage_percent": (
                    round(100.0 * covered / accessions, 1) if accessions else None
                ),
            }
        )
    total = sum(int(str(row["accessions"])) for row in groups)
    covered_total = sum(int(str(row["with_living_line"])) for row in groups)
    return {
        "recalcitrant_accessions": total,
        "with_living_line": covered_total,
        "uncovered": total - covered_total,
        "coverage_percent": (round(100.0 * covered_total / total, 1) if total else None),
        "groups": groups,
    }


def uncovered_accessions(store: Store, *, limit: int = 100) -> list[dict[str, object]]:
    """Active recalcitrant accessions with no living line, by number."""
    checked = validation.require_int("limit", limit, minimum=1, maximum=10000)
    return store.query_dicts(
        "SELECT a.id AS accession_id, a.number AS accession_number,"
        " t.genus AS genus, t.species AS species,"
        " t.storage_behaviour AS storage_behaviour"
        " FROM accessions AS a JOIN taxa AS t ON t.id = a.taxon_id"
        " WHERE a.status = 'active'"
        " AND t.storage_behaviour IN ('recalcitrant', 'intermediate')"
        " AND NOT EXISTS (SELECT 1 FROM culture_lines AS l"
        "   WHERE l.accession_id = a.id AND l.status IN"
        "   ('initiated','multiplying','rooting','acclimatising','established'))"
        " ORDER BY a.number LIMIT ?",
        (checked,),
    )


def survival_by_location(store: Store) -> list[dict[str, object]]:
    """Acclimatisation survival grouped by greenhouse location."""
    totals: dict[str, Counter[str]] = defaultdict(Counter)
    for line in invitro.list_lines(store, limit=10000):
        for batch in invitro.list_batches(store, line.id):
            if batch.status != "completed":
                continue
            totals[batch.location or "unrecorded"]["moved"] += batch.plantlets_moved
            totals[batch.location or "unrecorded"]["survived"] += batch.plantlets_survived or 0
    return [
        {
            "location": location,
            "plantlets_moved": counts["moved"],
            "plantlets_survived": counts["survived"],
            "survival_percent": round(100.0 * counts["survived"] / counts["moved"], 1),
        }
        for location, counts in sorted(totals.items())
    ]


def ageing_lines(
    store: Store, *, minimum_days: int = 180, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Lines alive a long time without establishing, oldest first."""
    floor = validation.require_int("minimum_days", minimum_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    rows = []
    for line in invitro.list_lines(store, limit=10000):
        if not line.alive:
            continue
        age = (as_of - line.initiated_date).days
        if age < floor:
            continue
        rows.append(_line_row(line, age_days=age, reading="review protocol or discard honestly"))
    rows.sort(key=lambda row: -int(str(row["age_days"])))
    return rows


def invitro_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Culture-room health: overdue transfers, losses, coverage."""
    as_of = validation.resolve_today(today)
    overdue = overdue_lines(store, today=as_of)
    critical = [row for row in overdue if row["urgency"] == "critical"]
    coverage = living_coverage(store)
    return validation.checked_dashboard(
        (len(critical), "{n} culture line(s) critically overdue for subculture"),
        (len(overdue), "{n} culture line(s) overdue for subculture"),
        (
            int(str(coverage["uncovered"])),
            "{n} recalcitrant accession(s) without a living line",
        ),
        (
            store.count("acclimatisation_batches", "status = 'in_progress'"),
            "{n} acclimatisation batch(es) awaiting survival count",
        ),
        as_of=as_of.isoformat(),
        lines=store.count("culture_lines"),
        lines_by_status=store.grouped_counts("culture_lines", "status"),
        vessels_held=int(
            str(
                store.query_dicts(
                    "SELECT COALESCE(SUM(vessel_count), 0) AS n FROM culture_lines"
                    " WHERE status IN ('initiated','multiplying','rooting')"
                )[0]["n"]
            )
        ),
        subculture_events=store.count("subculture_events"),
        coverage=coverage,
        overdue_lines=overdue,
    )
