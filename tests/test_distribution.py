import datetime

import pytest

from sementa.accessions import create_accession, set_accession_status
from sementa.chambers import create_chamber
from sementa.distribution import (
    add_item,
    create_request,
    get_request,
    list_items,
    list_requests,
    remove_item,
    request_summary,
    set_mta,
    set_payment,
    transition_request,
)
from sementa.donors import create_donor, set_agreement_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import create_lot, get_lot
from sementa.recipients import create_recipient, set_recipient_status
from sementa.store import Store
from sementa.taxa import create_taxon
from sementa.viability import record_test

TODAY = datetime.date(2026, 6, 1)


@pytest.fixture()
def seeded(store: Store) -> dict[str, int]:
    taxon = create_taxon(
        store,
        genus="Triticum",
        species="aestivum",
        family="Poaceae",
        storage_behaviour="orthodox",
    )
    donor = create_donor(
        store,
        code="DNR-1",
        name="Institute",
        donor_type="institution",
        agreement_status="signed",
    )
    accession = create_accession(
        store,
        number="ACC-0001",
        taxon_id=taxon.id,
        donor_id=donor.id,
        acquisition_date="2022-01-15",
        today=TODAY,
    )
    chamber = create_chamber(
        store,
        code="BASE-1",
        name="Base vault",
        chamber_type="base",
        temperature_c=-18.0,
        relative_humidity=15.0,
        capacity_lots=10,
    )
    lot = create_lot(
        store,
        code="LOT-1",
        accession_id=accession.id,
        chamber_id=chamber.id,
        harvest_year=2025,
        quantity_seeds=5000,
        today=TODAY,
    )
    record_test(
        store,
        lot_id=lot.id,
        test_date="2026-05-01",
        seeds_tested=200,
        normal_seedlings=184,
        analyst="lab",
        today=TODAY,
    )
    recipient = create_recipient(
        store,
        code="RCP-1",
        name="University",
        recipient_type="institution",
        country="KE",
    )
    return {
        "taxon": taxon.id,
        "donor": donor.id,
        "accession": accession.id,
        "lot": lot.id,
        "recipient": recipient.id,
    }


def make_request(store: Store, seeded: dict[str, int]) -> int:
    request = create_request(
        store,
        code="REQ-1",
        recipient_id=seeded["recipient"],
        purpose="research",
        requested_date="2026-05-20",
        fee_per_item="12.50",
        shipping="30.00",
        today=TODAY,
    )
    add_item(store, request.id, lot_id=seeded["lot"], quantity_seeds=200)
    return request.id


def test_full_distribution_lifecycle(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded)
    summary = request_summary(store, request_id)
    assert summary["total_cents"] == 4250
    assert summary["total_usd"] == "42.50"
    assert summary["total_seeds"] == 200
    transition_request(store, request_id, "submitted")
    approved = transition_request(store, request_id, "approved")
    assert approved.status == "approved"
    assert get_lot(store, seeded["lot"]).quantity_seeds == 4800
    # Cannot ship without signed MTA and settled payment.
    with pytest.raises(RuleRefusedError, match="signed MTA"):
        transition_request(store, request_id, "shipped")
    set_mta(store, request_id, reference="MTA-2026-9", status="signed")
    with pytest.raises(RuleRefusedError, match="unpaid"):
        transition_request(store, request_id, "shipped")
    set_payment(store, request_id, "paid")
    shipped = transition_request(store, request_id, "shipped", today=TODAY)
    assert shipped.shipped_date == TODAY
    received = transition_request(store, request_id, "received")
    assert received.status == "received"
    assert [r.code for r in list_requests(store, status="received")] == ["REQ-1"]


def test_cancel_approved_returns_seed(store: Store, seeded: dict[str, int]) -> None:
    request_id = make_request(store, seeded)
    transition_request(store, request_id, "submitted")
    transition_request(store, request_id, "approved")
    assert get_lot(store, seeded["lot"]).quantity_seeds == 4800
    transition_request(store, request_id, "cancelled")
    assert get_lot(store, seeded["lot"]).quantity_seeds == 5000


def test_approval_rules(store: Store, seeded: dict[str, int]) -> None:
    # Quarantined accession blocks approval.
    request_id = make_request(store, seeded)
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
    record_test(
        store,
        lot_id=seeded["lot"],
        test_date="2026-05-15",
        seeds_tested=200,
        normal_seedlings=150,
        analyst="lab",
        today=TODAY,
    )
    request_id = make_request(store, seeded)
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
    request = get_request(store, make_request(store, seeded))
    assert request.fee_per_item_cents == 1250
    assert request.shipping_cents == 3000
