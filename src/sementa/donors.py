"""Donors: institutions, people, and expeditions material came from.

The agreement status matters downstream: material under no agreement
can be conserved, but distribution rules consult this record before
anything leaves the collection.
"""

from __future__ import annotations

import dataclasses
import re
import sqlite3

from sementa import declarations
from sementa.errors import ConflictError, NotFoundError, ValidationError
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_country,
    optional_text,
    require_choice,
    require_code,
    require_text,
)

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclasses.dataclass(frozen=True)
class Donor:
    id: int
    code: str
    name: str
    donor_type: str
    country: str
    contact_email: str
    agreement_status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return dataclasses.asdict(self)


def _from_row(row: sqlite3.Row) -> Donor:
    return Donor(
        id=int(row["id"]),
        code=str(row["code"]),
        name=str(row["name"]),
        donor_type=str(row["donor_type"]),
        country=str(row["country"]),
        contact_email=str(row["contact_email"]),
        agreement_status=str(row["agreement_status"]),
        created_at=str(row["created_at"]),
    )


def _validate_email(value: str) -> str:
    email = optional_text("contact_email", value, max_length=160)
    if email and not _EMAIL_PATTERN.match(email):
        raise ValidationError(f"contact_email is not an email address: {email!r}")
    return email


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
        "contact_email": _validate_email(contact_email),
        "agreement_status": require_choice(
            "agreement_status", agreement_status, declarations.AGREEMENT_STATUSES
        ),
        "created_at": utc_now(),
    }
    with store.transaction():
        duplicate = store.fetch_one("SELECT id FROM donors WHERE code = ?", (values["code"],))
        if duplicate is not None:
            raise ConflictError(f"donor code already exists: {values['code']}")
        donor_id = store.insert("donors", values)
        store.audit("donor.create", "donor", donor_id, f"code={values['code']}")
    return get_donor(store, donor_id)


def get_donor(store: Store, donor_id: int) -> Donor:
    return _from_row(store.require_row("donor", "donors", donor_id))


def get_donor_by_code(store: Store, code: str) -> Donor:
    row = store.fetch_one("SELECT * FROM donors WHERE code = ?", (require_code("code", code),))
    if row is None:
        raise NotFoundError("donor", code)
    return _from_row(row)


def list_donors(
    store: Store, *, agreement_status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Donor]:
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
    return [_from_row(row) for row in rows]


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
