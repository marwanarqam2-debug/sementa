"""Herbarium cases."""

import pytest

from conftest import TODAY
from sementa import herbarium
from sementa.errors import RuleRefusedError, ValidationError
from sementa.store import Store
from test_herbarium import determine, make_voucher, mounted_voucher


def test_determinations_append_and_current_name(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    assert herbarium.current_determination(store, voucher_id) is None
    first = determine(store, voucher_id, species="durum", confidence="probable")
    assert first.binomial == "Triticum durum"  # type: ignore[attr-defined]
    second = determine(store, voucher_id, date="2026-02-11", authority="L.")
    assert second.binomial == "Triticum aestivum L."  # type: ignore[attr-defined]
    current = herbarium.current_determination(store, voucher_id)
    assert current is not None and current.species == "aestivum"
    summary = herbarium.voucher_summary(store, voucher_id)
    assert summary["determination_count"] == 2
    assert summary["current_name"] == "Triticum aestivum L."
    assert summary["name_matches_accession"] is True
    assert summary["accession_taxon"] == "Triticum aestivum"
    history = herbarium.list_determinations(store, voucher_id)
    assert [row.species for row in history] == ["durum", "aestivum"]


def test_determination_guards(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    with pytest.raises(RuleRefusedError, match="predates collection"):
        determine(store, voucher_id, date="2025-09-01")
    with pytest.raises(ValidationError, match="capitalised Latin"):
        determine(store, voucher_id, genus="triticum")
    with pytest.raises(ValidationError, match="lowercase species"):
        determine(store, voucher_id, species="Aestivum")
    herbarium.mark_voucher_condition(store, voucher_id, condition="lost", reason="misfiled")
    with pytest.raises(RuleRefusedError, match="cannot be re-determined"):
        determine(store, voucher_id, date="2026-03-01")


def test_loan_lifecycle_and_return_conditions(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    determine(store, voucher_id)
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-1",
        voucher_id=voucher_id,
        borrower_institution="Kew",
        borrower_name="Dr. Borrower",
        loan_date="2026-04-01",
        due_date="2026-05-01",
        purpose="identification",
    )
    assert loan.status == "out"
    assert loan.days_overdue(TODAY) == 31
    assert herbarium.get_voucher(store, voucher_id).status == "on_loan"
    with pytest.raises(RuleRefusedError, match="only a mounted"):
        herbarium.lend_voucher(
            store,
            code="LOAN-2",
            voucher_id=voucher_id,
            borrower_institution="Elsewhere",
            loan_date="2026-04-02",
            due_date="2026-06-01",
        )
    with pytest.raises(RuleRefusedError, match="through the loan return"):
        herbarium.mark_voucher_condition(store, voucher_id, condition="damaged")
    returned = herbarium.return_voucher(store, loan.id, returned_date="2026-05-20")
    assert returned.status == "returned"
    assert returned.condition_on_return == "good"
    assert returned.days_overdue(TODAY) == 0
    assert herbarium.get_voucher(store, voucher_id).status == "mounted"
    with pytest.raises(RuleRefusedError, match="already settled"):
        herbarium.return_voucher(store, loan.id, returned_date="2026-05-21")
    loans = herbarium.list_loans(store, voucher_id=voucher_id, status="returned")
    assert [row.code for row in loans] == ["LOAN-1"]


def test_loan_refusals_and_lost_return(store: Store, seeded_ids: dict[str, int]) -> None:
    accession_id = seeded_ids["accession"]
    type_id = mounted_voucher(store, accession_id, "VCH-TYPE", type_status="isotype")
    with pytest.raises(RuleRefusedError, match="type material is not lent"):
        herbarium.lend_voucher(
            store,
            code="LOAN-T",
            voucher_id=type_id,
            borrower_institution="Kew",
            loan_date="2026-04-01",
            due_date="2026-05-01",
        )
    unmounted_id = make_voucher(store, accession_id, "VCH-U")
    with pytest.raises(RuleRefusedError, match="only a mounted"):
        herbarium.lend_voucher(
            store,
            code="LOAN-U",
            voucher_id=unmounted_id,
            borrower_institution="Kew",
            loan_date="2026-04-01",
            due_date="2026-05-01",
        )
    voucher_id = mounted_voucher(store, accession_id, "VCH-2")
    with pytest.raises(ValidationError, match="predates"):
        herbarium.lend_voucher(
            store,
            code="LOAN-BAD",
            voucher_id=voucher_id,
            borrower_institution="Kew",
            loan_date="2026-04-10",
            due_date="2026-04-01",
        )
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-2",
        voucher_id=voucher_id,
        borrower_institution="Kew",
        loan_date="2026-04-01",
        due_date="2026-05-01",
    )
    with pytest.raises(ValidationError, match="predates"):
        herbarium.return_voucher(store, loan.id, returned_date="2026-03-01")
    settled = herbarium.return_voucher(store, loan.id, returned_date="2026-05-10", condition="lost")
    assert settled.status == "lost"
    assert herbarium.get_voucher(store, voucher_id).status == "lost"


def test_damaged_return_marks_voucher(store: Store, seeded_ids: dict[str, int]) -> None:
    voucher_id = mounted_voucher(store, seeded_ids["accession"])
    loan = herbarium.lend_voucher(
        store,
        code="LOAN-D",
        voucher_id=voucher_id,
        borrower_institution="Paris",
        loan_date="2026-04-01",
        due_date="2026-07-01",
    )
    herbarium.return_voucher(store, loan.id, returned_date="2026-05-01", condition="poor")
    assert herbarium.get_voucher(store, voucher_id).status == "damaged"
