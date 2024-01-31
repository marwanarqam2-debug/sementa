"""In-vitro culture: lines, subculture loss, acclimatisation, coverage.

The sequence rules matter most: subculture only for growing
lines, contamination counted where seen, establishment only on
counted survival in soil.
"""

import pytest

from conftest import (
    make_accession,
    make_taxon,
    run_json_line,
    run_ok_line,
    seed_cli_accession,
)
from sementa import invitro, invitro_reports
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store


def add_accession(
    store: Store, number: str, *, behaviour: str = "recalcitrant", species: str = "aestivum"
) -> int:
    taxon_id = make_taxon(store, species=species, storage_behaviour=behaviour)
    return make_accession(store, taxon_id, None, number=number, acquisition_source="exchange")


def make_line(store: Store, accession_id: int, code: str = "IV-1", **overrides: object) -> int:
    fields: dict[str, object] = dict(
        code=code,
        accession_id=accession_id,
        initiated_date="2026-04-01",
        vessel_count=4,
        operator="tech",
    )
    return invitro.initiate_line(store, **{**fields, **overrides}).id  # type: ignore[arg-type]


def growing_line(store: Store, accession_id: int, code: str = "IV-1") -> int:
    line_id = make_line(store, accession_id, code)
    invitro.begin_multiplication(store, line_id)
    return line_id


def test_line_lifecycle_to_established(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    event = invitro.record_subculture(
        store, line_id, event_date="2026-04-29", vessels_after=12, contaminated_vessels=1
    )
    assert event.multiplication_rate == 4.0
    assert invitro.get_line(store, line_id).vessel_count == 12
    invitro.begin_rooting(store, line_id)
    batch = invitro.start_acclimatisation(
        store,
        line_id,
        code="ACC-B1",
        started_date="2026-05-20",
        plantlets_moved=10,
        location="glasshouse-2",
    )
    assert invitro.get_line(store, line_id).status == "acclimatising"
    done = invitro.complete_acclimatisation(
        store, batch.id, plantlets_survived=8, completed_date="2026-06-01"
    )
    assert done.survival_percent == 80.0
    line = invitro.get_line(store, line_id)
    assert line.status == "established" and line.established_date is not None
    summary = invitro.line_summary(store, line_id)
    assert summary["plantlets_established"] == 8
    assert summary["mean_multiplication_rate"] == 4.0


def test_subculture_refusals_and_total_contamination(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    with pytest.raises(ValidationError, match="exceeds vessels"):
        invitro.record_subculture(
            store, line_id, event_date="2026-04-29", vessels_after=4, contaminated_vessels=5
        )
    with pytest.raises(ValidationError, match="discard the line"):
        invitro.record_subculture(
            store, line_id, event_date="2026-04-29", vessels_after=0, contaminated_vessels=2
        )
    invitro.record_subculture(
        store, line_id, event_date="2026-04-29", vessels_after=0, contaminated_vessels=4
    )
    line = invitro.get_line(store, line_id)
    assert line.status == "contaminated" and line.vessel_count == 0
    with pytest.raises(RuleRefusedError, match="growing line"):
        invitro.record_subculture(store, line_id, event_date="2026-05-01", vessels_after=4)


def test_loss_and_return_paths(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    invitro.begin_rooting(store, line_id)
    back = invitro.return_to_multiplication(store, line_id, reason="no roots formed")
    assert back.status == "multiplying"
    lost = invitro.lose_line(store, line_id, reason="bacterial outbreak", contaminated=True)
    assert lost.status == "contaminated" and lost.loss_reason
    discarded = invitro.lose_line(store, line_id, reason="vessels autoclaved")
    assert discarded.status == "discarded"


def test_acclimatisation_refusals(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    with pytest.raises(RuleRefusedError, match="rooted"):
        invitro.start_acclimatisation(
            store, line_id, code="B-1", started_date="2026-05-01", plantlets_moved=5
        )
    invitro.begin_rooting(store, line_id)
    batch = invitro.start_acclimatisation(
        store, line_id, code="B-1", started_date="2026-05-01", plantlets_moved=5
    )
    with pytest.raises(RuleRefusedError, match="fail it"):
        invitro.complete_acclimatisation(store, batch.id, plantlets_survived=0)
    failed = invitro.fail_acclimatisation(store, batch.id, reason="damping off")
    assert failed.status == "failed" and failed.plantlets_survived == 0
    assert invitro.get_line(store, line_id).status == "acclimatising"


def test_overdue_and_ageing_reports(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = make_line(store, accession_id, initiated_date="2026-01-01")
    invitro.begin_multiplication(store, line_id)
    overdue = invitro_reports.overdue_lines(store)
    assert overdue[0]["line_code"] == "IV-1"
    assert overdue[0]["urgency"] == "critical"
    assert int(str(overdue[0]["days_overdue"])) > 100
    ageing = invitro_reports.ageing_lines(store, minimum_days=90)
    assert ageing[0]["line_code"] == "IV-1"
    dashboard = invitro_reports.invitro_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["vessels_held"] == 4


def test_contamination_and_forecast_reports(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    invitro.record_subculture(
        store, line_id, event_date="2026-04-29", vessels_after=9, contaminated_vessels=1
    )
    by_medium = invitro_reports.contamination_by_medium(store)
    assert by_medium[0]["medium"] == "ms"
    assert by_medium[0]["contamination_percent"] == 25.0
    by_explant = invitro_reports.contamination_by_explant(store)
    assert by_explant[0]["explant"] == "shoot_tip"
    forecast = invitro_reports.multiplication_forecast(store, rounds=2)
    assert forecast[0]["mean_rate"] == 3.0
    assert forecast[0]["projected_vessels"] == 81


def test_living_coverage_and_uncovered(store: Store) -> None:
    covered_id = add_accession(store, "ACC-0001")
    add_accession(store, "ACC-0002", species="durum")
    add_accession(store, "ACC-0003", behaviour="orthodox", species="spelta")
    growing_line(store, covered_id)
    coverage = invitro_reports.living_coverage(store)
    assert coverage["recalcitrant_accessions"] == 2
    assert coverage["with_living_line"] == 1
    assert coverage["coverage_percent"] == 50.0
    uncovered = invitro_reports.uncovered_accessions(store)
    assert [row["accession_number"] for row in uncovered] == ["ACC-0002"]


def test_survival_by_location(store: Store) -> None:
    accession_id = add_accession(store, "ACC-0001")
    line_id = growing_line(store, accession_id)
    invitro.begin_rooting(store, line_id)
    batch = invitro.start_acclimatisation(
        store,
        line_id,
        code="B-1",
        started_date="2026-05-01",
        plantlets_moved=10,
        location="glasshouse-2",
    )
    invitro.complete_acclimatisation(
        store, batch.id, plantlets_survived=7, completed_date="2026-05-25"
    )
    rows = invitro_reports.survival_by_location(store)
    assert rows[0]["location"] == "glasshouse-2"
    assert rows[0]["survival_percent"] == 70.0


def test_invitro_cli_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    seed_cli_accession(db)
    run_ok_line(
        db,
        "invitro initiate --code IV-1 --accession-id 1"
        " --initiated-date 2022-04-01 --vessel-count 4 --operator tech",
    )
    run_ok_line(db, "invitro multiply 1")
    run_ok_line(db, "invitro subculture 1 --event-date 2022-04-29 --vessels-after 12")
    run_ok_line(db, "invitro root 1")
    run_ok_line(
        db,
        "invitro acclimatise 1 --code B-1 --started-date 2022-05-20"
        " --plantlets-moved 10 --location glasshouse-2",
    )
    run_ok_line(
        db,
        "invitro complete-batch 1 --plantlets-survived 9" " --completed-date 2022-06-01",
    )
    code, payload = run_json_line(db, capsys, "invitro show 1")
    assert code == 0
    assert isinstance(payload, dict) and payload["status"] == "established"
    run_ok_line(db, "invitro dashboard")
    run_ok_line(db, "invitro overdue")
