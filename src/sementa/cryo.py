"""Cryopreservation and in-vitro collections at liquid-nitrogen temperature.

Recalcitrant and intermediate seed cannot be dried and frozen in a
base chamber; their long-term home is a cryotank at -196 C, as
excised embryos, shoot tips, dormant buds, pollen, or callus. A
cryo unit is one accession's material in one vessel position,
counted in vials. Events record what happens to it over decades:
thaws that consume vials, viability checks after thawing a sample
vial, physical inventories against the recorded count, transfers
between vessels, and discards. The unit's vial count only ever
changes through an event, never by editing the record.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession, require_live_accession
from sementa.errors import ConflictError, RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_code_getter, make_getter, make_lister, transactional
from sementa.taxa import get_taxon


class CryoUnit(TimestampedRecord):
    code: str
    accession_id: int
    material_type: str
    protocol: str
    vessel: str
    position: str
    vials: int
    propagules_per_vial: int | None
    stored_date: datetime.date
    status: str
    next_check_date: datetime.date | None
    notes: str

    @property
    def total_propagules(self) -> int | None:
        if self.propagules_per_vial is None:
            return None
        return self.vials * self.propagules_per_vial

    DERIVED = ("total_propagules",)


class CryoEvent(TimestampedRecord):
    unit_id: int
    event_date: datetime.date
    kind: str
    vials_used: int
    counted_vials: int | None
    viability_percent: float | None
    performed_by: str
    notes: str


get_unit = make_getter("cryo_units", "cryo unit", CryoUnit)
get_unit_by_code = make_code_getter("cryo_units", "cryo unit", CryoUnit)
list_units = make_lister(
    "cryo_units",
    CryoUnit,
    "code",
    {
        "accession_id": None,
        "material_type": declarations.CRYO_MATERIAL_TYPES,
        "status": declarations.CRYO_UNIT_STATUSES,
    },
)
list_events = make_lister(
    "cryo_events",
    CryoEvent,
    "event_date, id",
    {"unit_id": None, "kind": declarations.CRYO_EVENT_KINDS},
)


def _check_interval(years: float) -> float:
    """Viability-check interval bounds, shared by store and check."""
    return validation.require_number("check_interval_years", years, minimum=0.25, maximum=25.0)


@transactional
def store_unit(
    store: Store,
    *,
    code: str,
    accession_id: int,
    material_type: str,
    protocol: str,
    vessel: str,
    stored_date: str,
    vials: int,
    position: str = "",
    propagules_per_vial: int | None = None,
    check_interval_years: float = 5.0,
    notes: str = "",
    today: datetime.date | None = None,
) -> CryoUnit:
    """Place one accession's material into a cryotank position."""
    accession = require_live_accession(store, accession_id, "and accepts no cryo material")
    stored = validation.parse_past_date("stored_date", stored_date, today)
    interval = _check_interval(check_interval_years)
    occupied = store.fetch_one(
        "SELECT code FROM cryo_units WHERE vessel = ? AND position = ?"
        " AND position != '' AND status = 'stored'",
        (vessel, position),
    )
    if position and occupied is not None:
        raise ConflictError(f"vessel {vessel} position {position} already holds {occupied['code']}")
    values = {
        **validation.field_values(
            "material_type@CRYO_MATERIAL_TYPES protocol:text160 vessel:text80"
            " position:opt80 vials:int1 propagules_per_vial:opt-int1 notes:opt",
            material_type=material_type,
            protocol=protocol,
            vessel=vessel,
            position=position,
            vials=vials,
            propagules_per_vial=propagules_per_vial,
            notes=notes,
        ),
        "accession_id": accession.id,
        "stored_date": stored.isoformat(),
        "status": "stored",
        "next_check_date": (stored + datetime.timedelta(days=round(interval * 365.25))).isoformat(),
    }
    unit_id = store.create_coded_record("cryo_units", code, values, "cryo unit", "cryo.store")
    return get_unit(store, unit_id)


def _require_stored(unit: CryoUnit, action: str) -> None:
    if unit.status != "stored":
        raise RuleRefusedError(f"cryo unit {unit.code} is {unit.status}; cannot {action}")


@transactional
def record_event(
    store: Store,
    unit_id: int,
    *,
    kind: str,
    event_date: str,
    vials_used: int = 0,
    counted_vials: int | None = None,
    viability_percent: float | None = None,
    check_interval_years: float = 5.0,
    performed_by: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Record a thaw, viability check, inventory, or transfer.

    Thaws and viability checks consume vials; using the last vial
    moves the unit to ``thawed``. A viability check must state the
    result and pushes the next check out by the interval. An
    inventory states the physical count and reports the variance
    without silently adjusting the recorded count.
    """
    unit = get_unit(store, unit_id)
    _require_stored(unit, f"record a {kind} event")
    event_kind = validation.require_choice("kind", kind, declarations.CRYO_EVENT_KINDS)
    when = validation.parse_past_date("event_date", event_date, today)
    if when < unit.stored_date:
        raise RuleRefusedError(f"event predates storage of {unit.code} on {unit.stored_date}")
    used = validation.require_int("vials_used", vials_used, minimum=0, maximum=unit.vials)
    if event_kind in ("thaw", "viability_check") and used == 0:
        raise RuleRefusedError(f"a {event_kind} consumes at least one vial")
    if event_kind in ("inventory", "transfer") and used:
        raise RuleRefusedError(f"a {event_kind} does not consume vials")
    viability = validation.optional_number(
        "viability_percent", viability_percent, minimum=0.0, maximum=100.0
    )
    if event_kind == "viability_check" and viability is None:
        raise RuleRefusedError("a viability check must state viability_percent")
    counted = (
        validation.require_int("counted_vials", counted_vials, minimum=0)
        if counted_vials is not None
        else None
    )
    if event_kind == "inventory" and counted is None:
        raise RuleRefusedError("an inventory must state counted_vials")
    event_id = store.create_record(
        "cryo_events",
        {
            "unit_id": unit_id,
            "event_date": when.isoformat(),
            "kind": event_kind,
            "vials_used": used,
            "counted_vials": counted,
            "viability_percent": viability,
            "performed_by": validation.optional_text("performed_by", performed_by, max_length=120),
            "notes": validation.optional_text("notes", notes),
        },
        "cryo.event",
        "cryo_unit",
        f"{unit.code} {event_kind} vials_used={used}",
    )
    remaining = unit.vials - used
    if used:
        store.update_field("cryo_units", "vials", remaining, unit_id)
    if remaining == 0:
        store.update_field("cryo_units", "status", "thawed", unit_id)
    elif event_kind == "viability_check":
        interval = _check_interval(check_interval_years)
        next_check = when + datetime.timedelta(days=round(interval * 365.25))
        store.update_field("cryo_units", "next_check_date", next_check.isoformat(), unit_id)
    refreshed = get_unit(store, unit_id)
    return {
        "event_id": event_id,
        "unit": refreshed.as_dict(),
        "inventory_variance": (counted - unit.vials) if counted is not None else None,
    }


@transactional
def close_unit(store: Store, unit_id: int, status: str, *, reason: str) -> CryoUnit:
    """Discard or report lost a stored unit, with a recorded reason."""
    target = validation.require_choice("status", status, ("discarded", "lost"))
    unit = get_unit(store, unit_id)
    _require_stored(unit, f"mark it {target}")
    store.audited_update(
        "cryo_units",
        "status",
        target,
        unit_id,
        f"cryo.{target}",
        "cryo_unit",
        f"{unit.code}: {validation.require_reason(reason)}",
    )
    return get_unit(store, unit_id)


def unit_summary(store: Store, unit_id: int) -> dict[str, object]:
    unit = get_unit(store, unit_id)
    accession = get_accession(store, unit.accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    events = list_events(store, unit_id=unit_id, limit=10000)
    checks = [event for event in events if event.kind == "viability_check"]
    return {
        **unit.as_dict(),
        "accession_number": accession.number,
        "taxon": taxon.binomial,
        "storage_behaviour": taxon.storage_behaviour,
        "events": [event.as_dict() for event in events],
        "latest_viability_percent": checks[-1].viability_percent if checks else None,
        "vials_consumed": sum(event.vials_used for event in events),
    }
