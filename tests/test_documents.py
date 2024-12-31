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


def test_supersession_handover(store: Store) -> None:
    old_id = make_live(store)
    sign(store, old_id)
    new_id = make_document(store, code="SOP-STO-002", version_label="4.0", supersedes_id=old_id)
    documents.submit_document(store, new_id)
    live = documents.make_effective(
        store, new_id, effective_date="2026-05-20", review_due_date="2027-05-20"
    )
    assert live.status == "effective"
    old = documents.get_document(store, old_id)
    assert old.status == "superseded" and old.terminal
    assert documents.successor_of(store, old_id).code == "SOP-STO-002"  # type: ignore[union-attr]
    # Signatures against the retired text stay readable history,
    # but the retired text collects no new ones.
    assert len(documents.document_acknowledgements(store, old_id)) == 1
    with pytest.raises(RuleRefusedError, match="only an effective document"):
        sign(store, old_id, code="ACK-2", staff_name="M. Haddad")


def test_supersede_requires_live_predecessor(store: Store) -> None:
    draft_id = make_document(store, code="SOP-STO-009", title="Unfinished draft")
    successor_id = make_document(
        store, code="SOP-STO-010", title="Successor text", supersedes_id=draft_id
    )
    documents.submit_document(store, successor_id)
    blockers = documents.effective_blockers(store, successor_id, review_due_date="2027-05-01")
    assert any("only an effective document can be superseded" in b for b in blockers)
    with pytest.raises(RuleRefusedError, match="cannot become effective"):
        documents.make_effective(store, successor_id, review_due_date="2027-05-01")


def test_second_live_title_refused_unless_superseding(store: Store) -> None:
    make_live(store)
    rival_id = make_document(store, code="SOP-STO-777", title="base vault storage PROCEDURE")
    documents.submit_document(store, rival_id)
    with pytest.raises(RuleRefusedError, match="already effective with this title"):
        documents.make_effective(store, rival_id, review_due_date="2027-05-01")
    # Same title in another area governs a different bench: fine.
    other_id = make_document(store, code="SOP-VIA-001", area="viability")
    documents.submit_document(store, other_id)
    assert (
        documents.make_effective(store, other_id, review_due_date="2027-05-01").status
        == "effective"
    )
    # A different title in the same area is a different instruction.
    sibling_id = make_document(store, code="SOP-STO-003", title="Vault door seal checks")
    documents.submit_document(store, sibling_id)
    assert (
        documents.make_effective(store, sibling_id, review_due_date="2027-05-01").status
        == "effective"
    )


def test_withdraw_rules(store: Store) -> None:
    draft_id = make_document(store, code="FRM-001", title="Old packing form", doc_type="form")
    with pytest.raises(ValidationError, match="reason"):
        documents.withdraw_document(store, draft_id, reason=" ")
    withdrawn = documents.withdraw_document(
        store, draft_id, reason="replaced by the packing screen"
    )
    assert withdrawn.status == "withdrawn" and withdrawn.terminal
    assert "withdrawn: replaced by the packing screen" in withdrawn.notes
    with pytest.raises(RuleRefusedError, match="cannot move"):
        documents.withdraw_document(store, draft_id, reason="again")
    live_id = make_live(store)
    retired = documents.withdraw_document(store, live_id, reason="practice ended")
    assert retired.effective_date == datetime.date(2026, 5, 1)  # history kept
    review_id = make_document(store, code="SOP-SAF-001", title="Chemical handling", area="safety")
    documents.submit_document(store, review_id)
    with pytest.raises(RuleRefusedError, match="cannot move"):
        documents.withdraw_document(store, review_id, reason="shortcut past review")


def test_acknowledge_rules(store: Store) -> None:
    draft_id = make_document(
        store, code="SOP-DOC-001", title="Register upkeep", area="documentation"
    )
    with pytest.raises(RuleRefusedError, match="only an effective document"):
        sign(store, draft_id)
    live_id = make_live(store)
    with pytest.raises(RuleRefusedError, match="predates document"):
        sign(store, live_id, acknowledged_date="2026-04-30")  # effective 05-01
    with pytest.raises(RuleRefusedError, match="in the future"):
        sign(store, live_id, acknowledged_date="2026-06-02")
    ack_id = sign(store, live_id, training_required=True)
    ack = documents.get_acknowledgement_by_code(store, "ACK-1")
    assert ack.id == ack_id and ack.training_required == 1
    assert ack.training_outstanding and not ack.training_complete
    with pytest.raises(ConflictError, match="duplicate acknowledgement"):
        sign(store, live_id, code="ACK-2", staff_name="j. lind")
    with pytest.raises(ConflictError, match="already exists"):
        sign(store, live_id, staff_name="M. Haddad")  # same ack code
    # The same person signs a different live document happily.
    other_id = make_live(store, code="SOP-VIA-001", title="Germination testing", area="viability")
    assert sign(store, other_id, code="ACK-3").__class__ is int


def test_acknowledge_training_dates(store: Store) -> None:
    live_id = make_live(store)
    with pytest.raises(RuleRefusedError, match="training is not required"):
        sign(store, live_id, training_completed_date="2026-05-12")
    with pytest.raises(RuleRefusedError, match="predates acknowledged_date"):
        sign(
            store,
            live_id,
            training_required=1,
            training_completed_date="2026-05-09",
        )
    with pytest.raises(RuleRefusedError, match="in the future"):
        sign(
            store,
            live_id,
            training_required=True,
            training_completed_date="2026-06-02",
        )
    with pytest.raises(ValidationError, match="training_required must be 0 or 1"):
        sign(store, live_id, training_required=2)
    done_id = sign(
        store,
        live_id,
        training_required=True,
        training_completed_date="2026-05-10",  # same day as signing: fine
    )
    done = documents.get_acknowledgement(store, done_id)
    assert done.training_complete and not done.training_outstanding


def test_complete_training(store: Store) -> None:
    live_id = make_live(store)
    plain_id = sign(store, live_id)
    with pytest.raises(RuleRefusedError, match="required no training"):
        documents.complete_training(store, plain_id)
    owed_id = sign(store, live_id, code="ACK-2", staff_name="M. Haddad", training_required=True)
    with pytest.raises(ValidationError, match="predates acknowledged_date"):
        documents.complete_training(store, owed_id, training_completed_date="2026-05-01")
    with pytest.raises(ValidationError, match="in the future"):
        documents.complete_training(store, owed_id, training_completed_date="2026-06-02")
    completed = documents.complete_training(store, owed_id)  # frozen today
    assert completed.training_completed_date == TODAY
    assert completed.training_complete
    with pytest.raises(RuleRefusedError, match="already completed"):
        documents.complete_training(store, owed_id)
    assert documents.training_outstanding(store) == []


def test_listing_filters_and_helpers(store: Store) -> None:
    live_id = make_live(store)
    make_document(
        store, code="POL-SAF-001", title="Safety policy", doc_type="policy", area="safety"
    )
    sign(store, live_id)
    sign(store, live_id, code="ACK-2", staff_name="M. Haddad", training_required=True)
    assert [d.code for d in documents.list_documents(store, status="effective")] == ["SOP-STO-001"]
    assert len(documents.list_documents(store, area="safety")) == 1
    assert len(documents.list_acknowledgements(store, document_id=live_id)) == 2
    assert len(documents.list_acknowledgements(store, training_required=1)) == 1
    owed = documents.training_outstanding(store, live_id)
    assert [row.staff_name for row in owed] == ["M. Haddad"]
    with pytest.raises(ValidationError, match="status"):
        documents.list_documents(store, status="governing")


def test_records_render_derived(store: Store) -> None:
    live_id = make_live(store)
    ack_id = sign(store, live_id, training_required=True)
    document_row = documents.get_document(store, live_id).as_dict()
    assert document_row["effective_date"] == "2026-05-01"
    assert document_row["live"] is True and document_row["terminal"] is False
    ack_row = documents.get_acknowledgement(store, ack_id).as_dict()
    assert ack_row["training_required"] == 1
    assert ack_row["training_outstanding"] is True
    assert ack_row["training_completed_date"] is None
