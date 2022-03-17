"""Phytosanitary certificates for international distribution.

A certificate is issued against one distribution request by an
external authority and covers a date window; shipment to a recipient
with a country on record requires a certificate valid on the
shipment date (enforced in distribution.transition_request).
Revocation is recorded, never a delete, so a shipment refused for a
revoked certificate can be explained from the audit trail.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import Record
from sementa.store import Store, utc_now


@dataclasses.dataclass(frozen=True)
class PhytoCertificate(Record):
    code: str
    request_id: int
    issuing_authority: str
    issued_date: datetime.date
    expiry_date: datetime.date
    status: str
    created_at: str

    def valid_on(self, day: datetime.date) -> bool:
        return self.status == "issued" and self.issued_date <= day <= self.expiry_date


def issue_certificate(
    store: Store,
    *,
    code: str,
    request_id: int,
    issuing_authority: str,
    issued_date: str,
    expiry_date: str,
    today: datetime.date | None = None,
) -> PhytoCertificate:
    issued = validation.parse_date("issued_date", issued_date)
    expiry = validation.parse_date("expiry_date", expiry_date)
    if expiry < issued:
        raise ValidationError(f"expiry_date {expiry} is before issued_date {issued}")
    if issued > validation.resolve_today(today):
        raise ValidationError(f"issued_date {issued} is in the future")
    values = {
        "code": validation.require_code("code", code),
        "request_id": validation.require_int("request_id", request_id, minimum=1),
        "issuing_authority": validation.require_text(
            "issuing_authority", issuing_authority, max_length=160
        ),
        "issued_date": issued.isoformat(),
        "expiry_date": expiry.isoformat(),
        "status": "issued",
        "created_at": utc_now(),
    }
    with store.transaction():
        request = store.require_row("distribution request", "distribution_requests", request_id)
        if request["status"] in ("shipped", "received", "rejected", "cancelled"):
            raise RuleRefusedError(
                f"request {request['code']} is {request['status']};"
                " certificates are issued before shipment"
            )
        certificate_id = store.create_coded_record(
            "phyto_certificates", values, "phyto certificate", "phyto.issue"
        )
    return get_certificate(store, certificate_id)


def get_certificate(store: Store, certificate_id: int) -> PhytoCertificate:
    return store.record("phyto_certificates", "phyto certificate", PhytoCertificate, certificate_id)


def list_certificates(
    store: Store,
    *,
    request_id: int | None = None,
    limit: int = 500,
    offset: int = 0,
) -> list[PhytoCertificate]:
    return store.list_records(
        "phyto_certificates",
        PhytoCertificate,
        {"request_id": request_id},
        "issued_date, code, id",
        limit,
        offset,
    )


def revoke_certificate(store: Store, certificate_id: int, *, reason: str) -> PhytoCertificate:
    note = validation.require_text("reason", reason, max_length=300)
    with store.transaction():
        certificate = get_certificate(store, certificate_id)
        if certificate.status != "issued":
            raise RuleRefusedError(
                f"certificate {certificate.code} is {certificate.status} and cannot be revoked"
            )
        store.update_field("phyto_certificates", "status", "revoked", certificate_id)
        store.audit("phyto.revoke", "phyto_certificate", certificate_id, note)
    return get_certificate(store, certificate_id)


def valid_certificate_for(
    store: Store,
    request_id: int,
    day: datetime.date,
) -> PhytoCertificate | None:
    """The certificate covering a shipment date, if one exists."""
    for certificate in list_certificates(store, request_id=request_id):
        if certificate.valid_on(day):
            return certificate
    return None


def expiring_certificates(
    store: Store,
    *,
    within_days: int = 14,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Issued certificates expiring soon, for shipment planning."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    effective = validation.resolve_today(today)
    horizon = (effective + datetime.timedelta(days=window)).isoformat()
    rows = store.fetch_all(
        "SELECT cert.code AS code, req.code AS request_code, cert.expiry_date AS expiry_date"
        " FROM phyto_certificates AS cert"
        " JOIN distribution_requests AS req ON req.id = cert.request_id"
        " WHERE cert.status = 'issued' AND cert.expiry_date BETWEEN ? AND ?"
        " ORDER BY cert.expiry_date, cert.code",
        (effective.isoformat(), horizon),
    )
    return [
        {
            "code": str(row["code"]),
            "request_code": str(row["request_code"]),
            "expiry_date": str(row["expiry_date"]),
            "days_remaining": (
                datetime.date.fromisoformat(str(row["expiry_date"])) - effective
            ).days,
        }
        for row in rows
    ]
