"""Herbarium vouchers: registration, determinations, loans, reports."""

import datetime

import pytest

from conftest import TODAY, make_accession, make_taxon, run_json_line, run_line
from sementa import herbarium, herbarium_reports
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store


def make_voucher(store: Store, accession_id: int, code: str = "VCH-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        accession_id=accession_id,
        collector="A. Collector",
        collection_number="AC-104",
        collected_date="2025-09-14",
        country="ET",
        locality="Simien foothills",
        herbarium_code="ETH",
    )
    return herbarium.register_voucher(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def mounted_voucher(
    store: Store, accession_id: int, code: str = "VCH-1", **overrides: object
) -> int:
    voucher_id = make_voucher(store, accession_id, code, **overrides)
    herbarium.mount_voucher(store, voucher_id)
    return voucher_id


def determine(
    store: Store,
    voucher_id: int,
    genus: str = "Triticum",
    species: str = "aestivum",
    date: str = "2025-10-02",
    **overrides: object,
) -> object:
    fields: dict[str, object] = dict(
        determined_by="Dr. Botanist",
        determination_date=date,
        genus=genus,
        species=species,
    )
    return herbarium.record_determination(store, voucher_id, **{**fields, **overrides})  # type: ignore[arg-type]


def test_register_and_mount_voucher(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = make_voucher(store, seeded_ids["accession"])
    voucher = herbarium.get_voucher(store, voucher_id)
    assert voucher.status == "unmounted"
    assert voucher.available is True
    assert voucher.is_type is False
    assert voucher.digitised == 0
    assert herbarium.get_voucher_by_code(store, "VCH-1").id == voucher_id
    mounted = herbarium.mount_voucher(store, voucher_id)
    assert mounted.status == "mounted"
    with pytest.raises(RuleRefusedError, match="only an unmounted"):
        herbarium.mount_voucher(store, voucher_id)
    listed = herbarium.list_vouchers(store, accession_id=seeded_ids["accession"])
    assert [row.code for row in listed] == ["VCH-1"]
    assert herbarium.list_vouchers(store, country="KE") == []


def test_register_refuses_bad_input(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    make_voucher(store, accession_id)
    with pytest.raises(ConflictError, match="already exists"):
        make_voucher(store, accession_id)
    with pytest.raises(ValidationError, match="in the future"):
        make_voucher(store, accession_id, "VCH-2", collected_date="2027-01-01")
    with pytest.raises(ValidationError, match="together"):
        make_voucher(store, accession_id, "VCH-3", latitude=13.5)
    with pytest.raises(ValidationError, match="country"):
        make_voucher(store, accession_id, "VCH-4", country="ETH")
    with pytest.raises(NotFoundError):
        make_voucher(store, 9999, "VCH-5")


def test_digitised_voucher_needs_image_reference(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = make_voucher(
        store, seeded_ids["accession"], image_reference="https://images.example/VCH-1.jpg"
    )
    assert herbarium.get_voucher(store, voucher_id).digitised == 1
    plain_id = make_voucher(store, seeded_ids["accession"], "VCH-2")
    digitised = herbarium.digitise_voucher(store, plain_id, image_reference="scan-2.tif")
    assert digitised.digitised == 1
    assert digitised.image_reference == "scan-2.tif"
    with pytest.raises(ValidationError, match="must not be blank"):
        herbarium.digitise_voucher(store, plain_id, image_reference="  ")


def test_condition_marks_and_type_protection(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    type_id = mounted_voucher(store, accession_id, "VCH-TYPE", type_status="holotype")
    assert herbarium.get_voucher(store, type_id).is_type is True
    with pytest.raises(RuleRefusedError, match="never deaccessioned"):
        herbarium.mark_voucher_condition(
            store, type_id, condition="deaccessioned", reason="duplicate"
        )
    plain_id = mounted_voucher(store, accession_id, "VCH-2")
    with pytest.raises(ValidationError, match="reason"):
        herbarium.mark_voucher_condition(store, plain_id, condition="lost")
    lost = herbarium.mark_voucher_condition(
        store, plain_id, condition="lost", reason="flood damage in transit"
    )
    assert lost.status == "lost"
    assert lost.available is False
    with pytest.raises(RuleRefusedError, match="already lost"):
        herbarium.mark_voucher_condition(store, plain_id, condition="lost", reason="again")
    with pytest.raises(RuleRefusedError, match="no sheet to scan"):
        herbarium.digitise_voucher(store, plain_id, image_reference="scan.tif")
    damaged_id = mounted_voucher(store, accession_id, "VCH-3")
    damaged = herbarium.mark_voucher_condition(store, damaged_id, condition="damaged")
    assert damaged.status == "damaged"


def test_determinations_append_and_current_name(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    assert herbarium.current_determination(store, voucher_id) is None
    first = determine(store, voucher_id, species="durum", confidence="probable")
    assert first.binomial == "Triticum durum"  # type: ignore[attr-defined]
    second = determine(store, voucher_id, date="2026-02-11", authority="L.")
    assert second.binomial == "Triticum aestivum L."  # type: ignore[attr-defined]
    current = herbarium.current_determination(store, voucher_id)
    assert current is not None and current.species == "aestivum"
    summary = herbarium.voucher_summary(store, voucher_id)
    assert summary["determination_count"] == 2
    assert summary["current_name"] == "Triticum aestivum L."
    assert summary["name_matches_accession"] is True
    assert summary["accession_taxon"] == "Triticum aestivum"
    history = herbarium.list_determinations(store, voucher_id)
    assert [row.species for row in history] == ["durum", "aestivum"]


def test_determination_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="predates collection"):
        determine(store, voucher_id, date="2025-09-01")
    with pytest.raises(ValidationError, match="capitalised Latin"):
        determine(store, voucher_id, genus="triticum")
    with pytest.raises(ValidationError, match="lowercase species"):
        determine(store, voucher_id, species="Aestivum")
    herbarium.mark_voucher_condition(store, voucher_id, condition="lost", reason="misfiled")
    with pytest.raises(RuleRefusedError, match="cannot be re-determined"):
        determine(store, voucher_id, date="2026-03-01")


def test_loan_lifecycle_and_return_conditions(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    determine(store, voucher_id)
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-1",
        voucher_id=voucher_id,
        borrower_institution="Kew",
        borrower_name="Dr. Borrower",
        loan_date="2026-04-01",
        due_date="2026-05-01",
        purpose="identification",
    )
    assert loan.status == "out"
    assert loan.days_overdue(TODAY) == 31
    assert herbarium.get_voucher(store, voucher_id).status == "on_loan"
    with pytest.raises(RuleRefusedError, match="only a mounted"):
        herbarium.lend_voucher(
            store,
            code="LOAN-2",
            voucher_id=voucher_id,
            borrower_institution="Elsewhere",
            loan_date="2026-04-02",
            due_date="2026-06-01",
        )
    with pytest.raises(RuleRefusedError, match="through the loan return"):
        herbarium.mark_voucher_condition(store, voucher_id, condition="damaged")
    returned = herbarium.return_voucher(store, loan.id, returned_date="2026-05-20")
    assert returned.status == "returned"
    assert returned.condition_on_return == "good"
    assert returned.days_overdue(TODAY) == 0
    assert herbarium.get_voucher(store, voucher_id).status == "mounted"
    with pytest.raises(RuleRefusedError, match="already settled"):
        herbarium.return_voucher(store, loan.id, returned_date="2026-05-21")
    loans = herbarium.list_loans(store, voucher_id=voucher_id, status="returned")
    assert [row.code for row in loans] == ["LOAN-1"]


def test_loan_refusals_and_lost_return(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    type_id = mounted_voucher(store, accession_id, "VCH-TYPE", type_status="isotype")
    with pytest.raises(RuleRefusedError, match="type material is not lent"):
        herbarium.lend_voucher(
            store,
            code="LOAN-T",
            voucher_id=type_id,
            borrower_institution="Kew",
            loan_date="2026-04-01",
            due_date="2026-05-01",
        )
    unmounted_id = make_voucher(store, accession_id, "VCH-U")
    with pytest.raises(RuleRefusedError, match="only a mounted"):
        herbarium.lend_voucher(
            store,
            code="LOAN-U",
            voucher_id=unmounted_id,
            borrower_institution="Kew",
            loan_date="2026-04-01",
            due_date="2026-05-01",
        )
    voucher_id = mounted_voucher(store, accession_id, "VCH-2")
    with pytest.raises(ValidationError, match="predates"):
        herbarium.lend_voucher(
            store,
            code="LOAN-BAD",
            voucher_id=voucher_id,
            borrower_institution="Kew",
            loan_date="2026-04-10",
            due_date="2026-04-01",
        )
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-2",
        voucher_id=voucher_id,
        borrower_institution="Kew",
        loan_date="2026-04-01",
        due_date="2026-05-01",
    )
    with pytest.raises(ValidationError, match="predates"):
        herbarium.return_voucher(store, loan.id, returned_date="2026-03-01")
    settled = herbarium.return_voucher(store, loan.id, returned_date="2026-05-10", condition="lost")
    assert settled.status == "lost"
    assert herbarium.get_voucher(store, voucher_id).status == "lost"


def test_damaged_return_marks_voucher(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-D",
        voucher_id=voucher_id,
        borrower_institution="Paris",
        loan_date="2026-04-01",
        due_date="2026-07-01",
    )
    herbarium.return_voucher(store, loan.id, returned_date="2026-05-01", condition="poor")
    assert herbarium.get_voucher(store, voucher_id).status == "damaged"


def seed_herbarium(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    """Vouchered accession plus a second, unvouchered one."""
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    determine(store, voucher_id)
    type_id = mounted_voucher(
        store,
        seeded_ids["accession"],
        "VCH-TYPE",
        type_status="holotype",
        collected_date="1997-08-20",
    )
    determine(store, type_id, species="durum", date="1998-05-01")
    other_taxon = make_taxon(store, genus="Hordeum", species="vulgare", family="Poaceae")
    other_accession = make_accession(
        store, other_taxon, None, number="ACC-0002", acquisition_source="exchange"
    )
    return {"voucher": voucher_id, "type": type_id, "other": other_accession}


def test_coverage_and_unvouchered(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    coverage = herbarium_reports.coverage(store)
    assert coverage["active_accessions"] == 2
    assert coverage["vouchered_accessions"] == 1
    assert coverage["coverage_percent"] == 50.0
    family = coverage["by_family"][0]  # type: ignore[index]
    assert family["family"] == "Poaceae"
    assert family["coverage_percent"] == 50.0
    unvouchered = herbarium_reports.unvouchered_accessions(store)
    assert [row["accession_number"] for row in unvouchered] == ["ACC-0002"]


def test_type_backlog_and_mismatch_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    types = herbarium_reports.type_specimens(store)
    assert [(row["code"], row["type_status"]) for row in types] == [("VCH-TYPE", "holotype")]
    backlog = herbarium_reports.digitisation_backlog(store)
    assert backlog[0]["code"] == "VCH-TYPE"
    assert {row["code"] for row in backlog} == {"VCH-1", "VCH-TYPE"}
    mismatches = herbarium_reports.name_mismatches(store)
    assert [(row["voucher_code"], row["sheet_species"]) for row in mismatches] == [
        ("VCH-TYPE", "durum")
    ]
    assert herbarium_reports.undetermined_vouchers(store) == []
    stale = herbarium_reports.stale_determinations(store, today=TODAY)
    assert [row["voucher_code"] for row in stale] == ["VCH-TYPE"]
    assert float(str(stale[0]["determination_age_years"])) > 25


def test_undetermined_and_accession_vouchers(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    undetermined = herbarium_reports.undetermined_vouchers(store)
    assert [row["code"] for row in undetermined] == ["VCH-1"]
    summary = herbarium.voucher_summary(store, voucher_id)
    assert summary["current_name"] is None
    assert summary["name_matches_accession"] is None
    accession = herbarium.accession_vouchers(store, seeded_ids["accession"])
    assert accession["voucher_count"] == 1
    assert accession["type_specimens"] == 0
    assert accession["vouchers"][0]["current_name"] is None  # type: ignore[index]


def test_overdue_ageing_and_borrowers(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    first = mounted_voucher(store, accession_id, "VCH-1")
    second = mounted_voucher(store, accession_id, "VCH-2")
    third = mounted_voucher(store, accession_id, "VCH-3")
    herbarium.lend_voucher(
        store,
        code="LOAN-1",
        voucher_id=first,
        borrower_institution="Kew",
        loan_date="2026-01-05",
        due_date="2026-02-01",
    )
    herbarium.lend_voucher(
        store,
        code="LOAN-2",
        voucher_id=second,
        borrower_institution="Kew",
        loan_date="2026-05-01",
        due_date="2026-08-01",
    )
    returned_loan = herbarium.lend_voucher(
        store,
        code="LOAN-3",
        voucher_id=third,
        borrower_institution="Paris",
        loan_date="2026-03-01",
        due_date="2026-04-01",
    )
    herbarium.return_voucher(
        store, returned_loan.id, returned_date="2026-03-20", condition="damaged"
    )
    overdue = herbarium_reports.overdue_loans(store, today=TODAY)
    assert [(row["loan_code"], row["days_overdue"]) for row in overdue] == [("LOAN-1", 120)]
    ageing = herbarium_reports.loan_ageing(store, today=TODAY)
    assert ageing["outstanding"] == 2
    assert ageing["buckets"] == {
        "not_due": 1,
        "1_30_days": 0,
        "31_90_days": 0,
        "over_90_days": 1,
    }
    borrowers = {
        row["borrower_institution"]: row for row in herbarium_reports.borrower_performance(store)
    }
    assert borrowers["Kew"]["loans"] == 2
    assert borrowers["Kew"]["outstanding"] == 2
    assert borrowers["Paris"]["damaged_returns"] == 1
    assert borrowers["Paris"]["mean_days_held"] == 19.0


def test_dashboard_flags_attention(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_herbarium(store, seeded_ids)
    dashboard = herbarium_reports.herbarium_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["vouchers"] == 2
    assert dashboard["undigitised_types"] == 1
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "without a voucher" in attention
    assert "named differently" in attention


def test_empty_dashboard_is_healthy(store: Store) -> None:
    dashboard = herbarium_reports.herbarium_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is True
    assert dashboard["coverage"]["coverage_percent"] is None  # type: ignore[index]
    assert herbarium_reports.coverage(store)["by_family"] == []


def test_voucher_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "voucher register --code VCH-1 --accession-id 1 --collector Collector"
        " --collected-date 2025-09-14 --country ET --herbarium-code ETH",
    )
    assert code == 0
    assert payload["status"] == "unmounted"  # type: ignore[index]
    assert run_line(db, "voucher mount 1") == 0
    assert (
        run_line(
            db,
            "voucher determine 1 --determined-by Botanist"
            " --determination-date 2025-10-02 --genus Triticum --species aestivum",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "voucher show 1")
    assert code == 0
    assert payload["current_name"] == "Triticum aestivum"  # type: ignore[index]
    assert (
        run_line(
            db,
            "voucher lend --code LOAN-1 --voucher-id 1 --borrower-institution Kew"
            " --loan-date 2022-04-01 --due-date 2022-05-01",
        )
        == 0
    )
    code, payload = run_json_line(db, capsys, "voucher overdue")
    assert code == 1
    assert payload[0]["loan_code"] == "LOAN-1"  # type: ignore[index]
    assert run_line(db, "voucher return 1 --returned-date 2022-05-20") == 0
    code, payload = run_json_line(db, capsys, "voucher coverage")
    assert code == 0
    assert payload["coverage_percent"] == 100.0  # type: ignore[index]
    code, _payload = run_json_line(db, capsys, "voucher dashboard")
    assert code == 0
    code, payload = run_json_line(db, capsys, "voucher list --status mounted")
    assert [row["code"] for row in payload] == ["VCH-1"]  # type: ignore[union-attr]


def test_voucher_cli_refusals(db: str) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    assert run_line(db, "voucher register --code VCH-1 --accession-id 99") == 1
    assert run_line(db, "voucher show 99") == 1
    assert (
        run_line(
            db,
            "voucher register --code VCH-1 --accession-id 1 --type-status holotype",
        )
        == 0
    )
    assert run_line(db, "voucher mount 1") == 0
    assert (
        run_line(
            db,
            "voucher lend --code LOAN-T --voucher-id 1 --borrower-institution Paris"
            " --loan-date 2022-04-03 --due-date 2022-06-01",
        )
        == 1
    )
    code = run_line(db, "voucher unvouchered")
    assert code == 0
    assert datetime.date(2026, 6, 1) == TODAY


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
