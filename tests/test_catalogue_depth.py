"""Catalogue depth: briefings, analysis, guidance, quality, history."""

import pytest

from conftest import TODAY, run_json_line, seed_cli_accession
from sementa.store import Store
from test_catalogue import make_edition, published_edition


def test_catalogue_depth_briefings(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_briefing

    edition_id = published_edition(store, stocked["accession"])
    briefing = catalogue_briefing.edition_briefing(store, edition_id, today=TODAY)
    assert "EDITION CAT-2026" in briefing
    assert "never exact counts" in briefing
    manifest = catalogue_briefing.release_manifest(store, edition_id)
    assert "No rendering has been issued yet." in manifest
    docket = catalogue_briefing.curation_docket(store, edition_id)
    assert "No exclusions or thin featured entries." in docket


def test_catalogue_depth_analysis(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_analysis

    edition_id = published_edition(store, stocked["accession"])
    reach = catalogue_analysis.audience_reach(store)
    public = next(row for row in reach if row["audience"] == "public")
    assert public["published"] == 1
    bands = catalogue_analysis.band_distribution(store, edition_id)
    assert bands["included"] == 1
    balance = catalogue_analysis.featured_balance(store, edition_id)
    assert balance["families"] == 1
    assert catalogue_analysis.licence_review(store, today=TODAY) == []


def test_catalogue_depth_guidance(store: Store) -> None:
    from sementa import catalogue_checklist, catalogue_methods

    steps = catalogue_checklist.checklist(store, "publishing")["steps"]
    assert "supersede" in steps[-1]["instruction"]  # type: ignore[index]
    guidance = catalogue_checklist.audience_guidance(store, "public")
    assert "bands only" in guidance["instructions"][0]  # type: ignore[index]
    assert len(catalogue_checklist.glossary(store)["terms"]) == 10  # type: ignore[arg-type]
    notes = catalogue_methods.method_notes(store)
    assert notes["staleness"]["stale_days"] == 365  # type: ignore[index]
    assert notes["band_example"] == "low"


def test_catalogue_depth_quality_scenarios(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_quality, catalogue_scenarios

    edition_id = published_edition(store, stocked["accession"])
    quality = catalogue_quality.edition_quality(store, edition_id, today=TODAY)
    assert quality["grade"] in ("audit_ready", "minor_cleanup")
    successor = catalogue_scenarios.successor_preview(store, edition_id)
    assert successor["included"] == 1
    audience = catalogue_scenarios.audience_preview(store, edition_id, "internal")
    assert audience["widening"] is False
    withdrawal = catalogue_scenarios.withdrawal_preview(store, edition_id)
    assert withdrawal["releases_issued"] == 0


def test_catalogue_depth_history(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_history

    edition_id = published_edition(store, stocked["accession"])
    timeline = catalogue_history.edition_timeline(store, edition_id)
    assert {row["event"] for row in timeline} == {"created", "published"}
    history = catalogue_history.portfolio_history(store)
    assert history["total_editions"] == 1
    report = catalogue_history.annual_report(store, 2022, today=TODAY)
    assert "CATALOGUE ANNUAL REPORT 2022" in report


def test_catalogue_depth_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import run_ok_line

    seed_cli_accession(db)
    run_ok_line(
        db,
        "catalogue create --code CAT-CLI --title Cli --version-label 1" " --editor Curator",
    )
    run_ok_line(db, "catalogue curate 1 --accession-id 1 --featured")
    code, payload = run_json_line(db, capsys, "catalogue briefing 1")
    assert "EDITION CAT-CLI" in str(payload)
    code, payload = run_json_line(db, capsys, "catalogue methods")
    assert payload["staleness"]["stale_days"] == 365  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "catalogue checklist curating")
    assert payload["step_count"] == 5  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "catalogue quality 1")
    assert payload["edition_code"] == "CAT-CLI"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "catalogue annual 2022")
    assert "CATALOGUE ANNUAL REPORT 2022" in str(payload)
    code, payload = run_json_line(db, capsys, "catalogue preview-withdrawal 1")
    assert payload["releases_issued"] == 0  # type: ignore[index]


def test_catalogue_content_spot_checks(store: Store) -> None:
    from sementa import catalogue_checklist, catalogue_methods

    releasing = catalogue_checklist.checklist(store, "releasing")["steps"]
    assert "checksum" in releasing[1]["instruction"]  # type: ignore[index]
    superseding = catalogue_checklist.checklist(store, "superseding")["steps"]
    assert "supersedes" in superseding[0]["instruction"]  # type: ignore[index]
    notes = catalogue_methods.method_notes(store)
    assert notes["bands"]["public_rule"].startswith("bands render")  # type: ignore[index]
    questions = catalogue_checklist.frequently_asked(store)["questions"]
    assert "successor" in questions[1]["answer"]  # type: ignore[index]


def test_catalogue_more_content(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_analysis, catalogue_briefing

    edition_id = make_edition(store, embargo_until="2026-09-01")
    briefing = catalogue_briefing.edition_briefing(store, edition_id, today=TODAY)
    assert "embargoed" in briefing
    bands = catalogue_analysis.band_distribution(store, edition_id)
    assert "nothing is being promised" in str(bands["reading"])
    balance = catalogue_analysis.featured_balance(store, edition_id)
    assert balance["featured"] == 0


def test_catalogue_depth_final_asserts(store: Store, stocked: dict[str, int]) -> None:
    from sementa import catalogue_analysis, catalogue_quality

    edition_id = make_edition(store, code="CAT-EMPTY", editor="")
    quality = catalogue_quality.edition_quality(store, edition_id, today=TODAY)
    assert "no named editor" in quality["findings"]  # type: ignore[operator]
    assert "no included entries" in quality["findings"]  # type: ignore[operator]
    review = catalogue_analysis.licence_review(store, today=TODAY)
    assert review == []
    portfolio = catalogue_quality.portfolio_quality(store, today=TODAY)
    assert portfolio[0]["edition_code"] == "CAT-EMPTY"


def test_catalogue_depth_more_asserts(store: Store) -> None:
    from sementa import catalogue_checklist, catalogue_scenarios

    internal = catalogue_checklist.audience_guidance(store, "internal")
    assert "internal_only" in internal["instructions"][1]  # type: ignore[index]
    researchers = catalogue_checklist.audience_guidance(store, "researchers")
    assert "Exact snapshot" in researchers["instructions"][0]  # type: ignore[index]
    edition_id = make_edition(store, code="CAT-AUD")
    preview = catalogue_scenarios.audience_preview(store, edition_id, "researchers")
    assert preview["exact_counts_visible"] is True


def test_catalogue_history_empty(store: Store) -> None:
    from sementa import catalogue_history

    assert catalogue_history.portfolio_history(store)["total_editions"] == 0
    report = catalogue_history.annual_report(store, 2025)
    assert "No edition was published this year." in report


def test_catalogue_methods_edges(store: Store) -> None:
    from sementa import catalogue, catalogue_methods

    assert catalogue.availability_band(0) == "none"
    assert catalogue.availability_band(5000) == "plentiful"
    notes = catalogue_methods.method_notes(store)
    assert notes["licences"][0] == "CC0_1.0"  # type: ignore[index]
    assert notes["lifecycle"]["statuses"][-1] == "superseded"  # type: ignore[index]
