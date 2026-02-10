"""Document depth: briefings, housekeeping grades, and previews.

The reports count; this module judges. A briefing translates
the review queue and the signature gaps into sentences a
manager can repeat in a meeting, with the next action named.
Document quality grades how well one text's own house is kept
-- review kept, readers signed, training taught -- because a
procedure nobody has re-read or signed governs on paper only.
Previews rehearse the two gated moves, making a document
effective and signing for it, naming every blocker before the
curator commits to the attempt.

Quality grading in practice:

- Grade documents that still demand action: drafts, texts in
  review, and live procedures. Superseded and withdrawn texts
  are history, and grading history teaches nothing.
- An overdue review costs most: staff follow wording nobody
  has re-read against current practice, and an auditor will
  find the date before the owner does.
- An effective document with no acknowledgements costs
  heavily; approval without readers is filing, not control.
- Training outstanding costs per signature, capped, because
  the tenth owed lesson is a system problem the first already
  named.
- A successor whose predecessor is no longer effective, or a
  title clashing with a live rival, costs before approval day
  turns the discovery into an argument.
- Previews share blocker logic with the operations they
  rehearse, so ready here and refused there is a bug.
"""

import datetime

from sementa import (
    declarations,
    documents,
    documents_guidance,
    documents_reports,
    guidance,
    validation,
)
from sementa.store import Store

# Guidance words live in documents_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = documents_guidance.checklist
glossary = documents_guidance.glossary
frequently_asked = documents_guidance.frequently_asked


def _control_reading(overdue: int, unacknowledged: int, training: int, due_soon: int) -> str:
    """The one-sentence version of the document-control position."""
    if not (overdue or unacknowledged or training or due_soon):
        return "every live document reviewed, signed, and taught; control is current"
    if overdue:
        return (
            f"{overdue} effective document(s) govern past their review date;"
            " re-read those before approving anything new"
        )
    if unacknowledged:
        return (
            f"{unacknowledged} effective document(s) have no signatures;"
            " chase readers by name before the next audit does"
        )
    if training:
        return (
            f"{training} signature(s) still owe training; book the teaching"
            " while the change is still fresh"
        )
    return f"{due_soon} review(s) fall due soon; book the re-reads now"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """Document control as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue = documents_reports.overdue_reviews(store, today=as_of)
    queue = documents_reports.review_queue(store, today=as_of)
    due_soon = [row for row in queue if row["due_soon"]]
    coverage = documents_reports.acknowledgement_coverage(store)
    unacknowledged = [row for row in coverage if row["unacknowledged"]]
    training = documents_reports.training_queue(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _control_reading(
            len(overdue), len(unacknowledged), len(training), len(due_soon)
        ),
        "effective_documents": len(documents.list_documents(store, status="effective")),
        "overdue_reviews": [row["code"] for row in overdue],
        "reviews_due_soon": [row["code"] for row in due_soon],
        "unacknowledged_effective": [row["code"] for row in unacknowledged],
        "training_outstanding": len(training),
        "stale_training": sum(1 for row in training if row["stale"]),
        "heaviest_owners": documents_reports.owner_workload(store, today=as_of)[:5],
        "breakdown": documents_reports.area_type_breakdown(store, today=as_of),
    }


def document_briefing(
    store: Store, document_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One document's standing, with a plain-language reading."""
    as_of = validation.resolve_today(today)
    summary = documents_reports.document_summary(store, document_id, today=as_of)
    document = documents.get_document(store, document_id)
    signed = int(str(summary["acknowledged_count"]))
    owed = int(str(summary["training_outstanding"]))
    if document.status == "draft":
        reading = f"draft {document.version_label} owned by {document.owner}; not yet reviewed"
    elif document.status == "in_review":
        blockers = summary["effective_blockers"]
        listed = "; ".join(blockers) if isinstance(blockers, list) and blockers else "none"
        reading = f"in review; blockers to taking effect: {listed}"
    elif document.status == "effective":
        reading = (
            f"effective since {document.effective_date}, review due"
            f" {document.review_due_date}; {signed} signature(s),"
            f" {owed} training debt(s)" + ("; review overdue" if summary["overdue"] else "")
        )
    elif document.status == "superseded":
        reading = (
            f"superseded by {summary['superseded_by_code']};"
            f" {signed} signature(s) stand as history"
        )
    else:
        reading = f"withdrawn; the reason stands in its notes, {signed} signature(s) kept"
    return {**summary, "reading": reading}


def document_quality(
    store: Store, document_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one document demanding action."""
    as_of = validation.resolve_today(today)
    document = documents.get_document(store, document_id)
    summary = documents_reports.document_summary(store, document_id, today=as_of)
    grade = guidance.Deductions()
    days = summary["days_to_review"]
    overdue_days = -int(str(days)) if days is not None and int(str(days)) < 0 else 0
    grade.deduct_all(
        [
            (
                30.0,
                f"review overdue by {overdue_days} day(s) while still governing",
                bool(summary["overdue"]),
            ),
            (
                10.0,
                f"review due in {days} day(s); book the re-read now",
                bool(
                    document.live
                    and days is not None
                    and (0 <= int(str(days)) <= declarations.DOCUMENT_REVIEW_WARNING_DAYS)
                ),
            ),
            (
                15.0,
                "effective with no acknowledgements; approval without readers",
                document.live and (not int(str(summary["acknowledged_count"]))),
            ),
        ]
    )
    owed = int(str(summary["training_outstanding"]))
    grade.deduct(
        min(20.0, 5.0 * owed),
        f"{owed} signature(s) still owing training",
        when=bool(owed),
    )
    blockers = documents.effective_blockers(store, document_id, today=as_of)
    clashes = [blocker for blocker in blockers if "already effective" in blocker]
    grade.deduct(
        15.0,
        "title clashes with a live document in the area: " + "; ".join(clashes),
        when=document.in_flight and bool(clashes),
    )
    stranded = [blocker for blocker in blockers if "only an effective" in blocker]
    grade.deduct_all(
        [
            (
                15.0,
                "declared predecessor no longer effective: " + "; ".join(stranded),
                document.in_flight and bool(stranded),
            ),
            (
                10.0,
                "in review with no review date planned for its life in force",
                document.status == "in_review" and document.review_due_date is None,
            ),
            (
                5.0,
                "no notes; why this version exists is unrecorded",
                not document.notes and (not document.terminal),
            ),
        ]
    )
    return grade.payload(
        "document_code",
        document.code,
        status=document.status,
        area=document.area,
        doc_type=document.doc_type,
        acknowledged_count=summary["acknowledged_count"],
        training_outstanding=owed,
        days_to_review=days,
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every document demanding action, worst first: the call list."""
    demanding = [
        document
        for document in documents.list_documents(store, limit=10000)
        if not document.terminal
    ]
    return guidance.portfolio(store, demanding, document_quality, today=today)


def make_effective_preview(
    store: Store,
    document_id: int,
    *,
    review_due_date: str | datetime.date | None = None,
    effective_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a document would take effect, and what blocks it."""
    document = documents.get_document(store, document_id)
    as_of = validation.resolve_today(today)
    blockers = documents.effective_blockers(
        store,
        document_id,
        effective_date=effective_date,
        review_due_date=review_due_date,
        today=as_of,
    )
    predecessor = (
        documents.get_document(store, document.supersedes_id)
        if document.supersedes_id is not None
        else None
    )
    return {
        "document_code": document.code,
        "status": document.status,
        "version_label": document.version_label,
        "ready": not blockers,
        "blockers": blockers,
        "effective_date": (
            validation.parse_date("effective_date", effective_date).isoformat()
            if effective_date is not None
            else (document.effective_date or as_of).isoformat()
        ),
        "review_due_date": (
            validation.parse_date("review_due_date", review_due_date).isoformat()
            if review_due_date is not None
            else (document.review_due_date.isoformat() if document.review_due_date else None)
        ),
        "supersedes_code": predecessor.code if predecessor else None,
        "supersedes_status": predecessor.status if predecessor else None,
    }


def acknowledge_preview(
    store: Store,
    *,
    document_id: int,
    staff_name: str = "",
    acknowledged_date: str | datetime.date | None = None,
    training_required: bool | int = False,
    training_completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a signature would land, duplicates checked early."""
    document = documents.get_document(store, document_id)
    as_of = validation.resolve_today(today)
    blockers = documents.acknowledgement_blockers(
        store,
        document_id,
        staff_name=staff_name,
        acknowledged_date=acknowledged_date,
        training_required=training_required,
        training_completed_date=training_completed_date,
        today=as_of,
    )
    signatures = documents.document_acknowledgements(store, document_id)
    return {
        "document_code": document.code,
        "status": document.status,
        "staff_name": staff_name.strip() or None,
        "ready": not blockers,
        "blockers": blockers,
        "acknowledged_count": len(signatures),
        "training_outstanding": sum(1 for s in signatures if s.training_outstanding),
        "effective_date": document.effective_date.isoformat() if document.effective_date else None,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the document reports."""
    return {
        "review_warning_days": declarations.DOCUMENT_REVIEW_WARNING_DAYS,
        "training_stale_days": declarations.DOCUMENT_TRAINING_STALE_DAYS,
        "thresholds": {
            "review_queue": "effective documents past review or due"
            " inside the warning window, soonest first",
            "overdue_review": "effective past review_due_date; still"
            " governing until revised, superseded, or withdrawn",
            "coverage": "signature counts and names per live document;"
            " no percentage without a staff roster denominator",
            "training_outstanding": "required training with no"
            " completion date, counted per signature",
            "one_live_title": "a second effective document with the"
            " same title in one area is refused unless superseding it",
        },
        "notes": [
            "Review is a gate, not a courtesy: drafts never govern.",
            "Effect is dated honestly and never in the future.",
            "Supersession retires the predecessor in the same move.",
            "Withdrawal records its reason in the notes, permanently.",
            "Signatures attach to the effective version only.",
            "One signature per person per document, however spelt.",
            "Training completion is dated, never before signing.",
            "Coverage names the unsigned documents, not just counts.",
            "Overdue reviews still govern; improvisation is worse.",
            "Owners answer for wording, reviews, and readers alike.",
            "Previews name blockers with the operations' own logic.",
            "Retired texts stay readable; history is the point.",
            "Horizon groups reviews by quarter before they queue.",
            "Signing trend separates signatures from training proof.",
            "Owner risk ranks stale load, not document counts alone.",
            "Lineage depth shows how often a text has been remade.",
            "Bench copies are replaced at handover, not eventually.",
            "Corridor edits certify nothing and govern nobody.",
            "Coverage is reported beside the document it certifies.",
            "Training debts close before successors take effect.",
            "Review leashes shorten where practice moves fast.",
            "Successor drafting starts before due dates arrive.",
            "Live titles are unique per area, never globally.",
            "New readers define the clarity a procedure must meet.",
            "Requirements and advice are worded differently on purpose.",
            "Software screens change; procedures describe work, not clicks.",
            "Stop conditions protect staff when situations turn unsafe.",
            "Calibration references travel with measurement steps.",
            "Appendices hold examples, never hidden requirements.",
            "Translations are reviewed where staff need them.",
            "Referenced forms are controlled documents themselves.",
            "Operators walk steps aloud during review.",
            "Emergency contacts are verified at every review.",
            "Obsolete copied steps are challenged and removed.",
            "Affected areas are notified before effect day.",
            "Training is scheduled with the announcement, not after.",
            "Old bench copies leave the same day successors govern.",
            "Approver and date are recorded in the register.",
            "Successor links are checked before handover lands.",
            "Changes are explained before signatures are collected.",
            "Questions are welcomed before signing is requested.",
            "Night-shift readers are tracked explicitly.",
            "Long-leave returners re-sign current versions.",
            "Signature audits run against staff lists quarterly.",
            "Competence is assessed, attendance alone proves little.",
            "Trainer and trainee are both documented.",
            "Long absence triggers refresher training.",
            "Incidents become teaching material promptly.",
            "Step numbers let training cite exact instructions.",
            "Warnings sit before the step they guard.",
            "Abbreviations are defined at first use.",
            "Completion records are stated in the procedure.",
            "Duplicate instructions across texts are removed.",
            "Reviewers walk the workplace while reading.",
            "Quantities are checked against calibrated equipment.",
            "Waste routes match disposal practice on paper.",
            "Affected roles are consulted before approval.",
            "Review comments close with recorded decisions.",
            "Review dates avoid audit and harvest weeks.",
            "Successor codes are citable and unique.",
            "Trainers are briefed before readers are chased.",
            "Wall charts update the day effect lands.",
            "Review evidence archives with approval.",
            "Change summaries travel with acknowledgement requests.",
            "Refusals and reasons are recorded honestly.",
            "Safety signatures outrank other queues.",
            "Names verify against current staff lists.",
            "Coverage reports by role, not only totals.",
            "Emergency steps are practised under supervision.",
            "Rare tasks are assessed with simulations.",
            "Trainees pair with experienced readers.",
            "Training questions feed the next revision.",
            "Previews and operations share blocker logic, so ready in "
            "preview and refused in practice is a bug to report, not a "
            "disagreement.",
            "Quality grading weights an overdue review above unsigned "
            "readers above owed training; clear the portfolio in that "
            "order.",
            "Superseded and withdrawn texts are terminal; reviving either "
            "would rewrite which instruction governed on a past date.",
            "A document cannot supersede itself, and the preview names that "
            "blocker before approval is attempted.",
            "Coverage counts signatures per live document without inventing "
            "a percentage where no staff roster denominator exists.",
            "Training stale means owed beyond thirty days from signing; the "
            "debt, not the reader, is what ages.",
            "The review queue opens sixty days before the due date, while "
            "re-reading is still a diary entry.",
            "Owner workload ranks stale reviews, unsigned texts, and "
            "training debts together, not raw document counts.",
            "Horizon grouping shows reviews by future quarter so successor "
            "drafting can be staffed before queues form.",
            "Signing pace separates acknowledgement volume from training "
            "proof; the two curves should converge, not diverge.",
        ],
    }


__all__ = [
    "acknowledge_preview",
    "briefing",
    "checklist",
    "document_briefing",
    "document_quality",
    "frequently_asked",
    "glossary",
    "make_effective_preview",
    "method_notes",
    "portfolio_quality",
]
