"""Seed lots: physical quantities of an accession in a chamber.

Rules that cross entities live here: a chamber cannot hold more
lots than its capacity, recalcitrant seed (killed by drying and
freezing) cannot be placed in a base chamber, a deaccessioned
accession accepts no new lots, and quantity changes are recorded
adjustments with reasons -- never silent edits.
"""

from __future__ import annotations

import dataclasses
import datetime
import sqlite3

from sementa import declarations
from sementa.accessions import get_accession
from sementa.chambers import chamber_occupancy, get_chamber
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store, utc_now
from sementa.taxa import get_taxon
from sementa.validation import (
    optional_number,
    require_choice,
    require_code,
    require_int,
    require_text,
)


@dataclasses.dataclass(frozen=True)
class SeedLot:
    id: int
    code: str
    accession_id: int
    chamber_id: int | None
    parent_lot_id: int | None
    harvest_year: int
    quantity_seeds: int
    thousand_seed_weight_g: float | None
    moisture_percent: float | None
    container_type: str
    status: str
    created_at: str

    @property
    def estimated_weight_g(self) -> float | None:
        if self.thousand_seed_weight_g is None:
            return None
        return self.quantity_seeds * self.thousand_seed_weight_g / 1000.0

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["estimated_weight_g"] = self.estimated_weight_g
        return data


def _from_row(row: sqlite3.Row) -> SeedLot:
    return SeedLot(
        id=int(row["id"]),
        code=str(row["code"]),
        accession_id=int(row["accession_id"]),
        chamber_id=int(row["chamber_id"]) if row["chamber_id"] is not None else None,
        parent_lot_id=int(row["parent_lot_id"]) if row["parent_lot_id"] is not None else None,
        harvest_year=int(row["harvest_year"]),
        quantity_seeds=int(row["quantity_seeds"]),
        thousand_seed_weight_g=(
            float(row["thousand_seed_weight_g"])
            if row["thousand_seed_weight_g"] is not None
            else None
        ),
        moisture_percent=(
            float(row["moisture_percent"]) if row["moisture_percent"] is not None else None
        ),
        container_type=str(row["container_type"]),
        status=str(row["status"]),
        created_at=str(row["created_at"]),
    )


def _check_placement(store: Store, accession_id: int, chamber_id: int | None) -> None:
    """Placement rules re-read inside the caller's write transaction."""
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(
            f"accession {accession.number} is deaccessioned and accepts no new lots"
        )
    if chamber_id is None:
        return
    chamber = get_chamber(store, chamber_id)
    if chamber.status != "operational":
        raise RuleRefusedError(f"chamber {chamber.code} is {chamber.status} and accepts no lots")
    used, capacity = chamber_occupancy(store, chamber_id)
    if used >= capacity:
        raise ConflictError(f"chamber {chamber.code} is full ({used}/{capacity} lots)")
    taxon = get_taxon(store, accession.taxon_id)
    if taxon.storage_behaviour == "recalcitrant" and chamber.chamber_type == "base":
        raise RuleRefusedError(
            f"{taxon.binomial} is recalcitrant; base-chamber storage would kill the seed"
        )


def create_lot(
    store: Store,
    *,
    code: str,
    accession_id: int,
    harvest_year: int,
    quantity_seeds: int,
    chamber_id: int | None = None,
    thousand_seed_weight_g: float | None = None,
    moisture_percent: float | None = None,
    container_type: str = "foil_pouch",
    today: datetime.date | None = None,
) -> SeedLot:
    effective_today = today if today is not None else datetime.date.today()
    year = require_int("harvest_year", harvest_year, minimum=1900, maximum=effective_today.year)
    values = {
        "code": require_code("code", code),
        "accession_id": require_int("accession_id", accession_id, minimum=1),
        "chamber_id": chamber_id,
        "parent_lot_id": None,
        "harvest_year": year,
        "quantity_seeds": require_int("quantity_seeds", quantity_seeds, minimum=0),
        "thousand_seed_weight_g": optional_number(
            "thousand_seed_weight_g", thousand_seed_weight_g, minimum=0.001, maximum=10000.0
        ),
        "moisture_percent": optional_number(
            "moisture_percent", moisture_percent, minimum=0.0, maximum=100.0
        ),
        "container_type": require_choice(
            "container_type", container_type, declarations.CONTAINER_TYPES
        ),
        "status": "available" if int(quantity_seeds) > 0 else "depleted",
        "created_at": utc_now(),
    }
    with store.transaction():
        _check_placement(store, accession_id, chamber_id)
        duplicate = store.fetch_one("SELECT id FROM seed_lots WHERE code = ?", (values["code"],))
        if duplicate is not None:
            raise ConflictError(f"seed lot code already exists: {values['code']}")
        lot_id = store.insert("seed_lots", values)
        store.audit("lot.create", "seed_lot", lot_id, f"code={values['code']}")
    return get_lot(store, lot_id)


def get_lot(store: Store, lot_id: int) -> SeedLot:
    return _from_row(store.require_row("seed lot", "seed_lots", lot_id))


def get_lot_by_code(store: Store, code: str) -> SeedLot:
    row = store.fetch_one("SELECT * FROM seed_lots WHERE code = ?", (require_code("code", code),))
    if row is None:
        raise NotFoundError("seed lot", code)
    return _from_row(row)


def list_lots(
    store: Store,
    *,
    accession_id: int | None = None,
    chamber_id: int | None = None,
    status: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[SeedLot]:
    wanted = (
        require_choice("status", status, declarations.LOT_STATUSES) if status is not None else None
    )
    rows = store.fetch_all(
        "SELECT * FROM seed_lots"
        " WHERE (? IS NULL OR accession_id = ?)"
        " AND (? IS NULL OR chamber_id = ?)"
        " AND (? IS NULL OR status = ?)"
        " ORDER BY code, id LIMIT ? OFFSET ?",
        (accession_id, accession_id, chamber_id, chamber_id, wanted, wanted, limit, offset),
    )
    return [_from_row(row) for row in rows]


def split_lot(
    store: Store, lot_id: int, *, new_code: str, quantity_seeds: int, chamber_id: int | None = None
) -> SeedLot:
    """Split off a child lot; the parent keeps the remainder, atomically."""
    quantity = require_int("quantity_seeds", quantity_seeds, minimum=1)
    code = require_code("new_code", new_code)
    with store.transaction():
        parent = get_lot(store, lot_id)
        if parent.status not in ("available", "reserved"):
            raise RuleRefusedError(f"lot {parent.code} is {parent.status} and cannot be split")
        if quantity >= parent.quantity_seeds:
            raise ValidationError(
                f"split quantity {quantity} must leave seed in parent lot"
                f" {parent.code} ({parent.quantity_seeds} seeds)"
            )
        target_chamber = chamber_id if chamber_id is not None else parent.chamber_id
        _check_placement(store, parent.accession_id, target_chamber)
        duplicate = store.fetch_one("SELECT id FROM seed_lots WHERE code = ?", (code,))
        if duplicate is not None:
            raise ConflictError(f"seed lot code already exists: {code}")
        child_id = store.insert(
            "seed_lots",
            {
                "code": code,
                "accession_id": parent.accession_id,
                "chamber_id": target_chamber,
                "parent_lot_id": parent.id,
                "harvest_year": parent.harvest_year,
                "quantity_seeds": quantity,
                "thousand_seed_weight_g": parent.thousand_seed_weight_g,
                "moisture_percent": parent.moisture_percent,
                "container_type": parent.container_type,
                "status": "available",
                "created_at": utc_now(),
            },
        )
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = quantity_seeds - ? WHERE id = ?",
            (quantity, parent.id),
        )
        store.audit("lot.split", "seed_lot", parent.id, f"{quantity} seeds -> {code}")
        store.audit("lot.create", "seed_lot", child_id, f"split from {parent.code}")
    return get_lot(store, child_id)


def adjust_lot_quantity(store: Store, lot_id: int, *, delta: int, reason: str) -> SeedLot:
    """Recorded quantity correction; the reason is mandatory and audited."""
    change = require_int("delta", delta, minimum=-(10**9), maximum=10**9)
    if change == 0:
        raise ValidationError("delta must not be zero")
    note = require_text("reason", reason, max_length=300)
    with store.transaction():
        lot = get_lot(store, lot_id)
        if lot.status == "discarded":
            raise RuleRefusedError(f"lot {lot.code} is discarded; quantity is frozen")
        new_quantity = lot.quantity_seeds + change
        if new_quantity < 0:
            raise ValidationError(
                f"adjustment {change} would take lot {lot.code} below zero"
                f" ({lot.quantity_seeds} seeds)"
            )
        new_status = lot.status
        if new_quantity == 0 and lot.status in ("available", "reserved"):
            new_status = "depleted"
        elif new_quantity > 0 and lot.status == "depleted":
            new_status = "available"
        store.execute(
            "UPDATE seed_lots SET quantity_seeds = ?, status = ? WHERE id = ?",
            (new_quantity, new_status, lot_id),
        )
        store.audit(
            "lot.adjust", "seed_lot", lot_id, f"{lot.quantity_seeds} -> {new_quantity}: {note}"
        )
    return get_lot(store, lot_id)


def move_lot(store: Store, lot_id: int, chamber_id: int | None) -> SeedLot:
    with store.transaction():
        lot = get_lot(store, lot_id)
        if lot.status in ("discarded", "depleted"):
            raise RuleRefusedError(f"lot {lot.code} is {lot.status} and cannot move")
        if lot.chamber_id == chamber_id:
            raise ConflictError(f"lot {lot.code} is already in that chamber")
        _check_placement(store, lot.accession_id, chamber_id)
        store.execute("UPDATE seed_lots SET chamber_id = ? WHERE id = ?", (chamber_id, lot_id))
        store.audit("lot.move", "seed_lot", lot_id, f"chamber {lot.chamber_id} -> {chamber_id}")
    return get_lot(store, lot_id)


def discard_lot(store: Store, lot_id: int, *, reason: str) -> SeedLot:
    note = require_text("reason", reason, max_length=300)
    with store.transaction():
        lot = get_lot(store, lot_id)
        if lot.status == "discarded":
            raise ConflictError(f"lot {lot.code} is already discarded")
        store.execute(
            "UPDATE seed_lots SET status = 'discarded', chamber_id = NULL WHERE id = ?",
            (lot_id,),
        )
        store.audit("lot.discard", "seed_lot", lot_id, note)
    return get_lot(store, lot_id)


def accession_seed_total(store: Store, accession_id: int) -> int:
    """Viable-stock quantity across live lots, aggregated in SQL."""
    get_accession(store, accession_id)
    row = store.fetch_one(
        "SELECT COALESCE(SUM(quantity_seeds), 0) AS total FROM seed_lots"
        " WHERE accession_id = ? AND status IN ('available', 'reserved')",
        (accession_id,),
    )
    return int(row["total"]) if row is not None else 0
