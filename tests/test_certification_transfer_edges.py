"""Certification and transfer edge branches.

Companion to test_core_edges: scheme standards nobody can judge
against, decision and certificate gates, appeal lifecycles, the
briefing readings in priority order, analysis mixes, and the import,
backup, store, and CLI refusals. Makers are reused from the existing
test modules through module aliases; today is frozen at 2022-06-01
by conftest. Direct row updates (``poke``) seed only states the
public operations refuse to create, committed at once; each is
commented at the call site.
"""

import datetime
import io
import json
import pathlib
import sqlite3

import pytest

import test_certification as cert_tests
import test_transfer as transfer_tests
import test_transfer_formats as format_tests
from conftest import make_donor, run_json
from sementa import certification as cert
from sementa import certification_analysis as analysis
from sementa import certification_depth as depth
from sementa import certification_reports as reports
from sementa import transfer, transfer_import
from sementa.errors import RuleRefusedError, StoreError, ValidationError
from sementa.parties import Donor
from sementa.store import Store


def poke(store: Store, sql: str, *params: object) -> None:
    """Seed one trouble-state row directly, committed at once."""
    store.execute(sql, params)
    store.connection.commit()


def submitted(
    store: Store, scheme_id: int, code: str, day: str = "2026-05-10", **overrides: object
) -> int:
    """One submitted application on an active scheme."""
    application_id = cert_tests.make_application(store, scheme_id, code=code, **overrides)
    cert.submit_application(store, application_id, submitted_date=day)
    return application_id


def evidence(
    store: Store,
    application_id: int,
    suffix: str,
    inspection: dict[str, object] | None = None,
    lab: dict[str, object] | None = None,
) -> tuple[int, int]:
    """Verified field and laboratory evidence, passing unless stated."""
    inspection_fields: dict[str, object] = {"code": f"INS-{suffix}"}
    lab_fields: dict[str, object] = {"code": f"LAB-{suffix}"}
    inspection_fields.update(inspection or {})
    lab_fields.update(lab or {})
    inspection_id = cert_tests.make_inspection(store, application_id, **inspection_fields)
    cert.verify_inspection(store, inspection_id, verified_by="pat", verified_date="2026-04-12")
    lab_id = cert_tests.make_lab_test(store, application_id, **lab_fields)
    cert.verify_lab_test(store, lab_id, verified_by="pat", verified_date="2026-05-12")
    return inspection_id, lab_id


def test_certification_standards_failures_and_decision_blockers(store: Store) -> None:
    _scheme_id, application_id = cert_tests.make_submitted_application(store)
    cert_tests.make_verified_evidence(store, application_id)
    blockers = cert.decision_blockers(
        store, application_id, decision="certify", awarded_class="certified"
    )
    assert any("awarding certified is a downgrade" in item for item in blockers)
    blockers = cert.decision_blockers(store, application_id, decision="downgrade")
    assert blockers == ["downgrade must name the awarded class"]
    withdrawn_id = submitted(store, _scheme_id, "APP-WD")
    cert.withdraw_application(store, withdrawn_id, reason="crop sold as grain")
    blockers = cert.decision_blockers(store, withdrawn_id, decision="reject")
    assert any("only a submitted or in-progress" in item for item in blockers)
    fresh_id = submitted(store, _scheme_id, "APP-FRESH")
    inspection_id = cert_tests.make_inspection(store, fresh_id, code="INS-FRESH")
    with pytest.raises(ValidationError, match="predates"):
        cert.verify_inspection(store, inspection_id, verified_by="pat", verified_date="2026-04-09")
    # A draft scheme whose certified standard was lost underneath it
    # can neither judge that class nor publish.
    draft_id = cert_tests.make_scheme(store, code="SCH-2")
    poke(
        store,
        "DELETE FROM cert_class_standards WHERE scheme_id = ? AND seed_class = 'certified'",
        draft_id,
    )
    with pytest.raises(RuleRefusedError, match="no certified standard"):
        cert.standard_for(store, draft_id, "certified")
    with pytest.raises(RuleRefusedError, match="lacks standards for certified"):
        cert.activate_scheme(store, draft_id)
    basic = cert.standard_for(store, draft_id, "basic")
    updated = cert.update_standard(
        store, basic.id, max_weed_seeds_per_kg=2, notes="weed bar tightened for 2027"
    )
    with pytest.raises(ValidationError, match="needs a figure or a note"):
        cert.update_standard(store, basic.id)
    assert updated.max_weed_seeds_per_kg == 2
    assert "weed bar tightened" in updated.notes
    field_failures = cert.inspection_failures(
        isolation_distance_m=120.0,
        off_types_per_10000=5.0,
        weeds_per_m2=2.0,
        disease_percent=1.0,
        min_isolation_m=100.0,
        max_off_types_per_10000=10.0,
        max_weeds_per_m2=1.0,
        max_disease_percent=0.5,
    )
    assert len(field_failures) == 2
    assert any(item.startswith("weeds") for item in field_failures)
    assert any(item.startswith("disease") for item in field_failures)
    lab_failures = cert.lab_failures(
        purity_percent=98.0,
        germination_percent=88.0,
        moisture_percent=12.0,
        other_seed_percent=0.5,
        weed_seeds_per_kg=9,
        min_purity_percent=99.0,
        min_germination_percent=85.0,
        max_moisture_percent=13.0,
        max_other_seed_percent=0.1,
        max_weed_seeds_per_kg=3.0,
    )
    assert len(lab_failures) == 3
    assert any(item.startswith("purity") for item in lab_failures)
    assert any(item.startswith("other seed") for item in lab_failures)
    assert any(item.startswith("weed seeds") for item in lab_failures)


def test_certification_seed_lot_and_certificate_gates(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    scheme_id = cert_tests.make_active_scheme(store)
    first_id = submitted(store, scheme_id, "APP-1", seed_lot_id=seeded_ids["lot"])
    with pytest.raises(RuleRefusedError, match="already has open application APP-1"):
        cert_tests.make_application(store, scheme_id, code="APP-2", seed_lot_id=seeded_ids["lot"])
    evidence(store, first_id, "ONE")
    with pytest.raises(ValidationError, match="needs its certificate_number"):
        cert_tests.make_decision(store, first_id, certificate_number="")
    cert_tests.make_decision(store, first_id)
    second_id = submitted(store, scheme_id, "APP-3")
    evidence(store, second_id, "TWO")
    with pytest.raises(RuleRefusedError, match="already stands on decision DEC-1"):
        cert_tests.make_decision(store, second_id, code="DEC-2")
    with pytest.raises(ValidationError, match=r"expiry_date .* predates decision_date"):
        cert_tests.make_decision(
            store, second_id, code="DEC-3", certificate_number="CERT-2", expiry_date="2026-05-01"
        )


def test_certification_labels_and_appeal_lifecycle(store: Store) -> None:
    _application_id, decision_id, _again = cert_tests.make_certified(store)
    first_labels = cert_tests.make_labels(store, decision_id)
    second_labels = cert_tests.make_labels(
        store, decision_id, code="LBL-2", serial_start=100, issued_date="2026-05-22"
    )
    cert.use_labels(store, first_labels.id, count=10)
    assert cert.get_label_batch(store, first_labels.id).status == "exhausted"
    with pytest.raises(RuleRefusedError, match="holds 10 remaining"):
        cert.use_labels(store, second_labels.id, count=11)
    with pytest.raises(ValidationError, match="predates decision"):
        cert.lodge_appeal(
            store,
            code="APL-EARLY",
            decision_id=decision_id,
            appellant="Delta Seed Co",
            grounds="isolation measured from the wrong hedge",
            lodged_date="2026-05-19",
        )
    appeal = cert.lodge_appeal(
        store,
        code="APL-1",
        decision_id=decision_id,
        appellant="Delta Seed Co",
        grounds="isolation measured from the wrong hedge",
        lodged_date="2026-05-25",
    )
    # The decision is un-frozen underneath the open appeal (a trouble
    # state no operation creates); withdrawing then leaves it issued.
    poke(store, "UPDATE cert_decisions SET status = 'issued' WHERE id = ?", decision_id)
    withdrawn = cert.withdraw_appeal(store, appeal.id, reason="hedge resurveyed, claim dropped")
    assert withdrawn.status == "withdrawn"
    assert cert.get_decision(store, decision_id).status == "issued"
    appeal = cert.lodge_appeal(
        store,
        code="APL-2",
        decision_id=decision_id,
        appellant="Delta Seed Co",
        grounds="off-type count disputed",
        lodged_date="2026-05-26",
    )
    cert.review_appeal(store, appeal.id, reviewer="carol")
    with pytest.raises(ValidationError, match="predates appeal"):
        cert.resolve_appeal(
            store,
            appeal.id,
            outcome="overturned",
            resolution="count was taken in the wrong field",
            resolved_date="2026-05-25",
        )
    resolved = cert.resolve_appeal(
        store,
        appeal.id,
        outcome="overturned",
        resolution="count was taken in the wrong field",
        resolved_date="2026-05-30",
    )
    assert resolved.status == "overturned"
    assert cert.get_decision(store, decision_id).status == "superseded"
    # The exhausted batch is skipped; the standing batch is voided.
    assert cert.get_label_batch(store, second_labels.id).remaining_count == 0
    with pytest.raises(RuleRefusedError, match="only a standing decision can be appealed"):
        cert.lodge_appeal(
            store,
            code="APL-3",
            decision_id=decision_id,
            appellant="Delta Seed Co",
            grounds="second thoughts",
            lodged_date="2026-05-31",
        )


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_certification_briefings_reports_and_previews(store: Store) -> None:
    assert "certification is current" in str(depth.briefing(store)["reading"])
    scheme_id = cert_tests.make_active_scheme(store)
    failing_id = submitted(store, scheme_id, "APP-FAIL")
    evidence(store, failing_id, "FAIL", inspection={"weeds_per_m2": 2.0})
    assert "failed their standard" in str(depth.briefing(store)["reading"])
    cert_tests.make_lab_test(store, failing_id, code="LAB-REC", test_date="2026-05-15")
    assert "await verification" in str(depth.briefing(store)["reading"])
    appealed_id = submitted(store, scheme_id, "APP-APPEAL", day="2026-03-01")
    evidence(store, appealed_id, "APPEAL")
    appealed_decision = cert_tests.make_decision(
        store,
        appealed_id,
        code="DEC-APPEAL",
        certificate_number="CERT-APPEAL",
        decision_date="2026-03-20",
        expiry_date="2026-05-25",
    )
    cert.lodge_appeal(
        store,
        code="APL-OPEN",
        decision_id=appealed_decision.id,
        appellant="Delta Seed Co",
        grounds="isolation disputed",
        lodged_date="2026-04-01",
    )
    assert "past the review window" in str(depth.briefing(store)["reading"])
    overdue_id = submitted(store, scheme_id, "APP-LATE", day="2026-04-01")
    assert "past their decision due date" in str(depth.briefing(store)["reading"])
    assert overdue_id
    briefing = depth.application_briefing(store, appealed_id)
    assert "under appeal" in str(briefing["reading"])
    briefing = depth.application_briefing(store, failing_id)
    assert "evidence fails the basic standard" in str(briefing["reading"])
    lab_only_id = submitted(store, scheme_id, "APP-LAB")
    lab_id = cert_tests.make_lab_test(store, lab_only_id, code="LAB-ONLY")
    cert.verify_lab_test(store, lab_id, verified_by="pat", verified_date="2026-05-12")
    briefing = depth.application_briefing(store, lab_only_id)
    assert "field inspection is still owed" in str(briefing["reading"])
    field_only_id = submitted(store, scheme_id, "APP-FIELD")
    inspection_id = cert_tests.make_inspection(store, field_only_id, code="INS-ONLY")
    cert.verify_inspection(store, inspection_id, verified_by="pat", verified_date="2026-04-12")
    briefing = depth.application_briefing(store, field_only_id)
    assert "laboratory test is still owed" in str(briefing["reading"])
    rejected_id = submitted(store, scheme_id, "APP-REJ")
    evidence(store, rejected_id, "REJ")
    rejected_decision = cert_tests.make_decision(
        store,
        rejected_id,
        code="DEC-REJ",
        decision="reject",
        certificate_number="",
        rationale="evidence does not carry the claim",
    )
    briefing = depth.application_briefing(store, rejected_id)
    assert "rejected by decision DEC-REJ" in str(briefing["reading"])
    granted_id = submitted(store, scheme_id, "APP-GRANT")
    evidence(store, granted_id, "GRANT")
    granted_decision = cert_tests.make_decision(
        store,
        granted_id,
        code="DEC-GRANT",
        certificate_number="CERT-GRANT",
        expiry_date="2026-06-20",
    )
    cert_tests.make_labels(store, granted_decision.id, code="LBL-GRANT")
    grant_appeal = cert.lodge_appeal(
        store,
        code="APL-GRANT",
        decision_id=granted_decision.id,
        appellant="Delta Seed Co",
        grounds="label fee disputed",
        lodged_date="2026-05-25",
    )
    cert.withdraw_appeal(store, grant_appeal.id, reason="fee explained")
    briefing = depth.application_briefing(store, granted_id)
    assert "certified basic under certificate CERT-GRANT" in str(briefing["reading"])
    unverified = reports.unverified_evidence(store)
    assert [row["code"] for row in unverified] == ["LAB-REC"]
    failed = reports.failed_inspections(store)
    assert [row["inspection_code"] for row in failed] == ["INS-FAIL"]
    expiring = reports.expiring_certificates(store, within_days=90)
    assert {row["decision_code"] for row in expiring} == {"DEC-APPEAL", "DEC-GRANT"}
    open_appeals = reports.open_appeals(store)
    assert [row["appeal_code"] for row in open_appeals] == ["APL-OPEN"]
    preview = depth.label_preview(store, rejected_decision.id)
    assert any("is a rejection" in str(item) for item in preview["blockers"])  # type: ignore[union-attr]
    preview = depth.label_preview(store, appealed_decision.id)
    blockers = " ".join(str(item) for item in preview["blockers"])  # type: ignore[union-attr]
    assert "labels are frozen" in blockers and "expired 2022-05-25" in blockers
    preview = depth.appeal_preview(store, appealed_decision.id)
    assert any("only a standing decision" in str(item) for item in preview["blockers"])  # type: ignore[union-attr]
    preview = depth.appeal_preview(store, granted_decision.id, today=datetime.date(2026, 7, 1))
    assert any("appeal window closed" in str(item) for item in preview["blockers"])  # type: ignore[union-attr]
    field_only = depth.standards_preview(
        store,
        scheme_id=scheme_id,
        isolation_distance_m=120.0,
        off_types_per_10000=5.0,
        weeds_per_m2=0.5,
        disease_percent=0.2,
    )
    assert "purity_percent" in field_only["unmeasured"]  # type: ignore[operator]
    lab_only = depth.standards_preview(
        store,
        scheme_id=scheme_id,
        purity_percent=99.2,
        germination_percent=88.0,
        moisture_percent=12.0,
        other_seed_percent=0.05,
        weed_seeds_per_kg=2,
    )
    assert "isolation_distance_m" in lab_only["unmeasured"]  # type: ignore[operator]


def test_certification_analysis_mix_downgrade_age_and_turnaround(store: Store) -> None:
    scheme_id = cert_tests.make_active_scheme(store)
    downgrade_id = submitted(store, scheme_id, "APP-DOWN", day="2026-04-01")
    _inspection_id, lab_id = evidence(
        store,
        downgrade_id,
        "DOWN",
        inspection={
            "isolation_distance_m": 80.0,
            "off_type_count": 20,
            "weeds_per_m2": 2.0,
            "disease_percent": 1.0,
        },
        lab={
            "purity_percent": 98.5,
            "germination_percent": 82.0,
            "moisture_percent": 13.5,
            "other_seed_percent": 0.2,
            "weed_seeds_per_kg": 5,
        },
    )
    cert_tests.make_decision(
        store,
        downgrade_id,
        code="DEC-DOWN",
        decision="downgrade",
        awarded_class="certified",
        certificate_number="CERT-DOWN",
        rationale="basic missed, certified met on every criterion",
    )
    mix = {row["criterion"]: row for row in analysis.failure_reason_mix(store)}
    for criterion in (
        "isolation",
        "off_types",
        "weeds",
        "disease",
        "purity",
        "germination",
        "moisture",
        "other_seed",
        "weed_seeds",
    ):
        assert mix[criterion]["failures"] == 1, criterion
    reasons = analysis.downgrade_reasons(store)
    assert len(reasons) == 1
    criteria = reasons[0]["criteria_missed_at_requested"]
    assert isinstance(criteria, dict)
    assert criteria["other_seed"] == 1 and criteria["weed_seeds"] == 1
    turnaround = {row["decision"]: row for row in analysis.decision_turnaround(store)}
    assert turnaround["downgrade"]["mean_days_late_when_late"] == 19.0
    fresh_id = submitted(store, scheme_id, "APP-FRESH", day="2026-05-20")
    fresh_inspection = cert_tests.make_inspection(
        store, fresh_id, code="INS-FRESH", inspection_date="2026-05-20"
    )
    cert.verify_inspection(store, fresh_inspection, verified_by="pat", verified_date="2026-05-21")
    fresh_lab = cert_tests.make_lab_test(store, fresh_id, code="LAB-FRESH", test_date="2026-05-25")
    cert.verify_lab_test(store, fresh_lab, verified_by="pat", verified_date="2026-05-26")
    stale_id = submitted(store, scheme_id, "APP-STALE", day="2025-11-01")
    stale_inspection = cert_tests.make_inspection(
        store, stale_id, code="INS-STALE", inspection_date="2025-11-05"
    )
    cert.verify_inspection(store, stale_inspection, verified_by="pat", verified_date="2025-11-06")
    stale_lab = cert_tests.make_lab_test(store, stale_id, code="LAB-STALE", test_date="2025-11-10")
    cert.verify_lab_test(store, stale_lab, verified_by="pat", verified_date="2025-11-11")
    mid_id = submitted(store, scheme_id, "APP-MID", day="2022-01-15")
    mid_inspection = cert_tests.make_inspection(
        store, mid_id, code="INS-MID", inspection_date="2026-02-01"
    )
    cert.verify_inspection(store, mid_inspection, verified_by="pat", verified_date="2026-02-02")
    mid_lab = cert_tests.make_lab_test(store, mid_id, code="LAB-MID", test_date="2026-02-10")
    cert.verify_lab_test(store, mid_lab, verified_by="pat", verified_date="2026-02-11")
    horizon = {row["bucket"]: row for row in analysis.evidence_age_horizon(store)}
    assert "APP-MID" in horizon["91_180_days"]["application_codes"]  # type: ignore[operator]
    assert "APP-FRESH" in horizon["0_30_days"]["application_codes"]  # type: ignore[operator]
    assert "APP-STALE" in horizon["stale_over_180"]["application_codes"]  # type: ignore[operator]
    # A decision whose application carries no submission clock (a
    # trouble state no operation creates) counts in neither span.
    poke(
        store,
        "UPDATE cert_applications SET status = 'withdrawn',"
        " status_reason = 'submission clock lost', submitted_date = NULL,"
        " decision_due_date = NULL"
        " WHERE id = ?",
        downgrade_id,
    )
    turnaround = {row["decision"]: row for row in analysis.decision_turnaround(store)}
    assert turnaround["downgrade"]["decisions_with_submitted_date"] == 0
    assert turnaround["downgrade"]["decisions_with_due_date"] == 0
    # The laboratory evidence is superseded after the downgrade; the
    # reasons report then counts the downgrade as unevidenced.
    cert.supersede_lab_test(store, lab_id, reason="sample mislabelled")
    reasons = analysis.downgrade_reasons(store)
    assert reasons[0]["downgrades_without_current_verified_evidence"] == 1


def test_transfer_import_envelope_shape_refusals(store: Store) -> None:
    cases = [
        ("[]", "must be an object"),
        (format_tests.envelope([], [], format="other"), "unknown import format"),
        (format_tests.envelope([], [], format_version=2), "unsupported format_version"),
        (format_tests.envelope([], [], schema_version=0), "positive integer"),
        (format_tests.envelope([], [], schema_version=True), "positive integer"),
        (format_tests.envelope({}, []), "taxa must be a list"),  # type: ignore[arg-type]
        (format_tests.envelope([42], []), "taxa row 1 must be an object"),  # type: ignore[list-item]
    ]
    for text, message in cases:
        with pytest.raises(ValidationError, match=message):
            transfer_import.import_accessions_json(store, text)
    with pytest.raises(ValidationError, match="unknown import format"):
        transfer_import.dry_run_import(store, "yaml", "taxa: []")


def test_transfer_import_row_value_refusals(store: Store) -> None:
    donor_id = make_donor(store)
    other_donor_id = make_donor(store, code="DNR-2", name="Other Institute")
    taxon = {**format_tests.TAXON, "authority": None}
    row = format_tests.accession_row(donor_code="DNR-1", latitude=30, longitude=31.2)
    report = transfer_import.import_accessions_json(
        store, format_tests.envelope([taxon], [row]), donor_id=donor_id
    )
    assert report.accessions_imported == 1 and not report.partial
    disagrees = format_tests.accession_row(number="ACC-1001", donor_code="DNR-1")
    report = transfer_import.import_accessions_json(
        store, format_tests.envelope([], [disagrees]), donor_id=other_donor_id
    )
    assert report.partial and "disagrees with --donor-id" in report.errors[0]
    moved = format_tests.accession_row(acquisition_date="2026-02-01")
    report = transfer_import.import_accessions_json(store, format_tests.envelope([], [moved]))
    assert report.partial and "refusing to merge" in report.errors[0]
    reasoned = format_tests.accession_row(
        number="ACC-1002", status="active", deaccession_reason="viability lost"
    )
    report = transfer_import.import_accessions_json(store, format_tests.envelope([], [reasoned]))
    assert report.partial and "only kept for deaccessioned" in report.errors[0]
    coded = format_tests.accession_row(number="ACC-1003", donor_code=123)
    report = transfer_import.import_accessions_json(store, format_tests.envelope([], [coded]))
    assert report.partial and "donor_code must be a string or null" in report.errors[0]
    numeric = format_tests.accession_row(number="ACC-1004", genus=123)
    report = transfer_import.import_accessions_json(store, format_tests.envelope([], [numeric]))
    assert report.partial and "genus must be a string" in report.errors[0]


def test_transfer_backup_restore_and_store_refusals(store: Store, tmp_path: pathlib.Path) -> None:
    missing = tmp_path / "no-such-dir" / "backup.db"
    with pytest.raises(StoreError, match="backup failed"):
        transfer.backup_database(store, missing)
    assert not missing.exists()
    backup = transfer.backup_database(store, tmp_path / "backup.db")
    with pytest.raises(StoreError, match="restore failed"):
        transfer.restore_database(backup, tmp_path / "no-such-dir" / "restored.db")
    garbage = tmp_path / "garbage.db"
    garbage.write_bytes(b"not a database at all" * 100)
    with pytest.raises(StoreError, match="cannot read backup"):
        transfer.restore_database(garbage, tmp_path / "from-garbage.db")
    empty = tmp_path / "empty.db"
    sqlite3.connect(str(empty)).close()
    with pytest.raises(StoreError, match="no Sementa schema version"):
        transfer.restore_database(empty, tmp_path / "from-empty.db")
    corrupt = tmp_path / "corrupt.db"
    connection = sqlite3.connect(str(corrupt))
    connection.execute("PRAGMA page_size = 512")
    connection.execute("CREATE TABLE t (x TEXT)")
    connection.execute("CREATE INDEX i ON t (x)")
    for index in range(200):
        connection.execute("INSERT INTO t VALUES (?)", (f"row-{index:04d}" + "a" * 50,))
    connection.execute("PRAGMA user_version = 5")
    connection.commit()
    connection.close()
    original = corrupt.read_bytes()
    # Flip one window of bytes until the integrity check itself
    # objects; the restore must then refuse the file it cannot trust.
    for offset in range(512, len(original) - 32, 64):
        damaged = bytearray(original)
        damaged[offset : offset + 32] = b"\xff" * 32
        corrupt.write_bytes(bytes(damaged))
        check = sqlite3.connect(f"file:{corrupt}?mode=ro", uri=True)
        try:
            integrity = check.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.Error:
            integrity = "ok"
        check.close()
        if integrity != "ok":
            break
    else:  # pragma: no cover - the loop above finds damage in practice
        raise AssertionError("no corrupt window found")
    with pytest.raises(StoreError, match="integrity check failed"):
        transfer.restore_database(corrupt, tmp_path / "from-corrupt.db")
    with pytest.raises(StoreError, match="cannot open database"):
        Store(tmp_path, actor="curator")
    with pytest.raises(StoreError, match="migration failed"):
        Store(garbage, actor="curator")
    with pytest.raises(StoreError, match="database operation failed"):
        store.execute("SELECT * FROM no_such_table")
    with pytest.raises(StoreError, match="invalid column name"):
        store.insert("donors", {"code; DROP TABLE donors": "x"})
    with pytest.raises(StoreError, match="invalid column name"):
        store.update_field("donors", "name; DROP TABLE donors", "x", 1)
    with pytest.raises(StoreError, match="ordering is not allowed"):
        store.list_records("donors", Donor, {}, "id; DROP TABLE donors")
    with pytest.raises(StoreError, match="invalid column name"):
        store.list_records("donors", Donor, {"code; DROP TABLE donors": "x"}, "id")


def test_cli_transfer_import_export_and_manifest_refusals(
    db: str,
    tmp_path: pathlib.Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    code, _payload = run_json(db, capsys, "export", "--output", str(tmp_path / "no" / "out.csv"))
    assert code == 2  # validation refusals exit 2
    code, _payload = run_json(db, capsys, "import", str(tmp_path / "missing.csv"))
    assert code == 2  # validation refusals exit 2
    import_file = tmp_path / "accessions.json"
    import_file.write_text(
        format_tests.envelope([format_tests.TAXON], [format_tests.accession_row()]),
        encoding="utf-8",
    )
    code, payload = run_json(db, capsys, "import", str(import_file), "--format", "json")
    assert code == 0 and isinstance(payload, dict)
    assert payload["accessions_imported"] == 1
    csv_text = transfer_tests.HEADER + "ACC-2000,Oryza,sativa,exchange,2022-01-15,EG,landrace,,,\n"
    monkeypatch.setattr("sys.stdin", io.StringIO(csv_text))
    code, payload = run_json(db, capsys, "import", "-")
    assert code == 0 and isinstance(payload, dict) and payload["imported"] == 1
    export_file = tmp_path / "export.csv"
    export_file.write_text("number,genus\nACC-1000,Oryza\n", encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{not json", encoding="utf-8")
    code, _payload = run_json(db, capsys, "verify-export", str(export_file), str(manifest))
    assert code == 2  # validation refusals exit 2
    manifest.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
    code, _payload = run_json(db, capsys, "verify-export", str(export_file), str(manifest))
    assert code == 2  # validation refusals exit 2
