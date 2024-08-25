"""Seed imaging sessions and the trait summaries read from them.

A session photographs one sample from one lot; measurements then
summarise the pictures trait by trait. The camera answers how the
seed looks -- size spread, colour against a reference card, the
share visibly cracked or bored -- a different question from
whether it germinates or what pathogens ride on it, so imaging
evidence sits beside viability and health records, not inside
them.

- The image set lives outside the database; the register holds
  its sha256 checksum, recorded at capture, so re-analysis can
  prove it read the same pictures. A planned session has no
  checksum because it has no pictures, and the schema ties the
  two facts together so neither can be faked independently.
- ``device_name`` is text, not a foreign key: a registry code or
  a bench camera's plain name. A name resolving to retired
  equipment refuses, but an unregistered camera does not block
  honest work -- forcing every phone-on-a-stand into the
  registry first would teach staff to write something plausible
  instead of something true.
- One summary row per trait per session. Re-measuring while
  captured or analysed replaces that row, audit naming the
  superseded mean; after acceptance the rows freeze, because a
  verdict already cited elsewhere must keep the evidence it was
  based on. Better numbers then mean a new session.
- Sample counts are per trait: segmentation fails on touching
  seed, so length may summarise 187 of 200 photographed while
  damage, read by eye, covers all 200. One collapsed count
  would hide exactly the attrition a reviewer should see.
- Acceptance is gated, analysis is not: length, width, and
  damage together, mean damage under the ceiling or a waiver
  reason on the session. Uniformity flags stay advisory -- a
  landrace is allowed to be variable; the flag asks for a look.
- Rejection needs a reason, reachable only after capture, kept
  in the notes under ``[rejected]`` (likewise ``[damage
  waiver]``), where the next curator reads beside the numbers.
- ``seeds_imaged`` cannot exceed the lot: a session claiming
  more seed than the packet holds describes some other packet,
  and every mean downstream would inherit the lie.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.equipment import require_usable_equipment
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class ImagingSession(TimestampedRecord):
    """One photographic sitting over a sample from one lot."""

    code: str
    lot_id: int
    device_name: str
    operator: str
    session_date: datetime.date
    purpose: str
    seeds_imaged: int
    status: str
    image_checksum: str
    notes: str

    @property
    def has_checksum(self) -> bool:
        return bool(self.image_checksum)

    @property
    def is_open(self) -> bool:
        return self.status in declarations.IMAGING_OPEN_STATUSES

    @property
    def measurable(self) -> bool:
        return self.status in declarations.IMAGING_MEASURABLE_STATUSES

    DERIVED = ("has_checksum", "is_open", "measurable")


class SeedMeasurement(TimestampedRecord):
    """Distribution summary of one trait across the imaged sample."""

    session_id: int
    trait: str
    sample_count: int
    mean_value: float
    min_value: float
    max_value: float
    stddev: float

    @property
    def coefficient_of_variation_percent(self) -> float | None:
        """Spread relative to the mean; None at a zero mean, which
        for damage is good news, not infinite variation."""
        return coefficient_of_variation(self.mean_value, self.stddev)

    @property
    def uniformity_flag(self) -> bool:
        cv = self.coefficient_of_variation_percent
        return cv is not None and cv > declarations.IMAGING_CV_FLAG_PERCENT

    DERIVED = ("coefficient_of_variation_percent", "uniformity_flag")


def coefficient_of_variation(mean_value: float, stddev: float) -> float | None:
    """Stddev as a percent of the mean, rounded for display.

    Raw stddevs mislead across traits -- 0.4 mm on a 6 mm seed
    and 0.4 on a colour score differ -- so uniformity uses this
    scale-free ratio in records, reports, and grading alike.
    """
    if mean_value == 0:
        return None
    return round(100.0 * stddev / mean_value, 2)


get_session = make_getter("imaging_sessions", "imaging session", ImagingSession)
get_session_by_code = make_code_getter("imaging_sessions", "imaging session", ImagingSession)
list_sessions = make_lister(
    "imaging_sessions",
    ImagingSession,
    "session_date, code, id",
    {
        "status": declarations.IMAGING_STATUSES,
        "purpose": declarations.IMAGING_PURPOSES,
        "lot_id": None,
        "operator": None,
    },
)
get_measurement = make_getter("seed_measurements", "seed measurement", SeedMeasurement)
list_measurements = make_child_lister(
    "seed_measurements",
    SeedMeasurement,
    "imaging_sessions",
    "imaging session",
    "session_id",
    "trait, id",
)


def _ordered(measurements: list[SeedMeasurement]) -> list[SeedMeasurement]:
    """Trait summaries in bench order, not alphabetical accident."""
    rank = {trait: index for index, trait in enumerate(declarations.IMAGING_TRAITS)}
    return sorted(measurements, key=lambda row: rank[row.trait])


def _append_note(existing: str, label: str, text: str) -> str:
    """Decision text appended under its label, history preserved."""
    entry = f"[{label}] {text}"
    return f"{existing}\n{entry}" if existing else entry


@transactional
def plan_session(
    store: Store,
    *,
    code: str,
    lot_id: int,
    device_name: str,
    operator: str,
    session_date: str | datetime.date,
    seeds_imaged: int,
    purpose: str = "sizing",
    notes: str = "",
    today: datetime.date | None = None,
) -> ImagingSession:
    """Plan a session over a sample drawn from one lot.

    The date must already have arrived -- a plan records today's
    sitting, not next week's diary, and a future date is usually
    a typing slip. Discarded seed is not photographed back into
    evidence, and the lot must hold at least the sample.
    """
    lot = get_lot(store, lot_id)
    if lot.status == "discarded":
        raise RuleRefusedError(f"lot {lot.code} is discarded and cannot be imaged")
    values = validation.field_values(
        "device_name:text160 operator:text80 purpose@IMAGING_PURPOSES"
        " seeds_imaged:int1 notes:opt",
        locals(),
    )
    if int(str(values["seeds_imaged"])) > lot.quantity_seeds:
        raise ValidationError(
            f"seeds_imaged {values['seeds_imaged']} exceeds lot {lot.code}"
            f" quantity {lot.quantity_seeds}"
        )
    require_usable_equipment(store, str(values["device_name"]))
    session_day = validation.parse_past_date("session_date", session_date, today)
    session_id = store.create_coded_record(
        "imaging_sessions",
        code,
        {
            **values,
            "lot_id": lot_id,
            "session_date": session_day.isoformat(),
            "status": "planned",
            "image_checksum": "",
        },
        "imaging session",
        "imaging.plan",
        "imaging_session",
    )
    return get_session(store, session_id)


_move = make_transition(
    "imaging_sessions",
    declarations.IMAGING_TRANSITIONS,
    "imaging session",
    "imaging_session",
    get_session,
)


@transactional
def capture_session(store: Store, session_id: int, *, image_checksum: str) -> ImagingSession:
    """Mark the pictures taken, pinning them to their digest.

    The checksum is required here, not chased afterwards: without
    it the measurements cite an image set nobody can identify
    again. Bare lowercase hex is stored, as elsewhere.
    """
    session = get_session(store, session_id)
    digest = validation.checked_checksum(image_checksum, required=True)
    return _move(
        store,
        session,
        "captured",
        action="imaging.capture",
        detail=f"lot_id={session.lot_id} seeds_imaged={session.seeds_imaged}"
        f" checksum={digest[:12]}...",
        extra={"image_checksum": digest},
    )


@transactional
def record_measurement(
    store: Store,
    session_id: int,
    *,
    trait: str,
    sample_count: int,
    mean_value: float,
    min_value: float,
    max_value: float,
    stddev: float,
) -> SeedMeasurement:
    """Record one trait summary, replacing any earlier reading.

    Replacement is normal while analysis is live (better
    segmentation, a corrected scale bar); the audit entry carries
    the superseded mean. Values must sit in the trait's range
    with min <= mean <= max, or the summary refuses itself.
    """
    session = get_session(store, session_id)
    checked_trait = validation.require_choice("trait", trait, declarations.IMAGING_TRAITS)
    if not session.measurable:
        raise RuleRefusedError(
            f"imaging session {session.code} is {session.status};"
            " measurements record only while captured or analysed"
        )
    count = validation.require_int("sample_count", sample_count, minimum=1)
    if count > session.seeds_imaged:
        raise ValidationError(
            f"sample_count {count} exceeds seeds_imaged {session.seeds_imaged}"
            f" on session {session.code}"
        )
    low, high = declarations.IMAGING_TRAIT_RANGES[checked_trait]
    mean = validation.require_number("mean_value", mean_value, minimum=low, maximum=high)
    minimum = validation.require_number("min_value", min_value, minimum=low, maximum=high)
    maximum = validation.require_number("max_value", max_value, minimum=low, maximum=high)
    spread = validation.require_number("stddev", stddev, minimum=0.0, maximum=high)
    if not minimum <= mean <= maximum:
        raise ValidationError(
            f"{checked_trait} summary must satisfy min <= mean <= max:"
            f" {minimum} <= {mean} <= {maximum} does not hold"
        )
    existing = store.fetch_one(
        "SELECT id, mean_value, sample_count FROM seed_measurements"
        " WHERE session_id = ? AND trait = ?",
        (session_id, checked_trait),
    )
    values: dict[str, object] = {
        "sample_count": count,
        "mean_value": mean,
        "min_value": minimum,
        "max_value": maximum,
        "stddev": spread,
    }
    if existing is None:
        measurement_id = store.insert(
            "seed_measurements", {"session_id": session_id, "trait": checked_trait, **values}
        )
        detail = f"trait={checked_trait} mean={mean} sample_count={count}"
        action = "imaging.measurement"
    else:
        measurement_id = int(existing["id"])
        store.execute(
            "UPDATE seed_measurements SET sample_count = ?, mean_value = ?,"
            " min_value = ?, max_value = ?, stddev = ? WHERE id = ?",
            [count, mean, minimum, maximum, spread, measurement_id],
        )
        detail = (
            f"trait={checked_trait} mean {existing['mean_value']} -> {mean}"
            f" sample_count {existing['sample_count']} -> {count}"
        )
        action = "imaging.measurement_replaced"
    store.audit(action, "imaging_session", session_id, detail)
    return get_measurement(store, measurement_id)


@transactional
def analyse_session(store: Store, session_id: int) -> ImagingSession:
    """Move a capture to analysed once a trait summary exists;
    with no measurement rows the claim is empty and refuses."""
    session = get_session(store, session_id)
    if not list_measurements(store, session_id):
        raise RuleRefusedError(
            f"imaging session {session.code} has no measurements;"
            " record a trait summary before marking it analysed"
        )
    return _move(store, session, "analysed", action="imaging.analyse")


def acceptance_blockers(store: Store, session_id: int, *, waiver_reason: str = "") -> list[str]:
    """Why this session cannot be accepted yet, in plain words.

    Shared by acceptance and its preview so they cannot disagree:
    status, required-trait coverage, and the damage ceiling,
    excused only by a waiver actually supplied.
    """
    session = get_session(store, session_id)
    blockers: list[str] = []
    if session.status != "analysed":
        blockers.append(f"session is {session.status}, not analysed")
    present = {row.trait: row for row in list_measurements(store, session_id)}
    missing = [trait for trait in declarations.IMAGING_REQUIRED_TRAITS if trait not in present]
    if missing:
        blockers.append(f"required trait(s) missing: {', '.join(missing)}")
    damage = present.get("damage_percent")
    if (
        damage is not None
        and damage.mean_value > declarations.IMAGING_DAMAGE_CEILING_PERCENT
        and not waiver_reason.strip()
    ):
        blockers.append(
            f"mean damage {damage.mean_value:.1f}% exceeds the"
            f" {declarations.IMAGING_DAMAGE_CEILING_PERCENT:.0f}% ceiling;"
            " record a waiver reason to accept anyway"
        )
    return blockers


@transactional
def accept_session(store: Store, session_id: int, *, waiver_reason: str = "") -> ImagingSession:
    """Accept the session as the lot's imaging evidence.

    A needed waiver is written into the notes beside the damage
    figure; an unneeded one is not recorded, since decorating a
    clean acceptance invites hunting for a problem never there.
    """
    session = get_session(store, session_id)
    waiver = validation.optional_text("waiver_reason", waiver_reason, max_length=300)
    blockers = acceptance_blockers(store, session_id, waiver_reason=waiver)
    if blockers:
        raise RuleRefusedError(
            f"imaging session {session.code} cannot be accepted: " + "; ".join(blockers)
        )
    damage = next(
        (row for row in list_measurements(store, session_id) if row.trait == "damage_percent"),
        None,
    )
    waiver_used = bool(
        waiver
        and damage is not None
        and damage.mean_value > declarations.IMAGING_DAMAGE_CEILING_PERCENT
    )
    extra: dict[str, object] = {}
    if waiver_used:
        extra["notes"] = _append_note(session.notes, "damage waiver", waiver)
    return _move(
        store,
        session,
        "accepted",
        action="imaging.accept",
        detail=(
            f"damage_mean={damage.mean_value:.1f}% waiver={waiver}"
            if waiver_used and damage is not None
            else "required traits present, damage under ceiling"
        ),
        extra=extra,
    )


@transactional
def reject_session(store: Store, session_id: int, *, reason: str) -> ImagingSession:
    """Reject a captured or analysed session, reason on record.

    Rejection says the pictures cannot be trusted -- blurred
    frame, wrong packet, scale bar missing -- and the required
    reason, kept in the notes, stops the repeat sitting.
    """
    session = get_session(store, session_id)
    recorded = validation.require_reason(reason)
    return _move(
        store,
        session,
        "rejected",
        action="imaging.reject",
        detail=recorded,
        extra={"notes": _append_note(session.notes, "rejected", recorded)},
    )


def session_summary(store: Store, session_id: int) -> dict[str, object]:
    """One session with traits, gaps, flags, and gate standing:
    the reading a curator wants before deciding a verdict."""
    session = get_session(store, session_id)
    lot = get_lot(store, session.lot_id)
    accession = get_accession(store, lot.accession_id)
    measurements = _ordered(list_measurements(store, session_id))
    present = {row.trait for row in measurements}
    damage = next((row for row in measurements if row.trait == "damage_percent"), None)
    blockers = acceptance_blockers(store, session_id)
    return {
        **session.as_dict(),
        "lot_code": lot.code,
        "accession_number": accession.number,
        "measurements": [
            {
                **row.as_dict(),
                "unit": declarations.IMAGING_TRAIT_UNITS[row.trait],
                "required": row.trait in declarations.IMAGING_REQUIRED_TRAITS,
            }
            for row in measurements
        ],
        "traits_present": [row.trait for row in measurements],
        "missing_required_traits": [
            trait for trait in declarations.IMAGING_REQUIRED_TRAITS if trait not in present
        ],
        "damage_mean_percent": damage.mean_value if damage is not None else None,
        "uniformity_flagged_traits": [row.trait for row in measurements if row.uniformity_flag],
        "accept_ready": not blockers,
        "accept_blockers": blockers,
    }


__all__ = [
    "ImagingSession",
    "SeedMeasurement",
    "accept_session",
    "acceptance_blockers",
    "analyse_session",
    "capture_session",
    "coefficient_of_variation",
    "get_measurement",
    "get_session",
    "get_session_by_code",
    "list_measurements",
    "list_sessions",
    "plan_session",
    "record_measurement",
    "reject_session",
    "session_summary",
]
