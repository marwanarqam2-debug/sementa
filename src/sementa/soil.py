"""Soil health laboratory: fields, samples, panels, amendments.

Regeneration cycles reserve plots and substrate batches judge what
seedlings grew in; neither records what the seed production field
itself is made of. This module does. A field states its crop
group, texture, and irrigation. A composite sample states where in
the profile it came from, how many cores built it, and how wet the
ground was. Samples are received at the lab, assigned to a batch
with a stated capacity, and judged by a nutrient panel -- pH, EC,
organic matter, nitrogen, phosphorus, potassium, and the
micronutrients a comprehensive suite adds -- flagged against the
crop group's interpretation bands, snapshotted onto the panel so a
later band revision never rewrites history. A verified panel may
carry an amendment plan; an applied plan is verified by a later
verified panel from the same field; and resampling schedules make
sure chemistry is refreshed instead of inherited forever.

- A panel is recorded only for a sample assigned to the running
  batch it names: results cannot be invented for soil that never
  reached the bench, and a batch completes only when every
  assigned sample has its panel.
- Verification is a second person, never the analyst. Only a
  verified panel carries an amendment plan or verifies one,
  because spending money on unchecked figures is how a typo
  becomes a truckload of lime.
- Amendment lines change only in draft. Approval freezes the
  estimated cost as the sum of the lines, in integer cents.
- Excess is a finding, not a bonus: high EC prescribes leaching
  and drainage, high phosphorus prescribes restraint, and the
  verdict names mixed ground honestly instead of averaging it.
- Overdue resampling is a date, not a status somebody remembers
  to set: queues judge due dates against today.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord as _Record
from sementa.store import Store
from sementa.store import make_transition as _make_transition
from sementa.store import transactional as _transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter
from sementa.store_factories import make_lister as _make_lister


class SoilField(_Record):
    """One seed production field, its crop group and its ground."""

    code: str
    name: str
    crop_group: str
    area_hectares: float
    texture: str
    irrigation_kind: str
    location: str
    status: str
    status_reason: str
    notes: str

    @property
    def live(self) -> bool:
        """Active or resting: still in the seed rotation."""
        return self.status in declarations.SOIL_LIVE_FIELD_STATUSES

    DERIVED = ("live",)


class SoilSample(_Record):
    """One composite sample, cores and depth interval stated."""

    code: str
    field_id: int
    sample_kind: str
    sampled_date: datetime.date
    received_date: datetime.date | None
    sampler: str
    depth_top_cm: int
    depth_bottom_cm: int
    core_count: int
    moisture_condition: str
    status: str
    status_reason: str
    notes: str

    @property
    def depth_cm(self) -> int:
        """Thickness of the sampled interval, centimetres."""
        return self.depth_bottom_cm - self.depth_top_cm

    @property
    def thin_composite(self) -> bool:
        """Fewer cores than the recommended composite discipline."""
        return self.core_count < declarations.SOIL_MIN_CORES_RECOMMENDED

    @property
    def turnaround_days(self) -> int | None:
        """Days from sampling to lab receipt, once received."""
        if self.received_date is None:
            return None
        return (self.received_date - self.sampled_date).days

    DERIVED = ("depth_cm", "thin_composite", "turnaround_days")


class LabBatch(_Record):
    """One laboratory run, capacity and suite stated up front."""

    code: str
    suite: str
    lab_name: str
    planned_date: datetime.date
    started_date: datetime.date | None
    completed_date: datetime.date | None
    analyst: str
    capacity_samples: int
    fee_cents: int
    status: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Planned or running: the bench still owes this run."""
        return self.status in ("planned", "running")

    DERIVED = ("open",)


class BatchSample(_Record):
    """One sample assigned to one batch, bench position stated."""

    batch_id: int
    sample_id: int
    position: int
    notes: str


def _flag(value: float, low: float, high: float) -> str:
    """Low below the band, high above it, in_range inside."""
    return validation.band_flag(value, low, high)


def _require_depth_interval(depth_top_cm: int, depth_bottom_cm: int) -> None:
    """A depth interval must descend; samples and schedules share it."""
    if depth_bottom_cm <= depth_top_cm:
        raise ValidationError(
            f"depth_bottom_cm {depth_bottom_cm} must exceed depth_top_cm {depth_top_cm}"
        )


class NutrientPanel(_Record):
    """One analysis, flagged against its snapshotted crop band."""

    code: str
    sample_id: int
    batch_id: int
    crop_group: str
    analysis_date: datetime.date
    analyst: str
    ph: float
    ec_ds_m: float
    organic_matter_percent: float
    nitrogen_mg_kg: float
    phosphorus_mg_kg: float
    potassium_mg_kg: float
    calcium_mg_kg: float | None
    magnesium_mg_kg: float | None
    sulphur_mg_kg: float | None
    zinc_mg_kg: float | None
    boron_mg_kg: float | None
    iron_mg_kg: float | None
    manganese_mg_kg: float | None
    copper_mg_kg: float | None
    ph_min: float
    ph_max: float
    ec_min: float
    ec_max: float
    organic_matter_min: float
    organic_matter_max: float
    nitrogen_min: float
    nitrogen_max: float
    phosphorus_min: float
    phosphorus_max: float
    potassium_min: float
    potassium_max: float
    verified_by: str
    verified_date: datetime.date | None
    status: str
    status_reason: str
    notes: str

    @property
    def ph_flag(self) -> str:
        """Acid, alkaline, or in_range -- pH keeps its own words."""
        return validation.band_flag(self.ph, self.ph_min, self.ph_max, "acid", "alkaline")

    @property
    def ec_flag(self) -> str:
        """Lean, salty, or in_range -- EC keeps its own words."""
        return validation.band_flag(self.ec_ds_m, self.ec_min, self.ec_max, "lean", "salty")

    @property
    def organic_matter_flag(self) -> str:
        return _flag(
            self.organic_matter_percent,
            self.organic_matter_min,
            self.organic_matter_max,
        )

    @property
    def nitrogen_flag(self) -> str:
        return _flag(self.nitrogen_mg_kg, self.nitrogen_min, self.nitrogen_max)

    @property
    def phosphorus_flag(self) -> str:
        return _flag(self.phosphorus_mg_kg, self.phosphorus_min, self.phosphorus_max)

    @property
    def potassium_flag(self) -> str:
        return _flag(self.potassium_mg_kg, self.potassium_min, self.potassium_max)

    @property
    def flags(self) -> dict[str, str]:
        """Every measured analyte's flag, core then micronutrients.

        Core flags read the snapshotted band; micronutrient flags
        read the shared micro bands. Unmeasured micronutrients are
        absent, never flagged as zero.
        """
        judged = {
            "ph": self.ph_flag,
            "ec_ds_m": self.ec_flag,
            "organic_matter_percent": self.organic_matter_flag,
            "nitrogen_mg_kg": self.nitrogen_flag,
            "phosphorus_mg_kg": self.phosphorus_flag,
            "potassium_mg_kg": self.potassium_flag,
        }
        for analyte in declarations.SOIL_MICRO_ANALYTES:
            value = getattr(self, analyte)
            if value is not None:
                low, high = declarations.SOIL_MICRO_BANDS[analyte]
                judged[analyte] = _flag(float(value), low, high)
        return judged

    @property
    def low_analytes(self) -> list[str]:
        """Analytes below their band, acid and lean included."""
        return [name for name, flag in self.flags.items() if flag in ("low", "acid", "lean")]

    @property
    def high_analytes(self) -> list[str]:
        """Analytes above their band, alkaline and salty included."""
        return [name for name, flag in self.flags.items() if flag in ("high", "alkaline", "salty")]

    @property
    def verdict(self) -> str:
        """Balanced, deficient, excess, or honestly mixed."""
        if self.low_analytes and self.high_analytes:
            return "mixed"
        if self.low_analytes:
            return "deficient"
        if self.high_analytes:
            return "excess"
        return "balanced"

    @property
    def measured_micronutrients(self) -> int:
        """How many secondary/micronutrient figures were measured."""
        return sum(
            1 for analyte in declarations.SOIL_MICRO_ANALYTES if getattr(self, analyte) is not None
        )

    DERIVED = (
        "ph_flag",
        "ec_flag",
        "organic_matter_flag",
        "nitrogen_flag",
        "phosphorus_flag",
        "potassium_flag",
        "low_analytes",
        "high_analytes",
        "verdict",
        "measured_micronutrients",
    )


class AmendmentPlan(_Record):
    """One prescription against one verified panel, costed in cents."""

    code: str
    field_id: int
    panel_id: int
    crop_group: str
    planned_date: datetime.date
    target_date: datetime.date
    applied_date: datetime.date | None
    verified_date: datetime.date | None
    verification_panel_id: int | None
    estimated_cost_cents: int
    actual_cost_cents: int | None
    status: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Draft, approved, or applied: still owing an outcome."""
        return self.status in declarations.SOIL_OPEN_PLAN_STATUSES

    @property
    def cost_variance_cents(self) -> int | None:
        """Actual less estimated, once applied; positive is over."""
        if self.actual_cost_cents is None:
            return None
        return self.actual_cost_cents - self.estimated_cost_cents

    DERIVED = ("open", "cost_variance_cents")


class AmendmentLine(_Record):
    """One material, one target analyte, one rate, one cost."""

    plan_id: int
    amendment_kind: str
    target_analyte: str
    rate_kg_per_hectare: float
    application_method: str
    timing: str
    cost_cents: int
    notes: str


class ResamplingSchedule(_Record):
    """One resampling obligation with a due date and an interval."""

    code: str
    field_id: int
    basis_panel_id: int | None
    sample_kind: str
    due_date: datetime.date
    interval_days: int
    depth_top_cm: int
    depth_bottom_cm: int
    completed_sample_id: int | None
    completed_date: datetime.date | None
    status: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Scheduled: the field still owes this sample."""
        return self.status == "scheduled"

    DERIVED = ("open",)


get_field = make_getter("soil_fields", "soil field", SoilField)
get_field_by_code = make_code_getter("soil_fields", "soil field", SoilField)
list_fields = _make_lister(
    "soil_fields",
    SoilField,
    "code, id",
    "status@SOIL_FIELD_STATUSES crop_group@SOIL_CROP_GROUPS"
    " texture@SOIL_TEXTURES irrigation_kind@SOIL_IRRIGATION_KINDS",
)
get_sample = make_getter("soil_samples", "soil sample", SoilSample)
get_sample_by_code = make_code_getter("soil_samples", "soil sample", SoilSample)
list_samples = _make_lister(
    "soil_samples",
    SoilSample,
    "sampled_date, code, id",
    "status@SOIL_SAMPLE_STATUSES field_id sample_kind@SOIL_SAMPLE_KINDS sampler",
)
get_batch = make_getter("soil_lab_batches", "lab batch", LabBatch)
get_batch_by_code = make_code_getter("soil_lab_batches", "lab batch", LabBatch)
list_batches = _make_lister(
    "soil_lab_batches",
    LabBatch,
    "planned_date, code, id",
    "status@SOIL_BATCH_STATUSES suite@SOIL_LAB_SUITES analyst",
)
get_batch_sample = make_getter("soil_batch_samples", "batch sample", BatchSample)
list_batch_samples = _make_lister(
    "soil_batch_samples",
    BatchSample,
    "batch_id, position, id",
    "batch_id sample_id",
)
get_panel = make_getter("soil_nutrient_panels", "nutrient panel", NutrientPanel)
get_panel_by_code = make_code_getter("soil_nutrient_panels", "nutrient panel", NutrientPanel)
list_panels = _make_lister(
    "soil_nutrient_panels",
    NutrientPanel,
    "analysis_date, code, id",
    "status@SOIL_PANEL_STATUSES sample_id batch_id" " crop_group@SOIL_CROP_GROUPS analyst",
)
get_plan = make_getter("soil_amendment_plans", "amendment plan", AmendmentPlan)
get_plan_by_code = make_code_getter("soil_amendment_plans", "amendment plan", AmendmentPlan)
list_plans = _make_lister(
    "soil_amendment_plans",
    AmendmentPlan,
    "planned_date, code, id",
    "status@SOIL_PLAN_STATUSES field_id panel_id crop_group@SOIL_CROP_GROUPS",
)
get_line = make_getter("soil_amendment_lines", "amendment line", AmendmentLine)
list_lines = _make_lister(
    "soil_amendment_lines",
    AmendmentLine,
    "plan_id, amendment_kind, id",
    "plan_id amendment_kind@SOIL_AMENDMENT_KINDS" " target_analyte@SOIL_TARGET_ANALYTES",
)
get_schedule = make_getter("soil_resampling_schedules", "resampling schedule", ResamplingSchedule)
get_schedule_by_code = make_code_getter(
    "soil_resampling_schedules", "resampling schedule", ResamplingSchedule
)
list_schedules = _make_lister(
    "soil_resampling_schedules",
    ResamplingSchedule,
    "due_date, code, id",
    "status@SOIL_SCHEDULE_STATUSES field_id sample_kind@SOIL_SAMPLE_KINDS",
)
field_samples = make_child_lister(
    "soil_samples",
    SoilSample,
    "soil_fields",
    "soil field",
    "field_id",
    "sampled_date, id",
)
field_plans = make_child_lister(
    "soil_amendment_plans",
    AmendmentPlan,
    "soil_fields",
    "soil field",
    "field_id",
    "planned_date, id",
)
field_schedules = make_child_lister(
    "soil_resampling_schedules",
    ResamplingSchedule,
    "soil_fields",
    "soil field",
    "field_id",
    "due_date, id",
)
batch_assignments = make_child_lister(
    "soil_batch_samples",
    BatchSample,
    "soil_lab_batches",
    "lab batch",
    "batch_id",
    "position, id",
)
sample_assignments = make_child_lister(
    "soil_batch_samples",
    BatchSample,
    "soil_samples",
    "soil sample",
    "sample_id",
    "id",
)
sample_panels = make_child_lister(
    "soil_nutrient_panels",
    NutrientPanel,
    "soil_samples",
    "soil sample",
    "sample_id",
    "analysis_date, id",
)
batch_panels = make_child_lister(
    "soil_nutrient_panels",
    NutrientPanel,
    "soil_lab_batches",
    "lab batch",
    "batch_id",
    "analysis_date, id",
)
plan_lines = make_child_lister(
    "soil_amendment_lines",
    AmendmentLine,
    "soil_amendment_plans",
    "amendment plan",
    "plan_id",
    "amendment_kind, id",
)

_move_field = _make_transition(
    "soil_fields",
    declarations.SOIL_FIELD_TRANSITIONS,
    "soil field",
    "soil_field",
    get_field,
)
_move_sample = _make_transition(
    "soil_samples",
    declarations.SOIL_SAMPLE_TRANSITIONS,
    "soil sample",
    "soil_sample",
    get_sample,
)
_move_batch = _make_transition(
    "soil_lab_batches",
    declarations.SOIL_BATCH_TRANSITIONS,
    "lab batch",
    "soil_lab_batch",
    get_batch,
)
_move_panel = _make_transition(
    "soil_nutrient_panels",
    declarations.SOIL_PANEL_TRANSITIONS,
    "nutrient panel",
    "soil_nutrient_panel",
    get_panel,
)
_move_plan = _make_transition(
    "soil_amendment_plans",
    declarations.SOIL_PLAN_TRANSITIONS,
    "amendment plan",
    "soil_amendment_plan",
    get_plan,
)
_move_schedule = _make_transition(
    "soil_resampling_schedules",
    declarations.SOIL_SCHEDULE_TRANSITIONS,
    "resampling schedule",
    "soil_resampling_schedule",
    get_schedule,
)


def analyte_flag(analyte: str, value: float, crop_group: str) -> str:
    """Flag one value against its band, for previews and panels."""
    if analyte in declarations.SOIL_CORE_ANALYTES:
        low, high = declarations.SOIL_ANALYTE_BANDS[crop_group][analyte]
    else:
        low, high = declarations.SOIL_MICRO_BANDS[analyte]
    if analyte == "ph":
        return "acid" if value < low else "alkaline" if value > high else "in_range"
    if analyte == "ec_ds_m":
        return "lean" if value < low else "salty" if value > high else "in_range"
    return _flag(value, low, high)


def interpret_values(crop_group: str, values: dict[str, float | None]) -> dict[str, object]:
    """Flags, verdict, and suggestions for stated figures.

    Shared by the interpretation preview and panel recording, so a
    preview that says balanced and a panel that flags deficient is
    a bug in one of them, never an opinion. Unmeasured analytes
    (None) are named as unmeasured, never judged as zero.
    """
    group = validation.require_choice("crop_group", crop_group, declarations.SOIL_CROP_GROUPS)
    flags: dict[str, str] = {}
    unmeasured: list[str] = []
    for analyte in declarations.SOIL_ANALYTES:
        value = values.get(analyte)
        if value is None:
            if analyte in declarations.SOIL_CORE_ANALYTES:
                raise ValidationError(f"{analyte} is required on every panel")
            unmeasured.append(analyte)
            continue
        flags[analyte] = analyte_flag(analyte, float(value), group)
    low = [name for name, flag in flags.items() if flag in ("low", "acid", "lean")]
    high = [name for name, flag in flags.items() if flag in ("high", "alkaline", "salty")]
    verdict = "mixed" if low and high else "deficient" if low else "excess" if high else "balanced"
    return {
        "crop_group": group,
        "flags": flags,
        "low_analytes": low,
        "high_analytes": high,
        "unmeasured_analytes": unmeasured,
        "verdict": verdict,
        "suggestions": amendment_suggestions(flags),
    }


# What each flag prescribes, as (amendment_kind, method, guidance).
# Rates are starting points for the plan line, scaled by the
# agronomist to texture and target yield; the suggestion's job is
# to name the right material and the trap, not to replace judgement.
_SUGGESTIONS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("ph", "acid"): (
        "lime",
        "incorporated",
        "raise pH with lime worked in before sowing; dolomitic lime "
        "instead where magnesium is also low, and retest before "
        "adding more -- over-liming induces micronutrient lockout",
    ),
    ("ph", "alkaline"): (
        "elemental_sulphur",
        "incorporated",
        "lower pH slowly with elemental sulphur months ahead of "
        "sowing; check irrigation water alkalinity before blaming "
        "the soil alone",
    ),
    ("ec_ds_m", "salty"): (
        "leaching_irrigation",
        "surface",
        "leach salts below the rooting zone with good-quality water "
        "and confirm drainage can carry them away; gypsum first "
        "where sodium, not total salt, is the problem",
    ),
    ("ec_ds_m", "lean"): (
        "compost",
        "incorporated",
        "very low EC usually travels with low organic matter and "
        "low reserves; build both rather than chasing EC itself",
    ),
    ("organic_matter_percent", "low"): (
        "compost",
        "incorporated",
        "build organic matter with compost, manure, or a cover crop "
        "in the rotation; expect seasons, not weeks, and protect "
        "what is built with reduced tillage",
    ),
    ("nitrogen_mg_kg", "low"): (
        "nitrogen_fertiliser",
        "banded",
        "feed nitrogen split across the season rather than in one "
        "dose the next rain can leach; credit legume and manure "
        "nitrogen before buying more",
    ),
    ("nitrogen_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "hold excess nitrogen with a cover crop and cut the next "
        "dose; lush seed crops lodge, mature late, and fill poorly",
    ),
    ("phosphorus_mg_kg", "low"): (
        "phosphate_fertiliser",
        "banded",
        "band phosphate near the seed row where roots reach it "
        "early; broadcast build-up doses belong on resting fields, "
        "not in the sowing week",
    ),
    ("phosphorus_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "withhold phosphate and draw the reserve down with cropping; "
        "excess phosphorus suppresses zinc uptake and leaves in "
        "runoff",
    ),
    ("potassium_mg_kg", "low"): (
        "potash_fertiliser",
        "broadcast",
        "apply potash ahead of the seed crop; potassium shortage "
        "shows as lodging, shrivelled seed, and poor drought "
        "tolerance rather than a tidy leaf symptom",
    ),
    ("potassium_mg_kg", "high"): (
        "cover_crop",
        "surface",
        "withhold potash; excess potassium antagonises magnesium "
        "and calcium uptake even when both test adequate",
    ),
    ("calcium_mg_kg", "low"): (
        "gypsum",
        "broadcast",
        "gypsum supplies calcium without raising pH; lime instead " "where pH is also acid",
    ),
    ("magnesium_mg_kg", "low"): (
        "dolomitic_lime",
        "incorporated",
        "dolomitic lime where pH allows, epsom salt where it does "
        "not; check potassium excess is not blocking uptake",
    ),
    ("sulphur_mg_kg", "low"): (
        "gypsum",
        "broadcast",
        "sulphate sulphur (gypsum or ammonium sulphate) feeds this "
        "season; elemental sulphur must oxidise first",
    ),
    ("zinc_mg_kg", "low"): (
        "zinc_sulphate",
        "banded",
        "zinc sulphate banded or as a seed treatment; high pH and "
        "high phosphorus both deepen zinc deficiency",
    ),
    ("boron_mg_kg", "low"): (
        "borax",
        "broadcast",
        "borax at a carefully weighed low rate -- boron's window "
        "between deficiency and toxicity is the narrowest on the "
        "panel, so never estimate the dose by eye",
    ),
    ("boron_mg_kg", "high"): (
        "leaching_irrigation",
        "surface",
        "withhold all boron inputs and leach where water quality "
        "allows; boron toxicity burns leaf margins and ruins "
        "germination vigour",
    ),
    ("iron_mg_kg", "low"): (
        "compost",
        "incorporated",
        "iron chlorosis is usually high-pH lockout, not absent iron; "
        "organic matter and pH correction outlast any iron dose",
    ),
    ("manganese_mg_kg", "low"): (
        "elemental_sulphur",
        "incorporated",
        "manganese availability falls as pH rises; acidifying "
        "amendments or foliar manganese bridge the season",
    ),
    ("copper_mg_kg", "low"): (
        "compost",
        "incorporated",
        "copper deficiency bites hardest on peat and high-organic "
        "soils; small, weighed doses only, copper accumulates",
    ),
}


def amendment_suggestions(flags: dict[str, str]) -> list[dict[str, object]]:
    """Prescription starting points for every flagged analyte.

    In-range analytes suggest nothing. A flag with no table entry
    (iron or manganese high, usually waterlogging speaking) still
    earns a line naming the trap, so no finding is silently
    dropped between panel and plan.
    """
    rows: list[dict[str, object]] = []
    for analyte in declarations.SOIL_ANALYTES:
        flag = flags.get(analyte)
        if flag is None or flag == "in_range":
            continue
        kind, method, guidance_text = _SUGGESTIONS.get(
            (analyte, flag),
            (
                "drainage_work",
                "surface",
                "investigate before amending: this flag usually "
                "reports waterlogging, contamination, or a sampling "
                "artefact rather than a feeding problem",
            ),
        )
        rows.append(
            {
                "target_analyte": analyte,
                "flag": flag,
                "amendment_kind": kind,
                "application_method": method,
                "guidance": guidance_text,
            }
        )
    return rows


def field_identity(field: SoilField) -> dict[str, object]:
    """The field columns every soil row opens with, in register order."""
    return {
        "field_id": field.id,
        "field_code": field.code,
        "name": field.name,
        "crop_group": field.crop_group,
        "area_hectares": field.area_hectares,
        "texture": field.texture,
        "irrigation_kind": field.irrigation_kind,
        "location": field.location,
        "status": field.status,
    }


def batch_identity(batch: LabBatch) -> dict[str, object]:
    """The batch columns every soil row opens with, in register order."""
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "suite": batch.suite,
        "lab_name": batch.lab_name,
        "analyst": batch.analyst,
        "status": batch.status,
    }


def _verified_on(
    panel: NutrientPanel, verified_date: str | datetime.date | None, today: datetime.date | None
) -> datetime.date:
    """Verification date, never before the analysis it checks."""
    verified = validation.optional_past_date(
        "verified_date", verified_date, validation.resolve_today(today)
    )
    if verified < panel.analysis_date:
        raise ValidationError(
            f"verified_date {verified} predates panel {panel.code}"
            f" analysed {panel.analysis_date}"
        )
    return verified


def verdict_counts() -> dict[str, object]:
    """Zeroed verdict tallies, every verdict named."""
    return {"balanced": 0, "deficient": 0, "excess": 0, "mixed": 0}


def sample_discipline(sample: SoilSample) -> dict[str, object]:
    """Sampler, depth, cores, moisture: how the sample was taken."""
    return {
        "sampler": sample.sampler,
        "depth_top_cm": sample.depth_top_cm,
        "depth_bottom_cm": sample.depth_bottom_cm,
        "core_count": sample.core_count,
        "thin_composite": sample.thin_composite,
        "moisture_condition": sample.moisture_condition,
        "status": sample.status,
        "status_reason": sample.status_reason,
    }


def sample_identity(sample: SoilSample, field: SoilField) -> dict[str, object]:
    """Sample and field columns opening a sample row."""
    return {
        "sample_id": sample.id,
        "sample_code": sample.code,
        "field_code": field.code,
        "crop_group": field.crop_group,
        "sample_kind": sample.sample_kind,
        "sampled_date": sample.sampled_date.isoformat(),
    }


def schedule_terms(schedule: ResamplingSchedule) -> dict[str, object]:
    """Kind, due date, interval, and depth a schedule owes."""
    return {
        "sample_kind": schedule.sample_kind,
        "due_date": schedule.due_date.isoformat(),
        "interval_days": schedule.interval_days,
        "depth_top_cm": schedule.depth_top_cm,
        "depth_bottom_cm": schedule.depth_bottom_cm,
        "status": schedule.status,
    }


def line_row(line: AmendmentLine, field: SoilField) -> dict[str, object]:
    """One amendment line weighed over its field."""
    return {
        **line.as_dict(),
        "total_kg": round(line.rate_kg_per_hectare * field.area_hectares, 1),
    }


def _closed_extra(notes: str, recorded: str, verb: str = "cancelled") -> dict[str, object]:
    """Closed reason plus the narrative note, for cancelled records."""
    return {
        "closed_reason": recorded,
        "notes": validation.append_note(notes, f"{verb}: {recorded}"),
    }


def panel_row(panel: NutrientPanel) -> dict[str, object]:
    """One panel flat, values, flags, and verdict stated."""
    row: dict[str, object] = {
        "panel_id": panel.id,
        "panel_code": panel.code,
        "sample_id": panel.sample_id,
        "batch_id": panel.batch_id,
        "crop_group": panel.crop_group,
        "analysis_date": panel.analysis_date.isoformat(),
        "analyst": panel.analyst,
        "status": panel.status,
        "verdict": panel.verdict,
        "flags": panel.flags,
        "low_analytes": panel.low_analytes,
        "high_analytes": panel.high_analytes,
    }
    for analyte in declarations.SOIL_ANALYTES:
        row[analyte] = getattr(panel, analyte)
    return row


def samples_by_status(store: Store, field_id: int) -> dict[str, int]:
    """One field's sample counts, every status named at zero."""
    return validation.status_counts(
        declarations.SOIL_SAMPLE_STATUSES, field_samples(store, field_id)
    )


def plans_by_status(store: Store, field_id: int) -> dict[str, int]:
    """One field's plan counts, every status named at zero."""
    return validation.status_counts(declarations.SOIL_PLAN_STATUSES, field_plans(store, field_id))


def panel_field(store: Store, panel: NutrientPanel) -> SoilField:
    """The field a panel describes, through its sample."""
    return get_field(store, get_sample(store, panel.sample_id).field_id)


def latest_verified_panel(store: Store, field_id: int) -> NutrientPanel | None:
    """A field's most recent verified panel, latest date then row."""
    panels = [
        panel
        for sample in field_samples(store, field_id)
        for panel in sample_panels(store, sample.id)
        if panel.status == "verified"
    ]
    if not panels:
        return None
    return max(panels, key=lambda row: (row.analysis_date, row.id))


def batch_sample_ids(store: Store, batch_id: int) -> list[int]:
    """Sample ids assigned to one batch, bench order."""
    return [row.sample_id for row in batch_assignments(store, batch_id)]


def batch_completion_blockers(store: Store, batch_id: int) -> list[str]:
    """Why this batch cannot complete yet, if so.

    Shared by completion and its preview: the batch must be
    running, hold at least one sample, and every assigned sample
    must have a panel recorded in this batch. A sample still
    owing its panel is named, so the bench list is the refusal.
    """
    batch = get_batch(store, batch_id)
    blockers: list[str] = []
    if batch.status != "running":
        blockers.append(f"batch {batch.code} is {batch.status}; only a running batch completes")
    assigned = batch_sample_ids(store, batch_id)
    if not assigned:
        blockers.append(f"batch {batch.code} holds no samples")
    judged = {panel.sample_id for panel in batch_panels(store, batch_id)}
    for sample_id in assigned:
        if sample_id not in judged:
            sample = get_sample(store, sample_id)
            blockers.append(f"sample {sample.code} has no panel in batch {batch.code}")
    return blockers


def plan_estimated_cost_cents(store: Store, plan_id: int) -> int:
    """Summed line costs, integer cents, as approval freezes them."""
    return sum(line.cost_cents for line in plan_lines(store, plan_id))


def plan_approval_blockers(store: Store, plan_id: int) -> list[str]:
    """Why this plan cannot be approved yet, if so.

    Shared by approval and its preview: draft status, at least one
    line, and the carrying panel still verified -- a panel
    superseded after drafting must not spend money.
    """
    plan = get_plan(store, plan_id)
    blockers: list[str] = []
    if plan.status != "draft":
        blockers.append(f"plan {plan.code} is {plan.status}; only a draft approves")
    if not plan_lines(store, plan_id):
        blockers.append(f"plan {plan.code} has no amendment lines yet")
    panel = get_panel(store, plan.panel_id)
    if panel.status != "verified":
        blockers.append(
            f"panel {panel.code} is {panel.status};"
            " only a verified panel carries an approved plan"
        )
    field = get_field(store, plan.field_id)
    if not field.live:
        blockers.append(f"field {field.code} is {field.status}; no plan approves on it")
    return blockers


def _require_live_field(store: Store, field_id: int, work: str) -> SoilField:
    """A field that may still take work, or the refusal naming it."""
    field = get_field(store, field_id)
    if not field.live:
        raise RuleRefusedError(
            f"field {field.code} is {field.status}; {work} belongs on a live field"
        )
    return field


@_transactional
def create_field(
    store: Store,
    *,
    code: str,
    name: str,
    area_hectares: float,
    crop_group: str = "general",
    texture: str = "loam",
    irrigation_kind: str = "rainfed",
    location: str = "",
    notes: str = "",
) -> SoilField:
    """Register one seed production field, active in the rotation."""
    values = validation.field_values(
        "name:text120 crop_group@SOIL_CROP_GROUPS"
        " area_hectares:num0.01..100000 texture@SOIL_TEXTURES"
        " irrigation_kind@SOIL_IRRIGATION_KINDS location:opt120 notes:opt",
        locals(),
    )
    field_id = store.create_coded_record(
        "soil_fields",
        code,
        {**values, "status": "active", "status_reason": ""},
        "soil field",
        "soil.field_created",
        "soil_field",
    )
    return get_field(store, field_id)


@_transactional
def rest_field(store: Store, field_id: int, *, notes: str = "") -> SoilField:
    """Rest a field under fallow or cover crop, still sampled."""
    field = get_field(store, field_id)
    addition = validation.optional_text("notes", notes)
    extra: dict[str, object] = {"status_reason": ""}
    if addition:
        extra["notes"] = validation.append_note(field.notes, f"resting: {addition}")
    return _move_field(
        store,
        field,
        "resting",
        action="soil.field_rested",
        detail=addition or "resting",
        extra=extra,
    )


@_transactional
def reactivate_field(store: Store, field_id: int) -> SoilField:
    """Return a resting field to the seed rotation."""
    field = get_field(store, field_id)
    return _move_field(
        store,
        field,
        "active",
        action="soil.field_reactivated",
        detail=f"crop_group={field.crop_group}",
        extra={"status_reason": ""},
    )


@_transactional
def retire_field(store: Store, field_id: int, *, reason: str) -> SoilField:
    """Retire a field from seed production, reason kept.

    Open schedules and plans must be settled first: retiring the
    field out from under a due resampling or an approved plan
    would strand both obligations with nobody owning them.
    """
    field = get_field(store, field_id)
    recorded = validation.require_reason(reason)
    open_schedules = [row for row in field_schedules(store, field_id) if row.open]
    open_plans = [row for row in field_plans(store, field_id) if row.open]
    if open_schedules or open_plans:
        raise RuleRefusedError(
            f"field {field.code} still holds {len(open_schedules)} open"
            f" resampling schedule(s) and {len(open_plans)} open plan(s);"
            " settle them before retiring"
        )
    return _move_field(
        store,
        field,
        "retired",
        action="soil.field_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(field.notes, f"retired: {recorded}"),
        },
    )


@_transactional
def collect_sample(
    store: Store,
    *,
    code: str,
    field_id: int,
    sampler: str,
    sample_kind: str = "routine",
    sampled_date: str | datetime.date | None = None,
    depth_top_cm: int = 0,
    depth_bottom_cm: int = 20,
    core_count: int = 15,
    moisture_condition: str = "moist",
    notes: str = "",
    today: datetime.date | None = None,
) -> SoilSample:
    """Record one composite sample as collected, depth stated.

    The depth interval is the sample's identity: a 0-20 cm routine
    sample and a 20-40 cm subsoil sample from the same field are
    different evidence and must never be averaged into one story.
    """
    _require_live_field(store, field_id, "sampling")
    sampled = validation.optional_past_date(
        "sampled_date", sampled_date, validation.resolve_today(today)
    )
    values = validation.field_values(
        "sample_kind@SOIL_SAMPLE_KINDS sampler:text80"
        " depth_top_cm:int0..200 depth_bottom_cm:int1..300"
        " core_count:int1..500"
        " moisture_condition@SOIL_MOISTURE_CONDITIONS notes:opt",
        locals(),
    )
    _require_depth_interval(depth_top_cm, depth_bottom_cm)
    sample_id = store.create_coded_record(
        "soil_samples",
        code,
        {
            **values,
            "field_id": field_id,
            "sampled_date": sampled.isoformat(),
            "received_date": None,
            "status": "collected",
            "status_reason": "",
        },
        "soil sample",
        "soil.sample_collected",
        "soil_sample",
    )
    return get_sample(store, sample_id)


@_transactional
def receive_sample(
    store: Store,
    sample_id: int,
    *,
    received_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> SoilSample:
    """Book a collected sample into the laboratory."""
    sample = get_sample(store, sample_id)
    received = validation.optional_past_date(
        "received_date", received_date, validation.resolve_today(today)
    )
    if received < sample.sampled_date:
        raise ValidationError(
            f"received_date {received} predates sample {sample.code}"
            f" sampled {sample.sampled_date}"
        )
    return _move_sample(
        store,
        sample,
        "received",
        action="soil.sample_received",
        detail=f"turnaround_days={(received - sample.sampled_date).days}",
        extra={"received_date": received.isoformat(), "status_reason": ""},
    )


@_transactional
def reject_sample(store: Store, sample_id: int, *, reason: str) -> SoilSample:
    """Refuse a sample at the bench, reason kept for the crew.

    Unlabelled, contaminated, too little soil, wrong depth: the
    rejection reason is the field crew's training record, and the
    field still owes the sample the schedule asked for.
    """
    sample = get_sample(store, sample_id)
    recorded = validation.require_reason(reason)
    return _move_sample(
        store,
        sample,
        "rejected",
        action="soil.sample_rejected",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(sample.notes, f"rejected: {recorded}"),
        },
    )


@_transactional
def archive_sample(store: Store, sample_id: int, *, reason: str) -> SoilSample:
    """Discard the retained portion, closing the sample's story."""
    sample = get_sample(store, sample_id)
    recorded = validation.require_reason(reason)
    return _move_sample(
        store,
        sample,
        "archived",
        action="soil.sample_archived",
        detail=recorded,
        extra={
            "status_reason": "",
            "notes": validation.append_note(sample.notes, f"archived: {recorded}"),
        },
    )


@_transactional
def plan_batch(
    store: Store,
    *,
    code: str,
    planned_date: str | datetime.date,
    suite: str = "standard",
    lab_name: str = "",
    analyst: str = "",
    capacity_samples: int = 40,
    fee_cents: int = 0,
    notes: str = "",
) -> LabBatch:
    """Plan one laboratory run, capacity and fee stated in cents."""
    planned = validation.parse_date("planned_date", planned_date)
    values = validation.field_values(
        "suite@SOIL_LAB_SUITES lab_name:opt120 analyst:opt80"
        " capacity_samples:int1..1000 fee_cents:int0..100000000 notes:opt",
        locals(),
    )
    batch_id = store.create_coded_record(
        "soil_lab_batches",
        code,
        {
            **values,
            "planned_date": planned.isoformat(),
            "started_date": None,
            "completed_date": None,
            "status": "planned",
            "closed_reason": "",
        },
        "lab batch",
        "soil.batch_planned",
        "soil_lab_batch",
    )
    return get_batch(store, batch_id)


@_transactional
def add_sample_to_batch(
    store: Store, batch_id: int, *, sample_id: int, notes: str = ""
) -> BatchSample:
    """Assign one received sample to a planned batch, in capacity.

    A sample may sit in only one open batch at a time: two benches
    analysing the same bag produce two panels and an argument.
    A failed batch releases its samples for a fresh assignment.
    """
    batch = get_batch(store, batch_id)
    sample = get_sample(store, sample_id)
    if batch.status != "planned":
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};" " samples join only a planned batch"
        )
    if sample.status != "received":
        raise RuleRefusedError(
            f"sample {sample.code} is {sample.status};" " only a received sample joins a batch"
        )
    assignments = batch_assignments(store, batch_id)
    if len(assignments) >= batch.capacity_samples:
        raise RuleRefusedError(
            f"batch {batch.code} is at capacity" f" {batch.capacity_samples} samples"
        )
    if any(row.sample_id == sample_id for row in assignments):
        raise RuleRefusedError(f"sample {sample.code} is already in batch {batch.code}")
    for row in sample_assignments(store, sample_id):
        other = get_batch(store, row.batch_id)
        if other.open:
            raise RuleRefusedError(
                f"sample {sample.code} is already assigned to open" f" batch {other.code}"
            )
    values = validation.field_values("notes:opt", locals())
    position = max((row.position for row in assignments), default=0) + 1
    row_id = store.create_record(
        "soil_batch_samples",
        {"batch_id": batch_id, "sample_id": sample_id, "position": position, **values},
        "soil.batch_sample_added",
        "soil_batch_sample",
        f"batch={batch.code} sample={sample.code} position={position}",
    )
    return get_batch_sample(store, row_id)


@_transactional
def remove_sample_from_batch(store: Store, batch_sample_id: int, *, reason: str) -> LabBatch:
    """Unassign one sample from a planned batch, reason audited."""
    row = get_batch_sample(store, batch_sample_id)
    batch = get_batch(store, row.batch_id)
    sample = get_sample(store, row.sample_id)
    recorded = validation.require_reason(reason)
    if batch.status != "planned":
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};" " assignments change only while planned"
        )
    store.execute("DELETE FROM soil_batch_samples WHERE id = ?", (batch_sample_id,))
    store.audit(
        "soil.batch_sample_removed",
        "soil_batch_sample",
        batch_sample_id,
        f"batch={batch.code} sample={sample.code} reason={recorded}",
    )
    return batch


@_transactional
def start_batch(
    store: Store,
    batch_id: int,
    *,
    today: datetime.date | None = None,
    started_date: str | datetime.date | None = None,
) -> LabBatch:
    """Start the bench run; assigned samples enter analysis."""
    batch = get_batch(store, batch_id)
    assigned = batch_sample_ids(store, batch_id)
    if batch.status == "planned" and not assigned:
        raise RuleRefusedError(f"batch {batch.code} holds no samples; assign before starting")
    started = validation.optional_past_date(
        "started_date", started_date, validation.resolve_today(today)
    )
    if started < batch.planned_date:
        raise ValidationError(
            f"started_date {started} predates batch {batch.code}" f" planned {batch.planned_date}"
        )
    moved = _move_batch(
        store,
        batch,
        "running",
        action="soil.batch_started",
        detail=f"samples={len(assigned)} suite={batch.suite}",
        extra={"started_date": started.isoformat(), "closed_reason": ""},
    )
    for sample_id in assigned:
        sample = get_sample(store, sample_id)
        if sample.status == "received":
            _move_sample(
                store,
                sample,
                "in_analysis",
                action="soil.sample_in_analysis",
                detail=f"batch={batch.code}",
                extra={"status_reason": ""},
            )
    return moved


def _move_batch_samples(
    store: Store, batch: LabBatch, from_status: str, to_status: str, action: str, detail: str
) -> None:
    """Move every assigned sample in one status, batch outcome stated."""
    for sample_id in batch_sample_ids(store, batch.id):
        sample = get_sample(store, sample_id)
        if sample.status == from_status:
            _move_sample(
                store, sample, to_status, action=action, detail=detail, extra={"status_reason": ""}
            )


@_transactional
def complete_batch(
    store: Store,
    batch_id: int,
    *,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> LabBatch:
    """Complete a run once every assigned sample has its panel.

    Samples move to reported together: a half-reported batch is
    how one field gets its answer and its neighbour waits a
    season for the same bench run.
    """
    batch = get_batch(store, batch_id)
    blockers = batch_completion_blockers(store, batch_id)
    if blockers:
        raise RuleRefusedError(f"batch {batch.code} cannot complete: " + "; ".join(blockers))
    completed = validation.optional_past_date(
        "completed_date", completed_date, validation.resolve_today(today)
    )
    if batch.started_date is not None and completed < batch.started_date:
        raise ValidationError(
            f"completed_date {completed} predates batch {batch.code}"
            f" started {batch.started_date}"
        )
    moved = _move_batch(
        store,
        batch,
        "completed",
        action="soil.batch_completed",
        detail=f"samples={len(batch_sample_ids(store, batch_id))}",
        extra={"completed_date": completed.isoformat(), "closed_reason": ""},
    )
    _move_batch_samples(
        store, batch, "in_analysis", "reported", "soil.sample_reported", f"batch={batch.code}"
    )
    return moved


@_transactional
def fail_batch(
    store: Store,
    batch_id: int,
    *,
    today: datetime.date | None = None,
    completed_date: str | datetime.date | None = None,
    reason: str,
) -> LabBatch:
    """Record a broken run; samples return to received for a rerun.

    Equipment failure says nothing about the soil, so samples are
    released, not rejected: they owe a fresh batch, not a fresh
    walk across the field.
    """
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    closed = validation.optional_past_date(
        "completed_date", completed_date, validation.resolve_today(today)
    )
    moved = _move_batch(
        store,
        batch,
        "failed",
        action="soil.batch_failed",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "completed_date": closed.isoformat(),
            "notes": validation.append_note(batch.notes, f"failed: {recorded}"),
        },
    )
    _move_batch_samples(
        store,
        batch,
        "in_analysis",
        "received",
        "soil.sample_returned",
        f"batch {batch.code} failed: {recorded}",
    )
    return moved


@_transactional
def cancel_batch(store: Store, batch_id: int, *, reason: str) -> LabBatch:
    """Call a planned run off before it starts, reason kept."""
    recorded = validation.require_reason(reason)
    batch = get_batch(store, batch_id)
    return _move_batch(
        store,
        batch,
        "cancelled",
        action="soil.batch_cancelled",
        detail=recorded,
        extra=_closed_extra(batch.notes, recorded),
    )


@_transactional
def record_panel(
    store: Store,
    *,
    code: str,
    sample_id: int,
    batch_id: int,
    analyst: str,
    ph: float,
    ec_ds_m: float,
    organic_matter_percent: float,
    nitrogen_mg_kg: float,
    phosphorus_mg_kg: float,
    potassium_mg_kg: float,
    calcium_mg_kg: float | None = None,
    magnesium_mg_kg: float | None = None,
    sulphur_mg_kg: float | None = None,
    zinc_mg_kg: float | None = None,
    boron_mg_kg: float | None = None,
    iron_mg_kg: float | None = None,
    manganese_mg_kg: float | None = None,
    copper_mg_kg: float | None = None,
    crop_group: str = "",
    analysis_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> NutrientPanel:
    """Record one panel for a sample in its running batch.

    The crop group defaults to the field's; naming another judges
    the ground for next season's crop. The band is snapshotted
    onto the panel. One panel per sample per batch: a rerun is a
    new batch, and the old panel is superseded, never overwritten.
    """
    sample = get_sample(store, sample_id)
    batch = get_batch(store, batch_id)
    if batch.status != "running":
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};" " panels record only while the batch runs"
        )
    if sample_id not in batch_sample_ids(store, batch_id):
        raise RuleRefusedError(f"sample {sample.code} is not assigned to batch {batch.code}")
    if any(panel.sample_id == sample_id for panel in batch_panels(store, batch_id)):
        raise RuleRefusedError(
            f"sample {sample.code} already has a panel in batch"
            f" {batch.code}; a rerun is a new batch"
        )
    field = get_field(store, sample.field_id)
    group = validation.require_choice(
        "crop_group",
        crop_group or field.crop_group,
        declarations.SOIL_CROP_GROUPS,
    )
    analysed = validation.optional_past_date(
        "analysis_date", analysis_date, validation.resolve_today(today)
    )
    if analysed < sample.sampled_date:
        raise ValidationError(
            f"analysis_date {analysed} predates sample {sample.code}"
            f" sampled {sample.sampled_date}"
        )
    values = validation.field_values(
        "analyst:text80 ph:num0..14 ec_ds_m:num0..50"
        " organic_matter_percent:num0..100 nitrogen_mg_kg:num0..10000"
        " phosphorus_mg_kg:num0..10000 potassium_mg_kg:num0..100000"
        " calcium_mg_kg:opt-num0..100000 magnesium_mg_kg:opt-num0..100000"
        " sulphur_mg_kg:opt-num0..10000 zinc_mg_kg:opt-num0..1000"
        " boron_mg_kg:opt-num0..1000 iron_mg_kg:opt-num0..10000"
        " manganese_mg_kg:opt-num0..10000 copper_mg_kg:opt-num0..1000"
        " notes:opt",
        locals(),
    )
    band = declarations.SOIL_ANALYTE_BANDS[group]
    panel_id = store.create_coded_record(
        "soil_nutrient_panels",
        code,
        {
            **values,
            "sample_id": sample_id,
            "batch_id": batch_id,
            "crop_group": group,
            "analysis_date": analysed.isoformat(),
            "ph_min": band["ph"][0],
            "ph_max": band["ph"][1],
            "ec_min": band["ec_ds_m"][0],
            "ec_max": band["ec_ds_m"][1],
            "organic_matter_min": band["organic_matter_percent"][0],
            "organic_matter_max": band["organic_matter_percent"][1],
            "nitrogen_min": band["nitrogen_mg_kg"][0],
            "nitrogen_max": band["nitrogen_mg_kg"][1],
            "phosphorus_min": band["phosphorus_mg_kg"][0],
            "phosphorus_max": band["phosphorus_mg_kg"][1],
            "potassium_min": band["potassium_mg_kg"][0],
            "potassium_max": band["potassium_mg_kg"][1],
            "verified_by": "",
            "verified_date": None,
            "status": "recorded",
            "status_reason": "",
        },
        "nutrient panel",
        "soil.panel_recorded",
        "soil_nutrient_panel",
    )
    return get_panel(store, panel_id)


@_transactional
def verify_panel(
    store: Store,
    panel_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> NutrientPanel:
    """Verify a panel by a second person, never its analyst."""
    panel = get_panel(store, panel_id)
    verifier = validation.require_text("verified_by", verified_by, max_length=80)
    if verifier == panel.analyst:
        raise RuleRefusedError(
            f"panel {panel.code} was analysed by {panel.analyst};"
            " verification is a second person, not a signature"
        )
    verified = _verified_on(panel, verified_date, today)
    return _move_panel(
        store,
        panel,
        "verified",
        action="soil.panel_verified",
        detail=f"verified_by={verifier} verdict={panel.verdict}",
        extra={
            "verified_by": verifier,
            "verified_date": verified.isoformat(),
            "status_reason": "",
        },
    )


@_transactional
def supersede_panel(store: Store, panel_id: int, *, reason: str) -> NutrientPanel:
    """Retire a panel in favour of a rerun, reason kept.

    Plans already verified against it keep their history; a draft
    plan still leaning on it will refuse approval until it is
    rebuilt on the replacement panel.
    """
    panel = get_panel(store, panel_id)
    recorded = validation.require_reason(reason)
    return _move_panel(
        store,
        panel,
        "superseded",
        action="soil.panel_superseded",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(panel.notes, f"superseded: {recorded}"),
        },
    )


@_transactional
def create_plan(
    store: Store,
    *,
    code: str,
    panel_id: int,
    planned_date: str | datetime.date,
    target_date: str | datetime.date,
    notes: str = "",
) -> AmendmentPlan:
    """Draft one amendment plan against one verified panel.

    Field and crop group come from the panel, never restated by
    hand: a plan that names a different field from its evidence
    is a prescription for ground nobody tested.
    """
    panel = get_panel(store, panel_id)
    if panel.status != "verified":
        raise RuleRefusedError(
            f"panel {panel.code} is {panel.status};"
            " only a verified panel carries an amendment plan"
        )
    field = _require_live_field(store, panel_field(store, panel).id, "amendment")
    planned = validation.parse_date("planned_date", planned_date)
    target = validation.parse_date("target_date", target_date)
    validation.require_date_order("planned_date", planned, "target_date", target)
    values = validation.field_values("notes:opt", locals())
    plan_id = store.create_coded_record(
        "soil_amendment_plans",
        code,
        {
            **values,
            "field_id": field.id,
            "panel_id": panel_id,
            "crop_group": panel.crop_group,
            "planned_date": planned.isoformat(),
            "target_date": target.isoformat(),
            "applied_date": None,
            "verified_date": None,
            "verification_panel_id": None,
            "estimated_cost_cents": 0,
            "actual_cost_cents": None,
            "status": "draft",
            "closed_reason": "",
        },
        "amendment plan",
        "soil.plan_created",
        "soil_amendment_plan",
    )
    return get_plan(store, plan_id)


@_transactional
def add_line(
    store: Store,
    plan_id: int,
    *,
    amendment_kind: str,
    target_analyte: str,
    rate_kg_per_hectare: float = 0.0,
    application_method: str = "broadcast",
    timing: str = "",
    cost_cents: int = 0,
    notes: str = "",
) -> AmendmentLine:
    """Add one prescription line to a draft plan.

    One line per material per target: two lime lines for pH at
    different rates is an argument, not a plan -- settle the rate
    and state it once. Rate may be zero for leaching and drainage
    lines, whose dose is water and work, not kilograms.
    """
    plan = get_plan(store, plan_id)
    if plan.status != "draft":
        raise RuleRefusedError(
            f"plan {plan.code} is {plan.status};"
            " lines change only in draft, a revised plan is a new plan"
        )
    values = validation.field_values(
        "amendment_kind@SOIL_AMENDMENT_KINDS"
        " target_analyte@SOIL_TARGET_ANALYTES"
        " rate_kg_per_hectare:num0..100000"
        " application_method@SOIL_AMENDMENT_METHODS timing:opt120"
        " cost_cents:int0..100000000 notes:opt",
        locals(),
    )
    if any(
        row.amendment_kind == amendment_kind and row.target_analyte == target_analyte
        for row in plan_lines(store, plan_id)
    ):
        raise RuleRefusedError(
            f"plan {plan.code} already has a {amendment_kind} line"
            f" for {target_analyte}; remove it before restating the rate"
        )
    line_id = store.create_record(
        "soil_amendment_lines",
        {"plan_id": plan_id, **values},
        "soil.plan_line_added",
        "soil_amendment_line",
        f"plan={plan.code} kind={amendment_kind} target={target_analyte}"
        f" rate={values['rate_kg_per_hectare']} cost_cents={values['cost_cents']}",
    )
    return get_line(store, line_id)


@_transactional
def remove_line(store: Store, line_id: int) -> AmendmentPlan:
    """Remove one line from a draft plan, returning the plan."""
    line = get_line(store, line_id)
    plan = get_plan(store, line.plan_id)
    if plan.status != "draft":
        raise RuleRefusedError(f"plan {plan.code} is {plan.status}; lines change only in draft")
    store.execute("DELETE FROM soil_amendment_lines WHERE id = ?", (line_id,))
    store.audit(
        "soil.plan_line_removed",
        "soil_amendment_line",
        line_id,
        f"plan={plan.code} kind={line.amendment_kind}" f" target={line.target_analyte}",
    )
    return plan


@_transactional
def approve_plan(store: Store, plan_id: int) -> AmendmentPlan:
    """Approve a draft, freezing its estimated cost from the lines."""
    plan = get_plan(store, plan_id)
    blockers = plan_approval_blockers(store, plan_id)
    if blockers:
        raise RuleRefusedError(f"plan {plan.code} cannot approve: " + "; ".join(blockers))
    estimate = plan_estimated_cost_cents(store, plan_id)
    return _move_plan(
        store,
        plan,
        "approved",
        action="soil.plan_approved",
        detail=f"lines={len(plan_lines(store, plan_id))}" f" estimated_cost_cents={estimate}",
        extra={"estimated_cost_cents": estimate, "closed_reason": ""},
    )


@_transactional
def apply_plan(
    store: Store,
    plan_id: int,
    *,
    actual_cost_cents: int,
    applied_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> AmendmentPlan:
    """Record the material on the field, actual cost in cents."""
    plan = get_plan(store, plan_id)
    actual = validation.require_int(
        "actual_cost_cents", actual_cost_cents, minimum=0, maximum=100_000_000
    )
    applied = validation.optional_past_date(
        "applied_date", applied_date, validation.resolve_today(today)
    )
    if applied < plan.planned_date:
        raise ValidationError(
            f"applied_date {applied} predates plan {plan.code}" f" planned {plan.planned_date}"
        )
    addition = validation.optional_text("notes", notes)
    extra: dict[str, object] = {
        "applied_date": applied.isoformat(),
        "actual_cost_cents": actual,
        "closed_reason": "",
    }
    if addition:
        extra["notes"] = validation.append_note(plan.notes, f"applied: {addition}")
    return _move_plan(
        store,
        plan,
        "applied",
        action="soil.plan_applied",
        detail=f"actual_cost_cents={actual}" f" estimated_cost_cents={plan.estimated_cost_cents}",
        extra=extra,
    )


@_transactional
def verify_plan(
    store: Store,
    plan_id: int,
    *,
    verification_panel_id: int,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> AmendmentPlan:
    """Verify an applied plan with a later verified panel.

    The proving panel must be verified, from the same field, and
    analysed after application: ground cannot answer a treatment
    before it receives it, and a neighbour's chemistry proves
    nothing about this field.
    """
    plan = get_plan(store, plan_id)
    panel = get_panel(store, verification_panel_id)
    if plan.status != "applied":
        raise RuleRefusedError(f"plan {plan.code} is {plan.status}; only an applied plan verifies")
    if panel.status != "verified":
        raise RuleRefusedError(
            f"panel {panel.code} is {panel.status};" " only a verified panel verifies a plan"
        )
    if panel_field(store, panel).id != plan.field_id:
        raise RuleRefusedError(
            f"panel {panel.code} describes field"
            f" {panel_field(store, panel).code}, not plan {plan.code}'s field"
        )
    if plan.applied_date is not None and panel.analysis_date <= plan.applied_date:
        raise RuleRefusedError(
            f"panel {panel.code} analysed {panel.analysis_date}, not after"
            f" plan {plan.code} applied {plan.applied_date}"
        )
    verified = _verified_on(panel, verified_date, today)
    return _move_plan(
        store,
        plan,
        "verified",
        action="soil.plan_verified",
        detail=f"verification_panel={panel.code} verdict={panel.verdict}",
        extra={
            "verified_date": verified.isoformat(),
            "verification_panel_id": verification_panel_id,
            "closed_reason": "",
        },
    )


@_transactional
def cancel_plan(store: Store, plan_id: int, *, reason: str) -> AmendmentPlan:
    """Call a draft or approved plan off, reason kept.

    An applied plan cannot be cancelled: the material is on the
    ground, and the honest endings are verification or a new plan
    that answers what the first one did.
    """
    plan = get_plan(store, plan_id)
    recorded = validation.require_reason(reason)
    return _move_plan(
        store,
        plan,
        "cancelled",
        action="soil.plan_cancelled",
        detail=recorded,
        extra={
            "closed_reason": recorded,
            "notes": validation.append_note(plan.notes, f"cancelled: {recorded}"),
        },
    )


@_transactional
def schedule_resampling(
    store: Store,
    *,
    code: str,
    field_id: int,
    due_date: str | datetime.date,
    basis_panel_id: int | None = None,
    sample_kind: str = "resample",
    interval_days: int = 365,
    depth_top_cm: int = 0,
    depth_bottom_cm: int = 20,
    notes: str = "",
) -> ResamplingSchedule:
    """Schedule one resampling obligation for a live field.

    The basis panel, when named, must describe this field: a due
    date argued from another field's chemistry is a diary entry
    with no evidence under it. Depth defaults to the routine
    0-20 cm interval so resamples compare like with like.
    """
    field = _require_live_field(store, field_id, "resampling")
    if basis_panel_id is not None:
        panel = get_panel(store, basis_panel_id)
        if panel_field(store, panel).id != field_id:
            raise RuleRefusedError(f"panel {panel.code} does not describe field {field.code}")
    due = validation.parse_date("due_date", due_date)
    values = validation.field_values(
        "sample_kind@SOIL_SAMPLE_KINDS interval_days:int1..3650"
        " depth_top_cm:int0..200 depth_bottom_cm:int1..300 notes:opt",
        locals(),
    )
    _require_depth_interval(depth_top_cm, depth_bottom_cm)
    schedule_id = store.create_coded_record(
        "soil_resampling_schedules",
        code,
        {
            **values,
            "field_id": field_id,
            "basis_panel_id": basis_panel_id,
            "due_date": due.isoformat(),
            "completed_sample_id": None,
            "completed_date": None,
            "status": "scheduled",
            "closed_reason": "",
        },
        "resampling schedule",
        "soil.resampling_scheduled",
        "soil_resampling_schedule",
    )
    return get_schedule(store, schedule_id)


@_transactional
def complete_schedule(
    store: Store,
    schedule_id: int,
    *,
    sample_id: int,
    next_code: str = "",
    today: datetime.date | None = None,
) -> ResamplingSchedule:
    """Complete a schedule with the sample that answered it.

    The answering sample must come from the same field at the
    scheduled depth interval and not be rejected: a shallow grab
    sample does not discharge a subsoil obligation. Naming
    ``next_code`` spawns the next obligation one interval after
    the answering sample was taken, so the cycle never depends
    on somebody remembering to restart it.
    """
    schedule = get_schedule(store, schedule_id)
    sample = get_sample(store, sample_id)
    if sample.field_id != schedule.field_id:
        raise RuleRefusedError(
            f"sample {sample.code} is from another field;"
            f" schedule {schedule.code} owes its own field a sample"
        )
    if sample.status == "rejected":
        raise RuleRefusedError(
            f"sample {sample.code} was rejected ({sample.status_reason});"
            " a rejected sample discharges nothing"
        )
    if (sample.depth_top_cm, sample.depth_bottom_cm) != (
        schedule.depth_top_cm,
        schedule.depth_bottom_cm,
    ):
        raise RuleRefusedError(
            f"sample {sample.code} is {sample.depth_top_cm}-"
            f"{sample.depth_bottom_cm} cm; schedule {schedule.code}"
            f" owes {schedule.depth_top_cm}-{schedule.depth_bottom_cm} cm"
        )
    completed = validation.resolve_today(today)
    if completed < sample.sampled_date:
        raise ValidationError(
            f"completion {completed} predates sample {sample.code}"
            f" sampled {sample.sampled_date}"
        )
    moved = _move_schedule(
        store,
        schedule,
        "completed",
        action="soil.resampling_completed",
        detail=f"sample={sample.code} due={schedule.due_date}",
        extra={
            "completed_sample_id": sample_id,
            "completed_date": completed.isoformat(),
            "closed_reason": "",
        },
    )
    if next_code:
        schedule_resampling(
            store,
            code=next_code,
            field_id=schedule.field_id,
            due_date=sample.sampled_date + datetime.timedelta(days=schedule.interval_days),
            sample_kind=schedule.sample_kind,
            interval_days=schedule.interval_days,
            depth_top_cm=schedule.depth_top_cm,
            depth_bottom_cm=schedule.depth_bottom_cm,
            notes=f"spawned by schedule {schedule.code}",
        )
    return moved


@_transactional
def miss_schedule(store: Store, schedule_id: int, *, reason: str) -> ResamplingSchedule:
    """Record a season that passed unsampled, reason kept."""
    schedule = get_schedule(store, schedule_id)
    recorded = validation.require_reason(reason)
    return _move_schedule(
        store,
        schedule,
        "missed",
        action="soil.resampling_missed",
        detail=recorded,
        extra=_closed_extra(schedule.notes, recorded, "missed"),
    )


@_transactional
def cancel_schedule(store: Store, schedule_id: int, *, reason: str) -> ResamplingSchedule:
    """Call a schedule off, reason kept, field released."""
    recorded = validation.require_reason(reason)
    schedule = get_schedule(store, schedule_id)
    return _move_schedule(
        store,
        schedule,
        "cancelled",
        action="soil.resampling_cancelled",
        detail=recorded,
        extra=_closed_extra(schedule.notes, recorded),
    )


__all__ = [
    "AmendmentLine",
    "AmendmentPlan",
    "BatchSample",
    "LabBatch",
    "NutrientPanel",
    "ResamplingSchedule",
    "SoilField",
    "SoilSample",
    "add_line",
    "add_sample_to_batch",
    "amendment_suggestions",
    "analyte_flag",
    "apply_plan",
    "approve_plan",
    "archive_sample",
    "batch_assignments",
    "batch_completion_blockers",
    "batch_identity",
    "batch_panels",
    "batch_sample_ids",
    "cancel_batch",
    "cancel_plan",
    "cancel_schedule",
    "collect_sample",
    "complete_batch",
    "complete_schedule",
    "create_field",
    "create_plan",
    "fail_batch",
    "field_identity",
    "field_plans",
    "field_samples",
    "field_schedules",
    "get_batch",
    "get_batch_by_code",
    "get_batch_sample",
    "get_field",
    "get_field_by_code",
    "get_line",
    "get_panel",
    "get_panel_by_code",
    "get_plan",
    "get_plan_by_code",
    "get_sample",
    "get_sample_by_code",
    "get_schedule",
    "get_schedule_by_code",
    "interpret_values",
    "latest_verified_panel",
    "line_row",
    "list_batch_samples",
    "list_batches",
    "list_fields",
    "list_lines",
    "list_panels",
    "list_plans",
    "list_samples",
    "list_schedules",
    "miss_schedule",
    "panel_field",
    "panel_row",
    "plan_approval_blockers",
    "plan_batch",
    "plan_estimated_cost_cents",
    "plan_lines",
    "plans_by_status",
    "reactivate_field",
    "receive_sample",
    "record_panel",
    "reject_sample",
    "remove_line",
    "remove_sample_from_batch",
    "rest_field",
    "retire_field",
    "sample_assignments",
    "sample_discipline",
    "sample_identity",
    "sample_panels",
    "samples_by_status",
    "schedule_resampling",
    "schedule_terms",
    "start_batch",
    "supersede_panel",
    "verdict_counts",
    "verify_panel",
    "verify_plan",
]
