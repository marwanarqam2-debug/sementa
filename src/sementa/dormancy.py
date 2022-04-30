"""Dormancy-breaking treatments and whether they worked.

Treatments are immutable records. ``none`` is a real value, not an
absence: it records the untreated control arm a curator compares a
treatment against. A treatment may link the viability test that
followed it, at recording time or later; effectiveness otherwise
pairs the nearest viability tests either side of the treatment
window, and only claims improvement when the Wilson intervals
separate -- a two-point rise on 200 seeds is noise, not waking.
"""

from __future__ import annotations

import dataclasses
import datetime

from sementa import declarations, validation
from sementa.errors import ConflictError, RuleRefusedError, ValidationError
from sementa.lots import get_lot
from sementa.records import TimestampedRecord, record_from_row
from sementa.store import Store, make_getter, make_lister
from sementa.viability import ViabilityTest, get_test

# Methods whose meaning depends on the temperature applied: a
# stratification or heat treatment recorded without one cannot be
# repeated or compared, so it is refused rather than stored vague.
_TEMPERATURE_REQUIRED = ("stratification", "heat")


@dataclasses.dataclass(frozen=True)
class DormancyTreatment(TimestampedRecord):
    lot_id: int
    treatment_date: datetime.date
    method: str
    duration_days: int
    temperature_c: float | None
    applied_by: str
    viability_test_id: int | None
    notes: str

    @property
    def end_date(self) -> datetime.date:
        """First day the treatment is complete and seed can be tested."""
        return self.treatment_date + datetime.timedelta(days=self.duration_days)

    def derived_fields(self) -> dict[str, object]:
        return {"end_date": self.end_date.isoformat()}


def _check_linked_test(
    store: Store, lot_id: int, treatment_date: datetime.date, test_id: int
) -> ViabilityTest:
    """A linked follow-up test must be this lot's, after treatment began."""
    test = get_test(store, test_id)
    if test.lot_id != lot_id:
        raise ValidationError(
            f"viability test {test_id} belongs to lot {test.lot_id}, not {lot_id}"
        )
    if test.test_date < treatment_date:
        raise ValidationError(
            f"viability test {test_id} dated {test.test_date} predates"
            f" treatment_date {treatment_date}"
        )
    return test


def record_dormancy_treatment(
    store: Store,
    *,
    lot_id: int,
    treatment_date: str,
    method: str,
    applied_by: str,
    duration_days: int = 0,
    temperature_c: float | None = None,
    viability_test_id: int | None = None,
    notes: str = "",
    today: datetime.date | None = None,
) -> DormancyTreatment:
    treated_on = validation.parse_past_date("treatment_date", treatment_date, today)
    checked_method = validation.require_choice("method", method, declarations.DORMANCY_METHODS)
    duration = validation.require_int("duration_days", duration_days, minimum=0, maximum=3650)
    temperature = validation.optional_number(
        "temperature_c", temperature_c, minimum=-40.0, maximum=150.0
    )
    if checked_method == "none" and (duration != 0 or temperature is not None):
        raise ValidationError(
            "method 'none' is the untreated control; it takes no" " duration_days or temperature_c"
        )
    if checked_method in _TEMPERATURE_REQUIRED and temperature is None:
        raise ValidationError(f"temperature_c is required for {checked_method}")
    if checked_method == "stratification" and duration < 1:
        raise ValidationError("stratification duration_days must be at least 1")
    values = {
        "lot_id": validation.require_int("lot_id", lot_id, minimum=1),
        "treatment_date": treated_on.isoformat(),
        "method": checked_method,
        "duration_days": duration,
        "temperature_c": temperature,
        "applied_by": validation.require_text("applied_by", applied_by, max_length=120),
        "viability_test_id": (
            validation.require_int("viability_test_id", viability_test_id, minimum=1)
            if viability_test_id is not None
            else None
        ),
        "notes": validation.optional_text("notes", notes, max_length=500),
    }
    with store.transaction():
        lot = get_lot(store, lot_id)
        if lot.status == "discarded":
            raise RuleRefusedError(f"lot {lot.code} is discarded and cannot be treated")
        if viability_test_id is not None:
            _check_linked_test(store, lot_id, treated_on, viability_test_id)
        treatment_id = store.insert("dormancy_treatments", values)
        store.audit(
            "health.dormancy",
            "dormancy_treatment",
            treatment_id,
            f"lot={lot.code} method={checked_method} duration_days={duration}",
        )
    return get_dormancy_treatment(store, treatment_id)


get_dormancy_treatment = make_getter("dormancy_treatments", "dormancy treatment", DormancyTreatment)


list_dormancy_treatments = make_lister(
    "dormancy_treatments",
    DormancyTreatment,
    "treatment_date DESC, id DESC",
    {"lot_id": None, "method": declarations.DORMANCY_METHODS},
)


def link_treatment_test(
    store: Store, treatment_id: int, viability_test_id: int
) -> DormancyTreatment:
    """Attach the follow-up viability test once it has been run.

    The link is evidence, so it is set once: relinking to a
    different test is a conflict, not a silent edit. Linking the
    test already linked is a no-op answer, not an error.
    """
    with store.transaction():
        treatment = get_dormancy_treatment(store, treatment_id)
        if treatment.viability_test_id == viability_test_id:
            return treatment
        if treatment.viability_test_id is not None:
            raise ConflictError(
                f"dormancy treatment {treatment_id} is already linked to"
                f" viability test {treatment.viability_test_id}"
            )
        _check_linked_test(store, treatment.lot_id, treatment.treatment_date, viability_test_id)
        store.audited_update(
            "dormancy_treatments",
            "viability_test_id",
            viability_test_id,
            treatment_id,
            "health.dormancy_link",
            "dormancy_treatment",
            f"viability_test={viability_test_id}",
        )
    return get_dormancy_treatment(store, treatment_id)


def _test_before(store: Store, lot_id: int, date: datetime.date) -> ViabilityTest | None:
    """Latest viability test strictly before a date, or None.

    Strictly: a same-day test cannot be ordered against the
    treatment, so it counts for neither side of the pairing.
    """
    row = store.fetch_one(
        "SELECT * FROM viability_tests WHERE lot_id = ? AND test_date < ?"
        " ORDER BY test_date DESC, id DESC LIMIT 1",
        (lot_id, date.isoformat()),
    )
    return record_from_row(ViabilityTest, row) if row is not None else None


def _test_on_or_after(store: Store, lot_id: int, date: datetime.date) -> ViabilityTest | None:
    """Earliest viability test on or after a date, or None."""
    row = store.fetch_one(
        "SELECT * FROM viability_tests WHERE lot_id = ? AND test_date >= ?"
        " ORDER BY test_date, id LIMIT 1",
        (lot_id, date.isoformat()),
    )
    return record_from_row(ViabilityTest, row) if row is not None else None


@dataclasses.dataclass(frozen=True)
class TreatmentEffectiveness:
    treatment_id: int
    lot_id: int
    method: str
    treatment_date: datetime.date
    end_date: datetime.date
    before_test_id: int | None
    after_test_id: int | None
    after_source: str | None  # "linked", "nearest", or None when absent
    germination_before_percent: float | None
    germination_after_percent: float | None
    germination_delta_points: float | None
    dormant_before_percent: float | None
    dormant_after_percent: float | None
    verdict: str  # improved / declined / unchanged / insufficient_data

    def as_dict(self) -> dict[str, object]:
        return {
            "treatment_id": self.treatment_id,
            "lot_id": self.lot_id,
            "method": self.method,
            "treatment_date": self.treatment_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "before_test_id": self.before_test_id,
            "after_test_id": self.after_test_id,
            "after_source": self.after_source,
            "germination_before_percent": _rounded(self.germination_before_percent),
            "germination_after_percent": _rounded(self.germination_after_percent),
            "germination_delta_points": _rounded(self.germination_delta_points),
            "dormant_before_percent": _rounded(self.dormant_before_percent),
            "dormant_after_percent": _rounded(self.dormant_after_percent),
            "verdict": self.verdict,
        }


def _rounded(value: float | None) -> float | None:
    return round(value, 2) if value is not None else None


def _dormant_percent(test: ViabilityTest) -> float:
    return 100.0 * test.dormant_seeds / test.seeds_tested


def treatment_effectiveness(store: Store, treatment_id: int) -> TreatmentEffectiveness:
    """Germination either side of a dormancy treatment.

    Before is the nearest viability test before treatment began.
    After is the linked test when one is recorded -- the curator's
    own pairing outranks date arithmetic -- otherwise the earliest
    test on or after the treatment's end date, so a test run
    mid-stratification is never read as the outcome. The verdict
    compares Wilson intervals, not point estimates: overlapping
    intervals are "unchanged", however the percentages moved.
    """
    treatment = get_dormancy_treatment(store, treatment_id)
    before = _test_before(store, treatment.lot_id, treatment.treatment_date)
    after: ViabilityTest | None
    after_source: str | None
    if treatment.viability_test_id is not None:
        after = get_test(store, treatment.viability_test_id)
        after_source = "linked"
    else:
        after = _test_on_or_after(store, treatment.lot_id, treatment.end_date)
        after_source = "nearest" if after is not None else None
    if before is None or after is None:
        verdict = "insufficient_data"
    else:
        before_low, before_high = before.germination_interval()
        after_low, after_high = after.germination_interval()
        if after_low > before_high:
            verdict = "improved"
        elif after_high < before_low:
            verdict = "declined"
        else:
            verdict = "unchanged"
    return TreatmentEffectiveness(
        treatment_id=treatment.id,
        lot_id=treatment.lot_id,
        method=treatment.method,
        treatment_date=treatment.treatment_date,
        end_date=treatment.end_date,
        before_test_id=before.id if before is not None else None,
        after_test_id=after.id if after is not None else None,
        after_source=after_source,
        germination_before_percent=before.germination_percent if before is not None else None,
        germination_after_percent=after.germination_percent if after is not None else None,
        germination_delta_points=(
            after.germination_percent - before.germination_percent
            if before is not None and after is not None
            else None
        ),
        dormant_before_percent=_dormant_percent(before) if before is not None else None,
        dormant_after_percent=_dormant_percent(after) if after is not None else None,
        verdict=verdict,
    )
