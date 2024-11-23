import datetime

import pytest

from conftest import approve_request, certify_request, make_request
from sementa.accessions import set_accession_status
from sementa.distribution import (
    get_request,
    list_requests,
    request_summary,
    set_mta,
    set_payment,
    transition_request,
)
from sementa.errors import RuleRefusedError
from sementa.lots import get_lot
from sementa.parties import set_agreement_status, set_recipient_status
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def test_full_distribution_lifecycle(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_request(store, stocked["recipient"], stocked["lot"])
    summary = request_summary(store, request_id)
    assert summary["total_cents"] == 4250
    assert summary["total_usd"] == "42.50"
    assert summary["total_seeds"] == 200
    approve_request(store, request_id)
    approved = get_request(store, request_id)
    assert approved.status == "approved"
    assert get_lot(store, stocked["lot"]).quantity_seeds == 4800
    # Cannot ship without signed MTA and settled payment.
    with pytest.raises(RuleRefusedError, match="signed MTA"):
        transition_request(store, request_id, "shipped")
    set_mta(store, request_id, reference="MTA-2026-9", status="signed")
    with pytest.raises(RuleRefusedError, match="unpaid"):
        transition_request(store, request_id, "shipped")
    set_payment(store, request_id, "paid")
    certify_request(store, request_id)
    shipped = transition_request(store, request_id, "shipped")
    assert shipped.shipped_date == TODAY
    received = transition_request(store, request_id, "received")
    assert received.status == "received"
    assert [r.code for r in list_requests(store, status="received")] == ["REQ-1"]


def test_cancel_approved_returns_seed(store: Store, stocked: dict[str, int]) -> None:
    request_id = make_request(store, stocked["recipient"], stocked["lot"])
    approve_request(store, request_id)
    assert get_lot(store, stocked["lot"]).quantity_seeds == 4800
    transition_request(store, request_id, "cancelled")
    assert get_lot(store, stocked["lot"]).quantity_seeds == 5000


def test_approval_rules(store: Store, stocked: dict[str, int]) -> None:
    # Quarantined accession blocks approval.
    request_id = make_request(store, stocked["recipient"], stocked["lot"])
    transition_request(store, request_id, "submitted")
    set_accession_status(store, stocked["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="quarantine"):
        transition_request(store, request_id, "approved")
    set_accession_status(store, stocked["accession"], "active")
    # Expired donor agreement blocks approval.
    set_agreement_status(store, stocked["donor"], "expired")
    with pytest.raises(RuleRefusedError, match="expired"):
        transition_request(store, request_id, "approved")
    set_agreement_status(store, stocked["donor"], "signed")
    # Suspended recipient blocks approval.
    set_recipient_status(store, stocked["recipient"], "suspended")
    with pytest.raises(RuleRefusedError, match="suspended"):
        transition_request(store, request_id, "approved")
