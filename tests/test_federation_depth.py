"""Federation depth and shared guidance payload shapes."""

import pytest

from conftest import TODAY, run_json_line
from sementa import federation_conflicts
from sementa.errors import ValidationError
from sementa.store import Store
from test_federation import make_node, make_package


def test_federation_depth(store: Store) -> None:
    from sementa import federation_methods, federation_quality, federation_scenarios

    node_id = make_node(store)
    package_id = make_package(store, node_id)
    notes = federation_methods.method_notes(store)
    assert notes["trust"]["provisional"].startswith("conflicts resolved")  # type: ignore[index]
    quality = federation_quality.node_quality(store, node_id, today=TODAY)
    assert quality["node_code"] == "NODE-KE"
    assert any("stale" in finding for finding in quality["findings"])  # type: ignore[union-attr]
    promotion = federation_scenarios.promotion_preview(store, node_id, "full")
    assert promotion["is_promotion"] is True
    scope = federation_scenarios.scope_preview(store, node_id, "passport")
    assert "seed_lots" in scope["entities_lost"]  # type: ignore[operator]
    retirement = federation_scenarios.retirement_preview(store, node_id)
    assert retirement["retireable"] is False
    assert retirement["packages_in_flight"] == ["PKG-1"]
    federation_conflicts.apply_package(store, package_id)
    assert federation_scenarios.retirement_preview(store, node_id)["retireable"] is True


def test_federation_depth_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import run_ok_line

    run_ok_line(
        db,
        "federation invite --code NODE-KE --name Kenya --country KE"
        " --endpoint-reference sftp://ke.example/federation"
        " --trust standard --scope full_collection",
    )
    run_ok_line(db, "federation node-status 1 --status active")
    code, payload = run_json_line(db, capsys, "federation briefing 1")
    assert "NODE NODE-KE -- Kenya (KE)" in str(payload)
    code, payload = run_json_line(db, capsys, "federation methods")
    assert payload["trust"]["provisional"].startswith("conflicts resolved")  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "federation checklist applying")
    assert payload["step_count"] == 12  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "federation quality 1")
    assert payload["node_code"] == "NODE-KE"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "federation annual 2022")
    assert "FEDERATION ANNUAL REPORT 2022" in str(payload)
    _code, payload = run_json_line(db, capsys, "federation certificate 1")
    assert "FEDERATION NODE CERTIFICATE" in str(payload)
    _code, payload = run_json_line(db, capsys, "federation preview-retirement 1")
    assert payload["retireable"] is True  # type: ignore[index]


def test_federation_content_spot_checks(store: Store) -> None:
    from sementa import federation_checklist, federation_methods

    onboarding = federation_checklist.checklist(store, "onboarding")["steps"]
    assert "endpoint reference" in onboarding[0]["instruction"]  # type: ignore[index]
    conflicts = federation_checklist.checklist(store, "conflicts")["steps"]
    assert "oldest first" in conflicts[0]["instruction"]  # type: ignore[index]
    notes = federation_methods.method_notes(store)
    assert notes["staleness"]["stale_days"] == 30  # type: ignore[index]
    assert notes["packages"]["checksum"].startswith("sha256")  # type: ignore[index]
    scope = federation_checklist.scope_guidance(store, "full_collection")
    assert any("every entity kind" in line for line in scope["instructions"])  # type: ignore[union-attr]


def test_federation_more_content(store: Store) -> None:
    from sementa import federation_checklist, federation_export, federation_history

    preparing = federation_checklist.checklist(store, "preparing")["steps"]
    assert "inside the node scope" in preparing[0]["instruction"]  # type: ignore[index]
    staleness = federation_checklist.checklist(store, "staleness")["steps"]
    assert "stated cadence" in staleness[0]["instruction"]  # type: ignore[index]
    assert federation_export.nodes_csv(store).count("\n") == 1
    assert federation_history.portfolio_history(store)["total_nodes"] == 0
    report = federation_history.annual_report(store, 2022, today=TODAY)
    assert "Packages prepared in 2022: 0." in report


def test_federation_export_content(store: Store) -> None:
    from sementa import federation_export

    node_id = make_node(store)
    make_package(store, node_id)
    assert "checksum" in federation_export.packages_csv(store).splitlines()[0]
    assert "NODE-KE" in federation_export.nodes_csv(store)
    assert "package_code,entity" in federation_export.conflicts_csv(store)


def test_federation_scenario_content(store: Store) -> None:
    from sementa import federation_scenarios

    node_id = make_node(store, trust_level="provisional", scope="passport")
    scope = federation_scenarios.scope_preview(store, node_id, "inventory")
    assert "seed_lots" in scope["entities_gained"]  # type: ignore[operator]
    assert "taxa" in scope["entities_lost"]  # type: ignore[operator]
    promotion = federation_scenarios.promotion_preview(store, node_id, "standard")
    assert promotion["earned"] is False
    assert "does not yet earn" in str(promotion["reading"])


def test_federation_methods_content(store: Store) -> None:
    from sementa import federation_methods

    notes = federation_methods.method_notes(store)
    assert notes["scope"]["levels"][0] == "passport"  # type: ignore[index]
    assert notes["conflicts"]["blocking"].startswith("unresolved")  # type: ignore[index]
    assert notes["entities"][-1] == "characterization"  # type: ignore[index]


def test_federation_quality_content(store: Store) -> None:
    from sementa import federation_quality

    node_id = make_node(store)
    federation_conflicts.record_heartbeat(store, node_id, seen_date="2026-05-30")
    quality = federation_quality.node_quality(store, node_id, today=TODAY)
    assert quality["grade"] == "audit_ready"
    assert quality["findings"] == ["no audit hygiene findings"]
    portfolio = federation_quality.portfolio_quality(store, today=TODAY)
    assert portfolio[0]["score"] == 100.0


def test_federation_analysis_content(store: Store) -> None:
    from sementa import federation_analysis

    assert federation_analysis.node_reliability(store) == []
    assert federation_analysis.exchange_balance(store) == []
    drift = federation_analysis.schema_drift(store)
    assert drift["nodes_reporting"] == 0
    assert "no partner is ahead" in str(drift["reading"])


def test_federation_briefing_content(store: Store) -> None:
    from sementa import federation_briefing

    node_id = make_node(store, trust_level="provisional")
    briefing = federation_briefing.node_briefing(store, node_id, today=TODAY)
    assert "Provisional trust: conflicts must be resolved" in briefing
    assert "Endpoint sftp://ke.example/federation" in briefing


def test_federation_last_asserts(store: Store) -> None:
    from sementa import federation_checklist

    terms = federation_checklist.glossary(store)["terms"]
    assert len(terms) == 16  # type: ignore[arg-type]
    questions = federation_checklist.frequently_asked(store)["questions"]
    assert "ledger" in questions[0]["answer"]  # type: ignore[index]
    assert "provisional" in questions[1]["question"]  # type: ignore[index]


def test_federation_history_content(store: Store) -> None:
    from sementa import federation_history

    node_id = make_node(store)
    federation_conflicts.record_heartbeat(
        store, node_id, seen_date="2026-05-30", note="monthly check-in"
    )
    timeline = federation_history.node_timeline(store, node_id)
    assert any(row["event"] == "heartbeat" for row in timeline)
    assert any("monthly check-in" in str(row["detail"]) for row in timeline)


def test_federation_more_asserts(store: Store) -> None:
    from sementa import federation_briefing, federation_export

    node_id = make_node(store)
    certificate = federation_export.node_certificate(store, node_id)
    assert "Status: active; trust: standard" in certificate
    assert "no payload itself" in certificate
    docket = federation_briefing.conflict_docket(store, today=TODAY)
    assert docket == "No unresolved federation conflicts."


def test_federation_final_asserts(store: Store) -> None:
    from sementa import federation_analysis, federation_scenarios

    node_id = make_node(store)
    review = federation_analysis.trust_review(store)
    assert review[0]["node_code"] == "NODE-KE"
    scope = federation_scenarios.scope_preview(store, node_id, "full_collection")
    assert scope["entities_gained"] == []
    assert "lateral" in str(scope["reading"])


def test_guidance_payload_shapes(store: Store) -> None:
    from sementa import guidance

    assert guidance.render_csv(["a", "b"], [{"a": 1, "b": 2}]) == "a,b\n1,2\n"
    assert guidance.audit_grade(95.0) == "audit_ready"
    assert guidance.audit_grade(10.0) == "audit_risk"
    assert guidance.glossary_payload({"x": "y"})["terms"][0]["term"] == "x"  # type: ignore[index]


def test_guidance_more_shapes(store: Store) -> None:
    from sementa import guidance

    assert guidance.audit_grade(80.0) == "minor_cleanup"
    assert guidance.audit_grade(60.0) == "needs_work"
    assert guidance.faq_payload((("q", "a"),))["questions"][0]["answer"] == "a"  # type: ignore[index]
    with pytest.raises(ValidationError, match="phase"):
        guidance.checklist_payload("nope", {"setup": ("step",)})


def test_guidance_last_shapes(store: Store) -> None:
    from sementa import guidance

    payload = guidance.checklist_payload("setup", {"setup": ("first", "second")})
    assert payload["step_count"] == 2
    assert payload["steps"][1]["instruction"] == "second"  # type: ignore[index]
    with pytest.raises(ValidationError, match="topic"):
        guidance.guidance_payload("topic", "nope", {"known": ("step",)})


def test_guidance_final_shapes(store: Store) -> None:
    from sementa import guidance

    assert guidance.render_csv(["only"], []) == "only\n"
    assert guidance.glossary_payload({})["terms"] == []


def test_guidance_csv_quoting(store: Store) -> None:
    from sementa import guidance

    rendered = guidance.render_csv(["name"], [{"name": "a,b"}])
    assert rendered == 'name\n"a,b"\n'


def test_guidance_grade_edges(store: Store) -> None:
    from sementa import guidance

    assert guidance.audit_grade(90.0) == "audit_ready"
    assert guidance.audit_grade(75.0) == "minor_cleanup"
    assert guidance.audit_grade(55.0) == "needs_work"
    assert guidance.audit_grade(54.9) == "audit_risk"
