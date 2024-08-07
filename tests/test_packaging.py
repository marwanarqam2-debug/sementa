"""Packaging: packet lifecycle, moisture gate, inspections, reports, CLI."""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_lot, run_json_line
from sementa import packaging, packaging_reports
from sementa.chambers import set_chamber_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import adjust_lot_quantity, discard_lot
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_packet(store: Store, seeded: dict[str, int], **kw: object) -> int:
    fields: dict[str, object] = dict(
        code="PKT-1",
        lot_id=seeded["lot"],
        quantity_seeds=1000,
        chamber_id=seeded["chamber"],
        sealed_date="2026-05-01",
        moisture_percent=5.5,
        position_label="A-01",
    )
    return packaging.create_packet(store, **{**fields, **kw}).id  # type: ignore[arg-type]


def test_create_packet_and_derived(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packet = packaging.get_packet_by_code(store, "PKT-1")
    assert packet.id == packet_id and packet.status == "sealed"
    assert packet.live and packet.seal_expected
    assert packet.moisture_state == "within_ceiling"
    assert packet.as_dict()["live"] is True
    assert packaging.packaged_quantity(store, seeded_ids["lot"]) == 1000
    assert packaging.unpackaged_quantity(store, seeded_ids["lot"]) == 4000
    with pytest.raises(ConflictError, match="already exists"):
        make_packet(store, seeded_ids)


def test_create_refusals(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="quantity_seeds"):
        make_packet(store, seeded_ids, quantity_seeds=0)
    with pytest.raises(ValidationError, match="container_type"):
        make_packet(store, seeded_ids, container_type="bucket")
    with pytest.raises(ValidationError, match="seal_method"):
        make_packet(store, seeded_ids, seal_method="glue")
    with pytest.raises(ValidationError, match="moisture_percent"):
        make_packet(store, seeded_ids, moisture_percent=31.0)
    with pytest.raises(ValidationError, match="future"):
        make_packet(store, seeded_ids, sealed_date="2026-06-02")
    with pytest.raises(RuleRefusedError, match="over-package"):
        make_packet(store, seeded_ids, quantity_seeds=5001)
    make_packet(store, seeded_ids, quantity_seeds=4500)
    with pytest.raises(RuleRefusedError, match="over-package"):
        make_packet(store, seeded_ids, code="PKT-2", quantity_seeds=501)
    make_packet(store, seeded_ids, code="PKT-2", quantity_seeds=500)
    assert packaging.unpackaged_quantity(store, seeded_ids["lot"]) == 0


def test_moisture_ceiling_and_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(RuleRefusedError, match="sealing ceiling"):
        make_packet(store, seeded_ids, moisture_percent=9.2)
    packet_id = make_packet(
        store, seeded_ids, moisture_percent=9.2, waiver_reason="rescue packet, field sealed"
    )
    packet = packaging.get_packet(store, packet_id)
    assert packet.moisture_state == "over_ceiling"
    audit = store.query_dicts(
        "SELECT detail FROM audit_log WHERE action = 'packaging.moisture_waiver'", ()
    )
    assert len(audit) == 1 and "rescue packet" in str(audit[0]["detail"])
    unmeasured = make_packet(store, seeded_ids, code="PKT-2", moisture_percent=None)
    assert packaging.get_packet(store, unmeasured).moisture_state == "unmeasured"


def test_lot_and_chamber_gates(store: Store, seeded_ids: dict[str, int]) -> None:
    set_chamber_status(store, seeded_ids["chamber"], "maintenance")
    with pytest.raises(RuleRefusedError, match="operational"):
        make_packet(store, seeded_ids)
    make_packet(store, seeded_ids, chamber_id=None)  # unassigned is allowed
    discard_lot(store, seeded_ids["lot"], reason="mould throughout")
    with pytest.raises(RuleRefusedError, match="discarded"):
        make_packet(store, seeded_ids, code="PKT-2", chamber_id=None)


def test_open_reseal_keeps_history(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    with pytest.raises(ValidationError, match="predates"):
        packaging.open_packet(store, packet_id, opened_date="2026-04-01")
    opened = packaging.open_packet(
        store, packet_id, opened_date="2026-05-20", purpose="viability sample"
    )
    assert opened.status == "opened" and opened.opened_date == datetime.date(2026, 5, 20)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        packaging.open_packet(store, packet_id)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        packaging.quarantine_packet(store, packet_id)
    resealed = packaging.reseal_packet(store, packet_id, resealed_date="2026-05-21")
    assert resealed.status == "resealed"
    assert resealed.sealed_date == datetime.date(2026, 5, 21)
    assert resealed.opened_date == datetime.date(2026, 5, 20)  # history kept
    assert resealed.moisture_percent is None  # stale reading cleared
    again = packaging.open_packet(store, packet_id, opened_date="2026-05-25")
    assert again.opened_date == datetime.date(2026, 5, 25)


def test_reseal_moisture_gate_and_method(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.open_packet(store, packet_id, opened_date="2026-05-20")
    with pytest.raises(RuleRefusedError, match="sealing ceiling"):
        packaging.reseal_packet(store, packet_id, moisture_percent=11.0)
    resealed = packaging.reseal_packet(store, packet_id, seal_method="crimp", moisture_percent=6.0)
    assert resealed.seal_method == "crimp" and resealed.moisture_percent == 6.0
    with pytest.raises(RuleRefusedError, match="cannot move"):
        packaging.reseal_packet(store, packet_id)  # already resealed


def test_quarantine_and_discard(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids, quantity_seeds=5000)
    held = packaging.quarantine_packet(store, packet_id, reason="seam looks pinched")
    assert held.status == "quarantined" and held.live
    assert packaging.unpackaged_quantity(store, seeded_ids["lot"]) == 0
    with pytest.raises(ValidationError, match="reason"):
        packaging.discard_packet(store, packet_id, reason="  ")
    gone = packaging.discard_packet(store, packet_id, reason="mould confirmed")
    assert gone.status == "discarded" and gone.closed_reason == "mould confirmed"
    assert not gone.live
    assert packaging.unpackaged_quantity(store, seeded_ids["lot"]) == 5000
    with pytest.raises(RuleRefusedError, match="cannot move"):
        packaging.discard_packet(store, packet_id, reason="again")


def test_inspection_happy_path(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    inspection = packaging.record_inspection(
        store, packet_id, inspector="ada", inspected_date="2026-05-15", weight_grams=412.5
    )
    assert inspection.seal_condition == "intact" and inspection.label_ok
    assert not inspection.seal_bad
    assert packaging.get_packet(store, packet_id).status == "sealed"
    history = packaging.list_packet_inspections(store, packet_id)
    assert [row.id for row in history] == [inspection.id]
    assert packaging.get_inspection(store, inspection.id).weight_grams == 412.5


def test_inspection_refusals(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    with pytest.raises(ValidationError, match="predates"):
        packaging.record_inspection(store, packet_id, inspector="ada", inspected_date="2026-04-01")
    with pytest.raises(ValidationError, match="future"):
        packaging.record_inspection(store, packet_id, inspector="ada", inspected_date="2026-07-01")
    with pytest.raises(ValidationError, match="seal_condition"):
        packaging.record_inspection(store, packet_id, inspector="ada", seal_condition="iffy")
    with pytest.raises(ValidationError, match="weight_grams"):
        packaging.record_inspection(store, packet_id, inspector="ada", weight_grams=0)
    packaging.discard_packet(store, packet_id, reason="empty")
    with pytest.raises(RuleRefusedError, match="discarded"):
        packaging.record_inspection(store, packet_id, inspector="ada")


def test_bad_seal_auto_quarantines(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.record_inspection(store, packet_id, inspector="ada", seal_condition="compromised")
    assert packaging.get_packet(store, packet_id).status == "quarantined"
    # A second bad look while quarantined records without moving.
    packaging.record_inspection(store, packet_id, inspector="ada", seal_condition="failed")
    assert packaging.get_packet(store, packet_id).status == "quarantined"
    resealed = packaging.reseal_packet(store, packet_id, moisture_percent=5.0)
    assert resealed.status == "resealed"


def test_inspection_actions(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.record_inspection(
        store, packet_id, inspector="ada", action="relabel", label_legible=False
    )
    assert packaging.get_packet(store, packet_id).status == "sealed"  # intent only
    packaging.record_inspection(store, packet_id, inspector="ada", action="quarantine")
    assert packaging.get_packet(store, packet_id).status == "quarantined"
    with pytest.raises(ValidationError, match="reason"):
        packaging.record_inspection(store, packet_id, inspector="ada", action="discard")
    packaging.record_inspection(
        store, packet_id, inspector="ada", action="discard", reason="insect frass"
    )
    packet = packaging.get_packet(store, packet_id)
    assert packet.status == "discarded" and packet.closed_reason == "insect frass"


def test_opened_packet_bad_seal_stays_open(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.open_packet(store, packet_id, opened_date="2026-05-20")
    packaging.record_inspection(store, packet_id, inspector="ada", seal_condition="failed")
    assert packaging.get_packet(store, packet_id).status == "opened"
    with pytest.raises(RuleRefusedError, match="cannot move"):
        packaging.record_inspection(store, packet_id, inspector="ada", action="quarantine")


def test_listing_filters(store: Store, seeded_ids: dict[str, int]) -> None:
    make_packet(store, seeded_ids)
    make_packet(store, seeded_ids, code="PKT-2", container_type="vial", seal_method="crimp")
    assert [p.code for p in packaging.list_packets(store, status="sealed")] == [
        "PKT-1",
        "PKT-2",
    ]
    assert [p.code for p in packaging.list_packets(store, container_type="vial")] == ["PKT-2"]
    with pytest.raises(ValidationError, match="status"):
        packaging.list_packets(store, status="lost")


def test_coverage_reports(store: Store, seeded_ids: dict[str, int]) -> None:
    make_packet(store, seeded_ids, quantity_seeds=2000)
    other_lot = make_lot(
        store,
        seeded_ids["accession"],
        seeded_ids["chamber"],
        code="LOT-2",
        quantity_seeds=800,
    )
    lot_view = packaging_reports.lot_coverage(store, seeded_ids["lot"])
    assert lot_view["packaged_seeds"] == 2000 and lot_view["unpackaged_seeds"] == 3000
    assert lot_view["coverage_percent"] == 40.0 and lot_view["over_packaged"] is False
    rows = packaging_reports.coverage_report(store)
    assert [row["lot_code"] for row in rows] == ["LOT-2", "LOT-1"]  # least covered first
    assert rows[0]["coverage_percent"] == 0.0
    adjust_lot_quantity(store, seeded_ids["lot"], delta=-3500, reason="shipment recount")
    rows = packaging_reports.coverage_report(store)
    assert rows[0]["lot_code"] == "LOT-1" and rows[0]["over_packaged"] is True
    assert rows[0]["unpackaged_seeds"] == -500
    assert other_lot  # silence unused


def test_census_and_mix(store: Store, seeded_ids: dict[str, int]) -> None:
    make_packet(store, seeded_ids)
    make_packet(
        store,
        seeded_ids,
        code="PKT-2",
        chamber_id=None,
        container_type="paper_envelope",
        seal_method="adhesive",
    )
    held = make_packet(store, seeded_ids, code="PKT-3", container_type="vial", seal_method="crimp")
    packaging.quarantine_packet(store, held, reason="suspect")
    census = {row["chamber_code"]: row for row in packaging_reports.chamber_census(store)}
    assert census["BASE-1"]["packets"] == 2 and census["BASE-1"]["quarantined"] == 1
    assert census["unassigned"]["packets"] == 1
    mix = packaging_reports.container_mix(store)
    assert mix["packets"] == 3
    by_container = mix["by_container"]
    assert isinstance(by_container, list)
    containers = {row["container_type"]: row for row in by_container}
    assert containers["foil_packet"]["share_percent"] == 33.3
    by_method = mix["by_seal_method"]
    assert isinstance(by_method, list)
    methods = {row["seal_method"]: row for row in by_method}
    assert methods["crimp"]["trouble_percent"] == 100.0


def test_seal_age_and_inspection_due(store: Store, seeded_ids: dict[str, int]) -> None:
    old = make_packet(store, seeded_ids, sealed_date="2020-01-01")
    make_packet(store, seeded_ids, code="PKT-2", sealed_date="2026-05-01")
    bands = packaging_reports.seal_age_bands(store, today=TODAY)
    counts = bands["packets_by_band"]
    assert counts["5_to_10_years"] == 1 and counts["under_1_year"] == 1  # type: ignore[index]
    due = packaging_reports.inspection_due(store, today=TODAY)
    assert [row["code"] for row in due] == ["PKT-1"] and due[0]["never_inspected"] is True
    packaging.record_inspection(store, old, inspector="ada", inspected_date="2026-05-30")
    assert packaging_reports.inspection_due(store, today=TODAY) == []


def test_compromised_queue_and_moisture_risk(store: Store, seeded_ids: dict[str, int]) -> None:
    wet = make_packet(store, seeded_ids, moisture_percent=9.0, waiver_reason="rescue")
    make_packet(store, seeded_ids, code="PKT-2", moisture_percent=None)
    make_packet(store, seeded_ids, code="PKT-3")
    packaging.record_inspection(
        store,
        wet,
        inspector="ada",
        seal_condition="failed",
        inspected_date="2026-05-15",
    )
    queue = packaging_reports.compromised_queue(store)
    assert [(row["code"], row["queue_reason"]) for row in queue] == [("PKT-1", "quarantined")]
    packaging.reseal_packet(store, wet, moisture_percent=5.0)
    assert packaging_reports.compromised_queue(store) == []  # reseal answered it
    risk = packaging_reports.moisture_risk(store)
    assert [(row["code"], row["risk"]) for row in risk] == [("PKT-2", "unmeasured")]
    # PKT-1 left the sealed set when quarantined, so it left this list too.


def test_weight_drift(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    for day, weight in (("2026-05-02", 400.0), ("2026-05-10", 404.0), ("2026-05-20", 412.0)):
        packaging.record_inspection(
            store, packet_id, inspector="ada", inspected_date=day, weight_grams=weight
        )
    drift = packaging_reports.weight_drift(store)
    assert len(drift) == 1 and drift[0]["drift_percent"] == 3.0
    assert drift[0]["direction"] == "gained" and drift[0]["weighings"] == 3
    steady = make_packet(store, seeded_ids, code="PKT-2")
    packaging.record_inspection(store, steady, inspector="ada", weight_grams=100.0)
    packaging.record_inspection(
        store, steady, inspector="ada", inspected_date="2026-05-20", weight_grams=101.0
    )
    assert [row["code"] for row in packaging_reports.weight_drift(store)] == ["PKT-1"]


def test_inspection_outcomes(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.record_inspection(store, packet_id, inspector="ada", label_legible=False)
    packaging.record_inspection(store, packet_id, inspector="bo", seal_condition="compromised")
    outcomes = packaging_reports.inspection_outcomes(store)
    assert outcomes["inspections"] == 2 and outcomes["inspectors"] == 2
    assert outcomes["labels_illegible"] == 1
    assert outcomes["bad_seal_percent"] == 50.0
    assert outcomes["by_seal_condition"] == {"compromised": 1, "intact": 1}


def test_dashboard(store: Store, seeded_ids: dict[str, int]) -> None:
    assert packaging_reports.packaging_dashboard(store, today=TODAY)["healthy"] is True
    packet_id = make_packet(store, seeded_ids, sealed_date="2024-01-01")
    dashboard = packaging_reports.packaging_dashboard(store, today=TODAY)
    assert dashboard["healthy"] is False
    attention = dashboard["attention"]
    assert isinstance(attention, list)
    assert any("inspection interval" in line for line in attention)
    assert dashboard["live_packets"] == 1 and dashboard["lots_covered"] == 1
    packaging.record_inspection(store, packet_id, inspector="ada")
    assert packaging_reports.packaging_dashboard(store, today=TODAY)["healthy"] is True


def _seed_cli_db(db: str) -> None:
    with Store(db, actor="curator") as store:
        from conftest import make_donor, make_taxon

        taxon = make_taxon(store)
        donor = make_donor(store)
        accession = make_accession(store, taxon, donor)
        chamber = make_chamber(store)
        make_lot(store, accession, chamber)


def test_cli_packaging_round_trip(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    _seed_cli_db(db)
    code, payload = run_json_line(
        db,
        capsys,
        "packaging create --code PKT-1 --lot-id 1 --quantity-seeds 1000"
        " --chamber-id 1 --sealed-date 2022-05-01 --moisture-percent 5.5"
        " --position-label A-01",
    )
    assert code == 0 and payload["status"] == "sealed"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "packaging list --status sealed")
    assert code == 0 and len(payload) == 1  # type: ignore[arg-type]
    code, _ = run_json_line(
        db, capsys, "packaging inspect 1 --inspector ada --seal-condition compromised"
    )
    assert code == 0
    code, payload = run_json_line(db, capsys, "packaging compromised")
    assert code == 1 and payload[0]["queue_reason"] == "quarantined"  # type: ignore[index]
    code, payload = run_json_line(db, capsys, "packaging dashboard")
    assert code == 1 and payload["healthy"] is False  # type: ignore[index]
    code, _ = run_json_line(db, capsys, "packaging reseal 1 --moisture-percent 5.0")
    assert code == 0
    code, payload = run_json_line(db, capsys, "packaging due")
    assert code == 0 and payload == []
    code, payload = run_json_line(db, capsys, "packaging checklist sealing")
    assert code == 0 and payload["step_count"] == 9  # type: ignore[index]
    code, payload = run_json_line(
        db, capsys, "packaging create --code PKT-2 --lot-id 1 --quantity-seeds 9999"
    )
    assert code == 1  # over-package refusal


def test_reseal_history_counts_openings(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.open_packet(store, packet_id, opened_date="2026-05-20")
    payload = packaging_reports.reseal_history(store)
    assert payload["packets"] == 1
    assert payload["ever_opened"] == 1
    assert payload["still_open"] == 1
    assert payload["mean_days_still_open"] == 12.0
    assert payload["oldest_open_code"] is not None
