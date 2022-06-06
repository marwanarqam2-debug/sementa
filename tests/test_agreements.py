"""Partner agreements: lifecycle, expiry, coverage, safety gate."""

import datetime
import pathlib

import pytest

from conftest import TODAY, make_donor, run, run_json, run_ok
from sementa import agreements, safety
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.parties import create_recipient
from sementa.store import Store


def make_agreement(store: Store, donor_id: int, **overrides: object) -> int:
    fields: dict[str, object] = {
        "code": "AGR-1",
        "party_kind": "donor",
        "party_id": donor_id,
        "kind": "material_transfer",
        "today": TODAY,
    }
    fields.update(overrides)
    return agreements.create_agreement(store, **fields).id  # type: ignore[arg-type]


def signed_agreement(store: Store, donor_id: int, **overrides: object) -> int:
    fields: dict[str, object] = {
        "status": "signed",
        "signed_date": "2026-01-01",
        "expiry_date": "2027-01-01",
    }
    fields.update(overrides)
    return make_agreement(store, donor_id, **fields)


def test_create_draft_sign_and_party_views(store: Store) -> None:
    donor_id = make_donor(store)
    agreement_id = make_agreement(store, donor_id, reference="REF-9", terms_summary="SMTA")
    draft = agreements.get_agreement(store, agreement_id)
    assert draft.status == "draft" and draft.party_id == donor_id
    assert draft.as_dict()["party_id"] == donor_id
    signed = agreements.sign_agreement(
        store, agreement_id, signed_date="2026-05-01", expiry_date="2028-05-01", today=TODAY
    )
    assert signed.status == "signed" and agreements.is_live(signed, TODAY)
    assert [row.id for row in agreements.party_agreements(store, "donor", donor_id)] == [
        agreement_id
    ]
    assert agreements.live_agreements(
        store, "donor", donor_id, kind="material_transfer", today=TODAY
    )
    assert agreements.list_agreements(store, status="signed")[0].id == agreement_id
    with pytest.raises(RuleRefusedError):
        agreements.sign_agreement(store, agreement_id, signed_date="2026-05-02", today=TODAY)


@pytest.mark.parametrize(
    "overrides",
    [
        {"status": "signed"},
        {"signed_date": "2026-01-01"},
        {"status": "signed", "signed_date": "2026-07-01"},
        {"status": "signed", "signed_date": "2026-01-01", "expiry_date": "2026-01-01"},
        {"status": "signed", "signed_date": "2026-01-01", "expiry_date": "2025-01-01"},
        {"kind": "handshake"},
        {"party_kind": "government"},
        {"status": "terminated"},
    ],
)
def test_create_refuses_incoherent_agreements(store: Store, overrides: dict[str, object]) -> None:
    donor_id = make_donor(store)
    with pytest.raises(ValidationError):
        make_agreement(store, donor_id, **overrides)


def test_create_refuses_missing_party_and_foreign_supersession(store: Store) -> None:
    donor_id = make_donor(store)
    other_id = make_donor(store, code="DNR-2")
    agreement_id = signed_agreement(store, donor_id)
    with pytest.raises(NotFoundError):
        make_agreement(store, 999, code="AGR-2")
    with pytest.raises(ValidationError):
        make_agreement(store, other_id, code="AGR-3", supersedes_id=agreement_id)


def test_terminate_renew_and_expire_overdue(store: Store) -> None:
    donor_id = make_donor(store)
    agreement_id = signed_agreement(store, donor_id, expiry_date="2026-05-01")
    expired = agreements.expire_overdue(store, today=TODAY)
    assert [row.id for row in expired] == [agreement_id]
    assert expired[0].status == "expired" and expired[0].closed_date == TODAY
    assert agreements.expire_overdue(store, today=TODAY) == []
    renewed = agreements.renew_agreement(
        store,
        agreement_id,
        code="AGR-2",
        signed_date="2026-06-01",
        expiry_date="2029-06-01",
        today=TODAY,
    )
    assert renewed.supersedes_id == agreement_id and agreements.is_live(renewed, TODAY)
    terminated = agreements.terminate_agreement(
        store, renewed.id, reason="partner withdrew", today=TODAY
    )
    assert terminated.status == "terminated"
    assert terminated.termination_reason == "partner withdrew"
    with pytest.raises(RuleRefusedError):
        agreements.renew_agreement(
            store, renewed.id, code="AGR-3", signed_date="2026-06-01", today=TODAY
        )
    with pytest.raises(ValidationError):
        agreements.terminate_agreement(store, agreement_id, reason="  ", today=TODAY)


def test_expiring_coverage_and_dashboard(store: Store) -> None:
    donor_id = make_donor(store)
    recipient_id = create_recipient(
        store, code="RCP-1", name="Breeder", recipient_type="breeder"
    ).id
    signed_agreement(store, donor_id, expiry_date="2026-08-01")
    expiring = agreements.expiring_agreements(store, within_days=90, today=TODAY)
    assert expiring[0]["code"] == "AGR-1" and expiring[0]["days_remaining"] == 61
    assert agreements.expiring_agreements(store, within_days=30, today=TODAY) == []
    coverage = agreements.agreement_coverage(store, today=TODAY)
    assert coverage["uncovered"]["donor"] == []
    assert coverage["uncovered"]["recipient"][0]["party_id"] == recipient_id
    dashboard = agreements.agreement_dashboard(store, within_days=90, today=TODAY)
    assert dashboard["by_status"] == {"signed": 1}
    assert dashboard["live_by_kind"] == {"material_transfer": 1}
    assert dashboard["healthy"] is False and len(dashboard["attention"]) == 2
    with pytest.raises(ValidationError):
        agreements.expiring_agreements(store, within_days=-1, today=TODAY)


def test_safety_deposit_requires_live_tracked_agreement(
    store: Store, seeded_ids: dict[str, int]
) -> None:
    site_id = safety.create_site(
        store, code="SITE-1", name="Partner", country="NO", agreement_status="signed"
    ).id
    # No tracked instruments: registry status governs, as before.
    deposit = safety.plan_deposit(
        store,
        code="DEP-1",
        accession_id=seeded_ids["accession"],
        lot_id=seeded_ids["lot"],
        site_id=site_id,
        quantity_seeds=100,
    )
    assert deposit.status == "planned"
    safety.cancel_deposit(store, deposit.id, reason="replan")
    # Track an expired instrument: now it must be live to plan again.
    agreements.create_agreement(
        store,
        code="AGR-SD-1",
        party_kind="partner_site",
        party_id=site_id,
        kind="safety_duplication",
        status="signed",
        signed_date="2020-01-01",
        expiry_date="2025-01-01",
        today=TODAY,
    )
    with pytest.raises(RuleRefusedError, match="no live safety_duplication"):
        safety.plan_deposit(
            store,
            code="DEP-2",
            accession_id=seeded_ids["accession"],
            lot_id=seeded_ids["lot"],
            site_id=site_id,
            quantity_seeds=100,
        )
    agreements.create_agreement(
        store,
        code="AGR-SD-2",
        party_kind="partner_site",
        party_id=site_id,
        kind="safety_duplication",
        status="signed",
        signed_date="2026-01-01",
        today=TODAY,
    )
    planned = safety.plan_deposit(
        store,
        code="DEP-2",
        accession_id=seeded_ids["accession"],
        lot_id=seeded_ids["lot"],
        site_id=site_id,
        quantity_seeds=100,
    )
    assert planned.code == "DEP-2"


def test_agreement_cli_round_trip(
    tmp_path: pathlib.Path, capsys: pytest.CaptureFixture[str]
) -> None:
    db = str(tmp_path / "collection.db")
    run_ok(db, "donor", "add", "--code", "DNR-1", "--name", "Institute", "--type", "institution")
    run_ok(
        db,
        "agreement",
        "add",
        "--code",
        "AGR-1",
        "--party-kind",
        "donor",
        "--party-id",
        "1",
        "--kind",
        "material_transfer",
    )
    code, payload = run_json(db, capsys, "agreement", "show", "1")
    assert code == 0 and payload["status"] == "draft"
    expiry = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()
    run_ok(db, "agreement", "sign", "1", "--signed-date", "2026-01-01", "--expiry-date", expiry)
    code, payload = run_json(db, capsys, "agreement", "party", "donor", "1")
    assert code == 0 and payload[0]["code"] == "AGR-1"
    assert run(db, "agreement", "expiring", "--within-days", "3650") == 1
    assert run(db, "agreement", "coverage") == 0
    assert run(db, "agreement", "dashboard") == 1
    assert run(db, "agreement", "expire-overdue") == 0
    run_ok(db, "agreement", "terminate", "1", "--reason", "superseded by policy")
    assert run(db, "agreement", "coverage") == 1
