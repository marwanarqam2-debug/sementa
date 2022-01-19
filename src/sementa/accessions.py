"""Accessions: the conserved units of the collection.

An accession is one distinct sample of plant material with its
provenance. Cross-entity rules enforced here: the taxon must exist,
a collecting accession should name its mission, coordinates come as
a pair, and deaccessioning is a recorded decision with a reason --
never a delete, because the number must never be reused.
"""

from __future__ import annotations

import dataclasses
import datetime
import sqlite3

from sementa import declarations
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_country,
    optional_text,
    parse_date,
    require_choice,
    require_code,
    require_coordinates,
    require_int,
    require_text,
)


@dataclasses.dataclass(frozen=True)
class Accession:
    id: int
    number: str
    taxon_id: int
    donor_id: int | None
    mission_id: int | None
    acquisition_source: str
    acquisition_date: datetime.date
    origin_country: str
    biological_status: str
    collecting_number: str
    latitude: float | None
    longitude: float | None
    status: str
    deaccession_reason: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        data = dataclasses.asdict(self)
        data["acquisition_date"] = self.acquisition_date.isoformat()
        return data


def _from_row(row: sqlite3.Row) -> Accession:
    return Accession(
        id=int(row["id"]),
        number=str(row["number"]),
        taxon_id=int(row["taxon_id"]),
        donor_id=int(row["donor_id"]) if row["donor_id"] is not None else None,
        mission_id=int(row["mission_id"]) if row["mission_id"] is not None else None,
        acquisition_source=str(row["acquisition_source"]),
        acquisition_date=datetime.date.fromisoformat(str(row["acquisition_date"])),
        origin_country=str(row["origin_country"]),
        biological_status=str(row["biological_status"]),
        collecting_number=str(row["collecting_number"]),
        latitude=float(row["latitude"]) if row["latitude"] is not None else None,
        longitude=float(row["longitude"]) if row["longitude"] is not None else None,
        status=str(row["status"]),
        deaccession_reason=str(row["deaccession_reason"]),
        created_at=str(row["created_at"]),
    )


def create_accession(
    store: Store,
    *,
    number: str,
    taxon_id: int,
    acquisition_date: str,
    acquisition_source: str = "donation",
    donor_id: int | None = None,
    mission_id: int | None = None,
    origin_country: str = "",
    biological_status: str = "unknown",
    collecting_number: str = "",
    latitude: float | None = None,
    longitude: float | None = None,
    today: datetime.date | None = None,
) -> Accession:
    acquired = parse_date("acquisition_date", acquisition_date)
    effective_today = today if today is not None else datetime.date.today()
    if acquired > effective_today:
        raise ValidationError(f"acquisition_date {acquired} is in the future")
    source = require_choice(
        "acquisition_source", acquisition_source, declarations.ACQUISITION_SOURCES
    )
    if source == "collecting" and mission_id is None:
        raise ValidationError("a collecting accession must name its mission_id")
    if source == "donation" and donor_id is None:
        raise ValidationError("a donated accession must name its donor_id")
    lat, lon = require_coordinates(latitude, longitude)
    checked_taxon_id = require_int("taxon_id", taxon_id, minimum=1)
    values = {
        "number": require_code("number", number),
        "taxon_id": checked_taxon_id,
        "donor_id": donor_id,
        "mission_id": mission_id,
        "acquisition_source": source,
        "acquisition_date": acquired.isoformat(),
        "origin_country": optional_country("origin_country", origin_country),
        "biological_status": require_choice(
            "biological_status", biological_status, declarations.BIOLOGICAL_STATUSES
        ),
        "collecting_number": optional_text("collecting_number", collecting_number, max_length=80),
        "latitude": lat,
        "longitude": lon,
        "status": "active",
        "deaccession_reason": "",
        "created_at": utc_now(),
    }
    with store.transaction():
        # Reference checks re-read inside the write lock so a concurrent
        # delete cannot slip between check and insert.
        store.require_row("taxon", "taxa", checked_taxon_id)
        if donor_id is not None:
            store.require_row("donor", "donors", donor_id)
        if mission_id is not None:
            store.require_row("mission", "missions", mission_id)
        duplicate = store.fetch_one(
            "SELECT id FROM accessions WHERE number = ?", (values["number"],)
        )
        if duplicate is not None:
            raise ConflictError(f"accession number already exists: {values['number']}")
        accession_id = store.insert("accessions", values)
        store.audit("accession.create", "accession", accession_id, f"number={values['number']}")
    return get_accession(store, accession_id)


def get_accession(store: Store, accession_id: int) -> Accession:
    return _from_row(store.require_row("accession", "accessions", accession_id))


def get_accession_by_number(store: Store, number: str) -> Accession:
    row = store.fetch_one(
        "SELECT * FROM accessions WHERE number = ?", (require_code("number", number),)
    )
    if row is None:
        raise NotFoundError("accession", number)
    return _from_row(row)


def list_accessions(
    store: Store,
    *,
    taxon_id: int | None = None,
    status: str | None = None,
    origin_country: str | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[Accession]:
    wanted_status = (
        require_choice("status", status, declarations.ACCESSION_STATUSES)
        if status is not None
        else None
    )
    country = optional_country("origin_country", origin_country) or None
    rows = store.fetch_all(
        "SELECT * FROM accessions"
        " WHERE (? IS NULL OR taxon_id = ?)"
        " AND (? IS NULL OR status = ?)"
        " AND (? IS NULL OR origin_country = ?)"
        " ORDER BY number, id LIMIT ? OFFSET ?",
        (taxon_id, taxon_id, wanted_status, wanted_status, country, country, limit, offset),
    )
    return [_from_row(row) for row in rows]


def set_accession_status(
    store: Store, accession_id: int, status: str, reason: str = ""
) -> Accession:
    """Quarantine/release/deaccession with the reason kept on the record."""
    target = require_choice("status", status, declarations.ACCESSION_STATUSES)
    with store.transaction():
        accession = get_accession(store, accession_id)
        if accession.status == "deaccessioned":
            raise RuleRefusedError(
                f"accession {accession.number} is deaccessioned and cannot change status"
            )
        if accession.status == target:
            raise ConflictError(f"accession {accession.number} is already {target}")
        stored_reason = accession.deaccession_reason
        if target == "deaccessioned":
            stored_reason = require_text("reason", reason, max_length=300)
        store.execute(
            "UPDATE accessions SET status = ?, deaccession_reason = ? WHERE id = ?",
            (target, stored_reason, accession_id),
        )
        store.audit(
            "accession.status",
            "accession",
            accession_id,
            f"{accession.status} -> {target}" + (f": {stored_reason}" if stored_reason else ""),
        )
    return get_accession(store, accession_id)


def count_accessions(store: Store, *, status: str | None = None) -> int:
    wanted = (
        require_choice("status", status, declarations.ACCESSION_STATUSES)
        if status is not None
        else None
    )
    row = store.fetch_one(
        "SELECT COUNT(*) AS n FROM accessions WHERE (? IS NULL OR status = ?)",
        (wanted, wanted),
    )
    return int(row["n"]) if row is not None else 0
