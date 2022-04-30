import pathlib

import pytest

from conftest import TODAY, make_lot, make_viability_test, run_json
from sementa.dormancy import (
    get_dormancy_treatment,
    link_treatment_test,
    list_dormancy_treatments,
    record_dormancy_treatment,
    treatment_effectiveness,
)
from sementa.dormancy_reports import effectiveness_summary, method_summary
from sementa.errors import (
    ConflictError,
    NotFoundError,
    RuleRefusedError,
    ValidationError,
)
from sementa.health_reports import (
    coverage_summary,
    inconclusive_lots,
    organism_summary,
    positive_lots,
    quarantine_suggestions,
    retest_queue,
    stale_health_evidence,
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


def make_health_test(store: Store, lot_id: int, **overrides: object) -> int:
    """A standard blotter test; overrides carry the interesting part."""
    fields: dict[str, object] = {
        "lot_id": lot_id,
        "test_date": "2026-05-01",
        "organism": "Fusarium oxysporum",
        "method": "blotter",
        "seeds_tested": 400,
        "infected_seeds": 0,
        "analyst": "lab",
        "today": TODAY,
    }
    return record_health_test(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def make_treatment(store: Store, lot_id: int, **overrides: object) -> int:
    """A standard stratification; overrides carry the interesting part."""
    fields: dict[str, object] = {
        "lot_id": lot_id,
        "treatment_date": "2026-03-10",
        "method": "stratification",
        "duration_days": 30,
        "temperature_c": 4.0,
        "applied_by": "curator",
        "today": TODAY,
    }
    return record_dormancy_treatment(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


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


def test_record_dormancy_treatment(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    treatment = get_dormancy_treatment(store, treatment_id)
    assert treatment.end_date.isoformat() == "2026-04-09"
    assert treatment.as_dict()["end_date"] == "2026-04-09"
    assert treatment.viability_test_id is None
    control_id = make_treatment(store, lot_id, method="none", duration_days=0, temperature_c=None)
    assert get_dormancy_treatment(store, control_id).method == "none"
    assert [t.id for t in list_dormancy_treatments(store, lot_id=lot_id)] == [
        control_id,
        treatment_id,
    ]


def test_dormancy_treatment_rules(store: Store, lot_id: int) -> None:
    with pytest.raises(ValidationError, match="untreated control"):
        make_treatment(store, lot_id, method="none", duration_days=7, temperature_c=None)
    with pytest.raises(ValidationError, match="temperature_c is required"):
        make_treatment(store, lot_id, temperature_c=None)
    with pytest.raises(ValidationError, match="at least 1"):
        make_treatment(store, lot_id, duration_days=0)
    with pytest.raises(ValidationError, match="method must be one of"):
        make_treatment(store, lot_id, method="prayer")
    with pytest.raises(ValidationError, match="future"):
        make_treatment(store, lot_id, treatment_date="2027-03-10")
    discard_lot(store, lot_id, reason="mould")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_treatment(store, lot_id)


def test_linked_viability_test_must_be_this_lots_after_treatment(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    lot_id = seeded_ids["lot"]
    other_id = make_lot(store, seeded_ids["accession"], seeded_ids["chamber"], code="LOT-2")
    foreign_test = make_viability_test(store, other_id, test_date="2026-04-15")
    early_test = make_viability_test(store, lot_id, test_date="2026-03-01")
    with pytest.raises(ValidationError, match="belongs to lot"):
        make_treatment(store, lot_id, viability_test_id=foreign_test)
    with pytest.raises(ValidationError, match="predates"):
        make_treatment(store, lot_id, viability_test_id=early_test)
    follow_up = make_viability_test(store, lot_id, test_date="2026-04-15")
    treatment_id = make_treatment(store, lot_id, viability_test_id=follow_up)
    assert get_dormancy_treatment(store, treatment_id).viability_test_id == follow_up


def test_link_treatment_test_is_set_once(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    follow_up = make_viability_test(store, lot_id, test_date="2026-04-15")
    linked = link_treatment_test(store, treatment_id, follow_up)
    assert linked.viability_test_id == follow_up
    # Relinking the same test is a no-op answer; a different one conflicts.
    assert link_treatment_test(store, treatment_id, follow_up).id == treatment_id
    another = make_viability_test(store, lot_id, test_date="2026-05-01")
    with pytest.raises(ConflictError, match="already linked"):
        link_treatment_test(store, treatment_id, another)
    with pytest.raises(NotFoundError):
        link_treatment_test(store, 9999, follow_up)


def test_treatment_effectiveness_pairs_nearest_tests(store: Store, lot_id: int) -> None:
    before = make_viability_test(
        store, lot_id, test_date="2026-03-01", normal_seedlings=80, dormant_seeds=100
    )
    treatment_id = make_treatment(store, lot_id)
    # Mid-stratification: never read as the outcome.
    make_viability_test(store, lot_id, test_date="2026-03-20", normal_seedlings=90)
    after = make_viability_test(
        store, lot_id, test_date="2026-04-15", normal_seedlings=170, dormant_seeds=10
    )
    effect = treatment_effectiveness(store, treatment_id)
    assert (effect.before_test_id, effect.after_test_id) == (before, after)
    assert effect.after_source == "nearest"
    assert effect.germination_before_percent == 40.0
    assert effect.germination_after_percent == 85.0
    assert effect.germination_delta_points == 45.0
    assert effect.dormant_before_percent == 50.0
    assert effect.dormant_after_percent == 5.0
    assert effect.verdict == "improved"
    assert effect.as_dict()["verdict"] == "improved"


def test_treatment_effectiveness_linked_test_outranks_nearest(store: Store, lot_id: int) -> None:
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=80)
    treatment_id = make_treatment(store, lot_id)
    linked = make_viability_test(store, lot_id, test_date="2026-04-10", normal_seedlings=150)
    make_viability_test(store, lot_id, test_date="2026-05-01", normal_seedlings=190)
    link_treatment_test(store, treatment_id, linked)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.after_test_id == linked
    assert effect.after_source == "linked"


def test_treatment_effectiveness_unchanged_and_insufficient(store: Store, lot_id: int) -> None:
    treatment_id = make_treatment(store, lot_id)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.verdict == "insufficient_data"
    assert effect.germination_delta_points is None
    assert effect.after_source is None
    # Overlapping Wilson intervals are "unchanged", however the
    # point estimates moved.
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=184)
    make_viability_test(store, lot_id, test_date="2026-04-15", normal_seedlings=186)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.germination_delta_points == 1.0
    assert effect.verdict == "unchanged"
    with pytest.raises(NotFoundError):
        treatment_effectiveness(store, 9999)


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


def test_seed_health_cli(
    store: Store,
    seeded_ids: dict[str, int],
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    db = str(tmp_path / "collection.db")
    lot_id = seeded_ids["lot"]

    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "record-test",
        "--lot-id",
        str(lot_id),
        "--test-date",
        "2026-05-01",
        "--organism",
        "Fusarium oxysporum",
        "--method",
        "blotter",
        "--seeds-tested",
        "400",
        "--infected-seeds",
        "8",
        "--analyst",
        "lab",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["result"] == "positive"
    # Blocked lot and positive report are negative answers: exit 1.
    code, payload = run_json(db, capsys, "seed-health", "summary", str(lot_id))
    assert code == 1
    assert isinstance(payload, dict) and payload["blocked_for_distribution"] is True
    code, payload = run_json(db, capsys, "seed-health", "positive")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(db, capsys, "seed-health", "inconclusive")
    assert code == 0 and payload == []
    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "record-treatment",
        "--lot-id",
        str(lot_id),
        "--treatment-date",
        "2026-03-10",
        "--method",
        "stratification",
        "--duration-days",
        "30",
        "--temperature-c",
        "4",
        "--applied-by",
        "curator",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["end_date"] == "2026-04-09"
    treatment_id = payload["id"]
    code, payload = run_json(db, capsys, "seed-health", "effectiveness", str(treatment_id))
    assert code == 0
    assert isinstance(payload, dict) and payload["verdict"] == "insufficient_data"
    code, payload = run_json(db, capsys, "seed-health", "tests", "--lot-id", str(lot_id))
    assert code == 0 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(db, capsys, "seed-health", "show-test", "1")
    assert code == 0 and isinstance(payload, dict) and payload["id"] == 1
    code, payload = run_json(db, capsys, "seed-health", "treatments", "--lot-id", str(lot_id))
    assert code == 0 and isinstance(payload, list) and len(payload) == 1
    code, payload = run_json(
        db,
        capsys,
        "viability",
        "record",
        "--lot-id",
        str(lot_id),
        "--test-date",
        "2026-04-15",
        "--seeds-tested",
        "200",
        "--normal-seedlings",
        "170",
        "--analyst",
        "lab",
    )
    assert code == 0 and isinstance(payload, dict)
    code, payload = run_json(
        db,
        capsys,
        "seed-health",
        "link-test",
        str(treatment_id),
        "--viability-test-id",
        str(payload["id"]),
    )
    assert code == 0 and isinstance(payload, dict)
    assert payload["viability_test_id"] == 1
    # The database-status command keeps its name and contract.
    code, payload = run_json(db, capsys, "health")
    assert code == 0
    assert isinstance(payload, dict) and payload["status"] == "ok"


def test_treatment_effectiveness_declined(store: Store, lot_id: int) -> None:
    # Heat damage: germination collapses and the intervals separate.
    make_viability_test(store, lot_id, test_date="2026-03-01", normal_seedlings=190)
    treatment_id = make_treatment(store, lot_id, method="heat", duration_days=0, temperature_c=80.0)
    make_viability_test(store, lot_id, test_date="2026-03-15", normal_seedlings=100)
    effect = treatment_effectiveness(store, treatment_id)
    assert effect.verdict == "declined"
    assert effect.germination_delta_points == -45.0


def test_organism_and_method_summaries(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, infected_seeds=8)
    make_health_test(
        store, lot_id, organism="fusarium oxysporum", test_date="2026-05-20", infected_seeds=0
    )
    organisms = organism_summary(store)
    assert len(organisms) == 1
    assert organisms[0]["organism"] == "fusarium oxysporum"
    assert organisms[0]["lots_positive"] == 0  # newer negative supersedes
    assert organisms[0]["latest_test_date"] == "2026-05-20"
    make_treatment(store, lot_id)
    make_treatment(store, lot_id, treatment_date="2026-04-01", duration_days=45)
    methods = method_summary(store)
    assert methods[0]["method"] == "stratification"
    assert methods[0]["treatments"] == 2
    assert methods[0]["mean_duration_days"] == 37.5


def test_effectiveness_summary_tallies_verdicts(store: Store, lot_id: int) -> None:
    make_treatment(store, lot_id)
    summary = effectiveness_summary(store)
    assert summary == [
        {
            "method": "stratification",
            "treatments": 1,
            "improved": 0,
            "declined": 0,
            "unchanged": 0,
            "insufficient_data": 1,
        }
    ]


def test_retest_queue_ages_inconclusive_lots(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, result="inconclusive", test_date="2022-01-15")
    queue = retest_queue(store, today=TODAY)
    assert len(queue) == 1
    assert queue[0]["waiting_days"] == 137
    assert queue[0]["age_band"] == "over_90_days"
    make_health_test(
        store, lot_id, organism="Ustilago maydis", result="inconclusive", test_date="2026-05-25"
    )
    queue = retest_queue(store, today=TODAY)
    assert [row["age_band"] for row in queue] == ["over_90_days", "recent"]


def test_health_coverage_names_untested_lots(store: Store, lot_id: int) -> None:
    before = coverage_summary(store)
    assert before["live_lots"] == 1 and before["coverage_percent"] == 0.0
    untested = before["untested"]
    assert isinstance(untested, list) and untested[0]["lot_code"] == "LOT-1"
    make_health_test(store, lot_id)
    after = coverage_summary(store)
    assert after["tested_lots"] == 1 and after["coverage_percent"] == 100.0
    assert after["untested"] == []


def test_quarantine_suggestions_prompt_curator(store: Store, lot_id: int) -> None:
    assert quarantine_suggestions(store) == []
    make_health_test(store, lot_id, infected_seeds=3)
    suggestions = quarantine_suggestions(store)
    assert len(suggestions) == 1
    assert suggestions[0]["suggested_action"] == "open_quarantine_case"
    assert "Fusarium oxysporum" in str(suggestions[0]["reason"])


def test_stale_health_evidence_ages_out(store: Store, lot_id: int) -> None:
    make_health_test(store, lot_id, test_date="2022-05-01")
    assert stale_health_evidence(store, today=TODAY)[0]["evidence_age_days"] > 1095
    assert stale_health_evidence(store, max_age_days=3650, today=TODAY) == []
    with pytest.raises(ValidationError):
        stale_health_evidence(store, max_age_days=0, today=TODAY)
