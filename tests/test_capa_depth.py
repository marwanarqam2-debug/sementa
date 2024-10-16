"""CAPA reports, depth, guidance, and the capa CLI group end to end."""

import datetime

import pytest

from conftest import run, run_json, run_ok
from sementa import capa, capa_depth, capa_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_capa import close_finding, make_audit, make_finding, make_started


def seed_programme(store: Store) -> dict[str, int]:
    """Two audits, storage repeating, one critical overdue, one verified."""
    first = make_started(store)  # conducted 2022-05-18, storage
    critical = make_finding(
        store, first, code="FND-CRIT", severity="critical", due_date="2026-05-25"
    )
    minor = make_finding(
        store, first, code="FND-MIN", severity="minor", due_date="2026-06-10", owner="J. Lind"
    )
    second = make_started(store, code="QA-2026-02", audit_type="external", scope_area="viability")
    repeat = make_finding(store, second, code="FND-REP", severity="major", area="storage")
    done = make_finding(store, second, code="FND-DONE", severity="minor", area="viability")
    close_finding(store, done)
    capa.complete_audit(store, second, outcome="conditional")
    return {
        "first": first,
        "second": second,
        "critical": critical,
        "minor": minor,
        "repeat": repeat,
    }


def test_overdue_and_due_soon(store: Store) -> None:
    seed_programme(store)
    overdue = capa_reports.overdue_findings(store)
    assert [row["code"] for row in overdue] == ["FND-CRIT"]
    assert overdue[0]["days_overdue"] == 7  # due 05-25, today 06-01
    soon = capa_reports.due_soon_queue(store)
    assert [row["code"] for row in soon] == ["FND-MIN"]  # due in 9 days
    assert capa_reports.due_soon_queue(store, within_days=3) == []
    with pytest.raises(ValidationError, match="within_days"):
        capa_reports.due_soon_queue(store, within_days=-1)


def test_resolved_still_overdue_until_verified(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id, due_date="2026-05-25")
    capa.start_finding(store, finding_id)
    capa.resolve_finding(
        store, finding_id, corrective_action="seal replaced", resolved_date="2026-05-24"
    )
    assert [row["code"] for row in capa_reports.overdue_findings(store)] == ["FND-1"]
    capa.verify_finding(store, finding_id, verified_by="M. Haddad")
    assert capa_reports.overdue_findings(store) == []


def test_heatmap_and_workload(store: Store) -> None:
    seed_programme(store)
    heatmap = capa_reports.severity_area_heatmap(store)
    areas = {row["area"]: row for row in heatmap["areas"]}
    assert areas["storage"]["critical"] == 1 and areas["storage"]["major"] == 1
    assert areas["storage"]["unverified_total"] == 3
    assert areas["viability"]["verified_total"] == 1
    assert areas["safety"]["unverified_total"] == 0  # grid shape is stable
    workload = capa_reports.owner_workload(store)
    assert workload[0]["owner"] == "S. Okafor"  # overdue critical + major
    assert workload[0]["overdue"] == 1 and workload[0]["critical_or_major"] == 2
    assert workload[0]["next_due"] == "2026-05-25"


def test_outcomes_repeats_ageing(store: Store) -> None:
    seed_programme(store)
    outcomes = {row["audit_type"]: row for row in capa_reports.outcomes_by_type(store)}
    assert outcomes["external"]["conditional"] == 1
    assert outcomes["external"]["pass_rate_percent"] == 0.0
    assert outcomes["internal"]["in_progress"] == 1
    assert outcomes["accreditation"]["pass_rate_percent"] is None
    repeats = capa_reports.repeat_areas(store)
    assert [row["area"] for row in repeats] == ["storage"]
    assert repeats[0]["audits_affected"] == 2
    ageing = capa_reports.ageing_report(store)
    assert ageing["unverified_by_age_band"]["0_30_days"] == 3
    assert ageing["stale_findings"] == []
    later = capa_reports.ageing_report(store, today=datetime.date(2026, 8, 1))
    assert len(later["stale_findings"]) == 3  # conducted 05-18, stale past 60


def test_audit_summary_and_dashboard(store: Store) -> None:
    ids = seed_programme(store)
    make_audit(store, code="QA-2026-03", scheduled_date="2026-05-01")  # slipped
    summary = capa_reports.audit_summary(store, ids["first"])
    assert summary["unverified"] == 2 and summary["overdue"] == 1
    assert summary["recordable_outcomes"] == ["fail"]
    dashboard = capa_reports.capa_dashboard(store)
    assert dashboard["healthy"] is False
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert ("critical" in attention and "slipped" in attention) or "scheduled" in attention
    assert dashboard["audits_by_status"] == {
        "planned": 1,
        "in_progress": 1,
        "completed": 1,
    }


def test_dashboard_healthy_when_current(store: Store) -> None:
    audit_id = make_started(store)
    finding_id = make_finding(store, audit_id, severity="minor", due_date="2026-12-01")
    close_finding(store, finding_id)
    capa.complete_audit(store, audit_id, outcome="pass")
    dashboard = capa_reports.capa_dashboard(store)
    assert dashboard["healthy"] is True and dashboard["attention"] == []


def test_briefings(store: Store) -> None:
    ids = seed_programme(store)
    briefing = capa_depth.briefing(store)
    assert briefing["unverified_critical"] == 1
    assert "critical" in str(briefing["reading"])
    assert briefing["repeat_areas"] == ["storage"]
    audit_reading = capa_depth.audit_briefing(store, ids["second"])
    assert "conditional" in str(audit_reading["reading"])
    planned = make_audit(store, code="QA-2026-09", scheduled_date="2026-05-01")
    assert "date has passed" in str(capa_depth.audit_briefing(store, planned)["reading"])


def test_quality_and_portfolio(store: Store) -> None:
    ids = seed_programme(store)
    quality = capa_depth.audit_quality(store, ids["first"])
    assert quality["score"] == 67.0  # 100 - 25 critical - 8 overdue
    assert any("critical" in line for line in quality["findings"])  # type: ignore[union-attr]
    portfolio = capa_depth.portfolio_quality(store)
    assert portfolio[0]["audit_code"] == "QA-2026-01"  # worst first
    slipped = make_audit(store, code="QA-2026-03", scheduled_date="2026-05-01", notes="")
    slipped_quality = capa_depth.audit_quality(store, slipped)
    slipped_lines = slipped_quality["findings"]  # type: ignore[union-attr]
    assert any("slipped" in line for line in slipped_lines)


def test_previews(store: Store) -> None:
    ids = seed_programme(store)
    preview = capa_depth.complete_preview(store, ids["first"], outcome="pass")
    assert preview["ready"] is False
    assert any("FND-CRIT" in line for line in preview["blockers"])  # type: ignore[union-attr]
    assert capa_depth.complete_preview(store, ids["first"], outcome="fail")["ready"] is True
    verify = capa_depth.verify_preview(store, ids["critical"], verified_by="S. Okafor")
    assert verify["ready"] is False
    assert any("another person" in line for line in verify["blockers"])  # type: ignore[union-attr]
    capa.start_finding(store, ids["critical"])
    capa.resolve_finding(store, ids["critical"], corrective_action="door replaced")
    ready = capa_depth.verify_preview(store, ids["critical"], verified_by="M. Haddad")
    assert ready["ready"] is True and ready["days_since_resolved"] == 0


def test_guidance_and_methods(store: Store) -> None:
    checklist = capa_depth.checklist(store, "verification")
    assert checklist["step_count"] >= 5
    with pytest.raises(ValidationError, match="phase"):
        capa_depth.checklist(store, "lunch")
    terms = capa_depth.glossary(store)["terms"]
    assert len(terms) == 48  # type: ignore[arg-type]
    questions = capa_depth.frequently_asked(store)["questions"]
    assert len(questions) == 24  # type: ignore[arg-type]
    methods = capa_depth.method_notes(store)
    assert methods["finding_stale_days"] == 60
    assert methods["due_warning_days"] == 14


def test_capa_cli_end_to_end(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    run_ok(
        db,
        "capa",
        "plan",
        "--code",
        "QA-2026-01",
        "--audit-type",
        "internal",
        "--scope-area",
        "storage",
        "--auditor",
        "M. Haddad",
        "--scheduled-date",
        "2026-05-20",
    )
    run_ok(db, "capa", "start", "1", "--conducted-date", "2026-05-18")
    run_ok(
        db,
        "capa",
        "raise",
        "--code",
        "FND-1",
        "--audit-id",
        "1",
        "--severity",
        "major",
        "--area",
        "storage",
        "--description",
        "door seal perished",
        "--owner",
        "S. Okafor",
        "--due-date",
        "2026-05-25",
    )
    code, payload = run_json(db, capsys, "capa", "preview-complete", "1", "--outcome", "pass")
    assert code == 0 and payload["ready"] is False  # type: ignore[index]
    assert run(db, "capa", "complete", "1", "--outcome", "pass") == 1
    assert run(db, "capa", "overdue") == 1  # exit 1 while a finding is late
    run_ok(db, "capa", "finding-start", "1")
    run_ok(db, "capa", "resolve", "1", "--corrective-action", "seal replaced")
    assert run(db, "capa", "verify", "1", "--verified-by", "S. Okafor") == 1
    run_ok(db, "capa", "verify", "1", "--verified-by", "M. Haddad")
    run_ok(db, "capa", "complete", "1", "--outcome", "pass")
    assert run(db, "capa", "overdue") == 0
    assert run(db, "capa", "dashboard") == 0
    code, payload = run_json(db, capsys, "capa", "audit-list", "--status", "completed")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, payload = run_json(db, capsys, "capa", "checklist", "fieldwork")
    assert code == 0 and payload["phase"] == "fieldwork"  # type: ignore[index]


def test_verification_queue_ages_claims(store: Store) -> None:
    audit_id = make_started(store)
    older = make_finding(store, audit_id, code="FND-OLD", severity="minor")
    newer = make_finding(store, audit_id, code="FND-NEW", severity="major")
    for finding_id, resolved in ((older, "2026-05-20"), (newer, "2026-05-30")):
        capa.start_finding(store, finding_id)
        capa.resolve_finding(store, finding_id, corrective_action="fixed", resolved_date=resolved)
    queue = capa_reports.verification_queue(store)
    assert [row["code"] for row in queue] == ["FND-OLD", "FND-NEW"]
    assert queue[0]["days_awaiting_verification"] == 12
    capa.verify_finding(store, older, verified_by="M. Haddad")
    assert [row["code"] for row in capa_reports.verification_queue(store)] == ["FND-NEW"]


def test_cancel_completed_refused_and_blocker_wording(store: Store) -> None:
    audit_id = make_started(store)
    make_finding(store, audit_id, severity="critical", due_date="2026-06-20")
    blockers = capa.outcome_blockers(store, audit_id, "conditional")
    assert len(blockers) == 1 and "FND-1" in blockers[0]
    assert "S. Okafor" in blockers[0] and "2026-06-20" in blockers[0]
    capa.complete_audit(store, audit_id, outcome="fail")
    with pytest.raises(Exception, match="cannot move"):
        capa.cancel_audit(store, audit_id, reason="too late")


def test_heatmap_totals_reconcile(store: Store) -> None:
    seed_programme(store)
    heatmap = capa_reports.severity_area_heatmap(store)
    by_severity = heatmap["unverified_by_severity"]
    assert by_severity == {  # type: ignore[comparison-overlap]
        "observation": 0,
        "minor": 1,
        "major": 1,
        "critical": 1,
    }
    total = sum(row["unverified_total"] for row in heatmap["areas"])  # type: ignore[union-attr]
    assert total == len(capa.outstanding_findings(store)) == 3


def test_capa_cli_reports_and_guidance(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    for args in (
        ("capa", "glossary"),
        ("capa", "faq"),
        ("capa", "methods"),
        ("capa", "heatmap"),
        ("capa", "owners"),
        ("capa", "outcomes"),
        ("capa", "repeats"),
        ("capa", "ageing"),
        ("capa", "briefing"),
        ("capa", "verify-queue"),
        ("capa", "portfolio-quality"),
    ):
        code, payload = run_json(db, capsys, *args)
        assert code == 0 and payload is not None, args
    assert run(db, "capa", "dashboard") == 0  # empty programme is healthy
    assert run(db, "capa", "due-soon") == 0
    code, payload = run_json(db, capsys, "capa", "finding-list")
    assert code == 0 and payload == []
