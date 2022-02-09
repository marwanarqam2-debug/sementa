"""Recipients: who material is distributed to.

A suspended recipient keeps its history but cannot receive new
approvals; suspension is the lever for MTA breaches or unpaid fees.
"""

from __future__ import annotations

import dataclasses

from sementa import declarations
from sementa.errors import ConflictError, NotFoundError
from sementa.records import record_from_row, records_from_rows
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
class Recipient:
    id: int
    code: str
    name: str
    recipient_type: str
    country: str
    contact_email: str
    status: str
    created_at: str

    def as_dict(self) -> dict[str, object]:
        return dataclasses.asdict(self)


def create_recipient(
    store: Store,
    *,
    code: str,
    name: str,
    recipient_type: str,
    country: str = "",
    contact_email: str = "",
) -> Recipient:
    values = {
        "code": require_code("code", code),
        "name": require_text("name", name, max_length=160),
        "recipient_type": require_choice(
            "recipient_type", recipient_type, declarations.RECIPIENT_TYPES
        ),
        "country": optional_country("country", country),
        "contact_email": optional_email("contact_email", contact_email),
        "status": "active",
        "created_at": utc_now(),
    }
    with store.transaction():
        duplicate = store.fetch_one("SELECT id FROM recipients WHERE code = ?", (values["code"],))
        if duplicate is not None:
            raise ConflictError(f"recipient code already exists: {values['code']}")
        recipient_id = store.insert("recipients", values)
        store.audit("recipient.create", "recipient", recipient_id, f"code={values['code']}")
    return get_recipient(store, recipient_id)


def get_recipient(store: Store, recipient_id: int) -> Recipient:
    return record_from_row(Recipient, store.require_row("recipient", "recipients", recipient_id))


def get_recipient_by_code(store: Store, code: str) -> Recipient:
    row = store.fetch_one("SELECT * FROM recipients WHERE code = ?", (require_code("code", code),))
    if row is None:
        raise NotFoundError("recipient", code)
    return record_from_row(Recipient, row)


def list_recipients(
    store: Store, *, status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Recipient]:
    limit, offset = require_pagination(limit, offset)
    wanted = (
        require_choice("status", status, declarations.RECIPIENT_STATUSES)
        if status is not None
        else None
    )
    rows = store.fetch_all(
        "SELECT * FROM recipients WHERE (? IS NULL OR status = ?)"
        " ORDER BY code, id LIMIT ? OFFSET ?",
        (wanted, wanted, limit, offset),
    )
    return records_from_rows(Recipient, rows)


def set_recipient_status(store: Store, recipient_id: int, status: str) -> Recipient:
    target = require_choice("status", status, declarations.RECIPIENT_STATUSES)
    with store.transaction():
        recipient = get_recipient(store, recipient_id)
        if recipient.status == target:
            raise ConflictError(f"recipient {recipient.code} is already {target}")
        store.execute("UPDATE recipients SET status = ? WHERE id = ?", (target, recipient_id))
        store.audit(
            "recipient.status", "recipient", recipient_id, f"{recipient.status} -> {target}"
        )
    return get_recipient(store, recipient_id)
