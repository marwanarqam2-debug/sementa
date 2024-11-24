"""Population planning suites split from test_population.

Capture plans, recollection urgency, feasibility, briefings, and
supplementation ask planning questions of the same populations the
census suite builds; helpers live in test_population; the two population fixtures
are restated here because pytest registers fixtures per module.
"""

import pytest

from sementa import population_genetics, population_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_population import (
    census,
    make_population,
    seed_declining,
)


@pytest.fixture()
def population_id(store: Store, seeded_ids: dict[str, int]) -> int:
    """One established population for the planning suites."""
    return make_population(store, seeded_ids["accession"])


@pytest.fixture()
def declining_id(store: Store, seeded_ids: dict[str, int]) -> int:
    """The declining census/allele history, seeded identically."""
    return seed_declining(store, seeded_ids["accession"])


def test_allele_capture_plan() -> None:
    plan = population_genetics.allele_capture_plan()
    assert plan["gametes_needed"] == 59
    assert plan["mothers_needed"] == 10
    assert plan["seeds_total"] == 200
    assert float(str(plan["capture_probability"])) >= 0.95
    rare = population_genetics.allele_capture_plan(allele_frequency=0.01)
    assert int(str(rare["gametes_needed"])) > 290
    common = population_genetics.allele_capture_plan(allele_frequency=0.2, confidence=0.9)
    assert int(str(common["mothers_needed"])) < 10
    with pytest.raises(ValidationError, match="allele_frequency"):
        population_genetics.allele_capture_plan(allele_frequency=0.9)
    with pytest.raises(ValidationError, match="confidence"):
        population_genetics.allele_capture_plan(confidence=0.2)


def test_recollection_urgency(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_declining(store, seeded_ids["accession"])
    stable_id = make_population(store, seeded_ids["accession"], "POP-STABLE")
    census(store, stable_id, "2016-04-15", 300, 200)
    census(store, stable_id, "2026-04-15", 320, 210)
    rows = population_reports.recollection_urgency(store)
    assert rows[0]["population_code"] == "POP-1"
    assert rows[0]["recommendation"] == "recollect_now"
    reasons = " ".join(rows[0]["reasons"])  # type: ignore[arg-type]
    assert "steep decline" in reasons
    assert "below target" in reasons
    assert "allele(s) lost" in reasons
    assert rows[0]["capture_plan"]["mothers_needed"] == 10  # type: ignore[index]
    assert rows[1]["recommendation"] == "monitor"
    assert rows[1]["urgency_score"] == 0
