"""Operator competency: grants, expiry, coverage, enforcement."""

import datetime

import pytest

from conftest import make_viability_test, run, run_json
from sementa import competency
from sementa.access_control import create_operator
from sementa.errors import ConflictError, PermissionDeniedError, RuleRefusedError
from sementa.store import Store
from sementa.viability import record_test


@pytest.fixture()
def operators(store: Store) -> dict[str, int]:
    admin = create_operator(store, code="ADMIN-1", name="Ada", role="admin")
    with Store(store.path, actor="ADMIN-1") as admin_store:
        tech = create_operator(admin_store, code="TECH-1", name="Tess", role="technician")
    return {"admin": admin.id, "tech": tech.id}


def grant(store: Store, operator_id: int, **kw: object) -> competency.OperatorCompetency:
    values: dict[str, object] = dict(
        operator_id=operator_id,
        competency="viability_testing",
        assessed_date="2022-01-15",
        expires_date="2027-01-15",
        assessor="ADMIN-1",
        evidence="ISTA proficiency round 2022",
    )
    values.update(kw)
    return competency.grant_competency(store, **values)  # type: ignore[arg-type]


def test_grant_check_and_profile(store: Store, operators: dict[str, int]) -> None:
    record = grant(store, operators["tech"])
    assert record.level == "competent"
    verdict = competency.check_operation(store, "TECH-1", "record_viability_test")
    assert verdict["allowed"] is True
    assert verdict["enforced"] is False
    profile = competency.operator_profile(store, "TECH-1")
    assert profile["operations_allowed"] == ["record_viability_test"]
    assert profile["competencies"][0]["current"] is True
    missing = competency.check_operation(store, "TECH-1", "dispatch_shipment")
    assert missing["allowed"] is False
    assert "no shipment_dispatch" in str(missing["reason"])
    unknown = competency.check_operation(store, "GHOST", "dispatch_shipment")
    assert unknown["reason"] == "operator is not enrolled"
    with pytest.raises(RuleRefusedError, match="unknown operation"):
        competency.check_operation(store, "TECH-1", "fly_to_moon")


def test_self_assessment_and_reassessment(store: Store, operators: dict[str, int]) -> None:
    with pytest.raises(RuleRefusedError, match="assess themselves"):
        grant(store, operators["tech"], assessor="TECH-1")
    first = grant(store, operators["tech"], level="trainee")
    verdict = competency.check_operation(store, "TECH-1", "record_viability_test")
    assert verdict["allowed"] is False
    assert "trainee" in str(verdict["reason"])
    again = grant(store, operators["tech"], level="assessor", assessed_date="2026-05-01")
    assert again.id == first.id
    assert again.level == "assessor"
    assert store.count("operator_competencies") == 1


def test_expiry_suspension_and_coverage(store: Store, operators: dict[str, int]) -> None:
    record = grant(store, operators["tech"], expires_date="2026-06-15")
    soon = competency.expiring_competencies(store, within_days=30)
    assert soon[0]["days_until_expiry"] == 14
    assert soon[0]["expired"] is False
    later = competency.expiring_competencies(store, within_days=30, today=datetime.date(2026, 7, 1))
    assert later[0]["expired"] is True
    verdict = competency.check_operation(
        store, "TECH-1", "record_viability_test", today=datetime.date(2026, 7, 1)
    )
    assert verdict["allowed"] is False
    coverage = {row["competency"]: row for row in competency.competency_coverage(store)}
    assert coverage["viability_testing"]["single_point_of_failure"] is True
    assert coverage["regeneration"]["uncovered"] is True
    with pytest.raises(RuleRefusedError, match="needs a reason"):
        competency.set_competency_status(store, record.id, "suspended")
    suspended = competency.set_competency_status(
        store, record.id, "suspended", reason="audit finding"
    )
    assert suspended.status == "suspended"
    dashboard = competency.competency_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["assessments"] == 1


def test_enforcement_gates_operations(
    store: Store, operators: dict[str, int], seeded_ids: dict[str, int]
) -> None:
    # Off by default: unassessed actor records a test as before.
    make_viability_test(store, seeded_ids["lot"])
    with Store(store.path, actor="ADMIN-1") as admin_store:
        assert competency.set_enforcement(admin_store, True)["competency_enforced"] is True
        with pytest.raises(ConflictError, match="already on"):
            competency.set_enforcement(admin_store, True)
    # Curator actor is not enrolled: enforcement refuses the test.
    attempt = dict(
        lot_id=seeded_ids["lot"],
        test_date="2026-05-02",
        seeds_tested=100,
        normal_seedlings=90,
        analyst="lab",
    )
    with pytest.raises(PermissionDeniedError, match="not enrolled"):
        record_test(store, **attempt)  # type: ignore[arg-type]
    grant(store, operators["admin"], assessor="EXT-1")
    with Store(store.path, actor="ADMIN-1") as admin_store:
        test = record_test(admin_store, **attempt)  # type: ignore[arg-type]
        assert test.germination_percent == 90.0
        competency.set_enforcement(admin_store, False)
    assert competency.enforcement_enabled(store) is False


def test_competency_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "competency", "coverage") == 0
    code, payload = run_json(db, capsys, "competency", "check", "TECH-1", "dispatch_shipment")
    assert code == 1
    assert isinstance(payload, dict) and payload["allowed"] is False
    assert run(db, "competency", "expiring") == 0
    code, payload = run_json(db, capsys, "competency", "dashboard")
    assert code == 1
    assert isinstance(payload, dict) and payload["enforced"] is False
