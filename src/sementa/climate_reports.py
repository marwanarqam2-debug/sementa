"""Climate screening reports: rankings, repeatability, blind spots.

The run register answers what was screened; these reports answer
what the collection knows -- which accessions bear each stress
best against their controls, whether a second run agrees with the
first, and where an accession's origin climate says a stress
matters that nobody has ever screened it for.
"""

import datetime
import statistics
from collections import defaultdict

from sementa import climate, declarations, validation
from sementa.accessions import get_accession
from sementa.lots import get_lot
from sementa.store import Store

# Origin evidence that a stress is worth screening for, read off
# the accession's site profile. Thresholds are deliberately plain:
# an arid origin (aridity index under 0.5, or under 600mm of rain)
# argues for drought work, a saline soil for salinity, a wetland
# or a very wet origin for flooding, and so on. Each fragment is a
# fixed literal from this table; thresholds ride as bound values.
_ORIGIN_RELEVANCE: dict[str, tuple[str, tuple[object, ...]]] = {
    "drought": ("(prof.aridity_index < ? OR prof.annual_rainfall_mm < ?)", (0.5, 600.0)),
    "heat": ("prof.max_temp_c >= ?", (35.0,)),
    "salinity": ("prof.soil_type = ?", ("saline",)),
    "flooding": ("(prof.land_use = ? OR prof.annual_rainfall_mm >= ?)", ("wetland", 2000.0)),
    "frost": ("(prof.frost_days >= ? OR prof.min_temp_c <= ?)", (30, 0.0)),
    "nutrient": ("(prof.soil_ph < ? OR prof.soil_ph > ?)", (5.0, 8.0)),
}

_SCORED_JOIN = (
    " FROM screening_runs AS run"
    " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
    " JOIN accessions AS acc ON acc.id = run.accession_id"
    " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
    " WHERE run.status = 'scored'"
)


def _checked_stress(stress_type: str | None) -> str | None:
    return validation.optional_choice("stress_type", stress_type, declarations.STRESS_TYPES)


def screening_coverage(store: Store) -> dict[str, object]:
    """Share of active accessions with a scored run, per stress."""
    active = store.count("accessions", "status = 'active'")
    rows: list[dict[str, object]] = []
    for stress in declarations.STRESS_TYPES:
        screened = store.query_dicts(
            "SELECT COUNT(DISTINCT run.accession_id) AS n"
            + _SCORED_JOIN
            + " AND protocol.stress_type = ? AND acc.status = 'active'",
            (stress,),
        )[0]["n"]
        count = int(str(screened))
        rows.append(
            {
                "stress_type": stress,
                "screened_accessions": count,
                "coverage_percent": round(100.0 * count / active, 1) if active else None,
            }
        )
    return {"active_accessions": active, "by_stress": rows}


def tolerance_ranking(
    store: Store, stress_type: str, *, limit: int = 50
) -> list[dict[str, object]]:
    """Accessions ranked by mean tolerance index for one stress.

    Only scored runs count -- a failed run says the experiment
    died, not that the accession did -- and the run count rides
    along so a single lucky plot cannot masquerade as knowledge.
    """
    stress = validation.require_choice("stress_type", stress_type, declarations.STRESS_TYPES)
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    rows = store.query_dicts(
        "SELECT acc.id AS accession_id,"
        " acc.number AS accession_number, taxon.genus AS genus,"
        " taxon.species AS species,"
        " COUNT(*) AS scored_runs,"
        " AVG(run.tolerance_index) AS mean_tolerance_index,"
        " MAX(run.tolerance_index) AS best_tolerance_index,"
        " MIN(run.tolerance_index) AS worst_tolerance_index,"
        " MAX(run.finished_date) AS last_scored_date"
        + _SCORED_JOIN
        + " AND protocol.stress_type = ?"
        " GROUP BY acc.id ORDER BY mean_tolerance_index DESC, acc.number LIMIT ?",
        (stress, window),
    )
    for rank, row in enumerate(rows, start=1):
        row["rank"] = rank
        row["stress_type"] = stress
    return validation.round_row_fields(
        rows, "mean_tolerance_index", "best_tolerance_index", "worst_tolerance_index"
    )


def repeatability(store: Store, *, stress_type: str | None = None) -> list[dict[str, object]]:
    """Do repeat screenings of one accession agree with each other?

    An accession screened twice for the same stress with wildly
    different indices is not yet characterised, however good the
    better number looks. The coefficient of variation across its
    scored runs says so in one figure; rows come back least
    repeatable first, where a third run earns its bench space.
    """
    stress = _checked_stress(stress_type)
    rows = store.query_dicts(
        "SELECT acc.id AS accession_id, acc.number AS accession_number,"
        " protocol.stress_type AS stress_type, run.tolerance_index AS tolerance_index"
        + _SCORED_JOIN
        + " AND (? IS NULL OR protocol.stress_type = ?)"
        " ORDER BY acc.number, run.finished_date, run.id",
        (stress, stress),
    )
    grouped: dict[tuple[int, str, str], list[float]] = defaultdict(list)
    for row in rows:
        key = (int(str(row["accession_id"])), str(row["accession_number"]), str(row["stress_type"]))
        grouped[key].append(float(str(row["tolerance_index"])))
    ceiling = declarations.SCREENING_REPEATABILITY_CV_CEILING
    report: list[dict[str, object]] = []
    for (accession_id, number, kind), indices in grouped.items():
        if len(indices) < 2:
            continue
        mean = statistics.fmean(indices)
        deviation = statistics.stdev(indices)
        variation = round(100.0 * deviation / mean, 1) if mean else None
        report.append(
            {
                "accession_id": accession_id,
                "accession_number": number,
                "stress_type": kind,
                "scored_runs": len(indices),
                "mean_tolerance_index": round(mean, 2),
                "index_spread": round(max(indices) - min(indices), 2),
                "coefficient_of_variation_percent": variation,
                "repeatable": variation is not None and variation <= ceiling,
            }
        )
    report.sort(
        key=lambda row: (
            -(
                float(str(row["coefficient_of_variation_percent"]))
                if row["coefficient_of_variation_percent"] is not None
                else 0.0
            ),
            str(row["accession_number"]),
        )
    )
    return report


def coverage_gaps(
    store: Store, *, stress_type: str | None = None, limit: int = 500
) -> list[dict[str, object]]:
    """Accessions never scored for a stress their origin argues for.

    Relevance comes from the site profile (see the threshold table
    above): material collected from a saline flat that has never
    faced a salinity screen is a blind spot with a name on it.
    Accessions without a profile make no claim either way and stay
    out -- unknown origin is a documentation gap, not this one.
    """
    stress = _checked_stress(stress_type)
    window = validation.require_int("limit", limit, minimum=1, maximum=10000)
    wanted = (stress,) if stress else declarations.STRESS_TYPES
    gaps: list[dict[str, object]] = []
    for kind in wanted:
        fragment, parameters = _ORIGIN_RELEVANCE[kind]
        rows = store.query_dicts(
            "SELECT acc.id AS accession_id,"  # noqa: S608 -- constant fragment table
            " acc.number AS accession_number,"
            " acc.origin_country AS origin_country,"
            " taxon.genus AS genus, taxon.species AS species,"
            " prof.aridity_index AS aridity_index,"
            " prof.annual_rainfall_mm AS annual_rainfall_mm,"
            " prof.max_temp_c AS max_temp_c, prof.min_temp_c AS min_temp_c,"
            " prof.frost_days AS frost_days, prof.soil_ph AS soil_ph,"
            " prof.soil_type AS soil_type, prof.land_use AS land_use"
            " FROM accessions AS acc"
            " JOIN taxa AS taxon ON taxon.id = acc.taxon_id"
            " JOIN site_profiles AS prof ON prof.accession_id = acc.id"
            " WHERE acc.status = 'active' AND "
            + fragment
            + " AND NOT EXISTS (SELECT 1 FROM screening_runs AS run"
            "  JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
            "  WHERE run.accession_id = acc.id AND run.status = 'scored'"
            "  AND protocol.stress_type = ?)"
            " ORDER BY acc.number",
            (*parameters, kind),
        )
        for row in rows:
            row["stress_type"] = kind
        gaps.extend(rows)
    gaps.sort(key=lambda row: (str(row["accession_number"]), str(row["stress_type"])))
    return gaps[:window]


def overdue_runs(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Running runs well past their protocol's expected duration.

    A screen left growing past its scoring window is no longer
    measuring the protocol's stress at the protocol's stage; the
    grace period absorbs a busy week, not a forgotten bench.
    """
    as_of = validation.resolve_today(today)
    rows = store.query_dicts(
        "SELECT run.code AS run_code, run.started_date AS started_date,"
        " run.environment AS environment, run.operator AS operator,"
        " protocol.code AS protocol_code, protocol.stress_type AS stress_type,"
        " protocol.duration_days AS duration_days,"
        " acc.number AS accession_number"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " JOIN accessions AS acc ON acc.id = run.accession_id"
        " WHERE run.status = 'running' ORDER BY run.started_date, run.code"
    )
    overdue: list[dict[str, object]] = []
    for row in rows:
        started = datetime.date.fromisoformat(str(row["started_date"]))
        due = started + datetime.timedelta(
            days=int(str(row["duration_days"])) + declarations.SCREENING_OVERDUE_GRACE_DAYS
        )
        if as_of > due:
            row["expected_finish"] = due.isoformat()
            row["days_overdue"] = (as_of - due).days
            overdue.append(row)
    overdue.sort(key=lambda row: -int(str(row["days_overdue"])))
    return overdue


def incomplete_runs(store: Store) -> list[dict[str, object]]:
    """Running runs that could not be scored off as they stand.

    Names the two ways a run stalls -- replicates nobody scored,
    scores nobody paired with a control -- while there is still
    time to take the missing readings.
    """
    rows = store.query_dicts(
        "SELECT run.code AS run_code, run.replicate_count AS replicate_count,"
        " protocol.stress_type AS stress_type, acc.number AS accession_number,"
        " COUNT(score.id) AS scores,"
        " COUNT(DISTINCT score.replicate_no) AS replicates_covered,"
        " SUM(score.id IS NOT NULL AND score.control_value IS NULL)"
        "  AS scores_without_control"
        " FROM screening_runs AS run"
        " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
        " JOIN accessions AS acc ON acc.id = run.accession_id"
        " LEFT JOIN screening_scores AS score ON score.run_id = run.id"
        " WHERE run.status = 'running'"
        " GROUP BY run.id ORDER BY run.started_date, run.code"
    )
    stalled: list[dict[str, object]] = []
    for row in rows:
        missing = int(str(row["replicate_count"])) - int(str(row["replicates_covered"]))
        unpaired = int(str(row["scores_without_control"] or 0))
        if missing or unpaired:
            row["replicates_missing"] = missing
            stalled.append(row)
    return stalled


def protocol_usage(store: Store) -> list[dict[str, object]]:
    """What each protocol has actually been used for, failures in."""
    rows = store.query_dicts(
        "SELECT protocol.code AS protocol_code, protocol.stress_type AS stress_type,"
        " protocol.status AS status,"
        " COUNT(run.id) AS runs,"
        " SUM(run.status = 'planned') AS planned,"
        " SUM(run.status = 'running') AS running,"
        " SUM(run.status = 'scored') AS scored,"
        " SUM(run.status = 'failed') AS failed,"
        " SUM(run.status = 'cancelled') AS cancelled,"
        " AVG(CASE WHEN run.status = 'scored' THEN run.tolerance_index END)"
        "  AS mean_tolerance_index,"
        " COUNT(DISTINCT CASE WHEN run.status = 'scored' THEN run.accession_id END)"
        "  AS accessions_scored"
        " FROM screening_protocols AS protocol"
        " LEFT JOIN screening_runs AS run ON run.protocol_id = protocol.id"
        " GROUP BY protocol.id ORDER BY protocol.stress_type, protocol.code"
    )
    for row in rows:
        for key in ("planned", "running", "scored", "failed", "cancelled"):
            row[key] = int(str(row[key] or 0))
    return validation.round_row_fields(rows, "mean_tolerance_index")


def climate_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    overdue = overdue_runs(store, today=today)
    gaps = coverage_gaps(store)
    stalled = incomplete_runs(store)
    shaky = [row for row in repeatability(store) if not row["repeatable"]]
    return validation.checked_dashboard(
        (len(overdue), "{n} screening run(s) past their scoring window"),
        (len(gaps), "{n} origin-relevant stress(es) never screened for"),
        (
            sum(1 for row in stalled if int(str(row["scores_without_control"] or 0))),
            "{n} running run(s) holding scores with no control value",
        ),
        (len(shaky), "{n} accession/stress pair(s) with unrepeatable indices"),
        protocols=store.count("screening_protocols"),
        runs=store.count("screening_runs"),
        scores=store.count("screening_scores"),
        by_status=store.grouped_counts("screening_runs", "status"),
        coverage=screening_coverage(store),
        overdue_runs=overdue,
        incomplete_runs=stalled,
        coverage_gaps=gaps,
        unrepeatable=shaky,
        protocol_usage=protocol_usage(store),
    )


def run_summary(store: Store, run_id: int) -> dict[str, object]:
    """One run with its protocol, material, and replicate coverage."""
    run = climate.get_run(store, run_id)
    protocol = climate.get_protocol(store, run.protocol_id)
    scores = climate.list_scores(store, run_id)
    covered = sorted({score.replicate_no for score in scores})
    return {
        "run": run.as_dict(),
        "protocol_code": protocol.code,
        "stress_type": protocol.stress_type,
        "intensity_unit": protocol.intensity_unit,
        "accession_number": get_accession(store, run.accession_id).number,
        "lot_code": get_lot(store, run.lot_id).code if run.lot_id is not None else None,
        "control_number": (
            get_accession(store, run.control_accession_id).number
            if run.control_accession_id is not None
            else None
        ),
        "scores": [score.as_dict() for score in scores],
        "replicates_covered": covered,
        "replicates_missing": [no for no in range(1, run.replicate_count + 1) if no not in covered],
        "scores_without_control": sum(1 for score in scores if not score.has_control),
    }


def accession_screening(store: Store, accession_id: int) -> dict[str, object]:
    """Every run on one accession, best index per stress picked out."""
    accession = get_accession(store, accession_id)
    runs = climate.list_runs(store, accession_id=accession_id, limit=10000)
    protocols = {row.id: row for row in climate.list_protocols(store, limit=10000)}
    best: dict[str, float] = {}
    for run in runs:
        if run.tolerance_index is not None:
            stress = protocols[run.protocol_id].stress_type
            best[stress] = max(best.get(stress, run.tolerance_index), run.tolerance_index)
    return {
        "accession_id": accession_id,
        "accession_number": accession.number,
        "run_count": len(runs),
        "scored_runs": sum(1 for run in runs if run.status == "scored"),
        "stresses_screened": sorted(best),
        "best_tolerance_by_stress": best,
        "runs": [
            {
                **run.as_dict(),
                "protocol_code": protocols[run.protocol_id].code,
                "stress_type": protocols[run.protocol_id].stress_type,
            }
            for run in runs
        ],
    }
