"""Permits and invoicing: authorisation windows, bills, payments."""

import datetime

import pytest

from conftest import TODAY, make_viability_test, merged
from sementa.distribution import (
    add_item,
    create_request,
    get_request,
    set_payment,
    transition_request,
)
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.invoices import (
    invoice_summary,
    issue_invoice,
    list_invoices,
    overdue_invoices,
    receivables_summary,
    record_payment,
    void_invoice,
)
from sementa.missions import create_mission, transition_mission
from sementa.parties import create_recipient
from sementa.permits import (
    create_permit,
    expiring_permits,
    list_permits,
    permit_summary,
    set_permit_status,
    valid_permit_for,
)
from sementa.store import Store


def permit(store: Store, code: str = "PERMIT-1", **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": code,
        "permit_type": "research",
        "issuing_authority": "Authority",
        "country": "ET",
        "issued_date": "2026-01-01",
        "expiry_date": "2026-12-31",
        "today": TODAY,
    }
    return create_permit(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def approved_request(store: Store, seeded_ids: dict[str, int]) -> int:
    make_viability_test(store, seeded_ids["lot"])
    recipient = create_recipient(
        store, code="RCP-1", name="University", recipient_type="institution", country="KE"
    )
    request = create_request(
        store,
        code="REQ-1",
        recipient_id=recipient.id,
        purpose="research",
        requested_date="2026-05-20",
        fee_per_item="12.50",
        shipping="30.00",
        today=TODAY,
    )
    add_item(store, request.id, lot_id=seeded_ids["lot"], quantity_seeds=200)
    transition_request(store, request.id, "submitted")
    transition_request(store, request.id, "approved")
    return request.id


def test_permit_lifecycle_and_expiry(store: Store) -> None:
    permit_id = permit(store, expiry_date="2026-06-20")
    assert [p.code for p in list_permits(store, status="active")] == ["PERMIT-1"]
    expiring = expiring_permits(store, within_days=30, today=TODAY)
    assert expiring[0]["days_left"] == 19
    with pytest.raises(ValidationError, match="recorded reason"):
        set_permit_status(store, permit_id, "suspended")
    suspended = set_permit_status(store, permit_id, "suspended", reason="audit pending")
    assert suspended.status == "suspended"
    assert expiring_permits(store, within_days=30, today=TODAY) == []
    set_permit_status(store, permit_id, "active")
    revoked = set_permit_status(store, permit_id, "revoked", reason="conditions breached")
    assert revoked.status == "revoked"
    with pytest.raises(RuleRefusedError, match="cannot be reinstated"):
        set_permit_status(store, permit_id, "active")
    assert permit_summary(store)["total"] == 1


def test_permit_link_rules_and_mission_gate(store: Store) -> None:
    with pytest.raises(ValidationError, match="must link its mission"):
        permit(store, permit_type="collecting")
    with pytest.raises(ValidationError, match="predates"):
        permit(store, expiry_date="2025-12-31")
    mission = create_mission(
        store,
        code="MSN-1",
        title="Survey",
        lead_collector="A. Collector",
        start_date="2026-03-01",
        end_date="2026-03-21",
        country="ET",
    )
    with pytest.raises(RuleRefusedError, match="collecting permit"):
        transition_mission(store, mission.id, "active", today=TODAY)
    permit(store, permit_type="collecting", mission_id=mission.id)
    assert valid_permit_for(store, "collecting", "mission_id", mission.id, TODAY) is not None
    assert (
        valid_permit_for(store, "collecting", "mission_id", mission.id, datetime.date(2027, 1, 1))
        is None
    )
    started = transition_mission(store, mission.id, "active", today=TODAY)
    assert started.status == "active"


def test_invoice_partial_then_full_payment(store: Store, seeded_ids: dict[str, int]) -> None:
    request_id = approved_request(store, seeded_ids)
    invoice = issue_invoice(
        store,
        code="INV-1",
        request_id=request_id,
        issued_date="2026-06-01",
        due_date="2026-07-01",
        today=TODAY,
    )
    assert invoice.amount_cents == 4250 and invoice.status == "issued"
    with pytest.raises(ConflictError, match="already has live invoice"):
        issue_invoice(
            store,
            code="INV-2",
            request_id=request_id,
            issued_date="2026-06-01",
            due_date="2026-07-01",
            today=TODAY,
        )
    with pytest.raises(RuleRefusedError, match="billed on invoice"):
        set_payment(store, request_id, "paid")
    partial = record_payment(
        store,
        invoice.id,
        paid_date="2026-06-01",
        amount="20.00",
        method="bank_transfer",
        reference="TXN-1",
        today=TODAY,
    )
    assert partial.status == "partially_paid"
    assert get_request(store, request_id).payment_status == "unpaid"
    summary = invoice_summary(store, invoice.id)
    assert summary["balance_cents"] == 2250 and summary["request_code"] == "REQ-1"
    with pytest.raises(ValidationError, match="exceeds balance"):
        record_payment(
            store, invoice.id, paid_date="2026-06-01", amount="99.00", method="card", today=TODAY
        )
    settled = record_payment(
        store, invoice.id, paid_date="2026-06-01", amount="22.50", method="card", today=TODAY
    )
    assert settled.status == "paid"
    assert get_request(store, request_id).payment_status == "paid"
    assert receivables_summary(store, today=TODAY)["outstanding_cents"] == 0


def test_invoice_void_overdue_and_receivables(store: Store, seeded_ids: dict[str, int]) -> None:
    request_id = approved_request(store, seeded_ids)
    invoice = issue_invoice(
        store,
        code="INV-1",
        request_id=request_id,
        issued_date="2026-05-01",
        due_date="2026-05-15",
        today=TODAY,
    )
    overdue = overdue_invoices(store, today=TODAY)
    assert overdue[0]["days_overdue"] == 17 and overdue[0]["balance_cents"] == 4250
    receivables = receivables_summary(store, today=TODAY)
    assert receivables["overdue_cents"] == 4250 and receivables["open_invoices"] == 1
    voided = void_invoice(store, invoice.id, reason="issued to wrong recipient")
    assert voided.status == "void"
    assert [i.code for i in list_invoices(store, status="void")] == ["INV-1"]
    replacement = issue_invoice(
        store,
        code="INV-2",
        request_id=request_id,
        issued_date="2026-06-01",
        due_date="2026-07-01",
        today=TODAY,
    )
    record_payment(
        store, replacement.id, paid_date="2026-06-01", amount="1.00", method="cash", today=TODAY
    )
    with pytest.raises(RuleRefusedError, match="has payments"):
        void_invoice(store, replacement.id, reason="duplicate")


def test_compliance_dashboard_flags_attention(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa.reports import compliance_dashboard

    clean = compliance_dashboard(store, today=TODAY)
    assert clean["checks"]["accessions_without_safety_deposit"] == 1  # type: ignore[index]
    assert clean["compliant"] is False
    permit_id = permit(store, expiry_date="2026-06-20")
    set_permit_status(store, permit_id, "suspended", reason="audit")
    dashboard = compliance_dashboard(store, today=TODAY)
    checks = dashboard["checks"]
    assert isinstance(checks, dict)
    assert checks["permits_suspended_or_revoked"] == 1
    assert checks["permits_expiring_30d"] == 0  # suspended permits do not expire-warn
    assert dashboard["overdue_balance_cents"] == 0
    assert checks["invoices_overdue"] == 0
    assert checks["certificates_expiring_30d"] == 0
    assert checks["quarantine_open_over_90d"] == 0
    attention = dashboard["attention"]
    assert isinstance(attention, list) and attention[0]["severity"] == "high"


def test_aging_buckets_and_renewal_forecast(store: Store, seeded_ids: dict[str, int]) -> None:
    from sementa.invoices import aging_buckets
    from sementa.permits import renewal_forecast

    request_id = approved_request(store, seeded_ids)
    issue_invoice(
        store,
        code="INV-OLD",
        request_id=request_id,
        issued_date="2026-01-01",
        due_date="2022-01-15",
        today=TODAY,
    )
    aging = aging_buckets(store, today=TODAY)
    bands = aging["bands"]
    assert isinstance(bands, dict)
    assert bands["over_90"]["balance_cents"] == 4250
    assert aging["total_balance_cents"] == 4250
    permit(store, code="PERMIT-A", expiry_date="2026-09-30")
    permit(store, code="PERMIT-B", expiry_date="2026-09-15")
    forecast = renewal_forecast(store, months=6, today=TODAY)
    assert forecast[0]["expiry_month"] == "2026-09"
    assert forecast[0]["permits"] == 2
