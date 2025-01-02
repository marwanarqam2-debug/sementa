"""Safety verification rounds: sampling, verdicts, cases, reports.

The suite follows a verifier's visit end to end -- sample drawn
oldest-unverified first, shelf observations deriving verdicts,
discrepancies opening graded cases -- because the rules that matter
are sequence rules: what blocks completion, what refreshes a
deposit, and what must never be edited after the fact.
"""

import datetime

import pytest

from conftest import (
    make_accession,
    make_lot,
)
from sementa import safety
from sementa import safety_verification as verify
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


def make_partner_site(store: Store) -> int:
    """The signed black-box partner most tests verify against."""
    site = safety.create_site(
        store,
        code="PARTNER-1",
        name="Verification Partner",
        country="NL",
        agreement_status="signed",
        storage_conditions="sealed-packet vault",
    )
    return site.id


@pytest.fixture()
def site_id(store: Store) -> int:
    return make_partner_site(store)


_counter = iter(range(100, 10000))


def add_deposit(
    store: Store,
    ids: dict[str, int],
    site: int,
    *,
    quantity: int = 1000,
    stored: str = "2022-01-10",
    verified: str | None = None,
) -> int:
    """One stored deposit on its own accession, optionally re-verified."""
    number = next(_counter)
    accession_id = make_accession(store, ids["taxon"], ids["donor"], number=f"ACC-{number:04d}")
    lot_id = make_lot(
        store, accession_id, ids["chamber"], code=f"LOT-{number}", quantity_seeds=5000
    )
    deposit = safety.plan_deposit(
        store,
        code=f"DEP-{number}",
        accession_id=accession_id,
        lot_id=lot_id,
        site_id=site,
        quantity_seeds=quantity,
    )
    safety.ship_deposit(store, deposit.id, shipped_date="2022-01-02")
    safety.confirm_stored(store, deposit.id, stored_date=stored)
    if verified:
        safety.verify_deposit(store, deposit.id, verified_date=verified)
    return deposit.id


def open_round(
    store: Store,
    site: int,
    *,
    code: str = "VR-1",
    sample_size: int = 1,
    method: str = "count",
    verifier: str = "A. Verifier",
    scheduled: str = "2026-06-01",
) -> int:
    """A round dispatched and started on the frozen today."""
    round_row = verify.plan_round(
        store,
        code=code,
        partner_site_id=site,
        scheduled_date=scheduled,
        sample_size=sample_size,
        method=method,
        verifier=verifier,
    )
    verify.dispatch_round(store, round_row.id, dispatched_date="2026-06-01")
    verify.start_round(store, round_row.id, started_date="2026-06-01")
    return round_row.id


def only_item(store: Store, round_id: int) -> verify.VerificationItem:
    items = verify.list_items(store, round_id)
    assert len(items) == 1
    return items[0]


def plan_single(store: Store, site: int, *, verifier: str = "") -> verify.VerificationRound:
    """Plan a one-deposit round scheduled for the frozen today."""
    return verify.plan_round(
        store,
        code="VR-1",
        partner_site_id=site,
        scheduled_date="2026-06-01",
        sample_size=1,
        verifier=verifier,
    )
