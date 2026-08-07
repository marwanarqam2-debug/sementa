"""Nursery protocols, batches, counts, transplants, hardening, dispatch."""

import datetime

import pytest

from conftest import make_accession, make_chamber, make_donor, make_lot, make_taxon, maker
from sementa import lots, nursery
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)

make_protocol = maker(
    nursery.create_protocol,
    code="NPR-1",
    name="Tomato plug protocol",
    crop_name="tomato",
    tray_kind="plug_tray",
    purpose="commercial_dispatch",
    bench_kind="heated_bench",
    cells_per_tray=128,
    seeds_per_cell=1,
    bench_capacity_cells=1280,
    target_height_cm=15.0,
    batch_fee_cents=10000,
    per_tray_cost_cents=500,
    count_fee_cents=1000,
    dispatch_fee_cents=2000,
    notes="heated bench, mist until emergence",
)


def seed_lot(store: Store, suffix: str = "-1", quantity: int = 100000) -> int:
    """Taxon, donor, accession, chamber, and one live lot."""
    existing = store.fetch_one("SELECT id FROM taxa ORDER BY id LIMIT 1")
    taxon_id = int(existing["id"]) if existing is not None else make_taxon(store)
    donor_id = make_donor(store, code=f"DNR{suffix}")
    accession_id = make_accession(store, taxon_id, donor_id, number=f"ACC{suffix}")
    chamber_id = make_chamber(store, code=f"BASE{suffix}")
    return make_lot(store, accession_id, chamber_id, code=f"LOT{suffix}", quantity_seeds=quantity)


class World:
    """A nursery walked stage by stage; each method advances it.

    Tests stop the walk where their gate sits and state only
    the figure they move, so the happy path is written once
    and every refusal is one override away from it.
    """

    def __init__(self, store: Store, **protocol_overrides: object) -> None:
        self.store = store
        self.lot_id = seed_lot(store)
        self.protocol_id = make_protocol(store, **protocol_overrides)
        self.batch_id = 0
        self.count_id = 0
        self.transplant_id = 0
        self.hardening_id = 0
        self.dispatch_id = 0

    def activate(self) -> "World":
        nursery.activate_protocol(self.store, self.protocol_id)
        return self

    def plan(self, **overrides: object) -> "World":
        plan_fields: dict[str, object] = {
            "code": "BAT-1",
            "protocol_id": self.protocol_id,
            "seed_lot_id": self.lot_id,
            "grower": "sam",
            "trays_sown": 10,
            "bench_location": "heated bench 2",
            "substrate_name": "peat perlite mix",
            "substrate_expiry_date": "2027-01-01",
            "planned_date": "2026-04-20",
            "notes": "trays labelled by bench position",
        }
        self.batch_id = nursery.create_batch(self.store, **{**plan_fields, **overrides}).id  # type: ignore[arg-type]
        return self

    def sow(self, **overrides: object) -> "World":
        if not self.batch_id:
            self.activate().plan()
        nursery.sow_batch(
            self.store, self.batch_id, sown_date=str(overrides.get("sown_date", "2026-04-21"))
        )
        return self

    def count(self, verify: bool = True, **overrides: object) -> "World":
        if not self.batch_id:
            self.sow()
        count_fields: dict[str, object] = {
            "code": "CNT-1",
            "batch_id": self.batch_id,
            "counted_by": "lee",
            "cells_checked": 640,
            "cells_with_seedling": 544,
            "empty_cells": 64,
            "abnormal_cells": 32,
            "emerged_seedlings": 576,
            "count_date": "2026-05-01",
        }
        self.count_id = nursery.record_count(self.store, **{**count_fields, **overrides}).id  # type: ignore[arg-type]
        if verify:
            nursery.verify_count(
                self.store, self.count_id, verified_by="pat", verified_date="2026-05-01"
            )
        return self

    def prick(self, **overrides: object) -> "World":
        if not self.count_id:
            self.count()
        if nursery.get_batch(self.store, self.batch_id).status == "sown":
            nursery.begin_pricking(self.store, self.batch_id, started_date="2026-05-02")
        prick_fields: dict[str, object] = {
            "code": "TRP-1",
            "batch_id": self.batch_id,
            "transplanted_by": "pat",
            "seedlings_moved": 1000,
            "pots_filled": 950,
            "destination_kind": "pot",
            "destination_location": "pot bench 1",
            "destination_capacity": 1000,
            "handling_losses": 20,
            "transplant_date": "2026-05-03",
        }
        self.transplant_id = nursery.record_transplant(  # type: ignore[arg-type]
            self.store, **{**prick_fields, **overrides}
        ).id
        return self

    def survive(self, **overrides: object) -> "World":
        if not self.transplant_id:
            self.prick()
        survival_fields: dict[str, object] = {
            "survivors_count": 900,
            "checked_by": "quinn",
            "checked_date": "2026-05-07",
        }
        nursery.record_survival(self.store, self.transplant_id, **{**survival_fields, **overrides})  # type: ignore[arg-type]
        return self

    def harden(self, finish: bool = True, **overrides: object) -> "World":
        if not self.transplant_id:
            self.survive()
        self.hardening_id = nursery.start_hardening(
            self.store,
            code="HRD-1",
            batch_id=self.batch_id,
            started_by="pat",
            seedlings_in=900,
            regime="cold_frame",
            location="cold frame 3",
            started_date="2026-05-08",
        ).id
        if finish:
            finish_fields: dict[str, object] = {
                "seedlings_out": 850,
                "checked_by": "quinn",
                "losses": 30,
                "finished_date": "2026-05-16",
            }
            nursery.finish_hardening(
                self.store, self.hardening_id, **{**finish_fields, **overrides}
            )  # type: ignore[arg-type]
        return self

    def dispatch(self, **overrides: object) -> "World":
        if not self.hardening_id:
            self.harden()
        dispatch_fields: dict[str, object] = {
            "code": "DSP-1",
            "batch_id": self.batch_id,
            "decision": "dispatch",
            "decided_by": "ada",
            "checked_by": "ben",
            "rationale": "evidence complete",
            "recipient_name": "Riverside Growers",
            "quantity": 800,
            "decision_date": "2026-05-20",
        }
        self.dispatch_id = nursery.record_dispatch(  # type: ignore[arg-type]
            self.store, **{**dispatch_fields, **overrides}
        ).id
        return self


def test_protocol_activation_requires_coherent_geometry(store: Store) -> None:
    draft = World(store, cells_per_tray=12, seeds_per_cell=5, target_height_cm=0.0)
    blockers = nursery.protocol_blockers(store, draft.protocol_id)
    assert any("plug_tray band" in item for item in blockers)
    assert any("no target height" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="plug_tray band"):
        nursery.activate_protocol(store, draft.protocol_id)
    nursery.update_protocol(
        store,
        draft.protocol_id,
        cells_per_tray=128,
        seeds_per_cell=1,
        target_height_cm=15.0,
    )
    assert nursery.activate_protocol(store, draft.protocol_id).accepting
    with pytest.raises(RuleRefusedError, match="draft protocol"):
        nursery.update_protocol(store, draft.protocol_id, cells_per_tray=64)
    with pytest.raises(ConflictError, match="already exists"):
        make_protocol(store)
    with pytest.raises(NotFoundError):
        nursery.get_protocol(store, 9999)


def test_protocol_activation_refuses_bench_and_window(store: Store) -> None:
    protocol_id = make_protocol(
        store,
        bench_capacity_cells=64,
        germination_min_days=21,
        germination_max_days=5,
    )
    blockers = nursery.protocol_blockers(store, protocol_id)
    assert any("less than one" in item for item in blockers)
    assert any("ends before it starts" in item for item in blockers)
    root_id = make_protocol(store, code="NPR-2")
    nursery.update_protocol(store, root_id, tray_kind="root_trainer", seeds_per_cell=5)
    assert any("root_trainer ceiling" in item for item in nursery.protocol_blockers(store, root_id))


def test_protocol_suspend_reinstate_retire(store: Store) -> None:
    active = World(store).activate()
    suspended = nursery.suspend_protocol(
        store, active.protocol_id, reason="bench heater questioned"
    )
    assert suspended.status_reason == "bench heater questioned"
    with pytest.raises(RuleRefusedError, match="active protocol"):
        active.plan()
    assert nursery.reinstate_protocol(store, active.protocol_id).accepting
    active.plan()
    with pytest.raises(RuleRefusedError, match="open batch"):
        nursery.retire_protocol(store, active.protocol_id, reason="superseded geometry")
    nursery.cancel_batch(store, active.batch_id, reason="order withdrawn")
    retired = nursery.retire_protocol(store, active.protocol_id, reason="superseded")
    assert retired.status == "retired"


def test_batch_planning_checks_bench_lot_and_substrate(store: Store) -> None:
    active = World(store).activate()
    with pytest.raises(RuleRefusedError, match="bench capacity"):
        active.plan(trays_sown=11)
    small_lot = seed_lot(store, suffix="-2", quantity=1000)
    with pytest.raises(RuleRefusedError, match="trays do not multiply seed"):
        active.plan(seed_lot_id=small_lot)
    with pytest.raises(RuleRefusedError, match="expired substrate"):
        active.plan(substrate_expiry_date="2026-04-01")
    active.plan()
    batch = nursery.get_batch(store, active.batch_id)
    assert batch.cells_sown == 1280 and batch.seeds_sown == 1280
    assert batch.due_date == datetime.date(2026, 6, 19)
    assert batch.cost_cents == 10000 + 10 * 500
    assert batch.open


def test_sowing_rechecks_lot_and_substrate(store: Store) -> None:
    planned = World(store).activate().plan()
    lots.adjust_lot_quantity(store, planned.lot_id, delta=-100000, reason="all distributed")
    with pytest.raises(RuleRefusedError, match="depleted"):
        nursery.sow_batch(store, planned.batch_id, sown_date="2026-04-21")


def test_count_partition_and_emerged_bounds(store: Store) -> None:
    sown = World(store).sow()
    with pytest.raises(RuleRefusedError, match="exactly one of the three"):
        sown.count(cells_with_seedling=600)
    with pytest.raises(RuleRefusedError, match="at least one seedling"):
        sown.count(emerged_seedlings=500)
    with pytest.raises(RuleRefusedError, match="do not exceed the seed"):
        sown.count(emerged_seedlings=700)
    with pytest.raises(RuleRefusedError, match="cells the bench does not hold"):
        sown.count(
            cells_checked=2000,
            cells_with_seedling=1800,
            empty_cells=100,
            abnormal_cells=100,
            emerged_seedlings=1900,
        )
    with pytest.raises(RuleRefusedError, match="imbibition"):
        sown.count(count_date="2026-04-23")
    with pytest.raises(RuleRefusedError, match="past the 21-day"):
        sown.count(count_date="2026-05-20")
    sown.count(verify=False)
    count = nursery.get_count(store, sown.count_id)
    assert count.passed and count.emergence_percent == 90.0
    assert count.abnormal_percent == 5.0 and count.occupied_cells == 576
    with pytest.raises(RuleRefusedError, match="second person"):
        nursery.verify_count(store, sown.count_id, verified_by="lee")
    nursery.verify_count(store, sown.count_id, verified_by="pat")
    superseded = nursery.supersede_count(store, sown.count_id, reason="bench misread")
    assert superseded.status == "superseded"


def test_pricking_requires_coverage_emergence_and_passing_counts(store: Store) -> None:
    thin = World(store).sow()
    thin.count(
        cells_checked=128,
        cells_with_seedling=110,
        empty_cells=12,
        abnormal_cells=6,
        emerged_seedlings=116,
    )
    blockers = nursery.pricking_blockers(store, thin.batch_id)
    assert any("cover 10" in item for item in blockers)
    with pytest.raises(RuleRefusedError, match="before seedlings move"):
        nursery.begin_pricking(store, thin.batch_id)
    failed = object.__new__(World)
    failed.store = store
    failed.lot_id = seed_lot(store, suffix="-9")
    failed.protocol_id = make_protocol(store, code="NPR-9")
    failed.batch_id = failed.count_id = failed.transplant_id = 0
    failed.hardening_id = failed.dispatch_id = 0
    failed.activate().plan(code="BAT-9")
    failed.sow()
    failed.count(
        code="CNT-9",
        cells_with_seedling=256,
        empty_cells=352,
        abnormal_cells=32,
        emerged_seedlings=288,
    )
    count = nursery.get_count(store, failed.count_id)
    assert count.verdict == "fail" and "below floor" in count.failure_reasons
    blockers = nursery.pricking_blockers(store, failed.batch_id)
    assert any("pooled emergence 45" in item for item in blockers)
    assert any("not averaged away" in item for item in blockers)


def test_emergence_figures_pool_counts(store: Store) -> None:
    counted = World(store).count()
    figures = nursery.emergence_figures(store, counted.batch_id)
    assert figures["coverage_percent"] == 50.0
    assert figures["emergence_percent"] == 90.0
    assert figures["estimated_emerged_seedlings"] == 1152
    assert nursery.pricking_blockers(store, counted.batch_id) == []


def test_transplant_bounds_and_survival_gate(store: Store) -> None:
    counted = World(store).count()
    nursery.begin_pricking(store, counted.batch_id, started_date="2026-05-02")
    with pytest.raises(RuleRefusedError, match="pot holds a seedling"):
        counted.prick(pots_filled=1100)
    with pytest.raises(RuleRefusedError, match="destination holds"):
        counted.prick(destination_capacity=900)
    with pytest.raises(RuleRefusedError, match="cannot exceed emergence"):
        counted.prick(seedlings_moved=1150, pots_filled=1000, handling_losses=20)
    counted.prick()
    transplant = nursery.get_transplant(store, counted.transplant_id)
    assert transplant.net_moved == 980
    with pytest.raises(RuleRefusedError, match="settling window"):
        counted.survive(checked_date="2026-05-05")
    with pytest.raises(RuleRefusedError, match="second person"):
        counted.survive(checked_by="pat")
    with pytest.raises(RuleRefusedError, match="does not exceed the moved"):
        counted.survive(survivors_count=990)
    counted.survive()
    checked = nursery.get_transplant(store, counted.transplant_id)
    assert checked.survival_checked and checked.survival_percent == 91.84
    totals = nursery.transplant_totals(store, counted.batch_id)
    assert totals["survivors"] == 900 and totals["survival_percent"] == 91.84


def test_hardening_requires_survival_days_and_second_person(store: Store) -> None:
    pricked = World(store).prick()
    blockers = nursery.hardening_blockers(store, pricked.batch_id)
    assert any("await a survival check" in item for item in blockers)
    pricked.survive()
    with pytest.raises(RuleRefusedError, match="starts from survival"):
        nursery.start_hardening(
            store,
            code="HRD-X",
            batch_id=pricked.batch_id,
            started_by="pat",
            seedlings_in=950,
        )
    pricked.harden(finish=False)
    with pytest.raises(RuleRefusedError, match="dispatched soft"):
        nursery.finish_hardening(
            store,
            pricked.hardening_id,
            seedlings_out=850,
            checked_by="quinn",
            finished_date="2026-05-12",
        )
    with pytest.raises(RuleRefusedError, match="second person"):
        nursery.finish_hardening(
            store,
            pricked.hardening_id,
            seedlings_out=850,
            checked_by="pat",
            finished_date="2026-05-16",
        )
    with pytest.raises(RuleRefusedError, match="grower does not check"):
        nursery.finish_hardening(
            store,
            pricked.hardening_id,
            seedlings_out=850,
            checked_by="sam",
            finished_date="2026-05-16",
        )
    with pytest.raises(RuleRefusedError, match="does not multiply"):
        nursery.finish_hardening(
            store,
            pricked.hardening_id,
            seedlings_out=880,
            checked_by="quinn",
            losses=30,
            finished_date="2026-05-16",
        )
    nursery.finish_hardening(
        store,
        pricked.hardening_id,
        seedlings_out=850,
        checked_by="quinn",
        losses=30,
        finished_date="2026-05-16",
    )
    batch = nursery.get_batch(store, pricked.batch_id)
    assert batch.status == "ready" and batch.ready_date == datetime.date(2026, 5, 16)
    record = nursery.get_hardening(store, pricked.hardening_id)
    assert record.days_hardened == 8 and record.retention_percent == 94.44


def test_hardening_supersede_falls_back_a_stage(store: Store) -> None:
    hardened = World(store).harden()
    nursery.supersede_hardening(store, hardened.hardening_id, reason="dates misrecorded")
    assert nursery.get_batch(store, hardened.batch_id).status == "hardening"
    assert nursery.hardened_seedlings(store, hardened.batch_id) == 0
    again = nursery.start_hardening(
        store,
        code="HRD-2",
        batch_id=hardened.batch_id,
        started_by="pat",
        seedlings_in=900,
        started_date="2026-05-17",
    )
    nursery.finish_hardening(
        store,
        again.id,
        seedlings_out=840,
        checked_by="quinn",
        losses=40,
        finished_date="2026-05-25",
    )
    assert nursery.get_batch(store, hardened.batch_id).status == "ready"


def test_dispatch_gates_quantity_second_person_and_expiry(store: Store) -> None:
    hardened = World(store).harden()
    assert nursery.dispatch_blockers(store, hardened.batch_id) == []
    with pytest.raises(RuleRefusedError, match="second person"):
        hardened.dispatch(checked_by="ada")
    with pytest.raises(RuleRefusedError, match="grower does not check"):
        hardened.dispatch(checked_by="sam")
    with pytest.raises(RuleRefusedError, match="exceeds 850"):
        hardened.dispatch(quantity=900)
    with pytest.raises(RuleRefusedError, match="validity window"):
        hardened.dispatch(expiry_date="2026-07-01")
    with pytest.raises(RuleRefusedError, match="names no recipient"):
        hardened.dispatch(recipient_name="")
    hardened.dispatch()
    dispatch = nursery.get_dispatch(store, hardened.dispatch_id)
    assert dispatch.standing
    assert dispatch.expiry_date == datetime.date(2026, 6, 3)
    batch = nursery.get_batch(store, hardened.batch_id)
    assert batch.status == "dispatched" and batch.dispatched_count == 800
    assert batch.cost_cents == 10000 + 5000 + 2000


def test_dispatch_hold_reject_and_supersede(store: Store) -> None:
    dispatched = World(store).dispatch()
    nursery.supersede_dispatch(store, dispatched.dispatch_id, reason="recipient withdrew")
    batch = nursery.get_batch(store, dispatched.batch_id)
    assert batch.status == "ready" and batch.dispatched_count == 0
    held = nursery.record_dispatch(
        store,
        code="DSP-2",
        batch_id=dispatched.batch_id,
        decision="hold",
        decided_by="ada",
        checked_by="ben",
        rationale="aphids on bench 2",
        decision_date="2026-05-21",
    )
    assert held.quantity == 0 and held.expiry_date is None
    assert nursery.get_batch(store, dispatched.batch_id).status == "quarantined"
    nursery.supersede_dispatch(store, held.id, reason="aphids cleared")
    assert nursery.get_batch(store, dispatched.batch_id).status == "ready"


def test_quarantine_resume_requires_justified_stage(store: Store) -> None:
    counted = World(store).count()
    nursery.quarantine_batch(store, counted.batch_id, reason="damping off suspected")
    with pytest.raises(RuleRefusedError, match="skip the hardening"):
        nursery.resume_batch(store, counted.batch_id, reason="cleared", return_to="ready")
    resumed = nursery.resume_batch(
        store, counted.batch_id, reason="lab cleared the batch", return_to="pricking"
    )
    assert resumed.status == "pricking" and resumed.status_reason == ""


def test_batch_row_and_validation_refusals(store: Store) -> None:
    dispatched = World(store).dispatch()
    row = nursery.batch_row(store, nursery.get_batch(store, dispatched.batch_id))
    assert row["emergence_percent"] == 90.0
    assert row["survival_percent"] == 91.84
    assert row["hardened_seedlings"] == 850
    assert row["dispatch_decision"] == "dispatch"
    with pytest.raises(ValidationError):
        make_protocol(store, code="NPR-9", tray_kind="soup")
    draft_id = make_protocol(store, code="NPR-9")
    with pytest.raises(ValidationError):
        nursery.update_protocol(store, draft_id, colour="green")
    assert datetime.date(2026, 6, 1) == TODAY
