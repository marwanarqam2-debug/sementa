"""Storage chambers: the physical conditions seed lots live under.

Chamber type carries meaning: base collections are long-term
(-18 C class), active collections are working stock, drying rooms
prepare seed before storage. Conditions are validated against the
type so a data-entry slip cannot record a base chamber at room
temperature and quietly poison every longevity estimate downstream.
"""

from __future__ import annotations

import dataclasses

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister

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
class Chamber(TimestampedRecord):
    code: str
    name: str
    chamber_type: str
    temperature_c: float
    relative_humidity: float
    capacity_lots: int
    status: str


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
    kind = validation.require_choice("chamber_type", chamber_type, declarations.CHAMBER_TYPES)
    min_temp, max_temp, max_rh = CONDITION_ENVELOPES[kind]
    values = {
        "name": validation.require_text("name", name, max_length=160),
        "chamber_type": kind,
        "temperature_c": validation.require_number(
            "temperature_c", temperature_c, minimum=min_temp, maximum=max_temp
        ),
        "relative_humidity": validation.require_number(
            "relative_humidity", relative_humidity, minimum=0.0, maximum=max_rh
        ),
        "capacity_lots": validation.require_int("capacity_lots", capacity_lots, minimum=1),
        "status": "operational",
    }
    with store.transaction():
        chamber_id = store.create_coded_record(
            "chambers", code, values, "chamber", "chamber.create"
        )
    return get_chamber(store, chamber_id)


get_chamber = make_getter("chambers", "chamber", Chamber)


get_chamber_by_code = make_code_getter("chambers", "chamber", Chamber)


list_chambers = make_lister(
    "chambers", Chamber, "code, id", {"status": declarations.CHAMBER_STATUSES}
)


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
    target = validation.require_choice("status", status, declarations.CHAMBER_STATUSES)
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
