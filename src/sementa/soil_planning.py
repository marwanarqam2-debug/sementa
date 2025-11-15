"""Soil planning: walks, bench runs, budgets, and prescriptions ahead.

Reports queue what demands action today and analysis reads the
shape of what already happened; planning argues from the same
records about what to do next -- which fields to walk before their
chemistry goes stale, how received samples split across planned
bench runs, which recorded panels to verify first, what amendment
money falls due inside a horizon, what one field's latest panel
still argues for, how a sampling campaign batches up, and which
analytes the whole estate is short or long on.  Nothing here
writes: a plan is a proposal the gated operations still judge when
staff act on it, so a capacity plan can name an overflow and a
prescription can name an uncovered analyte without refusing
anything.

Reading the numbers honestly:

- A field's chemistry is its latest verified panel, as everywhere
  else.  A prescription built on recorded figures would spend
  money on unchecked numbers, so field plans say plainly when no
  verified panel exists instead of borrowing the recorded one.
- Every rate states its denominator.  A share divides by the
  fields, samples, or cents named beside it; where that base is
  zero the figure is None, never an invented infinity.
- Planning dates may sit in the future -- that is the point of a
  plan -- so due and target dates are judged against the stated
  horizon's end, not only against today.  Money stays in integer
  cents; kilograms multiply rate by field area and round to one
  place, as plan summaries state them.
- Rates are never invented.  A suggested amendment names its
  material and method from the panel's own suggestions; the rate
  is the agronomist's to state on the plan line, so uncovered
  suggestions carry no kilograms and no cents.
"""

import datetime
import math

from sementa import declarations, soil, validation
from sementa.store import Store


def _live_fields(store: Store) -> list[soil.SoilField]:
    """Live fields, code order, the base of every field plan."""
    return [field for field in soil.list_fields(store, limit=10000) if field.live]


def _open_schedule(store: Store, field_id: int) -> soil.ResamplingSchedule | None:
    """A field's earliest open resampling obligation, if any."""
    open_rows = [row for row in soil.field_schedules(store, field_id) if row.open]
    return min(open_rows, key=lambda row: (row.due_date, row.id)) if open_rows else None


def resampling_plan(
    store: Store,
    *,
    horizon_days: int = 90,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Fields to walk inside the horizon, most overdue first.

    A live field joins the walk list when its open schedule falls
    due on or before the horizon's last day, or -- with no open
    schedule -- when its latest verified panel is already stale
    or missing, because those fields owe a sample nobody has
    diarised.  Proposed due date is the schedule's own date where
    one exists, else today: the plan does not pretend a stale
    field can wait for a tidier week.  Depth comes from the
    schedule, else the field's latest sample, else the routine
    0-20 cm interval, so resamples compare like with like.
    Denominators state live fields and how many the horizon
    already covers with a schedule.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    rows: list[dict[str, object]] = []
    scheduled_inside = 0
    live = _live_fields(store)
    for field in live:
        schedule = _open_schedule(store, field.id)
        panel = soil.latest_verified_panel(store, field.id)
        panel_age = (as_of - panel.analysis_date).days if panel else None
        stale = panel_age is None or panel_age > declarations.SOIL_PANEL_STALE_DAYS
        if schedule is not None and schedule.due_date <= horizon_end:
            scheduled_inside += 1
            reason = "schedule_overdue" if schedule.due_date < as_of else "schedule_due"
            proposed_due = schedule.due_date
        elif schedule is None and stale:
            reason = "no_verified_panel" if panel is None else "stale_panel_unscheduled"
            proposed_due = as_of
        else:
            continue
        samples = soil.field_samples(store, field.id)
        latest_sample = samples[-1] if samples else None
        if schedule is not None:
            depth = (schedule.depth_top_cm, schedule.depth_bottom_cm)
            sample_kind = schedule.sample_kind
        elif latest_sample is not None:
            depth = (latest_sample.depth_top_cm, latest_sample.depth_bottom_cm)
            sample_kind = "resample"
        else:
            depth = (0, 20)
            sample_kind = "baseline"
        rows.append(
            {
                "field_id": field.id,
                "field_code": field.code,
                "crop_group": field.crop_group,
                "texture": field.texture,
                "area_hectares": field.area_hectares,
                "reason": reason,
                "schedule_code": schedule.code if schedule else None,
                "proposed_due_date": proposed_due.isoformat(),
                "days_to_due": (proposed_due - as_of).days,
                "latest_panel_code": panel.code if panel else None,
                "panel_age_days": panel_age,
                "sample_kind": sample_kind,
                "depth_top_cm": depth[0],
                "depth_bottom_cm": depth[1],
                "min_cores_recommended": declarations.SOIL_MIN_CORES_RECOMMENDED,
            }
        )
    rows.sort(key=lambda row: (int(str(row["days_to_due"])), str(row["field_code"])))
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "walk_list": rows,
        "fields_to_walk": len(rows),
        "area_hectares_to_walk": round(sum(float(str(row["area_hectares"])) for row in rows), 2),
        "denominators": {
            "live_fields": len(live),
            "live_fields_scheduled_inside_horizon": scheduled_inside,
            "stale_window_days": declarations.SOIL_PANEL_STALE_DAYS,
        },
        "reading": (
            f"{len(rows)} of {len(live)} live field(s) owe a sample by"
            f" {horizon_end}; {sum(1 for row in rows if int(str(row['days_to_due'])) < 0)}"
            " already overdue"
        ),
    }


def batch_capacity_plan(
    store: Store,
    *,
    new_batch_capacity: int = 40,
    suite: str | None = None,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Received samples split across planned runs, overflow stated.

    Candidates are received samples assigned to no open batch --
    the bench gate's own population -- oldest sampled first,
    because nitrogen in a warm bag drifts.  Planned batches take
    them in planned-date order up to stated capacity; a named
    suite restricts both the batches offered and nothing else,
    since the suite is the bench protocol the curator chooses.
    Whatever no planned run can hold is overflow, and the new
    batches needed divide that overflow by the stated new-batch
    capacity, ceilinged: a part batch still needs a bench run.
    Nothing is assigned; ``batch-add-sample`` still judges each
    pairing when staff act.
    """
    capacity = validation.require_int(
        "new_batch_capacity", new_batch_capacity, minimum=1, maximum=10000
    )
    chosen_suite = validation.optional_choice("suite", suite, declarations.SOIL_LAB_SUITES)
    as_of = validation.resolve_today(today)
    assigned_open: set[int] = set()
    planned: list[soil.LabBatch] = []
    for batch in soil.list_batches(store, limit=10000):
        if batch.open:
            assigned_open.update(soil.batch_sample_ids(store, batch.id))
        if batch.status == "planned" and (chosen_suite is None or batch.suite == chosen_suite):
            planned.append(batch)
    planned.sort(key=lambda row: (row.planned_date, row.code))
    received = soil.list_samples(store, status="received", limit=10000)
    waiting = [sample for sample in received if sample.id not in assigned_open]
    waiting.sort(key=lambda row: (row.sampled_date, row.code))
    queue = list(waiting)
    batch_rows: list[dict[str, object]] = []
    for batch in planned:
        already = len(soil.batch_sample_ids(store, batch.id))
        room = max(batch.capacity_samples - already, 0)
        proposed = queue[:room]
        queue = queue[room:]
        batch_rows.append(
            {
                "batch_id": batch.id,
                "batch_code": batch.code,
                "suite": batch.suite,
                "lab_name": batch.lab_name,
                "planned_date": batch.planned_date.isoformat(),
                "days_to_planned": (batch.planned_date - as_of).days,
                "capacity_samples": batch.capacity_samples,
                "already_assigned": already,
                "room": room,
                "proposed_sample_codes": [sample.code for sample in proposed],
                "proposed_samples": len(proposed),
                "full_after_plan": already + len(proposed) >= batch.capacity_samples,
            }
        )
    overflow = queue
    return {
        "as_of": as_of.isoformat(),
        "suite": chosen_suite,
        "planned_batches": batch_rows,
        "waiting_samples": len(waiting),
        "proposed_assignments": len(waiting) - len(overflow),
        "overflow_sample_codes": [sample.code for sample in overflow],
        "overflow_samples": len(overflow),
        "new_batch_capacity": capacity,
        "new_batches_needed": math.ceil(len(overflow) / capacity) if overflow else 0,
        "oldest_waiting_sampled_date": (waiting[0].sampled_date.isoformat() if waiting else None),
        "denominators": {
            "received_samples": len(received),
            "received_already_in_open_batch": len(received) - len(waiting),
            "planned_batches_offered": len(planned),
            "planned_room": sum(int(str(row["room"])) for row in batch_rows),
        },
        "reading": (
            f"{len(waiting)} received sample(s) wait unbatched;"
            f" planned runs hold {len(waiting) - len(overflow)},"
            f" {len(overflow)} overflow"
        ),
    }


def verification_queue_plan(
    store: Store, *, today: datetime.date | None = None
) -> dict[str, object]:
    """Recorded panels in the order a second person should check them.

    Oldest analysis first within severity: a mixed or deficient
    verdict blocks amendment money, an excess verdict blocks
    withholding decisions, and a balanced panel blocks only the
    record, so severity ranks before age and age breaks ties.
    Each row names the analyst who cannot verify it and any draft
    plan already leaning on it -- a draft on an unverified panel
    cannot approve, which is exactly the queue's cost.  The
    denominator is recorded panels; verified and superseded
    panels owe nobody a signature.
    """
    as_of = validation.resolve_today(today)
    severity = {"mixed": 0, "deficient": 1, "excess": 2, "balanced": 3}
    draft_plans: dict[int, list[str]] = {}
    for plan in soil.list_plans(store, status="draft", limit=10000):
        draft_plans.setdefault(plan.panel_id, []).append(plan.code)
    rows: list[dict[str, object]] = []
    for panel in soil.list_panels(store, status="recorded", limit=10000):
        field = soil.panel_field(store, panel)
        rows.append(
            {
                "panel_id": panel.id,
                "panel_code": panel.code,
                "field_code": field.code,
                "crop_group": panel.crop_group,
                "analysis_date": panel.analysis_date.isoformat(),
                "age_days": (as_of - panel.analysis_date).days,
                "analyst": panel.analyst,
                "verdict": panel.verdict,
                "low_analytes": panel.low_analytes,
                "high_analytes": panel.high_analytes,
                "draft_plan_codes_waiting": sorted(draft_plans.get(panel.id, [])),
                "severity_rank": severity[panel.verdict],
            }
        )
    rows.sort(
        key=lambda row: (
            int(str(row["severity_rank"])),
            str(row["analysis_date"]),
            str(row["panel_code"]),
        )
    )
    for position, row in enumerate(rows, start=1):
        row["queue_position"] = position
    by_analyst: dict[str, int] = {}
    for row in rows:
        by_analyst[str(row["analyst"])] = by_analyst.get(str(row["analyst"]), 0) + 1
    return {
        "as_of": as_of.isoformat(),
        "queue": rows,
        "panels_waiting": len(rows),
        "oldest_age_days": max((int(str(row["age_days"])) for row in rows), default=None),
        "draft_plans_blocked": sum(
            len(codes)
            for row in rows
            if isinstance((codes := row["draft_plan_codes_waiting"]), list)
        ),
        "waiting_by_analyst": by_analyst,
        "denominators": {"recorded_panels": len(rows)},
        "reading": (
            f"{len(rows)} panel(s) await a second person;"
            f" {sum(1 for row in rows if row['verdict'] != 'balanced')}"
            " carry a verdict money waits on"
        ),
    }


def amendment_budget_plan(
    store: Store,
    *,
    horizon_days: int = 90,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """Amendment money falling due inside the horizon, by kind.

    Draft and approved plans whose target date lands on or before
    the horizon's last day, overdue targets included and flagged:
    approved money is committed, draft money is argued, and the
    two totals never merge.  Line cost is the plan's own stated
    cents -- approval freezes the estimate from lines, drafts
    sum their lines live -- and kilograms multiply rate by field
    area.  Shares divide by total line cost inside the horizon.
    Applied plans leave: their money is spent, not budgeted.
    """
    horizon = validation.require_int("horizon_days", horizon_days, minimum=1, maximum=3650)
    as_of = validation.resolve_today(today)
    horizon_end = as_of + datetime.timedelta(days=horizon)
    fields = {row.id: row for row in soil.list_fields(store, limit=10000)}
    plan_rows: list[dict[str, object]] = []
    by_kind: dict[str, dict[str, object]] = {}
    totals = {"draft": 0, "approved": 0}
    for plan in soil.list_plans(store, limit=10000):
        if plan.status not in totals or plan.target_date > horizon_end:
            continue
        lines = soil.plan_lines(store, plan.id)
        line_cost = sum(line.cost_cents for line in lines)
        totals[plan.status] += line_cost
        field = fields[plan.field_id]
        for line in lines:
            entry = by_kind.setdefault(
                line.amendment_kind,
                {
                    "amendment_kind": line.amendment_kind,
                    "lines": 0,
                    "cost_cents": 0,
                    "total_kg": 0.0,
                },
            )
            validation.bump(entry, "lines")
            entry["cost_cents"] = int(str(entry["cost_cents"])) + line.cost_cents
            validation.add_float(
                entry, "total_kg", line.rate_kg_per_hectare * field.area_hectares, 1
            )
        plan_rows.append(
            {
                "plan_id": plan.id,
                "plan_code": plan.code,
                "field_code": field.code,
                "crop_group": plan.crop_group,
                "status": plan.status,
                "target_date": plan.target_date.isoformat(),
                "days_to_target": (plan.target_date - as_of).days,
                "overdue": plan.target_date < as_of,
                "lines": len(lines),
                "line_cost_cents": line_cost,
                "approval_blockers": soil.plan_approval_blockers(store, plan.id),
            }
        )
    plan_rows.sort(key=lambda row: (str(row["target_date"]), str(row["plan_code"])))
    total_cost = totals["draft"] + totals["approved"]
    kind_rows = sorted(
        by_kind.values(), key=lambda row: (-int(str(row["cost_cents"])), str(row["amendment_kind"]))
    )
    for entry in kind_rows:
        entry["cost_share_percent"] = validation.percent(int(str(entry["cost_cents"])), total_cost)
    return {
        "as_of": as_of.isoformat(),
        "horizon_days": horizon,
        "horizon_end": horizon_end.isoformat(),
        "plans": plan_rows,
        "by_amendment_kind": kind_rows,
        "draft_cost_cents": totals["draft"],
        "approved_cost_cents": totals["approved"],
        "total_cost_cents": total_cost,
        "denominators": {
            "draft_and_approved_plans": sum(
                1 for plan in soil.list_plans(store, limit=10000) if plan.status in totals
            ),
            "plans_inside_horizon": len(plan_rows),
            "overdue_plans_inside_horizon": sum(1 for row in plan_rows if row["overdue"]),
        },
        "reading": (
            f"{total_cost} cent(s) of amendment money target dates inside"
            f" {horizon} day(s): {totals['approved']} approved,"
            f" {totals['draft']} still draft"
        ),
    }


def field_amendment_plan(
    store: Store, field_id: int, *, today: datetime.date | None = None
) -> dict[str, object]:
    """What one field's latest verified panel still argues for.

    Suggestions come from the panel's own flags through the same
    table plan drafting reads.  Each suggestion is judged covered
    when an open plan on this field already carries a line for
    its target analyte, and uncovered otherwise -- the uncovered
    list is the next plan's shopping list, with material and
    method named and rate deliberately unstated, because the
    agronomist scales rate to texture and target yield.  A field
    with no verified panel gets no prescription at all, only the
    sampling it owes; a balanced panel argues for nothing and
    says so.
    """
    as_of = validation.resolve_today(today)
    field = soil.get_field(store, field_id)
    panel = soil.latest_verified_panel(store, field_id)
    open_plans = [plan for plan in soil.field_plans(store, field_id) if plan.open]
    covered: dict[str, list[str]] = {}
    for plan in open_plans:
        for line in soil.plan_lines(store, plan.id):
            covered.setdefault(line.target_analyte, []).append(plan.code)
    suggestions: list[dict[str, object]] = []
    if panel is not None:
        for suggestion in soil.amendment_suggestions(panel.flags):
            analyte = str(suggestion["target_analyte"])
            suggestions.append(
                {
                    **suggestion,
                    "covered_by_open_plan_codes": sorted(set(covered.get(analyte, []))),
                    "covered": analyte in covered,
                    "area_hectares": field.area_hectares,
                    "rate_kg_per_hectare": None,
                }
            )
    uncovered = [row for row in suggestions if not row["covered"]]
    if not field.live:
        reading = f"field is {field.status}; history, no prescription argued"
    elif panel is None:
        reading = "no verified panel; baseline sampling before any prescription"
    elif not suggestions:
        reading = f"balanced on panel {panel.code}; no amendment argued"
    elif uncovered:
        names = ", ".join(str(row["target_analyte"]) for row in uncovered)
        reading = f"{len(uncovered)} suggestion(s) uncovered by open plans: {names}"
    else:
        reading = "every suggestion already carried by an open plan"
    return {
        "as_of": as_of.isoformat(),
        "field_id": field.id,
        "field_code": field.code,
        "field_status": field.status,
        "crop_group": field.crop_group,
        "texture": field.texture,
        "area_hectares": field.area_hectares,
        "latest_panel_code": panel.code if panel else None,
        "panel_age_days": (as_of - panel.analysis_date).days if panel else None,
        "verdict": panel.verdict if panel else None,
        "suggestions": suggestions,
        "uncovered_suggestions": len(uncovered),
        "open_plan_codes": [plan.code for plan in open_plans],
        "denominators": {
            "suggestions_from_latest_panel": len(suggestions),
            "open_plans_on_field": len(open_plans),
        },
        "reading": reading,
    }


def sampling_campaign_plan(
    store: Store,
    *,
    window_days: int = 30,
    batch_capacity: int = 40,
    today: datetime.date | None = None,
) -> dict[str, object]:
    """One sampling campaign: fields, hectares, and bench runs.

    The campaign gathers every live field owing a sample inside
    the window -- open schedules due by the window's end, plus
    unscheduled stale or unjudged fields -- deduplicated by
    field, so a field with two obligations is walked once and
    both obligations are named.  Bench runs divide campaign
    samples by the stated batch capacity, ceilinged, and the fee
    proxy multiplies runs by the mean fee of completed batches,
    stated as a proxy with its denominator: a register with no
    completed batch prices the campaign at None, not at a
    borrowed figure.  Grouping by crop group shows whose season
    the walk serves.
    """
    window = validation.require_int("window_days", window_days, minimum=1, maximum=3650)
    capacity = validation.require_int("batch_capacity", batch_capacity, minimum=1, maximum=10000)
    as_of = validation.resolve_today(today)
    window_end = as_of + datetime.timedelta(days=window)
    walk = resampling_plan(store, horizon_days=window, today=as_of)
    raw_rows = walk["walk_list"]
    walk_rows: list[dict[str, object]] = raw_rows if isinstance(raw_rows, list) else []
    by_crop: dict[str, dict[str, object]] = {}
    for row in walk_rows:
        entry = by_crop.setdefault(
            str(row["crop_group"]),
            {"crop_group": row["crop_group"], "fields": 0, "area_hectares": 0.0},
        )
        validation.bump(entry, "fields")
        validation.add_float(entry, "area_hectares", float(str(row["area_hectares"])))
    completed = soil.list_batches(store, status="completed", limit=10000)
    mean_fee = (
        round(sum(batch.fee_cents for batch in completed) / len(completed)) if completed else None
    )
    samples = len(walk_rows)
    runs = math.ceil(samples / capacity) if samples else 0
    return {
        "as_of": as_of.isoformat(),
        "window_days": window,
        "window_end": window_end.isoformat(),
        "fields": walk_rows,
        "campaign_fields": samples,
        "campaign_area_hectares": walk["area_hectares_to_walk"],
        "by_crop_group": sorted(by_crop.values(), key=lambda row: str(row["crop_group"])),
        "batch_capacity": capacity,
        "bench_runs_needed": runs,
        "mean_completed_batch_fee_cents": mean_fee,
        "estimated_fee_cents": runs * mean_fee if mean_fee is not None else None,
        "denominators": {
            "live_fields": len(_live_fields(store)),
            "completed_batches_behind_fee_proxy": len(completed),
            "min_cores_per_sample": declarations.SOIL_MIN_CORES_RECOMMENDED,
            "total_cores_to_pull": samples * declarations.SOIL_MIN_CORES_RECOMMENDED,
        },
        "reading": (
            f"{samples} field(s) to walk by {window_end},"
            f" {runs} bench run(s) at {capacity} samples each"
        ),
    }


def analyte_watch_plan(store: Store) -> dict[str, object]:
    """Analytes ranked by how much of the estate runs low or high.

    Latest verified panel per live field, one vote per field.
    Low and high are ranked separately in one list because the
    prescriptions oppose each other -- feeding the estate's
    potassium shortage and withholding its phosphorus excess are
    different orders -- and each row names the fields and the
    suggested materials behind the count, so the watch list
    doubles as a purchasing argument.  Shares divide by fields
    judged for that analyte, micros on their smaller base.
    """
    latest: list[tuple[soil.SoilField, soil.NutrientPanel]] = []
    for field in _live_fields(store):
        panel = soil.latest_verified_panel(store, field.id)
        if panel is not None:
            latest.append((field, panel))
    rows: list[dict[str, object]] = []
    for analyte in declarations.SOIL_ANALYTES:
        judged = [(field, panel) for field, panel in latest if analyte in panel.flags]
        for direction, flags in (
            ("low", ("low", "acid", "lean")),
            ("high", ("high", "alkaline", "salty")),
        ):
            hits = [(field, panel) for field, panel in judged if panel.flags[analyte] in flags]
            if not hits:
                continue
            kinds: dict[str, int] = {}
            for _field, panel in hits:
                for suggestion in soil.amendment_suggestions(panel.flags):
                    if suggestion["target_analyte"] == analyte:
                        kind = str(suggestion["amendment_kind"])
                        kinds[kind] = kinds.get(kind, 0) + 1
            rows.append(
                {
                    "analyte": analyte,
                    "unit": declarations.SOIL_ANALYTE_UNITS[analyte],
                    "direction": direction,
                    "fields": len(hits),
                    "field_codes": sorted(field.code for field, _panel in hits),
                    "area_hectares": round(sum(field.area_hectares for field, _p in hits), 2),
                    "fields_judged": len(judged),
                    "share_of_judged_percent": validation.percent(len(hits), len(judged)),
                    "suggested_amendment_kinds": kinds,
                }
            )
    rows.sort(
        key=lambda row: (
            -int(str(row["fields"])),
            str(row["analyte"]),
            str(row["direction"]),
        )
    )
    return {
        "watch_list": rows,
        "denominators": {
            "live_fields": len(_live_fields(store)),
            "live_fields_with_verified_panel": len(latest),
        },
        "reading": (
            f"{len(rows)} analyte direction(s) flagged across"
            f" {len(latest)} judged live field(s)"
            + (
                f"; widest is {rows[0]['analyte']} {rows[0]['direction']}"
                f" on {rows[0]['fields']} field(s)"
                if rows
                else ""
            )
        ),
    }


__all__ = [
    "amendment_budget_plan",
    "analyte_watch_plan",
    "batch_capacity_plan",
    "field_amendment_plan",
    "resampling_plan",
    "sampling_campaign_plan",
    "verification_queue_plan",
]
