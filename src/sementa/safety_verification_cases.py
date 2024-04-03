"""Verification observations and discrepancy cases.

An observation is what the verifier found on the shelf, recorded
once; the verdict is derived from condition and count against the
expected seeds frozen at planning, never stated by hand. Anything
worse than intact within tolerance opens a graded discrepancy
case automatically, and the case lifecycle -- investigate,
resolve, or write off with a reason -- is the follow-up obligation
the round creates. Confirmation refreshes the deposit through
the safety lifecycle; discrepancy leaves it untouched until a
curator decides what the finding means for the accession.
Severity bands separate recount noise from stock loss. A small
deviation inside tolerance confirms because hand counts of small
seed are genuinely imprecise; beyond tolerance the case opens
automatically so nobody at the shelf negotiates a finding away.
Major deviation changes regeneration planning and deserves
investigation while the round is the live conversation with the
partner. Critical -- missing, or count collapsed past the band --
holds completion open because the safety promise itself is in
question. Condition outranks arithmetic at every band: mould with
an exact count is still a viability failure, and damage with a
sound count is still recorded so the next verifier knows the
packet was already compromised. Surplus is deviation too, since
an overfull packet may be the wrong packet wearing the right
label. Write-off is deliberately narrow: it closes the case by
accepting the loss and describing the search, while marking the
deposit lost and shipping replacement seed remain separate safety
decisions with their own approvals. Investigation notes accumulate
rather than replace, because the sequence of searches is itself
evidence when a loss is later questioned by auditors or partners.
Observation shape rules protect denominators. A missing packet
cannot hold observed seeds, zero observed is missing by another
name, and count methods must count every packet found. Visual and
germination methods may confirm without a full count because their
evidence is seal integrity or viability, but condition still
governs: a mouldy packet observed visually is discrepant however
tidy its seal. Dates are checked against round start and today
because shelf evidence recorded before the visit or in the future
is not evidence at all. Deposit status is rechecked at observation
because a packet returned or lost between planning and visit is
no longer the partner's to produce, and the item should be
removed with a reason rather than observed into a false case.
Replacement planning starts at case closure, not at the next
annual review. A written-off deposit leaves an accession without
the cover its risk assessment required, and every month without
replacement is a month the safety promise is thinner than the
register claims. Resolved cases that confirm seed still exists
refresh verification dates immediately, so coverage improves the
day evidence arrives rather than at round completion. Minor cases
that ride on as follow-up are reviewed at the next round against
that site, with the previous finding in hand, so small deviations
cannot quietly become the new normal packet by packet.
"""

import datetime

from sementa import declarations, safety, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import record_from_row
from sementa.safety_verification import (
    ELIGIBLE_DEPOSIT_STATUSES,
    DiscrepancyCase,
    VerificationItem,
    VerificationRound,
    deviation_percent,
    get_case,
    get_item,
    get_round,
    severity_for,
)
from sementa.store import Store, transactional


def case_for_item(store: Store, item_id: int) -> DiscrepancyCase | None:
    """The discrepancy case one item opened, if it opened one."""
    get_item(store, item_id)
    row = store.fetch_one("SELECT * FROM discrepancy_cases WHERE item_id = ?", (item_id,))
    return record_from_row(DiscrepancyCase, row) if row is not None else None


def _check_observation_shape(
    round_row: VerificationRound, condition: str, observed_seeds: int | None
) -> None:
    """Method and condition decide whether a count must be present."""
    if condition == "missing":
        if observed_seeds not in (None, 0):
            raise ValidationError(f"a missing packet cannot hold {observed_seeds} observed seeds")
        return
    if observed_seeds == 0:
        raise ValidationError("zero observed seeds is a missing packet; record it as missing")
    if round_row.method in ("count", "mixed") and observed_seeds is None:
        raise ValidationError(
            f"a {round_row.method} round records observed_seeds for every packet found"
        )


@transactional
def record_observation(
    store: Store,
    item_id: int,
    *,
    condition: str,
    observed_seeds: int | None = None,
    observed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> VerificationItem:
    """Record what the verifier found, and let the verdict follow."""
    item = get_item(store, item_id)
    round_row = get_round(store, item.round_id)
    if round_row.status != "in_progress":
        raise RuleRefusedError(
            f"round {round_row.code} is {round_row.status}; observations need an open shelf visit"
        )
    if item.verdict != "pending":
        raise ConflictError(
            f"item {item_id} already recorded as {item.verdict};"
            " dispute it with a fresh round, not an edit"
        )
    found_condition = validation.require_choice(
        "condition", condition, declarations.SAFETY_VERIFICATION_CONDITIONS
    )
    counted = (
        validation.require_int("observed_seeds", observed_seeds, minimum=0)
        if observed_seeds is not None
        else None
    )
    _check_observation_shape(round_row, found_condition, counted)
    when = (
        validation.parse_past_date("observed_date", observed_date, today)
        if observed_date is not None
        else validation.resolve_today(today)
    )
    if round_row.started_date is not None:
        validation.require_date_order("started_date", round_row.started_date, "observed_date", when)
    deposit = safety.get_deposit(store, item.safety_deposit_id)
    if deposit.status not in ELIGIBLE_DEPOSIT_STATUSES:
        raise RuleRefusedError(
            f"deposit {deposit.code} is {deposit.status} and no longer on the partner shelf;"
            " remove the item with a reason instead"
        )
    deviation = deviation_percent(item.expected_seeds, counted) if counted is not None else None
    discrepant = found_condition != "intact" or (
        deviation is not None and deviation > declarations.SAFETY_VERIFICATION_TOLERANCE_PERCENT
    )
    verdict = "discrepancy" if discrepant else "confirmed"
    store.execute(
        "UPDATE verification_items SET observed_seeds = ?, condition = ?,"
        " verdict = ?, observed_date = ?, notes = ? WHERE id = ?",
        (
            counted,
            found_condition,
            verdict,
            when.isoformat(),
            validation.optional_text("notes", notes),
            item_id,
        ),
    )
    store.audit(
        "safety_verification.observed",
        "verification_item",
        item_id,
        f"deposit={deposit.code} condition={found_condition}"
        f" observed={counted} verdict={verdict}",
    )
    if verdict == "confirmed":
        safety.verify_deposit(store, deposit.id, verified_date=when.isoformat(), today=today)
    else:
        severity = severity_for(item.expected_seeds, counted, found_condition)
        store.create_record(
            "discrepancy_cases",
            {
                "item_id": item_id,
                "severity": severity,
                "status": "open",
                "resolution_reason": "",
                "opened_date": when.isoformat(),
                "resolved_date": None,
                "notes": "",
            },
            "safety_verification.case_opened",
            "discrepancy_case",
            f"deposit={deposit.code} severity={severity} condition={found_condition}",
        )
    return get_item(store, item_id)


def _move_case(
    store: Store,
    case: DiscrepancyCase,
    target: str,
    extra: dict[str, object],
    detail: str,
) -> DiscrepancyCase:
    validation.require_transition(
        "discrepancy case",
        str(case.id),
        case.status,
        target,
        declarations.SAFETY_VERIFICATION_CASE_TRANSITIONS,
    )
    # One explicit UPDATE: status and its companion fields must move
    # together or the schema CHECK tying them rejects the row.
    store.execute(
        "UPDATE discrepancy_cases SET status = ?, resolution_reason = ?,"
        " resolved_date = ?, notes = ? WHERE id = ?",
        (
            target,
            extra.get("resolution_reason", case.resolution_reason),
            extra.get(
                "resolved_date",
                case.resolved_date.isoformat() if case.resolved_date else None,
            ),
            extra.get("notes", case.notes),
            case.id,
        ),
    )
    store.audit(f"safety_verification.case_{target}", "discrepancy_case", case.id, detail)
    return get_case(store, case.id)


@transactional
def investigate_case(store: Store, case_id: int, *, notes: str = "") -> DiscrepancyCase:
    """Open -> investigating: somebody is actively chasing the shelf."""
    case = get_case(store, case_id)
    extra: dict[str, object] = {}
    if notes:
        extra["notes"] = validation.optional_text("notes", notes)
    return _move_case(store, case, "investigating", extra, "investigation opened")


def _close_case(
    store: Store,
    case_id: int,
    target: str,
    reason: str,
    resolved_date: str | datetime.date | None,
    today: datetime.date | None,
) -> DiscrepancyCase:
    case = get_case(store, case_id)
    note = validation.require_reason(reason)
    when = (
        validation.parse_past_date("resolved_date", resolved_date, today)
        if resolved_date is not None
        else validation.resolve_today(today)
    )
    validation.require_date_order("opened_date", case.opened_date, "resolved_date", when)
    return _move_case(
        store,
        case,
        target,
        {"resolution_reason": note, "resolved_date": when.isoformat()},
        note,
    )


@transactional
def resolve_case(
    store: Store,
    case_id: int,
    *,
    reason: str,
    resolved_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> DiscrepancyCase:
    """Close a case because the shelf question got an answer."""
    return _close_case(store, case_id, "resolved", reason, resolved_date, today)


@transactional
def write_off_case(
    store: Store,
    case_id: int,
    *,
    reason: str,
    today: datetime.date | None = None,
    resolved_date: str | datetime.date | None = None,
) -> DiscrepancyCase:
    """Close a case by accepting the loss it describes."""
    return _close_case(store, case_id, "written_off", reason, resolved_date, today)


__all__ = [
    "case_for_item",
    "investigate_case",
    "record_observation",
    "resolve_case",
    "write_off_case",
]
