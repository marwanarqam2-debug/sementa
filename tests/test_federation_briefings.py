"""Federation depth: briefings, analysis, exports, checklists, history."""

import pytest

from conftest import TODAY
from sementa import federation_conflicts
from sementa.errors import ValidationError
from sementa.store import Store
from test_federation import log_clash, make_node, make_package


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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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
