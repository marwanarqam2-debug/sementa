"""Climate reporting and CLI suites split from test_climate.

Ranking, coverage, dashboard, and CLI suites read the protocols
and scored runs the screening suite builds; helpers and fixtures
live in test_climate so every file screens identical material.
"""

import pytest

from conftest import TODAY, run_json_line, run_line, run_ok_line, seed_cli_accession
from sementa import climate, climate_reports, climate_scoring
from sementa.errors import ValidationError
from sementa.store import Store
from test_climate import (
    accession_id,
    plan,
    protocol_id,
    seed_screened_collection,
)

__all__ = ["accession_id", "protocol_id"]


def test_ranking_coverage_and_repeatability(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_screened_collection(store, seeded_ids)
    ranking = climate_reports.tolerance_ranking(store, "drought")
    assert [(row["rank"], row["accession_number"]) for row in ranking] == [
        (1, "ACC-0002"),
        (2, "ACC-0001"),
    ]
    assert ranking[0]["mean_tolerance_index"] == 125.0
    assert ranking[1]["scored_runs"] == 2
    assert ranking[1]["mean_tolerance_index"] == 100.0
    assert ranking[1]["best_tolerance_index"] == 115.0
    assert climate_reports.tolerance_ranking(store, "frost") == []
    with pytest.raises(ValidationError, match="stress_type"):
        climate_reports.tolerance_ranking(store, "hail")
    coverage = climate_reports.screening_coverage(store)
    by_stress = {  # type: ignore[union-attr]
        row["stress_type"]: row for row in coverage["by_stress"]
    }
    assert coverage["active_accessions"] == 2
    assert by_stress["drought"]["coverage_percent"] == 100.0
    assert by_stress["heat"]["screened_accessions"] == 0
    repeatability = climate_reports.repeatability(store, stress_type="drought")
    assert len(repeatability) == 1
    row = repeatability[0]
    assert row["accession_number"] == "ACC-0001"
    assert row["index_spread"] == 30.0
    assert row["repeatable"] is False
    history = climate_reports.accession_screening(store, seeded_ids["accession"])
    assert history["scored_runs"] == 2
    assert history["stresses_screened"] == ["drought"]
    assert history["best_tolerance_by_stress"] == {"drought": 115.0}


def test_gaps_overdue_incomplete_and_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    seeded = seed_screened_collection(store, seeded_ids)
    gaps = climate_reports.coverage_gaps(store)
    # The saline, arid origin argues for salinity and drought;
    # drought is screened, salinity is the named blind spot.
    assert [(row["accession_number"], row["stress_type"]) for row in gaps] == [
        ("ACC-0001", "salinity")
    ]
    assert climate_reports.coverage_gaps(store, stress_type="drought") == []
    stale_id = plan(store, seeded["protocol"], seeded["other"], "RUN-STALE")
    climate.start_run(store, stale_id, started_date="2026-04-01")
    climate_scoring.record_score(
        store,
        stale_id,
        replicate_no=1,
        trait="survival",
        score_value=60.0,
        scored_date="2026-04-20",
    )
    overdue = climate_reports.overdue_runs(store, today=TODAY)
    assert [(row["run_code"], row["days_overdue"]) for row in overdue] == [("RUN-STALE", 24)]
    incomplete = climate_reports.incomplete_runs(store)
    assert len(incomplete) == 1
    assert incomplete[0]["replicates_missing"] == 1
    assert incomplete[0]["scores_without_control"] == 1
    usage = climate_reports.protocol_usage(store)
    assert usage[0]["protocol_code"] == "DRT-40"
    assert usage[0]["scored"] == 3
    assert usage[0]["running"] == 1
    assert usage[0]["accessions_scored"] == 2
    dashboard = climate_reports.climate_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    assert dashboard["runs"] == 4
    attention = " ".join(dashboard["attention"])  # type: ignore[arg-type]
    assert "scoring window" in attention
    assert "never screened" in attention
    assert "no control value" in attention
    assert "unrepeatable" in attention


def test_empty_dashboard_is_healthy(store: Store) -> None:
    dashboard = climate_reports.climate_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is True
    assert dashboard["coverage"]["by_stress"][0]["coverage_percent"] is None  # type: ignore[index]
    assert climate_reports.coverage_gaps(store) == []
    assert climate_reports.repeatability(store) == []


def test_climate_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55"
        " --intensity-unit percent --replicates-expected 2 --duration-days 30",
    )
    assert code == 0
    assert payload["status"] == "active"  # type: ignore[index]
    run_ok_line(
        db,
        "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
        " --planned-date 2022-05-01 --operator bench-2",
    )
    assert (
        run_line(
            db,
            "climate score 1 --replicate-no 1 --trait survival"
            " --score-value 80 --control-value 70 --scored-date 2022-05-20",
        )
        == 1
    )
    assert run_line(db, "climate start 1 --started-date 2022-05-02") == 0
    for replicate, value in ((1, 80), (2, 90)):
        assert (
            run_line(
                db,
                f"climate score 1 --replicate-no {replicate} --trait survival"
                f" --score-value {value} --control-value 70 --scored-date 2022-05-20",
            )
            == 0
        )
    code, payload = run_json_line(db, capsys, "climate complete 1 --finished-date 2022-05-21")
    assert code == 0
    assert payload["tolerance_index"] == 115.0  # type: ignore[index]
    assert payload["tolerance_band"] == "tolerant"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate ranking drought")
    assert code == 0
    assert payload[0]["accession_number"] == "ACC-0001"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate show 1")
    assert payload["replicates_covered"] == [1, 2]  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "climate coverage")
    assert payload["by_stress"][0]["coverage_percent"] == 100.0  # type: ignore[index]
    assert run_line(db, "climate gaps") == 0
    assert run_line(db, "climate dashboard") == 0
    code, payload = run_json_line(db, capsys, "climate runs --status scored")
    assert [row["code"] for row in payload] == ["RUN-1"]  # type: ignore[union-attr]


def test_climate_cli_refusals(db: str) -> None:
    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "climate protocol-add --code DRT-X --name Drought --stress-type drought"
            " --intensity-value 10 --intensity-min 25 --intensity-max 55",
        )
        == 2
    )
    run_ok_line(
        db,
        "climate protocol-add --code DRT-40 --name Drought --stress-type drought"
        " --intensity-value 40 --intensity-min 25 --intensity-max 55",
    )
    assert (
        run_line(
            db,
            "climate plan --code RUN-1 --protocol-id 1 --accession-id 99"
            " --planned-date 2022-05-01",
        )
        == 1
    )
    assert run_line(db, "climate show 99") == 1
    assert (
        run_line(
            db,
            "climate plan --code RUN-1 --protocol-id 1 --accession-id 1"
            " --planned-date 2022-05-01 --applied-intensity 90",
        )
        == 2
    )
