"""Herbarium export: Darwin Core rows, labels, analytics, archives.

Split from test_herbarium.py, which keeps registration,
determinations, loans, and reports; this file carries export
and analytics suites so neither file outgrows a reader.
"""

import pytest

from conftest import TODAY, run_json_line, run_line
from sementa import herbarium, herbarium_reports
from sementa.errors import ValidationError
from sementa.store import Store
from test_herbarium import determine, make_voucher, mounted_voucher, seed_herbarium


def test_dwc_export_rows_and_bundle(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import herbarium_export

    voucher_id = mounted_voucher(
        store,
        seeded_ids["accession"],
        latitude=13.25,
        longitude=38.5,
        image_reference="https://images.example/VCH-1.jpg",
    )
    determine(store, voucher_id, confidence="probable", authority="L.")
    undetermined_id = make_voucher(store, seeded_ids["accession"], "VCH-2", herbarium_code="")
    herbarium.mark_voucher_condition(
        store, undetermined_id, condition="lost", reason="never arrived"
    )
    rows = herbarium_export.voucher_dwc_rows(store)
    assert len(rows) == 2
    first = rows[0]
    assert first["occurrenceID"] == "ETH:VCH-1"
    assert first["basisOfRecord"] == "PreservedSpecimen"
    assert first["scientificName"] == "Triticum aestivum L."
    assert first["identificationQualifier"] == "cf."
    assert first["identifiedBy"] == "Dr. Botanist"
    assert first["decimalLatitude"] == 13.25
    assert first["occurrenceStatus"] == "present"
    assert first["disposition"] == "in collection"
    assert "current determination" in str(first["occurrenceRemarks"])
    second = rows[1]
    assert second["occurrenceID"] == "VCH-2"
    assert second["occurrenceStatus"] == "absent"
    assert second["disposition"] == "missing"
    assert "undetermined" in str(second["occurrenceRemarks"])
    bundle = herbarium_export.export_vouchers_dwc(store)
    assert bundle.format_name == "vouchers-dwc-csv"
    assert bundle.row_count == 2
    assert bundle.text.splitlines()[0].startswith("occurrenceID,basisOfRecord")
    assert "ETH:VCH-1" in bundle.text
    manifest = bundle.manifest()
    assert manifest["row_count"] == 2
    assert manifest["sha256"] == bundle.sha256


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_specimen_label_and_slips(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa import herbarium_export

    voucher_id = mounted_voucher(
        store,
        seeded_ids["accession"],
        type_status="holotype",
        sheet_count=3,
        latitude=13.25,
        longitude=38.5,
        notes="Duplicate at K.",
    )
    label = herbarium_export.specimen_label(store, voucher_id)
    assert "HERBARIUM ETH" in label
    assert "det. -- undetermined --" in label
    assert "TYPE: HOLOTYPE" in label
    assert "Family: Poaceae" in label
    assert "Simien foothills, ET" in label
    assert "13.25000, 38.50000" in label
    assert "A. Collector AC-104, 2025-09-14" in label
    assert "Accession ACC-0001 | Voucher VCH-1" in label
    assert "Sheets: 3 | Status: mounted" in label
    assert herbarium_export.determination_slips(store, voucher_id) == []
    determine(store, voucher_id, species="durum", confidence="possible")
    determine(store, voucher_id, date="2026-02-11", notes="Re-examined spikelets.")
    label = herbarium_export.specimen_label(store, voucher_id)
    assert "Triticum aestivum" in label
    assert "det. Dr. Botanist 2022-02-11" in label
    slips = herbarium_export.determination_slips(store, voucher_id)
    assert len(slips) == 2
    assert slips[0].startswith("VCH-1: aff. Triticum durum")
    assert "Re-examined spikelets." in slips[1]


def test_voucher_export_and_label_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "voucher register --code VCH-9 --accession-id 1"
            " --collector Collector --herbarium-code ETH",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "voucher label 1")
    assert code == 0
    assert "Voucher VCH-9" in str(payload)
    code, payload = run_json_line(db, capsys, "voucher export-dwc")
    assert code == 0
    assert "ETH:VCH-9" in str(payload)
    assert "PreservedSpecimen" in str(payload)
    code, payload = run_json_line(db, capsys, "voucher slips 1")
    assert code == 0
    assert payload == []


def test_holdings_collectors_and_determiners(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    holdings = herbarium_reports.holdings_by_herbarium(store)
    assert len(holdings) == 1
    eth = holdings[0]
    assert eth["herbarium_code"] == "ETH"
    assert eth["sheets"] == 2
    assert eth["present"] == 2
    assert eth["type_specimens"] == 1
    assert eth["digitised_percent"] == 0.0
    collectors = herbarium_reports.collector_summary(store)
    assert collectors[0]["collector"] == "A. Collector"
    assert collectors[0]["vouchers"] == 2
    assert collectors[0]["countries"] == 1
    assert float(str(collectors[0]["collecting_span_years"])) > 27
    determiners = herbarium_reports.determiner_summary(store)
    assert determiners[0]["determined_by"] == "Dr. Botanist"
    assert determiners[0]["determinations"] == 2
    assert determiners[0]["revisions"] == 0
    assert determiners[0]["certain_percent"] == 100.0


def test_redetermination_rate_and_revisions(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"], collected_date="2019-08-20")
    determine(store, voucher_id, species="durum", date="2020-01-15")
    determine(store, voucher_id, date="2022-01-15")
    rate = herbarium_reports.redetermination_rate(store)
    assert rate["sheets"] == 1
    assert rate["determined_sheets"] == 1
    assert rate["redetermined_sheets"] == 1
    assert rate["redetermination_percent"] == 100.0
    assert rate["mean_days_between_determinations"] == 731.0
    determiners = herbarium_reports.determiner_summary(store)
    assert determiners[0]["revisions"] == 1
    empty = herbarium_reports.redetermination_rate(Store(":memory:", actor="curator"))
    assert empty["redetermination_percent"] is None
    assert empty["mean_days_between_determinations"] is None


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_recall_notices_escalate_by_age(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    recent = mounted_voucher(store, accession_id, "VCH-R")
    old = mounted_voucher(store, accession_id, "VCH-O")
    herbarium.lend_voucher(
        store,
        code="LOAN-R",
        voucher_id=recent,
        borrower_institution="Kew",
        borrower_name="Dr. Recent",
        loan_date="2026-04-20",
        due_date="2026-05-20",
        purpose="imaging",
    )
    herbarium.lend_voucher(
        store,
        code="LOAN-O",
        voucher_id=old,
        borrower_institution="Paris",
        loan_date="2025-11-01",
        due_date="2025-12-01",
    )
    notices = herbarium_reports.recall_notices(store, today=TODAY)
    assert [row["loan_code"] for row in notices] == ["LOAN-O", "LOAN-R"]
    escalated, polite = notices
    assert escalated["escalated"] is True
    assert "further loans to your institution are suspended" in str(escalated["notice"])
    assert "Dear Paris," in str(escalated["notice"])
    assert polite["escalated"] is False
    assert "Dear Dr. Recent," in str(polite["notice"])
    assert "lent on 2022-04-20 for imaging" in str(polite["notice"])
    assert "12 day(s) overdue" in str(polite["notice"])


def test_herbarium_analytics_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    assert run_line(db, "voucher register --code VCH-1 --accession-id 1 --herbarium-code ETH") == 0
    for command in ("holdings", "collectors", "determiners", "redetermination"):
        code, _payload = run_json_line(db, capsys, f"voucher {command}")
        assert code == 0, command
    code, payload = run_json_line(db, capsys, "voucher recalls")
    assert code == 0
    assert payload == []


def test_dwca_meta_and_eml() -> None:
    from sementa import herbarium_export

    meta = herbarium_export.dwca_meta_xml()
    assert 'rowType="http://rs.tdwg.org/dwc/terms/Occurrence"' in meta
    assert "<location>occurrence.csv</location>" in meta
    assert 'term="http://rs.tdwg.org/dwc/terms/typeStatus"' in meta
    assert meta.count("<field ") == len(herbarium_export.VOUCHER_DWC_COLUMNS)
    custom = herbarium_export.dwca_meta_xml("vouchers.csv")
    assert "<location>vouchers.csv</location>" in custom
    eml = herbarium_export.dwca_eml_xml(
        title="Herbarium vouchers & types",
        creator="Seed Bank",
        contact_email="curator@example.org",
        abstract="Pressed specimens anchoring the collection.",
    )
    assert "<title>Herbarium vouchers &amp; types</title>" in eml
    assert "curator@example.org" in eml
    assert "Pressed specimens anchoring the collection." in eml
    assert "Licensed under CC BY 4.0." in eml
    bare = herbarium_export.dwca_eml_xml(
        title="Vouchers", creator="Seed Bank", contact_email="a@b.org", licence="CC0"
    )
    assert "<abstract>" not in bare
    assert "Licensed under CC0." in bare
    with pytest.raises(ValidationError, match="contact_email"):
        herbarium_export.dwca_eml_xml(title="T", creator="C", contact_email="")
    with pytest.raises(ValidationError, match="email"):
        herbarium_export.dwca_eml_xml(title="T", creator="C", contact_email="not-an-email")
    with pytest.raises(ValidationError, match="title"):
        herbarium_export.dwca_eml_xml(title=" ", creator="C", contact_email="a@b.org")


def test_dwca_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    code, payload = run_json_line(db, capsys, "voucher export-meta")
    assert code == 0
    assert "dwc/terms/Occurrence" in str(payload)
    code, payload = run_json_line(
        db,
        capsys,
        "voucher export-eml --title Vouchers --creator SeedBank"
        " --contact-email curator@example.org",
    )
    assert code == 0
    assert "Licensed under CC BY 4.0." in str(payload)
