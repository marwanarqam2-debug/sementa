"""Regeneration grow-outs: multiplying seed before viability is lost.

A cycle sows seed from a source lot, grows it under isolation
appropriate to the taxon's mating system, and harvests a fresh lot.
Seed is deducted at sowing (the commitment point), never at
planning; a cancelled plan therefore returns nothing because
nothing was taken. Harvest refuses to complete below the minimum
effective population for the mating system unless a waiver reason
is recorded, because a tiny grow-out bottlenecks the accession's
genetic diversity even when the seed count looks healthy.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import create_lot, get_lot, status_after_quantity
from sementa.records import Record, record_from_row, records_from_rows
from sementa.store import Store, utc_now
from sementa.taxa import get_taxon


@dataclasses.dataclass(frozen=True)
class RegenerationCycle(Record):
    id: int
    code: str
    accession_id: int
    source_lot_id: int
    reason: str
    status: str
    site: str
    isolation_method: str
    isolation_distance_m: float | None
    sowing_date: datetime.date | None
    expected_harvest_date: datetime.date | None
    seeds_sown: int
    plants_established: int | None
    harvested_seeds: int | None
    harvested_lot_id: int | None
    waiver_reason: str
    created_at: str

    @property
    def establishment_percent(self) -> float | None:
        if self.plants_established is None or not self.seeds_sown:
            return None
        return round(100.0 * self.plants_established / self.seeds_sown, 2)

    @property
    def multiplication_ratio(self) -> float | None:
        if self.harvested_seeds is None or not self.seeds_sown:
            return None
        return round(self.harvested_seeds / self.seeds_sown, 3)

    def as_dict(self) -> dict[str, object]:
        data = super().as_dict()
        data["establishment_percent"] = self.establishment_percent
        data["multiplication_ratio"] = self.multiplication_ratio
        return data


@dataclasses.dataclass(frozen=True)
class GrowOutPlot(Record):
    id: int
    cycle_id: int
    plot_code: str
    row_count: int
    plants: int


def minimum_population(mating_system: str) -> int:
    """Smallest harvest population that avoids a genetic bottleneck."""
    return declarations.MINIMUM_REGENERATION_POPULATION[mating_system]


def plan_cycle(
    store: Store,
    *,
    code: str,
    accession_id: int,
    source_lot_id: int,
    reason: str,
    site: str,
    isolation_method: str = "none",
    isolation_distance_m: float | None = None,
    expected_harvest_date: str | None = None,
) -> RegenerationCycle:
    method = validation.require_choice(
        "isolation_method", isolation_method, declarations.ISOLATION_METHODS
    )
    distance = validation.optional_number(
        "isolation_distance_m", isolation_distance_m, minimum=0.0, maximum=100000.0
    )
    if method == "distance" and not distance:
        raise ValidationError("distance isolation needs a positive isolation_distance_m")
    if method != "distance" and distance:
        raise ValidationError("isolation_distance_m only applies to distance isolation")
    expected = (
        validation.parse_date("expected_harvest_date", expected_harvest_date)
        if expected_harvest_date
        else None
    )
    values = {
        "code": validation.require_code("code", code),
        "accession_id": validation.require_int("accession_id", accession_id, minimum=1),
        "source_lot_id": validation.require_int("source_lot_id", source_lot_id, minimum=1),
        "reason": validation.require_choice("reason", reason, declarations.REGENERATION_REASONS),
        "status": "planned",
        "site": validation.require_text("site", site, max_length=160),
        "isolation_method": method,
        "isolation_distance_m": distance,
        "sowing_date": None,
        "expected_harvest_date": expected.isoformat() if expected else None,
        "seeds_sown": 0,
        "plants_established": None,
        "harvested_seeds": None,
        "harvested_lot_id": None,
        "waiver_reason": "",
        "created_at": utc_now(),
    }
    with store.transaction():
        accession = get_accession(store, accession_id)
        if accession.status != "active":
            raise RuleRefusedError(
                f"accession {accession.number} is {accession.status} and cannot regenerate"
            )
        lot = get_lot(store, source_lot_id)
        if lot.accession_id != accession_id:
            raise ValidationError(
                f"source lot {lot.code} belongs to accession {lot.accession_id}, "
                f"not {accession_id}"
            )
        taxon = get_taxon(store, accession.taxon_id)
        if taxon.mating_system in ("outcrossing", "mixed") and method == "none":
            raise RuleRefusedError(
                f"{taxon.binomial} is {taxon.mating_system}; a grow-out without "
                "isolation would cross-pollinate and change the accession"
            )
        cycle_id = store.create_coded_record(
            "regeneration_cycles",
            values,
            "regeneration cycle",
            "regeneration.plan",
            "regeneration_cycle",
        )
    return get_cycle(store, cycle_id)


def get_cycle(store: Store, cycle_id: int) -> RegenerationCycle:
    return record_from_row(
        RegenerationCycle, store.require_row("regeneration cycle", "regeneration_cycles", cycle_id)
    )


def list_cycles(
    store: Store,
    *,
    status: str | None = None,
    accession_id: int | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[RegenerationCycle]:
    return store.list_records(
        "regeneration_cycles",
        RegenerationCycle,
        {
            "status": validation.optional_choice(
                "status", status, declarations.REGENERATION_STATUSES
            ),
            "accession_id": accession_id,
        },
        "code, id",
        limit,
        offset,
    )


def _set_status(store: Store, cycle: RegenerationCycle, target: str, detail: str = "") -> None:
    store.execute("UPDATE regeneration_cycles SET status = ? WHERE id = ?", (target, cycle.id))
    store.audit(
        "regeneration.transition",
        "regeneration_cycle",
        cycle.id,
        f"{cycle.status} -> {target}" + (f": {detail}" if detail else ""),
    )


def sow_cycle(
    store: Store,
    cycle_id: int,
    *,
    seeds_sown: int,
    sowing_date: str,
    today: datetime.date | None = None,
) -> RegenerationCycle:
    """Deduct the sown seed from the source lot, atomically."""
    sown = validation.parse_date("sowing_date", sowing_date)
    if sown > validation.resolve_today(today):
        raise ValidationError(f"sowing_date {sown} is in the future")
    quantity = validation.require_int("seeds_sown", seeds_sown, minimum=1)
    with store.transaction():
        cycle = get_cycle(store, cycle_id)
        if cycle.status != "planned":
            raise RuleRefusedError(f"cycle {cycle.code} is {cycle.status} and cannot be sown")
        if cycle.expected_harvest_date and cycle.expected_harvest_date <= sown:
            raise ValidationError("expected_harvest_date must fall after sowing_date")
        lot = get_lot(store, cycle.source_lot_id)
        if lot.status not in ("available", "reserved"):
            raise RuleRefusedError(f"source lot {lot.code} is {lot.status}")
        if quantity > lot.quantity_seeds:
            raise ValidationError(
                f"seeds_sown {quantity} exceeds source lot {lot.code} stock {lot.quantity_seeds}"
            )
        remaining = lot.quantity_seeds - quantity
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = ?, status = ? WHERE id = ?",
            (remaining, status_after_quantity(lot, remaining), lot.id),
        )
        store.execute(
            "UPDATE regeneration_cycles SET seeds_sown = ?, sowing_date = ? WHERE id = ?",
            (quantity, sown.isoformat(), cycle_id),
        )
        _set_status(store, cycle, "sown", f"{quantity} seeds from lot {lot.code}")
    return get_cycle(store, cycle_id)


def record_establishment(
    store: Store, cycle_id: int, *, plants_established: int
) -> RegenerationCycle:
    """Count established plants; more plants than seed sown is a data error."""
    plants = validation.require_int("plants_established", plants_established, minimum=0)
    with store.transaction():
        cycle = get_cycle(store, cycle_id)
        if cycle.status not in ("sown", "growing"):
            raise RuleRefusedError(
                f"cycle {cycle.code} is {cycle.status}; establishment is recorded after sowing"
            )
        if plants > cycle.seeds_sown:
            raise ValidationError(
                f"plants_established {plants} exceeds seeds_sown {cycle.seeds_sown}"
            )
        store.execute(
            "UPDATE regeneration_cycles SET plants_established = ? WHERE id = ?",
            (plants, cycle_id),
        )
        if cycle.status == "sown":
            _set_status(store, cycle, "growing", f"{plants} plants established")
        else:
            store.audit(
                "regeneration.establishment",
                "regeneration_cycle",
                cycle_id,
                f"plants_established={plants}",
            )
    return get_cycle(store, cycle_id)


def add_plot(
    store: Store, cycle_id: int, *, plot_code: str, row_count: int, plants: int
) -> GrowOutPlot:
    code = validation.require_code("plot_code", plot_code)
    rows = validation.require_int("row_count", row_count, minimum=1)
    plot_plants = validation.require_int("plants", plants, minimum=0)
    with store.transaction():
        cycle = get_cycle(store, cycle_id)
        if cycle.status not in ("planned", "sown", "growing"):
            raise RuleRefusedError(f"cycle {cycle.code} is {cycle.status}; plots are frozen")
        duplicate = store.fetch_one(
            "SELECT id FROM grow_out_plots WHERE cycle_id = ? AND plot_code = ?", (cycle_id, code)
        )
        if duplicate is not None:
            raise ConflictError(f"plot {code} already exists on cycle {cycle.code}")
        if cycle.seeds_sown:
            total = plot_plant_total(store, cycle_id) + plot_plants
            if total > cycle.seeds_sown:
                raise ValidationError(
                    f"plot plants would total {total}, more than seeds_sown {cycle.seeds_sown}"
                )
        plot_id = store.insert(
            "grow_out_plots",
            {"cycle_id": cycle_id, "plot_code": code, "row_count": rows, "plants": plot_plants},
        )
        store.audit("regeneration.plot", "regeneration_cycle", cycle_id, f"plot={code}")
    return record_from_row(
        GrowOutPlot, store.require_row("grow-out plot", "grow_out_plots", plot_id)
    )


def list_plots(store: Store, cycle_id: int) -> list[GrowOutPlot]:
    get_cycle(store, cycle_id)
    rows = store.fetch_all(
        "SELECT * FROM grow_out_plots WHERE cycle_id = ? ORDER BY plot_code, id", (cycle_id,)
    )
    return records_from_rows(GrowOutPlot, rows)


def plot_plant_total(store: Store, cycle_id: int) -> int:
    row = store.fetch_one(
        "SELECT COALESCE(SUM(plants), 0) AS total FROM grow_out_plots WHERE cycle_id = ?",
        (cycle_id,),
    )
    return int(row["total"]) if row is not None else 0


def harvest_cycle(
    store: Store,
    cycle_id: int,
    *,
    harvested_seeds: int,
    new_lot_code: str,
    chamber_id: int | None = None,
    waiver_reason: str = "",
    today: datetime.date | None = None,
) -> RegenerationCycle:
    """Complete a grow-out: fresh lot in, population rule enforced."""
    quantity = validation.require_int("harvested_seeds", harvested_seeds, minimum=1)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    effective_today = validation.resolve_today(today)
    with store.transaction():
        cycle = get_cycle(store, cycle_id)
        if cycle.status != "growing":
            raise RuleRefusedError(f"cycle {cycle.code} is {cycle.status} and cannot harvest")
        accession = get_accession(store, cycle.accession_id)
        taxon = get_taxon(store, accession.taxon_id)
        minimum = minimum_population(taxon.mating_system)
        established = cycle.plants_established or 0
        if established < minimum and not waiver:
            raise RuleRefusedError(
                f"only {established} plants established; {taxon.mating_system} material "
                f"needs at least {minimum} to avoid a bottleneck, or a waiver reason"
            )
        lot = create_lot(
            store,
            code=new_lot_code,
            accession_id=cycle.accession_id,
            harvest_year=effective_today.year,
            quantity_seeds=quantity,
            chamber_id=chamber_id,
            today=effective_today,
        )
        store.execute(
            "UPDATE seed_lots SET parent_lot_id = ? WHERE id = ?", (cycle.source_lot_id, lot.id)
        )
        store.execute(
            "UPDATE regeneration_cycles SET harvested_seeds = ?, harvested_lot_id = ?,"
            " waiver_reason = ? WHERE id = ?",
            (quantity, lot.id, waiver, cycle_id),
        )
        _set_status(store, cycle, "harvested", f"{quantity} seeds into lot {lot.code}")
    return get_cycle(store, cycle_id)


def close_cycle(store: Store, cycle_id: int, target: str, *, reason: str) -> RegenerationCycle:
    """Cancel a plan or fail a sown/growing cycle, with the reason kept."""
    wanted = validation.require_choice("status", target, ("cancelled", "failed"))
    note = validation.require_text("reason", reason, max_length=300)
    with store.transaction():
        cycle = get_cycle(store, cycle_id)
        allowed = declarations.REGENERATION_TRANSITIONS[cycle.status]
        if wanted not in allowed:
            raise RuleRefusedError(
                f"cycle {cycle.code} cannot move from {cycle.status} to {wanted}"
            )
        _set_status(store, cycle, wanted, note)
    return get_cycle(store, cycle_id)


def cycle_summary(store: Store, cycle_id: int) -> dict[str, object]:
    cycle = get_cycle(store, cycle_id)
    summary = cycle.as_dict()
    summary["plots"] = [plot.as_dict() for plot in list_plots(store, cycle_id)]
    summary["plot_plants_total"] = plot_plant_total(store, cycle_id)
    return summary
