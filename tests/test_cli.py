import json
import pathlib

import pytest

from sementa.cli import main


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    return str(tmp_path / "collection.db")


def run(db: str, *args: str) -> int:
    return main(["--db", db, "--actor", "curator", *args])


def run_json(db: str, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, object]:
    capsys.readouterr()
    code = main(["--db", db, "--actor", "curator", "--json", *args])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else None


def seed(db: str) -> None:
    assert run(db, "init") == 0
    assert (
        run(
            db,
            "taxon",
            "add",
            "--genus",
            "Triticum",
            "--species",
            "aestivum",
            "--family",
            "Poaceae",
            "--storage-behaviour",
            "orthodox",
        )
        == 0
    )
    assert (
        run(
            db,
            "donor",
            "add",
            "--code",
            "DNR-1",
            "--name",
            "Institute",
            "--type",
            "institution",
            "--agreement-status",
            "signed",
        )
        == 0
    )
    assert (
        run(
            db,
            "accession",
            "add",
            "--number",
            "ACC-0001",
            "--taxon-id",
            "1",
            "--donor-id",
            "1",
            "--acquisition-date",
            "2022-01-15",
            "--origin-country",
            "EG",
            "--biological-status",
            "landrace",
        )
        == 0
    )
    assert (
        run(
            db,
            "chamber",
            "add",
            "--code",
            "BASE-1",
            "--name",
            "Base vault",
            "--type",
            "base",
            "--temperature-c",
            "-18",
            "--relative-humidity",
            "15",
            "--capacity-lots",
            "100",
        )
        == 0
    )
    assert (
        run(
            db,
            "lot",
            "add",
            "--code",
            "LOT-1",
            "--accession-id",
            "1",
            "--chamber-id",
            "1",
            "--harvest-year",
            "2025",
            "--quantity-seeds",
            "5000",
        )
        == 0
    )


def test_full_workflow_text_and_json(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    code, payload = run_json(db, capsys, "accession", "show", "ACC-0001")
    assert code == 0
    assert isinstance(payload, dict) and payload["number"] == "ACC-0001"
    code, payload = run_json(
        db,
        capsys,
        "viability",
        "record",
        "--lot-id",
        "1",
        "--test-date",
        "2026-05-01",
        "--seeds-tested",
        "200",
        "--normal-seedlings",
        "184",
        "--analyst",
        "lab",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["germination_percent"] == 92.0
    code, payload = run_json(db, capsys, "report", "summary")
    assert code == 0
    assert isinstance(payload, dict) and payload["accessions_total"] == 1
    assert run(db, "taxon", "list") == 0
    out = capsys.readouterr().out
    assert "Triticum" in out
    assert run(db, "health") == 0
    assert "schema_version" in capsys.readouterr().out


def test_exit_code_contract(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    # Negative answer: not found -> 1.
    assert run(db, "accession", "show", "ACC-9999") == 1
    assert "not_found" in capsys.readouterr().err
    # Unusable input: invalid genus -> 2.
    assert (
        run(
            db,
            "taxon",
            "add",
            "--genus",
            "triticum",
            "--species",
            "aestivum",
            "--family",
            "Poaceae",
        )
        == 2
    )
    # Conflict -> 1.
    assert run(db, "donor", "add", "--code", "DNR-1", "--name", "Again", "--type", "person") == 1
    # Untested lot is due -> 1; after a fresh test -> 0.
    assert run(db, "viability", "due") == 1
    assert (
        run(
            db,
            "viability",
            "record",
            "--lot-id",
            "1",
            "--test-date",
            "2026-05-01",
            "--seeds-tested",
            "200",
            "--normal-seedlings",
            "196",
            "--analyst",
            "lab",
        )
        == 0
    )
    assert run(db, "viability", "due") == 0
    # Below-floor report with no rows -> 0.
    assert run(db, "report", "below-floor") == 0


def test_mission_and_lot_operations(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    assert (
        run(
            db,
            "mission",
            "add",
            "--code",
            "MSN-1",
            "--title",
            "Survey",
            "--lead-collector",
            "A",
            "--start-date",
            "2026-03-01",
            "--end-date",
            "2026-03-10",
            "--permit-reference",
            "P-1",
        )
        == 0
    )
    assert run(db, "mission", "transition", "1", "active") == 0
    assert run(db, "lot", "split", "1", "--new-code", "LOT-1B", "--quantity-seeds", "1000") == 0
    assert run(db, "lot", "adjust", "1", "--delta", "-100", "--reason", "sample") == 0
    code, payload = run_json(db, capsys, "lot", "show", "LOT-1")
    assert code == 0
    assert isinstance(payload, dict) and payload["quantity_seeds"] == 3900
    assert run(db, "audit", "--entity", "seed_lot") == 0
    assert "lot.split" in capsys.readouterr().out


def test_export_import_backup_restore(
    db: str, tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seed(db)
    export_file = tmp_path / "accessions.csv"
    assert run(db, "export", "--output", str(export_file)) == 0
    assert "ACC-0001" in export_file.read_text()
    assert run(db, "export") == 0
    assert "number,genus" in capsys.readouterr().out
    # Re-importing the same numbers is a partial result -> exit 1.
    assert run(db, "import", str(export_file), "--donor-id", "1") == 1
    backup = tmp_path / "backup.db"
    assert run(db, "backup", str(backup)) == 0
    restored = tmp_path / "restored.db"
    assert run(db, "restore", str(backup), str(restored)) == 0
    assert main(["--db", str(restored), "--actor", "curator", "accession", "show", "ACC-0001"]) == 0


def test_json_error_shape(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    capsys.readouterr()
    code = main(["--db", db, "--actor", "curator", "--json", "accession", "show", "ACC-9999"])
    assert code == 1
    err = json.loads(capsys.readouterr().err)
    assert err["error"] == "not_found"


def test_list_and_status_commands(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    for argv in (
        ("donor", "list"),
        ("donor", "agreement", "1", "expired"),
        ("mission", "list"),
        ("accession", "list", "--status", "active"),
        ("accession", "status", "1", "quarantine"),
        ("accession", "status", "1", "active"),
        ("chamber", "list"),
        ("chamber", "status", "1", "maintenance"),
        ("chamber", "status", "1", "operational"),
        ("lot", "list", "--status", "available"),
        ("viability", "list"),
        ("report", "chambers"),
        ("report", "without-lots"),
        ("taxon", "show", "1"),
    ):
        assert run(db, *argv) == 0, argv
    capsys.readouterr()
    assert run(db, "lot", "move", "1") == 0
    assert run(db, "lot", "discard", "1", "--reason", "mould") == 0
    code, payload = run_json(db, capsys, "lot", "list", "--status", "discarded")
    assert code == 0
    assert isinstance(payload, list) and len(payload) == 1


def test_distribution_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    assert (
        run(
            db,
            "recipient",
            "add",
            "--code",
            "RCP-1",
            "--name",
            "University",
            "--type",
            "institution",
            "--country",
            "KE",
        )
        == 0
    )
    assert (
        run(
            db,
            "viability",
            "record",
            "--lot-id",
            "1",
            "--test-date",
            "2026-05-01",
            "--seeds-tested",
            "200",
            "--normal-seedlings",
            "190",
            "--analyst",
            "lab",
        )
        == 0
    )
    assert (
        run(
            db,
            "distribution",
            "add",
            "--code",
            "REQ-1",
            "--recipient-id",
            "1",
            "--purpose",
            "research",
            "--requested-date",
            "2026-05-20",
            "--fee-per-item",
            "12.50",
            "--shipping",
            "30.00",
        )
        == 0
    )
    assert run(db, "distribution", "add-item", "1", "--lot-id", "1", "--quantity-seeds", "200") == 0
    code, payload = run_json(db, capsys, "distribution", "show", "1")
    assert code == 0
    assert isinstance(payload, dict) and payload["total_usd"] == "42.50"
    assert run(db, "distribution", "transition", "1", "submitted") == 0
    assert run(db, "distribution", "transition", "1", "approved") == 0
    # Shipping is refused until MTA and payment settle: exit 1.
    assert run(db, "distribution", "transition", "1", "shipped") == 1
    assert run(db, "distribution", "mta", "1", "--reference", "MTA-9", "--status", "signed") == 0
    assert run(db, "distribution", "payment", "1", "paid") == 0
    assert run(db, "distribution", "transition", "1", "shipped") == 0
    assert run(db, "recipient", "list") == 0
    assert run(db, "distribution", "list", "--status", "shipped") == 0
