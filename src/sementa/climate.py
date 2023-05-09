"""Climate adaptation screening: how accessions bear imposed stress.

A protocol fixes one stress (drought, heat, salinity, flooding,
frost, nutrient shortage) at a stated intensity, with the bounds a
run may apply and the scale its scores are read on. A run puts one
accession -- optionally from a named lot -- through it beside a
control, replicate by replicate. Scores exist only while running;
finishing demands every replicate scored and control-paired,
because the tolerance index is a comparison, not a raw mark: 100
is parity, each point a percent of scale range gained or lost.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import require_live_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter, make_lister

# Shared SQL fragments for run/protocol/accession joins, stated
# once so every climate report queries the same shape.
RUN_FROM = (
    " FROM screening_runs AS run"
    " JOIN screening_protocols AS protocol ON protocol.id = run.protocol_id"
)
RUN_ACCESSION_JOIN = " JOIN accessions AS acc ON acc.id = run.accession_id"


class ScreeningProtocol(TimestampedRecord):
    code: str
    name: str
    stress_type: str
    intensity_value: float
    intensity_unit: str
    intensity_min: float
    intensity_max: float
    scale_min: float
    scale_max: float
    scale_direction: str
    replicates_expected: int
    duration_days: int
    status: str
    notes: str

    @property
    def scale_range(self) -> float:
        return self.scale_max - self.scale_min

    @property
    def accepts_runs(self) -> bool:
        return self.status == "active"

    DERIVED = ("scale_range", "accepts_runs")


class ScreeningRun(TimestampedRecord):
    code: str
    protocol_id: int
    accession_id: int
    lot_id: int | None
    control_accession_id: int | None
    environment: str
    status: str
    planned_date: datetime.date
    started_date: datetime.date | None
    finished_date: datetime.date | None
    applied_intensity: float
    replicate_count: int
    operator: str
    tolerance_index: float | None
    mean_score: float | None
    mean_control: float | None
    outcome_reason: str
    notes: str

    @property
    def is_open(self) -> bool:
        return self.status in ("planned", "running")

    @property
    def tolerance_band(self) -> str | None:
        if self.tolerance_index is None:
            return None
        if self.tolerance_index >= declarations.SCREENING_TOLERANT_INDEX:
            return "tolerant"
        if self.tolerance_index >= declarations.SCREENING_SENSITIVE_INDEX:
            return "moderate"
        return "sensitive"

    DERIVED = ("is_open", "tolerance_band")


class ScreeningScore(TimestampedRecord):
    run_id: int
    replicate_no: int
    trait: str
    score_value: float
    control_value: float | None
    scored_date: datetime.date
    scorer: str
    notes: str

    @property
    def has_control(self) -> bool:
        return self.control_value is not None

    DERIVED = ("has_control",)


get_protocol = make_getter("screening_protocols", "screening protocol", ScreeningProtocol)
get_protocol_by_code = make_code_getter(
    "screening_protocols", "screening protocol", ScreeningProtocol
)
list_protocols = make_lister(
    "screening_protocols",
    ScreeningProtocol,
    "stress_type, code",
    {"stress_type": declarations.STRESS_TYPES, "status": declarations.SCREENING_PROTOCOL_STATUSES},
)
get_run = make_getter("screening_runs", "screening run", ScreeningRun)
get_run_by_code = make_code_getter("screening_runs", "screening run", ScreeningRun)
list_runs = make_lister(
    "screening_runs",
    ScreeningRun,
    "planned_date, code, id",
    {"accession_id": None, "protocol_id": None, "status": declarations.SCREENING_RUN_STATUSES},
)
get_score = make_getter("screening_scores", "screening score", ScreeningScore)
list_scores = make_child_lister(
    "screening_scores",
    ScreeningScore,
    "screening_runs",
    "screening run",
    "run_id",
    "replicate_no, trait, id",
)


@transactional
def create_protocol(
    store: Store,
    *,
    code: str,
    name: str,
    stress_type: str,
    intensity_value: float,
    intensity_min: float,
    intensity_max: float,
    intensity_unit: str = "",
    scale_min: float = 0.0,
    scale_max: float = 100.0,
    scale_direction: str = "higher_is_better",
    replicates_expected: int = 3,
    duration_days: int = 30,
    notes: str = "",
) -> ScreeningProtocol:
    """Define a stress protocol: intensity, its bounds, the scale.

    Bounds state how far a run may push the stress and still call
    itself this protocol: 40% and 10% field capacity are different
    droughts, and their scores must never rank as one treatment.
    """
    values = validation.field_values(
        "name:text160 stress_type@STRESS_TYPES intensity_unit:opt40"
        " intensity_value:num-1000..100000 intensity_min:num-1000..100000"
        " intensity_max:num-1000..100000 scale_min:num-1000..100000"
        " scale_max:num-1000..100000 scale_direction@SCREENING_SCALE_DIRECTIONS"
        " replicates_expected:int1..50 duration_days:int1..730 notes:opt",
        name=name,
        stress_type=stress_type,
        intensity_unit=intensity_unit,
        intensity_value=intensity_value,
        intensity_min=intensity_min,
        intensity_max=intensity_max,
        scale_min=scale_min,
        scale_max=scale_max,
        scale_direction=scale_direction,
        replicates_expected=replicates_expected,
        duration_days=duration_days,
        notes=notes,
    )
    low, high, target = (
        float(str(values[key])) for key in ("intensity_min", "intensity_max", "intensity_value")
    )
    if low >= high:
        raise ValidationError(
            f"intensity_min {low} must sit below intensity_max {high};"
            " a protocol with no span admits no run"
        )
    if not low <= target <= high:
        raise ValidationError(f"intensity_value {target} lies outside its own bounds {low}..{high}")
    if float(str(values["scale_min"])) >= float(str(values["scale_max"])):
        raise ValidationError("scale_min must sit below scale_max; scores need a range")
    protocol_id = store.create_coded_record(
        "screening_protocols",
        code,
        {**values, "status": "active"},
        "screening protocol",
        "climate.protocol_create",
        "screening_protocol",
    )
    return get_protocol(store, protocol_id)


@transactional
def retire_protocol(store: Store, protocol_id: int, *, reason: str = "") -> ScreeningProtocol:
    """Withdraw a protocol from new work.

    Open runs block retirement: retiring mid-flight would strand
    them under a definition nobody may use or finish scoring.
    """
    protocol = get_protocol(store, protocol_id)
    validation.require_status_change(
        "screening protocol", protocol.code, protocol.status, "retired"
    )
    open_runs = store.count(
        "screening_runs", "protocol_id = ? AND status IN ('planned', 'running')", (protocol_id,)
    )
    if open_runs:
        raise RuleRefusedError(
            f"protocol {protocol.code} still has {open_runs} open run(s);"
            " finish or cancel them before retiring it"
        )
    store.status_update(
        "screening_protocols",
        "retired",
        protocol_id,
        "climate.protocol_retire",
        "screening_protocol",
        validation.optional_text("reason", reason, max_length=300),
    )
    return get_protocol(store, protocol_id)


@transactional
def plan_run(
    store: Store,
    *,
    code: str,
    protocol_id: int,
    accession_id: int,
    planned_date: str,
    lot_id: int | None = None,
    control_accession_id: int | None = None,
    applied_intensity: float | None = None,
    replicate_count: int | None = None,
    environment: str = "growth_chamber",
    operator: str = "",
    notes: str = "",
) -> ScreeningRun:
    """Plan one accession's screening under one protocol.

    A named lot must be that accession's own live seed, or the
    result attaches to material that never grew.
    """
    protocol = get_protocol(store, protocol_id)
    if not protocol.accepts_runs:
        raise RuleRefusedError(
            f"protocol {protocol.code} is {protocol.status}; it takes no new runs"
        )
    require_live_accession(store, accession_id, "and cannot enter climate screening")
    if lot_id is not None:
        lot = get_lot(store, lot_id)
        if lot.accession_id != accession_id:
            raise RuleRefusedError(
                f"lot {lot.code} belongs to accession {lot.accession_id}, not {accession_id}"
            )
        if lot.status not in declarations.LIVE_LOT_STATUSES:
            raise RuleRefusedError(f"lot {lot.code} is {lot.status}; screening needs live seed")
    if control_accession_id is not None:
        if control_accession_id == accession_id:
            raise RuleRefusedError(
                "the control cannot be the accession under test; parity with itself says nothing"
            )
        require_live_accession(store, control_accession_id, "and cannot serve as a control")
    applied = validation.require_number(
        "applied_intensity",
        protocol.intensity_value if applied_intensity is None else applied_intensity,
        minimum=-1000.0,
        maximum=100000.0,
    )
    if not protocol.intensity_min <= applied <= protocol.intensity_max:
        raise ValidationError(
            f"applied_intensity {applied} is outside protocol {protocol.code} bounds"
            f" {protocol.intensity_min}..{protocol.intensity_max}"
            f" {protocol.intensity_unit}".rstrip()
        )
    values = {
        **validation.field_values(
            "environment@SCREENING_ENVIRONMENTS operator:opt80 replicate_count:int1..50 notes:opt",
            environment=environment,
            operator=operator,
            replicate_count=(
                protocol.replicates_expected if replicate_count is None else replicate_count
            ),
            notes=notes,
        ),
        "protocol_id": protocol_id,
        "accession_id": accession_id,
        "lot_id": lot_id,
        "control_accession_id": control_accession_id,
        "planned_date": validation.parse_date("planned_date", planned_date).isoformat(),
        "applied_intensity": applied,
        "status": "planned",
    }
    run_id = store.create_coded_record(
        "screening_runs", code, values, "screening run", "climate.plan", "screening_run"
    )
    return get_run(store, run_id)


def _move_run(
    store: Store,
    run_id: int,
    target: str,
    *,
    action: str,
    extra: dict[str, object],
    detail: str = "",
) -> ScreeningRun:
    run = get_run(store, run_id)
    store.transition_record(
        "screening_runs",
        run,
        target,
        declarations.SCREENING_RUN_TRANSITIONS,
        label="screening run",
        action=action,
        entity="screening_run",
        detail=detail,
        extra=extra,
    )
    return get_run(store, run_id)


def _event_date(field: str, value: str | None, today: datetime.date | None) -> datetime.date:
    if value:
        return validation.parse_past_date(field, value, today)
    return validation.resolve_today(today)


@transactional
def start_run(
    store: Store,
    run_id: int,
    *,
    started_date: str | None = None,
    today: datetime.date | None = None,
) -> ScreeningRun:
    """Sow the run: planned material becomes a growing experiment."""
    started = _event_date("started_date", started_date, today)
    return _move_run(
        store,
        run_id,
        "running",
        action="climate.start",
        extra={"started_date": started.isoformat()},
    )
