"""Irrigation: zones that drink, tanks that empty, leaks that explain.

Glasshouse bookings reserve benches and orchard blocks reserve
ground; neither records water. A regeneration plot can be booked,
planted, and pollinated and still fail dry in a hot week because
nobody wrote down which tank it drank from or when it was last
read moist. This module is that writing-down. A zone is one
watered place -- glasshouse compartment, orchard block,
regeneration plot -- with the soil-moisture band its crop wants.
A tank (or borehole, mains feed, reservoir) is the source it
drinks from, with a capacity and a level that falls as runs
complete. A schedule promises one zone water over one inclusive
window; a run is one watering, planned, started, and completed
with the volume that actually flowed. Moisture readings judge
whether the water arrived, flagged against the zone's own band.
Leak incidents record where the water went instead.

- A run may never draw more than its source holds: planned
  volume is checked against capacity and level when planned and
  again when started, actual volume at completion, and
  completion deducts the actual draw from the level. A run that
  would draw air is refused before the valve opens, not
  discovered with the crop already wilting.
- One zone follows one watering regime at a time: open schedules
  for a zone refuse any window that touches theirs, endpoints
  included, because two regimes on the boundary day is how a
  plot gets flooded by both crews or watered by neither.
- A leak cannot close on a shrug. Closing demands a repair note
  on the record -- what was done, in words -- whether the note
  arrived at repair time or in the closing call itself.
- Moisture readings snapshot the zone's target band at reading
  time and flag dry or wet against it, so retuning a zone's
  band next season never rewrites last season's evidence.
- Paused zones keep their history readable but take no new
  schedules or runs; retired zones and sources are terminal.
"""

import datetime
from collections.abc import Sequence
from typing import Any

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_transition, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister


class IrrigationZone(TimestampedRecord):
    """One watered place, with the moisture band its crop wants."""

    code: str
    name: str
    site_kind: str
    location: str
    area_m2: float
    target_moisture_min_percent: float
    target_moisture_max_percent: float
    status: str
    status_reason: str
    notes: str

    @property
    def live(self) -> bool:
        """Active or paused: may still be read and reported on."""
        return self.status in declarations.IRRIGATION_LIVE_ZONE_STATUSES

    @property
    def target_band_width(self) -> float:
        """Width of the wanted moisture band, in percentage points."""
        return round(self.target_moisture_max_percent - self.target_moisture_min_percent, 2)

    DERIVED = ("live", "target_band_width")


class IrrigationTank(TimestampedRecord):
    """One water source: capacity, and a level runs draw down."""

    code: str
    name: str
    source_kind: str
    capacity_litres: float
    level_litres: float
    status: str
    status_reason: str
    notes: str

    @property
    def level_percent(self) -> float:
        """Level as a share of capacity, for low-water reporting."""
        return round(100.0 * self.level_litres / self.capacity_litres, 1)

    @property
    def low(self) -> bool:
        """At or below the low line: refill or ration soon."""
        return self.level_percent <= declarations.IRRIGATION_TANK_LOW_PERCENT

    @property
    def empty(self) -> bool:
        """Nothing left to draw, whatever the schedule promises."""
        return self.level_litres <= 0

    DERIVED = ("level_percent", "low", "empty")


class WateringSchedule(TimestampedRecord):
    """One zone's watering promise over one inclusive window."""

    code: str
    zone_id: int
    tank_id: int
    method: str
    start_date: datetime.date
    end_date: datetime.date
    interval_days: int
    planned_volume_litres: float
    status: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Planned or active: still holds the zone's regime."""
        return self.status in declarations.IRRIGATION_OPEN_SCHEDULE_STATUSES

    @property
    def window_days(self) -> int:
        """Inclusive length of the window, in days."""
        return (self.end_date - self.start_date).days + 1

    def covers(self, day: datetime.date) -> bool:
        """Whether the window covers ``day``, endpoints included."""
        return self.start_date <= day <= self.end_date

    DERIVED = ("open", "window_days")


class WateringRun(TimestampedRecord):
    """One watering: planned volume promised, actual volume drawn."""

    code: str
    schedule_id: int | None
    zone_id: int
    tank_id: int
    run_date: datetime.date
    planned_volume_litres: float
    actual_volume_litres: float | None
    status: str
    started_date: datetime.date | None
    completed_date: datetime.date | None
    operator: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Planned or running: water still owed or flowing."""
        return self.status in declarations.IRRIGATION_OPEN_RUN_STATUSES

    @property
    def variance_percent(self) -> float | None:
        """Actual draw against planned, once completed, in percent."""
        if self.actual_volume_litres is None:
            return None
        return round(
            100.0
            * (self.actual_volume_litres - self.planned_volume_litres)
            / self.planned_volume_litres,
            1,
        )

    DERIVED = ("open", "variance_percent")


class MoistureReading(TimestampedRecord):
    """One soil-moisture judgement, flagged against its own band."""

    code: str
    zone_id: int
    reading_date: datetime.date
    moisture_percent: float
    depth_cm: float
    method: str
    target_min_percent: float
    target_max_percent: float
    reader: str
    notes: str

    @property
    def flag(self) -> str:
        """Dry below the band, wet above it, in_range inside it.

        The band is the snapshot taken at reading time, so the
        flag is evidence about that day, not about today's target.
        """
        if self.moisture_percent < self.target_min_percent:
            return "dry"
        if self.moisture_percent > self.target_max_percent:
            return "wet"
        return "in_range"

    @property
    def in_range(self) -> bool:
        """Inside the snapshotted band, endpoints included."""
        return self.flag == "in_range"

    @property
    def deviation_percent(self) -> float:
        """Distance outside the band; zero when in range."""
        if self.moisture_percent < self.target_min_percent:
            return round(self.target_min_percent - self.moisture_percent, 2)
        if self.moisture_percent > self.target_max_percent:
            return round(self.moisture_percent - self.target_max_percent, 2)
        return 0.0

    DERIVED = ("flag", "in_range", "deviation_percent")


class LeakIncident(TimestampedRecord):
    """One leak, from report to a repair note that closes it."""

    code: str
    zone_id: int | None
    tank_id: int | None
    location: str
    severity: str
    status: str
    reported_date: datetime.date
    closed_date: datetime.date | None
    estimated_loss_litres: float | None
    repair_note: str
    notes: str

    @property
    def open(self) -> bool:
        """Not closed: still losing water or owing a repair note."""
        return self.status in declarations.IRRIGATION_OPEN_LEAK_STATUSES

    @property
    def severity_rank(self) -> int:
        """Worst-first rank from declarations, for queue order."""
        return declarations.IRRIGATION_LEAK_SEVERITY_RANK[self.severity]

    DERIVED = ("open", "severity_rank")


get_zone = make_getter("irrigation_zones", "irrigation zone", IrrigationZone)
get_zone_by_code = make_code_getter("irrigation_zones", "irrigation zone", IrrigationZone)
list_zones = make_lister(
    "irrigation_zones",
    IrrigationZone,
    "code, id",
    "status@IRRIGATION_ZONE_STATUSES site_kind@IRRIGATION_SITE_KINDS location",
)
get_tank = make_getter("irrigation_tanks", "irrigation tank", IrrigationTank)
get_tank_by_code = make_code_getter("irrigation_tanks", "irrigation tank", IrrigationTank)
list_tanks = make_lister(
    "irrigation_tanks",
    IrrigationTank,
    "code, id",
    "status@IRRIGATION_TANK_STATUSES source_kind@IRRIGATION_SOURCE_KINDS",
)
get_schedule = make_getter("watering_schedules", "watering schedule", WateringSchedule)
get_schedule_by_code = make_code_getter("watering_schedules", "watering schedule", WateringSchedule)
list_schedules = make_lister(
    "watering_schedules",
    WateringSchedule,
    "start_date, code, id",
    "status@IRRIGATION_SCHEDULE_STATUSES zone_id tank_id" " method@IRRIGATION_METHODS",
)
get_run = make_getter("watering_runs", "watering run", WateringRun)
get_run_by_code = make_code_getter("watering_runs", "watering run", WateringRun)
list_runs = make_lister(
    "watering_runs",
    WateringRun,
    "run_date, code, id",
    "status@IRRIGATION_RUN_STATUSES zone_id tank_id schedule_id",
)
get_reading = make_getter("moisture_readings", "moisture reading", MoistureReading)
get_reading_by_code = make_code_getter("moisture_readings", "moisture reading", MoistureReading)
list_readings = make_lister(
    "moisture_readings",
    MoistureReading,
    "reading_date, code, id",
    "zone_id method@IRRIGATION_MOISTURE_METHODS reader",
)
get_leak = make_getter("leak_incidents", "leak incident", LeakIncident)
get_leak_by_code = make_code_getter("leak_incidents", "leak incident", LeakIncident)
list_leaks = make_lister(
    "leak_incidents",
    LeakIncident,
    "reported_date, code, id",
    "status@IRRIGATION_LEAK_STATUSES severity@IRRIGATION_LEAK_SEVERITIES" " zone_id tank_id",
)
zone_schedules = make_child_lister(
    "watering_schedules",
    WateringSchedule,
    "irrigation_zones",
    "irrigation zone",
    "zone_id",
    "start_date, id",
)
zone_runs = make_child_lister(
    "watering_runs", WateringRun, "irrigation_zones", "irrigation zone", "zone_id", "run_date, id"
)
tank_runs = make_child_lister(
    "watering_runs", WateringRun, "irrigation_tanks", "irrigation tank", "tank_id", "run_date, id"
)
schedule_runs = make_child_lister(
    "watering_runs",
    WateringRun,
    "watering_schedules",
    "watering schedule",
    "schedule_id",
    "run_date, id",
)
zone_readings = make_child_lister(
    "moisture_readings",
    MoistureReading,
    "irrigation_zones",
    "irrigation zone",
    "zone_id",
    "reading_date, id",
)
zone_leaks = make_child_lister(
    "leak_incidents",
    LeakIncident,
    "irrigation_zones",
    "irrigation zone",
    "zone_id",
    "reported_date, id",
)
tank_leaks = make_child_lister(
    "leak_incidents",
    LeakIncident,
    "irrigation_tanks",
    "irrigation tank",
    "tank_id",
    "reported_date, id",
)

_move_zone = make_transition(
    "irrigation_zones",
    declarations.IRRIGATION_ZONE_TRANSITIONS,
    "irrigation zone",
    "irrigation_zone",
    get_zone,
)
_move_tank = make_transition(
    "irrigation_tanks",
    declarations.IRRIGATION_TANK_TRANSITIONS,
    "irrigation tank",
    "irrigation_tank",
    get_tank,
)
_move_schedule = make_transition(
    "watering_schedules",
    declarations.IRRIGATION_SCHEDULE_TRANSITIONS,
    "watering schedule",
    "watering_schedule",
    get_schedule,
)
_move_run = make_transition(
    "watering_runs",
    declarations.IRRIGATION_RUN_TRANSITIONS,
    "watering run",
    "watering_run",
    get_run,
)
_move_leak = make_transition(
    "leak_incidents",
    declarations.IRRIGATION_LEAK_TRANSITIONS,
    "leak incident",
    "leak_incident",
    get_leak,
)


def _counts(statuses: tuple[str, ...], records: Sequence[Any]) -> dict[str, int]:
    """Status counts with every status named at zero."""
    counts = dict.fromkeys(statuses, 0)
    for record in records:
        counts[record.status] += 1  # type: ignore[attr-defined]
    return counts


def schedules_by_status(store: Store, zone_id: int) -> dict[str, int]:
    """One zone's schedule counts, every status named at zero."""
    return _counts(declarations.IRRIGATION_SCHEDULE_STATUSES, zone_schedules(store, zone_id))


def runs_by_status(store: Store, zone_id: int) -> dict[str, int]:
    """One zone's run counts, every status named at zero."""
    return _counts(declarations.IRRIGATION_RUN_STATUSES, zone_runs(store, zone_id))


def overlapping_schedules(
    store: Store,
    zone_id: int,
    start_date: datetime.date,
    end_date: datetime.date,
) -> list[WateringSchedule]:
    """Open schedules whose windows touch the proposed window.

    Endpoints count as overlap: a regime ending Monday and
    another starting Monday still asks two crews to water one
    zone on Monday, however tidy the paperwork looks.
    """
    return [
        schedule
        for schedule in zone_schedules(store, zone_id)
        if schedule.open and schedule.start_date <= end_date and start_date <= schedule.end_date
    ]


def schedule_blockers(
    store: Store,
    zone_id: int,
    start_date: datetime.date,
    end_date: datetime.date,
) -> list[str]:
    """Why this zone cannot take this window yet, if so.

    Shared by schedule creation and its preview so rehearsal and
    refusal can never disagree; empty means schedulable.
    """
    zone = get_zone(store, zone_id)
    blockers: list[str] = []
    if zone.status != "active":
        blockers.append(
            f"zone {zone.code} is {zone.status};" " only an active zone takes a watering schedule"
        )
    blockers.extend(
        f"schedule {other.code} ({other.status}, {other.method})"
        f" already holds zone {zone.code}"
        f" {other.start_date} to {other.end_date}"
        for other in overlapping_schedules(store, zone_id, start_date, end_date)
    )
    return blockers


def run_blockers(
    store: Store,
    zone_id: int,
    tank_id: int,
    volume_litres: float | None,
) -> list[str]:
    """Why this draw cannot be promised against this source, if so.

    The capacity gate in one place, shared by planning, starting,
    and preview: the volume must be a real positive number, no
    more than the source could ever hold, and no more than it
    holds today. Zone and source must both be active, because a
    paused plot and a tank in maintenance are both ways of
    promising water nobody will deliver.
    """
    zone = get_zone(store, zone_id)
    tank = get_tank(store, tank_id)
    blockers: list[str] = []
    if zone.status != "active":
        blockers.append(f"zone {zone.code} is {zone.status}; only an active zone is watered")
    if tank.status != "active":
        blockers.append(f"tank {tank.code} is {tank.status}; only an active source is drawn from")
    try:
        volume = validation.require_number(
            "volume_litres", volume_litres, minimum=0.01, maximum=10_000_000.0
        )
    except ValidationError as error:
        blockers.append(str(error))
        return blockers
    if volume > tank.capacity_litres:
        blockers.append(
            f"volume {volume} litres exceeds tank {tank.code}"
            f" capacity {tank.capacity_litres} litres"
        )
    elif volume > tank.level_litres:
        blockers.append(
            f"volume {volume} litres exceeds tank {tank.code}"
            f" level {tank.level_litres} litres; refill before promising it"
        )
    return blockers


def completion_blockers(
    store: Store,
    run_id: int,
    actual_volume_litres: float | None,
) -> list[str]:
    """Why completion cannot record this draw yet, if so.

    Shared by completion and its preview. Zone and tank status
    are deliberately not rechecked here: water that flowed while
    a tank was then taken into maintenance still flowed, and the
    record owes the truth. Capacity and level are rechecked,
    because a draw larger than the source ever held is a
    misreading, not a watering.
    """
    run = get_run(store, run_id)
    tank = get_tank(store, run.tank_id)
    blockers: list[str] = []
    if run.status != "running":
        blockers.append(f"run is {run.status}; only a running run can complete")
    try:
        actual = validation.require_number(
            "actual_volume_litres",
            actual_volume_litres,
            minimum=0.01,
            maximum=10_000_000.0,
        )
    except ValidationError as error:
        blockers.append(str(error))
        return blockers
    if actual > tank.capacity_litres:
        blockers.append(
            f"actual volume {actual} litres exceeds tank {tank.code}"
            f" capacity {tank.capacity_litres} litres"
        )
    elif actual > tank.level_litres:
        blockers.append(
            f"actual volume {actual} litres exceeds tank {tank.code}"
            f" level {tank.level_litres} litres; dip the tank or correct the meter"
        )
    return blockers


def leak_close_blockers(
    store: Store,
    leak_id: int,
    repair_note: str = "",
) -> list[str]:
    """Why this leak cannot close yet, if so.

    Shared by closing and its preview. The one gate that matters
    is the repair note: already on the record from repair time,
    or supplied in the closing call, but present either way.
    """
    leak = get_leak(store, leak_id)
    blockers: list[str] = []
    if leak.status == "closed":
        blockers.append(f"leak {leak.code} is already closed")
    if not leak.repair_note and not repair_note.strip():
        blockers.append(
            f"leak {leak.code} has no repair note;" " closing demands what was done, in words"
        )
    return blockers


@transactional
def create_zone(
    store: Store,
    *,
    code: str,
    name: str,
    site_kind: str,
    area_m2: float,
    target_moisture_min_percent: float,
    target_moisture_max_percent: float,
    location: str = "",
    notes: str = "",
) -> IrrigationZone:
    """Register one watered place and the band its crop wants."""
    values = validation.field_values(
        "name:text120 site_kind@IRRIGATION_SITE_KINDS location:opt120"
        " area_m2:num0.01..1000000"
        " target_moisture_min_percent:num0..100"
        " target_moisture_max_percent:num0..100 notes:opt",
        locals(),
    )
    if float(str(values["target_moisture_min_percent"])) >= float(
        str(values["target_moisture_max_percent"])
    ):
        raise ValidationError(
            "target_moisture_min_percent must sit below"
            " target_moisture_max_percent; a band with no width"
            " flags every reading ever taken"
        )
    zone_id = store.create_coded_record(
        "irrigation_zones",
        code,
        {**values, "status": "active", "status_reason": ""},
        "irrigation zone",
        "irrigation.zone_created",
        "irrigation_zone",
    )
    return get_zone(store, zone_id)


@transactional
def pause_zone(store: Store, zone_id: int, *, reason: str) -> IrrigationZone:
    """Rest a zone: history readable, no new schedules or runs."""
    zone = get_zone(store, zone_id)
    recorded = validation.require_reason(reason)
    return _move_zone(
        store,
        zone,
        "paused",
        action="irrigation.zone_paused",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(zone.notes, f"paused: {recorded}"),
        },
    )


@transactional
def resume_zone(store: Store, zone_id: int) -> IrrigationZone:
    """Bring a paused zone back into the watering roster."""
    zone = get_zone(store, zone_id)
    return _move_zone(
        store,
        zone,
        "active",
        action="irrigation.zone_resumed",
        detail=f"site_kind={zone.site_kind}",
        extra={"status_reason": ""},
    )


@transactional
def retire_zone(store: Store, zone_id: int, *, reason: str) -> IrrigationZone:
    """Stop irrigating a zone for good, reason on record."""
    zone = get_zone(store, zone_id)
    recorded = validation.require_reason(reason)
    return _move_zone(
        store,
        zone,
        "retired",
        action="irrigation.zone_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(zone.notes, f"retired: {recorded}"),
        },
    )


@transactional
def create_tank(
    store: Store,
    *,
    code: str,
    name: str,
    capacity_litres: float,
    source_kind: str = "tank",
    level_litres: float = 0.0,
    notes: str = "",
) -> IrrigationTank:
    """Register one water source, level as dipped at registration."""
    values = validation.field_values(
        "name:text120 source_kind@IRRIGATION_SOURCE_KINDS"
        " capacity_litres:num0.01..10000000"
        " level_litres:num0..10000000 notes:opt",
        locals(),
    )
    if float(str(values["level_litres"])) > float(str(values["capacity_litres"])):
        raise ValidationError(
            f"level_litres {values['level_litres']} exceeds"
            f" capacity_litres {values['capacity_litres']}"
        )
    tank_id = store.create_coded_record(
        "irrigation_tanks",
        code,
        {**values, "status": "active", "status_reason": ""},
        "irrigation tank",
        "irrigation.tank_created",
        "irrigation_tank",
    )
    return get_tank(store, tank_id)


@transactional
def refill_tank(
    store: Store, tank_id: int, *, amount_litres: float, notes: str = ""
) -> IrrigationTank:
    """Add water to a source, refusing to overfill it.

    Refilling a tank in maintenance is ordinary (fill it while
    the pump is out); refilling a retired one is refused, since
    its level is history and nobody should promise against it.
    """
    tank = get_tank(store, tank_id)
    amount = validation.require_number(
        "amount_litres", amount_litres, minimum=0.01, maximum=10_000_000.0
    )
    if tank.status == "retired":
        raise RuleRefusedError(f"tank {tank.code} is retired; retired sources take no water")
    level = round(tank.level_litres + amount, 2)
    if level > tank.capacity_litres:
        raise RuleRefusedError(
            f"refill of {amount} litres would take tank {tank.code}"
            f" to {level} litres, past capacity {tank.capacity_litres}"
        )
    addition = validation.optional_text("notes", notes)
    if addition:
        store.update_field(
            "irrigation_tanks",
            "notes",
            validation.append_note(tank.notes, f"refill: {addition}"),
            tank_id,
        )
    store.audited_update(
        "irrigation_tanks",
        "level_litres",
        level,
        tank_id,
        "irrigation.tank_refilled",
        "irrigation_tank",
        f"level {tank.level_litres} -> {level}",
    )
    return get_tank(store, tank_id)


@transactional
def record_tank_level(
    store: Store, tank_id: int, *, level_litres: float, notes: str = ""
) -> IrrigationTank:
    """Correct a level to what the dip or gauge actually says.

    Runs deduct their actual draw, but evaporation, unrecorded
    hand watering, and leaks all move the truth; a dipped level
    overwrites the arithmetic, with the old figure in the audit.
    """
    tank = get_tank(store, tank_id)
    level = validation.require_number(
        "level_litres", level_litres, minimum=0.0, maximum=tank.capacity_litres
    )
    addition = validation.optional_text("notes", notes)
    if addition:
        store.update_field(
            "irrigation_tanks",
            "notes",
            validation.append_note(tank.notes, f"level: {addition}"),
            tank_id,
        )
    store.audited_update(
        "irrigation_tanks",
        "level_litres",
        level,
        tank_id,
        "irrigation.tank_level_recorded",
        "irrigation_tank",
        f"level {tank.level_litres} -> {level}",
    )
    return get_tank(store, tank_id)


@transactional
def tank_maintenance(store: Store, tank_id: int, *, reason: str) -> IrrigationTank:
    """Take a source out of service, reason kept, level preserved."""
    tank = get_tank(store, tank_id)
    recorded = validation.require_reason(reason)
    return _move_tank(
        store,
        tank,
        "maintenance",
        action="irrigation.tank_maintenance",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(tank.notes, f"maintenance: {recorded}"),
        },
    )


@transactional
def return_tank(store: Store, tank_id: int) -> IrrigationTank:
    """Return a maintained source to the drawable roster."""
    tank = get_tank(store, tank_id)
    return _move_tank(
        store,
        tank,
        "active",
        action="irrigation.tank_returned",
        detail=f"level={tank.level_litres}",
        extra={"status_reason": ""},
    )


@transactional
def retire_tank(store: Store, tank_id: int, *, reason: str) -> IrrigationTank:
    """Retire a source for good; its level becomes history."""
    tank = get_tank(store, tank_id)
    recorded = validation.require_reason(reason)
    return _move_tank(
        store,
        tank,
        "retired",
        action="irrigation.tank_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(tank.notes, f"retired: {recorded}"),
        },
    )


@transactional
def create_schedule(
    store: Store,
    *,
    code: str,
    zone_id: int,
    tank_id: int,
    start_date: str | datetime.date,
    end_date: str | datetime.date,
    planned_volume_litres: float,
    method: str = "drip",
    interval_days: int = 1,
    notes: str = "",
) -> WateringSchedule:
    """Promise one zone water over one inclusive window.

    Planning against a tank in maintenance is allowed -- windows
    are known before pumps return -- but activation is gated.
    Planning over a window the zone already holds is refused
    with every blocker named, endpoints included.
    """
    zone = get_zone(store, zone_id)
    get_tank(store, tank_id)
    start = validation.parse_date("start_date", start_date)
    end = validation.parse_date("end_date", end_date)
    validation.require_date_order("start_date", start, "end_date", end)
    blockers = schedule_blockers(store, zone_id, start, end)
    if blockers:
        raise RuleRefusedError(
            f"zone {zone.code} cannot take {start} to {end}: " + "; ".join(blockers)
        )
    values = validation.field_values(
        "method@IRRIGATION_METHODS interval_days:int1..90"
        " planned_volume_litres:num0.01..10000000 notes:opt",
        locals(),
    )
    schedule_id = store.create_coded_record(
        "watering_schedules",
        code,
        {
            **values,
            "zone_id": zone_id,
            "tank_id": tank_id,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
            "status": "planned",
            "closed_reason": "",
        },
        "watering schedule",
        "irrigation.schedule_planned",
        "watering_schedule",
    )
    return get_schedule(store, schedule_id)


@transactional
def activate_schedule(
    store: Store, schedule_id: int, *, today: datetime.date | None = None
) -> WateringSchedule:
    """Start a schedule's regime, if zone and source are truly live.

    Activation may precede the window (lines laid early) but
    never follows its end; a window already past is missed, and
    the honest moves are cancel with the reason or explain the
    plot that went dry.
    """
    schedule = get_schedule(store, schedule_id)
    zone = get_zone(store, schedule.zone_id)
    tank = get_tank(store, schedule.tank_id)
    as_of = validation.resolve_today(today)
    if zone.status != "active":
        raise RuleRefusedError(
            f"schedule {schedule.code} cannot activate:"
            f" zone {zone.code} is {zone.status}, not active"
        )
    if tank.status != "active":
        raise RuleRefusedError(
            f"schedule {schedule.code} cannot activate:"
            f" tank {tank.code} is {tank.status}, not active"
        )
    if as_of > schedule.end_date:
        raise RuleRefusedError(
            f"schedule {schedule.code} window ended {schedule.end_date};"
            f" activation on {as_of} is too late"
        )
    return _move_schedule(
        store,
        schedule,
        "active",
        action="irrigation.schedule_activated",
        detail=f"zone={zone.code} tank={tank.code} on={as_of}",
    )


@transactional
def complete_schedule(store: Store, schedule_id: int) -> WateringSchedule:
    """Close an active schedule whose window has run its course."""
    schedule = get_schedule(store, schedule_id)
    return _move_schedule(
        store,
        schedule,
        "completed",
        action="irrigation.schedule_completed",
        detail=f"window={schedule.start_date} to {schedule.end_date}",
    )


@transactional
def cancel_schedule(store: Store, schedule_id: int, *, reason: str) -> WateringSchedule:
    """Call a planned or active schedule off, reason kept."""
    schedule = get_schedule(store, schedule_id)
    recorded = validation.require_reason(reason)
    return _move_schedule(
        store,
        schedule,
        "cancelled",
        action="irrigation.schedule_cancelled",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(schedule.notes, f"cancelled: {recorded}"),
        },
    )


@transactional
def plan_run(
    store: Store,
    *,
    code: str,
    zone_id: int,
    tank_id: int,
    run_date: str | datetime.date,
    planned_volume_litres: float,
    schedule_id: int | None = None,
    operator: str = "",
    notes: str = "",
) -> WateringRun:
    """Plan one watering, draw checked against the source today.

    A run may stand alone (emergency hand watering) or belong to
    a schedule; a scheduled run must name the schedule's own
    zone and tank, so water use never credits the wrong plot.
    """
    zone = get_zone(store, zone_id)
    if schedule_id is not None:
        schedule = get_schedule(store, schedule_id)
        if schedule.zone_id != zone_id or schedule.tank_id != tank_id:
            raise RuleRefusedError(
                f"schedule {schedule.code} waters zone {schedule.zone_id}"
                f" from tank {schedule.tank_id}; a run under it cannot"
                f" name zone {zone_id} and tank {tank_id}"
            )
        if not schedule.open:
            raise RuleRefusedError(
                f"schedule {schedule.code} is {schedule.status};"
                " only an open schedule takes runs"
            )
    blockers = run_blockers(store, zone_id, tank_id, planned_volume_litres)
    if blockers:
        raise RuleRefusedError(
            f"zone {zone.code} cannot draw {planned_volume_litres} litres: " + "; ".join(blockers)
        )
    when = validation.parse_date("run_date", run_date)
    values = validation.field_values(
        "planned_volume_litres:num0.01..10000000 operator:opt80 notes:opt",
        locals(),
    )
    run_id = store.create_coded_record(
        "watering_runs",
        code,
        {
            **values,
            "schedule_id": schedule_id,
            "zone_id": zone_id,
            "tank_id": tank_id,
            "run_date": when.isoformat(),
            "actual_volume_litres": None,
            "status": "planned",
            "started_date": None,
            "completed_date": None,
            "closed_reason": "",
        },
        "watering run",
        "irrigation.run_planned",
        "watering_run",
    )
    return get_run(store, run_id)


@transactional
def start_run(
    store: Store,
    run_id: int,
    *,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> WateringRun:
    """Open the valve, rechecking the draw against today's level.

    Another run may have drained the tank since this one was
    planned; the promise is retested at the moment it matters.
    """
    run = get_run(store, run_id)
    blockers = run_blockers(store, run.zone_id, run.tank_id, run.planned_volume_litres)
    if blockers:
        raise RuleRefusedError(f"run {run.code} cannot start: " + "; ".join(blockers))
    started = validation.optional_past_date("started_date", started_date, today)
    return _move_run(
        store,
        run,
        "running",
        action="irrigation.run_started",
        detail=f"started={started} planned={run.planned_volume_litres}",
        extra={"started_date": started.isoformat()},
    )


@transactional
def complete_run(
    store: Store,
    run_id: int,
    *,
    actual_volume_litres: float | None,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> WateringRun:
    """Close a run with the volume that flowed, deducted at once.

    The deduction rides in the same transaction as the status
    change, so the level and the run that moved it can never
    disagree about whether the water left the tank.
    """
    run = get_run(store, run_id)
    actual = validation.require_number(
        "actual_volume_litres", actual_volume_litres, minimum=0.01, maximum=10_000_000.0
    )
    blockers = completion_blockers(store, run_id, actual)
    if blockers:
        raise RuleRefusedError(f"run {run.code} cannot complete: " + "; ".join(blockers))
    completed = validation.optional_past_date("completed_date", completed_date, today)
    if run.started_date is not None and completed < run.started_date:
        raise ValidationError(
            f"completed_date {completed} predates run {run.code} started {run.started_date}"
        )
    tank = get_tank(store, run.tank_id)
    extra: dict[str, object] = {
        "actual_volume_litres": actual,
        "completed_date": completed.isoformat(),
    }
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(run.notes, addition)
    moved = _move_run(
        store,
        run,
        "completed",
        action="irrigation.run_completed",
        detail=f"actual={actual} planned={run.planned_volume_litres}",
        extra=extra,
    )
    store.audited_update(
        "irrigation_tanks",
        "level_litres",
        round(tank.level_litres - actual, 2),
        tank.id,
        "irrigation.tank_drawn",
        "irrigation_tank",
        f"run {run.code} drew {actual} litres;"
        f" level {tank.level_litres} -> {round(tank.level_litres - actual, 2)}",
    )
    return moved


@transactional
def fail_run(store: Store, run_id: int, *, reason: str) -> WateringRun:
    """Record a running watering that failed, reason kept.

    A failed run deducts nothing: whatever water escaped is a
    leak incident or a dipped level correction, stated as such,
    not smuggled into a draw figure nobody measured.
    """
    run = get_run(store, run_id)
    recorded = validation.require_reason(reason)
    return _move_run(
        store,
        run,
        "failed",
        action="irrigation.run_failed",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(run.notes, f"failed: {recorded}"),
        },
    )


@transactional
def cancel_run(store: Store, run_id: int, *, reason: str) -> WateringRun:
    """Call a planned run off before the valve opens, reason kept."""
    run = get_run(store, run_id)
    recorded = validation.require_reason(reason)
    return _move_run(
        store,
        run,
        "cancelled",
        action="irrigation.run_cancelled",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(run.notes, f"cancelled: {recorded}"),
        },
    )


@transactional
def record_moisture(
    store: Store,
    *,
    code: str,
    zone_id: int,
    moisture_percent: float,
    reader: str,
    reading_date: str | datetime.date | None = None,
    depth_cm: float = 15.0,
    method: str = "probe",
    notes: str = "",
    today: datetime.date | None = None,
) -> MoistureReading:
    """Record one moisture judgement, flagged against the zone band.

    Out-of-band readings are recorded, never refused: a dry
    reading is the evidence the next watering argues from, and
    refusing it would keep the register moist and the crop dry.
    The band is snapshotted so the flag survives retuning.
    """
    zone = get_zone(store, zone_id)
    if not zone.live:
        raise RuleRefusedError(f"zone {zone.code} is {zone.status}; retired zones take no readings")
    as_of = validation.resolve_today(today)
    read_on = validation.optional_past_date("reading_date", reading_date, as_of)
    values = validation.field_values(
        "moisture_percent:num0..100 depth_cm:num0.1..300"
        " method@IRRIGATION_MOISTURE_METHODS reader:text80 notes:opt",
        locals(),
    )
    reading_id = store.create_coded_record(
        "moisture_readings",
        code,
        {
            **values,
            "zone_id": zone_id,
            "reading_date": read_on.isoformat(),
            "target_min_percent": zone.target_moisture_min_percent,
            "target_max_percent": zone.target_moisture_max_percent,
        },
        "moisture reading",
        "irrigation.moisture_recorded",
        "moisture_reading",
    )
    return get_reading(store, reading_id)


@transactional
def report_leak(
    store: Store,
    *,
    code: str,
    location: str,
    zone_id: int | None = None,
    tank_id: int | None = None,
    severity: str = "medium",
    reported_date: str | datetime.date | None = None,
    estimated_loss_litres: float | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> LeakIncident:
    """Report one leak against a zone, a tank, or both.

    A leak with neither is a puddle with no owner; the location
    text says where to stand, the zone or tank says whose water
    is leaving and which queue it joins.
    """
    if zone_id is None and tank_id is None:
        raise ValidationError("a leak must name a zone_id, a tank_id, or both")
    if zone_id is not None:
        get_zone(store, zone_id)
    if tank_id is not None:
        get_tank(store, tank_id)
    as_of = validation.resolve_today(today)
    reported = validation.optional_past_date("reported_date", reported_date, as_of)
    values = validation.field_values(
        "location:text160 severity@IRRIGATION_LEAK_SEVERITIES"
        " estimated_loss_litres:opt-num0..10000000 notes:opt",
        locals(),
    )
    leak_id = store.create_coded_record(
        "leak_incidents",
        code,
        {
            **values,
            "zone_id": zone_id,
            "tank_id": tank_id,
            "status": "open",
            "reported_date": reported.isoformat(),
            "closed_date": None,
            "repair_note": "",
        },
        "leak incident",
        "irrigation.leak_reported",
        "leak_incident",
    )
    return get_leak(store, leak_id)


@transactional
def investigate_leak(store: Store, leak_id: int, *, notes: str = "") -> LeakIncident:
    """Mark a leak as being looked at, findings appended."""
    leak = get_leak(store, leak_id)
    extra: dict[str, object] = {}
    addition = validation.optional_text("notes", notes)
    if addition:
        extra["notes"] = validation.append_note(leak.notes, f"investigating: {addition}")
    return _move_leak(
        store,
        leak,
        "investigating",
        action="irrigation.leak_investigating",
        detail=f"severity={leak.severity} location={leak.location}",
        extra=extra or None,
    )


@transactional
def repair_leak(store: Store, leak_id: int, *, repair_note: str) -> LeakIncident:
    """Record the repair itself: what was done, in words.

    Repaired is not closed -- the joint is fixed, but closing
    waits for whoever confirms it held. The note recorded here
    is what later lets the leak close without restating it.
    """
    leak = get_leak(store, leak_id)
    recorded = validation.require_text("repair_note", repair_note, max_length=500)
    return _move_leak(
        store,
        leak,
        "repaired",
        action="irrigation.leak_repaired",
        detail=recorded,
        extra={
            "repair_note": validation.append_note(leak.repair_note, recorded),
            "notes": validation.append_note(leak.notes, f"repaired: {recorded}"),
        },
    )


@transactional
def close_leak(
    store: Store,
    leak_id: int,
    *,
    repair_note: str = "",
    closed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> LeakIncident:
    """Close a leak, only with a repair note on the record.

    The note may already stand from repair time or arrive in
    this call when a small leak was fixed on the spot; what it
    may not do is be absent. A closed leak with no account of
    the repair teaches the next crew nothing.
    """
    leak = get_leak(store, leak_id)
    blockers = leak_close_blockers(store, leak_id, repair_note)
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    closed = validation.optional_past_date("closed_date", closed_date, today)
    if closed < leak.reported_date:
        raise ValidationError(
            f"closed_date {closed} predates leak {leak.code} reported {leak.reported_date}"
        )
    extra: dict[str, object] = {"closed_date": closed.isoformat()}
    addition = validation.optional_text("repair_note", repair_note, max_length=500)
    if addition:
        extra["repair_note"] = validation.append_note(leak.repair_note, addition)
    return _move_leak(
        store,
        leak,
        "closed",
        action="irrigation.leak_closed",
        detail=f"closed={closed} repair={extra.get('repair_note', leak.repair_note)}",
        extra=extra,
    )


__all__ = [
    "IrrigationTank",
    "IrrigationZone",
    "LeakIncident",
    "MoistureReading",
    "WateringRun",
    "WateringSchedule",
    "activate_schedule",
    "cancel_run",
    "cancel_schedule",
    "close_leak",
    "complete_run",
    "complete_schedule",
    "completion_blockers",
    "create_schedule",
    "create_tank",
    "create_zone",
    "fail_run",
    "get_leak",
    "get_leak_by_code",
    "get_reading",
    "get_reading_by_code",
    "get_run",
    "get_run_by_code",
    "get_schedule",
    "get_schedule_by_code",
    "get_tank",
    "get_tank_by_code",
    "get_zone",
    "get_zone_by_code",
    "investigate_leak",
    "leak_close_blockers",
    "list_leaks",
    "list_readings",
    "list_runs",
    "list_schedules",
    "list_tanks",
    "list_zones",
    "overlapping_schedules",
    "pause_zone",
    "plan_run",
    "record_moisture",
    "record_tank_level",
    "refill_tank",
    "repair_leak",
    "report_leak",
    "resume_zone",
    "retire_tank",
    "retire_zone",
    "return_tank",
    "run_blockers",
    "runs_by_status",
    "schedule_blockers",
    "schedule_runs",
    "schedules_by_status",
    "start_run",
    "tank_leaks",
    "tank_maintenance",
    "tank_runs",
    "zone_leaks",
    "zone_readings",
    "zone_runs",
    "zone_schedules",
]
