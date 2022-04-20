"""Dormancy reporting: method usage and verdict tallies.

Treatments and per-treatment effectiveness live in
:mod:`sementa.dormancy`; this module aggregates across treatments
so protocol choices rest on denominators, not anecdotes.

Method usage states how often each protocol was tried, on how
many lots, and at what typical duration and temperature, because
a method name alone does not say what was actually done.
Effectiveness tallies then count improved, declined, unchanged,
and insufficient-data verdicts per method; the insufficient
column is kept visible on purpose, since a protocol whose
treatments are never followed by a viability test has produced
no evidence either way, however often it was applied.
"""

from __future__ import annotations

from sementa.dormancy import treatment_effectiveness
from sementa.store import Store


def method_summary(store: Store) -> list[dict[str, object]]:
    """How often each dormancy method is used, and its typical dose.

    Curators comparing protocols need the denominator: a method
    tried twice is not evidence next to one tried forty times, and
    the mean duration/temperature state what "stratification"
    actually meant in this collection's practice.
    """
    rows = store.query_dicts(
        """
        SELECT method AS method,
               COUNT(*) AS treatments,
               COUNT(DISTINCT lot_id) AS lots,
               ROUND(AVG(duration_days), 1) AS mean_duration_days,
               ROUND(AVG(temperature_c), 1) AS mean_temperature_c,
               SUM(viability_test_id IS NOT NULL) AS linked_tests,
               MAX(treatment_date) AS latest_treatment_date
        FROM dormancy_treatments
        GROUP BY method
        ORDER BY treatments DESC, method
        """
    )
    return [
        {
            "method": row["method"],
            "treatments": row["treatments"],
            "lots": row["lots"],
            "mean_duration_days": row["mean_duration_days"],
            "mean_temperature_c": row["mean_temperature_c"],
            "linked_tests": row["linked_tests"],
            "latest_treatment_date": row["latest_treatment_date"],
        }
        for row in rows
    ]


def effectiveness_summary(store: Store) -> list[dict[str, object]]:
    """Verdict counts per dormancy method across all treatments.

    One treatment improving proves little; the curator's question is
    whether stratification beats scarification for this collection,
    which needs every treatment's verdict tallied by method, with
    insufficient-data kept visible rather than silently dropped.
    """
    rows = store.fetch_all("SELECT id, method FROM dormancy_treatments ORDER BY method, id")
    tallies: dict[str, dict[str, int]] = {}
    for row in rows:
        method = str(row["method"])
        verdict = treatment_effectiveness(store, int(row["id"])).verdict
        tally = tallies.setdefault(
            method,
            {"improved": 0, "declined": 0, "unchanged": 0, "insufficient_data": 0},
        )
        tally[verdict] += 1
    return [
        {"method": method, "treatments": sum(tally.values()), **tally}
        for method, tally in sorted(tallies.items())
    ]
