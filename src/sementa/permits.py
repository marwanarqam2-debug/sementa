"""Permits: the legal paper trail for collecting, import, and export.

A permit is issued by an authority for a country and a window of
dates, and is linked to what it authorises: a collecting mission, an
imported accession, or an export (distribution) request. Status is
active, suspended, or revoked; expiry is derived from the dates, so
an active permit past its expiry date simply stops authorising.
Mission activation and international shipment consult this module
instead of trusting a free-text reference alone.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.missions import get_mission
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister


@dataclasses.dataclass(frozen=True)
class Permit(TimestampedRecord):
    code: str
    permit_type: str
    issuing_authority: str
    country: str
    issued_date: datetime.date
    expiry_date: datetime.date
    status: str
    mission_id: int | None
    accession_id: int | None
    request_id: int | None
    conditions: str

    def is_valid_on(self, day: datetime.date) -> bool:
        return self.status == "active" and self.issued_date <= day <= self.expiry_date


_LINK_FOR_TYPE = {"collecting": "mission_id", "import": "accession_id", "export": "request_id"}


def create_permit(
    store: Store,
    *,
    code: str,
    permit_type: str,
    issuing_authority: str,
    country: str,
    issued_date: str,
    expiry_date: str,
    mission_id: int | None = None,
    accession_id: int | None = None,
    request_id: int | None = None,
    conditions: str = "",
    today: datetime.date | None = None,
) -> Permit:
    kind = validation.require_choice("permit_type", permit_type, declarations.PERMIT_TYPES)
    issued = validation.parse_past_date("issued_date", issued_date, today)
    expiry = validation.parse_date("expiry_date", expiry_date)
    validation.require_date_order("issued_date", issued, "expiry_date", expiry)
    links = {"mission_id": mission_id, "accession_id": accession_id, "request_id": request_id}
    required_link = _LINK_FOR_TYPE.get(kind)
    if required_link is not None and links[required_link] is None:
        raise ValidationError(f"a {kind} permit must link its {required_link[:-3]}")
    values = {
        "permit_type": kind,
        "issuing_authority": validation.require_text(
            "issuing_authority", issuing_authority, max_length=200
        ),
        "country": validation.require_country("country", country),
        "issued_date": issued.isoformat(),
        "expiry_date": expiry.isoformat(),
        "status": "active",
        "conditions": validation.optional_text("conditions", conditions, max_length=500),
        **{
            name: (validation.require_int(name, value, minimum=1) if value is not None else None)
            for name, value in links.items()
        },
    }
    with store.transaction():
        if mission_id is not None:
            get_mission(store, mission_id)
        if accession_id is not None:
            get_accession(store, accession_id)
        if request_id is not None:
            store.require_row("distribution request", "distribution_requests", request_id)
        permit_id = store.create_coded_record("permits", code, values, "permit", "permit.create")
    return get_permit(store, permit_id)


get_permit = make_getter("permits", "permit", Permit)


list_permits = make_lister(
    "permits",
    Permit,
    "expiry_date, code, id",
    {"permit_type": declarations.PERMIT_TYPES, "status": declarations.PERMIT_STATUSES},
)


def set_permit_status(store: Store, permit_id: int, status: str, *, reason: str = "") -> Permit:
    target = validation.require_choice("status", status, declarations.PERMIT_STATUSES)
    note = validation.optional_text("reason", reason, max_length=300)
    if target in ("suspended", "revoked") and not note:
        raise ValidationError(f"a {target} permit needs the recorded reason")
    with store.transaction():
        permit = get_permit(store, permit_id)
        if permit.status == target:
            raise ConflictError(f"permit {permit.code} is already {target}")
        if permit.status == "revoked":
            raise RuleRefusedError(f"permit {permit.code} is revoked and cannot be reinstated")
        store.audited_update(
            "permits",
            "status",
            target,
            permit_id,
            "permit.status",
            "permit",
            f"{permit.status} -> {target} {note}".strip(),
        )
    return get_permit(store, permit_id)


def valid_permit_for(
    store: Store, permit_type: str, link_field: str, link_id: int, day: datetime.date
) -> Permit | None:
    """The permit authorising one linked record on one day, if any."""
    queries = {
        "mission_id": "SELECT * FROM permits WHERE permit_type = ? AND mission_id = ?",
        "accession_id": "SELECT * FROM permits WHERE permit_type = ? AND accession_id = ?",
        "request_id": "SELECT * FROM permits WHERE permit_type = ? AND request_id = ?",
    }
    if link_field not in queries:
        raise ValidationError(f"unknown permit link: {link_field}")
    rows = store.fetch_all(
        queries[link_field] + " AND status = 'active' AND issued_date <= ? AND expiry_date >= ?"
        " ORDER BY expiry_date, id",
        (permit_type, link_id, day.isoformat(), day.isoformat()),
    )
    if not rows:
        return None
    return record_from_row(Permit, rows[0])


def expiring_permits(
    store: Store, *, within_days: int = 30, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active permits expiring inside the window, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    effective = validation.resolve_today(today)
    horizon = effective + datetime.timedelta(days=window)
    return store.query_dicts(
        "SELECT code, permit_type, country, expiry_date,"
        " CAST(julianday(expiry_date) - julianday(?) AS INTEGER) AS days_left"
        " FROM permits WHERE status = 'active' AND expiry_date BETWEEN ? AND ?"
        " ORDER BY expiry_date, code",
        (effective.isoformat(), effective.isoformat(), horizon.isoformat()),
    )


def permit_summary(store: Store) -> dict[str, object]:
    """Permit load by type and status, for the compliance report."""
    rows = store.fetch_all(
        "SELECT permit_type, status, COUNT(*) AS n FROM permits"
        " GROUP BY permit_type, status ORDER BY permit_type, status"
    )
    by_type: dict[str, dict[str, int]] = {}
    for row in rows:
        by_type.setdefault(str(row["permit_type"]), {})[str(row["status"])] = int(row["n"])
    return {"by_type_and_status": by_type, "total": sum(sum(v.values()) for v in by_type.values())}


def renewal_forecast(
    store: Store, *, months: int = 12, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Active permits expiring month by month over the horizon.

    Renewal paperwork has lead time; grouping expiries by calendar
    month (and type) lets the compliance officer batch applications
    instead of discovering each lapse on its expiry date.
    """
    horizon_months = validation.require_int("months", months, minimum=1, maximum=60)
    effective = validation.resolve_today(today)
    horizon = effective + datetime.timedelta(days=30 * horizon_months)
    return store.query_dicts(
        "SELECT strftime('%Y-%m', expiry_date) AS expiry_month,"
        " permit_type, COUNT(*) AS permits,"
        " GROUP_CONCAT(code, ', ') AS codes"
        " FROM permits WHERE status = 'active'"
        " AND expiry_date BETWEEN ? AND ?"
        " GROUP BY expiry_month, permit_type"
        " ORDER BY expiry_month, permit_type",
        (effective.isoformat(), horizon.isoformat()),
    )
