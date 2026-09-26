"""Drying economics: evidenced floors, caller tariffs, honest None.

The seeded room, frozen at 2022-06-01, holds six sessions.  A
released silica batch shed 6.6 points in 12 days; an equilibrated
drying-room batch shed 8.3 in 22 and has waited a proved 10; an
oven batch reached target, climbed 1.3 points back over it, and
still sits 0.4 over; a freeze-dry batch failed after a 14-day
evidenced floor; a shade session was cancelled unmeasured; and a
young silica batch on a lot with no thousand-seed weight shed
3.0 points nobody can turn into kilograms.  The shared lot
carries 5000 seeds at 40 g per thousand, an estimated 0.2 kg, so
each shed point is 0.002 kg of water.  Every cent below is
priced by hand from those quantities.
"""

import datetime

import pytest

from conftest import make_lot, maker
from sementa import drying, drying_economics
from sementa.errors import ValidationError
from sementa.store import Store

make_session = maker(
    drying.start_batch,
    "lot_id",
    notes="intake tray",
    initial_moisture_percent=14.5,
    started_date="2026-05-20",
    operator="M. Haddad",
    method="silica_gel",
    target_moisture_percent=8.0,
    code="DRY-A",
)

make_reading = maker(
    drying.record_reading,
    "batch_id",
    reader="M. Haddad",
    relative_humidity_percent=14.0,
    temperature_c=16.0,
    reading_date="2026-05-27",
    moisture_percent=8.1,
    code="MR-A1",
)


def seed_room(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    """The six-session room described above, codes mapped to ids."""
    weighed_lot = make_lot(
        store,
        seeded_ids["accession"],
        seeded_ids["chamber"],
        thousand_seed_weight_g=40.0,
        code="LOT-WEIGHED",
    )
    released = make_session(store, weighed_lot)
    make_reading(store, released)
    make_reading(store, released, code="MR-A2", moisture_percent=7.9, reading_date="2026-05-30")
    drying.mark_equilibrated(store, released)
    drying.release_batch(store, released, released_date="2026-06-01")
    waiting = make_session(
        store,
        weighed_lot,
        code="DRY-B",
        method="drying_room",
        initial_moisture_percent=16.0,
        started_date="2026-05-10",
    )
    make_reading(store, waiting, code="MR-B1", moisture_percent=7.8, reading_date="2026-05-20")
    make_reading(store, waiting, code="MR-B2", moisture_percent=7.7, reading_date="2026-05-22")
    drying.mark_equilibrated(store, waiting)
    climbed = make_session(
        store,
        weighed_lot,
        code="DRY-C",
        method="oven",
        initial_moisture_percent=15.0,
        started_date="2026-05-15",
    )
    make_reading(store, climbed, code="MR-C1", moisture_percent=7.9, reading_date="2026-05-25")
    make_reading(store, climbed, code="MR-C2", moisture_percent=9.2, reading_date="2026-05-28")
    make_reading(store, climbed, code="MR-C3", moisture_percent=8.4, reading_date="2026-05-31")
    spoiled = make_session(
        store,
        weighed_lot,
        code="DRY-D",
        method="freeze_dry",
        target_moisture_percent=7.0,
        initial_moisture_percent=18.0,
        started_date="2026-05-01",
    )
    make_reading(store, spoiled, code="MR-D1", moisture_percent=12.0, reading_date="2026-05-08")
    make_reading(store, spoiled, code="MR-D2", moisture_percent=11.0, reading_date="2026-05-15")
    drying.fail_batch(store, spoiled, reason="mould through the tray")
    called_off = make_session(
        store,
        weighed_lot,
        code="DRY-E",
        method="ambient_shade",
        initial_moisture_percent=12.0,
        started_date="2026-05-28",
    )
    drying.cancel_batch(store, called_off, reason="shade bench needed for intake")
    young = make_session(
        store,
        seeded_ids["lot"],
        code="DRY-F",
        initial_moisture_percent=13.0,
        started_date="2026-05-30",
    )
    make_reading(store, young, code="MR-F1", moisture_percent=10.0, reading_date="2026-05-31")
    return {
        "released": released,
        "waiting": waiting,
        "climbed": climbed,
        "spoiled": spoiled,
        "called_off": called_off,
        "young": young,
    }


def by_key(rows: list[dict[str, object]], key: str) -> dict[str, dict[str, object]]:
    """Index report rows by a label column for direct assertion."""
    return {str(row[key]): row for row in rows}


def test_room_occupancy_priced_by_method(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.room_occupancy_cost(
        store,
        occupancy_cents_per_session_day=100,
        occupancy_reading_cents_each=50,
    )
    assert [row["method"] for row in rows] == [
        "drying_room",
        "oven",
        "silica_gel",
        "freeze_dry",
        "ambient_shade",
    ]
    methods = by_key(rows, "method")
    silica = methods["silica_gel"]
    assert silica["sessions"] == 2 and silica["evidenced_session_days"] == 14
    assert silica["occupancy_cents"] == 1400 and silica["reading_cents"] == 150
    assert silica["room_total_cents"] == 1550
    assert silica["share_of_evidenced_days_percent"] == 20.9
    assert silica["longest_session_code"] == "DRY-A"
    freeze = methods["freeze_dry"]
    assert freeze["floor_only_session_days"] == 14
    assert freeze["end_date_unrecorded_sessions"] == 1
    assert methods["ambient_shade"]["room_total_cents"] == 0
    assert methods["drying_room"]["stale_excess_days"] == 1


def test_absent_tariff_is_unpriced_not_zero(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    unpriced = by_key(drying_economics.room_occupancy_cost(store), "method")
    assert unpriced["silica_gel"]["occupancy_cents"] is None
    assert unpriced["silica_gel"]["unpriced_occupancy_session_days"] == 14
    assert unpriced["silica_gel"]["unpriced_reading_readings"] == 3
    assert unpriced["silica_gel"]["room_total_cents"] is None
    stated_zero = by_key(
        drying_economics.room_occupancy_cost(store, occupancy_cents_per_session_day=0),
        "method",
    )
    assert stated_zero["silica_gel"]["occupancy_cents"] == 0
    assert stated_zero["silica_gel"]["unpriced_occupancy_session_days"] == 0
    assert stated_zero["silica_gel"]["room_total_cents"] is None


def test_moisture_removal_two_pricings_never_added(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.moisture_removal_cost(
        store,
        removal_cents_per_kg_water=50000,
        removal_cents_per_point=200,
    )
    assert [row["batch_code"] for row in rows] == [
        "DRY-B",
        "DRY-D",
        "DRY-A",
        "DRY-C",
        "DRY-F",
        "DRY-E",
    ]
    batches = by_key(rows, "batch_code")
    released = batches["DRY-A"]
    assert released["shed_points"] == 6.6 and released["water_removed_kg"] == 0.0132
    assert released["water_removal_cents"] == 660
    assert released["point_removal_cents"] == 1320
    assert released["point_leg_cents_per_kg_water"] == 100000.0
    assert released["kg_leg_cents_per_point"] == 100.0
    assert released["mass_basis"] == "lot_mass_proxy"
    assert batches["DRY-B"]["water_removal_cents"] == 830
    assert "removal_total_cents" not in released


def test_removal_unmeasured_and_mass_unknown_stay_none(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_room(store, seeded_ids)
    batches = by_key(
        drying_economics.moisture_removal_cost(
            store,
            removal_cents_per_kg_water=50000,
            removal_cents_per_point=200,
        ),
        "batch_code",
    )
    young = batches["DRY-F"]
    assert young["shed_points"] == 3.0 and young["water_removed_kg"] is None
    assert young["water_removal_cents"] is None
    assert young["unpriced_water_removal_kg_water"] is None
    assert young["point_removal_cents"] == 600
    assert young["mass_basis"] == "thousand_seed_weight_absent"
    cancelled = batches["DRY-E"]
    assert cancelled["shed_points"] is None
    assert cancelled["point_removal_cents"] is None
    assert cancelled["mass_basis"] == "unmeasured"


def test_climb_back_rework_priced(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.climb_back_rework_cost(
        store,
        rework_cents_per_climb=1000,
        rework_cents_per_regained_point=300,
        rework_cents_per_extra_reading=50,
    )
    assert len(rows) == 1
    climbed = rows[0]
    assert climbed["batch_code"] == "DRY-C" and climbed["climb_events"] == 1
    assert climbed["regained_points"] == 1.3
    assert climbed["readings_after_first_at_target"] == 2
    assert climbed["climb_cents"] == 1000 and climbed["regained_cents"] == 390
    assert climbed["extra_reading_cents"] == 100
    assert climbed["rework_total_cents"] == 1490
    assert climbed["still_over_target"] is True
    partial = drying_economics.climb_back_rework_cost(store, rework_cents_per_climb=1000)
    assert partial[0]["rework_total_cents"] is None
    assert partial[0]["unpriced_regained_points"] == 1.3


def test_proof_holding_floor_priced(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.proof_holding_cost(
        store,
        holding_cents_per_day=80,
        holding_release_handling_cents=250,
    )
    assert len(rows) == 1
    waiting = rows[0]
    assert waiting["batch_code"] == "DRY-B"
    assert waiting["proof_evidenced_by"] == "2026-05-22"
    assert waiting["holding_floor_days"] == 10
    assert waiting["holding_cents"] == 800
    assert waiting["release_handling_cents"] == 250
    assert waiting["holding_total_cents"] == 1050
    assert waiting["holding_share_of_session_percent"] == 45.5
    assert waiting["margin_under_target_points"] == 0.3


def test_holding_floor_grows_with_today(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.proof_holding_cost(
        store,
        today=datetime.date(2026, 6, 11),
        holding_cents_per_day=80,
    )
    assert rows[0]["holding_floor_days"] == 20
    assert rows[0]["holding_cents"] == 1600
    assert rows[0]["holding_total_cents"] is None


def test_closed_without_release_sunk_apart(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    rows = drying_economics.closed_without_release_cost(
        store,
        sunk_cents_per_session_day=100,
        sunk_reading_cents_each=50,
        sunk_handling_cents_per_batch=400,
    )
    statuses = by_key(rows, "status")
    failed = statuses["failed"]
    assert failed["evidenced_floor_days"] == 14 and failed["readings_taken"] == 2
    assert failed["shed_point_sessions"] == 7.0
    assert failed["sunk_total_cents"] == 1900
    assert failed["sunk_cents_per_session"] == 1900.0
    assert failed["methods_present"] == ["freeze_dry"]
    cancelled = statuses["cancelled"]
    assert cancelled["unmeasured_sessions"] == 1
    assert cancelled["sunk_total_cents"] == 400
    assert cancelled["share_of_all_sessions_percent"] == 16.7


def test_method_comparison_carries_failures(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    methods = by_key(
        drying_economics.method_economics_comparison(
            store,
            method_cents_per_session_day=100,
            method_reading_cents_each=50,
        ),
        "method",
    )
    silica = methods["silica_gel"]
    assert silica["method_total_cents"] == 1550
    assert silica["release_rate_percent"] == 50.0
    assert silica["cents_per_released_batch"] == 1550.0
    assert silica["cents_per_point_session"] == 161.46
    assert silica["median_days_to_release"] == 12.0
    room = methods["drying_room"]
    assert room["method_total_cents"] == 2300
    assert room["cents_per_released_batch"] is None
    assert methods["freeze_dry"]["failure_rate_percent"] == 100.0
    assert methods["oven"]["climb_events"] == 1


def test_overview_legs_compose_without_grand_total(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    seed_room(store, seeded_ids)
    overview = drying_economics.economics_overview(
        store,
        overview_cents_per_session_day=100,
        overview_reading_cents_each=50,
        overview_cents_per_kg_water=50000,
        overview_cents_per_climb=1000,
        overview_holding_cents_per_day=80,
        overview_handling_cents_per_batch=400,
    )
    assert overview["sessions"] == 6
    assert overview["evidenced_session_days"] == 67
    assert overview["occupancy_cents"] == 6700
    assert overview["reading_cents"] == 500
    assert overview["measured_water_removal_cents"] == 2850
    assert overview["water_removed_kg_measured"] == 0.057
    assert overview["mass_unknown_sessions"] == 1
    assert overview["climb_rework_cents"] == 1000
    assert overview["proof_holding_cents"] == 800
    assert overview["closed_handling_cents"] == 800
    assert overview["unpriced_legs"] == []
    assert "grand_total_cents" not in overview
    assert "must not be added" in str(overview["additivity_note"])


def test_overview_names_every_unpriced_leg(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    overview = drying_economics.economics_overview(store)
    assert overview["occupancy_cents"] is None
    assert overview["measured_water_removal_cents"] is None
    legs = {
        str(leg["leg"]): leg
        for leg in overview["unpriced_legs"]  # type: ignore[union-attr]
    }
    assert legs["room_occupancy"]["unpriced_session_days"] == 67
    assert legs["moisture_readings"]["unpriced_readings"] == 10
    assert legs["water_removal"]["unpriced_kg_water"] == 0.057
    assert legs["climb_back_rework"]["unpriced_climbs"] == 1
    assert legs["proof_holding"]["unpriced_floor_days"] == 10
    assert legs["closed_session_handling"]["unpriced_batches"] == 2
    assert overview["shed_point_sessions"] == 31.5
    assert overview["unmeasured_sessions"] == 1


def test_negative_tariffs_refused(store: Store, seeded_ids: dict[str, int]) -> None:
    seed_room(store, seeded_ids)
    with pytest.raises(ValidationError, match="at least 0"):
        drying_economics.room_occupancy_cost(store, occupancy_cents_per_session_day=-1)
    with pytest.raises(ValidationError, match="at least 0"):
        drying_economics.moisture_removal_cost(store, removal_cents_per_point=-5)
    with pytest.raises(ValidationError, match="at least 0"):
        drying_economics.economics_overview(store, overview_cents_per_climb=-100)


def test_empty_room_reports_zeroes_and_none_rates(store: Store) -> None:
    overview = drying_economics.economics_overview(store, overview_cents_per_session_day=100)
    assert overview["sessions"] == 0 and overview["occupancy_cents"] == 0
    assert overview["release_rate_percent"] is None
    assert overview["mean_evidenced_days"] is None
    occupancy = drying_economics.room_occupancy_cost(store)
    assert len(occupancy) == 5
    assert all(row["sessions"] == 0 for row in occupancy)
    assert drying_economics.moisture_removal_cost(store) == []
    assert drying_economics.proof_holding_cost(store) == []
    assert drying_economics.climb_back_rework_cost(store) == []
    closed = drying_economics.closed_without_release_cost(store)
    assert [row["status"] for row in closed] == ["failed", "cancelled"]
    methods = drying_economics.method_economics_comparison(store)
    assert all(row["cents_per_released_batch"] is None for row in methods)
