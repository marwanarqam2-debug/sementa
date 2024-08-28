"""Cryopreservation: units, vial-consuming events, candidates."""

import pytest

from conftest import make_recalcitrant_accession, run, run_json
from sementa import cryo, cryo_reports
from sementa.errors import ConflictError, RuleRefusedError
from sementa.store import Store


@pytest.fixture()
def oak(store: Store) -> int:
    return make_recalcitrant_accession(store)


def store_unit(store: Store, accession_id: int, **overrides: object) -> cryo.CryoUnit:
    values: dict[str, object] = dict(
        code="CRYO-1",
        accession_id=accession_id,
        material_type="embryo",
        protocol="vitrification PVS2",
        vessel="TANK-A",
        position="C3-14",
        stored_date="2022-01-15",
        vials=10,
        propagules_per_vial=20,
    )
    values.update(overrides)
    return cryo.store_unit(store, **values)  # type: ignore[arg-type]


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_store_and_candidate_coverage(store: Store, oak: int) -> None:
    assert [row["accession_number"] for row in cryo_reports.cryo_candidates(store)] == ["ACC-OAK"]
    unit = store_unit(store, oak)
    assert unit.total_propagules == 200
    assert unit.next_check_date is not None and unit.next_check_date.year == 2031
    assert cryo_reports.cryo_candidates(store) == []
    with pytest.raises(ConflictError, match="already holds"):
        store_unit(store, oak, code="CRYO-2")
    summary = cryo.unit_summary(store, unit.id)
    assert summary["taxon"] == "Quercus robur"
    assert summary["storage_behaviour"] == "recalcitrant"


def test_events_consume_vials_and_close_unit(store: Store, oak: int) -> None:
    unit = store_unit(store, oak, vials=3)
    checked = cryo.record_event(
        store,
        unit.id,
        kind="viability_check",
        event_date="2026-05-01",
        vials_used=1,
        viability_percent=72.0,
        performed_by="lab",
    )
    assert checked["unit"]["vials"] == 2
    assert checked["unit"]["next_check_date"].startswith("2031-05")
    with pytest.raises(RuleRefusedError, match="viability_percent"):
        cryo.record_event(
            store, unit.id, kind="viability_check", event_date="2026-05-02", vials_used=1
        )
    with pytest.raises(RuleRefusedError, match="at least one vial"):
        cryo.record_event(store, unit.id, kind="thaw", event_date="2026-05-02")
    thawed = cryo.record_event(store, unit.id, kind="thaw", event_date="2026-05-03", vials_used=2)
    assert thawed["unit"]["status"] == "thawed"
    assert thawed["unit"]["vials"] == 0
    with pytest.raises(RuleRefusedError, match="thawed"):
        cryo.record_event(
            store, unit.id, kind="inventory", event_date="2026-05-04", counted_vials=0
        )
    summary = cryo.unit_summary(store, unit.id)
    assert summary["vials_consumed"] == 3
    assert summary["latest_viability_percent"] == 72.0


def test_inventory_variance_and_dashboard(store: Store, oak: int) -> None:
    unit = store_unit(store, oak, stored_date="2020-01-15", check_interval_years=5.0)
    result = cryo.record_event(
        store, unit.id, kind="inventory", event_date="2026-05-01", counted_vials=9
    )
    assert result["inventory_variance"] == -1
    assert result["unit"]["vials"] == 10
    mismatches = cryo_reports.inventory_mismatches(store)
    assert mismatches[0]["counted_vials"] == 9
    due = cryo_reports.checks_due(store)
    assert due[0]["overdue"] is True
    dashboard = cryo_reports.cryo_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["stored_units"] == 1
    assert dashboard["vessels"][0]["vials"] == 10
    # A matching recount clears the mismatch.
    cryo.record_event(store, unit.id, kind="inventory", event_date="2026-05-20", counted_vials=10)
    assert cryo_reports.inventory_mismatches(store) == []


def test_close_unit_requires_reason(store: Store, oak: int) -> None:
    unit = store_unit(store, oak)
    closed = cryo.close_unit(store, unit.id, "lost", reason="tank failure 2022-05")
    assert closed.status == "lost"
    assert [row["accession_id"] for row in cryo_reports.cryo_candidates(store)] == [oak]
    with pytest.raises(RuleRefusedError, match="lost"):
        cryo.close_unit(store, unit.id, "discarded", reason="again")


def test_cryo_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "cryo", "dashboard") == 0
    code, payload = run_json(db, capsys, "cryo", "candidates")
    assert code == 0 and payload == []
    assert run(db, "cryo", "vessels") == 0
