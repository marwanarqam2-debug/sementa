"""Regeneration grow-outs: isolation, population floor, harvest lot."""

import datetime

import pytest

from conftest import TODAY, make_accession, make_lot, make_taxon, make_viability_test
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.regeneration import (
    add_plot,
    close_cycle,
    cycle_summary,
    harvest_cycle,
    list_cycles,
    list_plots,
    minimum_population,
    plan_cycle,
    record_establishment,
    sow_cycle,
)
from sementa.reports import regeneration_candidates
from sementa.store import Store


def plan(store: Store, ids: dict[str, int], code: str = "REG-1") -> int:
    return plan_cycle(
        store,
        code=code,
        accession_id=ids["accession"],
        source_lot_id=ids["lot"],
        reason="low_stock",
        site="North field station",
    ).id


def test_full_grow_out_cycle(store: Store, seeded_ids: dict[str, int]) -> None:
    cycle_id = plan(store, seeded_ids)
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 5000  # plan deducts nothing
    sown = sow_cycle(store, cycle_id, seeds_sown=200, sowing_date="2026-03-01", today=TODAY)
    assert sown.status == "sown" and sown.sowing_date == datetime.date(2026, 3, 1)
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 4800
    add_plot(store, cycle_id, plot_code="P1", row_count=10, plants=90)
    add_plot(store, cycle_id, plot_code="P2", row_count=10, plants=80)
    growing = record_establishment(store, cycle_id, plants_established=170)
    assert growing.status == "growing"
    assert growing.establishment_percent == 85.0
    harvested = harvest_cycle(
        store,
        cycle_id,
        harvested_seeds=20000,
        new_lot_code="LOT-REG-1",
        chamber_id=seeded_ids["chamber"],
        today=TODAY,
    )
    assert harvested.status == "harvested"
    assert harvested.multiplication_ratio == 100.0
    assert harvested.harvested_lot_id is not None
    new_lot = get_lot(store, harvested.harvested_lot_id)
    assert new_lot.quantity_seeds == 20000
    assert new_lot.parent_lot_id == seeded_ids["lot"]
    assert new_lot.harvest_year == 2022
    summary = cycle_summary(store, cycle_id)
    assert summary["plot_plants_total"] == 170
    assert len(summary["plots"]) == 2  # type: ignore[arg-type]
    assert [c.code for c in list_cycles(store, status="harvested")] == ["REG-1"]


def test_outcrossing_requires_isolation(store: Store, seeded_ids: dict[str, int]) -> None:
    taxon_id = make_taxon(
        store, genus="Zea", species="mays", family="Poaceae", mating_system="outcrossing"
    )
    accession_id = make_accession(store, taxon_id, seeded_ids["donor"], number="ACC-0002")
    lot_id = make_lot(store, accession_id, seeded_ids["chamber"], code="LOT-2")
    with pytest.raises(RuleRefusedError, match="without isolation"):
        plan_cycle(
            store,
            code="REG-X",
            accession_id=accession_id,
            source_lot_id=lot_id,
            reason="low_viability",
            site="Field",
        )
    cycle = plan_cycle(
        store,
        code="REG-X",
        accession_id=accession_id,
        source_lot_id=lot_id,
        reason="low_viability",
        site="Field",
        isolation_method="distance",
        isolation_distance_m=400.0,
    )
    assert cycle.isolation_distance_m == 400.0
    with pytest.raises(ValidationError, match="positive isolation_distance_m"):
        plan_cycle(
            store,
            code="REG-Y",
            accession_id=accession_id,
            source_lot_id=lot_id,
            reason="low_stock",
            site="Field",
            isolation_method="distance",
        )
    with pytest.raises(ValidationError, match="only applies to distance"):
        plan_cycle(
            store,
            code="REG-Z",
            accession_id=accession_id,
            source_lot_id=lot_id,
            reason="low_stock",
            site="Field",
            isolation_method="cage",
            isolation_distance_m=10.0,
        )


def test_population_floor_and_waiver(store: Store, seeded_ids: dict[str, int]) -> None:
    assert minimum_population("outcrossing") == 50
    assert minimum_population("selfing") == 10
    cycle_id = plan(store, seeded_ids)
    sow_cycle(store, cycle_id, seeds_sown=100, sowing_date="2026-03-01", today=TODAY)
    record_establishment(store, cycle_id, plants_established=5)
    # Seeded taxon mating system defaults to unknown: floor is 30.
    with pytest.raises(RuleRefusedError, match="bottleneck"):
        harvest_cycle(store, cycle_id, harvested_seeds=500, new_lot_code="LOT-SMALL", today=TODAY)
    harvested = harvest_cycle(
        store,
        cycle_id,
        harvested_seeds=500,
        new_lot_code="LOT-SMALL",
        waiver_reason="only surviving material after flood",
        today=TODAY,
    )
    assert harvested.waiver_reason.startswith("only surviving")


def test_cycle_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    other_accession = make_accession(
        store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0009"
    )
    with pytest.raises(ValidationError, match="belongs to accession"):
        plan_cycle(
            store,
            code="REG-BAD",
            accession_id=other_accession,
            source_lot_id=seeded_ids["lot"],
            reason="low_stock",
            site="Field",
        )
    cycle_id = plan(store, seeded_ids)
    with pytest.raises(RuleRefusedError, match="cannot harvest"):
        harvest_cycle(store, cycle_id, harvested_seeds=10, new_lot_code="LOT-E", today=TODAY)
    with pytest.raises(ValidationError, match="exceeds source lot"):
        sow_cycle(store, cycle_id, seeds_sown=99999, sowing_date="2026-03-01", today=TODAY)
    with pytest.raises(ValidationError, match="in the future"):
        sow_cycle(store, cycle_id, seeds_sown=10, sowing_date="2027-01-01", today=TODAY)
    sow_cycle(store, cycle_id, seeds_sown=50, sowing_date="2026-03-01", today=TODAY)
    with pytest.raises(ValidationError, match="exceeds seeds_sown"):
        record_establishment(store, cycle_id, plants_established=51)
    with pytest.raises(RuleRefusedError, match="cannot move from sown to cancelled"):
        close_cycle(store, cycle_id, "cancelled", reason="changed mind")
    failed = close_cycle(store, cycle_id, "failed", reason="drought killed the stand")
    assert failed.status == "failed"
    # Sown seed is consumed even when the cycle fails: no resurrection.
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 4950


def test_plot_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    cycle_id = plan(store, seeded_ids)
    add_plot(store, cycle_id, plot_code="P1", row_count=5, plants=0)
    with pytest.raises(ConflictError, match="already exists"):
        add_plot(store, cycle_id, plot_code="P1", row_count=5, plants=0)
    sow_cycle(store, cycle_id, seeds_sown=40, sowing_date="2026-03-01", today=TODAY)
    with pytest.raises(ValidationError, match="more than seeds_sown"):
        add_plot(store, cycle_id, plot_code="P2", row_count=5, plants=41)
    assert [p.plot_code for p in list_plots(store, cycle_id)] == ["P1"]
    close_cycle(store, cycle_id, "failed", reason="hail")
    with pytest.raises(RuleRefusedError, match="plots are frozen"):
        add_plot(store, cycle_id, plot_code="P3", row_count=1, plants=0)


def test_quarantined_accession_cannot_regenerate(store: Store, seeded_ids: dict[str, int]) -> None:
    set_accession_status(store, seeded_ids["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="quarantine"):
        plan(store, seeded_ids)


def test_regeneration_candidates(store: Store, seeded_ids: dict[str, int]) -> None:
    # Healthy stock, no test: not a candidate at the default threshold.
    assert regeneration_candidates(store) == []
    make_viability_test(store, seeded_ids["lot"], normal_seedlings=120)
    candidates = regeneration_candidates(store)
    assert len(candidates) == 1
    assert candidates[0]["reasons"] == ["below_viability_floor"]
    assert candidates[0]["latest_germination_percent"] == 60.0
    # A live grow-out removes it from the due list.
    plan(store, seeded_ids)
    assert regeneration_candidates(store) == []
    # Low-stock reason appears with a high threshold on other material.
    taxon_id = make_taxon(store, genus="Hordeum", species="vulgare", family="Poaceae")
    accession_id = make_accession(store, taxon_id, seeded_ids["donor"], number="ACC-0003")
    make_lot(store, accession_id, None, code="LOT-3", quantity_seeds=100)
    low = regeneration_candidates(store, low_stock_threshold=1500)
    assert [c["accession_number"] for c in low] == ["ACC-0003"]
    assert low[0]["reasons"] == ["low_stock"]
