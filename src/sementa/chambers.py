"""Storage chambers: the physical conditions seed lots live under.

Chamber type carries meaning: base collections are long-term
(-18 C class), active collections are working stock, drying rooms
prepare seed before storage. Conditions are validated against the
type so a data-entry slip cannot record a base chamber at room
temperature and quietly poison every longevity estimate downstream.
"""

from __future__ import annotations

import dataclasses
import sqlite3

from sementa import declarations
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError
from sementa.store import Store, utc_now
from sementa.validation import (
    require_choice,
    require_code,
    require_int,
    require_number,
    require_text,
)

# Plausible condition envelopes per chamber type: (min_temp, max_temp,
# max_relative_humidity). Deliberately generous; they catch unit and
# sign errors, not legitimate engineering variation.
CONDITION_ENVELOPES: dict[str, tuple[float, float, float]] = {
    "base": (-30.0, -5.0, 30.0),
    "active": (-10.0, 15.0, 40.0),
    "temporary": (-5.0, 30.0, 70.0),
    "drying": (5.0, 40.0, 25.0),
}


@dataclasses.dataclass(frozen=True)
class Chamber:
    id: int
    code: str
    name: str
    chamber_type: str
    temperature_c: float
    relative_humidity: float
    capacity_lots: int
    status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return dataclasses.asdict(self)


def _from_row(row: sqlite3.Row) -> Chamber:
    return Chamber(
        id=int(row["id"]),
        code=str(row["code"]),
        name=str(row["name"]),
        chamber_type=str(row["chamber_type"]),
        temperature_c=float(row["temperature_c"]),
        relative_humidity=float(row["relative_humidity"]),
        capacity_lots=int(row["capacity_lots"]),
        status=str(row["status"]),
        created_at=str(row["created_at"]),
    )


def create_chamber(
    store: Store,
    *,
    code: str,
    name: str,
    chamber_type: str,
    temperature_c: float,
    relative_humidity: float,
    capacity_lots: int,
) -> Chamber:
    kind = require_choice("chamber_type", chamber_type, declarations.CHAMBER_TYPES)
    min_temp, max_temp, max_rh = CONDITION_ENVELOPES[kind]
    values = {
        "code": require_code("code", code),
        "name": require_text("name", name, max_length=160),
        "chamber_type": kind,
        "temperature_c": require_number(
            "temperature_c", temperature_c, minimum=min_temp, maximum=max_temp
        ),
        "relative_humidity": require_number(
            "relative_humidity", relative_humidity, minimum=0.0, maximum=max_rh
        ),
        "capacity_lots": require_int("capacity_lots", capacity_lots, minimum=1),
        "status": "operational",
        "created_at": utc_now(),
    }
    with store.transaction():
        duplicate = store.fetch_one("SELECT id FROM chambers WHERE code = ?", (values["code"],))
        if duplicate is not None:
            raise ConflictError(f"chamber code already exists: {values['code']}")
        chamber_id = store.insert("chambers", values)
        store.audit("chamber.create", "chamber", chamber_id, f"code={values['code']}")
    return get_chamber(store, chamber_id)


def get_chamber(store: Store, chamber_id: int) -> Chamber:
    return _from_row(store.require_row("chamber", "chambers", chamber_id))


def get_chamber_by_code(store: Store, code: str) -> Chamber:
    row = store.fetch_one("SELECT * FROM chambers WHERE code = ?", (require_code("code", code),))
    if row is None:
        raise NotFoundError("chamber", code)
    return _from_row(row)


def list_chambers(
    store: Store, *, status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Chamber]:
    wanted = (
        require_choice("status", status, declarations.CHAMBER_STATUSES)
        if status is not None
        else None
    )
    rows = store.fetch_all(
        "SELECT * FROM chambers WHERE (? IS NULL OR status = ?)"
        " ORDER BY code, id LIMIT ? OFFSET ?",
        (wanted, wanted, limit, offset),
    )
    return [_from_row(row) for row in rows]


def chamber_occupancy(store: Store, chamber_id: int) -> tuple[int, int]:
    """(lots stored, capacity) counted in SQL, never by loading rows."""
    chamber = get_chamber(store, chamber_id)
    row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM seed_lots"
        " WHERE chamber_id = ? AND status IN ('available', 'reserved')",
        (chamber_id,),
    )
    used = int(row["n"]) if row is not None else 0
    return used, chamber.capacity_lots


def set_chamber_status(store: Store, chamber_id: int, status: str) -> Chamber:
    target = require_choice("status", status, declarations.CHAMBER_STATUSES)
    with store.transaction():
        chamber = get_chamber(store, chamber_id)
        if chamber.status == target:
            raise ConflictError(f"chamber {chamber.code} is already {target}")
        if target == "decommissioned":
            used, _capacity = chamber_occupancy(store, chamber_id)
            if used:
                raise RuleRefusedError(
                    f"chamber {chamber.code} still holds {used} lots and cannot"
                    " be decommissioned"
                )
        store.execute("UPDATE chambers SET status = ? WHERE id = ?", (target, chamber_id))
        store.audit("chamber.status", "chamber", chamber_id, f"{chamber.status} -> {target}")
    return get_chamber(store, chamber_id)
