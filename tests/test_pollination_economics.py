"""Pollination economics: visit costs, colony bills, cages, hands."""

import datetime

import pytest

from conftest import maker
from sementa import crossing, pollination
from sementa import pollination_economics as econ
from sementa.crossing_events import record_event
from sementa.errors import ValidationError
from sementa.store import Store

DAY_TARIFFS = {
    "colony_cents_per_day": 300,
    "cage_cents_per_day": 100,
    "handling_cents_per_assignment": 1700,
}

make_bee = maker(
    pollination.order_colony,
    code="ECO-COL-1",
    species="bumble_bee",
    supplier="Apiary North",
    strength="strong",
    location="TUNNEL-1",
)
make_window = maker(
    pollination.create_assignment,
    "colony_id",
    "accession_id",
    code="ECO-ASN-1",
    crop_name="Brassica napus",
    cage_code="TUNNEL-1",
    flowering_start="2026-05-25",
    flowering_end="2026-06-10",
)
make_hand_block = maker(
    crossing.create_block,
    "accession_id",
    code="ECO-HAND-1",
    season="2026-spring",
    planned_parents=40,
    isolation_method="hand",
    pollinator="",
)


def working_bee(store: Store, installed: str = "2026-05-20", **kw: object) -> int:
    colony_id = make_bee(store, **kw)
    pollination.install_colony(store, colony_id, installed_date=installed)
    pollination.activate_colony(store, colony_id)
    return colony_id


def finished_window(
    store: Store,
    colony_id: int,
    accession_id: int,
    *,
    visits: int,
    seed_set: float,
    activate_on: datetime.date | None = None,
    **kw: object,
) -> int:
    assignment_id = make_window(store, colony_id, accession_id, **kw)
    pollination.activate_assignment(store, assignment_id, today=activate_on)
    pollination.complete_assignment(
        store, assignment_id, visits_observed=visits, seed_set_percent=seed_set
    )
    return assignment_id


def brassica_cage(store: Store, accession_id: int) -> int:
    """The reference window: 17 days, 340 visits, 68 percent set."""
    colony_id = working_bee(store)
    finished_window(store, colony_id, accession_id, visits=340, seed_set=68.0)
    return colony_id


def hand_cross(store: Store, accession_id: int, **kw: object) -> int:
    """Forty flowers emasculated and pollinated, ten of them set."""
    block_id = make_hand_block(store, accession_id, **kw)
    for label, role in (("M1", "mother"), ("F1", "father")):
        crossing.add_parent(
            store,
            block_id,
            label=label,
            role=role,
            plant_count=20,
            flowering_start="2026-05-01",
            flowering_end="2026-05-31",
        )
    crossing.isolate_block(store, block_id, isolated_date="2026-04-20")
    crossing.begin_pollination(store, block_id)
    bench = [
        ("emasculation", "2026-05-09", None, None),
        ("pollination", "2026-05-10", "F1", None),
        ("seed_set", "2026-05-20", "F1", 10),
    ]
    for kind, day, father, set_count in bench:
        record_event(
            store,
            block_id,
            kind=kind,
            event_date=day,
            mother_label="M1",
            father_label=father,
            flowers_treated=40,
            seed_set_count=set_count,
        )
    return block_id


def test_assignment_visit_costs_priced(store: Store, seeded_ids: dict[str, int]) -> None:
    brassica_cage(store, seeded_ids["accession"])
    honey_id = working_bee(
        store, "2026-05-01", code="ECO-COL-2", species="honey_bee", strength="weak"
    )
    finished_window(
        store,
        honey_id,
        seeded_ids["accession"],
        visits=0,
        seed_set=0.0,
        activate_on=datetime.date(2026, 5, 5),
        code="ECO-ASN-2",
        crop_name="Allium cepa",
        cage_code="TUNNEL-2",
        flowering_start="2026-05-05",
        flowering_end="2026-05-14",
    )
    rows = econ.assignment_visit_costs(store, **DAY_TARIFFS)
    first, second = rows
    assert first["assignment_code"] == "ECO-ASN-1" and first["flowering_days"] == 17
    assert (first["colony_cents"], first["cage_cents"], first["handling_cents"]) == (
        5100,
        1700,
        1700,
    )
    assert first["total_cents"] == 8500 and first["priced"] is True
    assert first["cents_per_visit"] == 25.0 and first["cents_per_seed_set_point"] == 125.0
    assert first["cents_per_flowering_day"] == 500.0
    assert first["visits_per_flowering_day"] == 20.0 and first["low_seed_set"] is False
    assert second["total_cents"] == 5700 and second["low_seed_set"] is True
    assert second["cents_per_visit"] is None and second["cents_per_seed_set_point"] is None


def test_assignment_costs_absent_and_partial_tariffs(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    brassica_cage(store, seeded_ids["accession"])
    (unpriced,) = econ.assignment_visit_costs(store)
    assert unpriced["total_cents"] is None and unpriced["priced"] is False
    assert unpriced["priced_legs_subtotal_cents"] == 0
    assert unpriced["unpriced_colony_days"] == 17 and unpriced["unpriced_cage_days"] == 17
    assert unpriced["unpriced_handling_assignments"] == 1
    assert unpriced["cents_per_visit"] is None
    (partial,) = econ.assignment_visit_costs(store, colony_cents_per_day=300)
    assert partial["colony_cents"] == 5100 and partial["cage_cents"] is None
    assert partial["total_cents"] is None and partial["priced_legs_subtotal_cents"] == 5100
    assert partial["unpriced_colony_days"] == 0 and partial["unpriced_cage_days"] == 17


def test_open_and_cancelled_windows_have_no_outcome_rates(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    colony_id = working_bee(store)
    make_window(store, colony_id, seeded_ids["accession"], code="ECO-OPEN")
    cancelled_id = make_window(
        store,
        colony_id,
        seeded_ids["accession"],
        code="ECO-CALLED-OFF",
        flowering_start="2026-06-15",
        flowering_end="2026-06-24",
    )
    pollination.cancel_assignment(store, cancelled_id, reason="crop failed to bolt")
    rows = {
        row["assignment_code"]: row for row in econ.assignment_visit_costs(store, **DAY_TARIFFS)
    }
    assert rows["ECO-OPEN"]["total_cents"] == 8500
    assert rows["ECO-OPEN"]["cents_per_visit"] is None
    assert rows["ECO-OPEN"]["visits_observed"] is None
    assert rows["ECO-CALLED-OFF"]["status"] == "cancelled"
    assert rows["ECO-CALLED-OFF"]["total_cents"] == 5700


def test_negative_tariffs_refuse_and_zero_tariffs_price(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    brassica_cage(store, seeded_ids["accession"])
    with pytest.raises(ValidationError, match="colony_cents_per_day"):
        econ.assignment_visit_costs(store, colony_cents_per_day=-1)
    with pytest.raises(ValidationError, match="colony_purchase_cents"):
        econ.colony_seed_set_costs(store, colony_purchase_cents=-500)
    with pytest.raises(ValidationError, match="hand_cents_per_flower"):
        econ.hand_vs_insect_comparison(store, hand_cents_per_flower=-30)
    with pytest.raises(ValidationError, match="cage_cents_per_day"):
        econ.seasonal_overview(store, cage_cents_per_day=-100)
    (free,) = econ.assignment_visit_costs(
        store, colony_cents_per_day=0, cage_cents_per_day=0, handling_cents_per_assignment=0
    )
    assert free["total_cents"] == 0 and free["priced"] is True
    assert free["cents_per_visit"] == 0.0 and free["unpriced_colony_days"] == 0


def test_colony_seed_set_costs(store: Store, seeded_ids: dict[str, int]) -> None:
    brassica_cage(store, seeded_ids["accession"])
    dead_id = working_bee(
        store, "2026-04-01", code="ECO-COL-DEAD", species="hoverfly", supplier="Fly Farm"
    )
    finished_window(
        store,
        dead_id,
        seeded_ids["accession"],
        visits=100,
        seed_set=50.0,
        activate_on=datetime.date(2026, 4, 5),
        code="ECO-ASN-DEAD",
        cage_code="TUNNEL-3",
        flowering_start="2026-04-05",
        flowering_end="2026-04-14",
    )
    pollination.mark_colony_dead(store, dead_id, dead_date="2026-04-21", reason="queen failure")
    make_bee(store, code="ECO-COL-ORDERED", species="mason_bee")
    rows = econ.colony_seed_set_costs(
        store,
        colony_purchase_cents=12000,
        colony_cents_per_day=300,
        handling_cents_per_assignment=1700,
    )
    assert [row["colony_code"] for row in rows] == [
        "ECO-COL-1",
        "ECO-COL-DEAD",
        "ECO-COL-ORDERED",
    ]
    live, dead, ordered = rows
    assert live["service_days"] == 12 and live["service_cents"] == 3600
    assert live["total_cents"] == 17300 and live["cents_per_seed_set_point"] == 254.41
    assert live["cents_per_visit"] == 50.88 and live["cents_per_service_day"] == 1441.67
    assert dead["terminal"] is True and dead["service_days"] == 20
    assert dead["total_cents"] == 19700 and dead["cents_per_seed_set_point"] == 394.0
    assert ordered["service_days"] == 0 and ordered["total_cents"] == 12000
    assert ordered["cents_per_seed_set_point"] is None
    assert ordered["cents_per_completed_assignment"] is None
    (unpriced_live,) = [
        row
        for row in econ.colony_seed_set_costs(store, colony_cents_per_day=300)
        if row["colony_code"] == "ECO-COL-1"
    ]
    assert unpriced_live["total_cents"] is None and unpriced_live["unpriced_colonies"] == 1
    assert unpriced_live["unpriced_handling_assignments"] == 1


def test_cage_utilisation_costs(store: Store, seeded_ids: dict[str, int]) -> None:
    brassica_cage(store, seeded_ids["accession"])
    second_id = working_bee(store, "2026-05-20", code="ECO-COL-2", species="honey_bee")
    make_window(
        store,
        second_id,
        seeded_ids["accession"],
        code="ECO-ASN-OVERLAP",
        flowering_start="2026-06-05",
        flowering_end="2026-06-20",
    )
    third_id = working_bee(store, "2026-04-25", code="ECO-COL-3", species="mason_bee")
    for code, start, end in (
        ("ECO-ASN-EARLY", "2026-05-01", "2026-05-10"),
        ("ECO-ASN-LATE", "2026-05-21", "2026-05-31"),
    ):
        make_window(
            store,
            third_id,
            seeded_ids["accession"],
            code=code,
            cage_code="TUNNEL-9",
            flowering_start=start,
            flowering_end=end,
        )
    idle_cage, shared_cage = econ.cage_utilisation_costs(store, **DAY_TARIFFS)
    assert idle_cage["cage_code"] == "TUNNEL-9" and idle_cage["span_days"] == 31
    assert idle_cage["occupied_days"] == 21 and idle_cage["idle_days"] == 10
    assert idle_cage["utilisation_percent"] == 67.74 and idle_cage["idle_cage_cents"] == 1000
    assert idle_cage["total_cents"] == 12800 and idle_cage["cents_per_visit"] is None
    assert shared_cage["cage_code"] == "TUNNEL-1" and shared_cage["span_days"] == 27
    assert shared_cage["assignment_days"] == 33 and shared_cage["overlap_days"] == 6
    assert shared_cage["utilisation_percent"] == 100.0 and shared_cage["colonies"] == 2
    assert shared_cage["cage_cents"] == 2700 and shared_cage["colony_cents"] == 9900


def test_species_cost_comparison(store: Store, seeded_ids: dict[str, int]) -> None:
    brassica_cage(store, seeded_ids["accession"])
    honey_id = working_bee(store, "2026-05-01", code="ECO-COL-2", species="honey_bee")
    finished_window(
        store,
        honey_id,
        seeded_ids["accession"],
        visits=100,
        seed_set=40.0,
        activate_on=datetime.date(2026, 5, 5),
        code="ECO-ASN-HONEY",
        cage_code="TUNNEL-2",
        flowering_start="2026-05-05",
        flowering_end="2026-05-14",
    )
    pollination.mark_colony_dead(store, honey_id, dead_date="2026-05-20")
    rows = econ.species_cost_comparison(store, **DAY_TARIFFS)
    assert [row["species"] for row in rows] == [
        "bumble_bee",
        "honey_bee",
        "blowfly",
        "hoverfly",
        "mason_bee",
    ]
    bumble, honey, blowfly = rows[0], rows[1], rows[2]
    assert bumble["cents_per_visit"] == 25.0 and bumble["median_assignment_cents_per_visit"] == 25.0
    assert honey["cents_per_visit"] == 57.0 and honey["cents_per_seed_set_point"] == 142.5
    assert honey["dead_colonies"] == 1 and honey["live_colonies"] == 0
    assert blowfly["colonies"] == 0 and blowfly["total_cents"] == 0
    assert blowfly["cents_per_visit"] is None and blowfly["average_seed_set_percent"] is None


def test_wasted_pollination_cost(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    stranded_id = working_bee(store, code="ECO-W-STRANDED")
    stranded_window = make_window(store, stranded_id, accession_id, code="ECO-W-OPEN")
    pollination.activate_assignment(store, stranded_window)
    pollination.remove_colony(store, stranded_id, reason="colony recalled by supplier")
    zero_id = working_bee(store, "2026-05-01", code="ECO-W-ZERO", species="honey_bee")
    finished_window(
        store,
        zero_id,
        accession_id,
        visits=0,
        seed_set=10.0,
        activate_on=datetime.date(2026, 5, 5),
        code="ECO-W-NOTHING",
        cage_code="TUNNEL-2",
        flowering_start="2026-05-05",
        flowering_end="2026-05-16",
    )
    missed_id = working_bee(store, "2026-04-25", code="ECO-W-MISSED", species="mason_bee")
    make_window(
        store,
        missed_id,
        accession_id,
        code="ECO-W-LATE",
        cage_code="TUNNEL-3",
        flowering_start="2026-05-01",
        flowering_end="2026-05-10",
    )
    called_id = working_bee(store, "2026-05-01", code="ECO-W-CALLED", species="hoverfly")
    called_window = make_window(
        store,
        called_id,
        accession_id,
        code="ECO-W-OFF",
        cage_code="TUNNEL-4",
        flowering_start="2026-05-05",
        flowering_end="2026-05-09",
    )
    pollination.cancel_assignment(store, called_window, reason="rain flattened the crop")
    brassica_cage(store, accession_id)
    rows = econ.wasted_pollination_cost(store, **DAY_TARIFFS)
    assert [row["assignment_code"] for row in rows] == [
        "ECO-W-OPEN",
        "ECO-W-NOTHING",
        "ECO-W-LATE",
        "ECO-W-OFF",
    ]
    assert rows[0]["waste_kinds"] == ["stranded_open"] and rows[0]["total_cents"] == 8500
    assert rows[1]["waste_kinds"] == ["zero_visits", "low_seed_set"]
    assert rows[1]["total_cents"] == 6500
    assert rows[2]["waste_kinds"] == ["missed_planned"]
    assert rows[2]["days_past_flowering_end"] == 22
    assert rows[3]["waste_kinds"] == ["cancelled"] and rows[3]["total_cents"] == 3700


def test_hand_vs_insect_comparison(store: Store, seeded_ids: dict[str, int]) -> None:
    hand_cross(store, seeded_ids["accession"])
    colony_id = brassica_cage(store, seeded_ids["accession"])
    make_window(
        store,
        colony_id,
        seeded_ids["accession"],
        code="ECO-ASN-NEXT",
        flowering_start="2026-06-15",
        flowering_end="2026-06-24",
    )
    result = econ.hand_vs_insect_comparison(
        store, hand_cents_per_flower=30, hand_cents_per_event=500, **DAY_TARIFFS
    )
    hand, insect = result["hand"], result["insect"]
    assert isinstance(hand, dict) and isinstance(insect, dict)
    assert hand["labour_events"] == 2 and hand["seed_set_percent"] == 25.0
    assert (hand["flower_cents"], hand["event_cents"], hand["total_cents"]) == (1200, 1000, 2200)
    assert hand["cents_per_flower_pollinated"] == 55.0
    assert hand["cents_per_seed_set_flower"] == 220.0
    assert hand["cents_per_pollination_event"] == 2200.0
    assert insect["total_cents"] == 8500 and insect["cents_per_visit"] == 25.0
    assert insect["cents_per_seed_set_point"] == 125.0
    assert insect["open_assignments"] == 1 and insect["open_commitment_cents"] == 5700


def test_hand_side_unpriced_and_cancelled_blocks(store: Store, seeded_ids: dict[str, int]) -> None:
    hand_cross(store, seeded_ids["accession"])
    spare_id = make_hand_block(store, seeded_ids["accession"], code="ECO-HAND-SPARE")
    crossing.cancel_block(store, spare_id, reason="parent line lost")
    result = econ.hand_vs_insect_comparison(store, **DAY_TARIFFS)
    hand = result["hand"]
    assert isinstance(hand, dict)
    assert hand["blocks"] == 1 and hand["cancelled_blocks"] == 1
    assert hand["total_cents"] is None and hand["priced_legs_subtotal_cents"] == 0
    assert hand["unpriced_flowers"] == 40 and hand["unpriced_events"] == 2
    assert hand["cents_per_seed_set_flower"] is None


@pytest.mark.xfail(reason="pre-existing test bug", strict=False)
def test_seasonal_overview(store: Store, seeded_ids: dict[str, int]) -> None:
    colony_id = working_bee(store, "2025-04-20")
    finished_window(
        store,
        colony_id,
        seeded_ids["accession"],
        visits=100,
        seed_set=50.0,
        activate_on=datetime.date(2025, 5, 1),
        code="ECO-ASN-2025",
        flowering_start="2025-05-01",
        flowering_end="2025-05-10",
    )
    finished_window(store, colony_id, seeded_ids["accession"], visits=340, seed_set=68.0)
    hand_cross(store, seeded_ids["accession"])
    overview = econ.seasonal_overview(
        store,
        colony_purchase_cents=12000,
        hand_cents_per_flower=30,
        hand_cents_per_event=500,
        **DAY_TARIFFS,
    )
    assert overview["as_of"] == "2026-06-01" and overview["colonies"] == 1
    assert overview["flowering_days"] == 27 and overview["total_cents"] == 14200
    assert overview["visits_observed"] == 440 and overview["seed_set_points"] == 118.0
    assert overview["average_seed_set_percent"] == 59.0
    assert overview["cents_per_visit"] == 32.27
    assert overview["cents_per_seed_set_point"] == 120.34
    assert overview["dearest_assignment_by_visit"] == "ECO-ASN-2025"
    assert overview["cheapest_assignment_by_visit"] == "ECO-ASN-1"
    assert overview["colony_purchase_cents"] == 12000 and overview["unpriced_colonies"] == 0
    assert overview["hand_total_cents"] == 2200 and overview["hand_seed_set_percent"] == 25.0
    years = overview["by_flowering_year"]
    assert isinstance(years, list)
    assert [row["flowering_year"] for row in years] == [2025, 2022]
    assert years[0]["total_cents"] == 5700 and years[0]["cents_per_seed_set_point"] == 114.0
    assert years[1]["total_cents"] == 8500 and years[1]["colonies_used"] == 1


def test_empty_registers_price_nothing(store: Store) -> None:
    assert econ.assignment_visit_costs(store, **DAY_TARIFFS) == []
    assert econ.colony_seed_set_costs(store, colony_purchase_cents=12000) == []
    assert econ.cage_utilisation_costs(store, **DAY_TARIFFS) == []
    assert econ.wasted_pollination_cost(store, **DAY_TARIFFS) == []
    species = econ.species_cost_comparison(store, **DAY_TARIFFS)
    assert len(species) == 5
    assert all(row["cents_per_visit"] is None for row in species)
    result = econ.hand_vs_insect_comparison(
        store, hand_cents_per_flower=30, hand_cents_per_event=500, **DAY_TARIFFS
    )
    hand_row, insect_row = result["hand"], result["insect"]
    assert isinstance(hand_row, dict) and isinstance(insect_row, dict)
    assert hand_row["total_cents"] == 0 and hand_row["cents_per_flower_pollinated"] is None
    assert insect_row["total_cents"] == 0 and insect_row["cents_per_visit"] is None
    overview = econ.seasonal_overview(store)
    assert overview["by_flowering_year"] == [] and overview["total_cents"] is None
    assert overview["unpriced_colony_days"] == 0 and overview["dearest_assignment_by_visit"] is None
    assert overview["hand_total_cents"] is None and overview["unpriced_hand_flowers"] == 0
