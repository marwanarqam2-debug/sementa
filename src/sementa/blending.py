"""Seed lot blending: recipes, component lots, runs, release.

Certification attests that a lot is what its label claims;
blending is where a lot becomes something its components were
not. A recipe states the formulation before any seed moves:
which component lots, in what proportions, to what marker and
quality targets. The proportions must sum to 100 over at least
two usable lots before the recipe may go active, and an active
recipe is frozen -- a changed formulation is a new recipe, so a
run can always be read against the proportions it was planned
from. A run executes one recipe for a planned batch weight:
draws are seeded from the components, each draw records the
weight actually taken from its lot, and completion judges the
actual proportions against the recipe tolerance. Homogeneity
samples taken across the run then judge whether the blend is
one lot or several lots sharing a bag: each sample's marker
figure is judged against the recipe target, and the set's
coefficient of variation against the recipe ceiling. Release is
a decision -- release, quarantine, reject -- checked by a
second person who is neither the decider nor the operator.

- Proportions sum to 100, or the recipe does not activate: a
  formulation that sums to 97 is a missing component with good
  handwriting.
- Component lots must be usable -- live status, seed counted,
  accession not deaccessioned -- at activation, at run creation,
  and again at run start, because lots are drawn down between
  the recipe and the run.
- Draws are recorded weights, not intentions: a run completes
  only when every component has a recorded draw in the current
  blending round, inside tolerance of its target proportion.
- Homogeneity is a variance gate, not a mean: samples can
  average exactly on target while alternating rich and lean,
  and the coefficient of variation is what refuses that blend.
- Release is a second person, never the operator: the hands
  that blended the lot do not sign it out.
- Money is integer cents: recipe run and sample fees, component
  unit costs per kilogram, draw and run cost snapshots. No
  float money anywhere.
- Draws record kilograms against lots counted in seeds; this
  module never edits seed_lots inventory. The quantity
  adjustment stays with the lots module and its own audit.
"""

import datetime
import math

from sementa import declarations, validation
from sementa.errors import RuleRefusedError, ValidationError
from sementa.lots import SeedLot, get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store
from sementa.store import make_transition as _make_transition
from sementa.store import transactional as _transactional
from sementa.store_factories import make_child_lister, make_code_getter, make_getter
from sementa.store_factories import make_lister as _make_lister  # listers


class BlendRecipe(TimestampedRecord):
    """One formulation: components, proportions, targets, fees."""

    code: str
    name: str
    crop_name: str
    blend_kind: str
    purpose: str
    target_batch_kg: float
    tolerance_percent: float
    target_marker_percent: float
    max_marker_deviation_percent: float
    max_cv_percent: float
    min_samples: int
    min_germination_percent: float
    min_purity_percent: float
    max_moisture_percent: float
    run_fee_cents: int
    sample_fee_cents: int
    status: str
    status_reason: str
    notes: str

    @property
    def accepting(self) -> bool:
        """Active: new runs may be planned against this recipe."""
        return self.status == "active"

    DERIVED = ("accepting",)


class BlendComponent(TimestampedRecord):
    """One component lot's share of one recipe, in percent."""

    code: str
    recipe_id: int
    seed_lot_id: int
    component_role: str
    proportion_percent: float
    unit_cost_cents_per_kg: int
    sequence: int
    status: str
    status_reason: str
    notes: str

    @property
    def included(self) -> bool:
        return self.status == "included"

    DERIVED = ("included",)


class BlendRun(TimestampedRecord):
    """One execution of one recipe for one planned batch."""

    code: str
    recipe_id: int
    output_lot_code: str
    operator: str
    equipment: str
    planned_batch_kg: float
    additive_kg: float
    output_kg: float
    blend_round: int
    planned_date: datetime.date
    due_date: datetime.date
    started_date: datetime.date | None
    completed_date: datetime.date | None
    cost_cents: int
    status: str
    status_reason: str
    notes: str

    @property
    def open(self) -> bool:
        """Planned to quarantined: still owed an ending."""
        return self.status in declarations.BLEND_RUN_OPEN_STATUSES

    DERIVED = ("open",)


class BlendDraw(TimestampedRecord):
    """One component lot's draw into one run, planned then real."""

    code: str
    run_id: int
    component_id: int
    seed_lot_id: int
    blend_round: int
    target_proportion_percent: float
    planned_kg: float
    drawn_kg: float
    unit_cost_cents_per_kg: int
    cost_cents: int
    drawn_by: str
    drawn_date: datetime.date | None
    status: str
    status_reason: str
    notes: str

    @property
    def recorded(self) -> bool:
        return self.status == "recorded"

    DERIVED = ("recorded",)


class HomogeneitySample(TimestampedRecord):
    """One sample across a run, judged against its snapshot."""

    code: str
    run_id: int
    blend_round: int
    sample_point: str
    sampler: str
    sample_date: datetime.date
    sample_kg: float
    marker_percent: float
    germination_percent: float
    purity_percent: float
    moisture_percent: float
    target_marker_percent: float
    max_marker_deviation_percent: float
    verdict: str
    failure_reasons: str
    notes: str
    status: str
    status_reason: str
    verified_date: datetime.date | None
    verified_by: str

    @property
    def deviation_percent(self) -> float:
        """Marker distance from the recipe target, points."""
        return round(abs(self.marker_percent - self.target_marker_percent), 2)

    @property
    def passed(self) -> bool:
        return self.verdict == "pass"

    DERIVED = ("deviation_percent", "passed")


class BlendRelease(TimestampedRecord):
    """Release, quarantine, or reject -- checked by a second person."""

    code: str
    run_id: int
    decision: str
    decided_by: str
    checked_by: str
    decision_date: datetime.date
    expiry_date: datetime.date | None
    rationale: str
    status: str
    status_reason: str
    notes: str

    @property
    def standing(self) -> bool:
        return self.status == "issued"

    DERIVED = ("standing",)


get_recipe = make_getter("blend_recipes", "blend recipe", BlendRecipe)
get_recipe_by_code = make_code_getter("blend_recipes", "blend recipe", BlendRecipe)
list_recipes = _make_lister(
    "blend_recipes",
    BlendRecipe,
    "code, id",
    "status@BLEND_RECIPE_STATUSES blend_kind@BLEND_KINDS" " purpose@BLEND_PURPOSES crop_name",
)
get_component = make_getter("blend_components", "blend component", BlendComponent)
list_components = _make_lister(
    "blend_components",
    BlendComponent,
    "recipe_id, sequence, id",
    "status@BLEND_COMPONENT_STATUSES recipe_id seed_lot_id" " component_role@BLEND_COMPONENT_ROLES",
)
get_run = make_getter("blend_runs", "blending run", BlendRun)
get_run_by_code = make_code_getter("blend_runs", "blending run", BlendRun)
list_runs = _make_lister(
    "blend_runs",
    BlendRun,
    "planned_date, code, id",
    "status@BLEND_RUN_STATUSES recipe_id operator",
)
get_draw = make_getter("blend_draws", "blend draw", BlendDraw)
list_draws = _make_lister(
    "blend_draws",
    BlendDraw,
    "run_id, blend_round, id",
    "status@BLEND_DRAW_STATUSES run_id component_id seed_lot_id",
)
get_sample = make_getter("blend_samples", "homogeneity sample", HomogeneitySample)
get_sample_by_code = make_code_getter("blend_samples", "homogeneity sample", HomogeneitySample)
list_samples = _make_lister(
    "blend_samples",
    HomogeneitySample,
    "sample_date, code, id",
    "status@BLEND_SAMPLE_STATUSES verdict@BLEND_VERDICTS run_id"
    " sample_point@BLEND_SAMPLE_POINTS sampler",
)
get_release = make_getter("blend_releases", "blend release", BlendRelease)
get_release_by_code = make_code_getter("blend_releases", "blend release", BlendRelease)
list_releases = _make_lister(
    "blend_releases",
    BlendRelease,
    "decision_date, code, id",
    "status@BLEND_RELEASE_STATUSES decision@BLEND_RELEASE_DECISIONS" " run_id decided_by",
)
recipe_components = make_child_lister(
    "blend_components",
    BlendComponent,
    "blend_recipes",
    "blend recipe",
    "recipe_id",
    "sequence, id",
)
recipe_runs = make_child_lister(
    "blend_runs", BlendRun, "blend_recipes", "blend recipe", "recipe_id", "planned_date, id"
)
run_draws = make_child_lister(
    "blend_draws", BlendDraw, "blend_runs", "blending run", "run_id", "blend_round, id"
)
run_samples = make_child_lister(
    "blend_samples",
    HomogeneitySample,
    "blend_runs",
    "blending run",
    "run_id",
    "blend_round, sample_date, id",
)
run_releases = make_child_lister(
    "blend_releases",
    BlendRelease,
    "blend_runs",
    "blending run",
    "run_id",
    "decision_date, id",
)

_move_recipe = _make_transition(
    "blend_recipes",
    declarations.BLEND_RECIPE_TRANSITIONS,
    "blend recipe",
    "blend_recipe",
    get_recipe,
)
_move_component = _make_transition(
    "blend_components",
    declarations.BLEND_COMPONENT_TRANSITIONS,
    "blend component",
    "blend_component",
    get_component,
)
_move_run = _make_transition(
    "blend_runs", declarations.BLEND_RUN_TRANSITIONS, "blending run", "blend_run", get_run
)
_move_draw = _make_transition(
    "blend_draws", declarations.BLEND_DRAW_TRANSITIONS, "blend draw", "blend_draw", get_draw
)
_move_sample = _make_transition(
    "blend_samples",
    declarations.BLEND_SAMPLE_TRANSITIONS,
    "homogeneity sample",
    "blend_sample",
    get_sample,
)
_move_release = _make_transition(
    "blend_releases",
    declarations.BLEND_RELEASE_TRANSITIONS,
    "blend release",
    "blend_release",
    get_release,
)


def included_components(store: Store, recipe_id: int) -> list[BlendComponent]:
    """The formulation as it stands: included components only."""
    return [row for row in recipe_components(store, recipe_id) if row.included]


def proportion_sum(store: Store, recipe_id: int) -> float:
    """Included proportions summed: the activation arithmetic."""
    return round(sum(row.proportion_percent for row in included_components(store, recipe_id)), 2)


def lot_usable_blockers(store: Store, lot: SeedLot) -> list[str]:
    """Why one component lot cannot be blended from, named.

    Usable means the lots module still calls the lot live, seed
    is still counted in it, and its accession has not been
    deaccessioned under it. Shared by activation, run creation,
    run start, and previews so the four can never disagree.
    """
    blockers: list[str] = []
    if lot.status not in declarations.BLEND_USABLE_LOT_STATUSES:
        blockers.append(f"lot {lot.code} is {lot.status}; only a live lot can be drawn")
    if lot.quantity_seeds <= 0:
        blockers.append(f"lot {lot.code} holds no seed; a proportion of nothing blends nothing")
    accession = store.fetch_one(
        "SELECT number, status FROM accessions WHERE id = ?", (lot.accession_id,)
    )
    if accession is not None and str(accession["status"]) == "deaccessioned":
        blockers.append(f"lot {lot.code} belongs to deaccessioned accession {accession['number']}")
    return blockers


def recipe_blockers(store: Store, recipe_id: int) -> list[str]:
    """Why this recipe cannot activate yet, every gate named.

    Shared by activation and its preview, so a preview that says
    ready and an activation that refuses is a bug in one of
    them, never an opinion.
    """
    recipe = get_recipe(store, recipe_id)
    components = included_components(store, recipe_id)
    blockers: list[str] = []
    if recipe.status != "draft":
        blockers.append(f"recipe {recipe.code} is {recipe.status}; only a draft recipe activates")
    if len(components) < declarations.BLEND_MIN_COMPONENTS:
        blockers.append(
            f"recipe {recipe.code} has {len(components)} included component(s);"
            f" a blend names at least {declarations.BLEND_MIN_COMPONENTS}"
        )
    total = proportion_sum(store, recipe_id)
    if abs(total - 100.0) > declarations.BLEND_SUM_TOLERANCE_PERCENT:
        blockers.append(
            f"component proportions sum to {total:g}%, not 100%;"
            " the formulation is missing or double-counting a share"
        )
    for component in components:
        blockers.extend(lot_usable_blockers(store, get_lot(store, component.seed_lot_id)))
    return blockers


def current_draws(store: Store, run: BlendRun) -> list[BlendDraw]:
    """Live draws of the current round; superseded draws are history."""
    return [
        row
        for row in run_draws(store, run.id)
        if row.blend_round == run.blend_round and row.status != "superseded"
    ]


def recorded_draws(store: Store, run: BlendRun) -> list[BlendDraw]:
    """Recorded draws of the current round: seed actually moved."""
    return [row for row in current_draws(store, run) if row.recorded]


def draw_totals(store: Store, run: BlendRun) -> dict[str, float]:
    """Planned and drawn kilograms, current round, stated plainly."""
    draws = current_draws(store, run)
    return {
        "planned_kg": round(sum(row.planned_kg for row in draws), 2),
        "drawn_kg": round(sum(row.drawn_kg for row in recorded_draws(store, run)), 2),
        "components": float(len(draws)),
        "recorded": float(len(recorded_draws(store, run))),
    }


def actual_proportions(store: Store, run: BlendRun) -> list[dict[str, object]]:
    """Each component's actual share of the drawn weight, judged.

    The denominator is the total recorded draw, not the planned
    batch: proportions describe what went into the mixer, and a
    short batch blended true is a different finding from a full
    batch blended wrong.
    """
    recipe = get_recipe(store, run.recipe_id)
    drawn = recorded_draws(store, run)
    total = sum(row.drawn_kg for row in drawn)
    rows: list[dict[str, object]] = []
    for draw in drawn:
        actual = round(draw.drawn_kg * 100.0 / total, 2) if total > 0 else 0.0
        deviation = round(abs(actual - draw.target_proportion_percent), 2)
        rows.append(
            {
                "draw_id": draw.id,
                "component_id": draw.component_id,
                "seed_lot_id": draw.seed_lot_id,
                "seed_lot_code": get_lot(store, draw.seed_lot_id).code,
                "target_proportion_percent": draw.target_proportion_percent,
                "planned_kg": draw.planned_kg,
                "drawn_kg": draw.drawn_kg,
                "actual_proportion_percent": actual,
                "deviation_percent": deviation,
                "within_tolerance": deviation <= recipe.tolerance_percent,
            }
        )
    return rows


def completion_blockers(store: Store, run_id: int) -> list[str]:
    """Why this run cannot complete yet, every gate named."""
    run = get_run(store, run_id)
    recipe = get_recipe(store, run.recipe_id)
    blockers: list[str] = []
    if run.status != "in_progress":
        blockers.append(f"run {run.code} is {run.status}; only an in-progress run completes")
        return blockers
    draws = current_draws(store, run)
    recorded = {row.component_id for row in draws if row.recorded}
    for draw in draws:
        if draw.component_id not in recorded:
            lot = get_lot(store, draw.seed_lot_id)
            blockers.append(
                f"no recorded draw for component lot {lot.code}"
                f" ({draw.target_proportion_percent:g}% of the formulation);"
                " a planned draw is a promise, not seed moved"
            )
    if blockers:
        return blockers
    for row in actual_proportions(store, run):
        if not row["within_tolerance"]:
            blockers.append(
                f"component lot {row['seed_lot_code']} drew"
                f" {row['actual_proportion_percent']:g}% against a"
                f" {row['target_proportion_percent']:g}% target, outside the"
                f" {recipe.tolerance_percent:g}-point tolerance"
            )
    return blockers


def sample_failures(
    *,
    marker_percent: float,
    target_marker_percent: float,
    max_marker_deviation_percent: float,
) -> list[str]:
    """Every sample standard the stated figure misses, named.

    Endpoints pass: a marker exactly at the deviation ceiling
    meets the standard, as every recipe publishes it. Shared by
    recording and previews so the two can never disagree. The
    variance gate across the set lives in homogeneity_stats.
    """
    deviation = round(abs(marker_percent - target_marker_percent), 2)
    if deviation > max_marker_deviation_percent:
        return [
            f"marker {marker_percent:g}% deviates {deviation:g} points from"
            f" target {target_marker_percent:g}%, above maximum"
            f" {max_marker_deviation_percent:g}"
        ]
    return []


def verified_samples(store: Store, run: BlendRun) -> list[HomogeneitySample]:
    """Verified samples of the current round: the gate's evidence."""
    return [
        row
        for row in run_samples(store, run.id)
        if row.blend_round == run.blend_round and row.status == "verified"
    ]


def homogeneity_stats(store: Store, run_id: int) -> dict[str, object]:
    """Mean, spread, and coefficient of variation of the marker.

    The coefficient of variation -- sample standard deviation
    over mean, in percent -- is the homogeneity gate: it is
    scale-free, so a 50 percent marker and a 5 percent marker
    are judged by the same relative uniformity. With fewer than
    two verified samples there is no spread to judge and the
    statistics say so instead of inventing a zero.
    """
    run = get_run(store, run_id)
    recipe = get_recipe(store, run.recipe_id)
    samples = verified_samples(store, run)
    markers = [row.marker_percent for row in samples]
    count = len(markers)
    mean = round(sum(markers) / count, 2) if count else None
    if count >= 2 and mean:
        variance = sum((value - mean) ** 2 for value in markers) / (count - 1)
        deviation = round(math.sqrt(variance), 2)
        cv = round(deviation * 100.0 / mean, 2)
    else:
        deviation = None
        cv = None
    return {
        "run_code": run.code,
        "blend_round": run.blend_round,
        "verified_samples": count,
        "min_samples": recipe.min_samples,
        "sample_points": sorted({row.sample_point for row in samples}),
        "mean_marker_percent": mean,
        "target_marker_percent": recipe.target_marker_percent,
        "mean_deviation_percent": (
            round(abs(mean - recipe.target_marker_percent), 2) if mean is not None else None
        ),
        "std_dev_percent": deviation,
        "cv_percent": cv,
        "max_cv_percent": recipe.max_cv_percent,
        "failed_samples": sum(1 for row in samples if not row.passed),
        "mean_germination_percent": (
            round(sum(row.germination_percent for row in samples) / count, 2) if count else None
        ),
        "mean_purity_percent": (
            round(sum(row.purity_percent for row in samples) / count, 2) if count else None
        ),
        "mean_moisture_percent": (
            round(sum(row.moisture_percent for row in samples) / count, 2) if count else None
        ),
    }


def release_blockers(store: Store, run_id: int, *, decision: str = "release") -> list[str]:
    """Why this release decision cannot be taken yet, gates named.

    Shared by the release operation and its preview. Release
    carries the full gate -- draws recorded in tolerance,
    enough verified samples, every sample passing, mean marker
    on target, coefficient of variation under the ceiling, and
    mean germination, purity, and moisture inside the recipe
    floors. Quarantine and reject need a blended run and a
    rationale; refusing a blend must never be harder than
    releasing one, or bad blends get released for convenience.
    """
    run = get_run(store, run_id)
    recipe = get_recipe(store, run.recipe_id)
    chosen = validation.require_choice("decision", decision, declarations.BLEND_RELEASE_DECISIONS)
    blockers: list[str] = []
    if run.status != "blended":
        blockers.append(
            f"run {run.code} is {run.status}; only a blended run takes a release decision"
        )
        return blockers
    if chosen != "release":
        return blockers
    draws = current_draws(store, run)
    if any(not row.recorded for row in draws):
        blockers.append("component draws are not all recorded in the current round")
    for row in actual_proportions(store, run):
        if not row["within_tolerance"]:
            blockers.append(
                f"component lot {row['seed_lot_code']} proportion"
                f" {row['actual_proportion_percent']:g}% is outside tolerance"
            )
    stats = homogeneity_stats(store, run_id)
    count = int(str(stats["verified_samples"]))
    if count < recipe.min_samples:
        blockers.append(
            f"{count} verified homogeneity sample(s) in round {run.blend_round};"
            f" the recipe requires {recipe.min_samples} before release"
        )
    failed = int(str(stats["failed_samples"]))
    if failed:
        blockers.append(
            f"{failed} verified sample(s) failed the marker standard;"
            " a failed sample is not averaged away"
        )
    cv = stats["cv_percent"]
    if count >= 2 and cv is not None and float(str(cv)) > recipe.max_cv_percent:
        blockers.append(
            f"marker coefficient of variation {cv:g}% exceeds the"
            f" {recipe.max_cv_percent:g}% ceiling; the blend is not homogeneous"
        )
    mean_deviation = stats["mean_deviation_percent"]
    if (
        mean_deviation is not None
        and float(str(mean_deviation)) > recipe.max_marker_deviation_percent
    ):
        blockers.append(
            f"mean marker deviates {mean_deviation:g} points from target"
            f" {recipe.target_marker_percent:g}%, above maximum"
            f" {recipe.max_marker_deviation_percent:g}"
        )
    germination = stats["mean_germination_percent"]
    if germination is not None and float(str(germination)) < recipe.min_germination_percent:
        blockers.append(
            f"mean germination {germination:g}% below recipe floor"
            f" {recipe.min_germination_percent:g}%"
        )
    purity = stats["mean_purity_percent"]
    if purity is not None and float(str(purity)) < recipe.min_purity_percent:
        blockers.append(
            f"mean purity {purity:g}% below recipe floor {recipe.min_purity_percent:g}%"
        )
    moisture = stats["mean_moisture_percent"]
    if moisture is not None and float(str(moisture)) > recipe.max_moisture_percent:
        blockers.append(
            f"mean moisture {moisture:g}% above recipe ceiling" f" {recipe.max_moisture_percent:g}%"
        )
    return blockers


def standing_release(store: Store, run_id: int) -> BlendRelease | None:
    """The release decision currently in force, if any."""
    standing = [row for row in run_releases(store, run_id) if row.standing]
    return standing[-1] if standing else None


@_transactional
def create_recipe(
    store: Store,
    *,
    code: str,
    crop_name: str,
    name: str,
    blend_kind: str = "variety_mixture",
    purpose: str = "commercial_sowing",
    target_batch_kg: float = 0.0,
    tolerance_percent: float = declarations.BLEND_DEFAULT_TOLERANCE_PERCENT,
    target_marker_percent: float = 0.0,
    max_marker_deviation_percent: float = 5.0,
    max_cv_percent: float = declarations.BLEND_DEFAULT_MAX_CV_PERCENT,
    min_samples: int = declarations.BLEND_DEFAULT_MIN_SAMPLES,
    min_germination_percent: float = 0.0,
    min_purity_percent: float = 0.0,
    max_moisture_percent: float = 100.0,
    run_fee_cents: int = 0,
    sample_fee_cents: int = 0,
    notes: str = "",
) -> BlendRecipe:
    """Draft one recipe: formulation targets stated, no seed moved.

    Components arrive separately while the recipe is draft, so a
    formulation can be argued with before it sums to 100. The
    marker target is the tracer figure homogeneity samples will
    be judged against -- usually the primary component's share
    as measured by a distinguishable trait, dye, or assay.
    """
    values = validation.field_values(
        "name:text120 crop_name:text120 blend_kind@BLEND_KINDS"
        " purpose@BLEND_PURPOSES target_batch_kg:num0..100000000"
        " tolerance_percent:num0..100 target_marker_percent:num0..100"
        " max_marker_deviation_percent:num0..100 max_cv_percent:num0..100"
        " min_samples:int1..1000 min_germination_percent:num0..100"
        " min_purity_percent:num0..100 max_moisture_percent:num0..100"
        " run_fee_cents:int0..100000000 sample_fee_cents:int0..100000000"
        " notes:opt",
        locals(),
    )
    recipe_id = store.create_coded_record(
        "blend_recipes",
        code,
        {**values, "status": "draft", "status_reason": ""},
        "blend recipe",
        "blending.recipe_created",
        "blend_recipe",
    )
    return get_recipe(store, recipe_id)


def _require_draft_recipe(store: Store, recipe_id: int, work: str) -> BlendRecipe:
    """A recipe whose formulation may still change, or refusal."""
    recipe = get_recipe(store, recipe_id)
    if recipe.status != "draft":
        raise RuleRefusedError(
            f"recipe {recipe.code} is {recipe.status}; {work} belongs on a draft recipe,"
            " because an active formulation is frozen"
        )
    return recipe


@_transactional
def add_component(
    store: Store,
    *,
    recipe_id: int,
    code: str = "",
    seed_lot_id: int,
    proportion_percent: float,
    component_role: str = "primary",
    unit_cost_cents_per_kg: int = 0,
    sequence: int = 0,
    notes: str = "",
) -> BlendComponent:
    """Add one component lot to a draft recipe at its proportion.

    The lot must be usable now, and the same lot cannot enter
    one formulation twice -- two shares of one lot are one share
    with extra paperwork. A previously removed component is
    re-included at the fresh proportion, reason cleared, so
    drafting history stays in the audit rather than a second row.
    Proportions may sum past or short of 100 while drafting;
    activation is where the sum is judged.
    """
    recipe = _require_draft_recipe(store, recipe_id, "component changes")
    lot = get_lot(store, seed_lot_id)
    blockers = lot_usable_blockers(store, lot)
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    values = validation.field_values(
        "component_role@BLEND_COMPONENT_ROLES"
        " proportion_percent:num0.01..100"
        " unit_cost_cents_per_kg:int0..100000000 sequence:int0..10000"
        " notes:opt",
        locals(),
    )
    existing = [
        row for row in recipe_components(store, recipe_id) if row.seed_lot_id == seed_lot_id
    ]
    if existing and existing[0].included:
        raise RuleRefusedError(
            f"lot {lot.code} is already a component of recipe {recipe.code};"
            " revise its proportion instead of adding it twice"
        )
    if existing:
        component = existing[0]
        for field in (
            "component_role",
            "proportion_percent",
            "unit_cost_cents_per_kg",
            "sequence",
            "notes",
        ):
            store.update_field("blend_components", field, values[field], component.id)
        return _move_component(
            store,
            component,
            "included",
            action="blending.component_reincluded",
            detail=f"lot={lot.code} proportion={proportion_percent:g}%",
            extra={"status_reason": ""},
        )
    component_code = (
        validation.require_code("code", code) if code else f"CMP-{recipe_id}-{seed_lot_id}"
    )
    component_id = store.create_coded_record(
        "blend_components",
        component_code,
        {
            **values,
            "recipe_id": recipe_id,
            "seed_lot_id": seed_lot_id,
            "status": "included",
            "status_reason": "",
        },
        "blend component",
        "blending.component_added",
        "blend_component",
    )
    return get_component(store, component_id)


@_transactional
def update_component(
    store: Store,
    component_id: int,
    *,
    proportion_percent: float | None = None,
    component_role: str | None = None,
    unit_cost_cents_per_kg: int | None = None,
    sequence: int | None = None,
    notes: str = "",
) -> BlendComponent:
    """Revise one component while its recipe is still draft."""
    component = get_component(store, component_id)
    _require_draft_recipe(store, component.recipe_id, "component changes")
    if not component.included:
        raise RuleRefusedError(
            f"component {component_id} is removed; re-include it before revising it"
        )
    changed: dict[str, object] = {}
    if proportion_percent is not None:
        changed["proportion_percent"] = validation.require_number(
            "proportion_percent", proportion_percent, minimum=0.01, maximum=100.0
        )
    if component_role is not None:
        changed["component_role"] = validation.require_choice(
            "component_role", component_role, declarations.BLEND_COMPONENT_ROLES
        )
    if unit_cost_cents_per_kg is not None:
        changed["unit_cost_cents_per_kg"] = validation.require_int(
            "unit_cost_cents_per_kg", unit_cost_cents_per_kg, minimum=0, maximum=100000000
        )
    if sequence is not None:
        changed["sequence"] = validation.require_int("sequence", sequence, minimum=0, maximum=10000)
    if not changed and not notes:
        raise ValidationError("update_component needs a figure or a note to change")
    for field, value in changed.items():
        store.audited_update(
            "blend_components",
            field,
            value,
            component_id,
            "blending.component_updated",
            "blend_component",
            f"{field}={value}",
        )
    if notes:
        store.audited_update(
            "blend_components",
            "notes",
            validation.append_note(component.notes, validation.optional_text("notes", notes)),
            component_id,
            "blending.component_updated",
            "blend_component",
            "notes",
        )
    return get_component(store, component_id)


@_transactional
def remove_component(store: Store, component_id: int, *, reason: str) -> BlendComponent:
    """Remove one component from a draft recipe, reason kept."""
    component = get_component(store, component_id)
    _require_draft_recipe(store, component.recipe_id, "component changes")
    recorded = validation.require_reason(reason)
    return _move_component(
        store,
        component,
        "removed",
        action="blending.component_removed",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(component.notes, f"removed: {recorded}"),
        },
    )


def _raise_blockers(blockers: list[str]) -> None:
    """Refuse with every named blocker, joined for the caller."""
    if blockers:
        raise RuleRefusedError("; ".join(blockers))


@_transactional
def activate_recipe(store: Store, recipe_id: int) -> BlendRecipe:
    """Publish a draft recipe once the formulation gates pass.

    At least two included components, proportions summing to
    100, and every component lot usable -- recipe_blockers
    exactly, so the preview and the activation cannot disagree.
    """
    recipe = get_recipe(store, recipe_id)
    _raise_blockers(recipe_blockers(store, recipe_id))
    return _move_recipe(
        store,
        recipe,
        "active",
        action="blending.recipe_activated",
        detail=f"components={len(included_components(store, recipe_id))} sum=100%",
        extra={"status_reason": ""},
    )


@_transactional
def suspend_recipe(store: Store, recipe_id: int, *, reason: str) -> BlendRecipe:
    """Stop new runs while a component lot is questioned."""
    recipe = get_recipe(store, recipe_id)
    recorded = validation.require_reason(reason)
    return _move_recipe(
        store,
        recipe,
        "suspended",
        action="blending.recipe_suspended",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(recipe.notes, f"suspended: {recorded}"),
        },
    )


@_transactional
def reinstate_recipe(store: Store, recipe_id: int) -> BlendRecipe:
    """Return a suspended recipe to accepting runs, lots rechecked."""
    recipe = get_recipe(store, recipe_id)
    blockers = [
        blocker
        for component in included_components(store, recipe_id)
        for blocker in lot_usable_blockers(store, get_lot(store, component.seed_lot_id))
    ]
    _raise_blockers(blockers)
    return _move_recipe(
        store,
        recipe,
        "active",
        action="blending.recipe_reinstated",
        detail=f"blend_kind={recipe.blend_kind}",
        extra={"status_reason": ""},
    )


@_transactional
def retire_recipe(store: Store, recipe_id: int, *, reason: str) -> BlendRecipe:
    """Retire a recipe once no open run depends on it."""
    recipe = get_recipe(store, recipe_id)
    recorded = validation.require_reason(reason)
    open_runs = [row for row in recipe_runs(store, recipe_id) if row.open]
    if open_runs:
        raise RuleRefusedError(
            f"recipe {recipe.code} still holds {len(open_runs)} open run(s);"
            " finish or cancel them before retiring"
        )
    return _move_recipe(
        store,
        recipe,
        "retired",
        action="blending.recipe_retired",
        detail=recorded,
        extra={
            "notes": validation.append_note(recipe.notes, f"retired: {recorded}"),
            "status_reason": recorded,
        },
    )


def _seed_draws(store: Store, run: BlendRun) -> None:
    """Seed planned draws for the run's current round.

    Planned kilograms are the component proportion of the
    planned batch, stated at seeding so a short draw is visible
    against its promise. Round two seeds fresh draws after a
    quarantine, because the reblend draws seed again.
    """
    for component in included_components(store, run.recipe_id):
        planned = round(run.planned_batch_kg * component.proportion_percent / 100.0, 2)
        store.create_coded_record(
            "blend_draws",
            f"{run.code}-R{run.blend_round}-C{component.id}",
            {
                "run_id": run.id,
                "component_id": component.id,
                "seed_lot_id": component.seed_lot_id,
                "blend_round": run.blend_round,
                "target_proportion_percent": component.proportion_percent,
                "planned_kg": planned,
                "drawn_kg": 0.0,
                "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
                "cost_cents": 0,
                "drawn_by": "",
                "drawn_date": None,
                "status": "planned",
                "status_reason": "",
                "notes": "",
            },
            "blend draw",
            "blending.draw_planned",
            "blend_draw",
        )


@_transactional
def create_run(
    store: Store,
    *,
    code: str,
    recipe_id: int,
    operator: str,
    planned_batch_kg: float,
    output_lot_code: str = "",
    equipment: str = "",
    additive_kg: float = 0.0,
    planned_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> BlendRun:
    """Plan one run of an active recipe; draws seed from components.

    Component lots are rechecked usable here and again at start:
    a recipe activated last month does not guarantee this
    month's lots. The run fee snapshots from the recipe into
    cost_cents; draw costs accumulate on the draws themselves.
    """
    recipe = get_recipe(store, recipe_id)
    if not recipe.accepting:
        raise RuleRefusedError(
            f"recipe {recipe.code} is {recipe.status}; runs belong on an active recipe"
        )
    blockers: list[str] = []
    for component in included_components(store, recipe_id):
        blockers.extend(lot_usable_blockers(store, get_lot(store, component.seed_lot_id)))
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    planned = validation.optional_past_date(
        "planned_date", planned_date, validation.resolve_today(today)
    )
    values = validation.field_values(
        "operator:text80 equipment:opt120 output_lot_code:opt80"
        " planned_batch_kg:num0.01..100000000 additive_kg:num0..100000000"
        " notes:opt",
        locals(),
    )
    due = planned + datetime.timedelta(days=declarations.BLEND_RUN_DUE_DAYS)
    run_id = store.create_coded_record(
        "blend_runs",
        code,
        {
            **values,
            "recipe_id": recipe_id,
            "output_kg": 0.0,
            "blend_round": 1,
            "planned_date": planned.isoformat(),
            "due_date": due.isoformat(),
            "started_date": None,
            "completed_date": None,
            "cost_cents": recipe.run_fee_cents,
            "status": "planned",
            "status_reason": "",
        },
        "blending run",
        "blending.run_planned",
        "blend_run",
    )
    run = get_run(store, run_id)
    _seed_draws(store, run)
    return run


@_transactional
def start_run(
    store: Store,
    run_id: int,
    *,
    today: datetime.date | None = None,
    started_date: str | datetime.date | None = None,
) -> BlendRun:
    """Start a planned run; component lots rechecked one last time."""
    run = get_run(store, run_id)
    blockers: list[str] = []
    for component in included_components(store, run.recipe_id):
        blockers.extend(lot_usable_blockers(store, get_lot(store, component.seed_lot_id)))
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    started = validation.optional_past_date(
        "started_date", started_date, validation.resolve_today(today)
    )
    if started < run.planned_date:
        raise ValidationError(
            f"started_date {started} predates run {run.code} planned {run.planned_date}"
        )
    return _move_run(
        store,
        run,
        "in_progress",
        action="blending.run_started",
        detail=f"round={run.blend_round} operator={run.operator}",
        extra={"started_date": started.isoformat(), "status_reason": ""},
    )


@_transactional
def cancel_run(store: Store, run_id: int, *, reason: str) -> BlendRun:
    """Cancel a planned or in-progress run, reason kept."""
    run = get_run(store, run_id)
    recorded = validation.require_reason(reason)
    extra = {
        "notes": validation.append_note(run.notes, f"cancelled: {recorded}"),
        "status_reason": recorded,
    }
    return _move_run(
        store, run, "cancelled", action="blending.run_cancelled", detail=recorded, extra=extra
    )


@_transactional
def record_draw(
    store: Store,
    draw_id: int,
    *,
    drawn_kg: float,
    drawn_by: str,
    drawn_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> BlendDraw:
    """Record the weight actually drawn from one component lot.

    The draw must belong to the run's current round and the run
    must be in progress: seed drawn before the run starts or
    after it blends is a different event wearing this draw's
    name. Cost snapshots as drawn kilograms times the component
    unit cost, in integer cents.
    """
    draw = get_draw(store, draw_id)
    run = get_run(store, draw.run_id)
    if run.status != "in_progress":
        raise RuleRefusedError(
            f"run {run.code} is {run.status}; draws record on an in-progress run"
        )
    if draw.blend_round != run.blend_round:
        raise RuleRefusedError(
            f"draw {draw_id} belongs to round {draw.blend_round};"
            f" run {run.code} is blending round {run.blend_round}"
        )
    lot = get_lot(store, draw.seed_lot_id)
    blockers = lot_usable_blockers(store, lot)
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    checked = validation.require_number("drawn_kg", drawn_kg, minimum=0.01, maximum=100000000.0)
    recorder = validation.require_text("drawn_by", drawn_by, max_length=80)
    drawn = validation.optional_past_date("drawn_date", drawn_date, validation.resolve_today(today))
    if run.started_date is not None and drawn < run.started_date:
        raise ValidationError(
            f"drawn_date {drawn} predates run {run.code} started {run.started_date}"
        )
    return _move_draw(
        store,
        draw,
        "recorded",
        action="blending.draw_recorded",
        detail=f"lot={lot.code} drawn_kg={checked:g} planned_kg={draw.planned_kg:g}",
        extra={
            "drawn_kg": checked,
            "cost_cents": round(checked * draw.unit_cost_cents_per_kg),
            "drawn_by": recorder,
            "drawn_date": drawn.isoformat(),
            "status_reason": "",
            "notes": validation.append_note(draw.notes, validation.optional_text("notes", notes))
            if notes
            else draw.notes,
        },
    )


@_transactional
def supersede_draw(store: Store, draw_id: int, *, reason: str) -> BlendDraw:
    """Retire a draw in favour of a corrected one, reason kept.

    A replacement planned draw seeds immediately for the same
    component and round, so completion still owes that component
    a recorded weight; superseding cannot quietly shrink the
    formulation.
    """
    draw = get_draw(store, draw_id)
    run = get_run(store, draw.run_id)
    if run.status != "in_progress":
        raise RuleRefusedError(
            f"run {run.code} is {run.status}; draws change on an in-progress run"
        )
    recorded = validation.require_reason(reason)
    superseded = _move_draw(
        store,
        draw,
        "superseded",
        action="blending.draw_superseded",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(draw.notes, f"superseded: {recorded}"),
        },
    )
    store.create_coded_record(
        "blend_draws",
        f"{run.code}-R{draw.blend_round}-C{draw.component_id}-{draw.id}",
        {
            "run_id": draw.run_id,
            "component_id": draw.component_id,
            "seed_lot_id": draw.seed_lot_id,
            "blend_round": draw.blend_round,
            "target_proportion_percent": draw.target_proportion_percent,
            "planned_kg": draw.planned_kg,
            "drawn_kg": 0.0,
            "unit_cost_cents_per_kg": draw.unit_cost_cents_per_kg,
            "cost_cents": 0,
            "drawn_by": "",
            "drawn_date": None,
            "status": "planned",
            "status_reason": "",
            "notes": f"replaces superseded draw {draw.id}",
        },
        "blend draw",
        "blending.draw_planned",
        "blend_draw",
    )
    return superseded


@_transactional
def complete_run(
    store: Store,
    run_id: int,
    *,
    output_kg: float,
    completed_date: str | datetime.date | None = None,
    additive_kg: float | None = None,
    today: datetime.date | None = None,
) -> BlendRun:
    """Complete blending: every draw recorded, output weighed.

    Completion gates are completion_blockers exactly -- every
    component drawn in the current round, actual proportions
    inside tolerance. Output may not exceed drawn plus additive
    weight: a formulated coating gains its coating, but no blend
    gains seed from the mixer. The difference is process loss,
    stated in the audit detail rather than hidden.
    """
    run = get_run(store, run_id)
    blockers = completion_blockers(store, run_id)
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    checked_output = validation.require_number(
        "output_kg", output_kg, minimum=0.01, maximum=100000000.0
    )
    additive = run.additive_kg
    if additive_kg is not None:
        additive = validation.require_number(
            "additive_kg", additive_kg, minimum=0.0, maximum=100000000.0
        )
    drawn_total = draw_totals(store, run)["drawn_kg"]
    if checked_output > round(drawn_total + additive, 2):
        raise RuleRefusedError(
            f"output {checked_output:g} kg exceeds drawn {drawn_total:g} kg plus"
            f" additive {additive:g} kg; no blend gains seed from the mixer"
        )
    completed = validation.optional_past_date(
        "completed_date", completed_date, validation.resolve_today(today)
    )
    if run.started_date is not None and completed < run.started_date:
        raise ValidationError(
            f"completed_date {completed} predates run {run.code} started {run.started_date}"
        )
    loss = round(drawn_total + additive - checked_output, 2)
    return _move_run(
        store,
        run,
        "blended",
        action="blending.run_completed",
        detail=(
            f"round={run.blend_round} drawn_kg={drawn_total:g}"
            f" output_kg={checked_output:g} loss_kg={loss:g}"
        ),
        extra={
            "output_kg": checked_output,
            "additive_kg": additive,
            "completed_date": completed.isoformat(),
            "status_reason": "",
        },
    )


@_transactional
def quarantine_run(store: Store, run_id: int, *, reason: str) -> BlendRun:
    """Stop an in-progress or blended run, reason kept on row.

    The direct quarantine is the operator's stop button; the
    release-decision quarantine is the checked decision. Both
    land in the same status with the reason on the row.
    """
    run = get_run(store, run_id)
    recorded = validation.require_reason(reason)
    extra = {
        "status_reason": recorded,
        "notes": validation.append_note(run.notes, f"quarantined: {recorded}"),
    }
    return _move_run(
        store, run, "quarantined", action="blending.run_quarantined", detail=recorded, extra=extra
    )


@_transactional
def resume_run(
    store: Store,
    run_id: int,
    *,
    reason: str,
    started_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> BlendRun:
    """Return a quarantined or blended run to a further round.

    The round increments and fresh planned draws seed, so the
    reblend must record new draws and earn new verified samples;
    last round's evidence stays readable and stops counting.
    Output and completion clear until the new round completes.
    """
    run = get_run(store, run_id)
    recorded = validation.require_reason(reason)
    started = validation.optional_past_date(
        "started_date", started_date, validation.resolve_today(today)
    )
    standing = standing_release(store, run_id)
    if standing is not None:
        _move_release(
            store,
            standing,
            "superseded",
            action="blending.release_superseded",
            detail=f"run resumed for round {run.blend_round + 1}: {recorded}",
            extra={"status_reason": f"run resumed: {recorded}"[:300]},
        )
    resumed = _move_run(
        store,
        run,
        "in_progress",
        action="blending.run_resumed",
        detail=f"round={run.blend_round + 1} {recorded}",
        extra={
            "blend_round": run.blend_round + 1,
            "started_date": started.isoformat(),
            "completed_date": None,
            "output_kg": 0.0,
            "status_reason": "",
            "notes": validation.append_note(run.notes, f"resumed: {recorded}"),
        },
    )
    _seed_draws(store, resumed)
    return resumed


@_transactional
def record_sample(
    store: Store,
    *,
    code: str,
    run_id: int,
    sampler: str,
    marker_percent: float,
    sample_point: str = "middle",
    sample_kg: float = 0.0,
    germination_percent: float = 0.0,
    purity_percent: float = 0.0,
    moisture_percent: float = 0.0,
    sample_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> HomogeneitySample:
    """Record one homogeneity sample against the recipe snapshot.

    Samples belong on a blended run -- sampling a run still
    blending measures the mixer, not the blend -- and stamp the
    current round. The verdict is computed from the snapshotted
    marker target, never asserted; the variance gate across the
    verified set is judged at release.
    """
    run = get_run(store, run_id)
    if run.status != "blended":
        raise RuleRefusedError(
            f"run {run.code} is {run.status}; homogeneity samples belong on a blended run"
        )
    recipe = get_recipe(store, run.recipe_id)
    sampled = validation.optional_past_date(
        "sample_date", sample_date, validation.resolve_today(today)
    )
    if run.completed_date is not None and sampled < run.completed_date:
        raise ValidationError(
            f"sample_date {sampled} predates run {run.code} completed {run.completed_date}"
        )
    values = validation.field_values(
        "sample_point@BLEND_SAMPLE_POINTS sampler:text80"
        " sample_kg:num0..100000 marker_percent:num0..100"
        " germination_percent:num0..100 purity_percent:num0..100"
        " moisture_percent:num0..100 notes:opt",
        locals(),
    )
    failures = sample_failures(
        marker_percent=marker_percent,
        target_marker_percent=recipe.target_marker_percent,
        max_marker_deviation_percent=recipe.max_marker_deviation_percent,
    )
    sample_id = store.create_coded_record(
        "blend_samples",
        code,
        {
            **values,
            "run_id": run_id,
            "blend_round": run.blend_round,
            "sample_date": sampled.isoformat(),
            "target_marker_percent": recipe.target_marker_percent,
            "max_marker_deviation_percent": recipe.max_marker_deviation_percent,
            "status": "recorded",
            "status_reason": "",
            "verdict": "fail" if failures else "pass",
            "failure_reasons": "; ".join(failures),
            "verified_date": None,
            "verified_by": "",
        },
        "homogeneity sample",
        "blending.sample_recorded",
        "blend_sample",
    )
    return get_sample(store, sample_id)


@_transactional
def verify_sample(
    store: Store,
    sample_id: int,
    *,
    verified_by: str,
    verified_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> HomogeneitySample:
    """Verify a sample by a second person, never its sampler."""
    sample = get_sample(store, sample_id)
    verifier = validation.require_text("verified_by", verified_by, max_length=80)
    if verifier == sample.sampler:
        raise RuleRefusedError(
            f"sample {sample.code} was recorded by {sample.sampler};"
            " verification is a second person"
        )
    verified = validation.optional_past_date(
        "verified_date", verified_date, validation.resolve_today(today)
    )
    if verified < sample.sample_date:
        raise ValidationError(
            f"verified_date {verified} predates sample {sample.code} on {sample.sample_date}"
        )
    return _move_sample(
        store,
        sample,
        "verified",
        action="blending.sample_verified",
        detail=f"verified_by={verifier} verdict={sample.verdict}",
        extra={
            "status_reason": "",
            "verified_date": verified.isoformat(),
            "verified_by": verifier,
        },
    )


@_transactional
def supersede_sample(store: Store, sample_id: int, *, reason: str) -> HomogeneitySample:
    """Retire a sample in favour of a resample, reason kept."""
    sample = get_sample(store, sample_id)
    recorded = validation.require_reason(reason)
    return _move_sample(
        store,
        sample,
        "superseded",
        action="blending.sample_superseded",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(sample.notes, f"superseded: {recorded}"),
        },
    )


@_transactional
def record_release(
    store: Store,
    *,
    code: str,
    run_id: int,
    decision: str,
    decided_by: str,
    checked_by: str,
    rationale: str,
    decision_date: str | datetime.date | None = None,
    expiry_date: str | datetime.date | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> BlendRelease:
    """Decide a blended run: release, quarantine, or reject.

    The checker is a second person, never the decider and never
    the run operator -- the hands that blended the lot do not
    sign it out, even through a colleague's decision. Release
    gates are release_blockers exactly: draws in tolerance,
    enough verified samples, none failed, mean marker on
    target, coefficient of variation under the ceiling, quality
    means inside the recipe floors. A release carries an expiry
    after which the lot wants fresh evidence.
    """
    run = get_run(store, run_id)
    decider = validation.require_text("decided_by", decided_by, max_length=80)
    checker = validation.require_text("checked_by", checked_by, max_length=80)
    if checker == decider:
        raise RuleRefusedError(
            f"release on {run.code} was decided by {decider}; checking is a second person"
        )
    if checker == run.operator:
        raise RuleRefusedError(
            f"run {run.code} was blended by {run.operator};"
            " the operator does not check its release"
        )
    recorded_rationale = validation.require_text("rationale", rationale, max_length=1000)
    standing = standing_release(store, run_id)
    if standing is not None:
        raise RuleRefusedError(
            f"release {standing.code} already stands on run {run.code};"
            " supersede it before deciding again"
        )
    blockers = release_blockers(store, run_id, decision=decision)
    if blockers:
        raise RuleRefusedError("; ".join(blockers))
    decided = validation.optional_past_date(
        "decision_date", decision_date, validation.resolve_today(today)
    )
    if run.completed_date is not None and decided < run.completed_date:
        raise ValidationError(
            f"decision_date {decided} predates run {run.code} completed {run.completed_date}"
        )
    expires = validation.optional_date("expiry_date", expiry_date)
    if decision == "release" and expires is None:
        expires = decided + datetime.timedelta(days=declarations.BLEND_RELEASE_VALIDITY_DAYS)
    if expires is not None and expires < decided:
        raise ValidationError(f"expiry_date {expires} predates decision_date {decided}")
    release_id = store.create_coded_record(
        "blend_releases",
        code,
        {
            "run_id": run_id,
            "decision": decision,
            "decided_by": decider,
            "checked_by": checker,
            "decision_date": decided.isoformat(),
            "expiry_date": expires.isoformat() if decision == "release" and expires else None,
            "rationale": recorded_rationale,
            "status": "issued",
            "status_reason": "",
            "notes": validation.optional_text("notes", notes),
        },
        "blend release",
        f"blending.release_{decision}",
        "blend_release",
    )
    target = {"release": "released", "quarantine": "quarantined", "reject": "rejected"}[decision]
    reason = "" if decision == "release" else recorded_rationale[:300]
    _move_run(
        store,
        run,
        target,
        action=f"blending.run_{target}",
        detail=f"decision={decision} checked_by={checker}",
        extra={"status_reason": reason},
    )
    return get_release(store, release_id)


@_transactional
def supersede_release(store: Store, release_id: int, *, reason: str) -> BlendRelease:
    """Supersede a standing release; the run returns to blended.

    The correction path for a decision taken on wrong evidence:
    the decision stays readable with its reason, and the run
    owes a fresh checked decision on the same evidence.
    """
    release = get_release(store, release_id)
    run = get_run(store, release.run_id)
    recorded = validation.require_reason(reason)
    superseded = _move_release(
        store,
        release,
        "superseded",
        action="blending.release_superseded",
        detail=recorded,
        extra={
            "status_reason": recorded,
            "notes": validation.append_note(release.notes, f"superseded: {recorded}"),
        },
    )
    if run.status in ("released", "quarantined", "rejected"):
        _move_run(
            store,
            run,
            "blended",
            action="blending.run_reopened",
            detail=f"release {release.code} superseded: {recorded}",
            extra={"status_reason": ""},
        )
    return superseded


def recipe_identity(recipe: BlendRecipe) -> dict[str, object]:
    """The formulation named the same way in every register."""
    return {
        "recipe_code": recipe.code,
        "blend_kind": recipe.blend_kind,
        "purpose": recipe.purpose,
        "crop_name": recipe.crop_name,
    }


def run_identity(run: BlendRun) -> dict[str, object]:
    """One run named the same way in every queue and trace."""
    return {
        "run_code": run.code,
        "output_lot_code": run.output_lot_code,
        "operator": run.operator,
        "blend_round": run.blend_round,
    }


def sample_identity(sample: HomogeneitySample, run_code: str) -> dict[str, object]:
    """One sample named with its run, point, and sampler."""
    return {
        "sample_code": sample.code,
        "run_code": run_code,
        "blend_round": sample.blend_round,
        "sample_point": sample.sample_point,
        "sampler": sample.sampler,
        "sample_date": sample.sample_date.isoformat(),
    }


def release_identity(release: BlendRelease) -> dict[str, object]:
    """One decision named with its decider and checker."""
    return {
        "release_code": release.code,
        "decision": release.decision,
        "decided_by": release.decided_by,
        "checked_by": release.checked_by,
        "decision_date": release.decision_date.isoformat(),
    }


def recipe_targets(recipe: BlendRecipe) -> dict[str, object]:
    """Formulation targets and fees, as registers state them."""
    return {
        "target_batch_kg": recipe.target_batch_kg,
        "tolerance_percent": recipe.tolerance_percent,
        "target_marker_percent": recipe.target_marker_percent,
        "max_marker_deviation_percent": recipe.max_marker_deviation_percent,
        "max_cv_percent": recipe.max_cv_percent,
        "min_samples": recipe.min_samples,
        "min_germination_percent": recipe.min_germination_percent,
        "min_purity_percent": recipe.min_purity_percent,
        "max_moisture_percent": recipe.max_moisture_percent,
        "run_fee_cents": recipe.run_fee_cents,
        "sample_fee_cents": recipe.sample_fee_cents,
    }


def component_figures(component: BlendComponent) -> dict[str, object]:
    """One component's share, cost, and sequence."""
    return {
        "component_role": component.component_role,
        "proportion_percent": component.proportion_percent,
        "unit_cost_cents_per_kg": component.unit_cost_cents_per_kg,
        "sequence": component.sequence,
    }


def draw_figures(draw: BlendDraw) -> dict[str, object]:
    """Planned beside recorded kilograms for one draw."""
    return {
        "blend_round": draw.blend_round,
        "target_proportion_percent": draw.target_proportion_percent,
        "planned_kg": draw.planned_kg,
        "drawn_kg": draw.drawn_kg,
    }


def sample_figures(sample: HomogeneitySample) -> dict[str, object]:
    """Measured figures beside the snapshotted marker bar."""
    return {
        "sample_kg": sample.sample_kg,
        "marker_percent": sample.marker_percent,
        "target_marker_percent": sample.target_marker_percent,
        "max_marker_deviation_percent": sample.max_marker_deviation_percent,
        "deviation_percent": sample.deviation_percent,
        "germination_percent": sample.germination_percent,
        "purity_percent": sample.purity_percent,
        "moisture_percent": sample.moisture_percent,
    }


def status_tail(status: str, status_reason: str) -> dict[str, object]:
    """Standing and its reason, closing every register row."""
    return {"status": status, "status_reason": status_reason}


def stats_figures(stats: dict[str, object], *keys: str) -> dict[str, object]:
    """Named homogeneity figures lifted from the stats dict."""
    return {key: stats[key] for key in keys}


def run_row(store: Store, run: BlendRun) -> dict[str, object]:
    """One run flat, draws, homogeneity, and release standing stated."""
    recipe = get_recipe(store, run.recipe_id)
    totals = draw_totals(store, run)
    stats = homogeneity_stats(store, run.id)
    release = standing_release(store, run.id)
    return {
        "run_id": run.id,
        **run_identity(run),
        **recipe_identity(recipe),
        "status": run.status,
        "planned_batch_kg": run.planned_batch_kg,
        "planned_draw_kg": totals["planned_kg"],
        "drawn_kg": totals["drawn_kg"],
        "components": int(totals["components"]),
        "draws_recorded": int(totals["recorded"]),
        "additive_kg": run.additive_kg,
        "output_kg": run.output_kg,
        "loss_kg": round(totals["drawn_kg"] + run.additive_kg - run.output_kg, 2)
        if run.output_kg
        else None,
        "planned_date": run.planned_date.isoformat(),
        "due_date": run.due_date.isoformat(),
        "completed_date": run.completed_date.isoformat() if run.completed_date else None,
        **stats_figures(
            stats,
            "failed_samples",
            "verified_samples",
            "min_samples",
            "mean_marker_percent",
            "cv_percent",
            "max_cv_percent",
        ),
        "release_code": release.code if release else None,
        "release_decision": release.decision if release else None,
        "release_expiry_date": (
            release.expiry_date.isoformat() if release and release.expiry_date else None
        ),
        "cost_cents": run.cost_cents,
    }


__all__ = [
    "BlendComponent",
    "BlendDraw",
    "BlendRecipe",
    "BlendRelease",
    "BlendRun",
    "HomogeneitySample",
    "activate_recipe",
    "actual_proportions",
    "add_component",
    "cancel_run",
    "complete_run",
    "completion_blockers",
    "component_figures",
    "create_recipe",
    "create_run",
    "current_draws",
    "draw_figures",
    "draw_totals",
    "get_component",
    "get_draw",
    "get_recipe",
    "get_recipe_by_code",
    "get_release",
    "get_release_by_code",
    "get_run",
    "get_run_by_code",
    "get_sample",
    "get_sample_by_code",
    "homogeneity_stats",
    "included_components",
    "list_components",
    "list_draws",
    "list_recipes",
    "list_releases",
    "list_runs",
    "list_samples",
    "lot_usable_blockers",
    "proportion_sum",
    "quarantine_run",
    "recipe_blockers",
    "recipe_components",
    "recipe_identity",
    "recipe_runs",
    "recipe_targets",
    "record_draw",
    "record_release",
    "record_sample",
    "recorded_draws",
    "reinstate_recipe",
    "release_blockers",
    "release_identity",
    "remove_component",
    "resume_run",
    "retire_recipe",
    "run_draws",
    "run_identity",
    "run_releases",
    "run_row",
    "run_samples",
    "sample_failures",
    "sample_figures",
    "sample_identity",
    "standing_release",
    "start_run",
    "stats_figures",
    "status_tail",
    "supersede_draw",
    "supersede_release",
    "supersede_sample",
    "suspend_recipe",
    "update_component",
    "verified_samples",
    "verify_sample",
]
