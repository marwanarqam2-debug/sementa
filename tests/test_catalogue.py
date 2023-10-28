"""Public catalogue editions: curation, publishing, privacy, reports."""

import datetime
import hashlib

import pytest

from conftest import (
    TODAY,
    make_accession,
    make_taxon,
    make_viability_test,
    run_json_line,
    run_line,
    seed_cli_accession,
)
from sementa import catalogue, catalogue_entries, catalogue_export, catalogue_reports
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_edition(store: Store, code: str = "CAT-2026", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code, title="Seed catalogue", version_label="2026.1", editor="Curator"
    )
    return catalogue.create_edition(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def add_accession(
    store: Store, number: str, *, species: str = "durum", family: str = "Poaceae"
) -> int:
    taxon_id = make_taxon(store, species=species, family=family)
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")


def publish(store: Store, edition_id: int, **kwargs: object) -> object:
    catalogue.submit_edition(store, edition_id)
    return catalogue.publish_edition(store, edition_id, **kwargs)  # type: ignore[arg-type]


def featured_entry(store: Store, edition_id: int, accession_id: int) -> object:
    return catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=accession_id,
        featured=True,
        display_name="Bread wheat",
        public_note="Highland landrace",
    )


def published_edition(store: Store, accession_id: int, **overrides: object) -> int:
    edition_id = make_edition(store, **overrides)
    catalogue_entries.curate_entry(store, edition_id, accession_id=accession_id)
    publish(store, edition_id)
    return edition_id


@pytest.mark.parametrize(
    ("seeds", "band"),
    [
        (0, "none"),
        (1, "very_low"),
        (99, "very_low"),
        (100, "low"),
        (999, "low"),
        (1000, "moderate"),
        (4999, "moderate"),
        (5000, "plentiful"),
    ],
)
def test_availability_band_boundaries(seeds: int, band: str) -> None:
    assert catalogue.availability_band(seeds) == band
    with pytest.raises(ValidationError):
        catalogue.availability_band(-1)


def test_create_edition_and_licence_audience_pairing(store: Store) -> None:
    edition_id = make_edition(store)
    edition = catalogue.get_edition(store, edition_id)
    assert edition.status == "draft" and edition.public and edition.editable
    assert catalogue.get_edition_by_code(store, "CAT-2026").id == edition_id
    assert [row.code for row in catalogue.list_editions(store, audience="public")] == ["CAT-2026"]
    with pytest.raises(ConflictError, match="already exists"):
        make_edition(store)
    with pytest.raises(ValidationError, match="does not fit"):
        make_edition(store, "CAT-INT", audience="internal")
    with pytest.raises(ValidationError, match="does not fit"):
        make_edition(store, "CAT-PUB", licence="internal_only")
    internal = make_edition(store, "CAT-INT", audience="internal", licence="internal_only")
    assert catalogue.get_edition(store, internal).audience == "internal"
    with pytest.raises(NotFoundError):
        catalogue.get_edition(store, 9999)


def test_revise_edition_only_in_draft(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store, embargo_until="2026-09-01")
    revised = catalogue.revise_edition(store, edition_id, title="Highland seeds")
    assert revised.title == "Highland seeds" and revised.embargo_until is not None
    cleared = catalogue.revise_edition(store, edition_id, clear_embargo=True)
    assert cleared.embargo_until is None
    with pytest.raises(ValidationError, match="not both"):
        catalogue.revise_edition(store, edition_id, embargo_until="2026-09-01", clear_embargo=True)
    with pytest.raises(ValidationError, match="nothing to revise"):
        catalogue.revise_edition(store, edition_id)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    with pytest.raises(RuleRefusedError, match="only in draft"):
        catalogue.revise_edition(store, edition_id, title="Late change")
    catalogue.return_edition(store, edition_id, reason="title needs work")
    assert catalogue.get_edition(store, edition_id).status == "draft"
    assert catalogue.revise_edition(store, edition_id, title="Final title").title == "Final title"


def test_curate_snapshot_featured_and_ordering(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = featured_entry(store, edition_id, stocked["accession"])
    # 5000 proven seeds snapshot exactly internally, banded for the public.
    assert entry.snapshot_seeds == 5000 and entry.snapshot_band == "plentiful"
    assert entry.snapshot_date == TODAY and entry.display_order == 1 and entry.featured == 1
    other = add_accession(store, "ACC-0002")
    second = catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    assert second.display_order == 2 and second.snapshot_band == "none"
    with pytest.raises(ConflictError, match="already has an entry"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    third = add_accession(store, "ACC-0003", species="spelta")
    with pytest.raises(ConflictError, match="display_order 1 is already used"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=third, display_order=1)
    with pytest.raises(RuleRefusedError, match="featured entry must have orderable"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=third, featured=True)


def test_excluded_entries_need_reason_and_carry_no_snapshot(
    store: Store, stocked: dict[str, int]
) -> None:
    edition_id = make_edition(store)
    with pytest.raises(ValidationError, match="exclusion_reason"):
        catalogue_entries.curate_entry(
            store, edition_id, accession_id=stocked["accession"], decision="excluded"
        )
    entry = catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=stocked["accession"],
        decision="excluded",
        exclusion_reason="donor agreement restricts publication",
    )
    assert entry.snapshot_seeds is None and entry.snapshot_band == ""
    assert entry.display_order == 0 and entry.included is False
    with pytest.raises(ValidationError, match="cannot be featured"):
        catalogue_entries.revise_entry(store, entry.id, featured=True)
    flipped = catalogue_entries.revise_entry(store, entry.id, decision="included")
    assert flipped.exclusion_reason == "" and flipped.snapshot_seeds == 5000
    assert flipped.display_order == 1
    back = catalogue_entries.revise_entry(
        store, entry.id, decision="excluded", exclusion_reason="legal review pending"
    )
    assert back.snapshot_seeds is None and back.featured == 0


def test_curation_refuses_non_active_accessions(store: Store, seeded_ids: dict[str, int]) -> None:
    edition_id = make_edition(store)
    set_accession_status(store, seeded_ids["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="only active accessions"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=seeded_ids["accession"])
    with pytest.raises(NotFoundError):
        catalogue_entries.curate_entry(store, edition_id, accession_id=9999)


def test_remove_entry_and_refresh_snapshots(store: Store, seeded_ids: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = catalogue_entries.curate_entry(store, edition_id, accession_id=seeded_ids["accession"])
    assert entry.snapshot_band == "none"  # lot untested: nothing proven orderable
    make_viability_test(store, seeded_ids["lot"])
    catalogue_entries.refresh_snapshots(store, edition_id)
    refreshed = catalogue.get_entry(store, entry.id)
    assert refreshed.snapshot_seeds == 5000 and refreshed.snapshot_band == "plentiful"
    other = add_accession(store, "ACC-0002")
    mistaken = catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    catalogue_entries.remove_entry(store, mistaken.id)
    assert [row.id for row in catalogue.list_entries(store, edition_id)] == [entry.id]
    with pytest.raises(NotFoundError):
        catalogue.get_entry(store, mistaken.id)


def test_submit_and_publish_refuse_empty_edition(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    with pytest.raises(RuleRefusedError, match="nothing to review"):
        catalogue.submit_edition(store, edition_id)
    with pytest.raises(RuleRefusedError, match="cannot move from draft to published"):
        catalogue.publish_edition(store, edition_id)
    entry = catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    catalogue_entries.remove_entry(store, entry.id)
    with pytest.raises(RuleRefusedError, match="empty catalogue is not published"):
        catalogue.publish_edition(store, edition_id)


def test_publish_freezes_edition_and_snapshot(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    entry = catalogue_entries.curate_entry(
        store, edition_id, accession_id=stocked["accession"], featured=True
    )
    published = publish(store, edition_id)
    assert published.status == "published"  # type: ignore[attr-defined]
    assert published.published_date == TODAY  # type: ignore[attr-defined]
    assert catalogue.get_entry(store, entry.id).snapshot_date == TODAY
    other = add_accession(store, "ACC-0002")
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.curate_entry(store, edition_id, accession_id=other)
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.revise_entry(store, entry.id, public_note="rewrite history")
    with pytest.raises(RuleRefusedError, match="immutable"):
        catalogue_entries.remove_entry(store, entry.id)
    summary = catalogue.edition_summary(store, edition_id)
    assert summary["included"] == 1 and summary["featured"] == 1
    assert summary["availability_bands"] == {"plentiful": 1}


def test_publish_rechecks_accession_still_active(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    set_accession_status(store, stocked["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="since curation"):
        catalogue.publish_edition(store, edition_id)


def test_public_csv_bands_and_hides_exclusions(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    featured_entry(store, edition_id, stocked["accession"])
    hidden = add_accession(store, "ACC-SECRET", species="durum")
    catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=hidden,
        decision="excluded",
        exclusion_reason="sensitive collecting site",
    )
    publish(store, edition_id)
    bundle = catalogue_export.edition_csv(store, edition_id)
    assert bundle.row_count == 1
    assert "snapshot_seeds" not in bundle.text and "5000" not in bundle.text
    assert "plentiful" in bundle.text and "ACC-0001" in bundle.text
    assert "ACC-SECRET" not in bundle.text and "sensitive" not in bundle.text
    assert bundle.manifest()["columns"][0] == "accession_number"


def test_researchers_csv_carries_exact_snapshot(store: Store, stocked: dict[str, int]) -> None:
    edition_id = published_edition(
        store, stocked["accession"], audience="researchers", licence="CC_BY_NC_4.0"
    )
    text = catalogue_export.edition_csv(store, edition_id).text
    assert "snapshot_seeds" in text and "5000" in text
    assert "5000 seeds at snapshot" in catalogue_export.edition_text(store, edition_id)


def test_html_escapes_curator_text_and_uses_no_assets(
    store: Store, stocked: dict[str, int]
) -> None:
    edition_id = make_edition(store, title="Seeds <b>2026</b>")
    catalogue_entries.curate_entry(
        store,
        edition_id,
        accession_id=stocked["accession"],
        featured=True,
        display_name="<script>alert(1)</script>",
        public_note="A & B <i>note</i>",
    )
    publish(store, edition_id)
    page = catalogue_export.edition_html(store, edition_id)
    assert "<script>" not in page and "&lt;script&gt;" in page
    assert "A &amp; B" in page and "Seeds &lt;b&gt;" in page
    assert "http://" not in page and "https://" not in page and "<link" not in page
    assert "Featured" in page and "plentiful stock" in page and "5000" not in page


def test_text_summary_shape(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store, introduction="Our 2022 holdings.")
    featured_entry(store, edition_id, stocked["accession"])
    publish(store, edition_id)
    text = catalogue_export.edition_text(store, edition_id)
    assert "Seed catalogue (2026.1)" in text and "Licence: CC_BY_4.0" in text
    assert "Accessions listed: 1 in 1 families" in text
    assert "Featured: Bread wheat (ACC-0001)" in text
    assert "* ACC-0001 Bread wheat" in text and "5000" not in text


def test_embargo_blocks_public_release_not_publication(
    store: Store, stocked: dict[str, int]
) -> None:
    edition_id = published_edition(store, stocked["accession"], embargo_until="2026-07-01")
    assert catalogue.get_edition(store, edition_id).status == "published"
    with pytest.raises(RuleRefusedError, match="embargoed until 2022-07-01"):
        catalogue_export.edition_csv(store, edition_id)
    with pytest.raises(RuleRefusedError, match="embargoed"):
        catalogue.record_release(store, edition_id, format="csv")
    after = datetime.date(2026, 7, 1)
    assert catalogue_export.edition_csv(store, edition_id, today=after).row_count == 1
    release = catalogue.record_release(store, edition_id, format="csv", today=after)
    assert release.released_date == after and release.entry_count == 1


def test_unpublished_editions_do_not_render(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    with pytest.raises(RuleRefusedError, match="only a published edition"):
        catalogue_export.edition_html(store, edition_id)
    with pytest.raises(RuleRefusedError, match="only a published edition"):
        catalogue.record_release(store, edition_id, format="html")


def test_record_release_checksum_and_dates(store: Store, stocked: dict[str, int]) -> None:
    edition_id = published_edition(store, stocked["accession"])
    rendered = catalogue_export.render_edition(store, edition_id, "text")
    digest = hashlib.sha256(rendered.encode("utf-8")).hexdigest()
    release = catalogue.record_release(
        store,
        edition_id,
        format="text",
        channel="email",
        released_by="Curator",
        checksum=digest,
    )
    assert release.checksum == digest
    assert [row.id for row in catalogue.list_releases(store, edition_id)] == [release.id]
    with pytest.raises(ValidationError, match="sha256"):
        catalogue.record_release(store, edition_id, format="csv", checksum="xyz")
    with pytest.raises(ValidationError, match="predates publication"):
        catalogue.record_release(store, edition_id, format="csv", released_date="2026-05-01")
    with pytest.raises(ValidationError, match="format must be one of"):
        catalogue_export.render_edition(store, edition_id, "pdf")


def test_superseding_edition_replaces_published(store: Store, stocked: dict[str, int]) -> None:
    first = published_edition(store, stocked["accession"])
    with pytest.raises(RuleRefusedError, match="keep its public audience"):
        make_edition(store, "CAT-R", audience="researchers", supersedes_id=first)
    successor = make_edition(store, "CAT-2027", version_label="2027.1", supersedes_id=first)
    with pytest.raises(ConflictError, match="already the draft successor"):
        make_edition(store, "CAT-ALT", supersedes_id=first)
    catalogue_entries.curate_entry(store, successor, accession_id=stocked["accession"])
    publish(store, successor)
    assert catalogue.get_edition(store, first).status == "superseded"
    # Archive rendering still works; releasing the old edition does not.
    assert catalogue_export.edition_csv(store, first).row_count == 1
    with pytest.raises(RuleRefusedError, match="release its successor"):
        catalogue.record_release(store, first, format="csv")
    overview = catalogue_reports.audience_overview(store)
    assert [row["code"] for row in overview] == ["CAT-2027"]


def test_withdraw_published_edition(store: Store, stocked: dict[str, int]) -> None:
    edition_id = published_edition(store, stocked["accession"])
    with pytest.raises(ValidationError, match="reason"):
        catalogue.withdraw_edition(store, edition_id, reason=" ")
    withdrawn = catalogue.withdraw_edition(store, edition_id, reason="licence stated in error")
    assert withdrawn.status == "withdrawn"
    assert withdrawn.withdrawn_reason == "licence stated in error"
    with pytest.raises(RuleRefusedError, match="only a published edition"):
        catalogue_export.edition_text(store, edition_id)
    with pytest.raises(RuleRefusedError, match="cannot move from withdrawn"):
        catalogue.withdraw_edition(store, edition_id, reason="again")


def test_completeness_and_featured_coverage(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    catalogue_entries.curate_entry(
        store, edition_id, accession_id=stocked["accession"], featured=True
    )
    oak = add_accession(store, "ACC-OAK", species="robur", family="Fagaceae")
    catalogue_entries.curate_entry(store, edition_id, accession_id=oak)
    add_accession(store, "ACC-UNDECIDED", species="spelta")
    report = catalogue_reports.completeness(store, edition_id)
    assert report["active_accessions"] == 3 and report["undecided"] == 1
    assert report["decided_percent"] == 66.7 and report["included_percent"] == 66.7
    featured = catalogue_reports.featured_coverage(store, edition_id)
    assert featured["featured"] == 1 and featured["families_listed"] == 2
    assert featured["unfeatured_families"] == ["Fagaceae"]
    assert featured["featured_percent"] == 50.0


def test_stale_editions_old_and_contradicted(store: Store, stocked: dict[str, int]) -> None:
    edition_id = make_edition(store)
    catalogue_entries.curate_entry(store, edition_id, accession_id=stocked["accession"])
    catalogue.submit_edition(store, edition_id)
    catalogue.publish_edition(store, edition_id, today=datetime.date(2024, 1, 1))
    fresh = published_edition(store, stocked["accession"], code="CAT-FRESH")
    stale = catalogue_reports.stale_editions(store, today=TODAY)
    assert [row["code"] for row in stale] == ["CAT-2026"]
    assert stale[0]["age_days"] > 365
    set_accession_status(store, stocked["accession"], "deaccessioned", reason="viability lost")
    stale = catalogue_reports.stale_editions(store, today=TODAY)
    by_code = {row["code"]: row for row in stale}
    assert by_code["CAT-FRESH"]["deaccessioned"] == 1
    assert "no longer active" in str(by_code["CAT-FRESH"]["stale_reasons"])
    assert catalogue.get_edition(store, fresh).status == "published"


def test_embargo_queue_and_dashboard(store: Store, stocked: dict[str, int]) -> None:
    assert catalogue_reports.catalogue_dashboard(store)["healthy"] is True
    make_edition(store, "CAT-LAPSED", embargo_until="2026-05-01")
    published_edition(store, stocked["accession"], code="CAT-HELD", embargo_until="2026-12-01")
    queue = catalogue_reports.embargo_queue(store, today=TODAY)
    assert [row["code"] for row in queue] == ["CAT-LAPSED", "CAT-HELD"]
    assert queue[0]["lifted"] is True and queue[0]["awaiting_action"] is True
    assert queue[1]["days_until_lift"] > 0 and queue[1]["awaiting_action"] is False
    dashboard = catalogue_reports.catalogue_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert any("lifted embargo" in str(line) for line in attention)  # type: ignore[union-attr]
    assert len(dashboard["embargoed_public"]) == 1  # type: ignore[arg-type]


def test_catalogue_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "catalogue create --code CAT-2026 --title 'Seed catalogue'"
        " --version-label 2022.1 --editor Curator",
    )
    assert code == 0 and payload["status"] == "draft"  # type: ignore[index]
    assert run_line(db, "catalogue curate 1 --accession-id 1 --display-name 'Bread wheat'") == 0
    assert run_line(db, "catalogue submit 1") == 0
    assert run_line(db, "catalogue publish 1") == 0
    code, payload = run_json_line(db, capsys, "catalogue show 1")
    assert code == 0 and payload["included"] == 1  # type: ignore[index]
    assert run_line(db, "catalogue export-csv 1") == 0
    assert run_line(db, "catalogue export-html 1") == 0
    assert run_line(db, "catalogue export-text 1") == 0
    assert run_line(db, "catalogue release 1 --format csv --channel web") == 0
    code, payload = run_json_line(db, capsys, "catalogue releases 1")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    assert len(payload[0]["checksum"]) == 64  # type: ignore[index]
    assert run_line(db, "catalogue completeness 1") == 0
    assert run_line(db, "catalogue dashboard") == 0


def test_catalogue_cli_refusals_and_exit_codes(db: str) -> None:
    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "catalogue create --code CAT-1 --title T --version-label 1"
            " --embargo-until 2022-12-01",
        )
        == 0
    )
    assert run_line(db, "catalogue submit 1") == 1  # empty edition
    assert run_line(db, "catalogue curate 1 --accession-id 1") == 0
    assert run_line(db, "catalogue curate 1 --accession-id 1") == 1  # duplicate
    assert run_line(db, "catalogue curate 1 --accession-id 99") == 1  # not found
    assert run_line(db, "catalogue publish 1") == 1  # not reviewed yet
    assert run_line(db, "catalogue submit 1") == 0
    assert run_line(db, "catalogue publish 1") == 0
    assert run_line(db, "catalogue export-csv 1") == 1  # embargoed public release
    assert run_line(db, "catalogue release 1") == 1
    assert run_line(db, "catalogue embargo") == 0
    assert run_line(db, "catalogue show 9999") == 1  # not found
    assert (
        run_line(
            db, "catalogue create --code CAT-2 --title T --version-label 2" " --audience internal"
        )
        == 2
    )  # licence/audience mismatch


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
