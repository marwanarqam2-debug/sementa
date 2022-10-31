"""Cryo collection reports: candidates, due checks, tank health.

The units and their events live in :mod:`sementa.cryo`; this
module answers the collection-level questions -- which
recalcitrant accessions still have no cryo backup, which units
are due a viability check, where the last physical inventory
disagreed with the record, and which units are down to their
last vials.
"""

import datetime

from sementa import validation
from sementa.store import Store

# Stored units joined to their accession: the shape two reports share.
_UNIT_ACCESSION = (
    " FROM cryo_units AS unit" " JOIN accessions AS accession ON accession.id = unit.accession_id"
)


def cryo_candidates(store: Store) -> list[dict[str, object]]:
    """Active recalcitrant/intermediate accessions with no cryo unit."""
    return store.query_dicts(
        "SELECT accession.id AS accession_id, accession.number AS accession_number,"
        " taxon.genus AS genus, taxon.species AS species,"
        " taxon.storage_behaviour AS storage_behaviour"
        " FROM accessions AS accession JOIN taxa AS taxon ON taxon.id = accession.taxon_id"
        " WHERE accession.status = 'active'"
        " AND taxon.storage_behaviour IN ('recalcitrant', 'intermediate')"
        " AND NOT EXISTS (SELECT 1 FROM cryo_units AS unit"
        "  WHERE unit.accession_id = accession.id AND unit.status = 'stored')"
        " ORDER BY taxon.storage_behaviour, accession.number"
    )


def checks_due(
    store: Store, *, within_days: int = 180, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Stored units whose viability check falls inside the window."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon = (as_of + datetime.timedelta(days=window)).isoformat()
    rows = store.query_dicts(
        "SELECT unit.id AS unit_id, unit.code AS code, unit.vessel AS vessel,"
        " unit.vials AS vials, unit.next_check_date AS next_check_date,"
        " accession.number AS accession_number"
        + _UNIT_ACCESSION
        + " WHERE unit.status = 'stored' AND unit.next_check_date IS NOT NULL"
        " AND unit.next_check_date <= ? ORDER BY unit.next_check_date, unit.code",
        (horizon,),
    )
    for row in rows:
        due_date = datetime.date.fromisoformat(str(row["next_check_date"]))
        row["days_until_check"] = (due_date - as_of).days
        row["overdue"] = due_date < as_of
    return rows


def inventory_mismatches(store: Store) -> list[dict[str, object]]:
    """Units whose latest inventory count disagreed with the record."""
    return store.query_dicts(
        "SELECT unit.id AS unit_id, unit.code AS code, unit.vials AS recorded_vials,"
        " event.counted_vials AS counted_vials, event.event_date AS counted_date"
        " FROM cryo_units AS unit JOIN cryo_events AS event ON event.unit_id = unit.id"
        " WHERE unit.status = 'stored' AND event.kind = 'inventory'"
        " AND event.counted_vials != unit.vials"
        " AND event.id = (SELECT other.id FROM cryo_events AS other"
        "  WHERE other.unit_id = unit.id AND other.kind = 'inventory'"
        "  ORDER BY other.event_date DESC, other.id DESC LIMIT 1)"
        " ORDER BY unit.code"
    )


def low_vial_units(store: Store, *, maximum_vials: int = 2) -> list[dict[str, object]]:
    """Stored units close to exhaustion; each check consumes one."""
    ceiling = validation.require_int("maximum_vials", maximum_vials, minimum=1, maximum=100)
    return store.query_dicts(
        "SELECT unit.id AS unit_id, unit.code AS code, unit.vials AS vials,"
        " unit.material_type AS material_type, accession.number AS accession_number"
        + _UNIT_ACCESSION
        + " WHERE unit.status = 'stored' AND unit.vials <= ? ORDER BY unit.vials, unit.code",
        (ceiling,),
    )


def vessel_contents(store: Store) -> list[dict[str, object]]:
    """Stored units and vials per vessel, for tank audits."""
    return store.query_dicts(
        "SELECT vessel, COUNT(*) AS units, SUM(vials) AS vials,"
        " COUNT(DISTINCT accession_id) AS accessions"
        " FROM cryo_units WHERE status = 'stored'"
        " GROUP BY vessel ORDER BY vessel"
    )


def cryo_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    candidates = cryo_candidates(store)
    due = checks_due(store, today=today)
    mismatches = inventory_mismatches(store)
    low = low_vial_units(store)
    attention = validation.attention_lines(
        (len(candidates), "{n} recalcitrant/intermediate accession(s) without cryo backup"),
        (sum(1 for row in due if row["overdue"]), "{n} viability check(s) overdue"),
        (len(mismatches), "{n} unit(s) with inventory variance"),
        (len(low), "{n} unit(s) down to their last vials"),
    )
    return validation.dashboard(
        attention,
        stored_units=store.count("cryo_units", "status = 'stored'"),
        total_units=store.count("cryo_units"),
        by_material=store.grouped_counts("cryo_units", "material_type", "status = 'stored'"),
        vessels=vessel_contents(store),
        candidates=candidates,
        checks_due=due,
        inventory_mismatches=mismatches,
        low_vial_units=low,
    )
