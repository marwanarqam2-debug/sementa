import datetime

import pytest

from conftest import make_request, make_viability_test
from sementa.accessions import set_accession_status
from sementa.distribution import (
    add_item,
    create_request,
    get_request,
    get_request_by_code,
    list_items,
    list_requests,
    remove_item,
    request_summary,
    set_mta,
    set_payment,
    transition_request,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import create_lot, discard_lot, get_lot
from sementa.parties import create_recipient, set_agreement_status, set_recipient_status
from sementa.permits import create_permit
from sementa.phyto import issue_certificate
from sementa.seed_health import record_health_test
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


@pytest.fixture()
def seeded(store: Store, seeded_ids: dict[str, int]) -> dict[str, int]:
    make_viability_test(store, seeded_ids["lot"])
    recipient = create_recipient(
        store, code="RCP-1", name="University", recipient_type="institution", country="KE"
    )
    return {**seeded_ids, "recipient": recipient.id}


def approve(store: Store, request_id: int) -> None:
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "approved")


def certify(store: Store, request_id: int) -> None:
    issue_certificate(
        store,
        code=f"PHYTO-{request_id}",
        request_id=request_id,
        issuing_authority="Plant Health Authority",
        issued_date="2026-05-25",
        expiry_date="2026-06-25",
        today=TODAY,
    )
    create_permit(
        store,
        code=f"EXPORT-{request_id}",
        permit_type="export",
        issuing_authority="Ministry of Agriculture",
        country="KE",
        issued_date="2026-05-20",
        expiry_date="2026-12-31",
        request_id=request_id,
        today=TODAY,
    )


def test_full_distribution_lifecycle(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    summary = request_summary(store, request_id)
    assert summary["total_cents"] == 4250
    assert summary["total_usd"] == "42.50"
    assert summary["total_seeds"] == 200
    approve(store, request_id)
    approved = get_request(store, request_id)
    assert approved.status == "approved"
    assert get_lot(store, seeded["lot"]).quantity_seeds == 4800
    # Cannot ship without signed MTA and settled payment.
    with pytest.raises(RuleRefusedError, match="signed MTA"):
        transition_request(store, request_id, "shipped")
    set_mta(store, request_id, reference="MTA-2026-9", status="signed")
    with pytest.raises(RuleRefusedError, match="unpaid"):
        transition_request(store, request_id, "shipped")
    set_payment(store, request_id, "paid")
    certify(store, request_id)
    shipped = transition_request(store, request_id, "shipped", today=TODAY)
    assert shipped.shipped_date == TODAY
    received = transition_request(store, request_id, "received")
    assert received.status == "received"
    assert [r.code for r in list_requests(store, status="received")] == ["REQ-1"]


def test_cancel_approved_returns_seed(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    approve(store, request_id)
    assert get_lot(store, seeded["lot"]).quantity_seeds == 4800
    transition_request(store, request_id, "cancelled")
    assert get_lot(store, seeded["lot"]).quantity_seeds == 5000


def test_approval_rules(store: Store, seeded: dict[str, int]) -> None:
    # Quarantined accession blocks approval.
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    transition_request(store, request_id, "submitted")
    set_accession_status(store, seeded["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="quarantine"):
        transition_request(store, request_id, "approved")
    set_accession_status(store, seeded["accession"], "active")
    # Expired donor agreement blocks approval.
    set_agreement_status(store, seeded["donor"], "expired")
    with pytest.raises(RuleRefusedError, match="expired"):
        transition_request(store, request_id, "approved")
    set_agreement_status(store, seeded["donor"], "signed")
    # Suspended recipient blocks approval.
    set_recipient_status(store, seeded["recipient"], "suspended")
    with pytest.raises(RuleRefusedError, match="suspended"):
        transition_request(store, request_id, "approved")


def test_viability_floor_and_waiver(store: Store, seeded: dict[str, int]) -> None:
    make_viability_test(store, seeded["lot"], test_date="2026-05-15", normal_seedlings=150)
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    transition_request(store, request_id, "submitted")
    with pytest.raises(RuleRefusedError, match="below"):
        transition_request(store, request_id, "approved")
    approved = transition_request(
        store, request_id, "approved", waiver_reason="only surviving sample"
    )
    assert approved.waiver_reason == "only surviving sample"


def test_draft_item_rules(store: Store, seeded: dict[str, int]) -> None:
    request = create_request(
        store,
        code="REQ-1",
        recipient_id=seeded["recipient"],
        purpose="research",
        requested_date="2026-05-20",
        today=TODAY,
    )
    with pytest.raises(RuleRefusedError, match="no items"):
        transition_request(store, request.id, "submitted")
    item = add_item(store, request.id, lot_id=seeded["lot"], quantity_seeds=100)
    with pytest.raises(ConflictError, match="already on request"):
        add_item(store, request.id, lot_id=seeded["lot"], quantity_seeds=50)
    with pytest.raises(ValidationError, match="exceeds lot"):
        other = create_request(
            store,
            code="REQ-2",
            recipient_id=seeded["recipient"],
            purpose="research",
            requested_date="2026-05-20",
            today=TODAY,
        )
        add_item(store, other.id, lot_id=seeded["lot"], quantity_seeds=99999)
    remove_item(store, request.id, item.id)
    assert list_items(store, request.id) == []
    add_item(store, request.id, lot_id=seeded["lot"], quantity_seeds=100)
    transition_request(store, request.id, "submitted")
    with pytest.raises(RuleRefusedError, match="only in draft"):
        add_item(store, request.id, lot_id=seeded["lot"], quantity_seeds=10)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        transition_request(store, request.id, "shipped")


def test_fee_parsing_is_exact_cents(store: Store, seeded: dict[str, int]) -> None:
    with pytest.raises(ValidationError, match="fractional cents"):
        create_request(
            store,
            code="REQ-9",
            recipient_id=seeded["recipient"],
            purpose="research",
            requested_date="2026-05-20",
            fee_per_item="1.005",
            today=TODAY,
        )
    request = get_request(store, make_request(store, seeded["recipient"], seeded["lot"]))
    assert request.fee_per_item_cents == 1250
    assert request.shipping_cents == 3000


def test_recipient_registry(store: Store) -> None:
    from sementa.errors import NotFoundError
    from sementa.parties import (
        create_recipient,
        get_recipient_by_code,
        list_recipients,
        set_recipient_status,
    )

    recipient = create_recipient(
        store,
        code="RCP-9",
        name="Seed Network",
        recipient_type="farmer_organisation",
        country="UG",
        contact_email="seed@example.org",
    )
    assert get_recipient_by_code(store, "RCP-9").id == recipient.id
    with pytest.raises(ConflictError, match="already exists"):
        create_recipient(store, code="RCP-9", name="Again", recipient_type="institution")
    with pytest.raises(NotFoundError):
        get_recipient_by_code(store, "RCP-404")
    suspended = set_recipient_status(store, recipient.id, "suspended")
    assert suspended.status == "suspended"
    with pytest.raises(ConflictError, match="already suspended"):
        set_recipient_status(store, recipient.id, "suspended")
    assert [r.code for r in list_recipients(store, status="suspended")] == ["RCP-9"]
    # A suspended recipient cannot open new requests.
    with pytest.raises(RuleRefusedError, match="suspended"):
        create_request(
            store,
            code="REQ-9",
            recipient_id=recipient.id,
            purpose="research",
            requested_date="2026-05-20",
            today=TODAY,
        )


def test_untested_lot_needs_waiver(store: Store, seeded: dict[str, int]) -> None:
    lot = create_lot(
        store,
        code="LOT-2",
        accession_id=seeded["accession"],
        harvest_year=2025,
        quantity_seeds=1000,
        today=TODAY,
    )
    request = create_request(
        store,
        code="REQ-2",
        recipient_id=seeded["recipient"],
        purpose="conservation",
        requested_date="2026-05-20",
        today=TODAY,
    )
    add_item(store, request.id, lot_id=lot.id, quantity_seeds=100)
    transition_request(store, request.id, "submitted")
    with pytest.raises(RuleRefusedError, match="no viability test"):
        transition_request(store, request.id, "approved")
    approved = transition_request(
        store, request.id, "approved", waiver_reason="emergency safety duplication"
    )
    assert approved.status == "approved"


def test_mta_and_payment_edges(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    with pytest.raises(ValidationError, match="needs its reference"):
        set_mta(store, request_id, reference="", status="signed")
    with pytest.raises(ConflictError, match="already unpaid"):
        set_payment(store, request_id, "unpaid")
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "rejected")
    with pytest.raises(RuleRefusedError, match="MTA is frozen"):
        set_mta(store, request_id, reference="MTA-1", status="signed")


def test_remove_item_from_wrong_request(store: Store, seeded: dict[str, int]) -> None:
    from sementa.errors import NotFoundError

    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    item = list_items(store, request_id)[0]
    other = get_request(store, make_request(store, seeded["recipient"], None, "REQ-3"))
    with pytest.raises(NotFoundError):
        remove_item(store, other.id, item.id)


def test_payment_frozen_on_terminal_requests(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    assert get_request_by_code(store, "REQ-1").id == request_id
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "rejected")
    with pytest.raises(RuleRefusedError, match="payment is frozen"):
        set_payment(store, request_id, "paid")
    cancelled_id = make_request(store, seeded["recipient"], None, "REQ-9")
    transition_request(store, cancelled_id, "cancelled")
    with pytest.raises(RuleRefusedError, match="payment is frozen"):
        set_payment(store, cancelled_id, "waived")


def test_cancel_refused_when_lot_discarded_after_approval(
    store: Store, seeded: dict[str, int]
) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    approve(store, request_id)
    discard_lot(store, seeded["lot"], reason="mould found in store")
    with pytest.raises(RuleRefusedError, match="discarded"):
        transition_request(store, request_id, "cancelled")
    # Refusal is atomic: request stays approved, lot stays discarded
    # with its post-approval quantity, never resurrected stock.
    assert get_request(store, request_id).status == "approved"
    lot = get_lot(store, seeded["lot"])
    assert lot.status == "discarded" and lot.quantity_seeds == 4800


def test_payment_frozen_after_shipment(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    approve(store, request_id)
    set_mta(store, request_id, reference="MTA-7", status="signed")
    set_payment(store, request_id, "paid")
    certify(store, request_id)
    transition_request(store, request_id, "shipped", today=TODAY)
    with pytest.raises(RuleRefusedError, match="payment is frozen"):
        set_payment(store, request_id, "unpaid")


def test_positive_health_test_blocks_approval_even_with_waiver(
    store: Store, seeded: dict[str, int]
) -> None:
    record_health_test(
        store,
        lot_id=seeded["lot"],
        test_date="2026-05-15",
        organism="Fusarium oxysporum",
        method="blotter",
        seeds_tested=400,
        infected_seeds=8,
        analyst="lab",
        today=TODAY,
    )
    request_id = make_request(store, seeded["recipient"], seeded["lot"])
    transition_request(store, request_id, "submitted")
    with pytest.raises(RuleRefusedError, match="blocked for distribution"):
        transition_request(store, request_id, "approved", waiver_reason="urgent")
    # A newer negative test supersedes the positive and unblocks.
    record_health_test(
        store,
        lot_id=seeded["lot"],
        test_date="2026-05-25",
        organism="Fusarium oxysporum",
        method="agar",
        seeds_tested=400,
        infected_seeds=0,
        analyst="lab",
        today=TODAY,
    )
    assert transition_request(store, request_id, "approved").status == "approved"
