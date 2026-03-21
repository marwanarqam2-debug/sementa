"""Disposal depth: briefings, order quality, and gated-move previews.

The reports queue; this module judges and rehearses. A briefing
turns the three waits -- approval, execution, certificate -- into a
sentence a manager can repeat, with the sharpest queue named first.
Order quality grades how well an open order's own house is kept:
dated, manifested, moving. Previews rehearse approval and execution
against the same blocker logic the operations enforce, so a preview
that says ready and an operation that refuses is a bug, never a
difference of opinion.

Quality grading in practice:

- Grade orders that still demand action: requested, approved, or
  executed awaiting its certificate. Certified, rejected, and
  cancelled orders are history, and grading history teaches nothing.
- An approved order past its date costs most; the decision was
  made and the seed is still there, which is the failure this
  domain exists to prevent.
- An empty manifest costs heavily at any open stage: an order
  naming no seed is either a placeholder somebody forgot or a
  destruction that cannot be proved line by line.
- Missing scheduled dates and missing notes cost less but still
  cost: the first blocks approval, the second blocks the next
  reader from understanding why this seed had to go.
"""

import datetime

from sementa import (
    declarations,
    disposal,
    disposal_guidance,
    disposal_reports,
    guidance,
    validation,
)
from sementa.store import Store

# Guidance words live in disposal_guidance; accessors re-exported
# here because the CLI asks the depth module, as other domains do.
checklist = disposal_guidance.checklist
glossary = disposal_guidance.glossary
frequently_asked = disposal_guidance.frequently_asked


def _position_reading(
    stale_pending: int, overdue: int, stale_uncertified: int, open_count: int
) -> str:
    """The one-sentence version of the destruction position."""
    if open_count == 0:
        return "no destruction order is open; condemned seed is not waiting anywhere"
    if overdue:
        return (
            f"{overdue} approved destruction(s) missed their scheduled date;"
            " rebook the method and crew before the seed is forgotten in place"
        )
    if stale_uncertified:
        return (
            f"{stale_uncertified} executed destruction(s) still lack certificates;"
            " chase the paperwork while witnesses and contractors remember"
        )
    if stale_pending:
        return (
            f"{stale_pending} destruction request(s) await approval too long;"
            " a second person must judge them or the seed stays in limbo"
        )
    return f"{open_count} destruction order(s) open, none stale; keep the queues moving"


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The destruction position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    pending = disposal_reports.pending_approvals(store, today=as_of)
    overdue = disposal_reports.overdue_executions(store, today=as_of)
    uncertified = disposal_reports.uncertified_executions(store, today=as_of)
    open_orders = disposal.open_orders(store)
    stale_pending = sum(1 for row in pending if row["stale"])
    stale_uncertified = sum(1 for row in uncertified if row["stale"])
    return {
        "as_of": as_of.isoformat(),
        "reading": _position_reading(
            stale_pending, len(overdue), stale_uncertified, len(open_orders)
        ),
        "open_orders": len(open_orders),
        "pending_approvals": len(pending),
        "stale_pending_approvals": stale_pending,
        "overdue_executions": len(overdue),
        "uncertified_executions": len(uncertified),
        "stale_uncertified": stale_uncertified,
        "seeds_awaiting_destruction": sum(
            disposal.order_seed_total(store, order.id)
            for order in open_orders
            if order.status in declarations.DESTRUCTION_ATTACHABLE_STATUSES
        ),
        "seeds_destroyed_by_year": disposal_reports.seeds_destroyed_by_year(store),
        "reason_breakdown": disposal_reports.reason_breakdown(store),
    }


def order_briefing(
    store: Store, order_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One order's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = disposal_reports.order_summary(store, order_id, today=as_of)
    order = disposal.get_order(store, order_id)
    seeds = int(str(summary["total_seeds"]))
    if order.status == "requested":
        age = max(0, (as_of - disposal.requested_on(order)).days)
        reading = (
            f"requested by {order.requested_by} {age} day(s) ago;"
            f" {seeds} seed(s) await a second person's approval"
        )
    elif order.status == "approved":
        late = order.scheduled_date is not None and order.scheduled_date < as_of
        reading = (
            f"approved by {order.approved_by} for {order.scheduled_date};"
            f" {seeds} seed(s) await witnessed execution"
            + ("; the date has passed" if late else "")
        )
    elif order.status == "executed":
        waited = (as_of - order.executed_date).days if order.executed_date else 0
        reading = (
            f"destroyed on {order.executed_date} before witness {order.witness};"
            f" certificate still owed after {waited} day(s)"
        )
    elif order.status == "certified":
        reading = (
            f"certified under {order.certificate_reference};"
            f" {seeds} seed(s) destroyed and proved"
        )
    else:
        reading = f"{order.status}; {seeds} seed(s) remain in stock and on the manifest"
    return {**summary, "reading": reading}


def order_quality(
    store: Store, order_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one order that still demands action."""
    as_of = validation.resolve_today(today)
    order = disposal.get_order(store, order_id)
    items = disposal.order_items(store, order_id)
    grade = guidance.Deductions()
    overdue_days = (
        (as_of - order.scheduled_date).days
        if order.status == "approved" and order.scheduled_date is not None
        else 0
    )
    grade.deduct(
        30.0,
        f"approved destruction {overdue_days} day(s) past its scheduled date",
        when=overdue_days > 0,
    )
    grade.deduct(
        20.0,
        "manifest is empty; no seed is named for destruction",
        when=order.status in declarations.DESTRUCTION_ATTACHABLE_STATUSES and not items,
    )
    age = max(0, (as_of - disposal.requested_on(order)).days)
    grade.deduct(
        20.0,
        f"request awaiting approval for {age} days",
        when=order.status == "requested" and age > declarations.DISPOSAL_APPROVAL_STALE_DAYS,
    )
    waited = (as_of - order.executed_date).days if order.executed_date is not None else 0
    grade.deduct_all(
        [
            (
                20.0,
                f"executed {waited} days ago and still uncertified",
                order.status == "executed"
                and waited > declarations.DISPOSAL_CERTIFICATE_STALE_DAYS,
            ),
            (
                8.0,
                "executed but awaiting its certificate reference",
                order.status == "executed"
                and waited <= declarations.DISPOSAL_CERTIFICATE_STALE_DAYS,
            ),
            (
                10.0,
                "no scheduled date; approval has no date to commit to",
                order.status == "requested" and order.scheduled_date is None,
            ),
        ]
    )
    variance = order.schedule_variance_days
    grade.deduct(
        10.0,
        f"executed {variance} days after the scheduled date",
        when=variance is not None and variance > 30,
    )
    grade.deduct(
        5.0,
        "no notes; the reasoning behind this destruction is unrecorded",
        when=not order.notes,
    )
    return grade.payload(
        "order_code",
        order.code,
        status=order.status,
        reason=order.reason,
        method=order.method,
        item_count=len(items),
        total_seeds=sum(item.quantity_seeds for item in items),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every order still demanding action, worst first: the call list."""
    return guidance.portfolio(store, disposal.open_orders(store), order_quality, today=today)


def approve_preview(
    store: Store,
    order_id: int,
    *,
    approved_by: str = "",
    scheduled_date: str | datetime.date | None = None,
) -> dict[str, object]:
    """Whether approval would land, and what stands in its way."""
    order = disposal.get_order(store, order_id)
    blockers = disposal.approval_blockers(
        store, order, approved_by=approved_by, scheduled_date=scheduled_date
    )
    effective = disposal.effective_scheduled_date(order, scheduled_date)
    return {
        "order_code": order.code,
        "status": order.status,
        "requested_by": order.requested_by,
        "approved_by": approved_by.strip() or None,
        "scheduled_date": effective.isoformat() if effective is not None else None,
        "item_count": len(disposal.order_items(store, order_id)),
        "total_seeds": disposal.order_seed_total(store, order_id),
        "ready": not blockers,
        "blockers": blockers,
    }


def execute_preview(
    store: Store,
    order_id: int,
    *,
    witness: str = "",
    executed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether execution would land, manifest and witness checked."""
    as_of = validation.resolve_today(today)
    order = disposal.get_order(store, order_id)
    blockers = disposal.execution_blockers(
        store, order, witness=witness, executed_date=executed_date, today=as_of
    )
    return {
        "order_code": order.code,
        "status": order.status,
        "requested_by": order.requested_by,
        "approved_by": order.approved_by,
        "witness": witness.strip() or None,
        "scheduled_date": order.scheduled_date.isoformat()
        if order.scheduled_date is not None
        else None,
        "days_overdue": max(0, (as_of - order.scheduled_date).days)
        if order.status == "approved" and order.scheduled_date is not None
        else 0,
        "item_count": len(disposal.order_items(store, order_id)),
        "total_seeds": disposal.order_seed_total(store, order_id),
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the disposal reports."""
    return {
        "approval_stale_days": declarations.DISPOSAL_APPROVAL_STALE_DAYS,
        "execution_warning_days": declarations.DISPOSAL_EXECUTION_WARNING_DAYS,
        "certificate_stale_days": declarations.DISPOSAL_CERTIFICATE_STALE_DAYS,
        "reasons": list(declarations.DESTRUCTION_REASONS),
        "methods": list(declarations.DESTRUCTION_METHODS),
        "thresholds": {
            "pending_ageing": "days since the request entered the register",
            "overdue_execution": "approved with the scheduled date already past",
            "uncertified_ageing": "days since the executed date, certificate owed",
            "seeds_destroyed": "executed and certified orders counted alike",
            "breakdown_shares": "share of seeds destroyed, never of seeds requested",
        },
        "notes": [
            "Approver and witness are never the requester, however spelt.",
            "Approval commits to a scheduled date, named then or earlier.",
            "Items attach only before execution; the manifest then freezes.",
            "One manifest line per lot; a second line is a second order.",
            "A line never claims more seed than its lot holds, twice checked.",
            "Empty manifests cannot execute; there would be nothing to prove.",
            "Early and late executions record their true variance.",
            "Executed without a certificate is a claim, still queued.",
            "Rejection and cancellation keep their grounds in the notes.",
            "Discarded lots cannot be destroyed a second time on paper.",
            "Execution does not move lot stock; adjustments own quantities.",
            "Previews share blocker logic with the operations they rehearse.",
            "Trend reads executed years whole, certification beside seed.",
            "Requester summaries separate training needs from blame.",
            "Adherence judges planning honesty, early beside late.",
            "Backlog orders waits by age, longest-stuck first.",
            "Stale approvals outrank paperwork queues each morning.",
            "Residue inspection closes methods that leave remains.",
            "Photographs before staging settle packet identity disputes.",
            "Distribution requests naming condemned lots are checked first.",
            "Witnesses are agreed before the scheduled date, not on it.",
            "Staged material never shares benches with intake work.",
            "Ash and residue are cooled and inspected before disposal.",
            "Certificate copies live with the order they close.",
            "Evidence packs travel with requests, not after them.",
            "Approval reasoning is recorded, not remembered.",
            "Staged packets are counted twice before sealing.",
            "Witnesses hear start and finish announced on record.",
            "Certificate dates are verified against execution dates.",
            "Year-end turnover reads destroyed beside collected.",
            "Quarantine notices are matched to reasons at approval.",
            "Viability evidence is attached before judgement begins.",
            "Crew bookings are confirmed with the scheduled date.",
            "Ash inspection is recorded where burning leaves residue.",
            "Paper proof is chased while witnesses can be found.",
            "Spared seed returns to ordinary stock visibly.",
            "Ageing queues are read oldest first every morning.",
            "Method mismatches suggest habit replacing judgement.",
            "Collecting discipline prevents tomorrow's surplus orders.",
            "Funder audits read closed orders by year.",
            "Safety duplicates are verified before excess is condemned.",
            "Live stock and condemned packets never share shelves.",
            "Treated seed restricts method choice; record the dressing first.",
            "Autoclave proof is the cycle printout, not the dial setting.",
            "Witnesses call manifest lines aloud as packets go in.",
            "Quarantine and surplus seed never share one order.",
            "Burial records carry depth, coordinates, and water distance.",
            "Chain of custody is signed at every handover of sealed seed.",
            "A mismatched packet at destruction stops the run for a recount.",
            "Certificates are verified against manifest quantities by name.",
            "Fallback dates keep one absence from stranding condemned seed.",
            "Decontamination after infected material is recorded, not assumed.",
            "Deposit terms are destruction law for that material; consent "
            "checked late is consent checked too late.",
            "A biological indicator that survives outranks a dial that "
            "behaved; the load is alive until proved otherwise.",
            "Approval expiry is a safety device, not bureaucracy: "
            "duplicates die and stock moves while orders wait.",
            "Overfilled autoclave loads protect the seed at their centre "
            "from the steam meant to kill it.",
            "Numbered tamper seals turn 'the container looked fine' into "
            "evidence a container was never opened.",
            "Certificate amendments preserve history; silently replaced "
            "copies destroy trust in every other certificate.",
            "Near misses reviewed openly are free lessons; near misses "
            "hidden become next season's incidents.",
            "Vault space recovered, not seed counted, is what destruction "
            "contributes to next season's intake.",
            "Residue that germinates rewrites the order from certified to "
            "failed, however tidy the paperwork was.",
            "Hard-coated dormant seed can outlive careless heat; maceration "
            "removes the embryo's shelter first.",
        ],
    }


__all__ = [
    "approve_preview",
    "briefing",
    "checklist",
    "execute_preview",
    "frequently_asked",
    "glossary",
    "method_notes",
    "order_briefing",
    "order_quality",
    "portfolio_quality",
]
