"""Donors: institutions, people, and expeditions material came from.

The agreement status matters downstream: material under no agreement
can be conserved, but distribution rules consult this record before
anything leaves the collection. Registry mechanics are shared with
recipients via parties.py; this module declares the donor spec.
"""

from __future__ import annotations

import dataclasses

from sementa import declarations
from sementa.parties import PartySpec, create_party, get_party, get_party_by_code, set_party_status
from sementa.records import Record
from sementa.store import Store
from sementa.validation import optional_choice

SPEC = PartySpec(
    table="donors",
    entity="donor",
    type_field="donor_type",
    type_choices=declarations.DONOR_TYPES,
    status_field="agreement_status",
    status_choices=declarations.AGREEMENT_STATUSES,
    status_label="agreement ",
    status_action="donor.agreement",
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
    return create_party(
        store,
        SPEC,
        Donor,
        code=code,
        name=name,
        party_type=donor_type,
        country=country,
        contact_email=contact_email,
        status_value=agreement_status,
    )


def get_donor(store: Store, donor_id: int) -> Donor:
    return get_party(store, SPEC, Donor, donor_id)


def get_donor_by_code(store: Store, code: str) -> Donor:
    return get_party_by_code(store, SPEC, Donor, code)


def list_donors(
    store: Store, *, agreement_status: str | None = None, limit: int = 500, offset: int = 0
) -> list[Donor]:
    wanted = optional_choice("agreement_status", agreement_status, declarations.AGREEMENT_STATUSES)
    return store.list_records(
        "donors", Donor, {"agreement_status": wanted}, "code, id", limit, offset
    )


def set_agreement_status(store: Store, donor_id: int, agreement_status: str) -> Donor:
    return set_party_status(store, SPEC, Donor, donor_id, agreement_status)
