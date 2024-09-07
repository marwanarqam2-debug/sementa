"""Climate exports, methods, guidance, and evidence quality."""

import pytest

from conftest import TODAY, run_json_line, run_ok_line, seed_cli_accession
from sementa.errors import ValidationError
from sementa.store import Store
from test_climate import accession_id, protocol_id, scored_run

__all__ = ["accession_id", "protocol_id"]


def test_climate_exports(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_export

    run_id = scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    runs_csv = climate_export.scored_runs_csv(store)
    header, row = runs_csv.strip().splitlines()
    assert header.startswith("accession_number,stress_type,protocol_code")
    assert "ACC-0001,drought,DRT-40,RUN-1" in row
    assert ",115.0,tolerant," in row
    assert climate_export.scored_runs_csv(store, stress_type="frost").count("\n") == 1
    summary_csv = climate_export.accession_summary_csv(store)
    summary_header, summary_row = summary_csv.strip().splitlines()
    assert "drought_index" in summary_header
    assert summary_row.startswith("ACC-0001,115.0,")
    certificate = climate_export.screening_certificate(store, run_id)
    assert certificate.startswith("CLIMATE SCREENING CERTIFICATE")
    assert "tolerance index 115 (tolerant)" in certificate
    assert "100 is parity with the paired control" in certificate


def test_climate_methods_and_guidance(store: Store) -> None:
    from sementa import climate_methods

    notes = climate_methods.method_notes(store)
    assert notes["bands"]["tolerant_at_or_above"] == 110.0  # type: ignore[index]
    assert "parity" in notes["tolerance_index"]["definition"]  # type: ignore[index]
    assert notes["stresses"][0] == "drought"  # type: ignore[index]
    guidance = climate_methods.stress_guidance(store, "salinity")
    assert "electrical conductivity" in str(guidance["impose"])
    assert "salt accumulation" in str(guidance["pitfall"])
    with pytest.raises(ValidationError, match="stress_type"):
        climate_methods.stress_guidance(store, "hail")


def test_evidence_quality_grades(store: Store, protocol_id: int, accession_id: int) -> None:
    from sementa import climate_quality

    missing = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert missing["grade"] == "no_evidence"
    scored_run(store, protocol_id, accession_id, "RUN-1", [(90.0, 70.0), (80.0, 70.0)])
    single = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert single["scored_runs"] == 1
    assert single["grade"] in {"thin", "adequate"}
    assert any("repeatability untested" in reason for reason in single["reasons"])  # type: ignore[union-attr]
    scored_run(store, protocol_id, accession_id, "RUN-2", [(88.0, 70.0), (82.0, 70.0)])
    scored_run(store, protocol_id, accession_id, "RUN-3", [(86.0, 70.0), (84.0, 70.0)])
    strong = climate_quality.evidence_quality(store, accession_id, "drought", today=TODAY)
    assert strong["grade"] == "strong"
    assert float(str(strong["score"])) >= 80.0
    assert climate_quality.weak_evidence_claims(store, today=TODAY) == []


def test_climate_analysis_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55"
        " --replicates-expected 2 --duration-days 30",
    )
    run_ok_line(
        db,
        "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
        " --planned-date 2022-05-01 --operator bench-2",
    )
    run_ok_line(db, "climate start 1 --started-date 2022-05-02")
    run_ok_line(
        db,
        "climate score 1 --replicate-no 1 --trait survival"
        " --score-value 90 --control-value 70 --scored-date 2022-05-20",
    )
    run_ok_line(
        db,
        "climate score 1 --replicate-no 2 --trait survival"
        " --score-value 80 --control-value 70 --scored-date 2022-05-20",
    )
    run_ok_line(db, "climate complete 1 --finished-date 2022-05-21")
    code, payload = run_json_line(db, capsys, "climate profile 1")
    assert payload["classification"] == "moderate"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate dose-response 1 drought")
    assert payload["fitted"] is False  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate target-match drought 40")
    assert payload[0]["predicted_tolerance_index"] == 115.0  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate evidence 1 drought")
    assert payload["scored_runs"] == 1  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate methods")
    assert payload["bands"]["tolerant_at_or_above"] == 110.0  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate guidance heat")
    assert "humidity" in str(payload["pitfall"])  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate season")
    assert payload["total_scored"] == 1  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate certificate 1")
    assert "CLIMATE SCREENING CERTIFICATE" in str(payload)
    _code, payload = run_json_line(db, capsys, "climate analogues 1")
    assert payload["profiled"] is False  # type: ignore[index]
    _code, payload = run_json_line(db, capsys, "climate inferred 1 drought")
    assert payload["basis"] == "direct_evidence"  # type: ignore[index]
