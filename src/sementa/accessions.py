"""Accessions: the conserved units of the collection.

An accession is one distinct sample of plant material with its
provenance. Cross-entity rules enforced here: the taxon must exist,
a collecting accession should name its mission, coordinates come as
a pair, and deaccessioning is a recorded decision with a reason --
never a delete, because the number must never be reused.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import ConflictError, NotFoundError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister


class Accession(TimestampedRecord):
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
    acquired = validation.parse_past_date("acquisition_date", acquisition_date, today)
    source = validation.require_choice(
        "acquisition_source", acquisition_source, declarations.ACQUISITION_SOURCES
    )
    if source == "collecting" and mission_id is None:
        raise ValidationError("a collecting accession must name its mission_id")
    if source == "donation" and donor_id is None:
        raise ValidationError("a donated accession must name its donor_id")
    lat, lon = validation.require_coordinates(latitude, longitude)
    checked_taxon_id = validation.require_int("taxon_id", taxon_id, minimum=1)
    values = {
        **validation.field_values(
            "number:code origin_country:opt-country"
            " biological_status@BIOLOGICAL_STATUSES collecting_number:opt80",
            number=number,
            origin_country=origin_country,
            biological_status=biological_status,
            collecting_number=collecting_number,
        ),
        "taxon_id": checked_taxon_id,
        "donor_id": donor_id,
        "mission_id": mission_id,
        "acquisition_source": source,
        "acquisition_date": acquired.isoformat(),
        "latitude": lat,
        "longitude": lon,
        "status": "active",
        "deaccession_reason": "",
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
        accession_id = store.create_record(
            "accessions",
            values,
            "accession.create",
            "accession",
            f"number={values['number']}",
        )
    return get_accession(store, accession_id)


get_accession = make_getter("accessions", "accession", Accession)


def require_live_accession(store: Store, accession_id: int, refusal: str) -> Accession:
    """The accession, unless deaccessioned -- then refuse with ``refusal``.

    New lots, observations, quarantine cases, and processing batches
    all refuse deaccessioned material with their own wording; the
    check itself lives here once.
    """
    accession = get_accession(store, accession_id)
    if accession.status == "deaccessioned":
        raise RuleRefusedError(f"accession {accession.number} is deaccessioned {refusal}")
    return accession


def get_accession_by_number(store: Store, number: str) -> Accession:
    row = store.fetch_one(
        "SELECT * FROM accessions WHERE number = ?", (validation.require_code("number", number),)
    )
    if row is None:
        raise NotFoundError("accession", number)
    return record_from_row(Accession, row)


list_accessions = make_lister(
    "accessions",
    Accession,
    "number, id",
    {"taxon_id": None, "status": declarations.ACCESSION_STATUSES, "origin_country": "country"},
)


def set_accession_status(
    store: Store, accession_id: int, status: str, reason: str = ""
) -> Accession:
    """Quarantine/release/deaccession with the reason kept on the record."""
    target = validation.require_choice("status", status, declarations.ACCESSION_STATUSES)
    with store.transaction():
        if target == "deaccessioned":
            store.require_privileged("deaccession an accession")
        accession = get_accession(store, accession_id)
        if accession.status == "deaccessioned":
            raise RuleRefusedError(
                f"accession {accession.number} is deaccessioned and cannot change status"
            )
        validation.require_status_change("accession", accession.number, accession.status, target)
        if accession.status == "quarantine" and target == "active":
            open_cases = store.fetch_one(
                "SELECT COUNT(*) AS n FROM quarantine_cases WHERE accession_id = ?"
                " AND status IN ('open','inspection','treatment')",
                (accession_id,),
            )
            if open_cases is not None and int(open_cases["n"]):
                raise RuleRefusedError(
                    f"accession {accession.number} has {open_cases['n']} open quarantine"
                    " case(s); clear the case, not just the status"
                )
        stored_reason = accession.deaccession_reason
        if target == "deaccessioned":
            stored_reason = validation.require_reason(reason)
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
        validation.require_choice("status", status, declarations.ACCESSION_STATUSES)
        if status is not None
        else None
    )
    return store.count("accessions", "(? IS NULL OR status = ?)", (wanted, wanted))
