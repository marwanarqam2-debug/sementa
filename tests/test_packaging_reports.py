"""Packaging reports: coverage, census, queues, and drift."""

from conftest import make_lot
from sementa import packaging, packaging_reports
from sementa.lots import adjust_lot_quantity
from sementa.store import Store
from test_packaging import TODAY, make_packet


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


def test_reseal_history_counts_openings(store: Store, seeded_ids: dict[str, int]) -> None:
    packet_id = make_packet(store, seeded_ids)
    packaging.open_packet(store, packet_id, opened_date="2026-05-20")
    payload = packaging_reports.reseal_history(store)
    assert payload["packets"] == 1
    assert payload["ever_opened"] == 1
    assert payload["still_open"] == 1
    assert payload["mean_days_still_open"] == 12.0
    assert payload["oldest_open_code"] is not None
