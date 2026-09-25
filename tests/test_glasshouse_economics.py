"""Glasshouse economics: bench-days, idle rooms, warmth, quoted asks."""

import pytest

from conftest import make_accession, make_donor, make_taxon, maker
from sementa import glasshouse, glasshouse_economics
from sementa.errors import ValidationError
from sementa.store import Store

# Tariffs stated once for the whole file: 50c a bench-day,
# 10c a heated square-metre-day, 700c a booking turnround.
BENCH = 50
HEATING = 10
HANDLING = 700
PRICES = {
    "bench_cents_per_bench_day": BENCH,
    "heating_cents_per_m2_day": HEATING,
    "handling_cents_per_booking": HANDLING,
}

make_room = maker(
    glasshouse.create_compartment,
    code="GH-T",
    name="Temperate house",
    climate_zone="temperate",
    bench_count=10,
    bench_area_m2=24.0,
)
make_booking = maker(
    glasshouse.request_booking,
    "compartment_id",
    code="BK-1",
    purpose="regeneration",
    benches_reserved=2,
    start_date="2026-06-01",
    end_date="2026-06-10",
    requester="curator-econ",
)


def house(store: Store) -> dict[str, int]:
    """Two rooms and six bookings covering every status.

    Temperate GH-T (10 benches, 24 m2) holds a confirmed June
    regeneration for an accession, an active trial straddling
    today (2026-06-01, frozen), an unanswerable nursery ask,
    and a cancelled July ask.  Cold GH-C (5 benches, 20 m2)
    holds a completed April quarantine and a fittable ask.
    """
    taxon_id = make_taxon(store)
    donor_id = make_donor(store)
    accession_id = make_accession(store, taxon_id, donor_id)
    temperate = make_room(store)
    cold = make_room(
        store,
        code="GH-C",
        name="Cold house",
        climate_zone="cold",
        bench_count=5,
        bench_area_m2=20.0,
    )
    confirmed = make_booking(
        store, temperate, accession_id=accession_id, benches_reserved=4, end_date="2026-06-30"
    )
    glasshouse.confirm_booking(store, confirmed)
    active = make_booking(
        store,
        temperate,
        code="BK-2",
        purpose="trial",
        benches_reserved=3,
        start_date="2026-05-15",
        end_date="2026-06-15",
    )
    glasshouse.confirm_booking(store, active)
    glasshouse.activate_booking(store, active)
    completed = make_booking(
        store,
        cold,
        code="BK-3",
        purpose="quarantine",
        benches_reserved=2,
        start_date="2026-04-01",
        end_date="2026-04-10",
    )
    glasshouse.confirm_booking(store, completed)
    glasshouse.complete_booking(store, completed)
    make_booking(
        store,
        temperate,
        code="BK-4",
        purpose="nursery",
        benches_reserved=8,
        start_date="2026-06-10",
        end_date="2026-06-20",
        requester="curator-b",
    )
    make_booking(
        store,
        cold,
        code="BK-5",
        purpose="characterization",
        benches_reserved=2,
        start_date="2026-06-05",
        end_date="2026-06-14",
    )
    cancelled = make_booking(
        store,
        temperate,
        code="BK-6",
        benches_reserved=1,
        start_date="2026-07-01",
        end_date="2026-07-10",
    )
    glasshouse.cancel_booking(store, cancelled, reason="seed not ready")
    return {"temperate": temperate, "cold": cold, "accession": accession_id}


def test_compartment_costs_price_idle_benches_and_whole_room_warmth(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.compartment_bench_costs(
        store,
        "2026-06-01",
        "2026-06-30",
        bench_cents_per_bench_day=BENCH,
        heating_cents_per_m2_day=HEATING,
    )
    # Emptiest first: the cold room committed nothing in June.
    assert [row["compartment_code"] for row in rows] == ["GH-C", "GH-T"]
    cold, temperate = rows
    assert cold["capacity_bench_days"] == 150
    assert cold["committed_bench_days"] == 0
    assert cold["idle_bench_days"] == 150
    assert cold["utilisation_percent"] == 0.0
    assert cold["room_total_cents"] == 13500
    assert cold["cents_per_committed_bench_day"] is None
    assert temperate["capacity_bench_days"] == 300
    # Confirmed June booking whole, active trial clipped to 15 days.
    assert temperate["committed_bench_days"] == 165
    assert temperate["requested_bench_days"] == 88
    assert temperate["idle_bench_days"] == 135
    assert temperate["overcommitted_bench_days"] == 0
    assert temperate["utilisation_percent"] == 55.0
    assert temperate["peak_benches"] == 7
    assert temperate["peak_date"] == "2026-06-01"
    assert temperate["heating_m2_days"] == 720.0
    assert temperate["reserved_heating_m2_days"] == 396.0
    assert temperate["idle_heating_m2_days"] == 324.0
    assert temperate["capacity_space_cents"] == 15000
    assert temperate["committed_space_cents"] == 8250
    assert temperate["idle_space_cents"] == 6750
    assert temperate["heating_cents"] == 7200
    assert temperate["idle_heating_cents"] == 3240
    assert temperate["room_total_cents"] == 22200
    assert temperate["cents_per_capacity_bench_day"] == 74.0
    assert temperate["cents_per_committed_bench_day"] == 134.55
    assert temperate["unpriced_capacity_bench_days"] == 0
    assert temperate["unpriced_heating_m2_days"] == 0.0


def test_compartment_costs_unpriced_legs_stay_none_not_zero(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.compartment_bench_costs(
        store, "2026-06-01", "2026-06-30", bench_cents_per_bench_day=BENCH
    )
    temperate = next(row for row in rows if row["compartment_code"] == "GH-T")
    assert temperate["idle_space_cents"] == 6750
    assert temperate["heating_cents"] is None
    assert temperate["idle_heating_cents"] is None
    assert temperate["room_total_cents"] is None
    assert temperate["cents_per_committed_bench_day"] is None
    assert temperate["unpriced_heating_m2_days"] == 720.0
    bare = glasshouse_economics.compartment_bench_costs(store, "2026-06-01", "2026-06-30")
    assert all(row["capacity_space_cents"] is None for row in bare)
    assert {row["unpriced_capacity_bench_days"] for row in bare} == {150, 300}


def test_booking_unit_costs_down_to_plant_and_tray(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.booking_unit_costs(
        store,
        **PRICES,
        plants_per_bench=12,
        trays_per_bench=3,
    )
    # Cancelled BK-6 never occupied a bench and does not appear.
    assert [row["booking_code"] for row in rows] == ["BK-3", "BK-2", "BK-1", "BK-5", "BK-4"]
    first = next(row for row in rows if row["booking_code"] == "BK-1")
    assert first["status"] == "confirmed"
    assert first["bench_days"] == 120
    assert first["reserved_area_m2"] == 9.6
    assert first["heating_m2_days"] == 288.0
    assert first["bench_space_cents"] == 6000
    assert first["heating_cents"] == 2880
    assert first["handling_cents"] == 700
    assert first["all_in_cents"] == 9580
    assert first["cents_per_bench_day"] == 79.83
    assert first["plant_places"] == 48
    assert first["cents_per_plant"] == 199.58
    assert first["cents_per_plant_day"] == 6.65
    assert first["tray_places"] == 12
    assert first["cents_per_tray"] == 798.33
    asked = next(row for row in rows if row["booking_code"] == "BK-4")
    assert asked["status"] == "requested"
    assert asked["all_in_cents"] == 7212


def test_booking_costs_without_tariffs_or_densities(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.booking_unit_costs(store, bench_cents_per_bench_day=BENCH)
    first = next(row for row in rows if row["booking_code"] == "BK-1")
    assert first["bench_space_cents"] == 6000
    assert first["heating_cents"] is None
    assert first["handling_cents"] is None
    assert first["all_in_cents"] is None
    assert first["priced_legs_cents"] == 6000
    assert first["unpriced_bench_days"] == 0
    assert first["unpriced_heating_m2_days"] == 288.0
    assert first["unpriced_bookings"] == 1
    assert first["plant_places"] is None
    assert first["cents_per_plant"] is None
    assert first["tray_places"] is None
    zero = glasshouse_economics.booking_unit_costs(
        store,
        bench_cents_per_bench_day=BENCH,
        heating_cents_per_m2_day=HEATING,
        handling_cents_per_booking=HANDLING,
        plants_per_bench=0,
    )
    planted = next(row for row in zero if row["booking_code"] == "BK-1")
    assert planted["plant_places"] == 0
    assert planted["cents_per_plant"] is None
    assert planted["cents_per_plant_day"] is None


def test_purpose_mix_keeps_zero_rows_and_shares(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.purpose_cost_mix(
        store,
        **PRICES,
        plants_per_bench=12,
    )
    assert [row["purpose"] for row in rows] == [
        "regeneration",
        "trial",
        "quarantine",
        "characterization",
        "nursery",
    ]
    regeneration = rows[0]
    assert regeneration["committed_bench_days"] == 120
    assert regeneration["share_percent"] == 50.85
    assert regeneration["all_in_cents"] == 9580
    assert regeneration["plant_places"] == 48
    nursery = rows[-1]
    assert nursery["committed_bench_days"] == 0
    assert nursery["requested_bench_days"] == 88
    assert nursery["share_percent"] == 0.0
    assert nursery["cents_per_bench_day"] is None
    assert nursery["cancelled_bookings"] == 0
    assert rows[3]["requested_bookings"] == 1


def test_accession_costs_pool_crop_and_leave_unattributed_last(store: Store) -> None:
    ids = house(store)
    rows = glasshouse_economics.accession_costs(
        store,
        **PRICES,
        plants_per_bench=12,
    )
    assert len(rows) == 2
    crop, unattributed = rows
    assert crop["accession_id"] == ids["accession"]
    assert crop["accession_number"] == "ACC-0001"
    assert crop["booking_codes"] == ["BK-1"]
    assert crop["compartments"] == ["GH-T"]
    assert crop["committed_bench_days"] == 120
    assert crop["all_in_cents"] == 9580
    assert crop["cents_per_plant_place"] == 199.58
    assert unattributed["accession_id"] is None
    assert unattributed["accession_number"] is None
    assert unattributed["booking_codes"] == ["BK-2", "BK-3"]
    assert unattributed["compartments"] == ["GH-C", "GH-T"]
    assert unattributed["purposes"] == ["quarantine", "trial"]
    assert unattributed["committed_bench_days"] == 116


def test_unmet_demand_quotes_and_tests_each_ask(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.unmet_demand_value(
        store,
        **PRICES,
    )
    assert [row["booking_code"] for row in rows] == ["BK-5", "BK-4"]
    fittable, blocked = rows
    assert fittable["confirmable"] is True
    assert fittable["shortfall_benches"] == 0
    assert fittable["days_to_start"] == 4
    assert fittable["starting_soon"] is True
    assert fittable["all_in_cents"] == 2500
    assert blocked["confirmable"] is False
    assert blocked["peak_benches"] == 7
    assert blocked["shortfall_benches"] == 5
    assert blocked["days_to_start"] == 9
    assert blocked["bench_days"] == 88
    assert blocked["all_in_cents"] == 7212
    assert blocked["quoted_cents_per_bench_day"] == 81.95


def test_seasonal_economics_pools_the_quarter(store: Store) -> None:
    house(store)
    rows = glasshouse_economics.seasonal_economics(
        store,
        **PRICES,
    )
    assert [row["season"] for row in rows] == ["2026-Q2"]
    quarter = rows[0]
    assert quarter["window_start"] == "2026-04-01"
    assert quarter["window_end"] == "2026-06-30"
    assert quarter["capacity_bench_days"] == 1365
    assert quarter["committed_bench_days"] == 236
    assert quarter["requested_bench_days"] == 108
    assert quarter["idle_bench_days"] == 1129
    assert quarter["utilisation_percent"] == 17.29
    assert quarter["bookings_starting"] == 3
    assert quarter["heating_m2_days"] == 598.4
    assert quarter["bench_space_cents"] == 11800
    assert quarter["heating_cents"] == 5984
    assert quarter["handling_cents"] == 2100
    assert quarter["all_in_cents"] == 19884
    assert quarter["idle_space_cents"] == 56450
    assert quarter["cents_per_committed_bench_day"] == 84.25


def test_seasonal_economics_clips_at_quarter_boundary(store: Store) -> None:
    room = make_room(store, code="GH-X", bench_count=4, bench_area_m2=8.0)
    spanning = make_booking(
        store,
        room,
        code="BK-X",
        benches_reserved=2,
        start_date="2026-06-25",
        end_date="2026-07-05",
    )
    glasshouse.confirm_booking(store, spanning)
    rows = glasshouse_economics.seasonal_economics(
        store,
        **PRICES,
    )
    assert [row["season"] for row in rows] == ["2026-Q2", "2026-Q3"]
    assert rows[0]["committed_bench_days"] == 12
    assert rows[0]["capacity_bench_days"] == 364
    assert rows[0]["bookings_starting"] == 1
    assert rows[0]["handling_cents"] == 700
    assert rows[1]["committed_bench_days"] == 10
    assert rows[1]["capacity_bench_days"] == 368
    assert rows[1]["bookings_starting"] == 0
    assert rows[1]["handling_cents"] == 0


def test_overview_defaults_to_committed_span(store: Store) -> None:
    house(store)
    overview = glasshouse_economics.economics_overview(
        store,
        **PRICES,
        plants_per_bench=12,
        trays_per_bench=3,
    )
    assert overview["as_of"] == "2026-06-01"
    assert overview["window_start"] == "2026-04-01"
    assert overview["window_end"] == "2026-06-30"
    assert overview["compartments"] == 2
    assert overview["bench_count"] == 15
    assert overview["bookings_by_status"] == {
        "requested": 2,
        "confirmed": 1,
        "active": 1,
        "completed": 1,
        "cancelled": 1,
    }
    assert overview["capacity_bench_days"] == 1365
    assert overview["committed_bench_days"] == 236
    assert overview["idle_bench_days"] == 1129
    assert overview["capacity_space_cents"] == 68250
    assert overview["heating_cents"] == 40040
    assert overview["handling_cents"] == 2100
    assert overview["room_total_cents"] == 108290
    assert overview["all_in_cents"] == 110390
    assert overview["cents_per_capacity_bench_day"] == 79.33
    assert overview["cents_per_committed_bench_day"] == 467.75
    assert overview["plant_places"] == 108
    assert overview["cents_per_plant_place"] == 1022.13
    assert overview["tray_places"] == 27
    assert overview["cents_per_tray_place"] == 4088.52
    assert overview["cheapest_compartment"] == "GH-T"
    assert overview["dearest_compartment"] == "GH-C"
    assert overview["quoted_requested_cents"] == 9712
    assert overview["cancelled_bookings"] == 1
    assert overview["cancelled_bench_days"] == 10


def test_overview_window_rules_and_empty_house(store: Store) -> None:
    empty = glasshouse_economics.economics_overview(
        store,
        **PRICES,
    )
    assert empty["window_start"] == "2026-06-01"
    assert empty["window_end"] == "2026-06-01"
    assert empty["capacity_bench_days"] == 0
    assert empty["utilisation_percent"] is None
    assert empty["all_in_cents"] == 0
    assert empty["cents_per_committed_bench_day"] is None
    assert empty["cheapest_compartment"] is None
    assert empty["dearest_compartment"] is None
    assert empty["quoted_requested_cents"] == 0
    with pytest.raises(ValidationError, match="stated together"):
        glasshouse_economics.economics_overview(store, start_date="2026-06-01")
    house(store)
    june = glasshouse_economics.economics_overview(
        store,
        start_date="2026-06-01",
        end_date="2026-06-30",
        bench_cents_per_bench_day=BENCH,
    )
    assert june["window_days"] == 30
    assert june["committed_bench_days"] == 165
    assert june["heating_cents"] is None
    assert june["all_in_cents"] is None
    assert june["priced_legs_cents"] == 22500
    assert june["unpriced_heating_m2_days"] == 1320.0
    assert june["unpriced_bookings"] == 2


def test_empty_registers_and_negative_tariffs(store: Store) -> None:
    assert glasshouse_economics.compartment_bench_costs(store, "2026-06-01", "2026-06-30") == []
    assert glasshouse_economics.booking_unit_costs(store) == []
    assert glasshouse_economics.accession_costs(store) == []
    assert glasshouse_economics.unmet_demand_value(store) == []
    assert glasshouse_economics.seasonal_economics(store) == []
    purposes = glasshouse_economics.purpose_cost_mix(store)
    assert len(purposes) == 5
    assert all(row["share_percent"] is None for row in purposes)
    assert all(row["all_in_cents"] is None for row in purposes)
    with pytest.raises(ValidationError, match="bench_cents_per_bench_day"):
        glasshouse_economics.booking_unit_costs(store, bench_cents_per_bench_day=-1)
    with pytest.raises(ValidationError, match="heating_cents_per_m2_day"):
        glasshouse_economics.seasonal_economics(store, heating_cents_per_m2_day=-5)
    with pytest.raises(ValidationError, match="handling_cents_per_booking"):
        glasshouse_economics.unmet_demand_value(store, handling_cents_per_booking=-1)
    with pytest.raises(ValidationError, match="plants_per_bench"):
        glasshouse_economics.booking_unit_costs(store, plants_per_bench=-2)
    with pytest.raises(ValidationError, match="trays_per_bench"):
        glasshouse_economics.economics_overview(store, trays_per_bench=-1)
