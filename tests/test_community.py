"""Community seed banks: loans out, multiplied returns back."""

import pytest

from conftest import run, run_json
from sementa import community, community_reports
from sementa.errors import RuleRefusedError
from sementa.lots import get_lot
from sementa.store import Store


@pytest.fixture()
def bank(store: Store) -> int:
    return community.register_bank(
        store,
        code="CSB-1",
        name="Hill Farmers Bank",
        country="KE",
        region="Rift",
        member_households=120,
        founded_year=2019,
    ).id


def lend(
    store: Store, bank_id: int, ids: dict[str, int], **overrides: object
) -> community.SeedLoan:
    values: dict[str, object] = dict(
        code="LOAN-1",
        bank_id=bank_id,
        accession_id=ids["accession"],
        lot_id=ids["lot"],
        quantity_seeds=500,
        loan_date="2025-03-01",
        due_date="2026-11-30",
    )
    values.update(overrides)
    return community.lend_seed(store, **values)  # type: ignore[arg-type]


def test_loan_deducts_and_return_replenishes(
    store: Store, bank: int, seeded_ids: dict[str, int]
) -> None:
    loan = lend(store, bank, seeded_ids)
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 4500
    partial = community.return_seed(store, loan.id, quantity_seeds=200, return_date="2025-10-01")
    assert partial.status == "outstanding"
    assert partial.outstanding_seeds == 300
    # A good harvest returns more than was borrowed.
    full = community.return_seed(store, loan.id, quantity_seeds=450, return_date="2025-11-01")
    assert full.status == "returned"
    assert full.return_ratio == 1.3
    assert get_lot(store, seeded_ids["lot"]).quantity_seeds == 5150
    with pytest.raises(RuleRefusedError, match="returned"):
        community.return_seed(store, loan.id, quantity_seeds=10, return_date="2025-11-02")


def test_lending_rules(store: Store, bank: int, seeded_ids: dict[str, int]) -> None:
    with pytest.raises(RuleRefusedError, match="exceeds lot"):
        lend(store, bank, seeded_ids, quantity_seeds=6000)
    community.set_bank_status(store, bank, "suspended", reason="audit")
    with pytest.raises(RuleRefusedError, match="suspended"):
        lend(store, bank, seeded_ids)
    community.set_bank_status(store, bank, "active")
    loan = lend(store, bank, seeded_ids)
    with pytest.raises(RuleRefusedError, match="outstanding loan"):
        community.set_bank_status(store, bank, "closed")
    written = community.write_off_loan(store, loan.id, reason="crop failure")
    assert written.status == "written_off"
    assert written.outstanding_seeds == 500
    closed = community.set_bank_status(store, bank, "closed")
    assert closed.status == "closed"


def test_overdue_performance_and_dashboard(
    store: Store, bank: int, seeded_ids: dict[str, int]
) -> None:
    lend(store, bank, seeded_ids, due_date="2026-05-01")
    overdue = community_reports.overdue_loans(store)
    assert overdue[0]["bank_code"] == "CSB-1"
    assert overdue[0]["days_overdue"] == 31
    assert overdue[0]["outstanding_seeds"] == 500
    profile = community_reports.bank_profile(store, bank)
    assert profile["performance"]["seeds_lent"] == 500
    assert profile["performance"]["return_ratio"] == 0.0
    out = community_reports.outstanding_by_accession(store)
    assert out[0]["accession_number"] == "ACC-0001"
    ageing = community_reports.loan_ageing(store)
    assert ageing["as_of"] == "2026-06-01"
    assert ageing["buckets"]["not_due"] == 0
    assert ageing["buckets"]["31_90_days"] == 1
    assert ageing["seeds_overdue"] == 500
    countries = community_reports.banks_by_country(store)
    assert countries[0]["country"] == "KE"
    assert countries[0]["member_households"] == 120
    dashboard = community_reports.community_dashboard(store)
    assert dashboard["healthy"] is False
    assert dashboard["outstanding_loans"] == 1


def test_community_cli(db: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(db, "community", "dashboard") == 0
    code, payload = run_json(db, capsys, "community", "overdue")
    assert code == 0 and payload == []
    assert run(db, "community", "performance") == 0
    assert run(db, "community", "ageing") == 0
    assert run(db, "community", "countries") == 0


def test_ageing_buckets_and_loan_guards(
    store: Store, bank: int, seeded_ids: dict[str, int]
) -> None:
    lend(store, bank, seeded_ids, code="LOAN-FUTURE", due_date="2026-12-01")
    lend(store, bank, seeded_ids, code="LOAN-RECENT", due_date="2026-05-20")
    lend(store, bank, seeded_ids, code="LOAN-OLD", due_date="2026-01-01")
    ageing = community_reports.loan_ageing(store)
    assert ageing["buckets"] == {
        "not_due": 1,
        "1_30_days": 1,
        "31_90_days": 0,
        "over_90_days": 1,
    }
    loan = lend(store, bank, seeded_ids, code="LOAN-GUARD")
    with pytest.raises(RuleRefusedError, match="predates loan"):
        community.return_seed(store, loan.id, quantity_seeds=10, return_date="2025-01-01")
