"""Shared registry mechanics for external parties (donors, recipients).

Both party kinds carry a code, a name, a type, a country, a contact
email, and one status field whose vocabulary differs. The mechanics
-- validation, unique-code enforcement, audited creation, status
changes with the old value kept in the audit detail -- live here
once; donors.py and recipients.py declare their spec and expose
their typed wrappers.
"""

from __future__ import annotations

import dataclasses
import typing

from sementa.errors import ConflictError
from sementa.records import RecordT, record_from_row
from sementa.store import Store, utc_now
from sementa.validation import (
    optional_country,
    optional_email,
    require_choice,
    require_code,
    require_text,
)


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
        "code": require_code("code", code),
        "name": require_text("name", name, max_length=160),
        spec.type_field: require_choice(spec.type_field, party_type, spec.type_choices),
        "country": optional_country("country", country),
        "contact_email": optional_email("contact_email", contact_email),
        spec.status_field: require_choice(spec.status_field, status_value, spec.status_choices),
        "created_at": utc_now(),
    }
    with store.transaction():
        store.ensure_unique_code(spec.table, str(values["code"]), spec.entity)
        party_id = store.create_record(
            spec.table, values, f"{spec.entity}.create", spec.entity, f"code={values['code']}"
        )
    return get_party(store, spec, record_type, party_id)


def get_party(store: Store, spec: PartySpec, record_type: type[RecordT], party_id: int) -> RecordT:
    return record_from_row(record_type, store.require_row(spec.entity, spec.table, party_id))


def get_party_by_code(
    store: Store, spec: PartySpec, record_type: type[RecordT], code: str
) -> RecordT:
    row = store.require_by_code(spec.entity, spec.table, require_code("code", code))
    return record_from_row(record_type, row)


def set_party_status(
    store: Store,
    spec: PartySpec,
    record_type: type[RecordT],
    party_id: int,
    status_value: str,
) -> RecordT:
    """Record a status change; the old value stays in the audit detail."""
    target = require_choice(spec.status_field, status_value, spec.status_choices)
    with store.transaction():
        party = get_party(store, spec, record_type, party_id)
        current = typing.cast(str, getattr(party, spec.status_field))
        code = typing.cast(str, dataclasses.asdict(typing.cast(typing.Any, party))["code"])
        if current == target:
            raise ConflictError(f"{spec.entity} {code} {spec.status_label}is already {target}")
        store.update_field(spec.table, spec.status_field, target, party_id)
        store.audit(spec.status_action, spec.entity, party_id, f"{current} -> {target}")
    return get_party(store, spec, record_type, party_id)
