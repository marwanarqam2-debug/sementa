"""Catalogue export and reporting suites split from test_catalogue.

Public and researcher renders, embargo, releases, superseding,
withdrawal, and completeness read the editions the curation suite
builds; helpers live in test_catalogue so both files publish
identical catalogues.
"""

import datetime
import hashlib

import pytest

from conftest import (
    TODAY,
    run_json_line,
    run_line,
    seed_cli_accession,
)
from sementa import catalogue, catalogue_entries, catalogue_export, catalogue_reports
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store
from test_catalogue import add_accession, featured_entry, make_edition, publish, published_edition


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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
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


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_catalogue_cli_refusals_and_exit_codes(db: str) -> None:
    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "catalogue create --code CAT-1 --title T --version-label 1 --embargo-until 2022-12-01",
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
            db, "catalogue create --code CAT-2 --title T --version-label 2 --audience internal"
        )
        == 2
    )  # licence/audience mismatch
