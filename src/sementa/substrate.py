"""Substrate: recipes, ingredient lots, batches that must earn use.

Glasshouse bookings reserve benches and regeneration cycles reserve
plots; neither records what the seedlings actually grew in. This
module does. A recipe states a growing medium as ingredient
proportions by volume. Ingredient lots state what the store holds,
with expiry dates. Mixing a batch deducts real lots
first-expiry-first-out and records every draw, so a failed bench can
be traced to the bale it came from. The batch then has to earn its
way to a bench: a heat treatment inside its temperature/time window,
then a pH/EC quality test inside the crop group's band. Only a ready
batch takes allocations, and allocations together may never promise
more volume than the batch holds.

- Proportions sum to 100 percent before a recipe activates, and an
  active recipe never changes: a revised mix is a new recipe, so
  batches already mixed keep the traceability they were mixed under.
- Mixing refuses on any ingredient shortfall, naming every short
  ingredient at once, and deducts nothing on refusal. Quarantined,
  expired, and depleted lots never feed a batch.
- Treatment is judged on measured temperature and duration against
  the method's window, ceiling included for pasteurisation: cooking
  media too hot releases manganese and ammonia, so hotter is not
  always safer. A run outside its window fails and quarantines the
  batch with the figures in the reason.
- Quality tests snapshot the crop band they were judged against and
  are recorded pass or fail; a fail quarantines the batch. Rework
  returns it to mixed for adjustment, retreatment, and retest --
  there is no path from quarantined straight to a bench.
- Expiry is a date, not a status somebody remembers to set:
  allocation refuses a batch past its expiry whatever its status
  says, and the queues name batches and lots expiring soon.
"""

import datetime

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.store import make_transition as _make_transition
from sementa.store import transactional as _transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter
from sementa.store_factories import make_lister as _make_lister


class SubstrateRecipe(TimestampedRecord):
    """One growing-medium mix, proportions held by its components."""

    code: str
    name: str
    crop_group: str
    shelf_life_days: int
    status: str
    status_reason: str
    notes: str

    @property
    def live(self) -> bool:
        """Draft or active: not yet retired history."""
        return self.status != "retired"

    DERIVED = ("live",)


class RecipeComponent(TimestampedRecord):
    """One ingredient's share of one recipe, percent by volume."""

    recipe_id: int
    ingredient_kind: str
    proportion_percent: float
    notes: str


class IngredientLot(TimestampedRecord):
    """One delivered lot of one ingredient, remainder drawn down."""

    code: str
    ingredient_kind: str
    supplier: str
    initial_volume_litres: float
    remaining_volume_litres: float
    received_date: datetime.date
    expiry_date: datetime.date
    storage_kind: str
    storage_location: str
    status: str
    status_reason: str
    notes: str

    @property
    def remaining_percent(self) -> float:
        """Remainder as a share of what was delivered."""
        return round(100.0 * self.remaining_volume_litres / self.initial_volume_litres, 1)

    @property
    def low(self) -> bool:
        """Available and at or below the low line: reorder soon."""
        return (
            self.status == "available"
            and self.remaining_percent <= declarations.SUBSTRATE_LOT_LOW_PERCENT
        )

    DERIVED = ("remaining_percent", "low")


class SubstrateBatch(TimestampedRecord):
    """One mixed batch, earning ready through treatment and test."""

    code: str
    recipe_id: int
    volume_litres: float
    mixed_date: datetime.date
    expiry_date: datetime.date
    storage_location: str
    storage_kind: str
    notes: str
    status: str
    status_reason: str

    @property
    def live(self) -> bool:
        """Still owing work or allocatable; not expired/disposed."""
        return self.status in declarations.SUBSTRATE_LIVE_BATCH_STATUSES

    @property
    def shelf_life_days(self) -> int:
        """Days from mixing to expiry, as mixed."""
        return (self.expiry_date - self.mixed_date).days

    DERIVED = ("live", "shelf_life_days")


class BatchIngredient(TimestampedRecord):
    """One draw: this batch took this volume from this lot."""

    batch_id: int
    ingredient_lot_id: int
    ingredient_kind: str
    volume_litres: float
    notes: str


class TreatmentRun(TimestampedRecord):
    """One heat treatment, judged on measured temperature and time."""

    code: str
    batch_id: int
    method: str
    planned_date: datetime.date
    completed_date: datetime.date | None
    temperature_c: float | None
    duration_minutes: int | None
    operator: str
    status: str
    closed_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Planned: the batch still owes this treatment."""
        return self.status == "planned"

    @property
    def meets_threshold(self) -> bool | None:
        """Inside the method window, once measured; else unknown."""
        if self.temperature_c is None or self.duration_minutes is None:
            return None
        return treatment_meets(self.method, self.temperature_c, self.duration_minutes)

    DERIVED = ("open", "meets_threshold")


class QualityTest(TimestampedRecord):
    """One pH/EC judgement, flagged against its snapshotted band."""

    code: str
    batch_id: int
    crop_group: str
    test_date: datetime.date
    ph: float
    ec_ms_cm: float
    ph_min: float
    ph_max: float
    ec_min: float
    ec_max: float
    tester: str
    notes: str

    @property
    def ph_flag(self) -> str:
        """Acid below the band, alkaline above it, in_range inside."""
        return validation.band_flag(self.ph, self.ph_min, self.ph_max, "acid", "alkaline")

    @property
    def ec_flag(self) -> str:
        """Lean below the band, salty above it, in_range inside."""
        return validation.band_flag(self.ec_ms_cm, self.ec_min, self.ec_max, "lean", "salty")

    @property
    def passed(self) -> bool:
        """Both readings inside their bands, endpoints included."""
        return self.ph_flag == "in_range" and self.ec_flag == "in_range"

    DERIVED = ("ph_flag", "ec_flag", "passed")


class SubstrateAllocation(TimestampedRecord):
    """One promise of batch volume to a bench, trial, or plot."""

    code: str
    batch_id: int
    destination_kind: str
    destination_code: str
    volume_litres: float
    allocated_date: datetime.date
    closed_date: datetime.date | None
    status: str
    closed_reason: str
    notes: str

    @property
    def holding(self) -> bool:
        """Allocated or used: still counts against the batch."""
        return self.status in declarations.SUBSTRATE_HOLDING_ALLOCATION_STATUSES

    DERIVED = ("holding",)


get_recipe = make_getter("substrate_recipes", "substrate recipe", SubstrateRecipe)
get_recipe_by_code = make_code_getter("substrate_recipes", "substrate recipe", SubstrateRecipe)
list_recipes = _make_lister(
    "substrate_recipes",
    SubstrateRecipe,
    "code, id",
    "status@SUBSTRATE_RECIPE_STATUSES crop_group@SUBSTRATE_CROP_GROUPS",
)
get_component = make_getter("substrate_recipe_components", "recipe component", RecipeComponent)
list_components = _make_lister(
    "substrate_recipe_components",
    RecipeComponent,
    "recipe_id, ingredient_kind, id",
    "recipe_id ingredient_kind@SUBSTRATE_INGREDIENT_KINDS",
)
get_lot = make_getter("substrate_ingredient_lots", "ingredient lot", IngredientLot)
get_lot_by_code = make_code_getter("substrate_ingredient_lots", "ingredient lot", IngredientLot)
list_lots = _make_lister(
    "substrate_ingredient_lots",
    IngredientLot,
    "expiry_date, code, id",
    "status@SUBSTRATE_INGREDIENT_LOT_STATUSES"
    " ingredient_kind@SUBSTRATE_INGREDIENT_KINDS"
    " storage_kind@SUBSTRATE_STORAGE_KINDS supplier",
)
get_batch = make_getter("substrate_batches", "substrate batch", SubstrateBatch)
get_batch_by_code = make_code_getter("substrate_batches", "substrate batch", SubstrateBatch)
list_batches = _make_lister(
    "substrate_batches",
    SubstrateBatch,
    "mixed_date, code, id",
    "status@SUBSTRATE_BATCH_STATUSES recipe_id" " storage_kind@SUBSTRATE_STORAGE_KINDS",
)
get_batch_ingredient = make_getter(
    "substrate_batch_ingredients", "batch ingredient", BatchIngredient
)
list_batch_ingredients = _make_lister(
    "substrate_batch_ingredients",
    BatchIngredient,
    "batch_id, ingredient_kind, id",
    "batch_id ingredient_lot_id" " ingredient_kind@SUBSTRATE_INGREDIENT_KINDS",
)
get_treatment = make_getter("substrate_treatment_runs", "treatment run", TreatmentRun)
get_treatment_by_code = make_code_getter("substrate_treatment_runs", "treatment run", TreatmentRun)
list_treatments = _make_lister(
    "substrate_treatment_runs",
    TreatmentRun,
    "planned_date, code, id",
    "status@SUBSTRATE_TREATMENT_STATUSES batch_id" " method@SUBSTRATE_TREATMENT_METHODS",
)
get_quality_test = make_getter("substrate_quality_tests", "quality test", QualityTest)
get_quality_test_by_code = make_code_getter("substrate_quality_tests", "quality test", QualityTest)
list_quality_tests = _make_lister(
    "substrate_quality_tests",
    QualityTest,
    "test_date, code, id",
    "batch_id crop_group@SUBSTRATE_CROP_GROUPS tester",
)
get_allocation = make_getter("substrate_allocations", "substrate allocation", SubstrateAllocation)
get_allocation_by_code = make_code_getter(
    "substrate_allocations", "substrate allocation", SubstrateAllocation
)
list_allocations = _make_lister(
    "substrate_allocations",
    SubstrateAllocation,
    "allocated_date, code, id",
    "status@SUBSTRATE_ALLOCATION_STATUSES batch_id"
    " destination_kind@SUBSTRATE_DESTINATION_KINDS destination_code",
)
recipe_components = make_child_lister(
    "substrate_recipe_components",
    RecipeComponent,
    "substrate_recipes",
    "substrate recipe",
    "recipe_id",
    "ingredient_kind, id",
)
recipe_batches = make_child_lister(
    "substrate_batches",
    SubstrateBatch,
    "substrate_recipes",
    "substrate recipe",
    "recipe_id",
    "mixed_date, id",
)
batch_ingredients = make_child_lister(
    "substrate_batch_ingredients",
    BatchIngredient,
    "substrate_batches",
    "substrate batch",
    "batch_id",
    "ingredient_kind, id",
)
lot_draws = make_child_lister(
    "substrate_batch_ingredients",
    BatchIngredient,
    "substrate_ingredient_lots",
    "ingredient lot",
    "ingredient_lot_id",
    "id",
)
batch_treatments = make_child_lister(
    "substrate_treatment_runs",
    TreatmentRun,
    "substrate_batches",
    "substrate batch",
    "batch_id",
    "planned_date, id",
)
batch_quality_tests = make_child_lister(
    "substrate_quality_tests",
    QualityTest,
    "substrate_batches",
    "substrate batch",
    "batch_id",
    "test_date, id",
)
batch_allocations = make_child_lister(
    "substrate_allocations",
    SubstrateAllocation,
    "substrate_batches",
    "substrate batch",
    "batch_id",
    "allocated_date, id",
)

_move_recipe = _make_transition(
    "substrate_recipes",
    declarations.SUBSTRATE_RECIPE_TRANSITIONS,
    "substrate recipe",
    "substrate_recipe",
    get_recipe,
)
_move_lot = _make_transition(
    "substrate_ingredient_lots",
    declarations.SUBSTRATE_INGREDIENT_LOT_TRANSITIONS,
    "ingredient lot",
    "substrate_ingredient_lot",
    get_lot,
)
_move_batch = _make_transition(
    "substrate_batches",
    declarations.SUBSTRATE_BATCH_TRANSITIONS,
    "substrate batch",
    "substrate_batch",
    get_batch,
)
_move_treatment = _make_transition(
    "substrate_treatment_runs",
    declarations.SUBSTRATE_TREATMENT_TRANSITIONS,
    "treatment run",
    "substrate_treatment_run",
    get_treatment,
)
_move_allocation = _make_transition(
    "substrate_allocations",
    declarations.SUBSTRATE_ALLOCATION_TRANSITIONS,
    "substrate allocation",
    "substrate_allocation",
    get_allocation,
)


def treatment_meets(method: str, temperature_c: float, duration_minutes: int) -> bool:
    """Whether measured figures sit inside the method's window."""
    low, high, minutes = declarations.SUBSTRATE_TREATMENT_THRESHOLDS[method]
    return (
        temperature_c >= low
        and (high is None or temperature_c <= high)
        and duration_minutes >= minutes
    )


def treatment_shortfall(method: str, temperature_c: float, duration_minutes: int) -> list[str]:
    """Why measured figures miss the window, each miss named."""
    low, high, minutes = declarations.SUBSTRATE_TREATMENT_THRESHOLDS[method]
    misses: list[str] = []
    if temperature_c < low:
        misses.append(f"{temperature_c} C below the {low} C minimum for {method}")
    if high is not None and temperature_c > high:
        misses.append(f"{temperature_c} C above the {high} C ceiling for {method}")
    if duration_minutes < minutes:
        misses.append(
            f"{duration_minutes} minutes below the {minutes} minute" f" minimum for {method}"
        )
    return misses


def treatment_figures(
    temperature_c: float | None, duration_minutes: int | None
) -> tuple[float, int]:
    """Measured treatment figures, validated once for core and preview."""
    temperature = validation.require_number(
        "temperature_c", temperature_c, minimum=0.0, maximum=200.0
    )
    duration = validation.require_int(
        "duration_minutes", duration_minutes, minimum=1, maximum=10080
    )
    return temperature, duration


def quarantine_batch_with_reason(
    store: Store, batch: SubstrateBatch, reason: str, note: str
) -> SubstrateBatch:
    """Quarantine a batch, reason in status and note alike."""
    return _move_batch(
        store,
        batch,
        "quarantined",
        action="substrate.batch_quarantined",
        detail=reason,
        extra={
            "status_reason": reason,
            "notes": validation.append_note(batch.notes, note),
        },
    )


def batch_identity(batch: SubstrateBatch, recipe: SubstrateRecipe) -> dict[str, object]:
    """Batch and recipe columns opening a batch row."""
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "recipe_code": recipe.code,
        "crop_group": recipe.crop_group,
        "status": batch.status,
        "status_reason": batch.status_reason,
    }


def quality_test_row(test: QualityTest) -> dict[str, object]:
    """One quality test flat, band snapshot and flags stated."""
    return {
        "quality_test_id": test.id,
        "quality_test_code": test.code,
        "crop_group": test.crop_group,
        "test_date": test.test_date.isoformat(),
        "ph": test.ph,
        "ph_min": test.ph_min,
        "ph_max": test.ph_max,
        "ph_flag": test.ph_flag,
        "ec_ms_cm": test.ec_ms_cm,
        "ec_min": test.ec_min,
        "ec_max": test.ec_max,
        "ec_flag": test.ec_flag,
        "passed": test.passed,
        "tester": test.tester,
    }


def batches_by_status(store: Store, recipe_id: int) -> dict[str, int]:
    """One recipe's batch counts, every status named at zero."""
    return validation.status_counts(
        declarations.SUBSTRATE_BATCH_STATUSES, recipe_batches(store, recipe_id)
    )


def allocations_by_status(store: Store, batch_id: int) -> dict[str, int]:
    """One batch's allocation counts, every status named at zero."""
    return validation.status_counts(
        declarations.SUBSTRATE_ALLOCATION_STATUSES,
        batch_allocations(store, batch_id),
    )


def recipe_proportion_total(store: Store, recipe_id: int) -> float:
    """Summed component proportions, rounded as staff state them."""
    return round(sum(row.proportion_percent for row in recipe_components(store, recipe_id)), 2)


def activation_blockers(store: Store, recipe_id: int) -> list[str]:
    """Why this recipe cannot activate yet, if so.

    Shared by activation and its preview. The gate is arithmetic,
    not opinion: at least one component, proportions summing to
    100 percent within the stated tolerance.
    """
    recipe = get_recipe(store, recipe_id)
    blockers: list[str] = []
    if recipe.status != "draft":
        blockers.append(f"recipe {recipe.code} is {recipe.status}; only a draft activates")
    components = recipe_components(store, recipe_id)
    if not components:
        blockers.append(f"recipe {recipe.code} has no components yet")
    total = recipe_proportion_total(store, recipe_id)
    if round(abs(total - 100.0), 2) > declarations.SUBSTRATE_RECIPE_TOTAL_TOLERANCE:
        blockers.append(
            f"proportions sum to {total} percent, not 100;" " adjust components before activating"
        )
    return blockers


def usable_lots(store: Store, ingredient_kind: str, on_date: datetime.date) -> list[IngredientLot]:
    """Available, unexpired lots of one ingredient, expiry first."""
    lots = [
        lot
        for lot in list_lots(
            store, status="available", ingredient_kind=ingredient_kind, limit=10000
        )
        if lot.remaining_volume_litres > 0 and lot.expiry_date >= on_date
    ]
    lots.sort(key=lambda lot: (lot.expiry_date, lot.received_date, lot.id))
    return lots


def ingredient_plan(
    store: Store,
    recipe_id: int,
    volume_litres: float,
    mixed_date: datetime.date,
) -> list[dict[str, object]]:
    """Per-ingredient requirement against usable stock, for one mix.

    Required volume is the recipe proportion of the batch volume;
    available volume counts only available lots unexpired on the
    mixing date, the same lots mixing would draw from.
    """
    rows: list[dict[str, object]] = []
    for component in recipe_components(store, recipe_id):
        required = round(volume_litres * component.proportion_percent / 100.0, 2)
        lots = usable_lots(store, component.ingredient_kind, mixed_date)
        available = round(sum(lot.remaining_volume_litres for lot in lots), 2)
        rows.append(
            {
                "ingredient_kind": component.ingredient_kind,
                "proportion_percent": component.proportion_percent,
                "required_litres": required,
                "available_litres": available,
                "shortfall_litres": round(max(0.0, required - available), 2),
                "lot_codes": [lot.code for lot in lots],
            }
        )
    return rows


def _volume_or_blocker(volume_litres: float | None, blockers: list[str]) -> float | None:
    """Validated volume, or None with the refusal appended."""
    try:
        return validation.require_number(
            "volume_litres", volume_litres, minimum=0.01, maximum=1_000_000.0
        )
    except ValidationError as error:
        blockers.append(str(error))
        return None


def mixing_blockers(
    store: Store,
    recipe_id: int,
    volume_litres: float | None,
    mixed_date: datetime.date,
) -> list[str]:
    """Why this batch cannot mix yet, if so.

    Shared by mixing and its preview. Every short ingredient is
    named in one refusal, so one trip to the store fixes the whole
    mix instead of discovering shortages one refusal at a time.
    """
    recipe = get_recipe(store, recipe_id)
    blockers: list[str] = []
    if recipe.status != "active":
        blockers.append(f"recipe {recipe.code} is {recipe.status};" " only an active recipe mixes")
    volume = _volume_or_blocker(volume_litres, blockers)
    if volume is None:
        return blockers
    for row in ingredient_plan(store, recipe_id, volume, mixed_date):
        if float(str(row["shortfall_litres"])) > 0:
            blockers.append(
                f"{row['ingredient_kind']} short"
                f" {row['shortfall_litres']} litres"
                f" (needs {row['required_litres']},"
                f" usable stock {row['available_litres']})"
            )
    return blockers


def batch_allocated_litres(store: Store, batch_id: int) -> float:
    """Volume held by allocated or used allocations of one batch."""
    return round(
        sum(row.volume_litres for row in batch_allocations(store, batch_id) if row.holding),
        2,
    )


def batch_available_litres(store: Store, batch_id: int) -> float:
    """Batch volume not yet promised or used."""
    batch = get_batch(store, batch_id)
    return round(batch.volume_litres - batch_allocated_litres(store, batch_id), 2)


def allocation_blockers(
    store: Store,
    batch_id: int,
    volume_litres: float | None,
    allocated_date: datetime.date,
) -> list[str]:
    """Why this volume cannot be promised from this batch, if so.

    Shared by allocation and its preview: the batch must be ready,
    unexpired on the allocation date, and hold at least the volume
    unpromised. A quarantined batch names its reason, because the
    bench crew deserve to know whether it is chemistry or paperwork.
    """
    batch = get_batch(store, batch_id)
    blockers: list[str] = []
    if batch.status != "ready":
        detail = f" ({batch.status_reason})" if batch.status_reason else ""
        blockers.append(
            f"batch {batch.code} is {batch.status}{detail};" " only a ready batch takes allocations"
        )
    if allocated_date > batch.expiry_date:
        blockers.append(
            f"batch {batch.code} expired {batch.expiry_date};"
            f" allocation on {allocated_date} is too late"
        )
    if allocated_date < batch.mixed_date:
        blockers.append(
            f"allocated_date {allocated_date} predates batch"
            f" {batch.code} mixed {batch.mixed_date}"
        )
    volume = _volume_or_blocker(volume_litres, blockers)
    if volume is None:
        return blockers
    available = batch_available_litres(store, batch_id)
    if volume > available:
        blockers.append(
            f"volume {volume} litres exceeds batch {batch.code}"
            f" unpromised volume {available} litres"
            f" of {batch.volume_litres} litres"
        )
    return blockers


@_transactional
def create_recipe(
    store: Store,
    *,
    code: str,
    name: str,
    crop_group: str = "general",
    shelf_life_days: int = 90,
    notes: str = "",
) -> SubstrateRecipe:
    """Register one draft mix; proportions arrive as components."""
    values = validation.field_values(
        "name:text120 crop_group@SUBSTRATE_CROP_GROUPS" " shelf_life_days:int1..1095 notes:opt",
        locals(),
    )
    recipe_id = store.create_coded_record(
        "substrate_recipes",
        code,
        {**values, "status": "draft", "status_reason": ""},
        "substrate recipe",
        "substrate.recipe_created",
        "substrate_recipe",
    )
    return get_recipe(store, recipe_id)


@_transactional
def add_component(
    store: Store,
    recipe_id: int,
    *,
    ingredient_kind: str,
    proportion_percent: float,
    notes: str = "",
) -> RecipeComponent:
    """Add one ingredient share to a draft recipe.

    One row per ingredient, and the running total may not pass 100
    percent: overshooting in draft and fixing it later is how a
    110 percent mix reaches a bench. Active recipes refuse edits.
    """
    recipe = get_recipe(store, recipe_id)
    if recipe.status != "draft":
        raise RuleRefusedError(
            f"recipe {recipe.code} is {recipe.status};"
            " components change only in draft, a revised mix is a new recipe"
        )
    values = validation.field_values(
        "ingredient_kind@SUBSTRATE_INGREDIENT_KINDS" " proportion_percent:num0.01..100 notes:opt",
        locals(),
    )
    existing = recipe_components(store, recipe_id)
    if any(row.ingredient_kind == ingredient_kind for row in existing):
        raise RuleRefusedError(
            f"recipe {recipe.code} already has a {ingredient_kind} component;"
            " remove it before restating the share"
        )
    total = round(
        recipe_proportion_total(store, recipe_id) + float(str(values["proportion_percent"])),
        2,
    )
    if total > 100.0 + declarations.SUBSTRATE_RECIPE_TOTAL_TOLERANCE:
        raise RuleRefusedError(
            f"adding {values['proportion_percent']} percent {ingredient_kind}"
            f" takes recipe {recipe.code} to {total} percent, past 100"
        )
    component_id = store.create_record(
        "substrate_recipe_components",
        {"recipe_id": recipe_id, **values},
        "substrate.component_added",
        "substrate_recipe_component",
        f"recipe={recipe.code} ingredient={ingredient_kind}"
        f" proportion={values['proportion_percent']}",
    )
    return get_component(store, component_id)


@_transactional
def remove_component(store: Store, component_id: int) -> SubstrateRecipe:
    """Remove one share from a draft recipe, returning the recipe."""
    component = get_component(store, component_id)
    recipe = get_recipe(store, component.recipe_id)
    if recipe.status != "draft":
        raise RuleRefusedError(
            f"recipe {recipe.code} is {recipe.status};" " components change only in draft"
        )
    store.execute("DELETE FROM substrate_recipe_components WHERE id = ?", (component_id,))
    store.audit(
        "substrate.component_removed",
        "substrate_recipe_component",
        component_id,
        f"recipe={recipe.code} ingredient={component.ingredient_kind}"
        f" proportion={component.proportion_percent}",
    )
    return recipe


@_transactional
def activate_recipe(store: Store, recipe_id: int) -> SubstrateRecipe:
    """Activate a draft whose proportions sum to 100 percent."""
    recipe = get_recipe(store, recipe_id)
    blockers = activation_blockers(store, recipe_id)
    if blockers:
        raise RuleRefusedError(f"recipe {recipe.code} cannot activate: " + "; ".join(blockers))
    return _move_recipe(
        store,
        recipe,
        "active",
        action="substrate.recipe_activated",
        detail=f"crop_group={recipe.crop_group}"
        f" total={recipe_proportion_total(store, recipe_id)}",
        extra={"status_reason": ""},
    )


@_transactional
def retire_recipe(store: Store, recipe_id: int, *, reason: str) -> SubstrateRecipe:
    """Retire a mix for good; batches already mixed keep its name."""
    recipe = get_recipe(store, recipe_id)
    recorded = validation.require_reason(reason)
    return _move_recipe(
        store,
        recipe,
        "retired",
        action="substrate.recipe_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(recipe.notes, f"retired: {recorded}"),
        },
    )


@_transactional
def receive_lot(
    store: Store,
    *,
    code: str,
    ingredient_kind: str,
    volume_litres: float,
    expiry_date: str | datetime.date,
    supplier: str = "",
    received_date: str | datetime.date | None = None,
    storage_kind: str = "dry_store",
    storage_location: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> IngredientLot:
    """Register one delivered ingredient lot, remainder as delivered."""
    as_of = validation.resolve_today(today)
    received = validation.optional_past_date("received_date", received_date, as_of)
    expiry = validation.parse_date("expiry_date", expiry_date)
    validation.require_date_order("received_date", received, "expiry_date", expiry)
    values = validation.field_values(
        "ingredient_kind@SUBSTRATE_INGREDIENT_KINDS supplier:opt120"
        " volume_litres:num0.01..1000000"
        " storage_kind@SUBSTRATE_STORAGE_KINDS storage_location:opt120"
        " notes:opt",
        locals(),
    )
    volume = float(str(values.pop("volume_litres")))
    lot_id = store.create_coded_record(
        "substrate_ingredient_lots",
        code,
        {
            **values,
            "initial_volume_litres": volume,
            "remaining_volume_litres": volume,
            "received_date": received.isoformat(),
            "expiry_date": expiry.isoformat(),
            "status": "available",
            "status_reason": "",
        },
        "ingredient lot",
        "substrate.lot_received",
        "substrate_ingredient_lot",
    )
    return get_lot(store, lot_id)


@_transactional
def record_lot_remaining(
    store: Store, lot_id: int, *, remaining_volume_litres: float, notes: str = ""
) -> IngredientLot:
    """Correct a remainder to what the store count actually says.

    Spillage, a torn bale, a count that was wrong at delivery: the
    counted figure overwrites the arithmetic, old figure in the
    audit. Zero depletes an available lot; a positive correction
    revives a depleted one. Quarantined, expired, and retired lots
    refuse -- their remainder is evidence, not stock.
    """
    lot = get_lot(store, lot_id)
    if lot.status not in ("available", "depleted"):
        raise RuleRefusedError(
            f"lot {lot.code} is {lot.status};"
            " only available or depleted lots take a stock correction"
        )
    remaining = validation.require_number(
        "remaining_volume_litres",
        remaining_volume_litres,
        minimum=0.0,
        maximum=lot.initial_volume_litres,
    )
    if remaining > 0 and lot.status == "depleted":
        _move_lot(
            store,
            lot,
            "available",
            action="substrate.lot_restored",
            detail=f"stock count found {round(remaining, 2)} litres",
            extra={"status_reason": ""},
        )
        lot = get_lot(store, lot_id)
    addition = validation.optional_text("notes", notes)
    if addition:
        store.update_field(
            "substrate_ingredient_lots",
            "notes",
            validation.append_note(lot.notes, f"stock count: {addition}"),
            lot_id,
        )
    store.audited_update(
        "substrate_ingredient_lots",
        "remaining_volume_litres",
        round(remaining, 2),
        lot_id,
        "substrate.lot_remaining_recorded",
        "substrate_ingredient_lot",
        f"remaining {lot.remaining_volume_litres} -> {round(remaining, 2)}",
    )
    if remaining == 0 and lot.status == "available":
        return _move_lot(
            store,
            get_lot(store, lot_id),
            "depleted",
            action="substrate.lot_depleted",
            detail="stock count reached zero",
            extra={"status_reason": ""},
        )
    return get_lot(store, lot_id)


@_transactional
def quarantine_lot(store: Store, lot_id: int, *, reason: str) -> IngredientLot:
    """Hold a lot out of mixing: wet, contaminated, pest signs."""
    lot = get_lot(store, lot_id)
    recorded = validation.require_reason(reason)
    return _move_lot(
        store,
        lot,
        "quarantined",
        action="substrate.lot_quarantined",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(lot.notes, f"quarantined: {recorded}"),
        },
    )


@_transactional
def release_lot(store: Store, lot_id: int, *, today: datetime.date | None = None) -> IngredientLot:
    """Return a quarantined lot to stock, if it has not expired."""
    lot = get_lot(store, lot_id)
    as_of = validation.resolve_today(today)
    if lot.expiry_date < as_of:
        raise RuleRefusedError(
            f"lot {lot.code} expired {lot.expiry_date};"
            " expired stock is not released back to mixing"
        )
    if lot.remaining_volume_litres <= 0:
        raise RuleRefusedError(f"lot {lot.code} holds nothing; release would promise air")
    return _move_lot(
        store,
        lot,
        "available",
        action="substrate.lot_released",
        detail=f"remaining={lot.remaining_volume_litres}",
        extra={"status_reason": ""},
    )


@_transactional
def expire_lot(store: Store, lot_id: int, *, reason: str) -> IngredientLot:
    """Mark a lot expired or spoiled, reason kept, stock withdrawn."""
    lot = get_lot(store, lot_id)
    recorded = validation.require_reason(reason)
    return _move_lot(
        store,
        lot,
        "expired",
        action="substrate.lot_expired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(lot.notes, f"expired: {recorded}"),
        },
    )


@_transactional
def retire_lot(store: Store, lot_id: int, *, reason: str) -> IngredientLot:
    """Retire a lot record for good, remainder becoming history."""
    lot = get_lot(store, lot_id)
    recorded = validation.require_reason(reason)
    return _move_lot(
        store,
        lot,
        "retired",
        action="substrate.lot_retired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(lot.notes, f"retired: {recorded}"),
        },
    )


@_transactional
def mix_batch(
    store: Store,
    *,
    code: str,
    recipe_id: int,
    volume_litres: float,
    mixed_date: str | datetime.date | None = None,
    storage_kind: str = "dry_store",
    storage_location: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> SubstrateBatch:
    """Mix one batch, deducting ingredient lots expiry-first.

    The draw, the batch, and each lot remainder move in one
    transaction: a shortfall on any ingredient refuses the whole
    mix and deducts nothing. A lot drawn to zero depletes. Expiry
    is mixed date plus the recipe's shelf life.
    """
    recipe = get_recipe(store, recipe_id)
    as_of = validation.resolve_today(today)
    mixed = validation.optional_past_date("mixed_date", mixed_date, as_of)
    blockers = mixing_blockers(store, recipe_id, volume_litres, mixed)
    if blockers:
        raise RuleRefusedError(
            f"recipe {recipe.code} cannot mix {volume_litres} litres: " + "; ".join(blockers)
        )
    values = validation.field_values(
        "volume_litres:num0.01..1000000"
        " storage_kind@SUBSTRATE_STORAGE_KINDS storage_location:opt120"
        " notes:opt",
        locals(),
    )
    volume = float(str(values["volume_litres"]))
    expiry = mixed + datetime.timedelta(days=recipe.shelf_life_days)
    batch_id = store.create_coded_record(
        "substrate_batches",
        code,
        {
            **values,
            "recipe_id": recipe_id,
            "mixed_date": mixed.isoformat(),
            "expiry_date": expiry.isoformat(),
            "status": "mixed",
            "status_reason": "",
        },
        "substrate batch",
        "substrate.batch_mixed",
        "substrate_batch",
    )
    for component in recipe_components(store, recipe_id):
        owed = round(volume * component.proportion_percent / 100.0, 2)
        for lot in usable_lots(store, component.ingredient_kind, mixed):
            if owed <= 0:
                break
            drawn = round(min(owed, lot.remaining_volume_litres), 2)
            if drawn <= 0:
                continue
            store.create_record(
                "substrate_batch_ingredients",
                {
                    "batch_id": batch_id,
                    "ingredient_lot_id": lot.id,
                    "ingredient_kind": component.ingredient_kind,
                    "volume_litres": drawn,
                    "notes": "",
                },
                "substrate.batch_ingredient_drawn",
                "substrate_batch_ingredient",
                f"batch={code} lot={lot.code} litres={drawn}",
            )
            remaining = round(lot.remaining_volume_litres - drawn, 2)
            store.audited_update(
                "substrate_ingredient_lots",
                "remaining_volume_litres",
                remaining,
                lot.id,
                "substrate.lot_drawn",
                "substrate_ingredient_lot",
                f"batch {code} drew {drawn} litres;"
                f" remaining {lot.remaining_volume_litres} -> {remaining}",
            )
            if remaining == 0:
                _move_lot(
                    store,
                    get_lot(store, lot.id),
                    "depleted",
                    action="substrate.lot_depleted",
                    detail=f"drawn to zero by batch {code}",
                    extra={"status_reason": ""},
                )
            owed = round(owed - drawn, 2)
    return get_batch(store, batch_id)


@_transactional
def quarantine_batch(store: Store, batch_id: int, *, reason: str) -> SubstrateBatch:
    """Hold a batch out of allocation by hand, reason kept."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move_batch(
        store,
        batch,
        "quarantined",
        action="substrate.batch_quarantined",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(batch.notes, f"quarantined: {recorded}"),
        },
    )


@_transactional
def rework_batch(store: Store, batch_id: int, *, reason: str) -> SubstrateBatch:
    """Return a quarantined batch to mixed for adjustment.

    Rework is not release: the batch owes a fresh treatment pass
    and a fresh quality pass before any bench sees it. The reason
    (lime added, leached, blended down) stays in the notes.
    """
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    return _move_batch(
        store,
        batch,
        "mixed",
        action="substrate.batch_reworked",
        detail=recorded,
        extra={
            "status_reason": "",
            "notes": validation.append_note(batch.notes, f"reworked: {recorded}"),
        },
    )


@_transactional
def expire_batch(
    store: Store,
    batch_id: int,
    *,
    reason: str,
    today: datetime.date | None = None,
) -> SubstrateBatch:
    """Mark a batch expired, only once its expiry date has passed.

    Spoilage before the date is quarantine, not expiry; keeping
    the words apart keeps the shelf-life evidence honest.
    """
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    as_of = validation.resolve_today(today)
    if batch.expiry_date >= as_of:
        raise RuleRefusedError(
            f"batch {batch.code} expires {batch.expiry_date}, not yet;"
            " spoil-age before the date is quarantine, not expiry"
        )
    return _move_batch(
        store,
        batch,
        "expired",
        action="substrate.batch_expired",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(batch.notes, f"expired: {recorded}"),
        },
    )


@_transactional
def dispose_batch(store: Store, batch_id: int, *, reason: str) -> SubstrateBatch:
    """Dispose of a batch for good, open promises settled first."""
    batch = get_batch(store, batch_id)
    recorded = validation.require_reason(reason)
    open_promises = [row for row in batch_allocations(store, batch_id) if row.status == "allocated"]
    if open_promises:
        raise RuleRefusedError(
            f"batch {batch.code} still holds {len(open_promises)} allocated"
            " promise(s); return or cancel them before disposal"
        )
    return _move_batch(
        store,
        batch,
        "disposed",
        action="substrate.batch_disposed",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(batch.notes, f"disposed: {recorded}"),
        },
    )


@_transactional
def plan_treatment(
    store: Store,
    *,
    code: str,
    batch_id: int,
    planned_date: str | datetime.date,
    method: str = "pasteurisation",
    operator: str = "",
    notes: str = "",
) -> TreatmentRun:
    """Plan one heat run against a batch that may still be treated."""
    batch = get_batch(store, batch_id)
    if batch.status in ("expired", "disposed"):
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};" " only a live batch takes a treatment plan"
        )
    planned = validation.parse_date("planned_date", planned_date)
    if planned < batch.mixed_date:
        raise ValidationError(
            f"planned_date {planned} predates batch {batch.code}" f" mixed {batch.mixed_date}"
        )
    values = validation.field_values(
        "method@SUBSTRATE_TREATMENT_METHODS operator:opt80 notes:opt",
        locals(),
    )
    run_id = store.create_coded_record(
        "substrate_treatment_runs",
        code,
        {
            **values,
            "batch_id": batch_id,
            "planned_date": planned.isoformat(),
            "completed_date": None,
            "temperature_c": None,
            "duration_minutes": None,
            "status": "planned",
            "closed_reason": "",
        },
        "treatment run",
        "substrate.treatment_planned",
        "substrate_treatment_run",
    )
    return get_treatment(store, run_id)


@_transactional
def complete_treatment(
    store: Store,
    treatment_id: int,
    *,
    temperature_c: float | None,
    duration_minutes: int | None,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
    notes: str = "",
) -> TreatmentRun:
    """Close a run on its measured figures, pass or fail.

    Inside the method window the run completes and the batch moves
    to treated (a ready batch retreated owes a fresh quality test,
    so it steps back too). Outside it the run is recorded failed
    with each miss named and the batch is quarantined: the figures
    are evidence either way, never refused as bad news.
    """
    run = get_treatment(store, treatment_id)
    batch = get_batch(store, run.batch_id)
    if run.status != "planned":
        raise RuleRefusedError(
            f"treatment {run.code} is {run.status};" " only a planned run can complete"
        )
    if batch.status in ("expired", "disposed"):
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};"
            " fail or cancel the run instead of completing it"
        )
    temperature, duration = treatment_figures(temperature_c, duration_minutes)
    completed = validation.optional_past_date(
        "completed_date", completed_date, validation.resolve_today(today)
    )
    if completed < batch.mixed_date:
        raise ValidationError(
            f"completed_date {completed} predates batch {batch.code}" f" mixed {batch.mixed_date}"
        )
    misses = treatment_shortfall(run.method, temperature, duration)
    addition = validation.optional_text("notes", notes)
    extra: dict[str, object] = {
        "completed_date": completed.isoformat(),
        "temperature_c": temperature,
        "duration_minutes": duration,
    }
    if addition:
        extra["notes"] = validation.append_note(run.notes, addition)
    if misses:
        reason = "; ".join(misses)
        moved = _move_treatment(
            store,
            run,
            "failed",
            action="substrate.treatment_failed",
            detail=reason,
            extra={**extra, "closed_reason": reason},
        )
        quarantine_batch_with_reason(
            store,
            batch,
            f"treatment {run.code} failed: {reason}",
            f"quarantined: treatment {run.code} failed",
        )
        return moved
    moved = _move_treatment(
        store,
        run,
        "completed",
        action="substrate.treatment_completed",
        detail=f"method={run.method} temperature_c={temperature}" f" duration_minutes={duration}",
        extra=extra,
    )
    if batch.status != "treated":
        _move_batch(
            store,
            batch,
            "treated",
            action="substrate.batch_treated",
            detail=f"treatment {run.code} passed at {temperature} C" f" for {duration} minutes",
            extra={"status_reason": ""},
        )
    return moved


@_transactional
def fail_treatment(
    store: Store,
    treatment_id: int,
    *,
    reason: str,
    completed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> TreatmentRun:
    """Record a run that broke down, batch left as it stands.

    Equipment failure says nothing about the media, so unlike a
    below-threshold completion it does not quarantine the batch;
    the batch simply still owes a treatment.
    """
    run = get_treatment(store, treatment_id)
    recorded = validation.require_reason(reason)
    completed = validation.optional_past_date(
        "completed_date", completed_date, validation.resolve_today(today)
    )
    return _move_treatment(
        store,
        run,
        "failed",
        action="substrate.treatment_failed",
        detail=recorded,
        extra={"closed_reason": recorded, "completed_date": completed.isoformat()},
    )


@_transactional
def cancel_treatment(store: Store, treatment_id: int, *, reason: str) -> TreatmentRun:
    """Call a planned run off before it heats, reason kept."""
    run = get_treatment(store, treatment_id)
    recorded = validation.require_reason(reason)
    return _move_treatment(
        store,
        run,
        "cancelled",
        action="substrate.treatment_cancelled",
        detail=recorded,
        extra={
            "notes": validation.append_note(run.notes, f"cancelled: {recorded}"),
            "closed_reason": recorded,
        },
    )


@_transactional
def record_quality_test(
    store: Store,
    *,
    code: str,
    batch_id: int,
    ph: float,
    ec_ms_cm: float,
    tester: str,
    crop_group: str = "",
    test_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> QualityTest:
    """Record one pH/EC judgement; pass readies, fail quarantines.

    Only a treated or ready batch is tested -- testing untreated
    media proves nothing a bench can rely on, and a quarantined
    batch reworks and retreats first. The crop group defaults to
    the recipe's; naming another judges the batch for that crop.
    The band is snapshotted onto the test.
    """
    batch = get_batch(store, batch_id)
    if batch.status not in ("treated", "ready"):
        raise RuleRefusedError(
            f"batch {batch.code} is {batch.status};"
            " only a treated or ready batch takes a quality test"
        )
    recipe = get_recipe(store, batch.recipe_id)
    group = crop_group or recipe.crop_group
    values = validation.field_values(
        "ph:num0..14 ec_ms_cm:num0..20 tester:text80 notes:opt",
        locals(),
    )
    group = validation.require_choice("crop_group", group, declarations.SUBSTRATE_CROP_GROUPS)
    tested = validation.optional_past_date("test_date", test_date, validation.resolve_today(today))
    if tested < batch.mixed_date:
        raise ValidationError(
            f"test_date {tested} predates batch {batch.code}" f" mixed {batch.mixed_date}"
        )
    ph_min, ph_max, ec_min, ec_max = declarations.SUBSTRATE_CROP_BANDS[group]
    test_id = store.create_coded_record(
        "substrate_quality_tests",
        code,
        {
            **values,
            "batch_id": batch_id,
            "crop_group": group,
            "test_date": tested.isoformat(),
            "ph_min": ph_min,
            "ph_max": ph_max,
            "ec_min": ec_min,
            "ec_max": ec_max,
        },
        "quality test",
        "substrate.quality_tested",
        "substrate_quality_test",
    )
    test = get_quality_test(store, test_id)
    if test.passed:
        if batch.status == "treated":
            _move_batch(
                store,
                batch,
                "ready",
                action="substrate.batch_ready",
                detail=f"quality test {code} passed for {group}:"
                f" pH {test.ph}, EC {test.ec_ms_cm}",
                extra={"status_reason": ""},
            )
    else:
        reason = (
            f"quality test {code} failed for {group}:"
            f" pH {test.ph} ({test.ph_flag}, band {ph_min}-{ph_max}),"
            f" EC {test.ec_ms_cm} ({test.ec_flag}, band {ec_min}-{ec_max})"
        )
        quarantine_batch_with_reason(store, batch, reason, f"quarantined: {reason}")
    return test


@_transactional
def allocate_batch(
    store: Store,
    *,
    code: str,
    batch_id: int,
    destination_code: str,
    volume_litres: float,
    destination_kind: str = "bench",
    allocated_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> SubstrateAllocation:
    """Promise ready batch volume to a bench, trial, or plot."""
    batch = get_batch(store, batch_id)
    allocated = validation.optional_past_date(
        "allocated_date", allocated_date, validation.resolve_today(today)
    )
    blockers = allocation_blockers(store, batch_id, volume_litres, allocated)
    if blockers:
        raise RuleRefusedError(
            f"batch {batch.code} cannot allocate {volume_litres} litres: " + "; ".join(blockers)
        )
    values = validation.field_values(
        "destination_kind@SUBSTRATE_DESTINATION_KINDS"
        " destination_code:text80 volume_litres:num0.01..1000000 notes:opt",
        locals(),
    )
    allocation_id = store.create_coded_record(
        "substrate_allocations",
        code,
        {
            **values,
            "batch_id": batch_id,
            "allocated_date": allocated.isoformat(),
            "closed_date": None,
            "status": "allocated",
            "closed_reason": "",
        },
        "substrate allocation",
        "substrate.batch_allocated",
        "substrate_allocation",
    )
    return get_allocation(store, allocation_id)


@_transactional
def mark_allocation_used(
    store: Store,
    allocation_id: int,
    *,
    used_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> SubstrateAllocation:
    """Record promised media actually going into pots or plots.

    The batch is rechecked at use: media quarantined or expired
    since allocation must not reach a bench on an old promise.
    """
    allocation = get_allocation(store, allocation_id)
    batch = get_batch(store, allocation.batch_id)
    used = validation.optional_past_date("used_date", used_date, validation.resolve_today(today))
    if used < allocation.allocated_date:
        raise ValidationError(
            f"used_date {used} predates allocation {allocation.code}"
            f" allocated {allocation.allocated_date}"
        )
    if allocation.status == "allocated":
        if batch.status != "ready":
            raise RuleRefusedError(
                f"batch {batch.code} is {batch.status};"
                " allocated media is not used until the batch is ready again"
            )
        if used > batch.expiry_date:
            raise RuleRefusedError(
                f"batch {batch.code} expired {batch.expiry_date};" f" use on {used} is too late"
            )
    return _move_allocation(
        store,
        allocation,
        "used",
        action="substrate.allocation_used",
        detail=f"batch={batch.code} destination={allocation.destination_code}",
        extra={"closed_date": used.isoformat(), "closed_reason": ""},
    )


@_transactional
def return_allocation(
    store: Store,
    allocation_id: int,
    *,
    reason: str,
    returned_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> SubstrateAllocation:
    """Release promised volume back to the batch, reason kept."""
    allocation = get_allocation(store, allocation_id)
    recorded = validation.require_reason(reason)
    returned = validation.optional_past_date(
        "returned_date", returned_date, validation.resolve_today(today)
    )
    if returned < allocation.allocated_date:
        raise ValidationError(
            f"returned_date {returned} predates allocation"
            f" {allocation.code} allocated {allocation.allocated_date}"
        )
    return _move_allocation(
        store,
        allocation,
        "returned",
        action="substrate.allocation_returned",
        detail=recorded,
        extra={
            "closed_date": returned.isoformat(),
            "closed_reason": recorded,
            "notes": validation.append_note(allocation.notes, f"returned: {recorded}"),
        },
    )


@_transactional
def cancel_allocation(
    store: Store,
    allocation_id: int,
    *,
    reason: str,
    cancelled_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> SubstrateAllocation:
    """Call a promise off before use, releasing its volume."""
    allocation = get_allocation(store, allocation_id)
    recorded = validation.require_reason(reason)
    cancelled = validation.optional_past_date(
        "cancelled_date", cancelled_date, validation.resolve_today(today)
    )
    if cancelled < allocation.allocated_date:
        raise ValidationError(
            f"cancelled_date {cancelled} predates allocation"
            f" {allocation.code} allocated {allocation.allocated_date}"
        )
    return _move_allocation(
        store,
        allocation,
        "cancelled",
        action="substrate.allocation_cancelled",
        detail=recorded,
        extra={
            "closed_date": cancelled.isoformat(),
            "closed_reason": recorded,
            "notes": validation.append_note(allocation.notes, f"cancelled: {recorded}"),
        },
    )


__all__ = [
    "BatchIngredient",
    "IngredientLot",
    "QualityTest",
    "RecipeComponent",
    "SubstrateAllocation",
    "SubstrateBatch",
    "SubstrateRecipe",
    "TreatmentRun",
    "activate_recipe",
    "activation_blockers",
    "add_component",
    "allocate_batch",
    "allocation_blockers",
    "allocations_by_status",
    "batch_allocated_litres",
    "batch_allocations",
    "batch_available_litres",
    "batch_identity",
    "batch_ingredients",
    "batch_quality_tests",
    "batch_treatments",
    "batches_by_status",
    "cancel_allocation",
    "cancel_treatment",
    "complete_treatment",
    "create_recipe",
    "dispose_batch",
    "expire_batch",
    "expire_lot",
    "fail_treatment",
    "get_allocation",
    "get_allocation_by_code",
    "get_batch",
    "get_batch_by_code",
    "get_batch_ingredient",
    "get_component",
    "get_lot",
    "get_lot_by_code",
    "get_quality_test",
    "get_quality_test_by_code",
    "get_recipe",
    "get_recipe_by_code",
    "get_treatment",
    "get_treatment_by_code",
    "ingredient_plan",
    "list_allocations",
    "list_batch_ingredients",
    "list_batches",
    "list_components",
    "list_lots",
    "list_quality_tests",
    "list_recipes",
    "list_treatments",
    "lot_draws",
    "mark_allocation_used",
    "mix_batch",
    "mixing_blockers",
    "plan_treatment",
    "quality_test_row",
    "quarantine_batch",
    "quarantine_batch_with_reason",
    "quarantine_lot",
    "receive_lot",
    "recipe_batches",
    "recipe_components",
    "recipe_proportion_total",
    "record_lot_remaining",
    "record_quality_test",
    "release_lot",
    "remove_component",
    "retire_lot",
    "retire_recipe",
    "return_allocation",
    "rework_batch",
    "treatment_figures",
    "treatment_meets",
    "treatment_shortfall",
    "usable_lots",
]
