"""Federation reporting suites split from test_federation.

Health, performance, ageing, dashboard, CLI, and depth suites read
the nodes and packages the lifecycle suite builds; helpers live in
test_federation so both files construct identical federations.
"""

import typing

import pytest

from conftest import TODAY, run_json_line, run_line
from sementa import federation, federation_conflicts, federation_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_federation import digest, log_clash, make_node, make_package


def test_node_health_and_stale_detection(store: Store) -> None:
    quiet_id = make_node(store)
    federation_conflicts.record_heartbeat(store, quiet_id, seen_date="2026-04-01")
    make_node(store, "NODE-ET")  # active, never seen
    fresh_id = make_node(store, "NODE-TZ", country="TZ")
    federation_conflicts.record_heartbeat(store, fresh_id, seen_date="2026-05-30")
    suspended_id = make_node(store, "NODE-UG", country="UG")
    federation_conflicts.record_heartbeat(store, suspended_id, seen_date="2022-01-15")
    federation.set_node_status(store, suspended_id, status="suspended", reason="paused")
    health = federation_reports.node_health(store, today=TODAY)
    assert health["stale_nodes"] == 2
    assert health["never_seen_active"] == 1
    stale = federation_reports.stale_nodes(store, today=TODAY)
    assert {row["code"] for row in stale} == {"NODE-KE", "NODE-ET"}
    quiet = next(row for row in stale if row["code"] == "NODE-KE")
    assert quiet["days_since_seen"] == 61
    assert federation_reports.stale_nodes(store, stale_days=90, today=TODAY) == [
        row for row in stale if row["code"] == "NODE-ET"
    ]


def test_performance_throughput_and_failure_rate(store: Store) -> None:
    node_id = make_node(store)
    outbound_id = make_package(store, node_id, direction="outbound", prepared_date="2026-05-01")
    federation.send_package(store, outbound_id, sent_date="2026-05-02")
    federation.acknowledge_package(
        store, outbound_id, applied_count=12, acknowledged_date="2026-05-11"
    )
    failed_id = make_package(
        store, node_id, "PKG-2", checksum=digest("e"), prepared_date="2026-05-03"
    )
    federation.close_package(store, failed_id, outcome="failed", reason="checksum mismatch")
    rejected_id = make_package(
        store, node_id, "PKG-3", checksum=digest("f"), prepared_date="2026-05-04"
    )
    federation.close_package(store, rejected_id, outcome="rejected", reason="out of scope")
    make_node(store, "NODE-ET")  # no traffic at all
    rows = {row["code"]: row for row in federation_reports.sync_performance(store)}
    ke = rows["NODE-KE"]
    assert ke["packages"] == 3
    assert ke["completed"] == 1 and ke["failed"] == 1 and ke["rejected"] == 1
    assert ke["failure_rate_percent"] == pytest.approx(66.7)
    assert ke["mean_days_to_close"] == 10.0
    assert rows["NODE-ET"]["failure_rate_percent"] is None
    entities = {row["entity"]: row for row in federation_reports.throughput_by_entity(store)}
    assert entities["accessions"]["declared_records"] == 30
    assert entities["vouchers"]["packages"] == 0
    assert entities["vouchers"]["applied_percent"] is None


def test_conflict_ageing_and_unresolved_queue(store: Store) -> None:
    node_id = make_node(store)
    package_id = make_package(store, node_id, prepared_date="2026-04-20")
    log_clash(store, package_id, detected_date="2026-05-01")
    log_clash(store, package_id, "ACC-0002", detected_date="2026-05-25")
    settled_id = log_clash(store, package_id, "ACC-0003", detected_date="2026-05-26")
    federation_conflicts.resolve_conflict(
        store,
        settled_id,
        resolution="accept_remote",
        resolved_by="curator",
        resolved_date="2026-05-27",
    )
    ageing = federation_reports.conflict_ageing(store, today=TODAY)
    assert ageing["unresolved"] == 2
    assert ageing["buckets"] == {"not_due": 0, "1_30_days": 1, "31_90_days": 1, "over_90_days": 0}
    assert ageing["oldest_age_days"] == 31
    assert ageing["by_entity"] == {"accessions": 2}
    assert ageing["by_resolution"] == {"accept_remote": 1}
    queue = federation_reports.unresolved_conflicts(store, today=TODAY)
    assert [row["record_key"] for row in queue] == ["ACC-0001", "ACC-0002"]
    assert queue[0]["node_code"] == "NODE-KE"
    assert queue[0]["age_days"] == 31


def test_scope_coverage_counts_active_nodes_only(store: Store) -> None:
    make_node(store, scope="passport")
    make_node(store, "NODE-ET", scope="inventory")
    make_node(store, "NODE-TZ", scope="full_collection", activate=False)
    coverage = federation_reports.scope_coverage(store)
    assert coverage["active_nodes"] == 2
    entities = {
        row["entity"]: row for row in typing.cast(list[dict[str, object]], coverage["entities"])
    }
    assert entities["accessions"]["coverage_percent"] == 100.0
    assert entities["seed_lots"]["active_nodes_covering"] == 1
    assert entities["seed_lots"]["coverage_percent"] == 50.0
    assert set(typing.cast(list[str], coverage["uncovered_entities"])) == {
        "vouchers",
        "characterization",
    }


def test_dashboard_pipeline_and_empty_reports(store: Store) -> None:
    empty = federation_reports.federation_dashboard(store, today=TODAY)
    assert empty["healthy"] is True
    assert federation_reports.sync_performance(store) == []
    assert federation_reports.scope_coverage(store)["active_nodes"] == 0
    node_id = make_node(store)
    federation_conflicts.record_heartbeat(store, node_id, seen_date="2026-03-01")
    package_id = make_package(store, node_id, prepared_date="2026-05-01")
    log_clash(store, package_id, detected_date="2026-05-03")
    pipeline = federation_reports.package_pipeline(store, today=TODAY)
    assert pipeline["awaiting_application"] == 1
    assert pipeline["awaiting_acknowledgement"] == 0
    dashboard = federation_reports.federation_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = " ".join(typing.cast(list[str], dashboard["attention"]))
    assert "silent" in attention
    assert "unresolved" in attention
    assert "awaiting application" in attention


def test_listing_filters(store: Store) -> None:
    node_id = make_node(store)
    make_node(store, "NODE-ET", scope="passport", activate=False)
    assert [row.code for row in federation.list_nodes(store, status="active")] == ["NODE-KE"]
    assert [row.code for row in federation.list_nodes(store, country="KE")] == [
        "NODE-ET",
        "NODE-KE",
    ]
    package_id = make_package(store, node_id)
    make_package(store, node_id, "PKG-2", direction="outbound", checksum=digest("c"))
    inbound = federation.list_packages(store, direction="inbound")
    assert [row.id for row in inbound] == [package_id]
    log_clash(store, package_id)
    assert len(federation.list_conflicts(store, state="unresolved")) == 1
    assert federation.list_conflicts(store, state="resolved") == []
    with pytest.raises(ValidationError, match="status"):
        federation.list_nodes(store, status="bogus")


def test_federation_cli_flow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert (
        run_line(
            db,
            "federation invite --code NODE-KE --name KenyaGenebank"
            " --country KE --endpoint-reference sftp://ke.example/drop"
            " --trust standard --scope full_collection",
        )
        == 0
    )
    assert run_line(db, "federation node-status 1 --status active") == 0
    assert (
        run_line(
            db,
            f"federation prepare --code PKG-1 --node-id 1 --direction inbound"
            f" --checksum {digest('a')} --accessions 10 --taxa 2",
        )
        == 0
    )
    assert (
        run_line(
            db,
            "federation conflict 1 --entity accessions --record-key ACC-0001"
            " --local-summary 'Triticum aestivum'"
            " --remote-summary 'Triticum durum'",
        )
        == 0
    )
    assert run_line(db, "federation apply 1") == 1  # unresolved conflict blocks
    code, payload = run_json_line(db, capsys, "federation unresolved")
    assert code == 1
    assert len(typing.cast(list[object], payload)) == 1
    assert (
        run_line(db, "federation resolve 1 --resolution keep_local" " --resolved-by curator") == 0
    )
    assert run_line(db, "federation apply 1 --applied-accessions 9 --applied-taxa 2") == 0
    code, payload = run_json_line(db, capsys, "federation package 1")
    assert code == 0
    package = typing.cast(dict[str, object], payload)["package"]
    assert typing.cast(dict[str, object], package)["applied_total"] == 11
    assert (
        run_line(
            db,
            "federation prepare --code PKG-2 --node-id 1 --direction inbound"
            " --checksum xyz --accessions 1",
        )
        == 2
    )
    assert run_line(db, "federation heartbeat 1 --seen-date 2022-04-01") == 0
    assert run_line(db, "federation stale") == 1
    code, payload = run_json_line(db, capsys, "federation health")
    assert code == 0
    assert typing.cast(dict[str, object], payload)["stale_nodes"] == 1
    assert run_line(db, "federation dashboard") == 1
    assert run_line(db, "federation node-status 1 --status suspended --reason audit") == 0
    assert (
        run_line(
            db,
            f"federation prepare --code PKG-3 --node-id 1 --direction outbound"
            f" --checksum {digest('b')} --accessions 5",
        )
        == 1
    )
    for command in (
        "nodes",
        "packages",
        "conflicts",
        "performance",
        "throughput",
        "ageing",
        "coverage",
        "pipeline",
    ):
        code, _payload = run_json_line(db, capsys, f"federation {command}")
        assert code == 0, command


def test_federation_briefings(store: Store) -> None:
    from sementa import federation_briefing

    node_id = make_node(store)
    package_id = make_package(store, node_id)
    briefing = federation_briefing.node_briefing(store, node_id, today=TODAY)
    assert briefing.startswith("NODE NODE-KE -- Kenya Genebank (KE)")
    assert "trust standard; scope full_collection" in briefing
    manifest = federation_briefing.package_manifest(store, package_id)
    assert manifest.startswith("SYNC PACKAGE MANIFEST PKG-1")
    assert "accessions: declared 10" in manifest
    assert federation_briefing.conflict_docket(store, today=TODAY).startswith("No unresolved")
    log_clash(store, package_id)
    docket = federation_briefing.conflict_docket(store, today=TODAY)
    assert "UNRESOLVED CONFLICTS: 1" in docket
    assert "local:" in docket


def test_federation_analysis(store: Store) -> None:
    from sementa import federation_analysis

    node_id = make_node(store)
    package_id = make_package(store, node_id)
    federation_conflicts.apply_package(store, package_id)
    reliability = federation_analysis.node_reliability(store)
    assert reliability[0]["node_code"] == "NODE-KE"
    assert reliability[0]["success_percent"] == 100.0
    balance = federation_analysis.exchange_balance(store)
    assert balance[0]["balance"] == "receiving_only"
    assert balance[0]["inbound_records"] == 12
    drift = federation_analysis.schema_drift(store)
    assert drift["local_schema_version"] == store.schema_version
    review = federation_analysis.trust_review(store)
    assert review[0]["recommendation"] == "trust_matches_behaviour"


def test_federation_exports(store: Store) -> None:
    from sementa import federation_export

    node_id = make_node(store)
    make_package(store, node_id)
    nodes = federation_export.nodes_csv(store)
    assert nodes.splitlines()[0].startswith("code,name,status")
    assert "NODE-KE,Kenya Genebank,active,standard,full_collection" in nodes
    packages = federation_export.packages_csv(store)
    assert "PKG-1,NODE-KE,inbound,prepared" in packages
    conflicts = federation_export.conflicts_csv(store)
    assert conflicts.splitlines()[0].startswith("package_code,entity")
    certificate = federation_export.node_certificate(store, node_id)
    assert certificate.startswith("FEDERATION NODE CERTIFICATE")
    assert "trust: standard" in certificate


def test_federation_checklists(store: Store) -> None:
    from sementa import federation_checklist

    applying = federation_checklist.checklist(store, "applying")
    assert applying["step_count"] == 12
    assert "checksum" in applying["steps"][0]["instruction"]  # type: ignore[index]
    scope = federation_checklist.scope_guidance(store, "passport")
    assert any("identity only" in line for line in scope["instructions"])  # type: ignore[union-attr]
    terms = {row["term"]: row["meaning"] for row in federation_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "gates conflict waivers" in terms["trust_level"]
    questions = federation_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 12  # type: ignore[arg-type]
    with pytest.raises(ValidationError, match="phase"):
        federation_checklist.checklist(store, "auditing")


def test_federation_history(store: Store) -> None:
    from sementa import federation_history

    node_id = make_node(store)
    make_package(store, node_id)
    timeline = federation_history.node_timeline(store, node_id)
    assert timeline[0]["event"] == "invited"
    assert any(row["event"] == "package_inbound" for row in timeline)
    history = federation_history.portfolio_history(store)
    assert history["total_nodes"] == 1
    assert history["active_nodes"] == 1
    report = federation_history.annual_report(store, 2022, today=TODAY)
    assert report.startswith("FEDERATION ANNUAL REPORT 2022")
    assert "Packages prepared in 2022: 1." in report
