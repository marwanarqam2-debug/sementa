"""Vault power resilience: sources, fuel, tests, outages, load.

A seed vault is a promise that -18 degrees holds through the
night, the weekend, and the grid failure nobody scheduled. This
module keeps two records apart on purpose. An energy source is
the plant: grid feed, generator, UPS, or solar array, with its
rated capacity, the zone it serves, and the clocks that apply to
its kind -- a fuel tank and monthly test clock for a generator, a
battery replacement clock for a UPS. An energy event is what
happened to that plant: fuel delivered or burned, a test run
under load, an outage opened and closed, a load reading, a
battery replaced. Clocks live on the source so "what is due" is
one field; evidence lives in events so "prove it" is one list.

- Kind decides the clocks. Only a generator carries fuel or a
  test due date, only a UPS carries battery dates; registration
  refuses a grid feed with a diesel tank or a generator with no
  fuel type, stated once in declarations and mirrored in schema.
- A generator test must record load, duration, and result
  together. A start that was never loaded proves starting, not
  carrying the vault, so any of the three missing refuses the
  record. A failed test takes the source into maintenance in the
  same move; a pass from maintenance returns it to service.
- An outage cannot close without a cause and a restored date and
  time. "Power came back sometime" is how the same fault recurs
  unexamined; closure is the moment the cause is stated.
- Fuel stock cannot go negative and cannot exceed the tank.
  Deliveries that would overfill and draws beyond the level are
  refused with the headroom or shortfall named, so the tank
  gauge and the register can never quietly disagree.
- UPS battery replacement is due tracking, not failure response:
  every UPS carries installed and due dates, and replacement
  resets both in the same move that records the event.
- Retired plant records nothing new. Its outages and tests stay
  readable as history; a replacement source is a new record.
"""

import datetime
import re

from sementa import declarations
from sementa import validation as _validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister as _child_lister
from sementa.store_factories import make_code_getter, make_getter, make_lister

validation = _validation
make_child_lister = _child_lister

# Wall-clock times ride beside dates because an outage that starts
# 23:50 and restores 00:20 crosses midnight in twenty minutes, not
# a day. The pattern catches transcription shape; ordering is
# checked on the combined date and time in close_outage.
_TIME_PATTERN = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

# Fuel is measured in litres on a gauge; below a millilitre-scale
# residue the tank is empty, not stocked.
_EPSILON = 1e-9


class EnergySource(TimestampedRecord):
    """One power source, its capacity, and its kind's clocks."""

    code: str
    name: str
    kind: str
    served_zone: str
    location: str
    rated_capacity_kw: float
    fuel_type: str
    fuel_capacity_litres: float
    fuel_level_litres: float
    fuel_low_litres: float
    battery_installed_date: datetime.date | None
    battery_due_date: datetime.date | None
    last_test_date: datetime.date | None
    next_test_due_date: datetime.date | None
    last_test_result: str
    status: str
    status_reason: str
    notes: str

    @property
    def retired(self) -> bool:
        """Retired plant takes no events and feeds no vault."""
        return self.status == "retired"

    @property
    def live(self) -> bool:
        """Active or in maintenance: still part of the resilience plan."""
        return self.status in declarations.ENERGY_LIVE_SOURCE_STATUSES

    @property
    def fuel_percent(self) -> float | None:
        """Tank level as a share of capacity; None without a tank."""
        return validation.percent(self.fuel_level_litres, self.fuel_capacity_litres)

    @property
    def fuel_headroom_litres(self) -> float:
        """What a delivery may still add before the tank overfills."""
        return round(self.fuel_capacity_litres - self.fuel_level_litres, 3)

    @property
    def fuel_low(self) -> bool:
        """At or below the stated low level, where one is stated."""
        return (
            self.kind == "generator"
            and self.fuel_low_litres > 0
            and self.fuel_level_litres <= self.fuel_low_litres
        )

    DERIVED = ("retired", "live", "fuel_percent", "fuel_headroom_litres", "fuel_low")


class EnergyEvent(TimestampedRecord):
    """One thing that happened to a source, evidence for its clocks."""

    code: str
    source_id: int
    kind: str
    status: str
    event_date: datetime.date
    event_time: str
    quantity_litres: float
    load_kw: float
    duration_minutes: int
    result: str
    cause: str
    restored_date: datetime.date | None
    restored_time: str
    supplier_reference: str
    notes: str

    @property
    def open_outage(self) -> bool:
        """Power lost and not yet restored on the record."""
        return self.kind == "outage" and self.status == "open"

    @property
    def outage_days(self) -> int | None:
        """Whole days from loss to restoration, once closed."""
        if self.restored_date is None:
            return None
        return (self.restored_date - self.event_date).days

    DERIVED = ("open_outage", "outage_days")


get_source = make_getter("energy_sources", "energy source", EnergySource)
get_source_by_code = make_code_getter("energy_sources", "energy source", EnergySource)
list_sources = make_lister(
    "energy_sources",
    EnergySource,
    "served_zone, kind, code, id",
    "status@ENERGY_SOURCE_STATUSES kind@ENERGY_SOURCE_KINDS"
    " served_zone@ENERGY_SERVED_ZONES fuel_type@ENERGY_FUEL_TYPES",
)
get_event = make_getter("energy_events", "energy event", EnergyEvent)
get_event_by_code = make_code_getter("energy_events", "energy event", EnergyEvent)
list_events = make_lister(
    "energy_events",
    EnergyEvent,
    "event_date DESC, code, id",
    "status@ENERGY_EVENT_STATUSES kind@ENERGY_EVENT_KINDS source_id:int",
)
source_events = make_child_lister(
    "energy_events",
    EnergyEvent,
    "energy_sources",
    "energy source",
    "source_id",
    "event_date DESC, id DESC",
)

_move_source = make_transition(
    "energy_sources",
    declarations.ENERGY_SOURCE_TRANSITIONS,
    "energy source",
    "energy_source",
    get_source,
)
_move_event = make_transition(
    "energy_events",
    declarations.ENERGY_EVENT_TRANSITIONS,
    "energy event",
    "energy_event",
    get_event,
)


def clean_time(field: str, value: str | None, *, required: bool = False) -> str:
    """A wall-clock HH:MM time, or empty where the event has none."""
    text = validation.optional_text(field, value, max_length=5)
    if not text:
        if required:
            raise ValidationError(f"{field} is required (HH:MM)")
        return ""
    if not _TIME_PATTERN.match(text):
        raise ValidationError(f"{field} must look like 14:30 (HH:MM): {text!r}")
    return text


def registration_blockers(
    *,
    kind: str,
    fuel_type: str,
    fuel_capacity_litres: float,
    fuel_level_litres: float,
    fuel_low_litres: float,
    battery_installed_date: datetime.date | None,
    battery_due_date: datetime.date | None,
) -> list[str]:
    """Why this plant cannot register as stated, if it cannot.

    Shared by registration and any preview of it, so the kind
    gates are worded once. Each kind carries only its own clocks:
    fuel and tests belong to generators, batteries to a UPS, and
    grid or solar plant carrying either is a register error that
    would later silence a queue nobody watches.
    """
    blockers: list[str] = []
    if kind == "generator":
        if fuel_type == "none":
            blockers.append("a generator must state its fuel_type, not none")
        if fuel_capacity_litres <= 0:
            blockers.append("a generator must state fuel_capacity_litres above zero")
    else:
        if fuel_type != "none" or fuel_capacity_litres or fuel_level_litres or fuel_low_litres:
            blockers.append(f"a {kind} source carries no fuel tank; fuel fields must be empty")
    if fuel_level_litres > fuel_capacity_litres + _EPSILON:
        blockers.append(
            f"fuel_level_litres {fuel_level_litres} exceeds tank"
            f" capacity {fuel_capacity_litres}"
        )
    if fuel_low_litres > fuel_capacity_litres + _EPSILON:
        blockers.append(
            f"fuel_low_litres {fuel_low_litres} exceeds tank capacity {fuel_capacity_litres}"
        )
    if kind == "ups":
        if battery_installed_date is None or battery_due_date is None:
            blockers.append(
                "a ups must state battery_installed_date and battery_due_date;"
                " replacement is tracked from registration"
            )
        elif battery_due_date <= battery_installed_date:
            blockers.append(
                f"battery_due_date {battery_due_date} must fall after"
                f" battery_installed_date {battery_installed_date}"
            )
    elif battery_installed_date is not None or battery_due_date is not None:
        blockers.append(f"a {kind} source carries no battery clock; battery dates must be empty")
    return blockers


def events_by_kind(store: Store, source_id: int) -> dict[str, int]:
    """One source's event counts, every kind named even at zero."""
    counts = dict.fromkeys(declarations.ENERGY_EVENT_KINDS, 0)
    for event in source_events(store, source_id):
        counts[event.kind] += 1
    return counts


def open_outages(store: Store, source_id: int) -> list[EnergyEvent]:
    """Outages opened against one source and not yet closed."""
    return [event for event in source_events(store, source_id) if event.open_outage]


def test_overdue_days(source: EnergySource, today: datetime.date) -> int | None:
    """Days past the test due date; negative while still in time."""
    if source.next_test_due_date is None:
        return None
    return (today - source.next_test_due_date).days


def battery_due_days(source: EnergySource, today: datetime.date) -> int | None:
    """Days until battery replacement falls due; negative is overdue."""
    if source.battery_due_date is None:
        return None
    return (source.battery_due_date - today).days


@transactional
def register_source(
    store: Store,
    *,
    code: str,
    name: str,
    kind: str,
    served_zone: str,
    location: str = "",
    rated_capacity_kw: float,
    fuel_type: str = "none",
    fuel_capacity_litres: float = 0.0,
    fuel_level_litres: float = 0.0,
    fuel_low_litres: float = 0.0,
    battery_installed_date: str | datetime.date | None = None,
    battery_due_date: str | datetime.date | None = None,
    last_test_date: str | datetime.date | None = None,
    last_test_result: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergySource:
    """Put one power source on the register, kind gates checked.

    A generator with no test on record is due a test today, not in
    thirty days: unproven plant is the finding, and the overdue
    queue should say so from the first morning. A stated last test
    must carry its result, and the next due date follows from it.
    """
    as_of = validation.resolve_today(today)
    values = validation.field_values(
        "name:text160 kind@ENERGY_SOURCE_KINDS served_zone@ENERGY_SERVED_ZONES"
        " location:opt160 rated_capacity_kw:num0..100000"
        " fuel_type@ENERGY_FUEL_TYPES fuel_capacity_litres:num0..1000000"
        " fuel_level_litres:num0..1000000 fuel_low_litres:num0..1000000"
        " notes:opt",
        locals(),
    )
    if float(str(values["rated_capacity_kw"])) <= 0:
        raise ValidationError(
            f"rated_capacity_kw must be greater than zero: {values['rated_capacity_kw']}"
        )
    installed = (
        validation.parse_past_date("battery_installed_date", battery_installed_date, today)
        if battery_installed_date is not None
        else None
    )
    battery_due = (
        validation.parse_date("battery_due_date", battery_due_date)
        if battery_due_date is not None
        else None
    )
    blockers = registration_blockers(
        kind=str(values["kind"]),
        fuel_type=str(values["fuel_type"]),
        fuel_capacity_litres=float(str(values["fuel_capacity_litres"])),
        fuel_level_litres=float(str(values["fuel_level_litres"])),
        fuel_low_litres=float(str(values["fuel_low_litres"])),
        battery_installed_date=installed,
        battery_due_date=battery_due,
    )
    last_test = (
        validation.parse_past_date("last_test_date", last_test_date, today)
        if last_test_date is not None
        else None
    )
    result = validation.optional_text("last_test_result", last_test_result, max_length=8)
    if result and result not in declarations.ENERGY_TEST_RESULTS:
        raise ValidationError(
            f"last_test_result must be one of"
            f" {', '.join(declarations.ENERGY_TEST_RESULTS)}: {result!r}"
        )
    if values["kind"] != "generator" and (last_test is not None or result):
        blockers.append(f"a {values['kind']} source carries no test clock")
    if (last_test is None) != (not result):
        blockers.append("last_test_date and last_test_result are recorded together or not at all")
    if blockers:
        raise RuleRefusedError(f"energy source {code}: " + "; ".join(blockers))
    next_due: datetime.date | None = None
    if values["kind"] == "generator":
        next_due = (
            last_test + datetime.timedelta(days=declarations.ENERGY_TEST_INTERVAL_DAYS)
            if last_test is not None
            else as_of
        )
    source_id = store.create_coded_record(
        "energy_sources",
        code,
        {
            **values,
            "battery_installed_date": installed.isoformat() if installed else None,
            "battery_due_date": battery_due.isoformat() if battery_due else None,
            "last_test_date": last_test.isoformat() if last_test else None,
            "next_test_due_date": next_due.isoformat() if next_due else None,
            "last_test_result": result,
            "status": "active",
            "status_reason": "",
        },
        "energy source",
        "energy.source_registered",
        "energy_source",
    )
    return get_source(store, source_id)


def _reasoned_source_move(
    store: Store, source_id: int, status: str, *, reason: str, action: str
) -> EnergySource:
    """A source move whose reason is required and recorded."""
    source = get_source(store, source_id)
    recorded = validation.require_reason(reason)
    return _move_source(
        store,
        source,
        status,
        action=action,
        detail=recorded,
        extra={"status_reason": recorded},
    )


@transactional
def take_into_maintenance(store: Store, source_id: int, *, reason: str) -> EnergySource:
    """Hold a source out of the resilience plan, reason on record."""
    return _reasoned_source_move(
        store, source_id, "maintenance", reason=reason, action="energy.source_maintenance"
    )


@transactional
def return_to_service(store: Store, source_id: int, *, reason: str) -> EnergySource:
    """Return maintained plant to service, clearance reasoned.

    The reason is kept in the notes and audit; the status reason
    clears, because an active source carrying a stale hold reason
    reads as still held to every queue that scans it.
    """
    source = get_source(store, source_id)
    recorded = validation.require_reason(reason)
    return _move_source(
        store,
        source,
        "active",
        action="energy.source_returned",
        detail=recorded,
        extra={
            "status_reason": "",
            "notes": validation.append_note(source.notes, f"returned to service: {recorded}"),
        },
    )


def retire_blockers(store: Store, source_id: int) -> list[str]:
    """Why this source cannot retire yet, if it cannot.

    An open outage against retiring plant would strand the
    incident: nobody closes an outage on a machine the register
    says no longer exists.
    """
    source = get_source(store, source_id)
    blockers: list[str] = []
    if source.retired:
        blockers.append("source is already retired")
    for event in open_outages(store, source_id):
        blockers.append(f"outage {event.code} is still open against this source")
    return blockers


@transactional
def retire_source(store: Store, source_id: int, *, reason: str) -> EnergySource:
    """Retire plant terminally; history stays, new events refuse."""
    source = get_source(store, source_id)
    blockers = retire_blockers(store, source_id)
    if blockers:
        raise RuleRefusedError(f"energy source {source.code} cannot retire: " + "; ".join(blockers))
    return _reasoned_source_move(
        store, source_id, "retired", reason=reason, action="energy.source_retired"
    )


def _live_source(store: Store, source_id: int, what: str) -> EnergySource:
    """The source, refused when retired plant is asked to act."""
    source = get_source(store, source_id)
    if source.retired:
        raise RuleRefusedError(
            f"energy source {source.code} is retired ({source.status_reason});"
            f" it records no {what}"
        )
    return source


def _record_event(
    store: Store,
    *,
    code: str,
    source: EnergySource,
    kind: str,
    status: str,
    event_date: datetime.date,
    event_time: str = "",
    quantity_litres: float = 0.0,
    load_kw: float = 0.0,
    duration_minutes: int = 0,
    result: str = "",
    supplier_reference: str = "",
    notes: str = "",
) -> EnergyEvent:
    """Insert one event row in the shape every kind shares."""
    event_id = store.create_coded_record(
        "energy_events",
        code,
        {
            "source_id": source.id,
            "kind": kind,
            "status": status,
            "event_date": event_date.isoformat(),
            "event_time": event_time,
            "quantity_litres": quantity_litres,
            "load_kw": load_kw,
            "duration_minutes": duration_minutes,
            "result": result,
            "cause": "",
            "restored_date": None,
            "restored_time": "",
            "supplier_reference": supplier_reference,
            "notes": validation.optional_text("notes", notes),
        },
        "energy event",
        f"energy.{kind}",
        "energy_event",
    )
    return get_event(store, event_id)


def _set_source_fields(
    store: Store, source: EnergySource, fields: dict[str, object], action: str, detail: str
) -> None:
    """Audited source-field updates riding with an event record.

    One UPDATE for the whole clock move: sequential single-field
    updates would trip schema CHECKs mid-move (a new last-test
    date beside the old due date, a replaced battery beside its
    overdue due date). Field names are internal literals only.
    """
    assignments = ", ".join(f"{field} = ?" for field in fields)
    store.execute(
        f"UPDATE energy_sources SET {assignments} WHERE id = ?",  # noqa: S608
        (*fields.values(), source.id),
    )
    store.audit(action, "energy_source", source.id, detail)


def _generator_blockers(source: EnergySource, kind_message: str) -> list[str]:
    """Retired and wrong-kind blockers shared by generator gates."""
    blockers: list[str] = []
    if source.retired:
        blockers.append(f"source is retired ({source.status_reason})")
    if source.kind != "generator":
        blockers.append(kind_message)
    return blockers


def fuel_delivery_blockers(store: Store, source_id: int, *, quantity_litres: float) -> list[str]:
    """Why this delivery cannot land yet, if it cannot.

    Shared by delivery and its preview so rehearsal and refusal
    can never disagree; empty means the delivery may proceed.
    """
    source = get_source(store, source_id)
    blockers = _generator_blockers(source, f"a {source.kind} source has no fuel tank to fill")
    if quantity_litres <= 0:
        blockers.append(f"quantity_litres must be greater than zero: {quantity_litres}")
    elif quantity_litres > source.fuel_headroom_litres + _EPSILON:
        blockers.append(
            f"delivery {quantity_litres} litres exceeds tank headroom"
            f" {source.fuel_headroom_litres} litres"
            f" (level {source.fuel_level_litres} of {source.fuel_capacity_litres})"
        )
    return blockers


@transactional
def record_fuel_delivery(
    store: Store,
    *,
    code: str,
    source_id: int,
    quantity_litres: float,
    event_date: str | datetime.date | None = None,
    supplier_reference: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Book fuel into a generator tank, headroom checked first."""
    source = get_source(store, source_id)
    quantity = validation.require_number(
        "quantity_litres", quantity_litres, minimum=0.0, maximum=1000000.0
    )
    blockers = fuel_delivery_blockers(store, source_id, quantity_litres=quantity)
    if blockers:
        raise RuleRefusedError(
            f"energy source {source.code} cannot take this delivery: " + "; ".join(blockers)
        )
    delivered = validation.optional_past_date("event_date", event_date, today)
    event = _record_event(
        store,
        code=code,
        source=source,
        kind="fuel_delivery",
        status="recorded",
        event_date=delivered,
        quantity_litres=quantity,
        supplier_reference=validation.optional_text(
            "supplier_reference", supplier_reference, max_length=120
        ),
        notes=notes,
    )
    level = round(source.fuel_level_litres + quantity, 3)
    _set_source_fields(
        store,
        source,
        {"fuel_level_litres": level},
        "energy.fuel_delivered",
        f"delivered={quantity} litres level={level}",
    )
    return event


def fuel_use_blockers(store: Store, source_id: int, *, quantity_litres: float) -> list[str]:
    """Why this fuel draw cannot happen yet, if it cannot.

    The tank cannot go negative on paper any more than in steel:
    a draw beyond the recorded level means a delivery went
    unrecorded or the gauge is lying, and either is found now.
    """
    source = get_source(store, source_id)
    blockers = _generator_blockers(source, f"a {source.kind} source burns no fuel")
    if quantity_litres <= 0:
        blockers.append(f"quantity_litres must be greater than zero: {quantity_litres}")
    elif quantity_litres > source.fuel_level_litres + _EPSILON:
        blockers.append(
            f"draw {quantity_litres} litres exceeds fuel level"
            f" {source.fuel_level_litres} litres; stock cannot go negative"
        )
    return blockers


@transactional
def record_fuel_use(
    store: Store,
    *,
    quantity_litres: float,
    code: str,
    source_id: int,
    event_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Record fuel burned, by a test, an outage run, or decanting."""
    source = get_source(store, source_id)
    quantity = validation.require_number(
        "quantity_litres", quantity_litres, minimum=0.0, maximum=1000000.0
    )
    blockers = fuel_use_blockers(store, source_id, quantity_litres=quantity)
    if blockers:
        raise RuleRefusedError(
            f"energy source {source.code} cannot burn this fuel: " + "; ".join(blockers)
        )
    burned = validation.optional_past_date("event_date", event_date, today)
    event = _record_event(
        store,
        code=code,
        source=source,
        kind="fuel_use",
        status="recorded",
        event_date=burned,
        quantity_litres=quantity,
        notes=notes,
    )
    level = round(source.fuel_level_litres - quantity, 3)
    _set_source_fields(
        store,
        source,
        {"fuel_level_litres": max(level, 0.0)},
        "energy.fuel_used",
        f"burned={quantity} litres level={max(level, 0.0)}",
    )
    return event


def test_blockers(
    store: Store,
    source_id: int,
    *,
    load_kw: float,
    duration_minutes: int,
    result: str,
) -> list[str]:
    """Why this test record cannot stand yet, if it cannot.

    Load, duration, and result are the test: any one missing and
    the record proves nothing about carrying the vault. Load above
    rated capacity is refused as a transcription error -- a real
    overload belongs in a load reading, where it is flagged.
    """
    source = get_source(store, source_id)
    blockers = _generator_blockers(
        source, f"only a generator is test-run; this source is {source.kind}"
    )
    if load_kw <= 0:
        blockers.append(f"load_kw must be greater than zero: {load_kw}")
    elif load_kw > source.rated_capacity_kw + _EPSILON:
        blockers.append(f"load_kw {load_kw} exceeds rated capacity {source.rated_capacity_kw} kW")
    if duration_minutes <= 0:
        blockers.append(f"duration_minutes must be greater than zero: {duration_minutes}")
    if result not in declarations.ENERGY_TEST_RESULTS:
        blockers.append(
            f"result must be one of {', '.join(declarations.ENERGY_TEST_RESULTS)}: {result!r}"
        )
    return blockers


@transactional
def record_generator_test(
    store: Store,
    *,
    code: str,
    source_id: int,
    load_kw: float,
    duration_minutes: int,
    result: str,
    event_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Record a generator test run and move its clocks and status.

    The next due date follows the test date by the interval,
    whatever the result: a failed generator is retested on the
    same cadence, from maintenance. Failure takes the source into
    maintenance and a pass from maintenance returns it to service,
    both in the same move as the record that earned them.
    """
    source = get_source(store, source_id)
    load = validation.require_number("load_kw", load_kw, minimum=0.0, maximum=100000.0)
    duration = validation.require_int(
        "duration_minutes", duration_minutes, minimum=0, maximum=10080
    )
    blockers = test_blockers(
        store, source_id, load_kw=load, duration_minutes=duration, result=result
    )
    if blockers:
        raise RuleRefusedError(
            f"energy source {source.code} test cannot be recorded: " + "; ".join(blockers)
        )
    tested = validation.optional_past_date("event_date", event_date, today)
    if source.last_test_date is not None and tested < source.last_test_date:
        raise ValidationError(
            f"event_date {tested} predates last recorded test"
            f" {source.last_test_date}; tests record in order"
        )
    event = _record_event(
        store,
        code=code,
        source=source,
        kind="generator_test",
        status="recorded",
        event_date=tested,
        load_kw=load,
        duration_minutes=duration,
        result=result,
        notes=notes,
    )
    next_due = tested + datetime.timedelta(days=declarations.ENERGY_TEST_INTERVAL_DAYS)
    _set_source_fields(
        store,
        source,
        {
            "next_test_due_date": next_due.isoformat(),
            "last_test_date": tested.isoformat(),
            "last_test_result": result,
        },
        "energy.generator_tested",
        f"result={result} load={load} kW duration={duration} min next_due={next_due}",
    )
    fresh = get_source(store, source_id)
    if result == "fail" and fresh.status == "active":
        _move_source(
            store,
            fresh,
            "maintenance",
            action="energy.source_maintenance",
            detail=f"generator test {code} failed under {load} kW load",
            extra={"status_reason": f"failed generator test {code}"},
        )
    elif result == "pass" and fresh.status == "maintenance":
        _move_source(
            store,
            fresh,
            "active",
            action="energy.source_returned",
            detail=f"generator test {code} passed under {load} kW load",
            extra={
                "status_reason": "",
                "notes": validation.append_note(
                    fresh.notes, f"returned to service: passed generator test {code}"
                ),
            },
        )
    return event


def outage_open_blockers(store: Store, source_id: int) -> list[str]:
    """Why a new outage cannot open against this source yet."""
    source = get_source(store, source_id)
    blockers: list[str] = []
    if source.retired:
        blockers.append(f"source is retired ({source.status_reason})")
    for event in open_outages(store, source_id):
        blockers.append(
            f"outage {event.code} is already open since" f" {event.event_date} {event.event_time}"
        )
    return blockers


@transactional
def open_outage(
    store: Store,
    *,
    code: str,
    source_id: int,
    event_date: str | datetime.date | None = None,
    event_time: str,
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Open an outage when power is lost, start time stated.

    One open outage per source: a second opening while the first
    stands is the same incident recorded twice, and durations
    would split across both. Cause is deliberately not asked
    here -- it is stated at closure, when it is known.
    """
    source = get_source(store, source_id)
    blockers = outage_open_blockers(store, source_id)
    if blockers:
        raise RuleRefusedError(
            f"energy source {source.code} outage cannot open: " + "; ".join(blockers)
        )
    started = validation.optional_past_date("event_date", event_date, today)
    return _record_event(
        store,
        code=code,
        source=source,
        kind="outage",
        status="open",
        event_date=started,
        event_time=clean_time("event_time", event_time, required=True),
        notes=notes,
    )


def outage_close_blockers(
    store: Store,
    event_id: int,
    *,
    cause: str,
    restored_date: str | datetime.date | None,
    restored_time: str,
    today: datetime.date | None = None,
) -> list[str]:
    """Why this outage cannot close yet, if it cannot.

    Shared by closure and its preview. Cause and restored time
    are both required -- an outage closed without either teaches
    nothing -- and restoration cannot predate the loss, judged on
    date and time together so a twenty-minute midnight crossing
    closes cleanly while a restored time before the start refuses.
    """
    event = get_event(store, event_id)
    blockers: list[str] = []
    if event.kind != "outage":
        blockers.append(f"event is a {event.kind}, not an outage")
        return blockers
    if event.status != "open":
        blockers.append(f"outage is {event.status}; only an open outage closes")
    if not cause:
        blockers.append("cause is required to close an outage")
    elif cause not in declarations.ENERGY_OUTAGE_CAUSES:
        blockers.append(
            f"cause must be one of {', '.join(declarations.ENERGY_OUTAGE_CAUSES)}: {cause!r}"
        )
    if restored_date is None:
        blockers.append("restored_date is required to close an outage")
    if not restored_time:
        blockers.append("restored_time is required to close an outage")
    if restored_date is not None and restored_time:
        try:
            restored = validation.parse_past_date("restored_date", restored_date, today)
            moment = clean_time("restored_time", restored_time, required=True)
        except ValidationError as error:
            blockers.append(str(error))
        else:
            if (restored, moment) < (event.event_date, event.event_time):
                blockers.append(
                    f"restored {restored} {moment} predates outage start"
                    f" {event.event_date} {event.event_time}"
                )
    return blockers


@transactional
def close_outage(
    store: Store,
    event_id: int,
    *,
    cause: str,
    restored_date: str | datetime.date | None = None,
    restored_time: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Close an outage with its cause and restored date and time.

    Restored date defaults to today through optional_past_date
    only when a time is stated with it; a bare closure with
    neither still refuses, because the gate is the point.
    """
    event = get_event(store, event_id)
    stated_date = restored_date
    if stated_date is None and restored_time:
        stated_date = validation.resolve_today(today)
    blockers = outage_close_blockers(
        store,
        event_id,
        cause=cause,
        restored_date=stated_date,
        restored_time=restored_time,
        today=today,
    )
    if blockers:
        raise RuleRefusedError(f"energy outage {event.code} cannot close: " + "; ".join(blockers))
    restored = validation.optional_past_date("restored_date", stated_date, today)
    moment = clean_time("restored_time", restored_time, required=True)
    extra: dict[str, object] = {
        "cause": cause,
        "restored_date": restored.isoformat(),
        "restored_time": moment,
    }
    if notes:
        extra["notes"] = validation.append_note(
            event.notes, validation.optional_text("notes", notes)
        )
    return _move_event(
        store,
        event,
        "closed",
        action="energy.outage_closed",
        detail=f"cause={cause} restored={restored} {moment}",
        extra=extra,
    )


@transactional
def record_load_reading(
    store: Store,
    *,
    code: str,
    source_id: int,
    load_kw: float,
    event_date: str | datetime.date | None = None,
    event_time: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Snapshot demand against rated capacity, overload included.

    A reading above rated capacity is recorded, not refused: it
    is evidence the vault outgrew the plant, and reports flag it.
    Refusing it would erase exactly the reading that matters.
    """
    source = _live_source(store, source_id, "load readings")
    load = validation.require_number("load_kw", load_kw, minimum=0.0, maximum=100000.0)
    read_on = validation.optional_past_date("event_date", event_date, today)
    return _record_event(
        store,
        code=code,
        source=source,
        kind="load_reading",
        status="recorded",
        event_date=read_on,
        event_time=clean_time("event_time", event_time),
        load_kw=load,
        notes=notes,
    )


def battery_replacement_blockers(store: Store, source_id: int) -> list[str]:
    """Why a battery replacement cannot record against this source."""
    source = get_source(store, source_id)
    blockers: list[str] = []
    if source.retired:
        blockers.append(f"source is retired ({source.status_reason})")
    if source.kind != "ups":
        blockers.append(f"only a ups carries a battery clock; this source is {source.kind}")
    return blockers


@transactional
def record_battery_replacement(
    store: Store,
    *,
    code: str,
    source_id: int,
    event_date: str | datetime.date | None = None,
    battery_due_date: str | datetime.date | None = None,
    supplier_reference: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> EnergyEvent:
    """Replace a UPS battery and reset its replacement clock.

    The new due date follows the stated service life unless the
    manufacturer states a different one, recorded explicitly.
    Installed and due move in the same transaction as the event,
    so the queue can never flag a battery already replaced.
    """
    source = get_source(store, source_id)
    blockers = battery_replacement_blockers(store, source_id)
    if blockers:
        raise RuleRefusedError(
            f"energy source {source.code} battery cannot be replaced: " + "; ".join(blockers)
        )
    replaced = validation.optional_past_date("event_date", event_date, today)
    if source.battery_installed_date is not None and replaced < source.battery_installed_date:
        raise ValidationError(
            f"event_date {replaced} predates battery installed"
            f" {source.battery_installed_date}; replacements record in order"
        )
    due = (
        validation.parse_date("battery_due_date", battery_due_date)
        if battery_due_date is not None
        else replaced + datetime.timedelta(days=declarations.ENERGY_BATTERY_LIFE_DAYS)
    )
    if due <= replaced:
        raise ValidationError(f"battery_due_date {due} must fall after replacement date {replaced}")
    event = _record_event(
        store,
        code=code,
        source=source,
        kind="battery_replacement",
        status="recorded",
        event_date=replaced,
        supplier_reference=validation.optional_text(
            "supplier_reference", supplier_reference, max_length=120
        ),
        notes=notes,
    )
    _set_source_fields(
        store,
        source,
        {
            "battery_due_date": due.isoformat(),
            "battery_installed_date": replaced.isoformat(),
        },
        "energy.battery_replaced",
        f"installed={replaced} due={due}",
    )
    return event


__all__ = [
    "EnergyEvent",
    "EnergySource",
    "battery_due_days",
    "battery_replacement_blockers",
    "clean_time",
    "close_outage",
    "events_by_kind",
    "fuel_delivery_blockers",
    "fuel_use_blockers",
    "get_event",
    "get_event_by_code",
    "get_source",
    "get_source_by_code",
    "list_events",
    "list_sources",
    "open_outage",
    "open_outages",
    "outage_close_blockers",
    "outage_open_blockers",
    "record_battery_replacement",
    "record_fuel_delivery",
    "record_fuel_use",
    "record_generator_test",
    "record_load_reading",
    "register_source",
    "registration_blockers",
    "retire_blockers",
    "retire_source",
    "return_to_service",
    "source_events",
    "take_into_maintenance",
    "test_blockers",
    "test_overdue_days",
]
