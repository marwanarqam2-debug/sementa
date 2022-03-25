"""Recipients: who material is distributed to.

A suspended recipient keeps its history but cannot receive new
approvals; suspension is the lever for MTA breaches or unpaid fees.
Registry mechanics are shared with donors via parties.py; this
module declares the recipient spec.
"""

from __future__ import annotations

import dataclasses

import sementa.parties as parties
from sementa import declarations
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.validation import optional_choice

SPEC = parties.PartySpec(
    table="recipients",
    entity="recipient",
    type_field="recipient_type",
    type_choices=declarations.RECIPIENT_TYPES,
    status_field="status",
    status_choices=declarations.RECIPIENT_STATUSES,
    status_label="",
    status_action="recipient.status",
)


@dataclasses.dataclass(frozen=True)
class Recipient(TimestampedRecord):
    code: str
    name: str
    recipient_type: str
    country: str
    contact_email: str
    status: str


def create_recipient(
    store: Store,
    *,
    code: str,
    name: str,
    recipient_type: str,
    country: str = "",
    contact_email: str = "",
) -> Recipient:
    return parties.create_party(
        store,
        SPEC,
        Recipient,
        code=code,
        name=name,
        party_type=recipient_type,
        country=country,
        contact_email=contact_email,
        status_value="active",
    )


def get_recipient(store: Store, recipient_id: int) -> Recipient:
    return parties.get_party(store, SPEC, Recipient, recipient_id)


def get_recipient_by_code(store: Store, code: str) -> Recipient:
    return parties.get_party_by_code(store, SPEC, Recipient, code)


def list_recipients(
    store: Store, *, status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Recipient]:
    wanted = optional_choice("status", status, declarations.RECIPIENT_STATUSES)
    return store.list_records(
        "recipients", Recipient, {"status": wanted}, "code, id", limit, offset
    )


def set_recipient_status(store: Store, recipient_id: int, status: str) -> Recipient:
    return parties.set_party_status(store, SPEC, Recipient, recipient_id, status)
