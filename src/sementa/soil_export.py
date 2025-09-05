"""Soil exports: flat registers a spreadsheet can audit.

Reports queue what demands action today; exports state the whole
register -- every field, sample, batch, panel, plan, line, and
schedule as one flat row each -- for funder returns, bench
planning, and tracing a deficient field back to the sample, batch,
and analyst behind its verdict.  Each register carries its derived
figures beside the stored ones: a field's latest verified verdict,
a sample's depth and thin-composite flag, a batch's assignment
load against capacity, a panel's flags and snapshotted band, a
line's total kilograms over its field.

Export discipline:

- Rows are flat and total: no nested payloads, dates in ISO form,
  blanks where a figure does not exist yet (an unreceived sample,
  an unmeasured micronutrient), never the word None in a cell.
  Lists join with semicolons so the cell stays one cell.
- Nothing is judged against today.  An export taken twice from
  the same register is byte-identical; overdue queues live in
  reports, and panel age is the reader's subtraction.
- Retired fields, rejected samples, superseded panels, and
  cancelled plans stay in the register.  Filtering to live work
  is the reader's pivot, not a deletion.
- Codes travel with every child row (field, sample, batch,
  panel, plan), so a merged printout stays attributable without
  joining tables.
- CSV renders through guidance.render_csv, headers even when a
  register is empty, so partners can template against the shape.
"""

from sementa import declarations, guidance, soil, validation
from sementa.store import Store

_FIELD_COLUMNS = (
    "field_id",
    "field_code",
    "name",
    "crop_group",
    "area_hectares",
    "texture",
    "irrigation_kind",
    "location",
    "status",
    "status_reason",
    "live",
    "sample_count",
    "plan_count",
    "schedule_count",
    "latest_verified_panel_code",
    "latest_verified_panel_date",
    "latest_verdict",
    "latest_low_analytes",
    "latest_high_analytes",
)
_SAMPLE_COLUMNS = (
    "sample_id",
    "sample_code",
    "field_code",
    "crop_group",
    "sample_kind",
    "sampled_date",
    "received_date",
    "receipt_lag_days",
    "sampler",
    "depth_top_cm",
    "depth_bottom_cm",
    "depth_cm",
    "core_count",
    "thin_composite",
    "moisture_condition",
    "status",
    "status_reason",
    "panel_count",
    "batch_codes",
)
_BATCH_COLUMNS = (
    "batch_id",
    "batch_code",
    "suite",
    "lab_name",
    "analyst",
    "status",
    "open",
    "planned_date",
    "started_date",
    "completed_date",
    "capacity_samples",
    "samples_assigned",
    "capacity_remaining",
    "panels_recorded",
    "fee_cents",
    "fee_cents_per_panel",
    "closed_reason",
)
_PANEL_COLUMNS = (
    "panel_id",
    "panel_code",
    "sample_code",
    "field_code",
    "batch_code",
    "crop_group",
    "analysis_date",
    "analyst",
    "verified_by",
    "verified_date",
    "status",
    "status_reason",
    "verdict",
    "ph",
    "ph_flag",
    "ph_min",
    "ph_max",
    "ec_ds_m",
    "ec_flag",
    "ec_min",
    "ec_max",
    "organic_matter_percent",
    "organic_matter_flag",
    "nitrogen_mg_kg",
    "nitrogen_flag",
    "phosphorus_mg_kg",
    "phosphorus_flag",
    "potassium_mg_kg",
    "potassium_flag",
    "calcium_mg_kg",
    "magnesium_mg_kg",
    "sulphur_mg_kg",
    "zinc_mg_kg",
    "boron_mg_kg",
    "iron_mg_kg",
    "manganese_mg_kg",
    "copper_mg_kg",
    "measured_micronutrients",
    "low_analytes",
    "high_analytes",
)
_PLAN_COLUMNS = (
    "plan_id",
    "plan_code",
    "field_code",
    "panel_code",
    "crop_group",
    "status",
    "open",
    "planned_date",
    "target_date",
    "applied_date",
    "verified_date",
    "verification_panel_code",
    "line_count",
    "estimated_cost_cents",
    "actual_cost_cents",
    "cost_variance_cents",
    "closed_reason",
)
_LINE_COLUMNS = (
    "line_id",
    "plan_code",
    "plan_status",
    "field_code",
    "field_area_hectares",
    "amendment_kind",
    "target_analyte",
    "rate_kg_per_hectare",
    "total_kg",
    "application_method",
    "timing",
    "cost_cents",
)
_SCHEDULE_COLUMNS = (
    "schedule_id",
    "schedule_code",
    "field_code",
    "crop_group",
    "basis_panel_code",
    "sample_kind",
    "due_date",
    "interval_days",
    "depth_top_cm",
    "depth_bottom_cm",
    "status",
    "open",
    "completed_sample_code",
    "completed_date",
    "completed_minus_due_days",
    "closed_reason",
)


def _join(values: list[str]) -> str:
    """One flat cell from a list, semicolon-joined, blank if empty."""
    return ";".join(values)


def field_register(store: Store) -> list[dict[str, object]]:
    """Every field, latest verified verdict and child counts stated."""
    rows: list[dict[str, object]] = []
    for field in soil.list_fields(store, limit=10000):
        panel = soil.latest_verified_panel(store, field.id)
        rows.append(
            {
                "field_id": field.id,
                "field_code": field.code,
                "name": field.name,
                "crop_group": field.crop_group,
                "area_hectares": field.area_hectares,
                "texture": field.texture,
                "irrigation_kind": field.irrigation_kind,
                "location": field.location,
                "status": field.status,
                "status_reason": field.status_reason,
                "live": field.live,
                "sample_count": len(soil.field_samples(store, field.id)),
                "plan_count": len(soil.field_plans(store, field.id)),
                "schedule_count": len(soil.field_schedules(store, field.id)),
                "latest_verified_panel_code": panel.code if panel else "",
                "latest_verified_panel_date": (panel.analysis_date.isoformat() if panel else ""),
                "latest_verdict": panel.verdict if panel else "",
                "latest_low_analytes": _join(panel.low_analytes) if panel else "",
                "latest_high_analytes": _join(panel.high_analytes) if panel else "",
            }
        )
    return rows


def sample_register(store: Store) -> list[dict[str, object]]:
    """Every sample with its field, depth discipline, and batches."""
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    batches = {row.id: row for row in soil.list_batches(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for sample in soil.list_samples(store, limit=10000):
        field = fields[sample.field_id]
        batch_codes = [
            batches[row.batch_id].code
            for row in soil.sample_assignments(store, sample.id)
            if row.batch_id in batches
        ]
        rows.append(
            {
                "sample_id": sample.id,
                "sample_code": sample.code,
                "field_code": field.code,
                "crop_group": field.crop_group,
                "sample_kind": sample.sample_kind,
                "sampled_date": sample.sampled_date.isoformat(),
                "received_date": (sample.received_date.isoformat() if sample.received_date else ""),
                "receipt_lag_days": sample.turnaround_days,
                "sampler": sample.sampler,
                "depth_top_cm": sample.depth_top_cm,
                "depth_bottom_cm": sample.depth_bottom_cm,
                "depth_cm": sample.depth_cm,
                "core_count": sample.core_count,
                "thin_composite": sample.thin_composite,
                "moisture_condition": sample.moisture_condition,
                "status": sample.status,
                "status_reason": sample.status_reason,
                "panel_count": len(soil.sample_panels(store, sample.id)),
                "batch_codes": _join(batch_codes),
            }
        )
    return rows


def batch_register(store: Store) -> list[dict[str, object]]:
    """Every laboratory batch, load against capacity and fee stated.

    Fee per panel divides the batch fee by panels recorded in it
    and reads blank until the first panel exists: a planned
    batch's fee is a quote, not a unit cost.
    """
    rows: list[dict[str, object]] = []
    for batch in soil.list_batches(store, limit=10000):
        assigned = len(soil.batch_sample_ids(store, batch.id))
        panels = len(soil.batch_panels(store, batch.id))
        rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "suite": batch.suite,
                "lab_name": batch.lab_name,
                "analyst": batch.analyst,
                "status": batch.status,
                "open": batch.open,
                "planned_date": batch.planned_date.isoformat(),
                "started_date": batch.started_date.isoformat() if batch.started_date else "",
                "completed_date": (
                    batch.completed_date.isoformat() if batch.completed_date else ""
                ),
                "capacity_samples": batch.capacity_samples,
                "samples_assigned": assigned,
                "capacity_remaining": batch.capacity_samples - assigned,
                "panels_recorded": panels,
                "fee_cents": batch.fee_cents,
                "fee_cents_per_panel": round(batch.fee_cents / panels) if panels else "",
                "closed_reason": batch.closed_reason,
            }
        )
    return rows


def panel_register(store: Store) -> list[dict[str, object]]:
    """Every nutrient panel flat: values, flags, band, and verdict.

    Core flags read the band snapshotted onto the panel, whose
    pH and EC bounds travel in the row so a later band revision
    never makes the export argue with itself.  Unmeasured
    micronutrients are blank, never zero.
    """
    samples = {row.id: row for row in soil.list_samples(store, limit=10000)}
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    batches = {row.id: row for row in soil.list_batches(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for panel in soil.list_panels(store, limit=10000):
        sample = samples[panel.sample_id]
        row: dict[str, object] = {
            "panel_id": panel.id,
            "panel_code": panel.code,
            "sample_code": sample.code,
            "field_code": fields[sample.field_id].code,
            "batch_code": batches[panel.batch_id].code,
            "crop_group": panel.crop_group,
            "analysis_date": panel.analysis_date.isoformat(),
            "analyst": panel.analyst,
            "verified_by": panel.verified_by,
            "verified_date": panel.verified_date.isoformat() if panel.verified_date else "",
            "status": panel.status,
            "status_reason": panel.status_reason,
            "verdict": panel.verdict,
            "ph": panel.ph,
            "ph_flag": panel.ph_flag,
            "ph_min": panel.ph_min,
            "ph_max": panel.ph_max,
            "ec_ds_m": panel.ec_ds_m,
            "ec_flag": panel.ec_flag,
            "ec_min": panel.ec_min,
            "ec_max": panel.ec_max,
            "organic_matter_percent": panel.organic_matter_percent,
            "organic_matter_flag": panel.organic_matter_flag,
            "nitrogen_mg_kg": panel.nitrogen_mg_kg,
            "nitrogen_flag": panel.nitrogen_flag,
            "phosphorus_mg_kg": panel.phosphorus_mg_kg,
            "phosphorus_flag": panel.phosphorus_flag,
            "potassium_mg_kg": panel.potassium_mg_kg,
            "potassium_flag": panel.potassium_flag,
            "measured_micronutrients": panel.measured_micronutrients,
            "low_analytes": _join(panel.low_analytes),
            "high_analytes": _join(panel.high_analytes),
        }
        for analyte in declarations.SOIL_MICRO_ANALYTES:
            value = getattr(panel, analyte)
            row[analyte] = value if value is not None else ""
        rows.append(row)
    return rows


def plan_register(store: Store) -> list[dict[str, object]]:
    """Every amendment plan, evidence and cost truth stated."""
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    panels = {row.id: row for row in soil.list_panels(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for plan in soil.list_plans(store, limit=10000):
        verification = (
            panels.get(plan.verification_panel_id)
            if plan.verification_panel_id is not None
            else None
        )
        rows.append(
            {
                "plan_id": plan.id,
                "plan_code": plan.code,
                "field_code": fields[plan.field_id].code,
                "panel_code": panels[plan.panel_id].code,
                "crop_group": plan.crop_group,
                "status": plan.status,
                "open": plan.open,
                "planned_date": plan.planned_date.isoformat(),
                "target_date": plan.target_date.isoformat(),
                "applied_date": plan.applied_date.isoformat() if plan.applied_date else "",
                "verified_date": plan.verified_date.isoformat() if plan.verified_date else "",
                "verification_panel_code": verification.code if verification else "",
                "line_count": len(soil.plan_lines(store, plan.id)),
                "estimated_cost_cents": plan.estimated_cost_cents,
                "actual_cost_cents": plan.actual_cost_cents,
                "cost_variance_cents": plan.cost_variance_cents,
                "closed_reason": plan.closed_reason,
            }
        )
    return rows


def line_register(store: Store) -> list[dict[str, object]]:
    """Every amendment line, rate weighed over its field's area."""
    plans = {row.id: row for row in soil.list_plans(store, limit=10000)}
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for line in soil.list_lines(store, limit=10000):
        plan = plans[line.plan_id]
        field = fields[plan.field_id]
        rows.append(
            {
                "line_id": line.id,
                "plan_code": plan.code,
                "plan_status": plan.status,
                "field_code": field.code,
                "field_area_hectares": field.area_hectares,
                "amendment_kind": line.amendment_kind,
                "target_analyte": line.target_analyte,
                "rate_kg_per_hectare": line.rate_kg_per_hectare,
                "total_kg": round(line.rate_kg_per_hectare * field.area_hectares, 1),
                "application_method": line.application_method,
                "timing": line.timing,
                "cost_cents": line.cost_cents,
            }
        )
    return rows


def schedule_register(store: Store) -> list[dict[str, object]]:
    """Every resampling schedule, completion judged against due.

    Completed-minus-due days is the schedule's own arithmetic,
    negative when early; whether an open schedule is overdue
    depends on today and belongs to reports, not this register.
    """
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    panels = {row.id: row for row in soil.list_panels(store, limit=10000)}
    samples = {row.id: row for row in soil.list_samples(store, limit=10000)}
    rows: list[dict[str, object]] = []
    for schedule in soil.list_schedules(store, limit=10000):
        field = fields[schedule.field_id]
        basis = panels.get(schedule.basis_panel_id) if schedule.basis_panel_id is not None else None
        completed_sample = (
            samples.get(schedule.completed_sample_id)
            if schedule.completed_sample_id is not None
            else None
        )
        rows.append(
            {
                "schedule_id": schedule.id,
                "schedule_code": schedule.code,
                "field_code": field.code,
                "crop_group": field.crop_group,
                "basis_panel_code": basis.code if basis else "",
                "sample_kind": schedule.sample_kind,
                "due_date": schedule.due_date.isoformat(),
                "interval_days": schedule.interval_days,
                "depth_top_cm": schedule.depth_top_cm,
                "depth_bottom_cm": schedule.depth_bottom_cm,
                "status": schedule.status,
                "open": schedule.open,
                "completed_sample_code": completed_sample.code if completed_sample else "",
                "completed_date": (
                    schedule.completed_date.isoformat() if schedule.completed_date else ""
                ),
                "completed_minus_due_days": (
                    (schedule.completed_date - schedule.due_date).days
                    if schedule.completed_date is not None
                    else ""
                ),
                "closed_reason": schedule.closed_reason,
            }
        )
    return rows


def export_summary(store: Store) -> dict[str, object]:
    """Register sizes and status counts, every status named.

    The cover sheet for an export bundle: how many rows each
    register holds, where they stand, and the hectares, fees, and
    cents the registers add up to, so a truncated file is caught
    by its own summary before anyone pivots it.
    """
    fields = soil.list_fields(store, limit=10000)
    samples = soil.list_samples(store, limit=10000)
    batches = soil.list_batches(store, limit=10000)
    panels = soil.list_panels(store, limit=10000)
    plans = soil.list_plans(store, limit=10000)
    lines = soil.list_lines(store, limit=10000)
    schedules = soil.list_schedules(store, limit=10000)
    return {
        "fields": len(fields),
        "fields_by_status": validation.status_counts(declarations.SOIL_FIELD_STATUSES, fields),
        "live_area_hectares": round(sum(row.area_hectares for row in fields if row.live), 2),
        "samples": len(samples),
        "samples_by_status": validation.status_counts(declarations.SOIL_SAMPLE_STATUSES, samples),
        "batches": len(batches),
        "batches_by_status": validation.status_counts(declarations.SOIL_BATCH_STATUSES, batches),
        "batch_fee_cents_total": sum(row.fee_cents for row in batches),
        "panels": len(panels),
        "panels_by_status": validation.status_counts(declarations.SOIL_PANEL_STATUSES, panels),
        "panels_by_verdict": {
            verdict: sum(1 for row in panels if row.verdict == verdict)
            for verdict in ("balanced", "deficient", "excess", "mixed")
        },
        "plans": len(plans),
        "plans_by_status": validation.status_counts(declarations.SOIL_PLAN_STATUSES, plans),
        "plans_estimated_cents_open": sum(row.estimated_cost_cents for row in plans if row.open),
        "lines": len(lines),
        "line_cost_cents_total": sum(row.cost_cents for row in lines),
        "schedules": len(schedules),
        "schedules_by_status": validation.status_counts(
            declarations.SOIL_SCHEDULE_STATUSES, schedules
        ),
    }


def fields_csv(store: Store) -> str:
    """The field register as CSV, headers even when empty."""
    return guidance.render_csv(list(_FIELD_COLUMNS), field_register(store))


def samples_csv(store: Store) -> str:
    """The sample register as CSV."""
    return guidance.render_csv(list(_SAMPLE_COLUMNS), sample_register(store))


def batches_csv(store: Store) -> str:
    """The laboratory batch register as CSV."""
    return guidance.render_csv(list(_BATCH_COLUMNS), batch_register(store))


def panels_csv(store: Store) -> str:
    """The nutrient panel register as CSV."""
    return guidance.render_csv(list(_PANEL_COLUMNS), panel_register(store))


def plans_csv(store: Store) -> str:
    """The amendment plan register as CSV."""
    return guidance.render_csv(list(_PLAN_COLUMNS), plan_register(store))


def lines_csv(store: Store) -> str:
    """The amendment line register as CSV."""
    return guidance.render_csv(list(_LINE_COLUMNS), line_register(store))


def schedules_csv(store: Store) -> str:
    """The resampling schedule register as CSV."""
    return guidance.render_csv(list(_SCHEDULE_COLUMNS), schedule_register(store))


__all__ = [
    "batch_register",
    "batches_csv",
    "export_summary",
    "field_register",
    "fields_csv",
    "line_register",
    "lines_csv",
    "panel_register",
    "panels_csv",
    "plan_register",
    "plans_csv",
    "sample_register",
    "samples_csv",
    "schedule_register",
    "schedules_csv",
]
