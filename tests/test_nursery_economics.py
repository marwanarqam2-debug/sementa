"""Nursery economics: funnel unit costs, losses, tariffs, write-offs."""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_donor, make_lot, make_taxon, maker
from sementa import nursery, nursery_economics
from sementa.errors import ValidationError
from sementa.store import Store

# Fees stated first and geometry last: the money is what this
# file argues about, so the maker defaults lead with it.
make_pepper_protocol = maker(
    nursery.create_protocol,
    dispatch_fee_cents=1875,
    count_fee_cents=625,
    per_tray_cost_cents=410,
    batch_fee_cents=7300,
    bench_capacity_cells=864,
    seeds_per_cell=2,
    cells_per_tray=72,
    bench_kind="mist_bench",
    purpose="commercial_dispatch",
    tray_kind="plug_tray",
    crop_name="pepper",
    name="Pepper mist-bench protocol",
    code="ECO-P1",
    target_height_cm=12.5,
)
make_sorghum_protocol = maker(
    nursery.create_protocol,
    code="ECO-P2",
    crop_name="sorghum",
    tray_kind="cell_pack",
    purpose="regeneration",
    bench_kind="shade_bench",
    cells_per_tray=48,
    seeds_per_cell=1,
    bench_capacity_cells=480,
    batch_fee_cents=3900,
    per_tray_cost_cents=260,
    count_fee_cents=400,
    dispatch_fee_cents=1200,
    name="Sorghum shade-bench protocol",
)


def lot_for(store: Store, tag: str) -> int:
    """One live seed lot under its own accession and chamber."""
    taxon_id = make_taxon(
        store,
        genus="Capsicum",
        species={"P1": "annuum", "S2": "bicolor", "P3": "frutescens"}[tag],
        family="Solanaceae",
    )
    donor_id = make_donor(store, code=f"DNR-ECO-{tag}", name=f"Donor {tag}")
    accession_id = make_accession(store, taxon_id, donor_id, number=f"ACC-ECO-{tag}")
    chamber_id = make_chamber(store, code=f"CH-ECO-{tag}", name=f"Vault {tag}")
    return make_lot(store, accession_id, chamber_id, code=f"LOT-ECO-{tag}", quantity_seeds=40000)


class Bench:
    """One batch walked sowing to dispatch from a figure spec.

    Each method is one stage gate; tests stop the walk where
    their money sits.  Figures live in the spec dicts below,
    never in the methods, so a second crop is a second dict.
    """

    def __init__(self, store: Store, protocol_id: int, lot_id: int, spec: dict) -> None:
        self.store = store
        self.spec = spec
        nursery.activate_protocol(store, protocol_id)
        self.batch_id = nursery.create_batch(
            store,
            code=spec["batch"],
            protocol_id=protocol_id,
            seed_lot_id=lot_id,
            grower="ines",
            trays_sown=spec["trays"],
            bench_location=spec["bench"],
            planned_date=spec["planned"],
        ).id
        self.hardening_id = 0
        self.dispatch_id = 0

    def sow(self) -> "Bench":
        nursery.sow_batch(self.store, self.batch_id, sown_date=self.spec["sown"])
        return self

    def count(self) -> "Bench":
        count_id = nursery.record_count(
            self.store,
            code=self.spec["count_code"],
            batch_id=self.batch_id,
            counted_by="tomas",
            cells_checked=self.spec["checked"],
            cells_with_seedling=self.spec["healthy"],
            empty_cells=self.spec["empty"],
            abnormal_cells=self.spec["abnormal"],
            emerged_seedlings=self.spec["emerged"],
            count_date=self.spec["counted"],
        ).id
        nursery.verify_count(
            self.store, count_id, verified_by="priya", verified_date=self.spec["verified"]
        )
        return self

    def prick(self) -> "Bench":
        nursery.begin_pricking(self.store, self.batch_id, started_date=self.spec["pricking"])
        move_id = nursery.record_transplant(
            self.store,
            code=self.spec["move_code"],
            batch_id=self.batch_id,
            transplanted_by="omar",
            seedlings_moved=self.spec["moved"],
            pots_filled=self.spec["pots"],
            destination_capacity=self.spec["pot_capacity"],
            handling_losses=self.spec["handling"],
            transplant_date=self.spec["moved_on"],
        ).id
        nursery.record_survival(
            self.store,
            move_id,
            survivors_count=self.spec["survivors"],
            checked_by="lena",
            checked_date=self.spec["survival_on"],
        )
        return self

    def harden(self) -> "Bench":
        self.hardening_id = nursery.start_hardening(
            self.store,
            code=self.spec["hardening_code"],
            batch_id=self.batch_id,
            started_by="omar",
            seedlings_in=self.spec["survivors"],
            regime=self.spec["regime"],
            started_date=self.spec["hardening_from"],
        ).id
        nursery.finish_hardening(
            self.store,
            self.hardening_id,
            seedlings_out=self.spec["hardened"],
            checked_by="lena",
            losses=self.spec["hardening_losses"],
            finished_date=self.spec["hardening_to"],
        )
        return self

    def dispatch(self) -> "Bench":
        self.dispatch_id = nursery.record_dispatch(
            self.store,
            code=self.spec["dispatch_code"],
            batch_id=self.batch_id,
            decision="dispatch",
            decided_by="mateo",
            checked_by="sana",
            rationale="funnel evidence complete",
            recipient_name=self.spec["recipient"],
            quantity=self.spec["sent"],
            decision_date=self.spec["decided"],
        ).id
        return self

    def walk(self) -> "Bench":
        return self.sow().count().prick().harden().dispatch()


PEPPER = {
    "batch": "ECO-B1",
    "trays": 6,
    "bench": "mist bench 4",
    "planned": "2026-03-02",
    "sown": "2026-03-03",
    "count_code": "ECO-C1",
    "checked": 216,
    "healthy": 180,
    "empty": 24,
    "abnormal": 12,
    "emerged": 324,
    "counted": "2026-03-13",
    "verified": "2026-03-14",
    "pricking": "2026-03-15",
    "move_code": "ECO-T1",
    "moved": 560,
    "pots": 530,
    "pot_capacity": 600,
    "handling": 16,
    "moved_on": "2026-03-16",
    "survivors": 490,
    "survival_on": "2026-03-20",
    "hardening_code": "ECO-H1",
    "regime": "shade_cloth",
    "hardening_from": "2026-03-21",
    "hardened": 441,
    "hardening_losses": 35,
    "hardening_to": "2026-03-30",
    "dispatch_code": "ECO-D1",
    "recipient": "Hillcrest Nursery",
    "sent": 420,
    "decided": "2026-04-02",
}

SORGHUM = {
    "sent": 210,
    "decided": "2026-04-06",
    "recipient": "Dryland Station",
    "dispatch_code": "ECO-D2",
    "hardened": 231,
    "hardening_losses": 15,
    "hardening_to": "2026-04-04",
    "hardening_from": "2026-03-27",
    "regime": "wind_exposure",
    "hardening_code": "ECO-H2",
    "survivors": 252,
    "survival_on": "2026-03-26",
    "moved_on": "2026-03-22",
    "handling": 10,
    "pot_capacity": 300,
    "pots": 275,
    "moved": 290,
    "move_code": "ECO-T2",
    "pricking": "2026-03-21",
    "verified": "2026-03-20",
    "counted": "2026-03-19",
    "emerged": 172,
    "abnormal": 12,
    "empty": 20,
    "healthy": 160,
    "checked": 192,
    "count_code": "ECO-C2",
    "sown": "2026-03-10",
    "planned": "2026-03-09",
    "bench": "shade bench 1",
    "trays": 8,
    "batch": "ECO-B2",
}


def pepper_bench(store: Store) -> Bench:
    return Bench(store, make_pepper_protocol(store), lot_for(store, "P1"), PEPPER)


def sorghum_bench(store: Store) -> Bench:
    return Bench(store, make_sorghum_protocol(store), lot_for(store, "S2"), SORGHUM)


def both_dispatched(store: Store) -> None:
    pepper_bench(store).walk()
    sorghum_bench(store).walk()


def test_batch_unit_costs_price_each_funnel_width(store: Store) -> None:
    both_dispatched(store)
    rows = nursery_economics.batch_unit_costs(store)
    assert [row["batch_code"] for row in rows] == ["ECO-B2", "ECO-B1"]
    pepper = rows[1]
    assert pepper["all_in_cents"] == 15278
    assert pepper["batch_snapshot_cents"] == 11635
    assert pepper["transplant_cents"] == 3018
    assert pepper["count_fee_cents"] == 625
    assert pepper["estimated_emerged"] == 648
    assert pepper["cents_per_emerged_seedling"] == 23.58
    assert pepper["cents_per_survivor"] == 31.18
    assert pepper["cents_per_hardened_seedling"] == 34.64
    assert pepper["cents_per_dispatched_seedling"] == 36.38
    assert pepper["seed_to_dispatch_percent"] == 48.61
    assert pepper["margin_cents_per_dispatched"] is None
    assert pepper["contribution_cents"] is None
    assert pepper["priced"] is False
    priced = nursery_economics.batch_unit_costs(store, seedling_price_cents=55)
    pepper_priced = next(row for row in priced if row["batch_code"] == "ECO-B1")
    assert pepper_priced["margin_cents_per_dispatched"] == 18.62
    assert pepper_priced["contribution_cents"] == 7822
    with pytest.raises(ValidationError, match="at least 0"):
        nursery_economics.batch_unit_costs(store, seedling_price_cents=-1)


def test_undispatched_batch_has_no_unit_cost_and_sorts_last(store: Store) -> None:
    bench = pepper_bench(store)
    nursery.create_batch(
        store,
        code="ECO-B3",
        protocol_id=nursery.get_batch(store, bench.batch_id).protocol_id,
        seed_lot_id=lot_for(store, "P3"),
        grower="ines",
        trays_sown=2,
        planned_date="2026-03-05",
    )
    bench.walk()
    rows = nursery_economics.batch_unit_costs(store, seedling_price_cents=55)
    planned = rows[-1]
    assert planned["batch_code"] == "ECO-B3"
    assert planned["cents_per_dispatched_seedling"] is None
    assert planned["margin_cents_per_dispatched"] is None
    assert planned["contribution_cents"] == -8120


def test_germination_loss_allocates_sowing_money(store: Store) -> None:
    both_dispatched(store)
    rows = {row["batch_code"]: row for row in nursery_economics.germination_loss_cost(store)}
    pepper = rows["ECO-B1"]
    assert pepper["emergence_percent"] == 75.0
    assert pepper["coverage_percent"] == 50.0
    assert pepper["ungerminated_seeds"] == 216
    assert pepper["estimated_empty_cells"] == 48
    assert pepper["estimated_abnormal_cells"] == 24
    assert pepper["germination_loss_cents"] == 3065
    assert pepper["loss_cents_per_emerged_seedling"] == 4.73
    assert pepper["ungerminated_seed_value_cents"] is None
    assert pepper["unpriced_ungerminated_seeds"] == 216
    assert rows["ECO-B2"]["germination_loss_cents"] == 1023
    valued = nursery_economics.germination_loss_cost(store, seed_value_cents_per_thousand=9000)
    pepper_valued = next(row for row in valued if row["batch_code"] == "ECO-B1")
    assert pepper_valued["ungerminated_seed_value_cents"] == 1944
    assert pepper_valued["unpriced_ungerminated_seeds"] == 0


def test_germination_loss_unmeasured_is_none_not_zero(store: Store) -> None:
    pepper_bench(store).sow()
    row = nursery_economics.germination_loss_cost(store)[0]
    assert row["emergence_percent"] is None
    assert row["germination_loss_cents"] is None
    assert row["ungerminated_seeds"] is None


def test_tray_utilisation_prices_idle_bench(store: Store) -> None:
    both_dispatched(store)
    rows = {
        row["batch_code"]: row
        for row in nursery_economics.tray_utilisation_economics(
            store, bench_cents_per_thousand_cell_days=250
        )
    }
    pepper = rows["ECO-B1"]
    assert pepper["bench_share_percent"] == 50.0
    assert pepper["occupancy_percent"] == 83.33
    assert pepper["estimated_occupied_cells"] == 360
    assert pepper["sowing_cents_per_occupied_cell"] == 27.11
    assert pepper["bench_days"] == 30
    assert pepper["cell_days"] == 12960
    assert pepper["idle_cell_days"] == 2160
    assert pepper["bench_rent_cents"] == 3240
    assert pepper["idle_bench_rent_cents"] == 540
    assert rows["ECO-B2"]["idle_cell_days"] == 1728
    unpriced = nursery_economics.tray_utilisation_economics(store)
    pepper_unpriced = next(row for row in unpriced if row["batch_code"] == "ECO-B1")
    assert pepper_unpriced["bench_rent_cents"] is None
    assert pepper_unpriced["unpriced_cell_days"] == 12960


def test_hardening_attrition_charges_raising_cost(store: Store) -> None:
    both_dispatched(store)
    rows = {
        row["batch_code"]: row
        for row in nursery_economics.hardening_attrition_cost(
            store, hardening_cents_per_seedling_day=3
        )
    }
    pepper = rows["ECO-B1"]
    assert pepper["attrition_seedlings"] == 49
    assert pepper["recorded_losses"] == 35
    assert pepper["unaccounted_seedlings"] == 14
    assert pepper["retention_percent"] == 90.0
    assert pepper["raised_cents_before_hardening"] == 13403
    assert pepper["cents_per_seedling_in"] == 27.35
    assert pepper["attrition_sunk_cents"] == 1340
    assert pepper["seedling_days"] == 4410
    assert pepper["hardening_stage_cents"] == 13230
    assert pepper["cents_per_seedling_out"] == 60.39
    assert rows["ECO-B2"]["attrition_sunk_cents"] == 656
    unpriced = nursery_economics.hardening_attrition_cost(store)
    pepper_unpriced = next(row for row in unpriced if row["batch_code"] == "ECO-B1")
    assert pepper_unpriced["hardening_stage_cents"] is None
    assert pepper_unpriced["cents_per_seedling_out"] is None
    assert pepper_unpriced["unpriced_seedling_days"] == 4410


def test_expired_dispatch_writeoff(store: Store) -> None:
    pepper_bench(store).walk()
    live = nursery_economics.dispatch_expiry_writeoff(store, today=datetime.date(2026, 4, 10))
    assert live == []
    rows = nursery_economics.dispatch_expiry_writeoff(
        store, today=datetime.date(2026, 4, 20), seedling_price_cents=55
    )
    assert len(rows) == 1
    row = rows[0]
    assert row["writeoff_kind"] == "expired_dispatch"
    assert row["seedlings_at_risk"] == 420
    assert row["days_past_window"] == 4
    assert row["writeoff_cents"] == 14549
    assert row["stranded_revenue_cents"] == 23100


def test_stranded_ready_and_rejected_writeoffs(store: Store) -> None:
    pepper = pepper_bench(store).walk()
    nursery.supersede_dispatch(store, pepper.dispatch_id, reason="recipient withdrew")
    sorghum = sorghum_bench(store).sow().count().prick().harden()
    nursery.record_dispatch(
        store,
        code="ECO-D9",
        batch_id=sorghum.batch_id,
        decision="reject",
        decided_by="mateo",
        checked_by="sana",
        rationale="off-type seedlings throughout",
        decision_date="2026-04-07",
    )
    rows = {
        row["batch_code"]: row
        for row in nursery_economics.dispatch_expiry_writeoff(
            store, today=datetime.date(2026, 4, 20)
        )
    }
    stranded = rows["ECO-B1"]
    assert stranded["writeoff_kind"] == "ready_undecided"
    assert stranded["seedlings_at_risk"] == 441
    assert stranded["days_past_window"] == 7
    rejected = rows["ECO-B2"]
    assert rejected["writeoff_kind"] == "rejected"
    assert rejected["seedlings_at_risk"] == 231
    assert rejected["writeoff_cents"] == 7870
    assert rejected["stranded_revenue_cents"] is None


def test_protocol_comparison_pools_by_seedling(store: Store) -> None:
    both_dispatched(store)
    rows = nursery_economics.protocol_comparison(store, seedling_price_cents=55)
    assert [row["protocol_code"] for row in rows] == ["ECO-P1", "ECO-P2"]
    pepper, sorghum = rows
    assert pepper["pooled_cents_per_dispatched"] == 36.38
    assert pepper["median_batch_cents_per_dispatched"] == 36.38
    assert pepper["cheapest_batch"] == "ECO-B1"
    assert pepper["pooled_margin_cents_per_dispatched"] == 18.62
    assert sorghum["pooled_cents_per_dispatched"] == 43.19
    assert sorghum["seed_to_dispatch_percent"] == 54.69
    assert sorghum["pooled_margin_cents_per_dispatched"] == 11.81


def test_overview_totals_funnel_and_unpriced_legs(store: Store) -> None:
    both_dispatched(store)
    overview = nursery_economics.economics_overview(store, today=datetime.date(2026, 4, 10))
    assert overview["seeds_sown"] == 1248
    assert overview["estimated_emerged"] == 991
    assert overview["survivors"] == 742
    assert overview["hardened_seedlings"] == 672
    assert overview["dispatched_seedlings"] == 630
    assert overview["emergence_percent"] == 79.41
    assert overview["seed_to_dispatch_percent"] == 50.48
    assert overview["all_in_cents"] == 24348
    assert overview["cents_per_dispatched_seedling"] == 38.65
    assert overview["cheapest_batch"] == "ECO-B1"
    assert overview["dearest_batch"] == "ECO-B2"
    assert overview["contribution_cents"] is None
    assert overview["ungerminated_seeds"] == 257
    assert overview["unpriced_ungerminated_seeds"] == 257
    assert overview["cell_days"] == 23328
    assert overview["bench_rent_cents"] is None
    assert overview["unpriced_cell_days"] == 23328
    assert overview["hardening_seedling_days"] == 6426
    assert overview["hardening_stage_cents"] is None
    assert overview["unpriced_hardening_seedling_days"] == 6426
    assert overview["writeoff_cents"] == 0
    priced = nursery_economics.economics_overview(
        store,
        today=datetime.date(2026, 4, 10),
        seedling_price_cents=55,
        seed_value_cents_per_thousand=9000,
        bench_cents_per_thousand_cell_days=250,
        hardening_cents_per_seedling_day=3,
    )
    assert priced["contribution_cents"] == 10302
    assert priced["ungerminated_seed_value_cents"] == 2313
    assert priced["bench_rent_cents"] == 5832
    assert priced["hardening_stage_cents"] == 19278
    assert priced["unpriced_cell_days"] == 0


def test_empty_nursery_reports_nones_not_zeros(store: Store) -> None:
    assert nursery_economics.batch_unit_costs(store) == []
    assert nursery_economics.germination_loss_cost(store) == []
    assert nursery_economics.tray_utilisation_economics(store) == []
    assert nursery_economics.hardening_attrition_cost(store) == []
    assert nursery_economics.dispatch_expiry_writeoff(store) == []
    assert nursery_economics.protocol_comparison(store) == []
    overview = nursery_economics.economics_overview(store)
    assert overview["cents_per_dispatched_seedling"] is None
    assert overview["cheapest_batch"] is None
    assert overview["emergence_percent"] is None
    with pytest.raises(ValidationError, match="at least 0"):
        nursery_economics.economics_overview(store, bench_cents_per_thousand_cell_days=-5)
