"""Trial reports: season comparisons and the pollinator picture.

Trials and observations live in :mod:`sementa.trials`; this module
compares across them -- accessions ranked within a season and
purpose, pollinator visitation against seed set, and trials that
ended without the observations that justify planting them.
"""

import math

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.store import Store
from sementa.trials import list_trials, trial_summary

_TRIAL_ACCESSION = (
    " FROM field_trials AS trial"
    " JOIN accessions AS accession ON accession.id = trial.accession_id"
)


def season_comparison(
    store: Store, *, season_year: int, purpose: str = "evaluation"
) -> list[dict[str, object]]:
    """Trials of one season/purpose ranked by mean seed set."""
    year = validation.require_int("season_year", season_year, minimum=1950, maximum=2100)
    kind = validation.require_choice("purpose", purpose, declarations.TRIAL_PURPOSES)
    summaries = [
        trial_summary(store, trial.id)
        for trial in list_trials(store, season_year=year, purpose=kind, limit=10000)
    ]
    summaries.sort(
        key=lambda row: (
            row["mean_seed_set_percent"] is None,
            -(float(str(row["mean_seed_set_percent"])) if row["mean_seed_set_percent"] else 0.0),
        )
    )
    return summaries


def pollinator_report(store: Store) -> dict[str, object]:
    """Visitation vs seed set across trials that measured both.

    The Pearson correlation is reported with its sample size; with
    fewer than three paired trials it is withheld rather than
    dressed up as a finding.
    """
    rows = store.query_dicts(
        "SELECT trial.id AS trial_id, trial.code AS code,"
        " accession.number AS accession_number, taxon.mating_system AS mating_system,"
        " AVG(obs.pollinator_visits_per_hour) AS mean_visits,"
        " AVG(obs.seed_set_percent) AS mean_seed_set"
        + _TRIAL_ACCESSION
        + " JOIN taxa AS taxon ON taxon.id = accession.taxon_id"
        " JOIN trial_observations AS obs ON obs.trial_id = trial.id"
        " GROUP BY trial.id"
        " HAVING mean_visits IS NOT NULL AND mean_seed_set IS NOT NULL"
        " ORDER BY mean_visits"
    )
    pairs = [(float(str(r["mean_visits"])), float(str(r["mean_seed_set"]))) for r in rows]
    correlation: float | None = None
    if len(pairs) >= 3:
        mean_x = sum(pair[0] for pair in pairs) / len(pairs)
        mean_y = sum(pair[1] for pair in pairs) / len(pairs)
        numerator = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
        spread = math.sqrt(
            sum((x - mean_x) ** 2 for x, _ in pairs) * sum((y - mean_y) ** 2 for _, y in pairs)
        )
        correlation = round(numerator / spread, 3) if spread > 0 else None
    return {
        "trials_measured": len(rows),
        "visits_seed_set_correlation": correlation,
        "low_visitation_outcrossers": [
            row
            for row in rows
            if row["mating_system"] == "outcrossing" and float(str(row["mean_visits"])) < 1.0
        ],
        "trials": rows,
    }


def unobserved_trials(store: Store) -> list[dict[str, object]]:
    """Sown or finished trials with no observations recorded."""
    return store.query_dicts(
        "SELECT trial.id AS trial_id, trial.code AS code, trial.status AS status,"
        " trial.season_year AS season_year, accession.number AS accession_number"
        " FROM field_trials AS trial"
        " JOIN accessions AS accession ON accession.id = trial.accession_id"
        " WHERE trial.status IN ('sown', 'growing', 'harvested')"
        " AND NOT EXISTS (SELECT 1 FROM trial_observations AS obs"
        "  WHERE obs.trial_id = trial.id)"
        " ORDER BY trial.season_year, trial.code"
    )


def trial_dashboard(store: Store) -> dict[str, object]:
    unobserved = unobserved_trials(store)
    pollinators = pollinator_report(store)
    return validation.checked_dashboard(
        (len(unobserved), "{n} planted trial(s) with no observations"),
        (
            len(pollinators["low_visitation_outcrossers"]),  # type: ignore[arg-type]
            "{n} outcrossing trial(s) with under one pollinator visit per hour",
        ),
        (store.count("field_trials", "status = 'failed'"), "{n} trial(s) failed"),
        trials=store.count("field_trials"),
        by_status=store.grouped_counts("field_trials", "status"),
        by_purpose=store.grouped_counts("field_trials", "purpose"),
        unobserved_trials=unobserved,
        pollinator_trials_measured=pollinators["trials_measured"],
        visits_seed_set_correlation=pollinators["visits_seed_set_correlation"],
    )


def accession_trial_history(store: Store, accession_id: int) -> dict[str, object]:
    """Every trial of one accession, season by season, with means."""
    get_accession(store, accession_id)
    summaries = [
        trial_summary(store, trial.id)
        for trial in list_trials(store, accession_id=accession_id, limit=10000)
    ]
    summaries.sort(key=lambda row: (int(str(row["season_year"])), str(row["code"])))
    seed_sets = [
        float(str(row["mean_seed_set_percent"]))
        for row in summaries
        if row["mean_seed_set_percent"] is not None
    ]
    return {
        "accession_id": accession_id,
        "trials": summaries,
        "seasons_triallled": len({row["season_year"] for row in summaries}),
        "best_mean_seed_set_percent": max(seed_sets) if seed_sets else None,
        "mean_seed_set_across_trials": (
            round(sum(seed_sets) / len(seed_sets), 2) if seed_sets else None
        ),
    }


def site_comparison(store: Store) -> list[dict[str, object]]:
    """Mean performance per trial site across every season held there.

    Sites accumulate evidence over years: a site where seed set is
    consistently poor is a pollinator or climate problem to solve
    before trusting it with regeneration grow-outs.
    """
    rows = store.query_dicts(
        "SELECT trial.site_name AS site_name, trial.country AS country,"
        " COUNT(DISTINCT trial.id) AS trials,"
        " COUNT(DISTINCT trial.season_year) AS seasons,"
        " AVG(obs.emergence_percent) AS mean_emergence_percent,"
        " AVG(obs.pollinator_visits_per_hour) AS mean_visits_per_hour,"
        " AVG(obs.seed_set_percent) AS mean_seed_set_percent,"
        " MAX(obs.yield_grams) AS best_yield_grams"
        " FROM field_trials AS trial"
        " LEFT JOIN trial_observations AS obs ON obs.trial_id = trial.id"
        " GROUP BY trial.site_name, trial.country"
        " ORDER BY mean_seed_set_percent DESC, trial.site_name"
    )
    for row in rows:
        for key in (
            "mean_emergence_percent",
            "mean_visits_per_hour",
            "mean_seed_set_percent",
        ):
            if row[key] is not None:
                row[key] = round(float(str(row[key])), 2)
    return rows
