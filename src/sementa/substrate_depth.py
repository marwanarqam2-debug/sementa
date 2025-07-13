"""Substrate depth: briefings, batch quality, and previews.

The reports count; this module judges. A briefing translates the
media position into sentences a manager can repeat in a meeting,
with the next action named. Batch quality grades how well a live
batch's own record stands -- treated, tested, in date, promised
honestly -- because media nobody can vouch for should not carry
the accession that matters. Previews rehearse the gated moves,
activating a recipe, mixing a batch, completing a treatment at
stated figures, allocating volume, naming every blocker before
the curator commits to the attempt.

Quality grading in practice:

- Grade live batches: mixed, treated, ready, quarantined. An
  expired or disposed batch is history, and grading history
  teaches nothing -- though batch_quality still answers for one,
  noting its terminal standing.
- Quarantine costs most, because it predicts the bench failure
  the whole domain exists to prevent.
- Owing treatment and owing quality cost separately: one wants
  the steam rig, the other wants a meter, and merging them hides
  which queue the batch is standing in.
- Previews share blocker logic with the operations they rehearse,
  so a preview that says ready and an operation that refuses is a
  bug in one of them, never an opinion.
"""

import datetime

from sementa import (
    declarations,
    guidance,
    substrate,
    substrate_guidance,
    substrate_reports,
    validation,
)
from sementa.store import Store

# Guidance words live in substrate_guidance; accessors are
# re-exported here because the CLI asks the depth module, as
# other domains arrange.
checklist = substrate_guidance.checklist
glossary = substrate_guidance.glossary
frequently_asked = substrate_guidance.frequently_asked


def _media_reading(
    quarantined: int, at_risk: int, expired: int, untreated: int, untested: int
) -> str:
    """The one-sentence version of the substrate position."""
    if not (quarantined or at_risk or expired or untreated or untested):
        return "no batch quarantined, expired, or owing proof;" " the media shelf is current"
    if at_risk:
        return (
            f"{at_risk} allocation(s) promise media from batches no"
            " longer ready; re-promise those benches before trays"
            " are filled from a failed batch"
        )
    if quarantined:
        return (
            f"{quarantined} batch(es) are quarantined; rework, retreat,"
            " or dispose of them before the shelf fills with maybes"
        )
    if expired:
        return (
            f"{expired} live batch(es) are past expiry; expire or"
            " dispose of them so ready stock is what the shelf shows"
        )
    if untreated:
        return (
            f"{untreated} mixed batch(es) await treatment; book the"
            " steam rig before mixing more than it can clear"
        )
    return (
        f"{untested} treated batch(es) await a quality test;"
        " test them before promising benches media nobody judged"
    )


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The substrate position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    quarantined = substrate_reports.quarantined_batches(store, today=as_of)
    at_risk = substrate_reports.allocations_at_risk(store, today=as_of)
    expired = substrate_reports.expired_batches(store, today=as_of)
    untreated = substrate_reports.awaiting_treatment(store, today=as_of)
    untested = substrate_reports.awaiting_quality(store, today=as_of)
    dashboard = substrate_reports.substrate_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _media_reading(
            len(quarantined), len(at_risk), len(expired), len(untreated), len(untested)
        ),
        "quarantined_batches": quarantined,
        "allocations_at_risk": at_risk,
        "ready_batches": substrate_reports.ready_batches(store, today=as_of),
        "awaiting_treatment": len(untreated),
        "awaiting_quality": len(untested),
        "census": dashboard["census"],
        "ingredient_stock": dashboard["ingredient_stock"],
    }


def batch_briefing(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One batch's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = substrate_reports.batch_summary(store, batch_id, today=as_of)
    batch = substrate.get_batch(store, batch_id)
    standing = summary["standing"]
    available = float(str(summary["available_litres"]))
    if batch.status in ("expired", "disposed"):
        reading = f"{batch.status} ({batch.status_reason}); history, not shelf stock"
    elif batch.expiry_date < as_of:
        reading = (
            f"{batch.status} but past expiry {batch.expiry_date};"
            " allocation already refuses it, expire or dispose of it"
        )
    elif batch.status == "quarantined":
        reading = (
            f"quarantined ({batch.status_reason}); rework and retreat,"
            " or dispose -- no bench sees it as it stands"
        )
    elif batch.status == "mixed":
        reading = "mixed and untreated; book a heat run before anything else"
    elif batch.status == "treated":
        reading = "treated and awaiting a pH/EC quality test for its crop group"
    elif available <= 0:
        reading = "ready but fully promised; every litre is allocated or used"
    else:
        days = standing["days_to_expiry"] if isinstance(standing, dict) else "?"
        reading = f"ready with {available} litres unpromised," f" {days} day(s) of shelf life left"
    return {**summary, "reading": reading}


def batch_quality(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one batch that may still be used."""
    as_of = validation.resolve_today(today)
    batch = substrate.get_batch(store, batch_id)
    summary = substrate_reports.batch_summary(store, batch_id, today=as_of)
    standing = summary["standing"]
    days_since_test = standing.get("days_since_test") if isinstance(standing, dict) else None
    treatments = substrate.batch_treatments(store, batch_id)
    tests = substrate.batch_quality_tests(store, batch_id)
    latest = tests[-1] if tests else None
    grade = guidance.Deductions()
    grade.note(
        f"batch is {batch.status}; grading is for the record, not the shelf",
        when=batch.status in ("expired", "disposed"),
    )
    grade.deduct(
        30.0,
        f"quarantined: {batch.status_reason}",
        when=batch.status == "quarantined",
    )
    grade.deduct(
        20.0,
        f"past expiry {batch.expiry_date} while still {batch.status}",
        when=batch.live and batch.expiry_date < as_of,
    )
    grade.deduct(
        15.0,
        "mixed and untreated; no passing heat run on record",
        when=batch.status == "mixed",
    )
    grade.deduct(
        15.0,
        "treated but untested; no pH/EC judgement on record",
        when=batch.status == "treated",
    )
    grade.deduct(
        10.0,
        "latest quality test failed; adjustment evidence, not a pass",
        when=latest is not None and not latest.passed,
    )
    grade.deduct(
        10.0,
        f"latest quality test {days_since_test} day(s) old, past the"
        " stale window; retest before allocating",
        when=batch.status == "ready"
        and days_since_test is not None
        and int(str(days_since_test)) > declarations.SUBSTRATE_QUALITY_STALE_DAYS,
    )
    failed_runs = [row for row in treatments if row.status == "failed"]
    grade.deduct(
        6.0,
        f"{len(failed_runs)} failed treatment run(s) on record;"
        " check rig, core probe, and diary",
        when=bool(failed_runs),
    )
    days_left = (batch.expiry_date - as_of).days
    grade.deduct(
        8.0,
        f"expires in {days_left} day(s), inside the warning window",
        when=batch.live and 0 <= days_left <= declarations.SUBSTRATE_EXPIRY_WARNING_DAYS,
    )
    grade.deduct(
        5.0,
        "no storage location recorded; a batch nobody can find" " cannot be allocated",
        when=batch.live and not batch.storage_location,
    )
    grade.deduct(
        5.0,
        "no notes; recipe, treatment, and test context unrecorded",
        when=not batch.notes,
    )
    return grade.payload(
        "batch_code",
        batch.code,
        status=batch.status,
        available_litres=summary["available_litres"],
        latest_test_passed=latest.passed if latest else None,
        failed_treatments=len(failed_runs),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live batch graded, worst first: the call list."""
    live = [
        batch
        for batch in substrate.list_batches(store, limit=10000)
        if batch.status in declarations.SUBSTRATE_LIVE_BATCH_STATUSES
    ]
    return guidance.portfolio(store, live, batch_quality, today=today)


def activation_preview(store: Store, recipe_id: int) -> dict[str, object]:
    """Whether a recipe would activate, proportions judged."""
    recipe = substrate.get_recipe(store, recipe_id)
    blockers = substrate.activation_blockers(store, recipe_id)
    return {
        "recipe_code": recipe.code,
        "status": recipe.status,
        "crop_group": recipe.crop_group,
        "components": len(substrate.recipe_components(store, recipe_id)),
        "proportion_total_percent": substrate.recipe_proportion_total(store, recipe_id),
        "ready": not blockers,
        "blockers": blockers,
    }


def mixing_preview(
    store: Store,
    recipe_id: int,
    *,
    volume_litres: float | None = None,
    mixed_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a batch would mix, stock gate rehearsed per ingredient."""
    recipe = substrate.get_recipe(store, recipe_id)
    mixed = validation.optional_past_date("mixed_date", mixed_date, validation.resolve_today(today))
    blockers = substrate.mixing_blockers(store, recipe_id, volume_litres, mixed)
    plan = (
        substrate.ingredient_plan(store, recipe_id, volume_litres, mixed)
        if volume_litres is not None and volume_litres > 0
        else []
    )
    return {
        "recipe_code": recipe.code,
        "recipe_status": recipe.status,
        "volume_litres": volume_litres,
        "mixed_date": mixed.isoformat(),
        "expiry_date": (mixed + datetime.timedelta(days=recipe.shelf_life_days)).isoformat(),
        "ingredient_plan": plan,
        "ready": not blockers,
        "blockers": blockers,
    }


def treatment_preview(
    store: Store,
    batch_id: int,
    *,
    method: str = "pasteurisation",
    temperature_c: float | None = None,
    duration_minutes: int | None = None,
) -> dict[str, object]:
    """Whether stated figures would pass this method's window."""
    batch = substrate.get_batch(store, batch_id)
    method = validation.require_choice("method", method, declarations.SUBSTRATE_TREATMENT_METHODS)
    low, high, minutes = declarations.SUBSTRATE_TREATMENT_THRESHOLDS[method]
    blockers: list[str] = []
    if batch.status in ("expired", "disposed"):
        blockers.append(f"batch {batch.code} is {batch.status}; nothing to treat")
    if temperature_c is None or duration_minutes is None:
        blockers.append("temperature_c and duration_minutes are both required")
        misses: list[str] = []
    else:
        temperature = validation.require_number(
            "temperature_c", temperature_c, minimum=0.0, maximum=200.0
        )
        duration = validation.require_int(
            "duration_minutes", duration_minutes, minimum=1, maximum=10080
        )
        misses = substrate.treatment_shortfall(method, temperature, duration)
        blockers.extend(misses)
    return {
        "batch_code": batch.code,
        "batch_status": batch.status,
        "method": method,
        "threshold": {
            "min_temperature_c": low,
            "max_temperature_c": high,
            "min_duration_minutes": minutes,
        },
        "temperature_c": temperature_c,
        "duration_minutes": duration_minutes,
        "would_pass": not blockers,
        "ready": not blockers,
        "blockers": blockers,
    }


def allocation_preview(
    store: Store,
    batch_id: int,
    *,
    volume_litres: float | None = None,
    allocated_date: str | datetime.date | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a volume would be promised, allocation gate rehearsed."""
    batch = substrate.get_batch(store, batch_id)
    allocated = validation.optional_past_date(
        "allocated_date", allocated_date, validation.resolve_today(today)
    )
    blockers = substrate.allocation_blockers(store, batch_id, volume_litres, allocated)
    available = substrate.batch_available_litres(store, batch_id)
    return {
        "batch_code": batch.code,
        "batch_status": batch.status,
        "expiry_date": batch.expiry_date.isoformat(),
        "volume_litres": volume_litres,
        "available_litres": available,
        "available_after_litres": round(available - volume_litres, 2)
        if volume_litres is not None and not blockers
        else None,
        "ready": not blockers,
        "blockers": blockers,
    }


def method_notes(store: Store) -> dict[str, object]:
    """Definitions and thresholds behind the substrate reports."""
    return {
        "recipe_total_tolerance_percent": (declarations.SUBSTRATE_RECIPE_TOTAL_TOLERANCE),
        "lot_low_percent": declarations.SUBSTRATE_LOT_LOW_PERCENT,
        "expiry_warning_days": declarations.SUBSTRATE_EXPIRY_WARNING_DAYS,
        "quality_stale_days": declarations.SUBSTRATE_QUALITY_STALE_DAYS,
        "ingredient_kinds": list(declarations.SUBSTRATE_INGREDIENT_KINDS),
        "crop_bands": {
            group: {
                "ph_min": band[0],
                "ph_max": band[1],
                "ec_min": band[2],
                "ec_max": band[3],
            }
            for group, band in declarations.SUBSTRATE_CROP_BANDS.items()
        },
        "treatment_thresholds": {
            method: {
                "min_temperature_c": window[0],
                "max_temperature_c": window[1],
                "min_duration_minutes": window[2],
            }
            for method, window in declarations.SUBSTRATE_TREATMENT_THRESHOLDS.items()
        },
        "notes": [
            "Proportions sum to 100 percent before a recipe activates.",
            "Mixing deducts usable lots expiry-first, or refuses whole.",
            "Treated is not ready: quality must also pass its crop band.",
            "Pasteurisation has a ceiling; hotter can fail the batch.",
            "Failed treatment or quality quarantines, with figures kept.",
            "Rework owes fresh treatment and quality passes, no shortcut.",
            "Allocations never promise past the batch's unpromised volume.",
            "Expiry is judged by date, whatever the status still says.",
        ],
    }


__all__ = [
    "activation_preview",
    "allocation_preview",
    "batch_briefing",
    "batch_quality",
    "briefing",
    "checklist",
    "frequently_asked",
    "glossary",
    "method_notes",
    "mixing_preview",
    "portfolio_quality",
    "treatment_preview",
]
