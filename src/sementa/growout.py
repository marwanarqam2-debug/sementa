"""Contract grow-outs: foundation seed multiplied beyond the fence.

Regeneration grows accessions on the bank's own ground, watched
daily. A grow-out hands that job to an outside grower -- a farm,
an institute, a cooperative -- under a season contract, and the
register's problem changes shape: seed leaves, months pass with
only reports coming back, and bulk seed eventually returns (or
does not). Two records carry that distance. The contract states
who grows, where, for which season, and on what payment terms;
each grow-out states one accession planted under it, how much
seed went out, and what came back.

- Planning is cheap, sowing is gated. Grow-outs may be drafted
  against a draft contract while terms are negotiated, but seed
  only goes into soil once the contract is signed and active.
- Activation stamps the signed date, never in the future. A
  contract terminated from draft was never signed, and the record
  says so by leaving the date empty.
- Completion waits for the field. An active contract cannot close
  while any grow-out still owes seed or an explanation; failing
  or cancelling the stragglers is how a bad season ends honestly.
- Harvest is not return. Bulk seed in the grower's store is an
  asset at risk, so harvested and returned are separate states
  with separate weights, and the gap between them is reported.
- Return is a quality gate, not a delivery note. Returned weight
  cannot exceed the harvest, germination must be measured, and a
  result under the declarations floor needs a recorded waiver.
- Failure keeps its reason in the notes, appended, so one
  grow-out reads as a single narrative from dispatch to outcome.
"""

import datetime

from sementa import declarations, errors, validation
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class GrowerContract(TimestampedRecord):
    """One season's agreement with one outside grower."""

    code: str
    grower_name: str
    grower_type: str
    country: str
    contact_email: str
    season_year: int
    payment_terms: str
    signed_date: datetime.date | None
    status: str
    notes: str

    @property
    def live(self) -> bool:
        """Draft or active: the season can still take plantings."""
        return self.status in ("draft", "active")

    @property
    def signed(self) -> bool:
        """Whether paper was ever signed, terminated drafts included."""
        return self.signed_date is not None

    DERIVED = ("live", "signed")


class GrowOut(TimestampedRecord):
    """One accession planted by a contract grower for one season."""

    code: str
    contract_id: int
    accession_id: int
    crop_name: str
    area_hectares: float
    seed_sent_grams: float
    sowing_date: datetime.date | None
    expected_harvest_date: datetime.date
    harvested_date: datetime.date | None
    harvested_grams: float | None
    returned_grams: float | None
    returned_date: datetime.date | None
    germination_percent: float | None
    status: str
    notes: str

    @property
    def open(self) -> bool:
        """Still owes the bank seed, news, or an explanation."""
        return self.status in declarations.GROWOUT_OPEN_STATUSES

    @property
    def multiplication_ratio(self) -> float | None:
        """Returned over sent, once seed is back; None before that."""
        if self.returned_grams is None:
            return None
        return round(self.returned_grams / self.seed_sent_grams, 3)

    @property
    def harvest_grams_per_hectare(self) -> float | None:
        """Bulk yield density, the figure growers argue about."""
        if self.harvested_grams is None:
            return None
        return round(self.harvested_grams / self.area_hectares, 2)

    @property
    def germination_below_floor(self) -> bool | None:
        """Measured germination against the floor; None unmeasured."""
        if self.germination_percent is None:
            return None
        return self.germination_percent < declarations.GROWOUT_GERMINATION_FLOOR

    DERIVED = (
        "open",
        "multiplication_ratio",
        "harvest_grams_per_hectare",
        "germination_below_floor",
    )


get_contract = make_getter("grower_contracts", "grower contract", GrowerContract)
get_contract_by_code = make_code_getter("grower_contracts", "grower contract", GrowerContract)
list_contracts = make_lister(
    "grower_contracts",
    GrowerContract,
    "season_year, grower_name, code, id",
    "status@GROWER_CONTRACT_STATUSES grower_type@GROWER_TYPES"
    " payment_terms@GROWER_PAYMENT_TERMS season_year:int country:country grower_name",
)
get_growout = make_getter("grow_outs", "grow-out", GrowOut)
get_growout_by_code = make_code_getter("grow_outs", "grow-out", GrowOut)
list_growouts = make_lister(
    "grow_outs",
    GrowOut,
    "expected_harvest_date, code, id",
    "status@GROWOUT_STATUSES contract_id:int accession_id:int crop_name",
)
contract_growouts = make_child_lister(
    "grow_outs",
    GrowOut,
    "grower_contracts",
    "grower contract",
    "contract_id",
    "expected_harvest_date, id",
)

_move_contract = make_transition(
    "grower_contracts",
    declarations.GROWER_CONTRACT_TRANSITIONS,
    "grower contract",
    "grower_contract",
    get_contract,
)
_move_growout = make_transition(
    "grow_outs", declarations.GROWOUT_TRANSITIONS, "grow-out", "grow_out", get_growout
)


def _note_with(existing: str, addition: str) -> str:
    """Append to the narrative; earlier entries stay untouched."""
    return f"{existing}\n{addition}" if existing else addition


def growouts_by_status(store: Store, contract_id: int) -> dict[str, int]:
    """One contract's planting counts, every status named at zero."""
    counts = dict.fromkeys(declarations.GROWOUT_STATUSES, 0)
    for planting in contract_growouts(store, contract_id):
        counts[planting.status] += 1
    return counts


def open_growouts(
    store: Store, *, contract_id: int | None = None, status: str | None = None
) -> list[GrowOut]:
    """Plantings still outstanding, soonest expected harvest first."""
    listed = list_growouts(store, contract_id=contract_id, status=status, limit=10000)
    return [planting for planting in listed if planting.open]


def activation_blockers(
    store: Store,
    contract_id: int,
    *,
    signed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> list[str]:
    """Why this contract cannot be signed into activity yet.

    Shared by activation and its preview; a malformed date is an
    input error and raises, while a future date is a blocker the
    preview can name without writing anything.
    """
    contract = get_contract(store, contract_id)
    blockers: list[str] = []
    if contract.status != "draft":
        blockers.append(
            f"contract {contract.code} is {contract.status};"
            " only a draft contract can be activated"
        )
    if signed_date is not None:
        signed = validation.parse_date("signed_date", signed_date)
        if signed > validation.resolve_today(today):
            blockers.append(f"signed_date {signed} is in the future")
    return blockers


def completion_blockers(store: Store, contract_id: int) -> list[str]:
    """Open plantings standing between a contract and completion."""
    contract = get_contract(store, contract_id)
    blockers: list[str] = []
    if contract.status != "active":
        blockers.append(
            f"contract {contract.code} is {contract.status};"
            " only an active contract can be completed"
        )
    for planting in contract_growouts(store, contract_id):
        if planting.open:
            blockers.append(
                f"grow-out {planting.code} is still {planting.status}"
                f" (expected harvest {planting.expected_harvest_date})"
            )
    return blockers


def return_blockers(
    store: Store,
    growout_id: int,
    *,
    returned_grams: float | None = None,
    germination_percent: float | None = None,
    waiver_reason: str = "",
) -> list[str]:
    """Why a proposed return would be refused, item by item.

    The return operation validates raw numbers first (a negative
    weight is bad input), then asks here about the relationships
    only the record can judge: state, harvest ceiling, and the
    germination floor with its waiver. The preview asks the same
    question with whatever figures the curator has so far, so
    missing numbers read as blockers there instead of errors.
    """
    planting = get_growout(store, growout_id)
    blockers: list[str] = []
    if planting.status != "harvested":
        blockers.append(
            f"grow-out {planting.code} is {planting.status};"
            " only a harvested grow-out can be returned"
        )
    if returned_grams is None:
        blockers.append("returned_grams is required")
    elif returned_grams <= 0:
        blockers.append(f"returned_grams must be positive: {returned_grams}")
    elif planting.harvested_grams is not None and returned_grams > planting.harvested_grams:
        blockers.append(
            f"returned_grams {returned_grams} exceeds harvested"
            f" {planting.harvested_grams} for grow-out {planting.code}"
        )
    floor = declarations.GROWOUT_GERMINATION_FLOOR
    if germination_percent is None:
        blockers.append("germination_percent is required on return")
    elif not 0 <= germination_percent <= 100:
        blockers.append(f"germination_percent must be between 0 and 100: {germination_percent}")
    elif germination_percent < floor and not waiver_reason.strip():
        blockers.append(
            f"germination {germination_percent}% is below the {floor}% floor;"
            " a waiver reason is required to bank this lot"
        )
    return blockers


@transactional
def create_contract(
    store: Store,
    *,
    code: str,
    grower_name: str,
    grower_type: str,
    country: str,
    season_year: int,
    payment_terms: str,
    contact_email: str = "",
    notes: str = "",
) -> GrowerContract:
    """Draft a season contract; nothing is signed by creating it."""
    values = validation.field_values(
        "grower_name:text160 grower_type@GROWER_TYPES country:country"
        " contact_email:email season_year:int1950..2100"
        " payment_terms@GROWER_PAYMENT_TERMS notes:opt",
        locals(),
    )
    contract_id = store.create_coded_record(
        "grower_contracts",
        code,
        {**values, "signed_date": None, "status": "draft"},
        "grower contract",
        "growout.contract_created",
        "grower_contract",
    )
    return get_contract(store, contract_id)


@transactional
def activate_contract(
    store: Store,
    contract_id: int,
    *,
    signed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> GrowerContract:
    """Sign a draft contract into activity, stamping the date.

    The signed date defaults to today and may be backdated to the
    day paper actually changed hands, but never postdated: a
    contract cannot authorise sowing before it exists.
    """
    contract = get_contract(store, contract_id)
    signed = validation.optional_past_date("signed_date", signed_date, today)
    blockers = activation_blockers(store, contract_id, signed_date=signed, today=today)
    if blockers:
        raise errors.RuleRefusedError("; ".join(blockers))
    return _move_contract(
        store,
        contract,
        "active",
        action="growout.contract_activated",
        detail=f"grower={contract.grower_name} season={contract.season_year} signed={signed}",
        extra={"signed_date": signed.isoformat()},
    )


@transactional
def complete_contract(store: Store, contract_id: int, *, notes: str = "") -> GrowerContract:
    """Close a season whose plantings have all reached an ending."""
    contract = get_contract(store, contract_id)
    blockers = completion_blockers(store, contract_id)
    if blockers:
        raise errors.RuleRefusedError(
            f"grower contract {contract.code} cannot be completed: " + "; ".join(blockers)
        )
    extra: dict[str, object] = {}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = _note_with(contract.notes, addition)
    return _move_contract(
        store,
        contract,
        "completed",
        action="growout.contract_completed",
        detail=f"grower={contract.grower_name} season={contract.season_year}",
        extra=extra,
    )


@transactional
def terminate_contract(store: Store, contract_id: int, *, reason: str) -> GrowerContract:
    """End a draft or active contract early, reason on the record.

    Open plantings are not silently closed by termination: seed in
    a terminated grower's field still has to be accounted for, and
    the reports keep naming it until each grow-out ends.
    """
    contract = get_contract(store, contract_id)
    recorded = validation.require_reason(reason)
    outstanding = len(open_growouts(store, contract_id=contract_id))
    return _move_contract(
        store,
        contract,
        "terminated",
        action="growout.contract_terminated",
        detail=f"{recorded} open_growouts={outstanding}",
        extra={"notes": _note_with(contract.notes, f"terminated: {recorded}")},
    )


@transactional
def plan_growout(
    store: Store,
    *,
    code: str,
    contract_id: int,
    accession_id: int,
    crop_name: str,
    area_hectares: float,
    seed_sent_grams: float,
    expected_harvest_date: str | datetime.date,
    notes: str = "",
) -> GrowOut:
    """Plan one planting under a live contract for one accession.

    Draft contracts may accumulate plans while terms settle;
    completed and terminated ones may not, because their seasons
    are closed accounts. The expected harvest must sit inside the
    contract's season window (the season year through the end of
    the year after next, for biennials and southern hemispheres),
    which catches the commonest typing error in this domain: a
    harvest date a year adrift from the contract it belongs to.
    """
    contract = get_contract(store, contract_id)
    if not contract.live:
        raise errors.RuleRefusedError(
            f"grower contract {contract.code} is {contract.status};"
            " grow-outs attach only to draft or active contracts"
        )
    store.require_row("accession", "accessions", accession_id)
    expected = validation.parse_date("expected_harvest_date", expected_harvest_date)
    window_start = datetime.date(contract.season_year, 1, 1)
    window_end = datetime.date(contract.season_year + 2, 12, 31)
    if not window_start <= expected <= window_end:
        raise errors.ValidationError(
            f"expected_harvest_date {expected} sits outside the"
            f" {contract.season_year} season window"
            f" ({window_start} to {window_end})"
        )
    values = validation.field_values(
        "crop_name:text120 area_hectares:num0.0001..100000"
        " seed_sent_grams:num0.01..100000000 notes:opt",
        locals(),
    )
    growout_id = store.create_coded_record(
        "grow_outs",
        code,
        {
            **values,
            "contract_id": contract_id,
            "accession_id": accession_id,
            "sowing_date": None,
            "expected_harvest_date": expected.isoformat(),
            "harvested_date": None,
            "harvested_grams": None,
            "returned_grams": None,
            "returned_date": None,
            "germination_percent": None,
            "status": "planned",
        },
        "grow-out",
        "growout.planned",
        "grow_out",
    )
    return get_growout(store, growout_id)


@transactional
def sow_growout(
    store: Store,
    growout_id: int,
    *,
    sowing_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> GrowOut:
    """Record seed going into the grower's soil.

    This is the step the contract gate protects: the contract must
    be active, the sowing cannot be dated in the future, and it
    cannot fall after the harvest it is supposed to produce.
    """
    planting = get_growout(store, growout_id)
    contract = get_contract(store, planting.contract_id)
    if contract.status != "active":
        raise errors.RuleRefusedError(
            f"grower contract {contract.code} is {contract.status};"
            f" grow-out {planting.code} cannot be sown until it is active"
        )
    sown = validation.optional_past_date("sowing_date", sowing_date, today)
    if sown > planting.expected_harvest_date:
        raise errors.ValidationError(
            f"sowing_date {sown} is after expected_harvest_date"
            f" {planting.expected_harvest_date} for grow-out {planting.code}"
        )
    return _move_growout(
        store,
        planting,
        "sown",
        action="growout.sown",
        detail=f"contract={contract.code} sown={sown} area_ha={planting.area_hectares}",
        extra={"sowing_date": sown.isoformat()},
    )


@transactional
def mark_growing(store: Store, growout_id: int, *, notes: str = "") -> GrowOut:
    """Emergence confirmed: the planting is up and being tended."""
    planting = get_growout(store, growout_id)
    extra: dict[str, object] = {}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = _note_with(planting.notes, addition)
    return _move_growout(
        store,
        planting,
        "growing",
        action="growout.growing",
        detail=f"crop={planting.crop_name} expected={planting.expected_harvest_date}",
        extra=extra,
    )


@transactional
def harvest_growout(
    store: Store,
    growout_id: int,
    *,
    harvested_grams: float,
    harvested_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> GrowOut:
    """Weigh the bulk harvest in the grower's store.

    The weight must be positive -- a zero harvest is a failure to
    record with its reason, not a harvest -- and the date cannot
    precede sowing or sit in the future.
    """
    planting = get_growout(store, growout_id)
    grams = validation.require_number(
        "harvested_grams", harvested_grams, minimum=0.01, maximum=1000000000.0
    )
    harvested = validation.optional_past_date("harvested_date", harvested_date, today)
    if planting.sowing_date is not None and harvested < planting.sowing_date:
        raise errors.ValidationError(
            f"harvested_date {harvested} predates sowing_date {planting.sowing_date}"
        )
    return _move_growout(
        store,
        planting,
        "harvested",
        action="growout.harvested",
        detail=f"harvested_grams={grams} harvested={harvested}",
        extra={"harvested_grams": grams, "harvested_date": harvested.isoformat()},
    )


@transactional
def return_growout(
    store: Store,
    growout_id: int,
    *,
    returned_grams: float,
    germination_percent: float,
    returned_date: str | datetime.date | None = None,
    waiver_reason: str = "",
    today: datetime.date | None = None,
) -> GrowOut:
    """Bank the returned seed, germination measured and judged.

    Cleaning losses mean returned weight legitimately trails the
    harvest weight, but it can never exceed it. Germination under
    the floor is refused unless a waiver reason is supplied, in
    which case the reason is appended to the notes beside the
    figure it excused, permanently.
    """
    planting = get_growout(store, growout_id)
    grams = validation.require_number(
        "returned_grams", returned_grams, minimum=0.01, maximum=1000000000.0
    )
    germination = validation.require_number(
        "germination_percent", germination_percent, minimum=0.0, maximum=100.0
    )
    waiver = validation.optional_text("waiver_reason", waiver_reason)
    blockers = return_blockers(
        store,
        growout_id,
        returned_grams=grams,
        germination_percent=germination,
        waiver_reason=waiver,
    )
    if blockers:
        raise errors.RuleRefusedError("; ".join(blockers))
    returned = validation.optional_past_date("returned_date", returned_date, today)
    if planting.harvested_date is not None and returned < planting.harvested_date:
        raise errors.ValidationError(
            f"returned_date {returned} predates harvested_date {planting.harvested_date}"
        )
    extra: dict[str, object] = {
        "returned_grams": grams,
        "returned_date": returned.isoformat(),
        "germination_percent": germination,
    }
    if waiver:
        extra["notes"] = _note_with(
            planting.notes, f"germination waiver ({germination}%): {waiver}"
        )
    return _move_growout(
        store,
        planting,
        "returned",
        action="growout.returned",
        detail=(
            f"returned_grams={grams} germination={germination}" f" sent={planting.seed_sent_grams}"
        ),
        extra=extra,
    )


@transactional
def fail_growout(store: Store, growout_id: int, *, reason: str) -> GrowOut:
    """Record a planting lost, at whatever stage it was lost.

    Drought, flood, pests, a store fire after harvest: the reason
    is the deliverable, because next season's contracting reads
    these notes before trusting the same field again.
    """
    planting = get_growout(store, growout_id)
    recorded = validation.require_reason(reason)
    return _move_growout(
        store,
        planting,
        "failed",
        action="growout.failed",
        detail=f"{recorded} from={planting.status}",
        extra={"notes": _note_with(planting.notes, f"failed: {recorded}")},
    )


@transactional
def cancel_growout(store: Store, growout_id: int, *, reason: str) -> GrowOut:
    """Call a planting off deliberately, before any harvest exists."""
    planting = get_growout(store, growout_id)
    recorded = validation.require_reason(reason)
    return _move_growout(
        store,
        planting,
        "cancelled",
        action="growout.cancelled",
        detail=f"{recorded} from={planting.status}",
        extra={"notes": _note_with(planting.notes, f"cancelled: {recorded}")},
    )


__all__ = [
    "GrowOut",
    "GrowerContract",
    "activate_contract",
    "activation_blockers",
    "cancel_growout",
    "complete_contract",
    "completion_blockers",
    "contract_growouts",
    "create_contract",
    "fail_growout",
    "get_contract",
    "get_contract_by_code",
    "get_growout",
    "get_growout_by_code",
    "growouts_by_status",
    "harvest_growout",
    "list_contracts",
    "list_growouts",
    "mark_growing",
    "open_growouts",
    "plan_growout",
    "return_blockers",
    "return_growout",
    "sow_growout",
    "terminate_contract",
]
