"""Population CLI: round trip and refusals through the parser."""

import pytest

from conftest import run_json_line, run_line, run_ok_line


def test_population_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    code, payload = run_json_line(
        db,
        capsys,
        "population establish --code POP-1 --accession-id 1"
        " --site-name Simien --established-date 2016-04-01 --country ET",
    )
    assert code == 0
    assert payload["status"] == "active"  # type: ignore[index]
    run_ok_line(
        db,
        "population census 1 --census-date 2016-04-15"
        " --counted-plants 400 --flowering-plants 240",
    )
    run_ok_line(
        db,
        "population census 1 --census-date 2022-04-15"
        " --counted-plants 120 --flowering-plants 40",
    )
    run_ok_line(
        db,
        "population snapshot 1 --sample-date 2016-05-01 --locus EST-1"
        " --allele a --frequency 0.5 --sample-size 60",
    )
    code, payload = run_json_line(db, capsys, "population trend 1")
    assert code == 0
    assert payload["trend"] == "steep_decline"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population declining")
    assert code == 1
    assert payload[0]["population_code"] == "POP-1"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "population breeding 1")
    assert payload["shortfall"] == 10  # type: ignore[index]
    code, _payload = run_json_line(db, capsys, "population dashboard")
    assert code == 1
    code, payload = run_json_line(db, capsys, "population show 1")
    assert payload["census_count"] == 2  # type: ignore[index]


def test_population_cli_refusals(db: str) -> None:
    from conftest import seed_cli_accession

    seed_cli_accession(db)
    assert (
        run_line(
            db,
            "population establish --code POP-1 --accession-id 99"
            " --site-name Nowhere --established-date 2016-04-01",
        )
        == 1
    )
    assert run_line(db, "population show 99") == 1
    run_ok_line(
        db,
        "population establish --code POP-1 --accession-id 1"
        " --site-name Simien --established-date 2016-04-01",
    )
    assert (
        run_line(
            db,
            "population census 1 --census-date 2022-04-15"
            " --counted-plants 10 --flowering-plants 20",
        )
        == 2
    )
