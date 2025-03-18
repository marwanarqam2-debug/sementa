"""Controlled documents: lifecycle, handover gates, signatures."""

import datetime

import pytest

from conftest import maker
from sementa import documents
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.store import Store

TODAY = datetime.date(2026, 6, 1)


make_document = maker(
    documents.create_document,
    code="SOP-STO-001",
    title="Base vault storage procedure",
    doc_type="procedure",
    owner="S. Okafor",
    area="storage",
    version_label="3.2",
    notes="annual re-read after the humidity excursion",
)


def make_live(store: Store, **kw: object) -> int:
    """A document in force since 2022-05-01, review due 2027-05-01."""
    effective = kw.pop("effective_date", "2026-05-01")
    review = kw.pop("review_due_date", "2027-05-01")
    document_id = make_document(store, **kw)
    documents.submit_document(store, document_id)
    documents.make_effective(
        store,
        document_id,
        effective_date=effective,  # type: ignore[arg-type]
        review_due_date=review,  # type: ignore[arg-type]
    )
    return document_id


sign = maker(
    documents.acknowledge_document,
    "document_id",
    code="ACK-1",
    staff_name="J. Lind",
    acknowledged_date="2026-05-10",
)


def test_create_submit_return_revise(store: Store) -> None:
    document_id = make_document(store)
    draft = documents.get_document_by_code(store, "SOP-STO-001")
    assert draft.status == "draft" and draft.in_flight and not draft.live
    assert draft.effective_date is None and draft.review_due_date is None
    revised = documents.revise_document(store, document_id, version_label="3.3")
    assert revised.version_label == "3.3"
    with pytest.raises(ValidationError, match="nothing to revise"):
        documents.revise_document(store, document_id)
    submitted = documents.submit_document(store, document_id)
    assert submitted.status == "in_review"
    with pytest.raises(RuleRefusedError, match="only in draft"):
        documents.revise_document(store, document_id, title="New title")
    returned = documents.return_document(store, document_id, reason="step 4 names a retired form")
    assert returned.status == "draft"
    assert "returned: step 4 names a retired form" in returned.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        documents.return_document(store, document_id)


def test_create_validation(store: Store) -> None:
    with pytest.raises(ValidationError, match="doc_type"):
        make_document(store, doc_type="memo")
    with pytest.raises(ValidationError, match="area"):
        make_document(store, area="canteen")
    with pytest.raises(ValidationError, match="title"):
        make_document(store, title="  ")
    with pytest.raises(ValidationError, match="version_label"):
        make_document(store, version_label="")
    with pytest.raises(ValidationError, match="review_due_date"):
        make_document(store, review_due_date="01/05/2027")
    make_document(store)
    with pytest.raises(ConflictError, match="already exists"):
        make_document(store)


def test_make_effective_gates(store: Store) -> None:
    document_id = make_document(store)
    with pytest.raises(RuleRefusedError, match="only a document in review"):
        documents.make_effective(store, document_id, review_due_date="2027-05-01")
    documents.submit_document(store, document_id)
    with pytest.raises(RuleRefusedError, match="review_due_date is required"):
        documents.make_effective(store, document_id)
    with pytest.raises(RuleRefusedError, match="in the future"):
        documents.make_effective(
            store,
            document_id,
            effective_date="2026-06-02",
            review_due_date="2027-06-02",
        )
    with pytest.raises(RuleRefusedError, match="must fall after"):
        documents.make_effective(
            store,
            document_id,
            effective_date="2026-05-01",
            review_due_date="2026-05-01",
        )
    live = documents.make_effective(
        store, document_id, effective_date="2026-05-01", review_due_date="2027-05-01"
    )
    assert live.status == "effective" and live.live and not live.terminal
    assert live.effective_date == datetime.date(2026, 5, 1)
    with pytest.raises(RuleRefusedError, match="only a document in review"):
        documents.make_effective(store, document_id, review_due_date="2028-05-01")


def test_make_effective_defaults_and_planned_review(store: Store) -> None:
    document_id = make_document(store, review_due_date="2027-06-01")
    documents.submit_document(store, document_id)
    live = documents.make_effective(store, document_id)  # frozen today
    assert live.effective_date == TODAY
    assert live.review_due_date == datetime.date(2027, 6, 1)
