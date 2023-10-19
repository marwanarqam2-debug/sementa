"""Federation nodes, sync packages, conflicts, heartbeats, reports."""

import typing

import pytest

from conftest import TODAY, run_json_line, run_line
from sementa import federation, federation_conflicts, federation_reports
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.safety import create_site
from sementa.store import Store


def digest(char: str) -> str:
    return char * 64


def make_node(
    store: Store, code: str = "NODE-KE", *, activate: bool = True, **overrides: object
) -> int:
    fields: dict[str, object] = dict(
        code=code,
        name="Kenya Genebank",
        country="KE",
        endpoint_reference="sftp://ke.example/federation",
        trust_level="standard",
        scope="full_collection",
        invited_date="2026-01-10",
    )
    node = federation.invite_node(store, **{**fields, **overrides})  # type: ignore[arg-type]
    if activate:
        federation.set_node_status(store, node.id, status="active")
    return node.id


def make_package(store: Store, node_id: int, code: str = "PKG-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        node_id=node_id,
        direction="inbound",
        checksum=digest("a"),
        counts={"accessions": 10, "taxa": 2},
        prepared_date="2026-05-20",
    )
    return federation.prepare_package(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def test_invite_activate_and_partner_site_link(store: Store) -> None:
    site = create_site(store, code="SITE-KE", name="Kenya vault", country="KE")
    node_id = make_node(store, activate=False, partner_site_id=site.id)
    node = federation.get_node(store, node_id)
    assert node.status == "invited"
    assert node.syncable is False
    assert federation.get_node_by_code(store, "NODE-KE").id == node_id
    active = federation.set_node_status(store, node_id, status="active")
    assert active.syncable is True
    summary = federation_reports.node_summary(store, node_id, today=TODAY)
    assert summary["partner_site_code"] == "SITE-KE"
    assert summary["stale"] is True  # active but never heard from
    assert "seed_lots" in typing.cast(list[str], summary["scope_entities"])
    with pytest.raises(ConflictError, match="already exists"):
        make_node(store)
    with pytest.raises(NotFoundError):
        make_node(store, "NODE-XX", partner_site_id=9999)
    with pytest.raises(ValidationError, match="country"):
        make_node(store, "NODE-YY", country="KEN")
    with pytest.raises(ValidationError, match="trust_level"):
        make_node(store, "NODE-ZZ", trust_level="absolute")


def test_activation_needs_endpoint_and_transitions_hold(store: Store) -> None:
    bare_id = make_node(store, endpoint_reference="", activate=False)
    with pytest.raises(RuleRefusedError, match="endpoint"):
        federation.set_node_status(store, bare_id, status="active")
    with pytest.raises(RuleRefusedError, match="cannot move"):
        federation.set_node_status(store, bare_id, status="suspended", reason="pause")
    node_id = make_node(store, "NODE-ET")
    with pytest.raises(ValidationError, match="reason"):
        federation.set_node_status(store, node_id, status="suspended")
    suspended = federation.set_node_status(
        store, node_id, status="suspended", reason="audit under way"
    )
    assert suspended.status == "suspended"
    federation.set_node_status(store, node_id, status="active")
    package_id = make_package(store, node_id)
    with pytest.raises(RuleRefusedError, match="in flight"):
        federation.set_node_status(store, node_id, status="retired", reason="closing")
    federation.close_package(store, package_id, outcome="failed", reason="corrupt file")
    retired = federation.set_node_status(store, node_id, status="retired", reason="closing")
    assert retired.status == "retired"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        federation.set_node_status(store, node_id, status="active")
    with pytest.raises(RuleRefusedError, match="retired"):
        federation_conflicts.record_heartbeat(store, node_id)


def test_prepare_package_rules(store: Store) -> None:
    invited_id = make_node(store, activate=False)
    with pytest.raises(RuleRefusedError, match="invited"):
        make_package(store, invited_id)
    node_id = make_node(store, "NODE-ET", scope="passport")
    with pytest.raises(ValidationError, match="checksum"):
        make_package(store, node_id, checksum="not-a-digest")
    with pytest.raises(ValidationError, match="at least one"):
        make_package(store, node_id, counts={"accessions": 0})
    with pytest.raises(ValidationError, match="unknown entities"):
        make_package(store, node_id, counts={"chambers": 3})
    with pytest.raises(RuleRefusedError, match="outside"):
        make_package(store, node_id, counts={"seed_lots": 3})
    with pytest.raises(RuleRefusedError, match="ahead of this database"):
        make_package(store, node_id, schema_version=store.schema_version + 1)
    package_id = make_package(store, node_id, checksum=f"sha256:{digest('b').upper()}")
    package = federation.get_package(store, package_id)
    assert package.checksum == digest("b")
    assert package.declared_total == 12
    assert package.schema_version == store.schema_version
    with pytest.raises(ConflictError, match="already registered"):
        make_package(store, node_id, "PKG-2", checksum=digest("b"))
    federation.close_package(store, package_id, outcome="failed", reason="lost in transit")
    retry_id = make_package(store, node_id, "PKG-2", checksum=digest("b"))
    assert federation.get_package(store, retry_id).status == "prepared"
    federation.set_node_status(store, node_id, status="suspended", reason="investigation")
    with pytest.raises(RuleRefusedError, match="suspended"):
        make_package(store, node_id, "PKG-3", checksum=digest("c"))


def test_outbound_lifecycle_and_acknowledgement_counts(store: Store) -> None:
    node_id = make_node(store)
    package_id = make_package(store, node_id, direction="outbound")
    with pytest.raises(RuleRefusedError, match="acknowledged, not applied"):
        federation_conflicts.apply_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="fail it instead"):
        federation.close_package(store, package_id, outcome="rejected", reason="no")
    sent = federation.send_package(store, package_id, sent_date="2026-05-21")
    assert sent.status == "sent"
    with pytest.raises(RuleRefusedError, match="declared 12"):
        federation.acknowledge_package(store, package_id, applied_count=13)
    acked = federation.acknowledge_package(
        store, package_id, applied_count=11, acknowledged_date="2026-05-25"
    )
    assert acked.status == "acknowledged"
    assert acked.applied_total == 11
    summary = federation_reports.package_summary(store, package_id)
    assert summary["node_code"] == "NODE-KE"
    assert summary["applied_percent"] == pytest.approx(91.7)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        federation.send_package(store, package_id)


def test_inbound_apply_counts_cannot_exceed_declared(store: Store) -> None:
    node_id = make_node(store)
    package_id = make_package(store, node_id)
    with pytest.raises(RuleRefusedError, match="cannot be sent"):
        federation.send_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="apply it"):
        federation.acknowledge_package(store, package_id)
    with pytest.raises(RuleRefusedError, match="declared 10"):
        federation_conflicts.apply_package(store, package_id, applied_counts={"accessions": 11})
    with pytest.raises(RuleRefusedError, match="declared 0"):
        federation_conflicts.apply_package(store, package_id, applied_counts={"vouchers": 1})
    applied = federation_conflicts.apply_package(
        store, package_id, applied_counts={"accessions": 9, "taxa": 2}, applied_date="2026-05-28"
    )
    assert applied.status == "applied"
    assert applied.applied_total == 11
    counts = {
        row.entity: row.applied_count for row in federation.list_package_counts(store, package_id)
    }
    assert counts == {"accessions": 9, "taxa": 2}
    with pytest.raises(RuleRefusedError, match="cannot move"):
        federation_conflicts.apply_package(store, package_id)
    full_id = make_package(store, node_id, "PKG-2", checksum=digest("d"))
    assert federation_conflicts.apply_package(store, full_id).applied_total == 12


def log_clash(store: Store, package_id: int, key: str = "ACC-0001", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        entity="accessions",
        record_key=key,
        local_summary="Triticum aestivum, ET origin",
        remote_summary="Triticum durum, ET origin",
        detected_date="2026-05-22",
    )
    conflict = federation_conflicts.log_conflict(  # type: ignore[arg-type]
        store, package_id, **{**fields, **overrides}
    )
    return conflict.id


def test_conflicts_block_apply_until_resolved_or_waived(store: Store) -> None:
    node_id = make_node(store)
    package_id = make_package(store, node_id)
    conflict_id = log_clash(store, package_id)
    with pytest.raises(ConflictError, match="already logged"):
        log_clash(store, package_id)
    with pytest.raises(RuleRefusedError, match="unresolved conflict"):
        federation_conflicts.apply_package(store, package_id)
    resolved = federation_conflicts.resolve_conflict(
        store,
        conflict_id,
        resolution="keep_local",
        resolved_by="curator",
        resolved_date="2026-05-24",
    )
    assert resolved.state == "resolved"
    assert resolved.resolution == "keep_local"
    with pytest.raises(RuleRefusedError, match="do not reopen"):
        federation_conflicts.resolve_conflict(
            store, conflict_id, resolution="accept_remote", resolved_by="curator"
        )
    second_id = log_clash(store, package_id, "ACC-0002")
    with pytest.raises(ValidationError, match="reason"):
        federation_conflicts.apply_package(
            store, package_id, waiver_reason=" ", waived_by="curator"
        )
    applied = federation_conflicts.apply_package(
        store,
        package_id,
        waiver_reason="duplicate passport data, known",
        waived_by="curator",
        applied_date="2026-05-29",
    )
    assert applied.status == "applied"
    waived = federation.get_conflict(store, second_id)
    assert waived.state == "waived"
    assert waived.waiver_reason == "duplicate passport data, known"
    with pytest.raises(RuleRefusedError, match="awaiting application"):
        log_clash(store, package_id, "ACC-0003")


def test_provisional_node_conflicts_cannot_be_waived(store: Store) -> None:
    node_id = make_node(store, trust_level="provisional")
    package_id = make_package(store, node_id)
    conflict_id = log_clash(store, package_id)
    with pytest.raises(RuleRefusedError, match="provisional"):
        federation_conflicts.waive_conflict(
            store, conflict_id, reason="looks fine", waived_by="curator"
        )
    with pytest.raises(RuleRefusedError, match="provisional"):
        federation_conflicts.apply_package(
            store, package_id, waiver_reason="looks fine", waived_by="curator"
        )
    federation_conflicts.resolve_conflict(
        store, conflict_id, resolution="merge_manual", resolved_by="curator"
    )
    assert federation_conflicts.apply_package(store, package_id).status == "applied"


def test_heartbeat_tracking_and_schema_reporting(store: Store) -> None:
    node_id = make_node(store)
    beat = federation_conflicts.record_heartbeat(
        store,
        node_id,
        seen_date="2026-05-30",
        reported_schema_version=store.schema_version + 2,
        note="nightly ping",
    )
    assert beat.seen_date.isoformat() == "2026-05-30"
    node = federation.get_node(store, node_id)
    assert node.last_seen_date is not None and node.last_seen_date.isoformat() == "2026-05-30"
    assert node.last_schema_version == store.schema_version + 2
    summary = federation_reports.node_summary(store, node_id, today=TODAY)
    assert summary["days_since_seen"] == 2
    assert summary["stale"] is False
    assert summary["schema_ahead"] is True
    assert summary["heartbeats"] == 1
    with pytest.raises(RuleRefusedError, match="predates"):
        federation_conflicts.record_heartbeat(store, node_id, seen_date="2026-05-01")
    with pytest.raises(ValidationError, match="future"):
        federation_conflicts.record_heartbeat(store, node_id, seen_date="2026-07-01")
    federation.set_node_status(store, node_id, status="suspended", reason="review")
    federation_conflicts.record_heartbeat(store, node_id, seen_date="2026-06-01")
    assert len(federation.list_heartbeats(store, node_id)) == 2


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
    assert applying["step_count"] == 8
    assert "checksum" in applying["steps"][0]["instruction"]  # type: ignore[index]
    scope = federation_checklist.scope_guidance(store, "passport")
    assert any("identity only" in line for line in scope["instructions"])  # type: ignore[union-attr]
    terms = {row["term"]: row["meaning"] for row in federation_checklist.glossary(store)["terms"]}  # type: ignore[union-attr]
    assert "gates conflict waivers" in terms["trust_level"]
    questions = federation_checklist.frequently_asked(store)["questions"]
    assert len(questions) == 6  # type: ignore[arg-type]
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
    assert payload["step_count"] == 8  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "federation quality 1")
    assert payload["node_code"] == "NODE-KE"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "federation annual 2022")
    assert "FEDERATION ANNUAL REPORT 2022" in str(payload)
    code, payload = run_json_line(db, capsys, "federation certificate 1")
    assert "FEDERATION NODE CERTIFICATE" in str(payload)
    code, payload = run_json_line(db, capsys, "federation preview-retirement 1")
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
    assert len(terms) == 10  # type: ignore[arg-type]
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
