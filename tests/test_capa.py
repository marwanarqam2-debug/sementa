"""Quality audits and corrective actions: lifecycle, gates, segregation."""

import datetime

import pytest

from sementa import capa
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_audit(store: Store, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="QA-2026-01",
        audit_type="internal",
        scope_area="storage",
        auditor="M. Haddad",
        scheduled_date="2026-05-20",
        notes="annual vault walk",
    )
    return capa.plan_audit(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def make_started(store: Store, **kw: object) -> int:
    audit_id = make_audit(store, **kw)
    capa.start_audit(store, audit_id, conducted_date="2026-05-18")
    return audit_id


def make_finding(store: Store, audit_id: int, **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="FND-1",
        audit_id=audit_id,
        severity="major",
        area="storage",
        description="base vault door seal perished, humidity excursions logged",
        owner="S. Okafor",
        due_date="2026-07-01",
    )
    return capa.raise_finding(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def close_finding(store: Store, finding_id: int, **kw: object) -> None:
    capa.start_finding(store, finding_id)
    capa.resolve_finding(
        store,
        finding_id,
        corrective_action="seal replaced, humidity back inside band for 14 days",
        resolved_date="2026-05-28",
    )
    capa.verify_finding(store, finding_id, verified_by="M. Haddad", **kw)  # type: ignore[arg-type]


def test_plan_and_start_early(store: Store) -> None:
    audit_id = make_audit(store)
    planned = capa.get_audit_by_code(store, "QA-2026-01")
    assert planned.status == "planned" and planned.conducted_date is None
    assert planned.awaiting_outcome and planned.schedule_variance_days is None
    started = capa.start_audit(store, audit_id, conducted_date="2026-05-18")
    assert started.status == "in_progress"
    assert started.schedule_variance_days == -2  # early start, plan kept
    with pytest.raises(RuleRefusedError, match="cannot move"):
        capa.start_audit(store, audit_id)


def test_plan_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="audit_type"):
        make_audit(store, audit_type="surprise")
    with pytest.raises(ValidationError, match="scope_area"):
        make_audit(store, scope_area="canteen")
    with pytest.raises(ValidationError, match="auditor"):
        make_audit(store, auditor="  ")
    with pytest.raises(ValidationError, match="scheduled_date"):
        make_audit(store, scheduled_date="20/05/2026")
    make_audit(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_audit(store)


def test_start_refuses_future_conducted(store: Store) -> None:
    audit_id = make_audit(store)
    with pytest.raises(ValidationError, match="in the future"):
        capa.start_audit(store, audit_id, conducted_date="2026-06-02")
    started = capa.start_audit(store, audit_id)  # defaults to frozen today
    assert started.conducted_date == TODAY


def test_complete_requires_start_and_outcome(store: Store) -> None:
    audit_id = make_audit(store)
    with pytest.raises(RuleRefusedError, match="only an audit under way"):
        capa.complete_audit(store, audit_id, outcome="pass")
    capa.start_audit(store, audit_id, conducted_date="2026-05-18")
    with pytest.raises(ValidationError, match="outcome"):
        capa.complete_audit(store, audit_id, outcome="mostly")
    done = capa.complete_audit(store, audit_id, outcome="pass", notes="clean vault")
    assert done.status == "completed" and done.outcome == "pass"
    assert done.notes == "annual vault walk\nclean vault"
    with pytest.raises(RuleRefusedError, match="only an audit under way"):
        capa.complete_audit(store, audit_id, outcome="fail")


def test_outcome_gates_by_severity(store: Store) -> None:
    audit_id = make_started(store)
    make_finding(store, audit_id, code="FND-MIN", severity="minor")
    make_finding(store, audit_id, code="FND-OBS", severity="observation")
    assert capa.recordable_outcomes(store, audit_id) == ["pass", "conditional", "fail"]
    major = make_finding(store, audit_id, code="FND-MAJ")
    assert capa.recordable_outcomes(store, audit_id) == ["conditional", "fail"]
    with pytest.raises(RuleRefusedError, match="unverified major"):
        capa.complete_audit(store, audit_id, outcome="pass")
    critical = make_finding(store, audit_id, code="FND-CRIT", severity="critical")
    assert capa.recordable_outcomes(store, audit_id) == ["fail"]
    with pytest.raises(RuleRefusedError, match="unverified critical"):
        capa.complete_audit(store, audit_id, outcome="conditional")
    close_finding(store, critical)
    assert capa.recordable_outcomes(store, audit_id) == ["conditional", "fail"]
    close_finding(store, major)
    done = capa.complete_audit(store, audit_id, outcome="pass")
    assert done.outcome == "pass"  # minor/observation never blocked it


def test_fail_always_recordable(store: Store) -> None:
    audit_id = make_started(store)
    make_finding(store, audit_id, severity="critical")
    done = capa.complete_audit(store, audit_id, outcome="fail")
    assert done.outcome == "fail"
    assert len(capa.unverified_findings(store, audit_id)) == 1


def test_cancel_keeps_reason_and_findings(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id)
    with pytest.raises(ValidationError, match="reason"):
        capa.cancel_audit(store, audit_id, reason=" ")
    cancelled = capa.cancel_audit(store, audit_id, reason="auditor recalled by funder")
    assert cancelled.status == "cancelled" and cancelled.outcome is None
    assert "cancelled: auditor recalled" in cancelled.notes
    assert capa.get_finding(store, finding_id).unverified  # still owed
    with pytest.raises(RuleRefusedError, match="cannot move"):
        capa.cancel_audit(store, audit_id, reason="again")


def test_cancel_planned_audit(store: Store) -> None:
    audit_id = make_audit(store, scheduled_date="2026-09-01")
    cancelled = capa.cancel_audit(store, audit_id, reason="scope merged into QA-2026-02")
    assert cancelled.conducted_date is None


def test_findings_need_live_or_completed_audit(store: Store) -> None:
    planned = make_audit(store)
    with pytest.raises(RuleRefusedError, match="under way or completed"):
        make_finding(store, planned)
    capa.cancel_audit(store, planned, reason="postponed indefinitely")
    with pytest.raises(RuleRefusedError, match="under way or completed"):
        make_finding(store, planned)
    done = make_started(store, code="QA-2026-02")
    capa.complete_audit(store, done, outcome="conditional")
    late = make_finding(store, done, code="FND-LATE")  # report arrived after
    assert capa.get_finding(store, late).status == "open"


def test_raise_finding_validation(store: Store) -> None:
    audit_id = make_started(store)
    with pytest.raises(ValidationError, match="severity"):
        make_finding(store, audit_id, severity="spicy")
    with pytest.raises(ValidationError, match="area"):
        make_finding(store, audit_id, area="roof")
    with pytest.raises(ValidationError, match="due_date .* predates"):
        make_finding(store, audit_id, due_date="2026-05-17")  # conducted 05-18
    overdue_at_birth = make_finding(store, audit_id, code="FND-PAST", due_date="2026-05-25")
    finding = capa.get_finding_by_code(store, "FND-PAST")
    assert finding.id == overdue_at_birth and finding.due_date < TODAY
    with pytest.raises(ConflictError, match="already exists"):
        make_finding(store, audit_id, code="FND-PAST")


def test_finding_lifecycle_order(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id)
    with pytest.raises(RuleRefusedError, match="cannot move from open to resolved"):
        capa.resolve_finding(store, finding_id, corrective_action="done")
    with pytest.raises(RuleRefusedError, match="cannot move from open to verified"):
        capa.verify_finding(store, finding_id, verified_by="M. Haddad")
    capa.start_finding(store, finding_id)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        capa.start_finding(store, finding_id)
    capa.resolve_finding(store, finding_id, corrective_action="seal replaced")
    resolved = capa.get_finding(store, finding_id)
    assert resolved.awaiting_verification and resolved.unverified
    assert resolved.resolved_date == TODAY
    capa.verify_finding(store, finding_id, verified_by="M. Haddad")
    verified = capa.get_finding(store, finding_id)
    assert verified.status == "verified" and not verified.unverified
    with pytest.raises(RuleRefusedError, match="cannot move"):
        capa.start_finding(store, finding_id)  # terminal; recurrence is new


def test_resolve_rules(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id)
    capa.start_finding(store, finding_id)
    with pytest.raises(ValidationError, match="corrective_action"):
        capa.resolve_finding(store, finding_id, corrective_action=" ")
    with pytest.raises(ValidationError, match="predates"):
        capa.resolve_finding(
            store, finding_id, corrective_action="seal replaced", resolved_date="2026-05-01"
        )
    with pytest.raises(ValidationError, match="in the future"):
        capa.resolve_finding(
            store, finding_id, corrective_action="seal replaced", resolved_date="2026-06-02"
        )


def test_verify_segregation_and_dates(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id)
    capa.start_finding(store, finding_id)
    capa.resolve_finding(
        store, finding_id, corrective_action="seal replaced", resolved_date="2026-05-28"
    )
    with pytest.raises(RuleRefusedError, match="cannot verify their own"):
        capa.verify_finding(store, finding_id, verified_by="s. okafor")
    with pytest.raises(ValidationError, match="predates resolved_date"):
        capa.verify_finding(store, finding_id, verified_by="M. Haddad", verified_date="2026-05-27")
    with pytest.raises(ValidationError, match="in the future"):
        capa.verify_finding(store, finding_id, verified_by="M. Haddad", verified_date="2026-06-02")
    verified = capa.verify_finding(
        store, finding_id, verified_by="M. Haddad", verified_date="2026-05-30"
    )
    assert verified.verified_by == "M. Haddad"
    assert verified.verified_date == datetime.date(2026, 5, 30)


def test_listing_filters_and_helpers(store: Store) -> None:
    first = make_started(store)
    second = make_started(store, code="QA-2026-02", audit_type="external", scope_area="viability")
    make_finding(store, first, code="FND-A", severity="minor", owner="S. Okafor")
    make_finding(store, first, code="FND-B", severity="critical", owner="J. Lind")
    make_finding(store, second, code="FND-C", severity="major", area="viability", owner="M. Haddad")
    assert [a.code for a in capa.list_audits(store, audit_type="external")] == ["QA-2026-02"]
    assert len(capa.list_findings(store, owner="S. Okafor")) == 1
    assert len(capa.audit_findings(store, first)) == 2
    assert capa.findings_by_status(store, first) == {
        "open": 2,
        "in_progress": 0,
        "resolved": 0,
        "verified": 0,
    }
    outstanding = capa.outstanding_findings(store)
    assert [f.code for f in outstanding] == ["FND-B", "FND-C", "FND-A"]  # worst first
    assert [f.code for f in capa.outstanding_findings(store, severity="major")] == ["FND-C"]
    with pytest.raises(ValidationError, match="severity"):
        capa.list_findings(store, severity="spicy")


def test_records_render_derived(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id)
    audit_row = capa.get_audit(store, audit_id).as_dict()
    assert audit_row["conducted_date"] == "2026-05-18"
    assert audit_row["schedule_variance_days"] == -2
    finding_row = capa.get_finding(store, finding_id).as_dict()
    assert finding_row["unverified"] is True and finding_row["severity_rank"] == 1
    assert finding_row["resolved_date"] is None
