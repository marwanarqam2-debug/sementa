"""Partner agreements: the signed instruments behind relationships.

Donors, recipients, and partner sites each carry a coarse agreement
status on their registry row; this module records the instruments
themselves -- what kind of agreement, with whom, signed when, expiring
when, superseding what -- so expiry, renewal, and coverage are
answerable instead of inferred from a status flag. An agreement is
*live* when it is signed and its expiry (if any) has not passed;
operations that depend on an instrument (safety deposits today) ask
:func:`check_live_agreement`, which only bites once a party has
agreements on record: a party with none keeps the registry-status
behaviour it had before instruments were tracked.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, records_from_rows
from sementa.store import Store, make_getter, make_lister

# Party kind -> (table, entity label, foreign-key column). The schema
# CHECKs mirror this: exactly the named column is set.
PARTY_TABLES: dict[str, tuple[str, str, str]] = {
    "donor": ("donors", "donor", "donor_id"),
    "recipient": ("recipients", "recipient", "recipient_id"),
    "partner_site": ("partner_sites", "partner site", "partner_site_id"),
}


@dataclasses.dataclass(frozen=True)
class PartnerAgreement(TimestampedRecord):
    code: str
    party_kind: str
    donor_id: int | None
    recipient_id: int | None
    partner_site_id: int | None
    kind: str
    reference: str
    status: str
    signed_date: datetime.date | None
    expiry_date: datetime.date | None
    closed_date: datetime.date | None
    supersedes_id: int | None
    terms_summary: str
    termination_reason: str

    @property
    def party_id(self) -> int:
        """The counterparty id, whichever registry it lives in."""
        value = (self.donor_id, self.recipient_id, self.partner_site_id)
        return next(item for item in value if item is not None)

    DERIVED = ("party_id",)


def _party(store: Store, party_kind: str, party_id: int) -> tuple[str, str, str]:
    kind = validation.require_choice("party_kind", party_kind, declarations.AGREEMENT_PARTY_KINDS)
    table, entity, column = PARTY_TABLES[kind]
    store.require_row(entity, table, validation.require_int("party_id", party_id, minimum=1))
    return kind, entity, column


def _dates(
    status: str,
    signed_date: str | datetime.date | None,
    expiry_date: str | datetime.date | None,
    today: datetime.date | None,
) -> tuple[datetime.date | None, datetime.date | None]:
    signed = (
        validation.parse_past_date("signed_date", signed_date, today)
        if signed_date is not None
        else None
    )
    expiry = validation.optional_date("expiry_date", expiry_date)
    if status == "signed" and signed is None:
        raise ValidationError("a signed agreement must record its signed_date")
    if status == "draft" and signed is not None:
        raise ValidationError("a draft agreement has no signed_date; sign it instead")
    if signed is not None and expiry is not None:
        validation.require_date_order("signed_date", signed, "expiry_date", expiry)
        if expiry == signed:
            raise ValidationError("expiry_date must fall after signed_date")
    return signed, expiry


def create_agreement(
    store: Store,
    *,
    code: str,
    party_kind: str,
    party_id: int,
    kind: str,
    reference: str = "",
    status: str = "draft",
    signed_date: str | datetime.date | None = None,
    expiry_date: str | datetime.date | None = None,
    terms_summary: str = "",
    supersedes_id: int | None = None,
    today: datetime.date | None = None,
) -> PartnerAgreement:
    target = validation.require_choice("status", status, ("draft", "signed"))
    signed, expiry = _dates(target, signed_date, expiry_date, today)
    values: dict[str, object] = {
        "kind": validation.require_choice("kind", kind, declarations.AGREEMENT_KINDS),
        "reference": validation.optional_text("reference", reference, max_length=160),
        "status": target,
        "signed_date": signed.isoformat() if signed else None,
        "expiry_date": expiry.isoformat() if expiry else None,
        "closed_date": None,
        "supersedes_id": supersedes_id,
        "terms_summary": validation.optional_text("terms_summary", terms_summary, max_length=1000),
        "termination_reason": "",
        "donor_id": None,
        "recipient_id": None,
        "partner_site_id": None,
    }
    with store.transaction():
        party, _entity, column = _party(store, party_kind, party_id)
        if supersedes_id is not None:
            previous = get_agreement(store, supersedes_id)
            if (previous.party_kind, previous.party_id) != (party, party_id):
                raise ValidationError(
                    f"agreement {previous.code} is with a different party and"
                    " cannot be superseded by this one"
                )
        values["party_kind"] = party
        values[column] = party_id
        agreement_id = store.create_coded_record(
            "partner_agreements", code, values, "partner agreement", "agreement.create"
        )
    return get_agreement(store, agreement_id)


get_agreement = make_getter("partner_agreements", "partner agreement", PartnerAgreement)

list_agreements = make_lister(
    "partner_agreements",
    PartnerAgreement,
    "code, id",
    {
        "status": declarations.PARTNER_AGREEMENT_STATUSES,
        "party_kind": declarations.AGREEMENT_PARTY_KINDS,
        "kind": declarations.AGREEMENT_KINDS,
    },
)


def _transition(
    store: Store,
    agreement_id: int,
    target: str,
    *,
    action: str,
    detail: str,
    extra: dict[str, object] | None = None,
) -> PartnerAgreement:
    with store.transaction():
        agreement = get_agreement(store, agreement_id)
        validation.require_transition(
            "agreement",
            agreement.code,
            agreement.status,
            target,
            declarations.PARTNER_AGREEMENT_TRANSITIONS,
        )
        # One UPDATE for status plus its companion fields: the schema
        # CHECKs tie them together (signed needs signed_date, closed
        # states need closed_date), so no intermediate row may exist.
        fields = {"status": target, **(extra or {})}
        assignments = ", ".join(f"{field} = ?" for field in fields)
        store.execute(
            f"UPDATE partner_agreements SET {assignments} WHERE id = ?",  # noqa: S608
            [*fields.values(), agreement_id],
        )
        store.audit(action, "partner agreement", agreement_id, detail)
    return get_agreement(store, agreement_id)


def sign_agreement(
    store: Store,
    agreement_id: int,
    *,
    signed_date: str | datetime.date,
    expiry_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> PartnerAgreement:
    signed, expiry = _dates("signed", signed_date, expiry_date, today)
    # _dates refuses a signed agreement without a signed_date.
    extra: dict[str, object] = {"signed_date": signed.isoformat() if signed else None}
    if expiry is not None:
        extra["expiry_date"] = expiry.isoformat()
    return _transition(
        store,
        agreement_id,
        "signed",
        action="agreement.sign",
        detail=f"signed {signed.isoformat() if signed else '' }",
        extra=extra,
    )


def terminate_agreement(
    store: Store,
    agreement_id: int,
    *,
    reason: str,
    closed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> PartnerAgreement:
    closed = (
        validation.parse_past_date("closed_date", closed_date, today)
        if closed_date is not None
        else validation.resolve_today(today)
    )
    return _transition(
        store,
        agreement_id,
        "terminated",
        action="agreement.terminate",
        detail=validation.require_reason(reason),
        extra={
            "termination_reason": validation.require_reason(reason),
            "closed_date": closed.isoformat(),
        },
    )


def renew_agreement(
    store: Store,
    agreement_id: int,
    *,
    code: str,
    signed_date: str | datetime.date,
    expiry_date: str | datetime.date | None = None,
    reference: str = "",
    today: datetime.date | None = None,
) -> PartnerAgreement:
    """A fresh signed instrument superseding a signed/expired one.

    The predecessor stays on record (and live until its own expiry if
    it has not passed); the supersedes link is the lineage a curator
    follows, not a deletion.
    """
    previous = get_agreement(store, agreement_id)
    if previous.status not in ("signed", "expired"):
        raise RuleRefusedError(
            f"agreement {previous.code} is {previous.status}; only a signed or"
            " expired agreement can be renewed"
        )
    return create_agreement(
        store,
        code=code,
        party_kind=previous.party_kind,
        party_id=previous.party_id,
        kind=previous.kind,
        reference=reference or previous.reference,
        status="signed",
        signed_date=signed_date,
        expiry_date=expiry_date,
        terms_summary=previous.terms_summary,
        supersedes_id=previous.id,
        today=today,
    )


def expire_overdue(store: Store, *, today: datetime.date | None = None) -> list[PartnerAgreement]:
    """Close signed agreements whose expiry has passed; returns them."""
    as_of = validation.resolve_today(today)
    rows = store.fetch_all(
        "SELECT id FROM partner_agreements"
        " WHERE status = 'signed' AND expiry_date IS NOT NULL AND expiry_date < ?"
        " ORDER BY expiry_date, id",
        (as_of.isoformat(),),
    )
    expired = []
    for row in rows:
        expired.append(
            _transition(
                store,
                int(row["id"]),
                "expired",
                action="agreement.expire",
                detail=f"expiry passed before {as_of.isoformat()}",
                extra={"closed_date": as_of.isoformat()},
            )
        )
    return expired


def is_live(agreement: PartnerAgreement, today: datetime.date | None = None) -> bool:
    as_of = validation.resolve_today(today)
    return agreement.status == "signed" and (
        agreement.expiry_date is None or agreement.expiry_date >= as_of
    )


def party_agreements(store: Store, party_kind: str, party_id: int) -> list[PartnerAgreement]:
    kind, _entity, column = _party(store, party_kind, party_id)
    rows = store.fetch_all(
        f"SELECT * FROM partner_agreements WHERE party_kind = ? AND {column} = ?"  # noqa: S608
        " ORDER BY code, id",
        (kind, party_id),
    )
    return records_from_rows(PartnerAgreement, rows)


def live_agreements(
    store: Store,
    party_kind: str,
    party_id: int,
    *,
    kind: str | None = None,
    today: datetime.date | None = None,
) -> list[PartnerAgreement]:
    return [
        agreement
        for agreement in party_agreements(store, party_kind, party_id)
        if is_live(agreement, today) and (kind is None or agreement.kind == kind)
    ]


def check_live_agreement(
    store: Store,
    party_kind: str,
    party_id: int,
    *,
    kind: str,
    today: datetime.date | None = None,
) -> None:
    """Refuse when tracked instruments exist but none is live.

    A party with no agreements of this kind on record is untouched
    (registry status still governs); once instruments are tracked,
    an expired or terminated one must not silently keep authorising
    work.
    """
    tracked = [
        agreement
        for agreement in party_agreements(store, party_kind, party_id)
        if agreement.kind == kind
    ]
    if tracked and not any(is_live(agreement, today) for agreement in tracked):
        codes = ", ".join(agreement.code for agreement in tracked)
        raise RuleRefusedError(
            f"no live {kind} agreement for {party_kind} {party_id}"
            f" (on record: {codes}); renew or sign one first"
        )


def expiring_agreements(
    store: Store,
    *,
    within_days: int = 90,
    today: datetime.date | None = None,
) -> list[dict[str, object]]:
    """Signed agreements expiring inside the window, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon = as_of + datetime.timedelta(days=window)
    rows = store.query_dicts(
        "SELECT code, party_kind, kind, expiry_date,"
        " CAST(julianday(expiry_date) - julianday(?) AS INTEGER) AS days_remaining"
        " FROM partner_agreements"
        " WHERE status = 'signed' AND expiry_date IS NOT NULL"
        " AND expiry_date >= ? AND expiry_date <= ?"
        " ORDER BY expiry_date, code",
        (as_of.isoformat(), as_of.isoformat(), horizon.isoformat()),
    )
    return rows


def agreement_coverage(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Parties with no live agreement of any kind, per registry."""
    as_of = validation.resolve_today(today)
    uncovered: dict[str, list[dict[str, object]]] = {}
    for party_kind, (table, _entity, column) in PARTY_TABLES.items():
        uncovered[party_kind] = store.query_dicts(
            f"SELECT p.id AS party_id, p.code, p.name FROM {table} p"  # noqa: S608
            " WHERE NOT EXISTS (SELECT 1 FROM partner_agreements a"
            f" WHERE a.party_kind = ? AND a.{column} = p.id"
            " AND a.status = 'signed'"
            " AND (a.expiry_date IS NULL OR a.expiry_date >= ?))"
            " ORDER BY p.code",
            (party_kind, as_of.isoformat()),
        )
    return {
        "as_of": as_of.isoformat(),
        "uncovered": uncovered,
        "uncovered_total": sum(len(rows) for rows in uncovered.values()),
    }


def agreement_dashboard(
    store: Store,
    *,
    within_days: int = 90,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Counts by status/kind plus expiry and coverage attention."""
    by_status = {
        str(row["status"]): int(str(row["n"]))
        for row in store.query_dicts(
            "SELECT status, COUNT(*) AS n FROM partner_agreements GROUP BY status"
        )
    }
    by_kind = {
        str(row["kind"]): int(str(row["n"]))
        for row in store.query_dicts(
            "SELECT kind, COUNT(*) AS n FROM partner_agreements"
            " WHERE status = 'signed' GROUP BY kind"
        )
    }
    expiring = expiring_agreements(store, within_days=within_days, today=today)
    coverage = agreement_coverage(store, today=today)
    attention: list[str] = []
    if expiring:
        attention.append(f"{len(expiring)} agreement(s) expiring within {within_days} days")
    if coverage["uncovered_total"]:
        attention.append(f"{coverage['uncovered_total']} party(ies) without a live agreement")
    return {
        "by_status": by_status,
        "live_by_kind": by_kind,
        "expiring": expiring,
        "coverage": coverage,
        "attention": attention,
        "healthy": not attention,
    }
