"""Shared registry mechanics for external parties (donors, recipients).

Both party kinds carry a code, a name, a type, a country, a contact
email, and one status field whose vocabulary differs. The mechanics
-- validation, unique-code enforcement, audited creation, status
changes with the old value kept in the audit detail -- live here
once; the donor and recipient specs and their typed wrappers are
declared below in this module.
"""

import dataclasses
import functools
import typing

from sementa import declarations
from sementa.errors import ConflictError, RuleRefusedError
from sementa.records import RecordT, TimestampedRecord, record_from_row
from sementa.store import Store, make_lister
from sementa.validation import field_values, require_choice, require_code


@dataclasses.dataclass(frozen=True)
class PartySpec:
    table: str
    entity: str
    type_field: str
    type_choices: tuple[str, ...]
    status_field: str
    status_choices: tuple[str, ...]
    status_label: str  # "" or e.g. "agreement ", for conflict messages
    status_action: str


def create_party(
    store: Store,
    spec: PartySpec,
    record_type: type[RecordT],
    *,
    code: str,
    name: str,
    party_type: str,
    country: str,
    contact_email: str,
    status_value: str,
) -> RecordT:
    values: dict[str, object] = {
        **field_values(
            "name:text160 country:opt-country contact_email:email",
            name=name,
            country=country,
            contact_email=contact_email,
        ),
        spec.type_field: require_choice(spec.type_field, party_type, spec.type_choices),
        spec.status_field: require_choice(spec.status_field, status_value, spec.status_choices),
    }
    party_id = store.create_coded_record(
        spec.table, code, values, spec.entity, f"{spec.entity}.create"
    )
    return get_party(store, party_id, spec=spec, record_type=record_type)


def get_party(
    store: Store, party_id: int, *, spec: PartySpec, record_type: type[RecordT]
) -> RecordT:
    return record_from_row(record_type, store.require_row(spec.entity, spec.table, party_id))


def get_party_by_code(
    store: Store, code: str, *, spec: PartySpec, record_type: type[RecordT]
) -> RecordT:
    row = store.require_by_code(spec.entity, spec.table, require_code("code", code))
    return record_from_row(record_type, row)


def set_party_status(
    store: Store,
    party_id: int,
    status_value: str,
    *,
    spec: PartySpec,
    record_type: type[RecordT],
) -> RecordT:
    """Record a status change; the old value stays in the audit detail."""
    target = require_choice(spec.status_field, status_value, spec.status_choices)
    with store.transaction():
        party = get_party(store, party_id, spec=spec, record_type=record_type)
        current = typing.cast(str, getattr(party, spec.status_field))
        code = typing.cast(str, dataclasses.asdict(typing.cast(typing.Any, party))["code"])
        if current == target:
            raise ConflictError(f"{spec.entity} {code} {spec.status_label}is already {target}")
        store.status_update(
            spec.table,
            target,
            party_id,
            spec.status_action,
            spec.entity,
            f"{current} -> {target}",
            field=spec.status_field,
        )
    return get_party(store, party_id, spec=spec, record_type=record_type)


DONOR_SPEC = PartySpec(
    table="donors",
    entity="donor",
    type_field="donor_type",
    type_choices=declarations.DONOR_TYPES,
    status_field="agreement_status",
    status_choices=declarations.AGREEMENT_STATUSES,
    status_label="agreement ",
    status_action="donor.agreement",
)


class Donor(TimestampedRecord):
    code: str
    name: str
    donor_type: str
    country: str
    contact_email: str
    agreement_status: str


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
        DONOR_SPEC,
        Donor,
        code=code,
        name=name,
        party_type=donor_type,
        country=country,
        contact_email=contact_email,
        status_value=agreement_status,
    )


get_donor = functools.partial(get_party, spec=DONOR_SPEC, record_type=Donor)


get_donor_by_code = functools.partial(get_party_by_code, spec=DONOR_SPEC, record_type=Donor)


list_donors = make_lister(
    "donors", Donor, "code, id", {"agreement_status": declarations.AGREEMENT_STATUSES}
)


set_agreement_status = functools.partial(set_party_status, spec=DONOR_SPEC, record_type=Donor)


RECIPIENT_SPEC = PartySpec(
    table="recipients",
    entity="recipient",
    type_field="recipient_type",
    type_choices=declarations.RECIPIENT_TYPES,
    status_field="status",
    status_choices=declarations.RECIPIENT_STATUSES,
    status_label="",
    status_action="recipient.status",
)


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
    return create_party(
        store,
        RECIPIENT_SPEC,
        Recipient,
        code=code,
        name=name,
        party_type=recipient_type,
        country=country,
        contact_email=contact_email,
        status_value="active",
    )


get_recipient = functools.partial(get_party, spec=RECIPIENT_SPEC, record_type=Recipient)


get_recipient_by_code = functools.partial(
    get_party_by_code, spec=RECIPIENT_SPEC, record_type=Recipient
)


def require_active_recipient(store: Store, recipient_id: int) -> Recipient:
    """The recipient, unless suspended -- distribution refuses those."""
    recipient = get_recipient(store, recipient_id)
    if recipient.status != "active":
        raise RuleRefusedError(f"recipient {recipient.code} is {recipient.status}")
    return recipient


list_recipients = make_lister(
    "recipients", Recipient, "code, id", {"status": declarations.RECIPIENT_STATUSES}
)


set_recipient_status = functools.partial(
    set_party_status, spec=RECIPIENT_SPEC, record_type=Recipient
)
