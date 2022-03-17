"""Quarantine lifecycle and phytosanitary certificate gates."""

import pytest

from conftest import TODAY
from sementa.accessions import get_accession, set_accession_status
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.phyto import issue_certificate, list_certificates, revoke_certificate
from sementa.quarantine import (
    case_summary,
    clear_case,
    condemn_case,
    list_cases,
    open_case,
    record_inspection,
    record_treatment,
    stale_cases,
)
from sementa.store import Store


def open_pest_case(store: Store, ids: dict[str, int], code: str = "Q-1") -> int:
    return open_case(
        store,
        code=code,
        accession_id=ids["accession"],
        lot_id=ids["lot"],
        reason="pest",
        organism="Sitophilus oryzae",
        inspector="inspector-a",
        opened_date="2026-04-01",
        today=TODAY,
    ).id


def make_request(store: Store, code: str, country: str = "") -> int:
    from sementa.distribution import create_request
    from sementa.recipients import create_recipient

    recipient = create_recipient(
        store, code=f"RCP-{code}", name="Institute", recipient_type="institution", country=country
    )
    return create_request(
        store,
        code=code,
        recipient_id=recipient.id,
        purpose="research",
        requested_date="2026-05-20",
        today=TODAY,
    ).id


def certify(store: Store, request_id: int, code: str, **overrides: object) -> object:
    fields: dict[str, object] = {
        "code": code,
        "request_id": request_id,
        "issuing_authority": "Authority",
        "issued_date": "2026-05-25",
        "expiry_date": "2026-06-25",
        "today": TODAY,
    }
    fields.update(overrides)
    return issue_certificate(store, **fields)  # type: ignore[arg-type]


def open_simple(store: Store, accession_id: int, code: str, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": code,
        "accession_id": accession_id,
        "reason": "pest",
        "inspector": "inspector-a",
        "opened_date": "2026-04-01",
        "today": TODAY,
    }
    fields.update(overrides)
    return open_case(store, **fields).id  # type: ignore[arg-type]


def inspect(store: Store, case_id: int, result: str, date: str = "2026-04-10") -> None:
    record_inspection(
        store,
        case_id,
        inspection_date=date,
        inspector="inspector-a",
        method="laboratory",
        result=result,
        today=TODAY,
    )


def test_case_quarantines_and_clearance_releases(store: Store, seeded_ids: dict[str, int]) -> None:
    case_id = open_pest_case(store, seeded_ids)
    assert get_accession(store, seeded_ids["accession"]).status == "quarantine"
    with pytest.raises(RuleRefusedError, match="open quarantine case"):
        set_accession_status(store, seeded_ids["accession"], "active")
    with pytest.raises(RuleRefusedError, match="no negative inspection"):
        clear_case(store, case_id, cleared_date="2026-04-05", today=TODAY)
    inspect(store, case_id, "positive")
    record_treatment(
        store,
        case_id,
        treatment_date="2026-04-12",
        treatment_type="fumigation",
        details="phosphine, 7 days",
        applied_by="inspector-a",
        withholding_days=14,
        today=TODAY,
    )
    # Negative inspection before treatment does not count; none exists yet.
    with pytest.raises(RuleRefusedError, match="withholding period"):
        clear_case(store, case_id, cleared_date="2026-04-20", today=TODAY)
    inspect(store, case_id, "negative", date="2026-04-27")
    cleared = clear_case(store, case_id, cleared_date="2026-04-27", today=TODAY)
    assert cleared.status == "cleared" and cleared.closed_date is not None
    assert get_accession(store, seeded_ids["accession"]).status == "active"
    summary = case_summary(store, case_id)
    assert len(summary["inspections"]) == 2 and len(summary["treatments"]) == 1  # type: ignore[arg-type]
    assert [c.code for c in list_cases(store, status="cleared")] == ["Q-1"]


def test_positive_after_negative_blocks_clearance(store: Store, seeded_ids: dict[str, int]) -> None:
    case_id = open_pest_case(store, seeded_ids)
    inspect(store, case_id, "negative")
    inspect(store, case_id, "positive", date="2026-04-15")
    with pytest.raises(RuleRefusedError, match="positive after"):
        clear_case(store, case_id, cleared_date="2026-04-16", today=TODAY)


def test_condemn_discards_lot_and_deaccessions(store: Store, seeded_ids: dict[str, int]) -> None:
    case_id = open_pest_case(store, seeded_ids)
    inspect(store, case_id, "positive")
    condemned = condemn_case(
        store, case_id, reason="untreatable infestation", closed_date="2026-04-20", today=TODAY
    )
    assert condemned.status == "condemned"
    assert get_lot(store, seeded_ids["lot"]).status == "discarded"
    accession = get_accession(store, seeded_ids["accession"])
    assert accession.status == "deaccessioned"
    assert "condemned in quarantine case Q-1" in accession.deaccession_reason
    with pytest.raises(RuleRefusedError, match="accepts no new records"):
        inspect(store, case_id, "negative", date="2026-04-21")


def test_case_guards_and_stale(store: Store, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="in the future"):
        open_case(
            store,
            code="Q-F",
            accession_id=seeded_ids["accession"],
            reason="pest",
            inspector="inspector-a",
            opened_date="2027-01-01",
            today=TODAY,
        )
    case_id = open_pest_case(store, seeded_ids)
    with pytest.raises(ValidationError, match="predates case opening"):
        inspect(store, case_id, "negative", date="2026-03-01")
    stale = stale_cases(store, older_than_days=30, today=TODAY)
    assert stale[0]["code"] == "Q-1" and stale[0]["days_open"] == 61
    assert stale_cases(store, older_than_days=90, today=TODAY) == []


def test_certificate_lifecycle(store: Store, seeded_ids: dict[str, int]) -> None:
    request_id = make_request(store, "REQ-1", country="KE")
    with pytest.raises(ValidationError, match="before issued_date"):
        certify(store, request_id, "PHYTO-X", expiry_date="2026-05-01")
    certificate = certify(store, request_id, "PHYTO-1")
    assert certificate.valid_on(TODAY)  # type: ignore[attr-defined]
    assert [c.code for c in list_certificates(store, request_id=request_id)] == ["PHYTO-1"]
    revoked = revoke_certificate(store, certificate.id, reason="issued in error")  # type: ignore[attr-defined]
    assert revoked.status == "revoked" and not revoked.valid_on(TODAY)
    with pytest.raises(RuleRefusedError, match="cannot be revoked"):
        revoke_certificate(store, certificate.id, reason="again")  # type: ignore[attr-defined]


def test_quarantine_summary_and_expiring_certificates(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    from sementa.phyto import expiring_certificates
    from sementa.reports import quarantine_summary

    case_id = open_pest_case(store, seeded_ids)
    summary = quarantine_summary(store, today=TODAY)
    assert summary["open_cases"] == 1
    assert summary["cases_by_reason"] == {"pest": 1}
    assert summary["clearance_rate_percent"] is None
    assert summary["oldest_open_case_date"] == "2026-04-01"
    inspect(store, case_id, "negative")
    clear_case(store, case_id, cleared_date="2026-04-11", today=TODAY)
    summary = quarantine_summary(store, today=TODAY)
    assert summary["clearance_rate_percent"] == 100.0
    assert summary["mean_days_to_close"] == 10.0
    assert expiring_certificates(store, within_days=14, today=TODAY) == []


def test_case_open_guards_and_future_dates(store: Store, seeded_ids: dict[str, int]) -> None:
    from conftest import make_accession

    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0002")
    with pytest.raises(ValidationError, match="belongs to accession"):
        open_simple(store, other, "Q-BAD", lot_id=seeded_ids["lot"])
    case_id = open_pest_case(store, seeded_ids)
    with pytest.raises(ValidationError, match="in the future"):
        inspect(store, case_id, "negative", date="2027-01-01")
    with pytest.raises(ValidationError, match="predates case opening"):
        record_treatment(
            store,
            case_id,
            treatment_date="2026-03-01",
            treatment_type="cleaning",
            details="sieved",
            applied_by="inspector-a",
            today=TODAY,
        )
    with pytest.raises(ValidationError, match="in the future"):
        clear_case(store, case_id, cleared_date="2027-01-01", today=TODAY)
    with pytest.raises(ValidationError, match="in the future"):
        condemn_case(store, case_id, reason="x", closed_date="2027-01-01", today=TODAY)
    condemn_case(store, case_id, reason="untreatable", closed_date="2026-04-20", today=TODAY)
    with pytest.raises(RuleRefusedError, match="deaccessioned"):
        open_simple(store, seeded_ids["accession"], "Q-2", opened_date="2026-04-21")


def test_expiring_certificate_listed(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa.phyto import expiring_certificates

    request_id = make_request(store, "REQ-9", country="KE")
    certify(store, request_id, "PHYTO-9", expiry_date="2026-06-10")
    expiring = expiring_certificates(store, within_days=14, today=TODAY)
    assert expiring[0]["code"] == "PHYTO-9" and expiring[0]["days_remaining"] == 9


def test_certificate_after_shipment_refused(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa.distribution import transition_request

    request_id = make_request(store, "REQ-8")
    transition_request(store, request_id, "cancelled")
    with pytest.raises(RuleRefusedError, match="before shipment"):
        certify(store, request_id, "PHYTO-8")
    with pytest.raises(ValidationError, match="in the future"):
        certify(store, request_id, "PHYTO-7", issued_date="2027-05-25", expiry_date="2027-06-25")
