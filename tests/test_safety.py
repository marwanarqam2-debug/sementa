"""Safety duplication: partner sites, deposits, coverage, verification."""

import datetime

import pytest

from conftest import TODAY, make_accession, merged
from sementa.accessions import set_accession_status
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import get_lot, list_lots
from sementa.safety import (
    cancel_deposit,
    confirm_stored,
    create_site,
    deposit_summary,
    deposits_at_site,
    list_deposits,
    list_sites,
    mark_lost,
    overdue_verifications,
    plan_deposit,
    return_deposit,
    safety_coverage,
    set_site_agreement,
    ship_deposit,
    verify_deposit,
)
from sementa.store import Store


@pytest.fixture()
def site_id(store: Store) -> int:
    return create_site(
        store,
        code="PARTNER-1",
        name="Partner Institute",
        country="NO",
        agreement_status="signed",
        storage_conditions="-18C vault",
    ).id


def plan(
    store: Store, ids: dict[str, int], site_id: int, code: str = "DEP-1", **overrides: object
) -> int:
    fields: dict[str, object] = {
        "code": code,
        "accession_id": ids["accession"],
        "lot_id": ids["lot"],
        "site_id": site_id,
        "quantity_seeds": 1000,
    }
    return plan_deposit(store, **merged(fields, overrides)).id  # type: ignore[arg-type]


def stored_deposit(store: Store, ids: dict[str, int], site_id: int) -> int:
    deposit_id = plan(store, ids, site_id)
    ship_deposit(store, deposit_id, shipped_date="2026-05-01", today=TODAY)
    confirm_stored(store, deposit_id, stored_date="2026-05-10", today=TODAY)
    return deposit_id


def test_full_deposit_lifecycle(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    assert safety_coverage(store)["without_deposit"] == ["ACC-0001"]
    deposit_id = plan(store, seeded_ids, site_id)
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 5000  # plan deducts nothing
    shipped = ship_deposit(store, deposit_id, shipped_date="2026-05-01", today=TODAY)
    assert shipped.status == "shipped"
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 4000
    stored = confirm_stored(store, deposit_id, stored_date="2026-05-10", today=TODAY)
    assert stored.last_verified_date == datetime.date(2026, 5, 10)
    verified = verify_deposit(store, deposit_id, verified_date="2026-05-20", today=TODAY)
    assert verified.status == "verified"
    coverage = safety_coverage(store)
    assert coverage["coverage_percent"] == 100.0 and coverage["without_deposit"] == []
    summary = deposit_summary(store, deposit_id)
    assert summary["site_code"] == "PARTNER-1" and summary["accession_number"] == "ACC-0001"
    returned = return_deposit(
        store, deposit_id, new_lot_code="LOT-RET", chamber_id=seeded_ids["chamber"], today=TODAY
    )
    assert returned.status == "returned"
    lots = list_lots(store, accession_id=seeded_ids["accession"])
    assert {lot.code: lot.quantity_seeds for lot in lots} == {"LOT-1": 4000, "LOT-RET": 1000}
    assert [d.code for d in deposits_at_site(store, site_id)] == ["DEP-1"]
    assert [d.code for d in list_deposits(store, status="returned")] == ["DEP-1"]


def test_deposit_guards(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    pending = create_site(store, code="PARTNER-2", name="Other", country="SE").id
    with pytest.raises(RuleRefusedError, match="signed agreement"):
        plan(store, seeded_ids, pending)
    with pytest.raises(ValidationError, match="exceeds lot"):
        plan(store, seeded_ids, site_id, quantity_seeds=99999)
    other = make_accession(store, seeded_ids["taxon"], seeded_ids["donor"], number="ACC-0002")
    with pytest.raises(ValidationError, match="belongs to accession"):
        plan(store, seeded_ids, site_id, accession_id=other)
    deposit_id = plan(store, seeded_ids, site_id)
    with pytest.raises(ConflictError, match="already has a live deposit"):
        plan(store, seeded_ids, site_id, code="DEP-2")
    with pytest.raises(RuleRefusedError, match="cannot move from planned to stored"):
        confirm_stored(store, deposit_id, stored_date="2026-05-10", today=TODAY)
    cancelled = cancel_deposit(store, deposit_id, reason="shipment postponed")
    assert cancelled.status == "cancelled"
    set_accession_status(store, seeded_ids["accession"], "quarantine")
    with pytest.raises(RuleRefusedError, match="quarantine"):
        plan(store, seeded_ids, site_id, code="DEP-3")


def test_site_agreement_and_lost(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    assert [s.code for s in list_sites(store, agreement_status="signed")] == ["PARTNER-1"]
    with pytest.raises(ConflictError, match="already signed"):
        set_site_agreement(store, site_id, "signed")
    deposit_id = stored_deposit(store, seeded_ids, site_id)
    lost = mark_lost(store, deposit_id, reason="partner freezer failure")
    assert lost.status == "lost"
    assert safety_coverage(store)["without_deposit"] == ["ACC-0001"]
    expired = set_site_agreement(store, site_id, "expired")
    assert expired.agreement_status == "expired"


def test_overdue_verification(store: Store, seeded_ids: dict[str, int], site_id: int) -> None:
    deposit_id = stored_deposit(store, seeded_ids, site_id)
    assert overdue_verifications(store, interval_years=5, today=TODAY) == []
    later = datetime.date(2031, 6, 1)
    overdue = overdue_verifications(store, interval_years=5, today=later)
    assert overdue[0]["code"] == "DEP-1" and overdue[0]["site_code"] == "PARTNER-1"
    verify_deposit(store, deposit_id, verified_date="2026-05-20", today=TODAY)
    reverified = verify_deposit(store, deposit_id, verified_date="2026-05-25", today=TODAY)
    assert reverified.last_verified_date == datetime.date(2026, 5, 25)
    with pytest.raises(ValidationError, match="predates storage"):
        verify_deposit(store, deposit_id, verified_date="2026-05-01", today=TODAY)
