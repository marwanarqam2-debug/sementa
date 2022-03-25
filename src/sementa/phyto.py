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
from sementa.errors import RuleRefusedError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister


@dataclasses.dataclass(frozen=True)
class PhytoCertificate(TimestampedRecord):
    code: str
    request_id: int
    issuing_authority: str
    issued_date: datetime.date
    expiry_date: datetime.date
    status: str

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
    issued = validation.parse_past_date("issued_date", issued_date, today)
    expiry = validation.parse_date("expiry_date", expiry_date)
    validation.require_date_order("issued_date", issued, "expiry_date", expiry)
    values = {
        "request_id": validation.require_int("request_id", request_id, minimum=1),
        "issuing_authority": validation.require_text(
            "issuing_authority", issuing_authority, max_length=160
        ),
        "issued_date": issued.isoformat(),
        "expiry_date": expiry.isoformat(),
        "status": "issued",
    }
    with store.transaction():
        request = store.require_row("distribution request", "distribution_requests", request_id)
        if request["status"] in ("shipped", "received", "rejected", "cancelled"):
            raise RuleRefusedError(
                f"request {request['code']} is {request['status']};"
                " certificates are issued before shipment"
            )
        certificate_id = store.create_coded_record(
            "phyto_certificates", code, values, "phyto certificate", "phyto.issue"
        )
    return get_certificate(store, certificate_id)


get_certificate = make_getter("phyto_certificates", "phyto certificate", PhytoCertificate)


list_certificates = make_lister(
    "phyto_certificates", PhytoCertificate, "issued_date, code, id", {"request_id": None}
)


def revoke_certificate(store: Store, certificate_id: int, *, reason: str) -> PhytoCertificate:
    note = validation.require_reason(reason)
    with store.transaction():
        certificate = get_certificate(store, certificate_id)
        if certificate.status != "issued":
            raise RuleRefusedError(
                f"certificate {certificate.code} is {certificate.status} and cannot be revoked"
            )
        store.audited_update(
            "phyto_certificates",
            "status",
            "revoked",
            certificate_id,
            "phyto.revoke",
            "phyto_certificate",
            note,
        )
    return get_certificate(store, certificate_id)


def valid_certificate_for(
    store: Store, request_id: int, day: datetime.date
) -> PhytoCertificate | None:
    """The certificate covering a shipment date, if one exists."""
    for certificate in list_certificates(store, request_id=request_id):
        if certificate.valid_on(day):
            return certificate
    return None


def expiring_certificates(
    store: Store, *, within_days: int = 14, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Issued certificates expiring soon, for shipment planning."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    effective = validation.resolve_today(today)
    horizon = (effective + datetime.timedelta(days=window)).isoformat()
    return store.query_dicts(
        "SELECT cert.code AS code, req.code AS request_code,"
        " cert.expiry_date AS expiry_date,"
        " CAST(julianday(cert.expiry_date) - julianday(?) AS INTEGER)"
        "  AS days_remaining"
        " FROM phyto_certificates AS cert"
        " JOIN distribution_requests AS req ON req.id = cert.request_id"
        " WHERE cert.status = 'issued' AND cert.expiry_date BETWEEN ? AND ?"
        " ORDER BY cert.expiry_date, cert.code",
        (effective.isoformat(), effective.isoformat(), horizon),
    )
