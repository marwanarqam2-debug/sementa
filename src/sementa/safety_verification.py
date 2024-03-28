"""Safety-duplication verification: black-box rounds at partner sites.

A safety deposit is a promise made by paperwork: seed shipped years
ago and assumed present ever since. A round names a partner site and
a sample of its deposits, and each sampled packet is recorded as
found, not as the register hopes it is. Confirmation refreshes the
deposit through the existing safety lifecycle; anything else opens a
graded discrepancy case and leaves the deposit untouched until a
curator decides what the finding means for the accession.

- The sample is drawn oldest-unverified first, never by convenience,
  so neither side can steer the round toward tidy shelves.
- Expected seeds freeze at planning; later deposit edits do not move
  the goalposts while the verifier is standing at the shelf.
- Condition outranks arithmetic: mould with the right count is still
  a discrepancy, and a missing packet is critical at any size.
- Critical cases hold the round open; minor and major cases may
  outlive completion as follow-up visible on the dashboard.
- Observations are recorded once. A disputed reading is settled by a
  fresh round, not by editing the evidence already gathered.
- A lapsed site agreement does not block verification; expired
  paperwork is exactly when shelf evidence matters most.
Sampling discipline is the heart of the design. Oldest-unverified
first bounds the longest silence any packet can accumulate, which
random sampling cannot promise and convenience sampling actively
undermines. Excluding deposits already promised to an open round
prevents two verifiers judging the same packet in overlapping
visits and disagreeing in public. Refusing unfillable samples
protects coverage arithmetic from visits that claim more assurance
than the shelf could provide. Expected counts freeze at planning
because the register continues to change while a round travels:
deposits are adjusted, returned, and replaced, and a moving
expectation would make every deviation arguable. Add and remove
item exist for the honest exceptions -- a deposit discovered to
belong in the sample, a packet already shipped back -- and both
require the round to still be planned, with removals reasoned.
Dispatch requires a named verifier because findings without an
author cannot be questioned, trained, or trusted. Starting a
round is separate from dispatch because partners answer on their
own schedule, and overdue measurement should distinguish our
delay from theirs. Completion blockers are shared with previews
so the rule a curator reads before recording is the rule the
register enforces afterwards, word for word.
Round lifecycle mirrors the physical visit. Planned is paper,
dispatched is a request travelling, in progress is a verifier at
shelves, completed is evidence filed, cancelled is a visit that
will not happen with its reason kept. Separating dispatched from
in progress lets overdue measurement distinguish partner delay
from verifier delay, which matters for fair partner reviews.
Sample size is recorded against eligible deposits so coverage
context survives even when the site later grows or shrinks.
Method is chosen at planning because visual, count, germination,
and mixed rounds produce different evidence and different partner
workloads; changing method mid-round would make items incomparable.
"""

import datetime

from sementa import declarations, safety, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord, records_from_rows
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

# Deposits a round may sample: physically at the partner and still
# counted as safety cover. Planned or shipped seed has not arrived,
# and returned or lost seed is no longer the partner's to produce.
ELIGIBLE_DEPOSIT_STATUSES = ("stored", "verified")
_OPEN_ROUND_STATUSES = ("planned", "dispatched", "in_progress")


class VerificationRound(TimestampedRecord):
    """One sampled shelf-check against one partner site."""

    code: str
    partner_site_id: int
    scheduled_date: datetime.date
    status: str
    sample_size: int
    method: str
    verifier: str
    dispatched_date: datetime.date | None
    started_date: datetime.date | None
    completed_date: datetime.date | None
    cancelled_reason: str
    notes: str

    @property
    def open(self) -> bool:
        return self.status in _OPEN_ROUND_STATUSES

    DERIVED = ("open",)


class VerificationItem(TimestampedRecord):
    """One sampled deposit and what the verifier found on the shelf."""

    round_id: int
    safety_deposit_id: int
    expected_seeds: int
    observed_seeds: int | None
    condition: str | None
    verdict: str
    observed_date: datetime.date | None
    notes: str

    @property
    def deviation_percent(self) -> float | None:
        if self.observed_seeds is None:
            return None
        return deviation_percent(self.expected_seeds, self.observed_seeds)

    DERIVED = ("deviation_percent",)


class DiscrepancyCase(TimestampedRecord):
    """The follow-up obligation one discrepant item creates."""

    item_id: int
    severity: str
    status: str
    resolution_reason: str
    opened_date: datetime.date
    resolved_date: datetime.date | None
    notes: str

    @property
    def unresolved(self) -> bool:
        return self.status in ("open", "investigating")

    DERIVED = ("unresolved",)


get_round = make_getter("verification_rounds", "verification round", VerificationRound)
get_round_by_code = make_code_getter("verification_rounds", "verification round", VerificationRound)
list_rounds = make_lister(
    "verification_rounds",
    VerificationRound,
    "scheduled_date DESC, code",
    {
        "status": declarations.SAFETY_VERIFICATION_ROUND_STATUSES,
        "partner_site_id": None,
        "method": declarations.SAFETY_VERIFICATION_METHODS,
    },
)
get_item = make_getter("verification_items", "verification item", VerificationItem)
list_items = make_child_lister(
    "verification_items",
    VerificationItem,
    "verification_rounds",
    "verification round",
    "round_id",
    "id",
)
get_case = make_getter("discrepancy_cases", "discrepancy case", DiscrepancyCase)
list_cases = make_lister(
    "discrepancy_cases",
    DiscrepancyCase,
    "opened_date, id",
    {
        "status": declarations.SAFETY_VERIFICATION_CASE_STATUSES,
        "severity": declarations.SAFETY_VERIFICATION_SEVERITIES,
    },
)


def deviation_percent(expected_seeds: int, observed_seeds: int) -> float:
    """Shortfall or surplus as a share of expectation, one decimal."""
    return round(100.0 * abs(observed_seeds - expected_seeds) / expected_seeds, 1)


def severity_for(expected_seeds: int, observed_seeds: int | None, condition: str) -> str:
    """Grade a discrepancy by condition first, then count collapse."""
    if condition == "missing":
        return "critical"
    deviation = (
        deviation_percent(expected_seeds, observed_seeds) if observed_seeds is not None else 0.0
    )
    if deviation > declarations.SAFETY_VERIFICATION_CRITICAL_DEVIATION_PERCENT:
        return "critical"
    if deviation > declarations.SAFETY_VERIFICATION_MAJOR_DEVIATION_PERCENT:
        return "major"
    if condition == "mouldy":
        return "major"
    return "minor"


def select_sample(
    store: Store, partner_site_id: int, sample_size: int
) -> list[safety.SafetyDeposit]:
    """The deterministic sample a round at this site would draw."""
    safety.get_site(store, partner_site_id)
    wanted = validation.require_int("sample_size", sample_size, minimum=1, maximum=10000)
    rows = store.fetch_all(
        "SELECT dep.* FROM safety_deposits AS dep"
        " WHERE dep.site_id = ? AND dep.status IN ('stored','verified')"
        " AND NOT EXISTS (SELECT 1 FROM verification_items AS item"
        "   JOIN verification_rounds AS rnd ON rnd.id = item.round_id"
        "   WHERE item.safety_deposit_id = dep.id"
        "   AND rnd.status IN ('planned','dispatched','in_progress'))"
        " ORDER BY dep.last_verified_date IS NOT NULL,"
        " dep.last_verified_date, dep.code, dep.id LIMIT ?",
        (partner_site_id, wanted),
    )
    return records_from_rows(safety.SafetyDeposit, rows)


def _insert_item(store: Store, round_id: int, deposit: safety.SafetyDeposit) -> int:
    return store.create_record(
        "verification_items",
        {
            "round_id": round_id,
            "safety_deposit_id": deposit.id,
            "expected_seeds": deposit.quantity_seeds,
            "observed_seeds": None,
            "condition": None,
            "verdict": "pending",
            "observed_date": None,
            "notes": "",
        },
        "safety_verification.item_sampled",
        "verification_round",
        f"deposit={deposit.code} expected={deposit.quantity_seeds}",
    )


@transactional
def plan_round(
    store: Store,
    *,
    code: str,
    partner_site_id: int,
    scheduled_date: str | datetime.date,
    sample_size: int,
    method: str = "visual",
    verifier: str = "",
    notes: str = "",
) -> VerificationRound:
    """Plan a round and draw its sample in the same transaction."""
    site = safety.get_site(store, partner_site_id)
    values = validation.field_values(
        "scheduled_date:date method@SAFETY_VERIFICATION_METHODS" " verifier:opt160 notes:opt",
        scheduled_date=scheduled_date,
        method=method,
        verifier=verifier,
        notes=notes,
    )
    sample = select_sample(store, partner_site_id, sample_size)
    if len(sample) < sample_size:
        raise RuleRefusedError(
            f"site {site.code} has {len(sample)} eligible deposit(s) free to sample,"
            f" fewer than the requested sample of {sample_size}"
        )
    round_id = store.create_coded_record(
        "verification_rounds",
        code,
        {
            **values,
            "partner_site_id": partner_site_id,
            "status": "planned",
            "sample_size": sample_size,
        },
        "verification round",
        "safety_verification.round_planned",
    )
    for deposit in sample:
        _insert_item(store, round_id, deposit)
    return get_round(store, round_id)


@transactional
def add_item(store: Store, round_id: int, *, safety_deposit_id: int) -> VerificationItem:
    """Add one named deposit to a planned round, beyond the sample."""
    round_row = get_round(store, round_id)
    if round_row.status != "planned":
        raise RuleRefusedError(
            f"round {round_row.code} is {round_row.status}; items join only while planned"
        )
    deposit = safety.get_deposit(store, safety_deposit_id)
    if deposit.site_id != round_row.partner_site_id:
        raise ValidationError(
            f"deposit {deposit.code} sits at site {deposit.site_id},"
            f" not this round's site {round_row.partner_site_id}"
        )
    if deposit.status not in ELIGIBLE_DEPOSIT_STATUSES:
        raise RuleRefusedError(
            f"deposit {deposit.code} is {deposit.status} and cannot be verified on a shelf"
        )
    clash = store.fetch_one(
        "SELECT item.id AS item_id, rnd.code AS round_code"
        " FROM verification_items AS item"
        " JOIN verification_rounds AS rnd ON rnd.id = item.round_id"
        " WHERE item.safety_deposit_id = ?"
        " AND rnd.status IN ('planned','dispatched','in_progress')",
        (safety_deposit_id,),
    )
    if clash is not None:
        raise ConflictError(
            f"deposit {deposit.code} is already sampled in open round {clash['round_code']}"
        )
    item_id = _insert_item(store, round_id, deposit)
    store.update_field("verification_rounds", "sample_size", round_row.sample_size + 1, round_id)
    return get_item(store, item_id)


@transactional
def remove_item(store: Store, item_id: int, *, reason: str = "") -> VerificationRound:
    """Drop a pending item whose deposit can no longer be produced."""
    item = get_item(store, item_id)
    round_row = get_round(store, item.round_id)
    if item.verdict != "pending":
        raise RuleRefusedError("an observed item is evidence and cannot be removed")
    if round_row.status != "planned":
        note = validation.require_reason(reason)
        deposit = safety.get_deposit(store, item.safety_deposit_id)
        if deposit.status in ELIGIBLE_DEPOSIT_STATUSES:
            raise RuleRefusedError(
                f"deposit {deposit.code} is still {deposit.status};"
                " a dispatched sample only shrinks when the deposit leaves the shelf"
            )
        detail = note
    else:
        detail = validation.optional_text("reason", reason, max_length=300)
    if len(list_items(store, round_row.id)) <= 1:
        raise RuleRefusedError(
            f"round {round_row.code} would be left with no sample; cancel it instead"
        )
    store.execute("DELETE FROM verification_items WHERE id = ?", (item_id,))
    store.update_field(
        "verification_rounds", "sample_size", round_row.sample_size - 1, round_row.id
    )
    store.audit(
        "safety_verification.item_removed",
        "verification_round",
        round_row.id,
        f"deposit_id={item.safety_deposit_id} {detail}".strip(),
    )
    return get_round(store, round_row.id)


def _move_round(
    store: Store,
    round_row: VerificationRound,
    target: str,
    extra: dict[str, object],
    detail: str = "",
) -> VerificationRound:
    store.transition_record(
        "verification_rounds",
        round_row,
        target,
        declarations.SAFETY_VERIFICATION_ROUND_TRANSITIONS,
        label="verification round",
        action=f"safety_verification.round_{target}",
        entity="verification_round",
        detail=detail or f"{round_row.status} -> {target}",
        extra=extra,
    )
    return get_round(store, round_row.id)


@transactional
def dispatch_round(
    store: Store,
    round_id: int,
    *,
    dispatched_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> VerificationRound:
    """Planned -> dispatched: the partner is asked to produce packets."""
    round_row = get_round(store, round_id)
    if not round_row.verifier:
        raise RuleRefusedError(
            f"round {round_row.code} names no verifier; dispatch needs an accountable person"
        )
    when = (
        validation.parse_past_date("dispatched_date", dispatched_date, today)
        if dispatched_date is not None
        else validation.resolve_today(today)
    )
    return _move_round(store, round_row, "dispatched", {"dispatched_date": when.isoformat()})


@transactional
def start_round(
    store: Store,
    round_id: int,
    *,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> VerificationRound:
    """Dispatched -> in progress: shelf work has actually begun."""
    round_row = get_round(store, round_id)
    when = (
        validation.parse_past_date("started_date", started_date, today)
        if started_date is not None
        else validation.resolve_today(today)
    )
    if round_row.dispatched_date is not None:
        validation.require_date_order(
            "dispatched_date", round_row.dispatched_date, "started_date", when
        )
    return _move_round(store, round_row, "in_progress", {"started_date": when.isoformat()})


def round_blockers(store: Store, round_id: int) -> list[str]:
    """Why this round cannot complete yet, in curator language."""
    round_row = get_round(store, round_id)
    if round_row.status == "completed":
        return []  # completion already happened; nothing blocks it now
    blockers: list[str] = []
    if round_row.status != "in_progress":
        blockers.append(f"round is {round_row.status}, not in_progress")
    items = list_items(store, round_id)
    if not items:
        blockers.append("round has no sampled items left")
    pending = [item for item in items if item.verdict == "pending"]
    if pending:
        blockers.append(f"{len(pending)} item(s) still pending observation")
    critical = store.count(
        "discrepancy_cases",
        "severity = 'critical' AND status IN ('open','investigating')"
        " AND item_id IN (SELECT id FROM verification_items WHERE round_id = ?)",
        (round_id,),
    )
    if critical:
        blockers.append(
            f"{critical} critical discrepancy case(s) unresolved;"
            " resolve or write off before completing"
        )
    return blockers


@transactional
def complete_round(
    store: Store,
    round_id: int,
    *,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> VerificationRound:
    """In progress -> completed, once every shelf question is answered."""
    round_row = get_round(store, round_id)
    blockers = round_blockers(store, round_id)
    if blockers:
        raise RuleRefusedError(f"round {round_row.code} cannot complete: " + "; ".join(blockers))
    when = (
        validation.parse_past_date("completed_date", completed_date, today)
        if completed_date is not None
        else validation.resolve_today(today)
    )
    if round_row.started_date is not None:
        validation.require_date_order(
            "started_date", round_row.started_date, "completed_date", when
        )
    return _move_round(store, round_row, "completed", {"completed_date": when.isoformat()})


@transactional
def cancel_round(store: Store, round_id: int, *, reason: str) -> VerificationRound:
    """Cancel an open round with the reason kept beside its sample."""
    round_row = get_round(store, round_id)
    note = validation.require_reason(reason)
    return _move_round(store, round_row, "cancelled", {"cancelled_reason": note}, detail=note)


__all__ = [
    "ELIGIBLE_DEPOSIT_STATUSES",
    "DiscrepancyCase",
    "VerificationItem",
    "VerificationRound",
    "add_item",
    "cancel_round",
    "complete_round",
    "deviation_percent",
    "dispatch_round",
    "get_case",
    "get_item",
    "get_round",
    "get_round_by_code",
    "list_cases",
    "list_items",
    "list_rounds",
    "plan_round",
    "remove_item",
    "round_blockers",
    "select_sample",
    "severity_for",
    "start_round",
]
