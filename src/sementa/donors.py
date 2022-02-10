"""Donors: institutions, people, and expeditions material came from.

The agreement status matters downstream: material under no agreement
can be conserved, but distribution rules consult this record before
anything leaves the collection.
"""

from __future__ import annotations

import dataclasses

from sementa import declarations
from sementa.errors import ConflictError
from sementa.records import Record, record_from_row, records_from_rows
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_country,
    optional_email,
    require_choice,
    require_code,
    require_pagination,
    require_text,
)


@dataclasses.dataclass(frozen=True)
class Donor(Record):
    id: int
    code: str
    name: str
    donor_type: str
    country: str
    contact_email: str
    agreement_status: str
    created_at: str


def create_donor(
    store: Store,
    *,
    code: str,
    name: str,
    donor_type: str,
    country: str = "",
    contact_email: str = "",
    agreement_status: str = "none",
) -> Donor:
    values = {
        "code": require_code("code", code),
        "name": require_text("name", name, max_length=160),
        "donor_type": require_choice("donor_type", donor_type, declarations.DONOR_TYPES),
        "country": optional_country("country", country),
        "contact_email": optional_email("contact_email", contact_email),
        "agreement_status": require_choice(
            "agreement_status", agreement_status, declarations.AGREEMENT_STATUSES
        ),
        "created_at": utc_now(),
    }
    with store.transaction():
        store.ensure_unique_code("donors", str(values["code"]), "donor")
        donor_id = store.create_record(
            "donors", values, "donor.create", "donor", f"code={values['code']}"
        )
    return get_donor(store, donor_id)


def get_donor(store: Store, donor_id: int) -> Donor:
    return record_from_row(Donor, store.require_row("donor", "donors", donor_id))


def get_donor_by_code(store: Store, code: str) -> Donor:
    row = store.require_by_code("donor", "donors", require_code("code", code))
    return record_from_row(Donor, row)


def list_donors(
    store: Store, *, agreement_status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Donor]:
    limit, offset = require_pagination(limit, offset)
    status = (
        require_choice("agreement_status", agreement_status, declarations.AGREEMENT_STATUSES)
        if agreement_status is not None
        else None
    )
    rows = store.fetch_all(
        "SELECT * FROM donors WHERE (? IS NULL OR agreement_status = ?)"
        " ORDER BY code, id LIMIT ? OFFSET ?",
        (status, status, limit, offset),
    )
    return records_from_rows(Donor, rows)


def set_agreement_status(store: Store, donor_id: int, agreement_status: str) -> Donor:
    """Record an agreement change; the old value stays in the audit detail."""
    status = require_choice("agreement_status", agreement_status, declarations.AGREEMENT_STATUSES)
    with store.transaction():
        donor = get_donor(store, donor_id)
        if donor.agreement_status == status:
            raise ConflictError(f"donor {donor.code} agreement is already {status}")
        store.execute("UPDATE donors SET agreement_status = ? WHERE id = ?", (status, donor_id))
        store.audit(
            "donor.agreement",
            "donor",
            donor_id,
            f"{donor.agreement_status} -> {status}",
        )
    return get_donor(store, donor_id)
