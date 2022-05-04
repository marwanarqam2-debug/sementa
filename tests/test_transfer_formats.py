# ===== tests/test_transfer_formats.py =====
import argparse
import hashlib
import json
import pathlib
import stat

import pytest

from conftest import TODAY, make_accession, make_donor, make_taxon, make_viability_test
from sementa.accessions import count_accessions, create_accession, get_accession_by_number
from sementa.cli_transfer import handle_export, handle_import, handle_verify_export
from sementa.errors import ValidationError
from sementa.missions import create_mission
from sementa.store import Store
from sementa.taxa import count_taxa
from sementa.transfer_formats import (
    DWC_COLUMNS,
    MCPD_COLUMNS,
    export_accessions_json,
    export_accessions_mcpd,
    export_lots_csv,
    export_occurrences_dwc,
    export_viability_csv,
)
from sementa.transfer_import import dry_run_import, import_accessions_json
from sementa.transfer_manifest import verify_manifest


def audit_count(store: Store) -> int:
    row = store.fetch_one("SELECT COUNT(*) AS n FROM audit_log")
    return int(row["n"]) if row is not None else 0


def envelope(taxa: list[object], accessions: list[object], **overrides: object) -> str:
    payload: dict[str, object] = {
        "format": "sementa-accessions",
        "format_version": 1,
        "schema_version": 1,
        "taxa": taxa,
        "accessions": accessions,
        **overrides,
    }
    return json.dumps(payload)


TAXON = {
    "genus": "Oryza",
    "species": "sativa",
    "family": "Poaceae",
    "storage_behaviour": "orthodox",
}


def accession_row(**overrides: object) -> dict[str, object]:
    return {
        "number": "ACC-1000",
        "genus": "Oryza",
        "species": "sativa",
        "acquisition_source": "exchange",
        "acquisition_date": "2022-01-15",
        **overrides,
    }


def test_mcpd_export_maps_descriptors(store: Store, seeded_ids: dict[str, int]) -> None:
    bundle = export_accessions_mcpd(store)
    lines = bundle.text.splitlines()
    assert lines[0] == ",".join(MCPD_COLUMNS)
    assert bundle.row_count == 1 and bundle.format_name == "accessions-mcpd-csv"
    # ACQDATE is YYYYMMDD, donor travels as code+name, SAMPSTAT blank
    # for the seeded accession's unknown biological status.
    assert "ACC-0001,Triticum,aestivum,,,20260115" in lines[1]
    assert lines[1].endswith(",,DNR-1,Institute")


def test_mcpd_sampstat_codes(store: Store) -> None:
    taxon_id = make_taxon(store)
    donor_id = make_donor(store)
    make_accession(
        store,
        taxon_id,
        donor_id,
        biological_status="landrace",
        origin_country="EG",
        latitude=30.0,
        longitude=31.2,
    )
    row = export_accessions_mcpd(store).text.splitlines()[1]
    assert ",EG,30.0,31.2,,,300," in row


def test_dwc_export_is_honest_about_event_date(store: Store, seeded_ids: dict[str, int]) -> None:
    bundle = export_occurrences_dwc(store)
    header, row = bundle.text.splitlines()
    assert header == ",".join(DWC_COLUMNS)
    assert "sementa:accession:ACC-0001,ACC-0001,LivingSpecimen,present" in row
    assert "Triticum aestivum,Triticum,aestivum,,Poaceae" in row
    assert "eventDate is acquisition date" in row


def test_lots_and_viability_csv(store: Store, seeded_ids: dict[str, int]) -> None:
    make_viability_test(store, seeded_ids["lot"])
    lots = export_lots_csv(store)
    assert "LOT-1,ACC-0001,BASE-1,,2025,5000" in lots.text
    viability = export_viability_csv(store)
    assert viability.row_count == 1
    # 184/200 normal seedlings; counts stay authoritative beside %.
    assert ",200,184,0,0,0,92.0,92.0,lab," in viability.text


def test_json_round_trip_into_empty_database(
    store: Store, seeded_ids: dict[str, int], tmp_path: pathlib.Path
) -> None:
    bundle = export_accessions_json(store)
    assert bundle.counts == (("taxa", 1), ("accessions", 1))
    # Deterministic: re-export is byte-identical.
    assert export_accessions_json(store).text == bundle.text
    with Store(tmp_path / "other.db", actor="curator") as other:
        make_donor(other)  # donor_code DNR-1 resolves, never created
        report = import_accessions_json(other, bundle.text)
        assert not report.partial and report.taxa_imported == 1
        assert report.accessions_imported == 1 and count_accessions(other) == 1
        # Second import: taxon reused identically, accession conflicts.
        again = import_accessions_json(other, bundle.text)
        assert again.taxa_reused == 1 and again.failed == 1 and again.partial
        assert "already exists" in again.errors[0]


def test_json_import_per_row_errors_keep_good_rows(store: Store) -> None:
    text = envelope(
        [TAXON, {"genus": "bad", "species": "sativa", "family": "Poaceae"}],
        [
            accession_row(),
            accession_row(number="ACC-1001", genus="Zea", species="mays"),
            accession_row(number="ACC-1002", latitude="north", longitude=31.0),
            accession_row(number="ACC-1003", donor_code="NOPE-1", acquisition_source="donation"),
        ],
    )
    report = import_accessions_json(store, text)
    assert report.accessions_imported == 1 and report.failed == 4 and report.partial
    assert report.errors[0].startswith("taxa row 2:")
    assert "unknown taxon" in report.errors[1]
    assert "latitude must be a number" in report.errors[2]
    assert "unknown donor code" in report.errors[3]
    assert count_accessions(store) == 1 and count_taxa(store) == 1


def test_json_import_refuses_unknown_fields_and_bad_envelope(store: Store) -> None:
    with pytest.raises(ValidationError, match="unknown fields: notes"):
        import_accessions_json(store, envelope([{**TAXON, "notes": "x"}], []))
    with pytest.raises(ValidationError, match="unknown fields: donor_id"):
        import_accessions_json(store, envelope([], [accession_row(donor_id=3)]))
    with pytest.raises(ValidationError, match="envelope keys wrong"):
        import_accessions_json(store, envelope([], [], extra=True))
    with pytest.raises(ValidationError, match="not valid JSON"):
        import_accessions_json(store, "{nope")
    with pytest.raises(ValidationError, match="newer than this database"):
        import_accessions_json(store, envelope([], [], schema_version=9999))
    assert count_taxa(store) == 0 and count_accessions(store) == 0


def test_json_import_conflicting_taxon_is_not_merged(store: Store) -> None:
    make_taxon(store, genus="Oryza", species="sativa", family="Poaceae")
    text = envelope([{**TAXON, "family": "Fabaceae"}], [accession_row()])
    report = import_accessions_json(store, text)
    # Accession still resolves to the stored taxon by exact name.
    assert report.failed == 1 and "refusing to merge" in report.errors[0]
    assert report.accessions_imported == 1


def test_json_import_status_and_mission_round_trip(store: Store) -> None:
    mission = create_mission(
        store,
        code="MSN-1",
        title="Delta",
        lead_collector="A",
        start_date="2025-10-01",
        end_date="2025-10-20",
    )
    text = envelope(
        [TAXON],
        [
            accession_row(
                acquisition_source="collecting", mission_code="MSN-1", status="quarantine"
            ),
            accession_row(
                number="ACC-1001",
                status="deaccessioned",
                deaccession_reason="duplicate of ACC-1000",
            ),
            accession_row(number="ACC-1002", status="deaccessioned"),
        ],
    )
    report = import_accessions_json(store, text)
    assert report.accessions_imported == 2 and report.failed == 1
    assert get_accession_by_number(store, "ACC-1000").mission_id == mission.id
    assert get_accession_by_number(store, "ACC-1000").status == "quarantine"
    gone = get_accession_by_number(store, "ACC-1001")
    assert gone.status == "deaccessioned" and "duplicate" in gone.deaccession_reason


def test_dry_run_writes_nothing_including_audit(store: Store) -> None:
    before = audit_count(store)
    report = dry_run_import(store, "json", envelope([TAXON], [accession_row()]))
    assert report.dry_run and report.accessions_imported == 1 and not report.partial
    csv_text = "number,genus,species,acquisition_date\n" "ACC-2000,Oryza,sativa,2022-01-15\n"
    csv_report = dry_run_import(store, "csv", csv_text)
    assert csv_report.failed == 1 and "unknown taxon" in csv_report.errors[0]
    assert count_taxa(store) == 0 and count_accessions(store) == 0
    assert audit_count(store) == before


def test_manifest_verifies_and_detects_tampering(store: Store, seeded_ids: dict[str, int]) -> None:
    bundle = export_accessions_json(store)
    manifest = bundle.manifest()
    assert manifest["sha256"] == hashlib.sha256(bundle.text.encode()).hexdigest()
    assert manifest["schema_version"] == store.schema_version
    assert verify_manifest(bundle.text, manifest)["row_count"] == 1
    with pytest.raises(ValidationError, match="checksum"):
        verify_manifest(bundle.text.replace("ACC-0001", "ACC-9999"), manifest)
    with pytest.raises(ValidationError, match="manifest keys wrong"):
        verify_manifest(bundle.text, {**manifest, "surprise": 1})


def test_cli_export_import_verify_round_trip(
    store: Store, seeded_ids: dict[str, int], tmp_path: pathlib.Path
) -> None:
    out, manifest_path = tmp_path / "acc.json", tmp_path / "acc.manifest.json"
    args = argparse.Namespace(format="json", output=str(out), manifest_output=str(manifest_path))
    payload, status = handle_export(store, args)
    assert status == 0 and isinstance(payload, dict) and payload["rows"] == 1
    assert stat.S_IMODE(out.stat().st_mode) == 0o600
    verify_args = argparse.Namespace(input=str(out), manifest=str(manifest_path))
    verified, status = handle_verify_export(store, verify_args)
    assert status == 0 and isinstance(verified, dict) and verified["verified"] is True
    out.write_text(
        out.read_text(encoding="utf-8").replace("ACC-0001", "ACC-0002"), encoding="utf-8"
    )
    with pytest.raises(ValidationError, match="checksum"):
        handle_verify_export(store, verify_args)


def test_cli_legacy_csv_and_dry_run_exit_codes(
    store: Store, seeded_ids: dict[str, int], tmp_path: pathlib.Path
) -> None:
    text, status = handle_export(
        store, argparse.Namespace(format="csv", output=None, manifest_output=None)
    )
    assert status == 0 and isinstance(text, str) and "ACC-0001,Triticum" in text
    source = tmp_path / "in.json"
    source.write_text(
        envelope([TAXON], [accession_row(), accession_row(number="bad number")]), encoding="utf-8"
    )
    args = argparse.Namespace(input=str(source), format="json", donor_id=None, dry_run=True)
    payload, status = handle_import(store, args)
    assert status == 1 and isinstance(payload, dict) and payload["dry_run"] is True
    assert count_accessions(store) == 1  # only the seeded accession
    with pytest.raises(ValidationError, match="must differ"):
        handle_export(store, argparse.Namespace(format="csv", output="x", manifest_output="x"))


def test_export_of_empty_collection(store: Store) -> None:
    for bundle in (
        export_accessions_mcpd(store),
        export_lots_csv(store),
        export_viability_csv(store),
        export_occurrences_dwc(store),
    ):
        assert bundle.row_count == 0 and len(bundle.text.splitlines()) == 1
        verify_manifest(bundle.text, bundle.manifest())
    create_accession(
        store,
        number="ACC-1",
        taxon_id=make_taxon(store),
        acquisition_source="exchange",
        acquisition_date="2022-01-15",
        today=TODAY,
    )
    assert export_accessions_json(store).row_count == 1
