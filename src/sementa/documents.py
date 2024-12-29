"""Controlled documents: procedures in force, read and signed for.

Audits prove where practice fell short and compliance measures
the collection against an external bar. This module holds the
instruction itself: the procedure, work instruction, form,
policy, or manual the bank has approved, in the version staff
are meant to follow today. Each document carries an owner who
answers for its wording, an area it governs, the date it took
effect, and the date by which it must be re-read. Supersession
is a handover, not an edit: the successor becomes effective and
the predecessor stops governing in the same transaction, so no
morning ever has two live answers to the same question -- the
title-and-area gate, backed by a partial unique index, refuses
a second effective document even when nobody declared the link.

Acknowledgements are the other half of control. Publishing a
procedure changes nothing until the people who pack, test, and
store seed have read it, so each reader signs by name against
the effective version, and where the change needs teaching --
a new germination regime, a revised safety step -- training is
flagged at signing and tracked to its own completion date. A
signature collected against a draft would certify text that
may never govern, so only effective documents collect them.

- Drafts revise freely; review is a real gate, with a return
  path that keeps the reviewer's reason in the notes.
- Making effective stamps the effective date (never future),
  demands a later review date, and retires the predecessor.
- Withdrawal always records why, in the notes, permanently.
- One acknowledgement per person per document, however spelt.
- Training completion is dated, never before the signature.
"""

import datetime

from sementa import declarations, errors, store_factories, validation
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional

make_child_lister = store_factories.make_child_lister
make_code_getter = store_factories.make_code_getter
make_getter = store_factories.make_getter
make_lister = store_factories.make_lister


class ControlledDocument(TimestampedRecord):
    """One approved instruction, drafted through retired."""

    code: str
    title: str
    doc_type: str
    owner: str
    area: str
    version_label: str
    status: str
    effective_date: datetime.date | None
    review_due_date: datetime.date | None
    supersedes_id: int | None
    notes: str

    @property
    def live(self) -> bool:
        """In force today: governs work, collects signatures."""
        return self.status in declarations.DOCUMENT_LIVE_STATUSES

    @property
    def in_flight(self) -> bool:
        """Still being written or reviewed; governs nothing yet."""
        return self.status in ("draft", "in_review")

    @property
    def terminal(self) -> bool:
        """Retired for good; revival would rewrite history."""
        return self.status in ("superseded", "withdrawn")

    DERIVED = ("live", "in_flight", "terminal")


class DocumentAcknowledgement(TimestampedRecord):
    """One reader's signature against one effective version."""

    code: str
    document_id: int
    staff_name: str
    acknowledged_date: datetime.date
    training_required: int
    training_completed_date: datetime.date | None

    @property
    def training_outstanding(self) -> bool:
        """Teaching owed: required, not yet completed."""
        return bool(self.training_required) and self.training_completed_date is None

    @property
    def training_complete(self) -> bool:
        """Required teaching done and dated; not merely signed."""
        return bool(self.training_required) and self.training_completed_date is not None

    DERIVED = ("training_outstanding", "training_complete")


get_document = make_getter("controlled_documents", "controlled document", ControlledDocument)
get_document_by_code = make_code_getter(
    "controlled_documents", "controlled document", ControlledDocument
)
list_documents = make_lister(
    "controlled_documents",
    ControlledDocument,
    "area, title, code, id",
    "status@DOCUMENT_STATUSES doc_type@DOCUMENT_TYPES area@DOCUMENT_AREAS owner",
)
get_acknowledgement = make_getter(
    "document_acknowledgements", "document acknowledgement", DocumentAcknowledgement
)
get_acknowledgement_by_code = make_code_getter(
    "document_acknowledgements", "document acknowledgement", DocumentAcknowledgement
)
list_acknowledgements = make_lister(
    "document_acknowledgements",
    DocumentAcknowledgement,
    "acknowledged_date, staff_name, code, id",
    "document_id:int staff_name training_required:int",
)
document_acknowledgements = make_child_lister(
    "document_acknowledgements",
    DocumentAcknowledgement,
    "controlled_documents",
    "controlled document",
    "document_id",
    "acknowledged_date, staff_name, id",
)

_move_document = make_transition(
    "controlled_documents",
    declarations.DOCUMENT_TRANSITIONS,
    "controlled document",
    "controlled_document",
    get_document,
)


def _append_note(existing: str, addition: str) -> str:
    """Notes accumulate as narrative; earlier words stay readable."""
    return f"{existing}\n{addition}" if existing else addition


def _training_flag(value: bool | int) -> int:
    """The stored 0/1, accepting a switch or an explicit integer."""
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int) and value in (0, 1):
        return value
    raise errors.ValidationError(f"training_required must be 0 or 1: {value!r}")


def successor_of(store: Store, document_id: int) -> ControlledDocument | None:
    """The document declaring this one as predecessor, if any."""
    rows = [
        document
        for document in list_documents(store, limit=10000)
        if document.supersedes_id == document_id
    ]
    rows.sort(key=lambda document: (document.status != "effective", document.code))
    return rows[0] if rows else None


def _effect_dates(
    document: ControlledDocument,
    effective_date: str | datetime.date | None,
    review_due_date: str | datetime.date | None,
    as_of: datetime.date,
) -> tuple[datetime.date, datetime.date | None]:
    """Effective and review dates as proposed, stored values filling gaps."""
    effective = (
        validation.parse_date("effective_date", effective_date)
        if effective_date is not None
        else document.effective_date or as_of
    )
    review = (
        validation.parse_date("review_due_date", review_due_date)
        if review_due_date is not None
        else document.review_due_date
    )
    return effective, review


def _acknowledged_on(
    acknowledged_date: str | datetime.date | None, as_of: datetime.date
) -> datetime.date:
    """Signature date as proposed, today filling the gap."""
    if acknowledged_date is not None:
        return validation.parse_date("acknowledged_date", acknowledged_date)
    return as_of


def effective_blockers(
    store: Store,
    document_id: int,
    *,
    today: datetime.date | None = None,
    effective_date: str | datetime.date | None = None,
    review_due_date: str | datetime.date | None = None,
) -> list[str]:
    """Why this document cannot take effect as proposed, if so.

    Shared by make_effective and its preview so rehearsal and
    refusal can never disagree; empty means the move would land.
    Malformed dates still raise as unusable input, while every
    gate -- status, future effect, review order, predecessor
    standing, a rival live title in the area -- is named here.
    """
    document = get_document(store, document_id)
    as_of = validation.resolve_today(today)
    effective, review = _effect_dates(document, effective_date, review_due_date, as_of)
    blockers: list[str] = []
    if document.status != "in_review":
        blockers.append(
            f"document is {document.status}; only a document in review" " can become effective"
        )
    if effective > as_of:
        blockers.append(f"effective_date {effective} is in the future")
    if review is None:
        blockers.append("review_due_date is required before a document takes effect")
    elif review <= effective:
        blockers.append(f"review_due_date {review} must fall after effective_date {effective}")
    if document.supersedes_id is not None:
        if document.supersedes_id == document.id:
            blockers.append("a document cannot supersede itself")
        else:
            predecessor = get_document(store, document.supersedes_id)
            if predecessor.status != "effective":
                blockers.append(
                    f"predecessor {predecessor.code} is {predecessor.status};"
                    " only an effective document can be superseded"
                )
    title = document.title.strip().casefold()
    for rival in list_documents(store, status="effective", area=document.area, limit=10000):
        if rival.id in (document.id, document.supersedes_id):
            continue
        if rival.title.strip().casefold() == title:
            blockers.append(
                f"document {rival.code} is already effective with this title"
                f" in {document.area}; supersede it explicitly or retitle"
            )
    return blockers


def acknowledgement_blockers(
    store: Store,
    document_id: int,
    *,
    staff_name: str = "",
    acknowledged_date: str | datetime.date | None = None,
    training_required: bool | int = False,
    training_completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> list[str]:
    """Why this signature cannot be recorded as proposed, if so.

    The acknowledgement operation and its preview share this
    list, so a preview that says ready and a signing that
    refuses is a bug, never a difference of opinion. A blank
    staff name is only a blocker when one was meant to be
    checked; previews may rehearse the document alone.
    """
    document = get_document(store, document_id)
    as_of = validation.resolve_today(today)
    acknowledged = _acknowledged_on(acknowledged_date, as_of)
    completed = validation.optional_date("training_completed_date", training_completed_date)
    required = _training_flag(training_required)
    blockers: list[str] = []
    if document.status != "effective":
        blockers.append(
            f"document {document.code} is {document.status};"
            " only an effective document collects acknowledgements"
        )
    if acknowledged > as_of:
        blockers.append(f"acknowledged_date {acknowledged} is in the future")
    if document.effective_date is not None and acknowledged < document.effective_date:
        blockers.append(
            f"acknowledged_date {acknowledged} predates document"
            f" {document.code} effective {document.effective_date}"
        )
    if completed is not None and not required:
        blockers.append("training_completed_date given but training is not required")
    if completed is not None and completed > as_of:
        blockers.append(f"training_completed_date {completed} is in the future")
    if completed is not None and completed < acknowledged:
        blockers.append(
            f"training_completed_date {completed} predates" f" acknowledged_date {acknowledged}"
        )
    name = staff_name.strip()
    if name:
        for existing in document_acknowledgements(store, document_id):
            if existing.staff_name.strip().casefold() == name.casefold():
                blockers.append(
                    f"duplicate acknowledgement: {existing.staff_name} already"
                    f" signed document {document.code} on"
                    f" {existing.acknowledged_date} ({existing.code})"
                )
    return blockers


@transactional
def create_document(
    store: Store,
    *,
    code: str,
    title: str,
    doc_type: str,
    owner: str,
    area: str,
    version_label: str,
    supersedes_id: int | None = None,
    review_due_date: str | datetime.date | None = None,
    notes: str = "",
) -> ControlledDocument:
    """Open a draft, optionally as successor to a live document.

    The review date may be planned now or supplied when the
    document takes effect; the effective date is never planned,
    because it records when staff actually came under the text.
    A predecessor need only exist at drafting -- its standing is
    judged at handover, when it must still be effective.
    """
    values = validation.field_values(
        "title:text200 doc_type@DOCUMENT_TYPES owner:text120 area@DOCUMENT_AREAS"
        " version_label:text40 review_due_date:opt-date notes:opt",
        locals(),
    )
    if supersedes_id is not None:
        get_document(store, supersedes_id)
    document_id = store.create_coded_record(
        "controlled_documents",
        code,
        {**values, "status": "draft", "effective_date": None, "supersedes_id": supersedes_id},
        "controlled document",
        "documents.document_created",
        "controlled_document",
    )
    return get_document(store, document_id)


@transactional
def revise_document(
    store: Store,
    document_id: int,
    *,
    title: str | None = None,
    version_label: str | None = None,
    owner: str | None = None,
    review_due_date: str | datetime.date | None = None,
    notes: str | None = None,
) -> ControlledDocument:
    """Revise draft wording metadata; identity fields never move.

    Code, type, area, and predecessor are what the document is,
    so they are fixed at creation. A document in review is
    returned to draft before revising, keeping the reviewer's
    reading attached to the text they actually saw.
    """
    document = get_document(store, document_id)
    if document.status != "draft":
        raise errors.RuleRefusedError(
            f"controlled document {document.code} is {document.status};"
            " metadata revises only in draft (return it from review first)"
        )
    given: dict[str, object] = {
        "title": title,
        "version_label": version_label,
        "owner": owner,
        "notes": notes,
    }
    specs = {"title": "text200", "version_label": "text40", "owner": "text120", "notes": "opt"}
    updates: dict[str, object] = {}
    for name, spec in specs.items():
        if given[name] is not None:
            token = f"{name}:{spec}"
            updates[name] = validation.field_values(token, {name: given[name]})[name]
    if review_due_date is not None:
        parsed = validation.parse_date("review_due_date", review_due_date)
        updates["review_due_date"] = parsed.isoformat()
    if not updates:
        raise errors.ValidationError("nothing to revise: name at least one field")
    with store.transaction():
        for field, value in updates.items():
            store.update_field("controlled_documents", field, value, document_id)
        store.audit(
            "documents.document_revised",
            "controlled_document",
            document_id,
            ", ".join(sorted(updates)),
        )
    return get_document(store, document_id)


@transactional
def submit_document(store: Store, document_id: int) -> ControlledDocument:
    """Send a draft for review; nothing governs from draft."""
    document = get_document(store, document_id)
    return _move_document(
        store,
        document,
        "in_review",
        action="documents.document_submitted",
        detail=f"version={document.version_label} owner={document.owner}",
    )


@transactional
def return_document(store: Store, document_id: int, *, reason: str = "") -> ControlledDocument:
    """Send a document back from review to draft for rework.

    The reviewer's reason appends to notes when given, so the
    next draft answers the objection that stopped this one.
    """
    document = get_document(store, document_id)
    recorded = validation.optional_text("reason", reason, max_length=300)
    extra: dict[str, object] = {}
    if recorded:
        extra["notes"] = _append_note(document.notes, f"returned: {recorded}")
    return _move_document(
        store,
        document,
        "draft",
        action="documents.document_returned",
        detail=recorded or "returned for rework",
        extra=extra,
    )


@transactional
def make_effective(
    store: Store,
    document_id: int,
    *,
    effective_date: str | datetime.date | None = None,
    review_due_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> ControlledDocument:
    """Put a reviewed document in force, retiring its predecessor.

    Effect is dated today unless honestly backdated, never in
    the future, and the review date -- planned in draft or
    supplied here -- must fall after it. A declared predecessor
    must still be effective and becomes superseded in this same
    transaction, moved first so the one-live-title index never
    sees two governors; an undeclared rival with the same title
    in the same area refuses the move outright.
    """
    document = get_document(store, document_id)
    blockers = effective_blockers(
        store,
        document_id,
        effective_date=effective_date,
        review_due_date=review_due_date,
        today=today,
    )
    if blockers:
        raise errors.RuleRefusedError(
            f"controlled document {document.code} cannot become effective: " + "; ".join(blockers)
        )
    as_of = validation.resolve_today(today)
    effective, review = _effect_dates(document, effective_date, review_due_date, as_of)
    if document.supersedes_id is not None:
        predecessor = get_document(store, document.supersedes_id)
        _move_document(
            store,
            predecessor,
            "superseded",
            action="documents.document_superseded",
            detail=f"superseded by {document.code} {document.version_label}",
        )
    return _move_document(
        store,
        document,
        "effective",
        action="documents.document_effective",
        detail=f"effective={effective} review_due={review}",
        extra={
            "effective_date": effective.isoformat(),
            "review_due_date": review.isoformat() if review else None,
        },
    )


@transactional
def withdraw_document(store: Store, document_id: int, *, reason: str) -> ControlledDocument:
    """Retire a draft or live document, reason kept in its notes.

    Withdrawal is how an instruction stops governing without a
    successor -- the practice ended, the form was replaced by a
    system screen, the policy lapsed. The reason appends to
    notes so anyone reading the retired text learns why it died.
    """
    document = get_document(store, document_id)
    recorded = validation.require_reason(reason)
    return _move_document(
        store,
        document,
        "withdrawn",
        action="documents.document_withdrawn",
        detail=recorded,
        extra={"notes": _append_note(document.notes, f"withdrawn: {recorded}")},
    )


@transactional
def acknowledge_document(
    store: Store,
    *,
    code: str,
    document_id: int,
    staff_name: str,
    acknowledged_date: str | datetime.date | None = None,
    training_required: bool | int = False,
    training_completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> DocumentAcknowledgement:
    """Record one reader's signature against an effective text.

    The date defaults to today, never sits in the future, and
    cannot predate the version it certifies. Training may be
    completed the same day it is signed for, but never before
    the signature and never without being required.
    """
    document = get_document(store, document_id)
    name = validation.require_text("staff_name", staff_name, max_length=120)
    blockers = acknowledgement_blockers(
        store,
        document_id,
        staff_name=name,
        acknowledged_date=acknowledged_date,
        training_required=training_required,
        training_completed_date=training_completed_date,
        today=today,
    )
    if blockers:
        joined = "; ".join(blockers)
        if any(blocker.startswith("duplicate acknowledgement") for blocker in blockers):
            raise errors.ConflictError(joined)
        raise errors.RuleRefusedError(f"acknowledgement against {document.code} refused: {joined}")
    as_of = validation.resolve_today(today)
    acknowledged = _acknowledged_on(acknowledged_date, as_of)
    completed = validation.optional_date("training_completed_date", training_completed_date)
    acknowledgement_id = store.create_coded_record(
        "document_acknowledgements",
        code,
        {
            "document_id": document_id,
            "staff_name": name,
            "acknowledged_date": acknowledged.isoformat(),
            "training_required": _training_flag(training_required),
            "training_completed_date": completed.isoformat() if completed else None,
        },
        "document acknowledgement",
        "documents.acknowledgement_recorded",
        "document_acknowledgement",
    )
    return get_acknowledgement(store, acknowledgement_id)


@transactional
def complete_training(
    store: Store,
    acknowledgement_id: int,
    *,
    training_completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> DocumentAcknowledgement:
    """Date the teaching a signature promised, closing the debt.

    Only an outstanding requirement completes: training nobody
    required, or already dated, refuses rather than overwriting
    the first honest completion date.
    """
    acknowledgement = get_acknowledgement(store, acknowledgement_id)
    if not acknowledgement.training_required:
        raise errors.RuleRefusedError(
            f"acknowledgement {acknowledgement.code} required no training;"
            " there is nothing to complete"
        )
    if acknowledgement.training_completed_date is not None:
        raise errors.RuleRefusedError(
            f"acknowledgement {acknowledgement.code} training already"
            f" completed {acknowledgement.training_completed_date}"
        )
    completed = validation.optional_past_date(
        "training_completed_date", training_completed_date, today
    )
    if completed < acknowledgement.acknowledged_date:
        raise errors.ValidationError(
            f"training_completed_date {completed} predates"
            f" acknowledged_date {acknowledgement.acknowledged_date}"
        )
    with store.transaction():
        store.update_field(
            "document_acknowledgements",
            "training_completed_date",
            completed.isoformat(),
            acknowledgement_id,
        )
        store.audit(
            "documents.training_completed",
            "document_acknowledgement",
            acknowledgement_id,
            f"staff={acknowledgement.staff_name} completed={completed}",
        )
    return get_acknowledgement(store, acknowledgement_id)


def training_outstanding(
    store: Store, document_id: int | None = None
) -> list[DocumentAcknowledgement]:
    """Signatures still owing teaching, oldest signature first."""
    rows = (
        document_acknowledgements(store, document_id)
        if document_id is not None
        else list_acknowledgements(store, limit=10000)
    )
    owed = [row for row in rows if row.training_outstanding]
    owed.sort(key=lambda row: (row.acknowledged_date, row.staff_name, row.code))
    return owed


__all__ = [
    "ControlledDocument",
    "DocumentAcknowledgement",
    "acknowledge_document",
    "acknowledgement_blockers",
    "complete_training",
    "create_document",
    "document_acknowledgements",
    "effective_blockers",
    "get_acknowledgement",
    "get_acknowledgement_by_code",
    "get_document",
    "get_document_by_code",
    "list_acknowledgements",
    "list_documents",
    "make_effective",
    "return_document",
    "revise_document",
    "submit_document",
    "successor_of",
    "training_outstanding",
    "withdraw_document",
]
