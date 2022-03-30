import json
import pathlib

import pytest

from sementa.cli import main


@pytest.fixture()
def db(tmp_path: pathlib.Path) -> str:
    return str(tmp_path / "collection.db")


def run(db: str, *args: str) -> int:
    return main(["--db", db, "--actor", "curator", *args])


def run_ok(db: str, *args: str) -> None:
    assert run(db, *args) == 0, args


def run_json(db: str, capsys: pytest.CaptureFixture[str], *args: str) -> tuple[int, object]:
    capsys.readouterr()
    code = main(["--db", db, "--actor", "curator", "--json", *args])
    out = capsys.readouterr().out
    return code, json.loads(out) if out.strip() else None


def seed(db: str) -> None:
    """One taxon, donor, accession, chamber, and lot via the real CLI."""
    run_ok(db, "init")
    run_ok(
        db,
        *"taxon add --genus Triticum --species aestivum --family Poaceae".split(),
        "--storage-behaviour",
        "orthodox",
    )
    run_ok(
        db,
        *"donor add --code DNR-1 --name Institute --type institution".split(),
        "--agreement-status",
        "signed",
    )
    run_ok(
        db,
        *"accession add --number ACC-0001 --taxon-id 1 --donor-id 1".split(),
        "--acquisition-date",
        "2022-01-15",
        "--origin-country",
        "EG",
        "--biological-status",
        "landrace",
    )
    run_ok(
        db,
        *"chamber add --code BASE-1 --name Base-vault --type base".split(),
        "--temperature-c",
        "-18",
        "--relative-humidity",
        "15",
        "--capacity-lots",
        "100",
    )
    run_ok(
        db,
        *"lot add --code LOT-1 --accession-id 1 --chamber-id 1".split(),
        "--harvest-year",
        "2025",
        "--quantity-seeds",
        "5000",
    )


def record_viability(db: str, normal: str = "196") -> None:
    run_ok(
        db,
        *"viability record --lot-id 1 --test-date 2022-05-01".split(),
        "--seeds-tested",
        "200",
        "--normal-seedlings",
        normal,
        "--analyst",
        "lab",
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
    run_ok(db, "taxon", "list")
    out = capsys.readouterr().out
    assert "Triticum" in out
    run_ok(db, "health")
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
    record_viability(db, "196")
    assert run(db, "viability", "due") == 0
    # Below-floor report with no rows -> 0.
    run_ok(db, "report", "below-floor")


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
    run_ok(db, "mission", "transition", "1", "active")
    run_ok(db, "lot", "split", "1", "--new-code", "LOT-1B", "--quantity-seeds", "1000")
    run_ok(db, "lot", "adjust", "1", "--delta", "-100", "--reason", "sample")
    code, payload = run_json(db, capsys, "lot", "show", "LOT-1")
    assert code == 0
    assert isinstance(payload, dict) and payload["quantity_seeds"] == 3900
    run_ok(db, "audit", "--entity", "seed_lot")
    assert "lot.split" in capsys.readouterr().out


def test_export_import_backup_restore(
    db: str, tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    seed(db)
    export_file = tmp_path / "accessions.csv"
    run_ok(db, "export", "--output", str(export_file))
    assert "ACC-0001" in export_file.read_text()
    run_ok(db, "export")
    assert "number,genus" in capsys.readouterr().out
    # Re-importing the same numbers is a partial result -> exit 1.
    assert run(db, "import", str(export_file), "--donor-id", "1") == 1
    backup = tmp_path / "backup.db"
    assert run(db, "backup", str(backup)) == 0
    restored = tmp_path / "restored.db"
    run_ok(db, "restore", str(backup), str(restored))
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
        run_ok(db, *argv)
    capsys.readouterr()
    run_ok(db, "lot", "move", "1")
    run_ok(db, "lot", "discard", "1", "--reason", "mould")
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
    record_viability(db, "190")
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
    run_ok(db, "distribution", "add-item", "1", "--lot-id", "1", "--quantity-seeds", "200")
    code, payload = run_json(db, capsys, "distribution", "show", "1")
    assert code == 0
    assert isinstance(payload, dict) and payload["total_usd"] == "42.50"
    run_ok(db, "distribution", "transition", "1", "submitted")
    run_ok(db, "distribution", "transition", "1", "approved")
    # Shipping is refused until MTA and payment settle: exit 1.
    assert run(db, "distribution", "transition", "1", "shipped") == 1
    assert run(db, "distribution", "mta", "1", "--reference", "MTA-9", "--status", "signed") == 0
    run_ok(db, "distribution", "payment", "1", "paid")
    assert run(db, "distribution", "transition", "1", "shipped") == 1  # no phyto cert yet
    run_ok(
        db,
        *"phyto issue --code PHYTO-1 --request-id 1".split(),
        "--issuing-authority",
        "Plant Health Authority",
        "--issued-date",
        "2026-05-25",
        "--expiry-date",
        "2027-05-25",
    )
    assert run(db, "distribution", "transition", "1", "shipped") == 1  # no export permit yet
    run_ok(
        db,
        *"permit create --code EXPORT-1 --type export".split(),
        "--issuing-authority",
        "Ministry",
        "--country",
        "KE",
        "--issued-date",
        "2026-05-20",
        "--expiry-date",
        "2027-05-20",
        "--request-id",
        "1",
    )
    run_ok(db, "distribution", "transition", "1", "shipped")
    run_ok(db, "recipient", "list")
    run_ok(db, "distribution", "list", "--status", "shipped")


def test_regeneration_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    record_viability(db, "120")  # 60% germination: below the floor
    code, payload = run_json(db, capsys, "regeneration", "due")
    assert code == 1  # candidates exist: negative answer
    assert isinstance(payload, list) and payload[0]["accession_number"] == "ACC-0001"
    run_ok(
        db,
        "regeneration",
        "plan",
        "--code",
        "REG-1",
        "--accession-id",
        "1",
        "--source-lot-id",
        "1",
        "--reason",
        "low_viability",
        "--site",
        "North field",
    )
    code, payload = run_json(db, capsys, "regeneration", "due")
    assert code == 0 and payload == []
    run_ok(db, "regeneration", "sow", "1", "--seeds-sown", "200", "--sowing-date", "2026-03-01")
    run_ok(
        db,
        "regeneration",
        "add-plot",
        "1",
        "--plot-code",
        "P1",
        "--row-count",
        "10",
        "--plants",
        "170",
    )
    run_ok(db, "regeneration", "establish", "1", "--plants-established", "170")
    code, payload = run_json(
        db,
        capsys,
        "regeneration",
        "harvest",
        "1",
        "--harvested-seeds",
        "20000",
        "--new-lot-code",
        "LOT-REG-1",
        "--chamber-id",
        "1",
    )
    assert code == 0
    assert isinstance(payload, dict) and payload["multiplication_ratio"] == 100.0
    assert payload["plot_plants_total"] == 170
    run_ok(db, "regeneration", "list", "--status", "harvested")
    run_ok(db, "regeneration", "show", "1")
    capsys.readouterr()
    run_ok(
        db,
        "regeneration",
        "plan",
        "--code",
        "REG-2",
        "--accession-id",
        "1",
        "--source-lot-id",
        "1",
        "--reason",
        "low_stock",
        "--site",
        "North field",
    )
    run_ok(db, "regeneration", "close", "2", "cancelled", "--reason", "field flooded")
    assert (
        run(db, "regeneration", "sow", "2", "--seeds-sown", "10", "--sowing-date", "2026-03-01")
        == 1
    )


def test_characterization_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *"characterization define-trait --code PLANT-HEIGHT".split(),
        "--name",
        "Plant height",
        "--type",
        "quantitative",
        "--unit",
        "cm",
        "--minimum-value",
        "10",
        "--maximum-value",
        "300",
        "--core",
    )
    run_ok(
        db,
        *"characterization define-trait --code AWN-COLOUR".split(),
        "--name",
        "Awn colour",
        "--type",
        "qualitative",
        "--scale-values",
        "white,red,black",
        "--core",
    )
    code, payload = run_json(db, capsys, "characterization", "gaps")
    assert code == 1 and isinstance(payload, list) and len(payload) == 1
    run_ok(
        db,
        *"characterization observe --accession-id 1 --trait-id 1".split(),
        "--observed-date",
        "2026-05-20",
        "--numeric-value",
        "121.5",
        "--sample-size",
        "20",
        "--observer",
        "field-team",
    )
    assert (
        run(
            db,
            *"characterization observe --accession-id 1 --trait-id 2".split(),
            "--observed-date",
            "2026-05-20",
            "--text-value",
            "purple",
            "--observer",
            "field-team",
        )
        == 2
    )
    run_ok(
        db,
        *"characterization observe --accession-id 1 --trait-id 2".split(),
        "--observed-date",
        "2026-05-20",
        "--text-value",
        "red",
        "--observer",
        "field-team",
    )
    code, payload = run_json(db, capsys, "characterization", "summary", "1")
    assert code == 0 and isinstance(payload, dict)
    assert payload["core_traits_covered"] == 2
    code, payload = run_json(db, capsys, "characterization", "stats", "1")
    assert code == 0 and isinstance(payload, dict) and payload["mean"] == 121.5
    run_ok(db, "characterization", "traits")
    run_ok(db, "characterization", "trait", "2")
    run_ok(db, "characterization", "observations", "--accession-id", "1")
    code, payload = run_json(db, capsys, "characterization", "gaps")
    assert code == 0 and payload == []


def test_quarantine_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *"quarantine open --code Q-1 --accession-id 1 --lot-id 1".split(),
        "--reason",
        "pest",
        "--organism",
        "Sitophilus oryzae",
        "--inspector",
        "inspector-a",
        "--opened-date",
        "2026-04-01",
    )
    code, payload = run_json(db, capsys, "accession", "show", "ACC-0001")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "quarantine"
    assert run(db, "quarantine", "clear", "1", "--cleared-date", "2026-04-05") == 1
    run_ok(
        db,
        *"quarantine inspect 1 --inspection-date 2022-04-10".split(),
        "--inspector",
        "inspector-a",
        "--method",
        "laboratory",
        "--result",
        "positive",
    )
    run_ok(
        db,
        *"quarantine treat 1 --treatment-date 2022-04-12 --type fumigation".split(),
        "--details",
        "phosphine",
        "--applied-by",
        "inspector-a",
        "--withholding-days",
        "7",
    )
    run_ok(
        db,
        *"quarantine inspect 1 --inspection-date 2022-04-20".split(),
        "--inspector",
        "inspector-a",
        "--method",
        "laboratory",
        "--result",
        "negative",
    )
    run_ok(db, "quarantine", "clear", "1", "--cleared-date", "2026-04-20")
    code, payload = run_json(db, capsys, "quarantine", "show", "1")
    assert code == 0 and isinstance(payload, dict) and payload["status"] == "cleared"
    run_ok(db, "quarantine", "list", "--status", "cleared")
    code, payload = run_json(db, capsys, "quarantine", "stale", "--older-than-days", "0")
    assert code == 0 and payload == []
    run_ok(db, *"phyto list --request-id 1".split())


def test_safety_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *"safety add-site --code PARTNER-1 --name Partner --country NO".split(),
        "--agreement-status",
        "signed",
        "--storage-conditions",
        "-18C vault",
    )
    code, payload = run_json(db, capsys, "safety", "coverage")
    assert code == 1 and isinstance(payload, dict) and payload["without_deposit"] == ["ACC-0001"]
    run_ok(
        db,
        *"safety plan --code DEP-1 --accession-id 1 --lot-id 1".split(),
        "--site-id",
        "1",
        "--quantity-seeds",
        "1000",
    )
    run_ok(db, "safety", "ship", "1", "--shipped-date", "2026-05-01")
    run_ok(db, "safety", "store", "1", "--stored-date", "2026-05-10")
    run_ok(db, "safety", "verify", "1", "--verified-date", "2026-05-20")
    code, payload = run_json(db, capsys, "safety", "coverage")
    assert code == 0 and isinstance(payload, dict) and payload["coverage_percent"] == 100.0
    run_ok(db, "safety", "sites")
    run_ok(db, "safety", "list", "--status", "verified")
    run_ok(db, "safety", "show", "1")
    code, payload = run_json(db, capsys, "safety", "overdue")
    assert code == 0 and payload == []
    run_ok(db, "safety", "return", "1", "--new-lot-code", "LOT-RET", "--chamber-id", "1")
    run_ok(db, "safety", "site-agreement", "1", "expired")


def test_permit_invoice_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    run_ok(
        db,
        *"permit create --code RES-1 --type research".split(),
        "--issuing-authority",
        "Authority",
        "--country",
        "ET",
        "--issued-date",
        "2026-01-01",
        "--expiry-date",
        "2027-01-01",
    )
    run_ok(db, "permit", "list", "--status", "active")
    run_ok(db, "permit", "stats")
    code, payload = run_json(db, capsys, "permit", "expiring", "--within-days", "400")
    assert code == 1 and isinstance(payload, list) and payload[0]["code"] == "RES-1"
    run_ok(db, "permit", "status", "1", "suspended", "--reason", "audit")
    run_ok(db, "invoice", "list")
    code, payload = run_json(db, capsys, "invoice", "overdue")
    assert code == 0 and payload == []
    code, payload = run_json(db, capsys, "invoice", "receivables")
    assert code == 0 and isinstance(payload, dict) and payload["outstanding_cents"] == 0
    run_ok(db, "invoice", "aging")
    run_ok(db, "permit", "forecast", "--months", "6")
    code, payload = run_json(db, capsys, "report", "compliance")
    assert code == 1 and isinstance(payload, dict) and payload["compliant"] is False


def test_monitoring_cli_workflow(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed(db)
    code, payload = run_json(db, capsys, "monitoring", "stale")
    assert code == 1 and isinstance(payload, list) and payload[0]["chamber_code"] == "BASE-1"
    run_ok(
        db,
        *"monitoring record --chamber-id 1 --recorded-date 2022-05-01".split(),
        "--temperature-c",
        "-10",
        "--relative-humidity",
        "15",
        "--recorded-by",
        "technician",
    )
    code, payload = run_json(db, capsys, "monitoring", "alerts")
    assert code == 1 and isinstance(payload, list) and payload[0]["severity"] == "critical"
    run_ok(db, "monitoring", "readings", "1")
    run_ok(db, "monitoring", "health", "1")
    run_ok(db, "monitoring", "streaks", "1")
    run_ok(
        db,
        *"monitoring acknowledge 1 --acknowledged-date 2022-05-02".split(),
        "--acknowledged-by",
        "curator",
        "--action-taken",
        "compressor serviced",
    )
    code, payload = run_json(db, capsys, "monitoring", "alerts")
    assert code == 0 and payload == []
