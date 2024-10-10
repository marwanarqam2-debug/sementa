import pytest

from conftest import make_lot, make_viability_test, maker
from sementa.dormancy import (
    link_treatment_test,
    record_dormancy_treatment,
)
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.health_reports import (
    inconclusive_lots,
    positive_lots,
)
from sementa.lots import discard_lot
from sementa.seed_health import (
    derive_result,
    distribution_blockers,
    get_health_test,
    list_health_tests,
    lot_health_summary,
    record_health_test,
)
from sementa.store import Store


@pytest.fixture()
def lot_id(seeded_ids: dict[str, int]) -> int:
    return seeded_ids["lot"]


# Standard blotter test / stratification; overrides carry the interesting part.
make_health_test = maker(
    record_health_test,
    "lot_id",
    test_date="2026-05-01",
    organism="Fusarium oxysporum",
    method="blotter",
    seeds_tested=400,
    infected_seeds=0,
    analyst="lab",
)
make_treatment = maker(
    record_dormancy_treatment,
    "lot_id",
    treatment_date="2026-03-10",
    method="stratification",
    duration_days=30,
    temperature_c=4.0,
    applied_by="curator",
)


def test_record_health_test_derives_result_and_interval(store: Store, lot_id: int) -> None:
    test_id = make_health_test(store, lot_id, infected_seeds=8)
    test = get_health_test(store, test_id)
    assert test.result == "positive"
    assert test.infection_percent == 2.0
    assert test.detection_limit_percent == 0.25
    data = test.as_dict()
    assert data["infection_percent"] == 2.0
    assert data["infection_ci95_low"] < 2.0 < data["infection_ci95_high"]
    clean = get_health_test(store, make_health_test(store, lot_id, organism="Aspergillus"))
    assert clean.result == "negative"
    # A negative bounds prevalence; it does not prove freedom.
    assert clean.as_dict()["infection_ci95_high"] > 0.0


def test_result_derivation_rules() -> None:
    assert derive_result(0, None) == "negative"
    assert derive_result(3, None) == "positive"
    assert derive_result(3, "positive") == "positive"
    assert derive_result(0, "inconclusive") == "inconclusive"
    assert derive_result(3, "inconclusive") == "inconclusive"
    with pytest.raises(ValidationError, match="contradicts"):
        derive_result(0, "positive")
    with pytest.raises(ValidationError, match="contradicts"):
        derive_result(3, "negative")


def test_inconclusive_is_recorded_not_derived(store: Store, lot_id: int) -> None:
    test_id = make_health_test(
        store, lot_id, method="pcr", result="inconclusive", notes="PCR inhibited"
    )
    assert get_health_test(store, test_id).result == "inconclusive"
    summary = lot_health_summary(store, lot_id)
    assert summary["inconclusive_organisms"] == ["Fusarium oxysporum"]
    assert summary["blocked_for_distribution"] is False
    flagged = inconclusive_lots(store)
    assert [row["lot_code"] for row in flagged] == ["LOT-1"]
    assert positive_lots(store) == []


def test_health_test_count_and_state_rules(store: Store, lot_id: int) -> None:
    with pytest.raises(ValidationError, match="more than"):
        make_health_test(store, lot_id, seeds_tested=100, infected_seeds=101)
    with pytest.raises(ValidationError, match="exceeds lot"):
        make_health_test(store, lot_id, seeds_tested=6000)
    with pytest.raises(ValidationError, match="future"):
        make_health_test(store, lot_id, test_date="2027-05-01")
    with pytest.raises(ValidationError, match="method must be one of"):
        make_health_test(store, lot_id, method="microscope")
    with pytest.raises(ValidationError, match="organism must not be blank"):
        make_health_test(store, lot_id, organism="  ")
    with pytest.raises(NotFoundError):
        make_health_test(store, 9999)
    discard_lot(store, lot_id, reason="mould")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_health_test(store, lot_id)


def test_schema_check_refuses_contradictory_result(store: Store, lot_id: int) -> None:
    # The domain derives the result; the CHECK is the same rule at
    # rest for any other writer.
    with pytest.raises(ConflictError, match="integrity conflict"):
        store.execute(
            "INSERT INTO health_tests (lot_id, test_date, organism, method,"
            " seeds_tested, infected_seeds, result, analyst, created_at)"
            " VALUES (?, '2026-05-01', 'Fusarium', 'agar', 100, 0,"
            " 'positive', 'lab', '2026-05-01T00:00:00Z')",
            (lot_id,),
        )
    store.connection.rollback()


def test_summary_latest_per_organism_supersedes(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, test_date="2026-04-01", infected_seeds=12)
    make_health_test(store, lot_id, organism="Ustilago maydis", infected_seeds=4)
    summary = lot_health_summary(store, lot_id)
    assert summary["organisms_tested"] == 2
    assert summary["blocked_for_distribution"] is True
    assert summary["positive_organisms"] == ["Fusarium oxysporum", "Ustilago maydis"]
    assert len(distribution_blockers(store, lot_id)) == 2
    # A newer negative for one organism (spelling case aside) clears
    # that organism only; the other still blocks.
    make_health_test(store, lot_id, organism="fusarium oxysporum", test_date="2026-05-15")
    summary = lot_health_summary(store, lot_id)
    assert summary["organisms_tested"] == 2
    assert summary["positive_organisms"] == ["Ustilago maydis"]
    assert [row["organism"] for row in positive_lots(store)] == ["Ustilago maydis"]


def test_same_day_retest_supersedes_by_recording_order(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, infected_seeds=5)
    make_health_test(store, lot_id)
    assert lot_health_summary(store, lot_id)["blocked_for_distribution"] is False
    assert positive_lots(store) == []


def test_positive_lots_excludes_discarded_and_reports_counts(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    lot_id = seeded_ids["lot"]
    other_id = make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-2")
    make_health_test(store, lot_id, infected_seeds=8)
    make_health_test(store, other_id, infected_seeds=20)
    flagged = positive_lots(store)
    assert [row["lot_code"] for row in flagged] == ["LOT-1", "LOT-2"]
    assert flagged[0]["accession_number"] == "ACC-0001"
    assert flagged[0]["infection_percent"] == 2.0
    discard_lot(store, other_id, reason="condemned")
    assert [row["lot_code"] for row in positive_lots(store)] == ["LOT-1"]


def test_list_health_tests_filters(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, infected_seeds=1)
    make_health_test(store, lot_id, organism="Aspergillus", method="agar")
    assert len(list_health_tests(store, lot_id=lot_id)) == 2
    assert [t.method for t in list_health_tests(store, result="positive")] == ["blotter"]
    assert [t.organism for t in list_health_tests(store, method="agar")] == ["Aspergillus"]
    with pytest.raises(ValidationError, match="result must be one of"):
        list_health_tests(store, result="maybe")


def test_health_writes_are_audited(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, infected_seeds=8)
    treatment_id = make_treatment(store, lot_id)
    follow_up = make_viability_test(store, lot_id, test_date="2026-04-15")
    link_treatment_test(store, treatment_id, follow_up)
    actions = [
        str(row["action"])
        for row in store.fetch_all(
            "SELECT action FROM audit_log WHERE action LIKE 'health.%' ORDER BY id"
        )
    ]
    assert actions == ["health.record", "health.dormancy", "health.dormancy_link"]
