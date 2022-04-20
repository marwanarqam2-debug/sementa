"""Seed-health testing: pathogen and pest assays on seed lots.

A health test records counts, never a bare verdict: the result is
derived from the infected count (any infected seed is a positive),
with one deliberate exception -- an analyst may record
``inconclusive`` (a contaminated blotter, an inhibited PCR) because
that state cannot be derived from counts. An analyst-supplied
positive/negative that contradicts the counts is refused, and the
schema CHECK mirrors the same rule, so a stored result can always
be re-derived and audited, as with viability tests.

There is no status lifecycle on a health test: tests are immutable
records, and a newer test for the same organism supersedes the
older one in every summary. A lot whose latest test for any
organism is positive is blocked for distribution (see
:func:`distribution_blockers`); an inconclusive latest result is
flagged for retest but does not block. Recording a positive does
not by itself quarantine the accession -- that stays a curator
decision recorded as a quarantine case, whose clearance rule
(negative inspection after treatment) is the stricter gate.

Dormancy-breaking treatments live in :mod:`sementa.dormancy`.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.errors import ValidationError
from sementa.lots import get_lot, require_sample_lot
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister
from sementa.viability import sample_record_values, wilson_interval


@dataclasses.dataclass(frozen=True)
class HealthTest(TimestampedRecord):
    lot_id: int
    test_date: datetime.date
    organism: str
    method: str
    seeds_tested: int
    infected_seeds: int
    result: str
    analyst: str
    notes: str

    @property
    def infection_percent(self) -> float:
        return 100.0 * self.infected_seeds / self.seeds_tested

    def infection_interval(self, z: float = 1.96) -> tuple[float, float]:
        """Wilson score interval for the infection proportion, in percent."""
        return wilson_interval(self.infected_seeds, self.seeds_tested, z)

    @property
    def detection_limit_percent(self) -> float:
        """Lowest prevalence this sample could have shown: one seed in n.

        A negative on 400 seeds does not prove freedom from the
        organism; it bounds prevalence below roughly this level
        (the interval's upper end states the bound properly).
        """
        return 100.0 / self.seeds_tested

    def derived_fields(self) -> dict[str, object]:
        low, high = self.infection_interval()
        return {
            "infection_percent": round(self.infection_percent, 2),
            "infection_ci95_low": round(low, 2),
            "infection_ci95_high": round(high, 2),
            "detection_limit_percent": round(self.detection_limit_percent, 3),
        }


def derive_result(infected_seeds: int, asserted: str | None) -> str:
    """The result the counts support, checked against any assertion.

    ``inconclusive`` is the analyst's alone to assert; positive and
    negative must agree with the infected count.
    """
    derived = "positive" if infected_seeds > 0 else "negative"
    if asserted is None or asserted == "inconclusive":
        return asserted or derived
    if asserted != derived:
        raise ValidationError(
            f"result {asserted!r} contradicts infected_seeds {infected_seeds};"
            f" the counts derive {derived!r} (record inconclusive if the"
            " assay itself failed)"
        )
    return derived


def record_health_test(
    store: Store,
    *,
    lot_id: int,
    test_date: str,
    organism: str,
    method: str,
    seeds_tested: int,
    infected_seeds: int,
    analyst: str,
    result: str | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> HealthTest:
    tested_on = validation.parse_past_date("test_date", test_date, today)
    tested = validation.require_int("seeds_tested", seeds_tested, minimum=1)
    infected = validation.require_int("infected_seeds", infected_seeds, minimum=0)
    if infected > tested:
        raise ValidationError(f"infected_seeds {infected} is more than seeds_tested {tested}")
    asserted = validation.optional_choice("result", result, declarations.HEALTH_RESULTS)
    values = {
        **sample_record_values(lot_id, tested_on, analyst, notes),
        # Free text, not a vocabulary: the organism list is open-ended
        # (any seed-borne fungus, bacterium, virus, or pest). Stored
        # as entered; summaries group case-insensitively so
        # "Fusarium" and "fusarium" are one organism, not two.
        "organism": validation.require_text("organism", organism, max_length=160),
        "method": validation.require_choice("method", method, declarations.HEALTH_TEST_METHODS),
        "seeds_tested": tested,
        "infected_seeds": infected,
        "result": derive_result(infected, asserted),
    }
    with store.transaction():
        lot = require_sample_lot(store, lot_id, tested)
        test_id = store.insert("health_tests", values)
        store.audit(
            "health.record",
            "health_test",
            test_id,
            f"lot={lot.code} organism={values['organism']} method={method}"
            f" result={values['result']}"
            f" infection={100.0 * infected / tested:.1f}%",
        )
    return get_health_test(store, test_id)


get_health_test = make_getter("health_tests", "health test", HealthTest)


list_health_tests = make_lister(
    "health_tests",
    HealthTest,
    "test_date DESC, id DESC",
    {
        "lot_id": None,
        "method": declarations.HEALTH_TEST_METHODS,
        "result": declarations.HEALTH_RESULTS,
    },
)


def latest_tests_by_organism(store: Store, lot_id: int) -> list[HealthTest]:
    """The newest test per organism for one lot, organism order.

    Supersession is by test date, then recording order, matching
    viability's latest-test rule; the grouping runs in Python
    because case-insensitive organism identity is domain logic.
    """
    get_lot(store, lot_id)
    rows = store.fetch_all(
        "SELECT * FROM health_tests WHERE lot_id = ?" " ORDER BY test_date DESC, id DESC",
        (lot_id,),
    )
    latest: dict[str, HealthTest] = {}
    for row in rows:
        test = record_from_row(HealthTest, row)
        latest.setdefault(test.organism.lower(), test)
    return [latest[key] for key in sorted(latest)]


def distribution_blockers(store: Store, lot_id: int) -> list[str]:
    """Why this lot's seed health bars distribution, if it does.

    One reason per organism whose latest test is positive. This is
    the hook distribution approval consults (alongside the
    viability floor); it only reports -- the refusal, and any
    waiver policy, belong to the distribution rules.
    """
    return [
        f"lot health test positive for {test.organism}"
        f" ({test.infected_seeds}/{test.seeds_tested} seeds,"
        f" {test.method}, {test.test_date})"
        for test in latest_tests_by_organism(store, lot_id)
        if test.result == "positive"
    ]


def lot_health_summary(store: Store, lot_id: int) -> dict[str, object]:
    """Latest result per organism, with the distribution verdict."""
    lot = get_lot(store, lot_id)
    latest = latest_tests_by_organism(store, lot_id)
    blockers = distribution_blockers(store, lot_id)
    return {
        "lot_id": lot.id,
        "lot_code": lot.code,
        "lot_status": lot.status,
        "organisms_tested": len(latest),
        "latest_by_organism": [test.as_dict() for test in latest],
        "positive_organisms": [t.organism for t in latest if t.result == "positive"],
        "inconclusive_organisms": [t.organism for t in latest if t.result == "inconclusive"],
        "blocked_for_distribution": bool(blockers),
        "block_reasons": blockers,
    }
