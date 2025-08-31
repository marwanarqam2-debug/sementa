"""Soil reports: what is stuck, what is deficient, what is due.

The core module records fields, samples, batches, panels, plans,
and schedules; these reports read them back as laboratory and
field management. Four questions dominate the morning. What is
stuck -- samples collected but never received, received but never
batched, batches overdue at the bench, panels recorded but never
verified. What the ground says -- the latest verified panel per
field, deficient and salty fields named with their analytes, and
fields whose chemistry is too old to argue from. What money is
committed -- amendment plans open past their target dates and
estimated against actual cost in cents. And what time is doing --
resampling due inside the warning window and overdue by date,
whatever the schedule's status still says.

Reading the numbers honestly:

- A field's standing is its latest *verified* panel. Recorded
  and superseded panels are evidence in progress or replaced
  evidence; neither argues for lime.
- Nutrient status counts fields, not panels: a field sampled
  three times still casts one vote in the crop-group grid.
- Overdue is judged by date against today for batches, plans,
  and schedules alike; status alone never hides a missed season.
- Costs are integer cents throughout; means and variances state
  cents, never float money.
- The census names every crop group and status even at zero, so
  the grid's shape never changes between meetings.
"""

import datetime

from sementa import declarations, soil, validation
from sementa.store import Store


def _field_row(store: Store, field: soil.SoilField, as_of: datetime.date) -> dict[str, object]:
    """One field with its latest verified panel judged."""
    panel = soil.latest_verified_panel(store, field.id)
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
        "latest_panel_code": panel.code if panel else None,
        "latest_panel_date": panel.analysis_date.isoformat() if panel else None,
        "days_since_panel": (as_of - panel.analysis_date).days if panel else None,
        "verdict": panel.verdict if panel else None,
        "low_analytes": panel.low_analytes if panel else [],
        "high_analytes": panel.high_analytes if panel else [],
    }


def soil_census(store: Store) -> dict[str, object]:
    """Fields by crop group and status, every cell named at zero."""
    grid: dict[str, dict[str, int]] = {
        group: dict.fromkeys(declarations.SOIL_FIELD_STATUSES, 0)
        for group in declarations.SOIL_CROP_GROUPS
    }
    for field in soil.list_fields(store, limit=10000):
        grid[field.crop_group][field.status] += 1
    group_rows = [
        {"crop_group": group, **grid[group], "total": sum(grid[group].values())}
        for group in declarations.SOIL_CROP_GROUPS
    ]
    return {
        "crop_groups": group_rows,
        "fields_by_status": {
            status: sum(grid[group][status] for group in grid)
            for status in declarations.SOIL_FIELD_STATUSES
        },
        "samples_by_status": store.grouped_counts("soil_samples", "status"),
        "batches_by_status": store.grouped_counts("soil_lab_batches", "status"),
        "panels_by_status": store.grouped_counts("soil_nutrient_panels", "status"),
        "plans_by_status": store.grouped_counts("soil_amendment_plans", "status"),
        "schedules_by_status": store.grouped_counts("soil_resampling_schedules", "status"),
    }


def _sample_row(store: Store, sample: soil.SoilSample, as_of: datetime.date) -> dict[str, object]:
    """One sample with its field and age judged."""
    field = soil.get_field(store, sample.field_id)
    return {
        "sample_id": sample.id,
        "sample_code": sample.code,
        "field_code": field.code,
        "crop_group": field.crop_group,
        "sample_kind": sample.sample_kind,
        "sampled_date": sample.sampled_date.isoformat(),
        "age_days": (as_of - sample.sampled_date).days,
        "received_date": (sample.received_date.isoformat() if sample.received_date else None),
        "sampler": sample.sampler,
        "depth_top_cm": sample.depth_top_cm,
        "depth_bottom_cm": sample.depth_bottom_cm,
        "core_count": sample.core_count,
        "thin_composite": sample.thin_composite,
        "moisture_condition": sample.moisture_condition,
        "status": sample.status,
        "status_reason": sample.status_reason,
    }


def _sample_queue(store: Store, status: str, as_of: datetime.date) -> list[dict[str, object]]:
    """Samples in one status, oldest sampled first."""
    rows = [
        _sample_row(store, sample, as_of)
        for sample in soil.list_samples(store, status=status, limit=10000)
    ]
    rows.sort(key=lambda row: (str(row["sampled_date"]), str(row["sample_code"])))
    return rows


def awaiting_receipt(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Collected samples never booked in, oldest first.

    Soil in a bag in the truck is not in the laboratory; every
    day here is turnaround lost before analysis even starts, and
    nitrogen figures drift as the bag warms.
    """
    return _sample_queue(store, "collected", validation.resolve_today(today))


def awaiting_analysis(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Received samples not yet reported, oldest first.

    Received and in-analysis samples both wait on the bench; the
    status column separates the unbatched from the running.
    """
    as_of = validation.resolve_today(today)
    rows = _sample_queue(store, "received", as_of) + _sample_queue(store, "in_analysis", as_of)
    rows.sort(key=lambda row: (str(row["sampled_date"]), str(row["sample_code"])))
    return rows


def rejected_samples(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Rejected samples with reasons, the crew's training list."""
    return _sample_queue(store, "rejected", validation.resolve_today(today))


def _batch_row(store: Store, batch: soil.LabBatch, as_of: datetime.date) -> dict[str, object]:
    """One batch with load, panels, and overdue judged."""
    assigned = soil.batch_sample_ids(store, batch.id)
    panels = soil.batch_panels(store, batch.id)
    return {
        "batch_id": batch.id,
        "batch_code": batch.code,
        "suite": batch.suite,
        "lab_name": batch.lab_name,
        "analyst": batch.analyst,
        "status": batch.status,
        "planned_date": batch.planned_date.isoformat(),
        "started_date": (batch.started_date.isoformat() if batch.started_date else None),
        "completed_date": (batch.completed_date.isoformat() if batch.completed_date else None),
        "samples_assigned": len(assigned),
        "capacity_samples": batch.capacity_samples,
        "panels_recorded": len(panels),
        "fee_cents": batch.fee_cents,
        "days_past_planned": (as_of - batch.planned_date).days,
        "closed_reason": batch.closed_reason,
    }


def overdue_batches(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SOIL_TURNAROUND_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Open batches past the turnaround window, longest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = [
        _batch_row(store, batch, as_of)
        for batch in soil.list_batches(store, limit=10000)
        if batch.open and (as_of - batch.planned_date).days > window
    ]
    rows.sort(key=lambda row: (-int(str(row["days_past_planned"])), str(row["batch_code"])))
    return rows


def unverified_panels(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Recorded panels awaiting a second pair of eyes, oldest first."""
    as_of = validation.resolve_today(today)
    rows: list[dict[str, object]] = []
    for panel in soil.list_panels(store, status="recorded", limit=10000):
        field = soil.panel_field(store, panel)
        rows.append(
            {
                **soil.panel_row(panel),
                "field_code": field.code,
                "age_days": (as_of - panel.analysis_date).days,
            }
        )
    rows.sort(key=lambda row: (str(row["analysis_date"]), str(row["panel_code"])))
    return rows


def field_standing(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Every live field with its latest verified verdict."""
    as_of = validation.resolve_today(today)
    rows = [
        _field_row(store, field, as_of)
        for field in soil.list_fields(store, limit=10000)
        if field.live
    ]
    rows.sort(key=lambda row: str(row["field_code"]))
    return rows


def deficient_fields(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Live fields whose latest verified panel runs low somewhere."""
    return [row for row in field_standing(store, today=today) if row["low_analytes"]]


def excess_fields(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Live fields whose latest verified panel runs high somewhere.

    Salty, alkaline, and over-fed ground is named apart from
    deficient ground because the prescriptions oppose each other:
    leach and withhold here, feed and lime there.
    """
    return [row for row in field_standing(store, today=today) if row["high_analytes"]]


def fields_without_recent_panel(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SOIL_PANEL_STALE_DAYS,
) -> list[dict[str, object]]:
    """Live fields with no verified panel, or only stale chemistry."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=3650)
    rows = []
    for row in field_standing(store, today=today):
        days = row["days_since_panel"]
        if days is None or int(str(days)) > window:
            rows.append(row)
    rows.sort(
        key=lambda row: (
            row["days_since_panel"] is not None,
            -int(str(row["days_since_panel"] or 0)),
            str(row["field_code"]),
        )
    )
    return rows


def nutrient_status_by_crop(store: Store) -> list[dict[str, object]]:
    """Latest-panel verdicts per crop group, fields counted once.

    Every crop group is named even at zero fields, and fields
    without a verified panel count as unjudged rather than
    silently leaving the denominator.
    """
    buckets: dict[str, dict[str, object]] = {
        group: {
            "crop_group": group,
            "fields": 0,
            "balanced": 0,
            "deficient": 0,
            "excess": 0,
            "mixed": 0,
            "unjudged": 0,
        }
        for group in declarations.SOIL_CROP_GROUPS
    }
    for field in soil.list_fields(store, limit=10000):
        if not field.live:
            continue
        bucket = buckets[field.crop_group]
        validation.bump(bucket, "fields")
        panel = soil.latest_verified_panel(store, field.id)
        validation.bump(bucket, panel.verdict if panel else "unjudged")
    return [buckets[group] for group in declarations.SOIL_CROP_GROUPS]


def analyte_flag_counts(store: Store) -> list[dict[str, object]]:
    """How many fields run low/high per analyte, latest panel only.

    The purchasing argument in one table: potassium low on nine
    fields is a potash order; boron low on one is a weighed bag.
    """
    rows: dict[str, dict[str, object]] = {
        analyte: {
            "analyte": analyte,
            "unit": declarations.SOIL_ANALYTE_UNITS[analyte],
            "fields_judged": 0,
            "low": 0,
            "in_range": 0,
            "high": 0,
        }
        for analyte in declarations.SOIL_ANALYTES
    }
    for field in soil.list_fields(store, limit=10000):
        if not field.live:
            continue
        panel = soil.latest_verified_panel(store, field.id)
        if panel is None:
            continue
        for analyte, flag in panel.flags.items():
            row = rows[analyte]
            validation.bump(row, "fields_judged")
            bucket = (
                "low"
                if flag in ("low", "acid", "lean")
                else "high"
                if flag in ("high", "alkaline", "salty")
                else "in_range"
            )
            validation.bump(row, bucket)
    return [rows[analyte] for analyte in declarations.SOIL_ANALYTES]


def _plan_row(store: Store, plan: soil.AmendmentPlan, as_of: datetime.date) -> dict[str, object]:
    """One plan with lines, cost, and target judged."""
    field = soil.get_field(store, plan.field_id)
    return {
        "plan_id": plan.id,
        "plan_code": plan.code,
        "field_code": field.code,
        "panel_code": soil.get_panel(store, plan.panel_id).code,
        "crop_group": plan.crop_group,
        "status": plan.status,
        "planned_date": plan.planned_date.isoformat(),
        "target_date": plan.target_date.isoformat(),
        "days_to_target": (plan.target_date - as_of).days,
        "applied_date": plan.applied_date.isoformat() if plan.applied_date else None,
        "lines": len(soil.plan_lines(store, plan.id)),
        "estimated_cost_cents": plan.estimated_cost_cents,
        "actual_cost_cents": plan.actual_cost_cents,
        "cost_variance_cents": plan.cost_variance_cents,
        "closed_reason": plan.closed_reason,
    }


def open_plans(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Draft, approved, and applied plans, soonest target first."""
    as_of = validation.resolve_today(today)
    rows = [
        _plan_row(store, plan, as_of) for plan in soil.list_plans(store, limit=10000) if plan.open
    ]
    rows.sort(key=lambda row: (str(row["target_date"]), str(row["plan_code"])))
    return rows


def overdue_plans(store: Store, *, today: datetime.date | None = None) -> list[dict[str, object]]:
    """Approved plans past target unapplied, longest overdue first.

    Drafts past target are paperwork; approved plans past target
    are material that should be on the ground before sowing.
    """
    as_of = validation.resolve_today(today)
    rows = [
        row
        for row in open_plans(store, today=as_of)
        if row["status"] == "approved" and int(str(row["days_to_target"])) < 0
    ]
    rows.sort(key=lambda row: (int(str(row["days_to_target"])), str(row["plan_code"])))
    return rows


def _schedule_row(
    store: Store, schedule: soil.ResamplingSchedule, as_of: datetime.date
) -> dict[str, object]:
    """One schedule with its field and due standing judged."""
    field = soil.get_field(store, schedule.field_id)
    return {
        "schedule_id": schedule.id,
        "schedule_code": schedule.code,
        "field_code": field.code,
        "crop_group": field.crop_group,
        "sample_kind": schedule.sample_kind,
        "due_date": schedule.due_date.isoformat(),
        "days_to_due": (schedule.due_date - as_of).days,
        "overdue": schedule.open and schedule.due_date < as_of,
        "interval_days": schedule.interval_days,
        "depth_top_cm": schedule.depth_top_cm,
        "depth_bottom_cm": schedule.depth_bottom_cm,
        "status": schedule.status,
        "closed_reason": schedule.closed_reason,
    }


def resampling_due(
    store: Store,
    *,
    today: datetime.date | None = None,
    within_days: int = declarations.SOIL_DUE_WARNING_DAYS,
) -> list[dict[str, object]]:
    """Open schedules due inside the window, soonest first."""
    window = validation.require_int("within_days", within_days, minimum=0, maximum=365)
    as_of = validation.resolve_today(today)
    rows = [
        _schedule_row(store, schedule, as_of)
        for schedule in soil.list_schedules(store, status="scheduled", limit=10000)
        if 0 <= (schedule.due_date - as_of).days <= window
    ]
    rows.sort(key=lambda row: (str(row["due_date"]), str(row["schedule_code"])))
    return rows


def resampling_overdue(
    store: Store, *, today: datetime.date | None = None
) -> list[dict[str, object]]:
    """Open schedules past their due date, longest overdue first."""
    as_of = validation.resolve_today(today)
    rows = [
        _schedule_row(store, schedule, as_of)
        for schedule in soil.list_schedules(store, status="scheduled", limit=10000)
        if schedule.due_date < as_of
    ]
    rows.sort(key=lambda row: (int(str(row["days_to_due"])), str(row["schedule_code"])))
    return rows


def lab_turnaround(store: Store) -> list[dict[str, object]]:
    """Mean sampled-to-analysis days per suite, every suite named.

    Divides by panels recorded in completed batches of the suite;
    a suite never run reports None beside its zero count, never
    an invented zero-day turnaround.
    """
    rows: dict[str, dict[str, object]] = {
        suite: {
            "suite": suite,
            "batches_completed": 0,
            "panels": 0,
            "mean_turnaround_days": None,
            "fee_cents_total": 0,
        }
        for suite in declarations.SOIL_LAB_SUITES
    }
    totals: dict[str, int] = dict.fromkeys(declarations.SOIL_LAB_SUITES, 0)
    for batch in soil.list_batches(store, status="completed", limit=10000):
        row = rows[batch.suite]
        validation.bump(row, "batches_completed")
        row["fee_cents_total"] = int(str(row["fee_cents_total"])) + batch.fee_cents
        for panel in soil.batch_panels(store, batch.id):
            sample = soil.get_sample(store, panel.sample_id)
            validation.bump(row, "panels")
            totals[batch.suite] += (panel.analysis_date - sample.sampled_date).days
    for suite in declarations.SOIL_LAB_SUITES:
        panels = int(str(rows[suite]["panels"]))
        if panels:
            rows[suite]["mean_turnaround_days"] = round(totals[suite] / panels, 1)
    return [rows[suite] for suite in declarations.SOIL_LAB_SUITES]


def cost_summary(store: Store) -> dict[str, object]:
    """Laboratory fees and amendment money, integer cents stated."""
    batches = soil.list_batches(store, limit=10000)
    plans = soil.list_plans(store, limit=10000)
    applied = [plan for plan in plans if plan.actual_cost_cents is not None]
    return {
        "batch_fee_cents_total": sum(batch.fee_cents for batch in batches),
        "batch_fee_cents_completed": sum(
            batch.fee_cents for batch in batches if batch.status == "completed"
        ),
        "plans_estimated_cents_open": sum(plan.estimated_cost_cents for plan in plans if plan.open),
        "plans_actual_cents_applied": sum(plan.actual_cost_cents or 0 for plan in applied),
        "plans_variance_cents_applied": sum(plan.cost_variance_cents or 0 for plan in applied),
        "plans_applied": len(applied),
    }


def field_summary(
    store: Store, field_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One field whole: standing, samples, panels, plans, dues."""
    as_of = validation.resolve_today(today)
    field = soil.get_field(store, field_id)
    panels = [
        soil.panel_row(panel)
        for sample in soil.field_samples(store, field_id)
        for panel in soil.sample_panels(store, sample.id)
    ]
    return {
        "field": field.as_dict(),
        "standing": _field_row(store, field, as_of),
        "samples_by_status": soil.samples_by_status(store, field_id),
        "samples": [
            _sample_row(store, sample, as_of) for sample in soil.field_samples(store, field_id)
        ],
        "panels": panels,
        "plans_by_status": soil.plans_by_status(store, field_id),
        "plans": [_plan_row(store, plan, as_of) for plan in soil.field_plans(store, field_id)],
        "schedules": [
            _schedule_row(store, schedule, as_of)
            for schedule in soil.field_schedules(store, field_id)
        ],
        "as_of": as_of.isoformat(),
    }


def batch_summary(
    store: Store, batch_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One batch whole: assignments, panels, completion blockers."""
    as_of = validation.resolve_today(today)
    batch = soil.get_batch(store, batch_id)
    assignments = []
    for row in soil.batch_assignments(store, batch_id):
        sample = soil.get_sample(store, row.sample_id)
        assignments.append(
            {**row.as_dict(), "sample_code": sample.code, "sample_status": sample.status}
        )
    return {
        "batch": batch.as_dict(),
        "standing": _batch_row(store, batch, as_of),
        "assignments": assignments,
        "panels": [soil.panel_row(panel) for panel in soil.batch_panels(store, batch_id)],
        "completion_blockers": soil.batch_completion_blockers(store, batch_id),
    }


def plan_summary(
    store: Store, plan_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """One plan whole: evidence panel, lines, cost, blockers."""
    as_of = validation.resolve_today(today)
    plan = soil.get_plan(store, plan_id)
    lines = []
    field = soil.get_field(store, plan.field_id)
    for line in soil.plan_lines(store, plan_id):
        lines.append(
            {
                **line.as_dict(),
                "total_kg": round(line.rate_kg_per_hectare * field.area_hectares, 1),
            }
        )
    return {
        "plan": plan.as_dict(),
        "standing": _plan_row(store, plan, as_of),
        "panel": soil.panel_row(soil.get_panel(store, plan.panel_id)),
        "lines": lines,
        "lines_cost_cents": soil.plan_estimated_cost_cents(store, plan_id),
        "approval_blockers": soil.plan_approval_blockers(store, plan_id),
        "suggestions": soil.amendment_suggestions(soil.get_panel(store, plan.panel_id).flags),
    }


def soil_dashboard(store: Store, *, today: datetime.date | None = None) -> dict[str, object]:
    """The morning reading: stuck, deficient, overdue, unverified.

    Health is unforgiving about overdue resampling, overdue
    batches and plans, unverified panels, and fields arguing from
    stale chemistry, because each is a sowing decision being made
    by neglect. Deficient and excess fields are stated as
    attention too, while amendment is still cheap.
    """
    as_of = validation.resolve_today(today)
    overdue_due = resampling_overdue(store, today=as_of)
    overdue_batch = overdue_batches(store, today=as_of)
    overdue_plan = overdue_plans(store, today=as_of)
    unverified = unverified_panels(store, today=as_of)
    stale = fields_without_recent_panel(store, today=as_of)
    deficient = deficient_fields(store, today=as_of)
    excess = excess_fields(store, today=as_of)
    unreceived = awaiting_receipt(store, today=as_of)
    due = resampling_due(store, today=as_of)
    return validation.checked_dashboard(
        (len(overdue_due), "{n} resampling schedule(s) overdue"),
        (len(overdue_batch), "{n} lab batch(es) past the turnaround window"),
        (len(overdue_plan), "{n} approved amendment plan(s) past target"),
        (len(unverified), "{n} nutrient panel(s) awaiting verification"),
        (len(stale), "{n} live field(s) without a recent verified panel"),
        (len(deficient), "{n} field(s) deficient on latest verified panel"),
        (len(excess), "{n} field(s) in excess on latest verified panel"),
        (len(unreceived), "{n} collected sample(s) never received"),
        (
            len(due),
            "{n} resampling schedule(s) due within" f" {declarations.SOIL_DUE_WARNING_DAYS} days",
        ),
        as_of=as_of.isoformat(),
        census=soil_census(store),
        field_standing=field_standing(store, today=as_of),
        nutrient_status_by_crop=nutrient_status_by_crop(store),
        analyte_flag_counts=analyte_flag_counts(store),
        resampling_overdue=overdue_due,
        resampling_due=due,
        overdue_batches=overdue_batch,
        overdue_plans=overdue_plan,
        unverified_panels=unverified,
        fields_without_recent_panel=stale,
        deficient_fields=deficient,
        excess_fields=excess,
        awaiting_receipt=unreceived,
        awaiting_analysis=awaiting_analysis(store, today=as_of),
        lab_turnaround=lab_turnaround(store),
        cost_summary=cost_summary(store),
    )


__all__ = [
    "analyte_flag_counts",
    "awaiting_analysis",
    "awaiting_receipt",
    "batch_summary",
    "cost_summary",
    "deficient_fields",
    "excess_fields",
    "field_standing",
    "field_summary",
    "fields_without_recent_panel",
    "lab_turnaround",
    "nutrient_status_by_crop",
    "open_plans",
    "overdue_batches",
    "overdue_plans",
    "plan_summary",
    "rejected_samples",
    "resampling_due",
    "resampling_overdue",
    "soil_census",
    "soil_dashboard",
    "unverified_panels",
]
