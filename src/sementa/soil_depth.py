"""Soil depth: briefings, field quality, and previews.

The reports count; this module judges. A briefing translates the
soil position into sentences a manager can repeat in a meeting,
with the next action named. Field quality grades how well a live
field's soil record stands -- judged recently, in band, resampling
kept, plans moving -- because a seed crop sown on stale chemistry
is a quality decision made by neglect. Previews rehearse the
gated moves: completing a batch, approving a plan, interpreting
stated figures, scheduling a resample, naming every blocker
before the curator commits to the attempt.

Quality grading in practice:

- Grade live fields: active and resting. A retired field is
  history, and grading history teaches nothing -- though
  field_quality still answers for one, noting its standing.
- No verified panel costs most, because every other judgement
  about that field is borrowed from a neighbour or a memory.
- Deficient and excess analytes cost separately and capped: one
  wants feeding, the other wants restraint, and merging them
  hides which prescription the field is waiting for.
- Previews share blocker logic with the operations they rehearse,
  so a preview that says ready and an operation that refuses is a
  bug in one of them, never an opinion.
"""

import datetime

from sementa import declarations, guidance, soil, soil_guidance, soil_reports, validation
from sementa.soil_notes import method_notes
from sementa.store import Store

# Guidance words live in soil_guidance; accessors are re-exported
# here because the CLI asks the depth module, as other domains
# arrange.
checklist = soil_guidance.checklist
glossary = soil_guidance.glossary
frequently_asked = soil_guidance.frequently_asked


def _soil_reading(
    overdue_due: int,
    overdue_batches: int,
    overdue_plans: int,
    unverified: int,
    stale: int,
) -> str:
    """The one-sentence version of the soil position."""
    if not (overdue_due or overdue_batches or overdue_plans or unverified or stale):
        return (
            "no resampling overdue, no batch or plan late, no panel"
            " unverified; the soil record is current"
        )
    if overdue_due:
        return (
            f"{overdue_due} resampling schedule(s) are overdue; walk"
            " those fields before their chemistry becomes folklore"
        )
    if overdue_batches:
        return (
            f"{overdue_batches} lab batch(es) are past the turnaround"
            " window; chase the bench before sowing decisions wait"
        )
    if overdue_plans:
        return (
            f"{overdue_plans} approved amendment plan(s) are past"
            " target unapplied; material belongs on the ground, not"
            " in the register"
        )
    if unverified:
        return (
            f"{unverified} panel(s) await verification; no plan can"
            " lean on them until a second person checks the figures"
        )
    return (
        f"{stale} live field(s) lack a recent verified panel;"
        " schedule their resampling while it is still a diary entry"
    )


def briefing(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The soil position as the collection manager reads it."""
    as_of = validation.resolve_today(today)
    overdue_due = soil_reports.resampling_overdue(store, today=as_of)
    overdue_batches = soil_reports.overdue_batches(store, today=as_of)
    overdue_plans = soil_reports.overdue_plans(store, today=as_of)
    unverified = soil_reports.unverified_panels(store, today=as_of)
    stale = soil_reports.fields_without_recent_panel(store, today=as_of)
    dashboard = soil_reports.soil_dashboard(store, today=as_of)
    return {
        "as_of": as_of.isoformat(),
        "reading": _soil_reading(
            len(overdue_due),
            len(overdue_batches),
            len(overdue_plans),
            len(unverified),
            len(stale),
        ),
        "resampling_overdue": overdue_due,
        "overdue_batches": overdue_batches,
        "overdue_plans": overdue_plans,
        "unverified_panels": len(unverified),
        "fields_without_recent_panel": len(stale),
        "census": dashboard["census"],
        "nutrient_status_by_crop": dashboard["nutrient_status_by_crop"],
        "cost_summary": dashboard["cost_summary"],
    }


def field_briefing(
    store: Store, field_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One field's standing, with a plain-language reading of it."""
    as_of = validation.resolve_today(today)
    summary = soil_reports.field_summary(store, field_id, today=as_of)
    field = soil.get_field(store, field_id)
    panel = soil.latest_verified_panel(store, field_id)
    open_schedules = [row for row in soil.field_schedules(store, field_id) if row.open]
    overdue = [row for row in open_schedules if row.due_date < as_of]
    if field.status == "retired":
        reading = f"retired ({field.status_reason}); history, not rotation"
    elif overdue:
        reading = (
            f"resampling overdue since {overdue[0].due_date}; walk the"
            " field before arguing from its last panel"
        )
    elif panel is None:
        reading = "no verified panel on record; baseline sampling is owed"
    elif (as_of - panel.analysis_date).days > declarations.SOIL_PANEL_STALE_DAYS:
        reading = (
            f"latest verified panel {panel.code} is stale"
            f" ({(as_of - panel.analysis_date).days} days); resample"
            " before the next seed crop"
        )
    elif panel.verdict == "balanced":
        reading = (
            f"balanced on panel {panel.code}; no amendment argued," " keep the resampling rhythm"
        )
    elif panel.verdict == "deficient":
        reading = (
            f"deficient in {', '.join(panel.low_analytes)} on panel"
            f" {panel.code}; an amendment plan is the next step"
        )
    elif panel.verdict == "excess":
        reading = (
            f"in excess in {', '.join(panel.high_analytes)} on panel"
            f" {panel.code}; withhold, leach, or drain before feeding"
        )
    else:
        reading = (
            f"mixed ground on panel {panel.code}: low"
            f" {', '.join(panel.low_analytes)}, high"
            f" {', '.join(panel.high_analytes)}; prescribe both"
            " directions, never average them"
        )
    return {**summary, "reading": reading}


def field_quality(
    store: Store, field_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Housekeeping grade for one field that may still be sown."""
    as_of = validation.resolve_today(today)
    field = soil.get_field(store, field_id)
    panel = soil.latest_verified_panel(store, field_id)
    samples = soil.field_samples(store, field_id)
    plans = soil.field_plans(store, field_id)
    schedules = soil.field_schedules(store, field_id)
    overdue = [row for row in schedules if row.open and row.due_date < as_of]
    overdue_plans = [row for row in plans if row.status == "approved" and row.target_date < as_of]
    empty_drafts = [
        row for row in plans if row.status == "draft" and not soil.plan_lines(store, row.id)
    ]
    thin = [row for row in samples if row.thin_composite]
    grade = guidance.Deductions()
    grade.note(
        f"field is {field.status}; grading is for the record, not the rotation",
        when=field.status == "retired",
    )
    grade.deduct(
        25.0,
        "no verified panel; every soil judgement about this field is borrowed",
        when=field.live and panel is None,
    )
    days_since = (as_of - panel.analysis_date).days if panel else None
    grade.deduct(
        15.0,
        f"latest verified panel {days_since} day(s) old, past the"
        " stale window; resample before sowing",
        when=panel is not None
        and days_since is not None
        and days_since > declarations.SOIL_PANEL_STALE_DAYS,
    )
    low_count = len(panel.low_analytes) if panel else 0
    grade.deduct(
        min(4.0 * low_count, 16.0),
        f"deficient in {', '.join(panel.low_analytes) if panel else ''};"
        " amendment argued by the latest verified panel",
        when=low_count > 0,
    )
    high_count = len(panel.high_analytes) if panel else 0
    grade.deduct_all(
        (
            (
                min(3.0 * high_count, 12.0),
                f"in excess in {', '.join(panel.high_analytes) if panel else ''};"
                " withholding, leaching, or drainage argued",
                high_count > 0,
            ),
            (
                15.0,
                f"{len(overdue)} resampling schedule(s) overdue;"
                " the field owes the laboratory a sample",
                bool(overdue),
            ),
            (
                10.0,
                f"{len(overdue_plans)} approved plan(s) past target unapplied",
                bool(overdue_plans),
            ),
            (
                5.0,
                f"{len(empty_drafts)} draft plan(s) with no amendment lines",
                bool(empty_drafts),
            ),
            (
                5.0,
                f"{len(thin)} sample(s) built from fewer than"
                f" {declarations.SOIL_MIN_CORES_RECOMMENDED} cores",
                bool(thin),
            ),
            (
                5.0,
                "no location recorded; a field nobody can find cannot be" " sampled on schedule",
                field.live and not field.location,
            ),
            (
                5.0,
                "no notes; rotation, inputs, and history unrecorded",
                not field.notes,
            ),
        )
    )
    return grade.payload(
        "field_code",
        field.code,
        status=field.status,
        crop_group=field.crop_group,
        latest_panel_code=panel.code if panel else None,
        verdict=panel.verdict if panel else None,
        days_since_panel=days_since,
        overdue_schedules=len(overdue),
    )


def portfolio_quality(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Every live field graded, worst first: the call list."""
    live = [
        field
        for field in soil.list_fields(store, limit=10000)
        if field.status in declarations.SOIL_LIVE_FIELD_STATUSES
    ]
    return guidance.portfolio(store, live, field_quality, today=today)


def batch_completion_preview(store: Store, batch_id: int) -> dict[str, object]:
    """Whether a batch would complete, panel gate rehearsed."""
    batch = soil.get_batch(store, batch_id)
    blockers = soil.batch_completion_blockers(store, batch_id)
    return {
        "batch_code": batch.code,
        "batch_status": batch.status,
        "samples_assigned": len(soil.batch_sample_ids(store, batch_id)),
        "panels_recorded": len(soil.batch_panels(store, batch_id)),
        "ready": not blockers,
        "blockers": blockers,
    }


def plan_approval_preview(store: Store, plan_id: int) -> dict[str, object]:
    """Whether a plan would approve, cost and evidence judged."""
    plan = soil.get_plan(store, plan_id)
    blockers = soil.plan_approval_blockers(store, plan_id)
    return {
        "plan_code": plan.code,
        "plan_status": plan.status,
        "field_code": soil.get_field(store, plan.field_id).code,
        "panel_code": soil.get_panel(store, plan.panel_id).code,
        "lines": len(soil.plan_lines(store, plan_id)),
        "estimated_cost_cents": soil.plan_estimated_cost_cents(store, plan_id),
        "ready": not blockers,
        "blockers": blockers,
    }


def interpretation_preview(
    store: Store,
    *,
    crop_group: str = "general",
    ph: float | None = None,
    ec_ds_m: float | None = None,
    organic_matter_percent: float | None = None,
    nitrogen_mg_kg: float | None = None,
    phosphorus_mg_kg: float | None = None,
    potassium_mg_kg: float | None = None,
    copper_mg_kg: float | None = None,
    manganese_mg_kg: float | None = None,
    iron_mg_kg: float | None = None,
    boron_mg_kg: float | None = None,
    zinc_mg_kg: float | None = None,
    sulphur_mg_kg: float | None = None,
    magnesium_mg_kg: float | None = None,
    calcium_mg_kg: float | None = None,
) -> dict[str, object]:
    """Flags and suggestions for stated figures, nothing recorded.

    The store argument is accepted for CLI uniformity and ignored,
    as interpretation of stated figures needs no database -- the
    same arrangement guidance accessors use.
    """
    _ = store
    values: dict[str, float | None] = {
        "ph": ph,
        "ec_ds_m": ec_ds_m,
        "organic_matter_percent": organic_matter_percent,
        "nitrogen_mg_kg": nitrogen_mg_kg,
        "phosphorus_mg_kg": phosphorus_mg_kg,
        "potassium_mg_kg": potassium_mg_kg,
        "calcium_mg_kg": calcium_mg_kg,
        "magnesium_mg_kg": magnesium_mg_kg,
        "sulphur_mg_kg": sulphur_mg_kg,
        "zinc_mg_kg": zinc_mg_kg,
        "boron_mg_kg": boron_mg_kg,
        "iron_mg_kg": iron_mg_kg,
        "manganese_mg_kg": manganese_mg_kg,
        "copper_mg_kg": copper_mg_kg,
    }
    missing = [analyte for analyte in declarations.SOIL_CORE_ANALYTES if values[analyte] is None]
    if missing:
        return {
            "crop_group": crop_group,
            "ready": False,
            "blockers": [f"{analyte} is required on every panel" for analyte in missing],
        }
    judged = soil.interpret_values(crop_group, values)
    return {**judged, "ready": True, "blockers": []}


def resampling_preview(
    store: Store,
    field_id: int,
    *,
    due_date: str | datetime.date | None = None,
    depth_top_cm: int = 0,
    depth_bottom_cm: int = 20,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Whether a resampling obligation would sit well on a field."""
    field = soil.get_field(store, field_id)
    as_of = validation.resolve_today(today)
    blockers: list[str] = []
    if not field.live:
        blockers.append(f"field {field.code} is {field.status}; no resampling owed")
    if depth_bottom_cm <= depth_top_cm:
        blockers.append(
            f"depth_bottom_cm {depth_bottom_cm} must exceed" f" depth_top_cm {depth_top_cm}"
        )
    due = (
        validation.parse_date("due_date", due_date)
        if due_date is not None
        else as_of + datetime.timedelta(days=declarations.SOIL_DUE_WARNING_DAYS)
    )
    panel = soil.latest_verified_panel(store, field_id)
    open_schedules = [row for row in soil.field_schedules(store, field_id) if row.open]
    return {
        "field_code": field.code,
        "field_status": field.status,
        "due_date": due.isoformat(),
        "days_to_due": (due - as_of).days,
        "already_overdue_on_arrival": due < as_of,
        "depth_top_cm": depth_top_cm,
        "depth_bottom_cm": depth_bottom_cm,
        "latest_panel_code": panel.code if panel else None,
        "open_schedules": len(open_schedules),
        "ready": not blockers,
        "blockers": blockers,
    }


__all__ = [
    "batch_completion_preview",
    "briefing",
    "checklist",
    "field_briefing",
    "field_quality",
    "frequently_asked",
    "glossary",
    "interpretation_preview",
    "method_notes",
    "plan_approval_preview",
    "portfolio_quality",
    "resampling_preview",
]
