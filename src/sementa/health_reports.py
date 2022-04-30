"""Seed-health reporting: flagged lots, organism picture, retest queue.

Recording and per-lot summaries live in :mod:`sementa.seed_health`;
this module aggregates across the collection. Every report runs
over the latest test per lot and organism, so a superseded result
never keeps alarming -- or clearing -- a lot.

The reports answer the questions a curator works through weekly:
which lots are blocked by a positive result, which assays came
back inconclusive and still owe a retest, which organisms are
actually present in the collection and at what prevalence, how
much of the live collection has any health evidence at all, which
positive lots have no quarantine case open yet, and whose health
evidence has aged past the point where a distribution decision
should lean on it. Blocked, inconclusive, suggestion, and stale
lists are negative answers in the CLI (exit 1 when non-empty) so
they can drive scheduled checks; coverage and the organism
picture are informational and always answer successfully.
Discarded and depleted lots are excluded throughout: their
health history remains on the lot summary, but they carry no
distribution risk and must not inflate the working queues.
"""

from __future__ import annotations

import datetime

from sementa import validation
from sementa.store import Store

# A health test is the latest for its organism when no newer test
# exists for the same lot and organism, compared case-insensitively.
# Shared by the flagged-lot reports and the organism summary so the
# supersession rule cannot drift between them.
_NO_NEWER_TEST = """
          AND NOT EXISTS (
              SELECT 1 FROM health_tests AS newer
              WHERE newer.lot_id = test.lot_id
                AND LOWER(newer.organism) = LOWER(test.organism)
                AND (newer.test_date > test.test_date
                     OR (newer.test_date = test.test_date
                         AND newer.id > test.id))
          )
"""


_FLAGGED_QUERY = (
    """
SELECT lot.id AS lot_id, lot.code AS lot_code,
       acc.number AS accession_number,
       test.organism AS organism, test.method AS method,
       test.test_date AS test_date,
       test.seeds_tested AS seeds_tested,
       test.infected_seeds AS infected_seeds,
       ROUND(100.0 * test.infected_seeds / test.seeds_tested, 2)
           AS infection_percent
FROM health_tests AS test
JOIN seed_lots AS lot ON lot.id = test.lot_id
JOIN accessions AS acc ON acc.id = lot.accession_id
WHERE test.result = ?
  AND lot.status IN ('available', 'reserved')
    """
    + _NO_NEWER_TEST
    + """
ORDER BY lot.code, LOWER(test.organism), test.id
    """
)


def _flagged_lots(store: Store, result: str) -> list[dict[str, object]]:
    """Live lots whose latest test for some organism has this result.

    One set-based query: a test is the latest for its organism when
    no newer test exists for the same lot and organism (compared
    case-insensitively, as in the per-lot summary). Discarded and
    depleted lots carry no distribution risk and are excluded.
    """
    return store.query_dicts(_FLAGGED_QUERY, (result,))


def positive_lots(store: Store) -> list[dict[str, object]]:
    """Live lots blocked by a latest positive health test, lot order."""
    return _flagged_lots(store, "positive")


def inconclusive_lots(store: Store) -> list[dict[str, object]]:
    """Live lots whose latest test for some organism needs a retest."""
    return _flagged_lots(store, "inconclusive")


_ORGANISM_QUERY = (
    """
SELECT LOWER(test.organism) AS organism,
       COUNT(*) AS lots_tested,
       SUM(test.result = 'positive') AS lots_positive,
       SUM(test.result = 'inconclusive') AS lots_inconclusive,
       SUM(test.seeds_tested) AS seeds_tested,
       SUM(test.infected_seeds) AS infected_seeds,
       MAX(test.test_date) AS latest_test_date
FROM health_tests AS test
JOIN seed_lots AS lot ON lot.id = test.lot_id
WHERE lot.status IN ('available', 'reserved')
    """
    + _NO_NEWER_TEST
    + """
GROUP BY LOWER(test.organism)
ORDER BY lots_positive DESC, organism
    """
)


def organism_summary(store: Store) -> list[dict[str, object]]:
    """Collection-wide picture per organism, latest results only.

    Historical positives that a newer negative superseded must not
    keep alarming the dashboard, so the aggregation runs over the
    latest test per lot and organism -- the same set the flagged
    lot reports draw from -- grouped case-insensitively.
    """
    rows = store.query_dicts(_ORGANISM_QUERY)
    summary: list[dict[str, object]] = []
    for row in rows:
        tested = int(str(row["seeds_tested"]))
        summary.append(
            {
                "organism": row["organism"],
                "lots_tested": row["lots_tested"],
                "lots_positive": row["lots_positive"],
                "lots_inconclusive": row["lots_inconclusive"],
                "seeds_tested": tested,
                "infection_percent": round(100.0 * int(str(row["infected_seeds"])) / tested, 2),
                "latest_test_date": row["latest_test_date"],
            }
        )
    return summary


def retest_queue(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Inconclusive lots awaiting retest, longest-waiting first.

    An inconclusive assay is unfinished work, not a verdict: the
    queue ages each one so a contaminated blotter from last season
    cannot hide behind this week's. Age bands make the backlog
    shape visible at a glance in the CLI output.
    """
    effective = validation.resolve_today(today)
    queue: list[dict[str, object]] = []
    for row in inconclusive_lots(store):
        tested_on = datetime.date.fromisoformat(str(row["test_date"]))
        waiting = (effective - tested_on).days
        if waiting > 90:
            band = "over_90_days"
        elif waiting > 30:
            band = "over_30_days"
        else:
            band = "recent"
        queue.append({**row, "waiting_days": waiting, "age_band": band})
    queue.sort(key=lambda item: -int(str(item["waiting_days"])))
    return queue


def coverage_summary(store: Store) -> dict[str, object]:
    """How much of the live collection has any health evidence.

    A lot with no health test is not a healthy lot, it is an
    unexamined one; coverage states the examined share plainly and
    names the unexamined lots so testing can be planned against
    the gap instead of assumed away.
    """
    row = store.fetch_one(
        """
        SELECT COUNT(*) AS live_lots,
               SUM(EXISTS (
                   SELECT 1 FROM health_tests AS test
                   WHERE test.lot_id = lot.id
               )) AS tested_lots
        FROM seed_lots AS lot
        WHERE lot.status IN ('available', 'reserved')
        """
    )
    live = int(row["live_lots"]) if row is not None else 0
    tested = int(row["tested_lots"] or 0) if row is not None else 0
    untested = store.query_dicts(
        """
        SELECT lot.id AS lot_id, lot.code AS lot_code,
               acc.number AS accession_number
        FROM seed_lots AS lot
        JOIN accessions AS acc ON acc.id = lot.accession_id
        WHERE lot.status IN ('available', 'reserved')
          AND NOT EXISTS (
              SELECT 1 FROM health_tests AS test WHERE test.lot_id = lot.id
          )
        ORDER BY lot.code, lot.id
        """
    )
    return {
        "live_lots": live,
        "tested_lots": tested,
        "untested_lots": live - tested,
        "coverage_percent": round(100.0 * tested / live, 1) if live else None,
        "untested": untested,
    }


def quarantine_suggestions(store: Store) -> list[dict[str, object]]:
    """Positive lots whose accession has no open quarantine case.

    Recording a positive test deliberately does not quarantine the
    accession by itself -- that is a curator decision -- but the
    decision should be prompted, with the evidence attached, rather
    than left for someone to notice in a summary. Lots already
    under an open case are excluded: they are being handled.
    """
    suggestions: list[dict[str, object]] = []
    for row in positive_lots(store):
        open_case = store.fetch_one(
            "SELECT code FROM quarantine_cases"
            " WHERE accession_id = ("
            "  SELECT accession_id FROM seed_lots WHERE id = ?)"
            " AND status IN ('open', 'inspection', 'treatment')"
            " ORDER BY id LIMIT 1",
            (row["lot_id"],),
        )
        if open_case is not None:
            continue
        suggestions.append(
            {
                **row,
                "suggested_action": "open_quarantine_case",
                "reason": (
                    f"latest health test positive for {row['organism']}"
                    f" on {row['test_date']} with no open quarantine case"
                ),
            }
        )
    return suggestions


def stale_health_evidence(
    store: Store, *, max_age_days: int = 1095, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live lots whose newest health test is older than the limit.

    Health evidence ages like viability evidence: a negative assay
    from five years ago says little about seed stored since, and
    distribution decisions leaning on it should know its age. The
    default limit is three years; curators with stricter protocols
    pass a shorter one. Never-tested lots belong to the coverage
    report, not here, so the two queues stay distinct.
    """
    limit = validation.require_int("max_age_days", max_age_days, minimum=1, maximum=36500)
    effective = validation.resolve_today(today)
    rows = store.query_dicts(
        """
        SELECT lot.id AS lot_id, lot.code AS lot_code,
               acc.number AS accession_number,
               MAX(test.test_date) AS latest_test_date,
               COUNT(test.id) AS health_tests
        FROM seed_lots AS lot
        JOIN accessions AS acc ON acc.id = lot.accession_id
        JOIN health_tests AS test ON test.lot_id = lot.id
        WHERE lot.status IN ('available', 'reserved')
        GROUP BY lot.id, lot.code, acc.number
        ORDER BY latest_test_date, lot.code
        """
    )
    stale: list[dict[str, object]] = []
    for row in rows:
        latest = datetime.date.fromisoformat(str(row["latest_test_date"]))
        age = (effective - latest).days
        if age > limit:
            stale.append({**row, "evidence_age_days": age, "max_age_days": limit})
    return stale
