"""Field trials: how accessions actually perform outside the vault.

A trial plants one accession at one site in one season for a
stated purpose -- characterization, evaluation, or regeneration
support -- with a recorded design (replicates, plot size,
isolation). Observations accumulate over the season: emergence,
flowering, pollinator visits per hour, seed set, and final yield.
Pollinator observations matter because an outcrossing accession
that sets no seed in isolation is telling the curator something a
germination test cannot: the regeneration plan needs pollinators,
cages, or hand pollination, and the trial record is the evidence.
"""

import datetime

from sementa import declarations, validation
from sementa.accessions import get_accession, require_live_accession
from sementa.errors import RuleRefusedError, ValidationError
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional
from sementa.taxa import get_taxon


class FieldTrial(TimestampedRecord):
    code: str
    accession_id: int
    site_name: str
    country: str
    season_year: int
    purpose: str
    replicates: int
    plot_size_m2: float | None
    isolation: str
    status: str
    sowing_date: datetime.date | None
    harvest_date: datetime.date | None
    notes: str


class TrialObservation(TimestampedRecord):
    trial_id: int
    observation_date: datetime.date
    emergence_percent: float | None
    flowering_percent: float | None
    pollinator_visits_per_hour: float | None
    seed_set_percent: float | None
    yield_grams: float | None
    plant_count: int | None
    observer: str
    notes: str


get_trial = make_getter("field_trials", "field trial", FieldTrial)
list_trials = make_lister(
    "field_trials",
    FieldTrial,
    "season_year DESC, code",
    {
        "accession_id": None,
        "purpose": declarations.TRIAL_PURPOSES,
        "status": declarations.TRIAL_STATUSES,
        "season_year": None,
    },
)
list_observations = make_lister(
    "trial_observations", TrialObservation, "observation_date, id", {"trial_id": None}
)


def _require_not_before_sowing(trial: FieldTrial, when: datetime.date, what: str) -> None:
    if trial.sowing_date is not None and when < trial.sowing_date:
        raise RuleRefusedError(f"{what} predates sowing of {trial.code}")


@transactional
def plan_trial(
    store: Store,
    *,
    code: str,
    accession_id: int,
    site_name: str,
    country: str,
    season_year: int,
    purpose: str = "evaluation",
    replicates: int = 3,
    plot_size_m2: float | None = None,
    isolation: str = "distance",
    notes: str = "",
) -> FieldTrial:
    require_live_accession(store, accession_id, "and cannot be trialled")
    values = {
        **validation.field_values(
            "site_name:text160 country:country season_year:int1950..2100"
            " purpose@TRIAL_PURPOSES replicates:int1..100"
            " plot_size_m2:opt-num0..100000 isolation@ISOLATION_METHODS notes:opt",
            site_name=site_name,
            country=country,
            season_year=season_year,
            purpose=purpose,
            replicates=replicates,
            plot_size_m2=plot_size_m2,
            isolation=isolation,
            notes=notes,
        ),
        "accession_id": accession_id,
        "status": "planned",
        "sowing_date": None,
        "harvest_date": None,
    }
    store.create_coded_record("field_trials", code, values, "field trial", "trial.plan")
    return store.record_by_code("field_trials", "field trial", FieldTrial, code)


@transactional
def transition_trial(
    store: Store,
    trial_id: int,
    status: str,
    *,
    event_date: str | None = None,
    reason: str = "",
    today: datetime.date | None = None,
) -> FieldTrial:
    """Move a trial through its season; dates anchor sowing/harvest."""
    trial = get_trial(store, trial_id)
    target = validation.require_choice("status", status, declarations.TRIAL_STATUSES)
    validation.require_transition(
        "field trial", trial.code, trial.status, target, declarations.TRIAL_TRANSITIONS
    )
    when = (
        validation.parse_past_date("event_date", event_date, today)
        if event_date is not None
        else validation.resolve_today(today)
    )
    updates: dict[str, object] = {"status": target}
    if target == "sown":
        updates["sowing_date"] = when.isoformat()
    if target == "harvested":
        _require_not_before_sowing(trial, when, "harvest")
        updates["harvest_date"] = when.isoformat()
    detail = f"{trial.status} -> {target} on {when.isoformat()}"
    note = validation.optional_text("reason", reason, max_length=300)
    if target in ("failed", "cancelled") and not note:
        raise RuleRefusedError(f"marking a trial {target} needs a reason")
    for field, value in updates.items():
        store.update_field("field_trials", field, value, trial_id)
    store.audit(
        "trial.transition",
        "field_trial",
        trial_id,
        f"{detail}: {note}" if note else detail,
    )
    return get_trial(store, trial_id)


_METRICS = (
    "emergence_percent",
    "flowering_percent",
    "pollinator_visits_per_hour",
    "seed_set_percent",
    "yield_grams",
    "plant_count",
)


@transactional
def record_observation(
    store: Store,
    trial_id: int,
    *,
    observation_date: str,
    emergence_percent: float | None = None,
    flowering_percent: float | None = None,
    pollinator_visits_per_hour: float | None = None,
    seed_set_percent: float | None = None,
    yield_grams: float | None = None,
    plant_count: int | None = None,
    observer: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> TrialObservation:
    """One field visit's measurements; at least one metric required."""
    trial = get_trial(store, trial_id)
    if trial.status in ("planned", "cancelled"):
        raise RuleRefusedError(
            f"trial {trial.code} is {trial.status}; nothing is growing to observe"
        )
    measured = {
        "emergence_percent": emergence_percent,
        "flowering_percent": flowering_percent,
        "pollinator_visits_per_hour": pollinator_visits_per_hour,
        "seed_set_percent": seed_set_percent,
        "yield_grams": yield_grams,
        "plant_count": plant_count,
    }
    if all(value is None for value in measured.values()):
        raise ValidationError("an observation must record at least one metric")
    when = validation.parse_past_date("observation_date", observation_date, today)
    _require_not_before_sowing(trial, when, "observation")
    values = {
        **validation.field_values(
            "emergence_percent:opt-num0..100 flowering_percent:opt-num0..100"
            " pollinator_visits_per_hour:opt-num0..10000 seed_set_percent:opt-num0..100"
            " yield_grams:opt-num0..10000000 plant_count:opt-int0"
            " observer:opt120 notes:opt",
            **measured,
            observer=observer,
            notes=notes,
        ),
        "trial_id": trial_id,
        "observation_date": when.isoformat(),
    }
    observation_id = store.create_record(
        "trial_observations",
        values,
        "trial.observe",
        "field_trial",
        f"{trial.code} on {when.isoformat()}",
    )
    rows = list_observations(store, trial_id=trial_id, limit=10000)
    return next(row for row in rows if row.id == observation_id)


def _mean(values: list[float]) -> float | None:
    return round(sum(values) / len(values), 2) if values else None


def trial_summary(store: Store, trial_id: int) -> dict[str, object]:
    trial = get_trial(store, trial_id)
    accession = get_accession(store, trial.accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    observations = list_observations(store, trial_id=trial_id, limit=10000)
    summary: dict[str, object] = {
        **trial.as_dict(),
        "accession_number": accession.number,
        "taxon": taxon.binomial,
        "mating_system": taxon.mating_system,
        "observations": len(observations),
    }
    for metric in _METRICS:
        readings = [
            float(getattr(row, metric)) for row in observations if getattr(row, metric) is not None
        ]
        summary[f"mean_{metric}"] = _mean(readings)
        summary[f"max_{metric}"] = max(readings) if readings else None
    total_yield = summary["max_yield_grams"]
    summary["yield_per_replicate_grams"] = (
        round(float(str(total_yield)) / trial.replicates, 2)
        if isinstance(total_yield, float)
        else None
    )
    visits = summary["mean_pollinator_visits_per_hour"]
    seed_set = summary["mean_seed_set_percent"]
    summary["pollinator_concern"] = bool(
        taxon.mating_system == "outcrossing"
        and isinstance(visits, float)
        and visits < 1.0
        and isinstance(seed_set, float)
        and seed_set < 50.0
    )
    return summary


def sowing_plan(
    *,
    target_plants_per_replicate: int,
    replicates: int,
    expected_germination_percent: float,
    expected_emergence_percent: float = 90.0,
    safety_margin_percent: float = 20.0,
) -> dict[str, object]:
    """Seed to sow so each replicate establishes its target stand.

    Germination in the vault and emergence in the field compound:
    only their product becomes plants, so the sowing rate divides
    by both, then adds a safety margin for thinning to a uniform
    stand. Refuses impossible expectations instead of dividing by
    a fantasy.
    """
    target = validation.require_int(
        "target_plants_per_replicate", target_plants_per_replicate, minimum=1, maximum=100000
    )
    reps = validation.require_int("replicates", replicates, minimum=1, maximum=100)
    germination = validation.require_number(
        "expected_germination_percent", expected_germination_percent, minimum=1.0, maximum=100.0
    )
    emergence = validation.require_number(
        "expected_emergence_percent", expected_emergence_percent, minimum=1.0, maximum=100.0
    )
    margin = validation.require_number(
        "safety_margin_percent", safety_margin_percent, minimum=0.0, maximum=200.0
    )
    establishment_rate = (germination / 100.0) * (emergence / 100.0)
    exact_per_replicate = target / establishment_rate
    with_margin = exact_per_replicate * (1.0 + margin / 100.0)
    seeds_per_replicate = int(with_margin) + (1 if with_margin % 1 else 0)
    return {
        "target_plants_per_replicate": target,
        "replicates": reps,
        "establishment_rate_percent": round(100.0 * establishment_rate, 2),
        "seeds_per_replicate": seeds_per_replicate,
        "total_seeds_to_sow": seeds_per_replicate * reps,
        "expected_plants_total": target * reps,
    }
