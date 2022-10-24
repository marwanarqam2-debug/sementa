"""Seed longevity modelling: how long a lot stays viable in store.

Orthodox seed death in storage follows the viability equation of
Ellis and Roberts: seed deaths are normally distributed over time,
so probit viability declines linearly at a rate of one probit per
sigma years. An assessment records the inputs (initial viability,
sigma, the storage conditions sigma was estimated under) and the
derived threshold date, so a forecast can always be re-derived and
challenged. Sigma comes from published species constants
(``ellis_roberts``), from fitting the lot's own test history
(``probit_fit``), from a comparable lot, or from expert judgement;
the method and confidence travel with the number.

Recalcitrant seed does not obey the equation -- it is killed by the
drying the model assumes -- so assessments for recalcitrant taxa
are refused rather than extrapolated into nonsense.
"""

import datetime
import statistics

from sementa import declarations, validation
from sementa.accessions import get_accession
from sementa.errors import NotFoundError, RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord
from sementa.store import Store, make_getter, make_lister, transactional
from sementa.taxa import get_taxon
from sementa.viability import list_tests

_NORMAL = statistics.NormalDist()


class LongevityAssessment(TimestampedRecord):
    lot_id: int
    assessed_date: datetime.date
    method: str
    initial_viability_percent: float
    sigma_years: float
    threshold_percent: float
    predicted_threshold_date: datetime.date
    monitoring_interval_years: float
    storage_temperature_c: float | None
    seed_moisture_percent: float | None
    confidence: str
    assessor: str
    notes: str

    def viability_after(self, years: float) -> float:
        """Modelled germination ``years`` after the assessment date."""
        return viability_at(self.initial_viability_percent, self.sigma_years, years)

    @property
    def years_to_threshold(self) -> float:
        span = (self.predicted_threshold_date - self.assessed_date).days
        return span / 365.25


get_assessment = make_getter("longevity_assessments", "longevity assessment", LongevityAssessment)
list_assessments = make_lister(
    "longevity_assessments",
    LongevityAssessment,
    "assessed_date DESC, id DESC",
    {"lot_id": None, "method": declarations.LONGEVITY_METHODS},
)


def probit(percent: float) -> float:
    """Normal-equivalent deviate of a viability percentage."""
    checked = validation.require_number("percent", percent, minimum=0.01, maximum=99.99)
    return _NORMAL.inv_cdf(checked / 100.0)


def viability_at(initial_percent: float, sigma_years: float, years: float) -> float:
    """Viability equation: probit falls by ``years / sigma``."""
    if sigma_years <= 0:
        raise ValidationError("sigma_years must be positive")
    if years < 0:
        raise ValidationError("years must not be negative")
    start = min(max(initial_percent, 0.01), 99.99)
    return 100.0 * _NORMAL.cdf(probit(start) - years / sigma_years)


def years_to_threshold(initial_percent: float, sigma_years: float, threshold: float) -> float:
    """Years for modelled viability to fall to ``threshold`` percent."""
    if threshold >= initial_percent:
        raise RuleRefusedError("threshold_percent must sit below initial viability")
    return sigma_years * (probit(min(initial_percent, 99.99)) - probit(threshold))


def monitoring_interval(years_until_threshold: float) -> float:
    """FAO rule: retest after one third of the time to threshold."""
    third = years_until_threshold / 3.0
    return min(third, declarations.LONGEVITY_MAX_MONITORING_YEARS)


def _require_orthodox(store: Store, lot_id: int) -> None:
    lot = get_lot(store, lot_id)
    accession = get_accession(store, lot.accession_id)
    taxon = get_taxon(store, accession.taxon_id)
    if taxon.storage_behaviour == "recalcitrant":
        raise RuleRefusedError(
            f"{taxon.binomial} is recalcitrant; the viability equation"
            " assumes drying it cannot survive"
        )


def _record_assessment(store: Store, values: dict[str, object]) -> LongevityAssessment:
    record_id = store.create_record(
        "longevity_assessments",
        values,
        "longevity.assess",
        "longevity_assessment",
        f"lot {values['lot_id']} {values['method']}"
        f" sigma {values['sigma_years']}y threshold {values['predicted_threshold_date']}",
    )
    return get_assessment(store, record_id)


def _assessment_values(
    *,
    lot_id: int,
    assessed: datetime.date,
    initial: float,
    sigma: float,
    threshold: float,
    threshold_origin: datetime.date,
) -> dict[str, object]:
    """Derived assessment fields shared by stated and fitted inputs.

    The threshold date counts from ``threshold_origin`` -- the
    assessment date for stated inputs, the first test for a fit --
    while the monitoring interval always derives from the horizon.
    """
    horizon = years_to_threshold(initial, sigma, threshold)
    return {
        "lot_id": lot_id,
        "assessed_date": assessed.isoformat(),
        "initial_viability_percent": initial,
        "sigma_years": sigma,
        "threshold_percent": threshold,
        "predicted_threshold_date": (
            threshold_origin + datetime.timedelta(days=round(horizon * 365.25))
        ).isoformat(),
        "monitoring_interval_years": round(monitoring_interval(horizon), 3),
    }


@transactional
def assess_lot(
    store: Store,
    *,
    lot_id: int,
    assessed_date: str,
    initial_viability_percent: float,
    sigma_years: float,
    method: str = "ellis_roberts",
    threshold_percent: float | None = None,
    storage_temperature_c: float | None = None,
    seed_moisture_percent: float | None = None,
    confidence: str = "medium",
    assessor: str = "",
    notes: str = "",
    today: datetime.date | None = None,
) -> LongevityAssessment:
    """Record a longevity assessment from stated model inputs."""
    _require_orthodox(store, lot_id)
    assessed = validation.parse_past_date("assessed_date", assessed_date, today)
    initial = validation.require_number(
        "initial_viability_percent", initial_viability_percent, minimum=1.0, maximum=100.0
    )
    sigma = validation.require_number("sigma_years", sigma_years, minimum=0.01, maximum=500.0)
    threshold = (
        round(declarations.LONGEVITY_THRESHOLD_FRACTION * initial, 2)
        if threshold_percent is None
        else validation.require_number(
            "threshold_percent", threshold_percent, minimum=1.0, maximum=99.0
        )
    )
    values = {
        **_assessment_values(
            lot_id=lot_id,
            assessed=assessed,
            initial=initial,
            sigma=sigma,
            threshold=threshold,
            threshold_origin=assessed,
        ),
        **validation.field_values(
            "method@LONGEVITY_METHODS confidence@LONGEVITY_CONFIDENCE_LEVELS"
            " storage_temperature_c:opt-num-30..40 seed_moisture_percent:opt-num0..30"
            " assessor:opt120 notes:opt",
            method=method,
            confidence=confidence,
            storage_temperature_c=storage_temperature_c,
            seed_moisture_percent=seed_moisture_percent,
            assessor=assessor,
            notes=notes,
        ),
    }
    return _record_assessment(store, values)


@transactional
def fit_lot(
    store: Store,
    lot_id: int,
    *,
    assessor: str = "",
    today: datetime.date | None = None,
) -> LongevityAssessment:
    """Fit sigma from the lot's own viability test history.

    Probit germination is regressed on years since the first test;
    sigma is the reciprocal of the decline rate. Fewer than three
    tests, a span under a year, or a non-declining series carry no
    longevity signal and are refused, not smoothed over.
    """
    _require_orthodox(store, lot_id)
    tests = sorted(list_tests(store, lot_id=lot_id, limit=10000), key=lambda t: t.test_date)
    if len(tests) < 3:
        raise RuleRefusedError(
            f"lot {lot_id} has {len(tests)} viability test(s); a probit fit needs at least 3"
        )
    origin = tests[0].test_date
    span_years = (tests[-1].test_date - origin).days / 365.25
    if span_years < 1.0:
        raise RuleRefusedError("test history spans under a year; sigma would be noise")
    xs = [(test.test_date - origin).days / 365.25 for test in tests]
    ys = [probit(min(max(test.germination_percent, 0.5), 99.5)) for test in tests]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys, strict=True)) / sum(
        (x - mean_x) ** 2 for x in xs
    )
    if slope >= 0:
        raise RuleRefusedError("viability is not declining; no finite sigma fits this lot")
    intercept = mean_y - slope * mean_x
    fitted = [intercept + slope * x for x in xs]
    residual = sum((y - fit) ** 2 for y, fit in zip(ys, fitted, strict=True))
    total = sum((y - mean_y) ** 2 for y in ys)
    r_squared = 1.0 - residual / total if total > 0 else 0.0
    sigma = -1.0 / slope
    initial = round(100.0 * _NORMAL.cdf(intercept), 2)
    threshold = round(declarations.LONGEVITY_THRESHOLD_FRACTION * initial, 2)
    assessed = validation.resolve_today(today)
    confidence = "high" if len(tests) >= 5 and r_squared >= 0.8 else "medium"
    if r_squared < 0.5:
        confidence = "low"
    values: dict[str, object] = {
        **_assessment_values(
            lot_id=lot_id,
            assessed=assessed,
            initial=initial,
            sigma=round(sigma, 3),
            threshold=threshold,
            threshold_origin=origin,
        ),
        "method": "probit_fit",
        "storage_temperature_c": None,
        "seed_moisture_percent": None,
        "confidence": confidence,
        "assessor": validation.optional_text("assessor", assessor, max_length=120),
        "notes": f"probit fit over {len(tests)} tests, R2 {r_squared:.3f},"
        f" origin {origin.isoformat()}",
    }
    return _record_assessment(store, values)


def latest_assessment(store: Store, lot_id: int) -> LongevityAssessment:
    get_lot(store, lot_id)
    rows = list_assessments(store, lot_id=lot_id, limit=1)
    if not rows:
        raise NotFoundError("longevity assessment for lot", lot_id)
    return rows[0]
